"""Dedicated scene editor. The model can send structured geometry only."""
import os,sys,time,json,zipfile,subprocess,threading,tempfile
from pathlib import Path
import scene,engines,vault as v,projects as pr,queuehub as hub
from vault import check,js,Notice
PATH='Estudio.json'
active=None
message=''
def enabled():
    rights=pr.settings()['rights']
    check(all(rights.get(k,True) for k in ('studio','read','write')),'Ative 3D, leitura e gravação no projeto.')
def load(known=None):
    raw=v.read(PATH,True)
    if raw is None:return '-',dict(objects=[])
    check(len(raw)<=4000000,'Cena acima de 4 MB.')
    rev=v.digest(raw)
    return rev,None if rev==known else scene.validate(json.loads(raw))
def store(obj,expected):
    enabled()
    valid=scene.validate(obj)
    check(len(set(o['name'] for o in valid['objects']))==len(valid['objects']),'Use nomes únicos.')
    encoded=js(valid)
    pr.sanitized(encoded)
    raw=encoded.encode()
    check(len(raw)<=4000000,'Cena acima de 4 MB.')
    scene.meshes(valid)
    v.write(PATH,raw,expected)
    return v.digest(raw)
def api(x):
    enabled()
    if x.get('demo')=='fogo':
        check(x.get('hash')=='-','Abra uma nova sessão para preservar a cena atual.')
        store(scene.geo.ember(),'-')
    elif 'scene' in x:store(x['scene'],x['hash'])
    rev,obj=load(x.get('known'))
    out=dict(hash=rev,engine=bool(scene.executable()),desktop=message if active==pr.current() else '')
    if x.get('known')!=rev:
        out.update(scene=obj,parts=scene.meshes(obj))
    return out
def job(chat,text):
    import agent
    enabled()
    j=agent.Job(chat,text,'auto',False)
    j.role=j.t['role']='Blender'
    j.tools=specs()
    j.names={t['function']['name'] for t in j.tools}
    ceiling={'rascunho':6,'detalhado':20,'refinado':40}[j.p.get('quality','detalhado')]
    j.p['steps']=min(j.p.get('steps') or ceiling,ceiling)
    return j
def specs():
    import agent
    native=[agent.spec('modificar_blender','Execute modificadores no Blender instalado. Aplique uma vez por peça pronta, em lote. A malha resultante substitui a peça em coordenadas globais. Faça após ver_cena.',
          lote='Array JSON em texto de até 16 objetos. Exemplo [{"name":"Base","bevel":0.04,"subdivide":1}]. Campos opcionais bevel em unidades, subdivide 1-2, smooth 1-8, twist ou bend em graus no eixo Z, taper -2 a 2, solidify em unidades ou decimate 0.1 a 1. Até 4 por peça.')] if scene.executable() else []
    return native+[agent.spec('base_fogo','Crie uma bola de fogo estilizada em cena vazia com 57 peças editáveis, curvas, veios, arcos e faíscas. Personalize com modelar.'),
        agent.spec('ver_cena','Leia os objetos atuais e a versão da cena.'),
        agent.spec('modelar','Salve e exiba alterações parciais por nome. Preserve os demais. Posições e tamanhos XYZ, rotação em graus. Z para cima.',
        objetos='Array JSON em texto. Exemplo [{"name":"Base","type":"box","pos":[0,0,0],"size":[1,1,1],"rot":[0,0,0],"color":"#2288ff"}]. Tipos box, cylinder, cone, sphere, torus, mesh com points e faces, curve com path de 2 a 32 pontos locais [x,y,z,raio positivo] interpolados. Materiais metal e rough de 0 a 1, glow de 0 a 8, smooth booleano. segments de 3 a 32. Para alterar use nome existente e campos modificados.',
        remover='Array JSON em texto com nomes a remover ou []')]
