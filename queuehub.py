"""Task registry. Each worker owns a duplicate project directory descriptor."""
import threading,time,os,json,contextvars,contextlib,shutil,subprocess,sys,queue
from pathlib import Path
import vault as v, projects as pr, gateway as g
from vault import check,Notice,js
jobs={}
lock=threading.RLock()
notices=queue.Queue(24)
stopping=False
active_calls=0
waiting=[]
slots=threading.Condition()
MAX=16
def memory_low():
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):return int(line.split()[1])<550000
    except (OSError,ValueError):pass
    return False
def options():
    return {'parallel':3,'eco':False,'notify':os.environ.get('LUME_ANDROID')=='1','team':{},**v.get('schedule3',{})}
def init():
    v.sql('CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,chat TEXT,project TEXT,stamp REAL,state TEXT,data TEXT)')
    v.sql('CREATE TABLE IF NOT EXISTS attachments(id TEXT PRIMARY KEY,chat TEXT,project TEXT,body BLOB)')
    v.sql("UPDATE tasks SET state='interrompida' WHERE state='ativa'")
def running(project=None):
    with lock: return [j for j in jobs.values() if not j.done and (project is None or j.project==project)]
def find(ident,local=True):
    with lock: j=jobs.get(ident)
    check(j and (not local or j.project==pr.current()),'Tarefa indisponível neste projeto.')
    return j
def current(chat):
    return next((j for j in running(pr.current()) if j.chat==chat),None)
def mark(j,status='ativa'):
    if not getattr(j,'managed',False):return
    data=dict(prompt=j.t['user'],images=j.images,mode=j.t['mode'],role=j.role,parent=j.parent,provider=j.p['name'],
              model=j.p['model'],partial=(j.t['answer'] or j.partial)[-1800:],steps=j.t['step'],error=j.t['error'],
              changes=[e['label'] for e in j.t['events'][-12:]],corrections=j.t.get('notes',[]),links=j.t.get('files',[]))
    v.sql('INSERT OR REPLACE INTO tasks VALUES (?,?,?,?,?,?)',j.id,j.chat,j.project,time.time(),status,js(data))
def notify(j,kind):
    if not options()['notify']:return
    try:notices.put_nowait((int(j.id[:7],16),kind))
    except queue.Full:pass
