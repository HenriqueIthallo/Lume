import time,sys,json,os,shutil,base64,threading,zipfile,math
from pathlib import Path
import projects as pr, vault as v, gateway as g, studio, scene, roblox, releases, rate
from vault import check,js,Notice

def response(op,x):
    path=x.get('path','')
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
            if rate.matches(job.p): meter=rate.meter()
        newkey=(t['step'],t['requests'],len(t['events']),t['events'][-1]['sec'] if t['events'] else 0,state['done'])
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
            print('lume blender cena.json [glb|zip|png|blend]')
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
        print('Cota SandBase:',rate.meter()['used'],'/ 30')
        try: print('Canal GitHub:',releases.channel())
        except Notice: print('Canal GitHub não configurado.')
        if cmd=='doctor':
            for x in ('openssl','zstd','gh'):
                try: print(x,releases.exe(x))
                except Notice: print(x,'indisponível')
            print('Motores isolados:',studio.available())
            try: import pyexpat; print('XML disponível.')
            except ImportError: print('Verifique python e libexpat.')
            print('Espaço livre:',shutil.disk_usage(v.PRIVATE).free//2**20,'MiB')
    else: print('Consulte lume ajuda.')