def tool(j,name,a):
    enabled()
    rev,obj=load()
    if name=='ver_cena':
        j.seen[PATH]=rev
        if rev=='-':return 'Cena nova e vazia. Estudio.json será criado na primeira chamada a modelar. Use o pedido do histórico para começar.'
        return js([{k:v for k,v in o.items() if k not in ('faces','points')} for o in obj['objects']])
    check(j.seen.get(PATH)==rev,'Use ver_cena antes de editar. A cena pode ter mudado.')
    if name=='base_fogo':
        check(rev=='-','A cena já contém objetos. Edite com modelar.')
        j.gate()
        j.seen[PATH]=store(scene.geo.ember(),rev)
        j.changed_scene=True
        return 'Base criada. 12032 faces. Use ver_cena e personalize.'
    if name=='modificar_blender':
        j.current='Blender real · aplicando modificadores'
        obj=bake(obj,json.loads(a['lote']))
        j.gate()
        j.seen[PATH]=store(obj,rev)
        j.changed_scene=True
        return 'Blender executado. Malhas salvas e atualizadas no estúdio.'
    updates=json.loads(a.get('objetos','[]'))
    remove=json.loads(a.get('remover','[]'))
    check(isinstance(updates,list) and isinstance(remove,list) and len(updates)<=160)
    parts={o['name']:o for o in obj['objects']}
    for key in remove:
        check(key in parts,'Objeto desconhecido.')
        del parts[key]
    for item in updates:
        key=item['name']
        check(isinstance(key,str) and key.strip() and len(key)<=48,'Informe um nome curto.')
        parts[key]={**parts.get(key,{}),**item}
    j.gate()
    j.seen[PATH]=store(dict(objects=list(parts.values())),rev)
    j.changed_scene=True
    return f'Cena salva em {PATH}. {len(parts)} objetos. {sum(len(x["faces"]) for x in scene.meshes(scene.validate(dict(objects=list(parts.values())))))}/26000 faces.'
def atomic(file,data):
    with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as f:f.write(js(data).encode())
    os.replace(f.name,file)
def start(control):
    global active,message
    enabled()
    exe=engines.engine()
    check(exe,'Execute lume install blender antes de abrir o editor completo.')
    guest=exe=='debian'
    screen=os.environ.get('DISPLAY') or ':1'
    if guest:
        import re
        check(re.fullmatch(r':[0-9]{1,3}',screen),'Use DISPLAY=:1.')
        sock=Path(os.environ['PREFIX'])/'tmp'/'.X11-unix'/('X'+screen[1:])
        check(sock.is_socket(),'Inicie Termux:X11 com termux-x11 :1 & e abra o aplicativo.')
    active=pr.current()
    directory=Path(tempfile.mkdtemp(dir=v.PRIVATE,prefix='studio-'))
    with zipfile.ZipFile(sys.argv[0]) as z:(directory/'live.py').write_bytes(z.read('live.py'))
    root='/mnt' if guest else str(directory)
    cmd=([engines.binary('proot-distro'),'login','lume-3d','--isolated','--bind',str(sock.parent)+':/tmp/.X11-unix','--bind',str(directory)+':/mnt','--','env','DISPLAY='+screen,'LIBGL_ALWAYS_SOFTWARE=1','LP_NUM_THREADS=2','/usr/bin/blender'] if guest else [exe])
    cmd+=['--factory-startup','--disable-autoexec','-t','2','-P',root+'/live.py','--',root]
    env={k:os.environ[k] for k in ['PATH','HOME','PREFIX','TMPDIR','TERM','ANDROID_ROOT','ANDROID_DATA','LD_LIBRARY_PATH','PROOT_TMP_DIR','XAUTHORITY','LANG','XDG_RUNTIME_DIR'] if k in os.environ}
    env['DISPLAY']=screen
    proc=subprocess.Popen(cmd,cwd=directory,env=env,stdin=subprocess.DEVNULL)
    message='Abrindo Blender…'
    def sync():
        global message
        last=None
        current=None
        chat=''
        previous=''
        while proc.poll() is None:
            time.sleep(.65)
            try:
                with control:
                    if pr.current()!=active:
                        message='Sincronização pausada · projeto diferente'
                        if (directory/'request.json').exists():(directory/'request.json').unlink()
                        if previous!=message:
                            atomic(directory/'status.json',message)
                            previous=message
                        continue
                    enabled()
                    req=directory/'request.json'
                    if req.is_file() and not req.is_symlink() and req.stat().st_size<24000:
                        text=json.loads(req.read_bytes())
                        req.unlink()
                        try:
                            check(not current or current.done,'Uma solicitação já está em andamento.')
                            check(isinstance(text,str) and 0<len(text)<=3000)
                            j=job(chat,text)
                            hub.launch(j)
                            current=j
                            chat=j.chat
                        except Exception:
                            atomic(directory/'status.json','Confira o perfil e a tarefa no painel do Lume.')
                    rev,obj=load(last)
                if rev!=last:
                    atomic(directory/'scene.json',dict(rev=rev,parts=scene.meshes(obj)))
                    last=rev
                if current:
                    status=(current.t['error'] or current.t['answer'] or 'Pronto') if current.done else current.current
                    if status!=previous:
                        atomic(directory/'status.json',status[:240])
                        previous=status
                message='Blender conectado' if (directory/'ready').exists() else 'Abrindo Blender…'
            except Exception:message='Cena inválida ou sincronização pausada'
        message='Blender fechado · confira o Termux'
    threading.Thread(target=sync,daemon=True).start()

