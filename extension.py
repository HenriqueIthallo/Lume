import time,sys,json,os,shutil,base64,threading,zipfile,math
from pathlib import Path
import projects as pr, vault as v, gateway as g, studio, scene, roblox, releases, rate
from vault import check,js,Notice

def response(op,x):
    path=x.get('path','')
    if op=='skills':return v.get(pr.setting('skills'),{})
    if op=='skill':
        d=v.get(pr.setting('skills'),{})
        key=pr.sanitized(x['name'].strip())
        check(0<len(key)<=48 and key not in ('constructor','__proto__','prototype'))
        if x.get('delete'):d.pop(key,None)
        else:d[key]=pr.sanitized(x['text'].strip()[:5000])
        check(len(d)<=40)
        v.put(pr.setting('skills'),d)
        return d
    if op=='review_lua':
        import creative
        return creative.analyze(v.read(path))
    if op=='inspect3d':
        import geometry
        raw=__import__('queuehub').attachment(x) if x.get('id') else v.read(path)
        return geometry.parse(raw,path)
    if op=='tree':
        import geometry
        return geometry.tree(int(x.get('seed',17)),int(x.get('density',5)))
    if op in ('makegame','validate_game','rehearse','outline'):
        import islands
        if op=='makegame':return islands.create(path,x['title'],x.get('save') is True,int(x.get('seed',42)))
        if op=='outline':return islands.outline(v.read(path))
        return islands.validate(v.read(path),op=='rehearse')
    if op=='probe':
        import creative
        return creative.probe()
    if op=='integrations':
        return dict(roblox=roblox.info(),blender=bool(scene.executable()),repos=studio.REPOS,available=studio.available(),maps=roblox.backup_list(),sample=scene.SAMPLE,version=releases.VERSION)
    if op=='configure': return roblox.configure(x)
    if op=='cloud':
        check(x.get('confirm') is True,'Confirme a solicitação.')
        action=x['action']
        args=x.get('args',{})
        pr.sanitized(js(args))
        data=roblox.execute(action,args)
        return {'text':pr.clean(json.dumps(data,ensure_ascii=False,indent=2))[:50000]}
    if op=='map_file': return roblox.backup_file(x['name'])
    if op=='repo': return studio.repo_info(x['name'])
    if op=='headless': return {'text':studio.headless(x['name'],path,x['mode'])}
    if op=='lobby':
        v.write(path,studio.LOBBY.encode(),'-')
        return {}
    if op=='scripts':
        blob=v.read(path)
        return {'data':studio.scripts(blob,x.get('index')),'hash':v.digest(blob)}
    if op=='save_script':
        studio.edit(path,int(x['index']),x['text'],x['hash'])
        return {}
    if op=='mesh':
        return scene.meshes(scene.validate(x['scene']))
    if op=='generate':
        check(x['kind'] in ('png','obj','glb','mp4','zip','blend'))
        data=scene.generate(x['scene'],x['kind'])
        check(path.endswith('.'+x['kind']))
        v.write(path,data,'-')
        return {'path':path,'size':len(data)}
    if op=='rename_file':
        src=v.read(path)
        check(v.digest(src)==x['hash'])
        dest=x['dest']
        v.write(dest,src,'-')
        v.write(path,None,x['hash'])
        return {}
    return pr.workspace(op,x)