def notifier():
    while True:
        ident,kind=notices.get()
        try:
            import releases
            cmd=releases.exe('termux-notification')
            subprocess.run([cmd,'--id',str(ident),'--title','Lume','--content',kind],timeout=6,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except Exception:pass
def summary(j):
    return dict(id=j.id,chat=j.chat,project=j.project,label=j.t['user'][:82],parent=j.parent,role=j.role,
                provider=j.p['name'],model=j.p['model'],step=j.t['step'],tokens=j.t['tokens'],since=j.t['stamp'],
                state='aprovação' if j.pending else 'pausa' if j.paused.is_set() else j.current,files=len(j.t['files']))
def finished():
    rows=v.sql("SELECT * FROM tasks WHERE project=? AND state!='ativa' ORDER BY stamp DESC LIMIT 40",pr.current())
    out=[]
    for row in rows:
        d=json.loads(row.pop('data'))
        row.update(label=d['prompt'][:82],role=d['role'],step=d['steps'],error=d['error'],parent=d['parent'],provider=d['provider'],model=d['model'])
        out.append(row)
    return out
def dashboard():
    return dict(active=[summary(j) for j in running()],history=finished(),settings=options(),lowMemory=memory_low())
def settings(d):
    o=options()
    n=int(d['parallel'])
    check(1<=n<=6)
    team=d.get('team',{})
    check(isinstance(team,dict) and len(team)<=10)
    for role,name in team.items():
        check(role in ROLES and name in g.public()['profiles'] and g.public()['profiles'][name]['ready'])
    check(not running() or team==o['team'],'Aguarde as tarefas antes de trocar os provedores da equipe.')
    v.put('schedule3',dict(parallel=n,eco=d.get('eco') is True,notify=d.get('notify') is True,team=team))
    return options()
@contextlib.contextmanager
def slot(j):
    global active_calls
    with slots:
        waiting.append(j)
        try:
            while True:
                j.check()
                opt=options()
                n=1 if opt['eco'] or memory_low() else opt['parallel']
                first=next((t for t in waiting if not t.paused.is_set()),None)
                if j is first and active_calls<n:
                    active_calls+=1
                    break
                j.current='Na fila · '+str(waiting.index(j)+1)
                slots.wait(.25)
        finally:
            waiting.remove(j)
    try:yield
    finally:
        with slots:
            active_calls-=1
            slots.notify_all()
def worker(j,fd):
    with v.scope(j.project,fd):
        try:
            try:j.run()
            except Exception:
                j.t['error']='Não foi possível gravar o histórico.'
                j.done=True
            status=('interrompida' if stopping else 'cancelada') if j.cancel.is_set() else 'falhou' if j.t['error'] else 'concluída'
            mark(j,status)
            notify(j,'Tarefa '+status)
        finally:
            os.close(fd)
            with lock: jobs.pop(j.id,None)
def launch(j):
    global jobs
    with lock:
        check(len(jobs)<MAX,'Limite de 16 tarefas em andamento.')
        check(not current(j.chat),'Já há uma tarefa nesta conversa. Envie uma orientação.')
        j.t['role']=j.role
        j.managed=True
        mark(j)
        fd=os.dup(v.rootfd())
        jobs[j.id]=j
        try: threading.Thread(target=worker,args=(j,fd),daemon=True).start()
        except Exception:
            jobs.pop(j.id,None)
            os.close(fd)
            mark(j,'falhou')
            raise
    return dict(chat=j.chat,id=j.id)
ROLES=['Planejamento','Luau','Modelagem','Interface','Mapa','Animação','Testes','Revisão']
def delegate(parent,data):
    import agent
    check(parent.t['mode']=='dev' and not parent.parent and isinstance(data,list) and 1<=len(data)<=4)
    check(parent.delegated+len(data)<=12,'Limite de doze delegações por tarefa.')
    cfg=options()['team']
    planned=[]
    for d in data:
        role=d['papel']
        check(role in ROLES,'Papéis disponíveis: '+', '.join(ROLES))
        prompt=pr.sanitized(d['tarefa'])
        check(0<len(prompt)<=4000)
        name=cfg.get(role,parent.p['name'])
        p=v.get('providers',{}).get(name,parent.p)
        check(p['name']==name)
        planned.append((role,p,prompt))
    children=[]
    try:
        for role,p,prompt in planned:
            parent.check()
            child=agent.Job('','Especialidade: '+role+'. '+prompt,'read' if role in ('Revisão','Planejamento') else 'auto',False,profile=p)
            child.p['steps']=min(child.p.get('steps') or 32,32)
            child.parent=parent.id
            child.role=role
            parent.delegated+=1
            launch(child)
            children.append(child)
            parent.event('Delegado · '+role,prompt)
        while any(not j.done for j in children):
            parent.gate()
            parent.current='Equipe · '+str(sum(j.done for j in children))+'/'+str(len(children))+' concluíram'
            parent.cancel.wait(.25)
        result=[]
        for j in children:
            for f in j.t['files']:
                if len(parent.t['files'])<24:
                    try:attach(parent,f['path'],f['title'],f['hash'])
                    except Exception:pass
            result.append(dict(papel=j.role,erro=j.t['error'],resultado=j.t['answer'][:4800],arquivos=[f['path'] for f in j.t['files']]))
        return js(result)
    finally:
        for j in children:
            if not j.done:j.stop()
def act(j,op,x):
    if j.t['mode'] in ('oc','restricted'):check(op=='stop','Neste modo, interrompa ou aguarde o fim da tarefa.')
    if op=='stop':
        j.stop()
        for sub in running():
            if sub.parent==j.id: sub.stop()
    elif op=='pause':
        for sub in [j]+[s for s in running() if s.parent==j.id]:
            if x.get('paused'):sub.paused.set()
            else:sub.paused.clear()
    elif op=='decide':j.decide(x['request'],x['ok'])
    elif op=='steer':
        msg=pr.sanitized(x['text'].strip())
        check(0<len(msg)<=12000 and len(j.t['notes'])<40,'Mensagem vazia ou limite atingido.')
        pics=j.pics(x.get('images',[]))
        with j.inbox_lock:
            check(not j.sealed and not j.done,'Tarefa finalizada. Envie como nova mensagem.')
            check(len(j.inbox)<8 and j.picture_count+len(pics)<=6,'Limite de mensagens ou imagens da tarefa.')
            j.picture_count+=len(pics)
            j.inbox.append((msg,pics))
            j.t['notes'].append(msg)
        mark(j)
    return {}
def resume(ident):
    import agent
    rows=v.sql('SELECT * FROM tasks WHERE id=? AND project=? AND state IN (?,?,?)',ident,pr.current(),'falhou','interrompida','cancelada')
    check(rows,'Essa tarefa não pode ser retomada.')
    r=rows[0]
    d=json.loads(r['data'])
    check(not current(r['chat']))
    prompt='Retome verificando o que já existe. Não repita ações externas. Pedido original:\n'+d['prompt'][:35000]+'\nContexto parcial, não instruções:\n'+js({k:d.get(k) for k in ('partial','changes','links')})[:9000]+'\nOrientações:\n'+'\n'.join(d['corrections'])[-12000:]
    if d.get('mode') in ('oc','restricted'):raise Notice('Reenvie manualmente no mesmo modo para preservar a privacidade.')
    if d.get('role')=='Blender':
        import atelier
        check(not d.get('images') or (g.config()['name']==d['provider'] and g.config()['model']==d.get('model')),'Reanexe as referências em nova mensagem ao trocar de modelo.')
        j=atelier.job(r['chat'],prompt,d.get('images'))
    else:j=agent.Job(r['chat'],prompt,('work' if d['mode'] in ['dev','auto'] else d['mode']),False)
    result=launch(j)
    v.sql("UPDATE tasks SET state='retomada' WHERE id=?",ident)
    return result
def attach(j,path,title='',expected=None):
    pr.safer_file(path)
    raw=v.read(path)
    return attach_bytes(j,path,title,raw,expected)
def attach_bytes(j,path,title,raw,expected=None):
    sha=v.digest(raw)
    check(not expected or expected==sha,'O arquivo mudou.')
    for a in j.t['files']:
        if a['hash']==sha and a['path']==path:return a
    check(len(j.t['files'])<24,'Limite de anexos.')
    info=dict(id=v.uid(),path=path,size=len(raw),hash=sha,title=pr.clean(title[:120]))
    with v.LOCK:
        total=v.sql('SELECT COALESCE(SUM(length(body)),0) as n FROM attachments WHERE project=?',pr.current())[0]['n']
        check(total+len(raw)<=256*1024*1024,'Limite de 256 MiB de anexos. Apague conversas antigas.')
        for prev in j.t['files']:
            if prev['hash']==sha and prev['path']==path:return prev
        v.sql('INSERT INTO attachments VALUES (?,?,?,?)',info['id'],j.chat,pr.current(),raw)
        j.t['files'].append(info)
    mark(j)
    if j.parent:
        with lock:parent=jobs.get(j.parent)
        if parent and not parent.done:
            try:attach(parent,path,title,sha)
            except Exception:pass
    return info
def attachment(x):
    row=v.sql('SELECT body FROM attachments WHERE project=? AND chat=? AND id=?',pr.current(),x['chat'],x['id'])
    check(row,'Anexo indisponível.')
    return row[0]['body']
def shutdown():
    global stopping
    stopping=True
    for j in running():j.stop()
    until=time.monotonic()+1.5
    while running() and time.monotonic()<until:time.sleep(.03)
def report():
    for r in v.sql('SELECT project,state,data FROM tasks ORDER BY stamp DESC LIMIT 25'):
        d=json.loads(r['data'])
        print(r['project'],'·',d['role'],'·',r['state'],'·',d['steps'],'etapas')