def bake(obj,batch):
    check(isinstance(batch,list) and 1<=len(batch)<=16)
    limits=dict(bevel=(.0001,100),subdivide=(1,2),smooth=(1,8),twist=(-720,720),bend=(-360,360),taper=(-2,2),solidify=(.0001,100),decimate=(.1,1))
    items={x['name']:x for x in obj['objects']}
    selected={}
    cost=0
    for entry in batch:
        check(type(entry)==dict and 2<=len(entry)<=5)
        key=entry.get('name')
        check(key in items and key not in selected,'Nome inexistente ou repetido.')
        m=scene.geometry(items[key])
        ops=[]
        weight=sum(len(f)-2 for f in m['faces'])
        for op,val in entry.items():
            if op=='name':continue
            check(op in limits and type(val) in (int,float) and limits[op][0]<=val<=limits[op][1],'Modificador inválido.')
            if op in ('subdivide','smooth'):check(type(val)==int)
            weight*=4**val if op=='subdivide' else 15 if op=='bevel' else 4 if op=='solidify' else 1
            ops.append((op,val))
        cost+=weight
        check(cost<=60000,'Reduza a subdivisão ou o lote.')
        selected[key]=dict(m,ops=ops)
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
        d=Path(tmp)
        (d/'malhas.json').write_text(js(list(selected.values())))
        (d/'gerar.py').write_bytes(scene.driver())
        cooked=json.loads(engines.render(d,'bake'))
    check(len(cooked)==len(selected))
    for key,data in zip(selected,cooked):
        old=items[key]
        items[key]=dict(name=key,type='mesh',points=data['points'],faces=data['faces'],color=old['color'],smooth=True,metal=old['metal'],rough=old['rough'],glow=old['glow'])
    return scene.validate(dict(objects=list(items.values())))

def finish(j):
    j.gate()
    enabled()
    rev,obj=load()
    check(j.seen.get(PATH)==rev,'Cena mudou. Exporte manualmente.')
    j.current='Blender real · gerando arquivo .blend'
    raw=scene.generate(obj,'blend')
    j.gate()
    check(load(rev)[0]==rev,'Cena mudou durante a exportação.')
    dest='Estudio-'+j.id[:10]+'.blend'
    v.write(dest,raw,'-')
    hub.attach(j,dest,'Blender · cena editável')
    j.event('Blender executado',dest)