def stream(handler,job):
    handler.send_response(200)
    handler.send_header('Content-Type','text/event-stream; charset=utf-8')
    handler.send_header('Cache-Control','no-store')
    handler.send_header('X-Content-Type-Options','nosniff')
    handler.send_header('Connection','close')
    handler.end_headers()
    handler.close_connection=True
    def send(data):
        handler.wfile.write(b'data: '+js(data).encode()+b'\n\n')
        handler.wfile.flush()
    last=None
    start=time.monotonic()
    prev=['','']
    key=None
    meter=None
    tick=-1
    while True:
        now=time.monotonic()
        state=job.state()
        t=state['t']
        if math.floor(now)!=tick:
            tick=math.floor(now)
            meter=rate.meter(job.p)
        newkey=(t['step'],t['requests'],len(t['events']),len(t.get('files',[])),len(t.get('notes',[])),t['events'][-1]['sec'] if t['events'] else 0,state['done'])
        if key!=newkey:
            key=newkey
            state['reset']=True
            prev=['','']
        else: del state['t']
        for n,field in enumerate(['partial','thought']):
            content=state[field]
            if len(content)<len(prev[n]) or (prev[n] and not content.startswith(prev[n])):
                state[field+'Reset']=True
                prev[n]=''
            state[field]=content[len(prev[n]):]
            prev[n]=content
        state['quota']=meter
        if state['pending']:
            i=state['pending']['id']
            if i==last: state['pending']={'same':True}
            else: start=0
            last=i
        else: last=None
        if state.get('reset') or state['partial'] or state['thought'] or now-start>.55:
            send(state)
            start=now
        if state['done']: break
        time.sleep(.075 if not state['pending'] else .24)

def cli(cmd,args):
    if cmd=='update': releases.update(args)
    elif cmd=='cor':
        import creative
        check(len(args) in (1,2,4),"Use lume cor '#2E86DE' azul.png 512 512")
        path=args[1] if len(args)>=2 else 'cor.png'
        w,h=args[2:] if len(args)==4 else ('512','512')
        raw=creative.color_png(path,args[0],w,h)
        check(v.read(path,True) is None,'Arquivo existente. Escolha um novo nome.')
        v.write(path,raw,'-')
        print('PNG criado ·',pr.current(),'·',__import__('agent').safe(path))
    elif cmd=='rede': g.network_report()
    elif cmd=='github':
        check(len(args)<=1,'Use lume github [nome-novo].')
        releases.github(*args)
    elif cmd=='release':
        check(args in ([],['--create']),'Use lume release [--create].')
        releases.publish(bool(args))
    elif cmd=='backup': print('Checkpoint',pr.checkpoint())
    elif cmd=='restore':
        if not args: print('\n'.join(i['name'] for i in pr.snapshots()) or 'Sem checkpoints.')
        elif input('Restaurar os arquivos do projeto atual? [s/N] ').lower()=='s': print('Backup anterior',pr.restore(args[0]))
    elif cmd=='blender':
        if not args:
            print('Motor',scene.executable() or 'GLB e ZIP disponíveis · Blender local ausente')
            print('lume blender cena.json [glb|obj|zip|png|blend|mp4]')
        else: print(scene.export(args[0],args[1] if len(args)>1 else 'glb'))
    elif cmd=='projeto':
        if args: pr.select(args[0],True)
        print('Projeto ativo',pr.current())
    elif cmd=='roblox':
        if args==['config']:
            import getpass
            roblox.configure(dict(universe=input('Universe ID › '),place=input('Place ID › '),key=getpass.getpass('Chave Open Cloud › ')))
        print('Open Cloud vinculada' if roblox.info()['hasKey'] else 'Configure com lume roblox config ou no painel.')
        print('Projetos disponíveis:',', '.join(pr.names()))
    elif cmd in ('doctor','status','--version'):
        print('Lume',releases.VERSION)
        if cmd=='--version': return
        print('Projeto:',pr.current(),'·',len(v.files()),'arquivos')
        print('Provedor:',g.config()['name'],'·',g.config()['model'])
        print('Blender:',scene.executable() or 'somente GLB/pacote')
        print('Cota do perfil:',rate.meter(g.config())['used'],'/',rate.cap(g.config()))
        try: print('Canal GitHub:',releases.channel())
        except Notice:
            source=v.PRIVATE/'source.json'
            print('Canal por hash:',json.loads(source.read_bytes())['repo'] if source.exists() else 'não configurado')
        if cmd=='doctor':
            for x in ('openssl','zstd','gh','ffmpeg','termux-notification','proot-distro','rojo','luau','stylua','selene'):
                try: print(x,releases.exe(x))
                except Notice: print(x,'indisponível')
            print('Motores isolados:',studio.available())
            print('XML disponível.' if studio.xml_ready() else studio.XML_HINT)
            print('Espaço livre:',shutil.disk_usage(v.PRIVATE).free//2**20,'MiB')
    else: print('Consulte lume ajuda.')

