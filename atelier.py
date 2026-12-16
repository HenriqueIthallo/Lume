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
    if 'scene' in x:store(x['scene'],x['hash'])
    rev,obj=load(x.get('known'))
    out=dict(hash=rev,desktop=message if active==pr.current() else '')
    if x.get('known')!=rev:
        out.update(scene=obj,parts=scene.meshes(obj))
    return out
def job(chat,text):
    import agent
    enabled()
    j=agent.Job(chat,text,'auto',False)
    j.role=j.t['role']='Blender'
    j.tools=specs()
    j.names={'ver_cena','modelar'}
    j.p['steps']=min(j.p.get('steps') or 16,16)
    return j
def specs():
    import agent
    return [agent.spec('ver_cena','Leia os objetos atuais e a versão da cena.'),
        agent.spec('modelar','Salve e exiba alterações parciais por nome. Preserve os demais. Posições e tamanhos XYZ, rotação em graus. Z para cima.',
        objetos='Array JSON em texto. Exemplo [{"name":"Base","type":"box","pos":[0,0,0],"size":[1,1,1],"rot":[0,0,0],"color":"#2288ff"}]. Tipos box, cylinder, cone, sphere, torus ou mesh com points e faces. Para alterar use nome existente e campos modificados.',
        remover='Array JSON em texto com nomes a remover ou []')]
def tool(j,name,a):
    enabled()
    rev,obj=load()
    if name=='ver_cena':
        j.seen[PATH]=rev
        if rev=='-':return 'Cena nova e vazia. Estudio.json será criado na primeira chamada a modelar. Use o pedido do histórico para começar.'
        return js([{k:v for k,v in o.items() if k not in ('faces','points')} for o in obj['objects']])
    check(j.seen.get(PATH)==rev,'Use ver_cena antes de editar. A cena pode ter mudado.')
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
    return f'Cena salva em {PATH}. {len(parts)} objetos.'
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
