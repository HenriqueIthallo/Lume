"""Rotinas opt-in. Usar sob o mesmo bloqueio da troca de projeto."""
import time,os,hashlib,threading
import projects as pr, vault as v, gateway as g, queuehub as hub, commands, agent
from vault import check

def key():return pr.setting('brasa4')
def state():
    return v.get(key(),dict(mode='off',minutes=30,prompt='',remaining=0,due=0,inbox=[],unread=0))
def identity(p):
    return hashlib.sha256(v.js([p[k] for k in ('name','base','model','auth')]).encode()).hexdigest()
def note(d,text,chat=''):
    d['inbox']=([dict(time=int(time.time()),text=text,chat=chat)]+d['inbox'])[:20]
    d['unread']=min(20,d['unread']+1)

def scan():
    check(pr.settings()['rights'].get('read',True),'Leitura desativada.')
    result={}
    for item in v.files():
        path=item['path']
        if not commands.permitted(path):continue
        try:
            with v.parent(path) as (fd,n):
                st=os.stat(n,dir_fd=fd,follow_symlinks=False)
                if v.regular(st):result[hashlib.sha256(path.encode()).hexdigest()]=[st.st_size,st.st_mtime_ns]
        except OSError:continue
    return result

def review(prompt,p):
    p=dict(p,steps=min(p['steps'] or 4,4),limit=min(p['limit'],4096))
    j=agent.Job('','Brasa · revisão somente leitura. Informe evidências e próximos passos. '+prompt,'read',False,profile=p)
    j.role='Brasa'
    j.tools=[t for t in j.tools if t['function']['name'] in ('listar','ler','buscar','validar_json')]
    j.names={t['function']['name'] for t in j.tools}
    return j

def api(x):
    d=state()
    action=x.get('action','status')
    now=int(time.time())
    if action=='save':
        minutes=int(x['minutes'])
        mode=x['mode']
        check(minutes in (5,15,30,60,180,720,1440) and mode in ('local','ai'))
        prompt=pr.sanitized(x.get('prompt','').strip()[:800]) if mode=='ai' else ''
        p=g.config()
        if mode=='ai':
            check(x.get('confirm') is True and prompt and x.get('profile')==identity(p),'Confirme novamente o provedor e a rotina.')
            check(p['key'] or p['auth']=='Nenhuma','Conecte o provedor.')
        d.update(mode=mode,minutes=minutes,prompt=prompt,remaining=6 if mode=='ai' else 0,
                 due=now+minutes*60,provider=identity(p),snapshot=scan())
    elif action=='off':d.update(mode='off',due=0,prompt='',remaining=0,snapshot={})
    elif action=='seen':d['unread']=0
    elif action=='clear':d.update(inbox=[],unread=0)
    elif action in ('now','tick'):
        if action=='tick' and (d['mode']=='off' or now<d['due'] or hub.running(pr.current())):return
        new=scan()
        old=d.get('snapshot',{})
        a,b=new.keys(),old.keys()
        count=sum(new[k]!=old[k] for k in a&b)
        changed=a!=b or count
        if action=='now' or changed:
            note(d,f'{len(new)} arquivos · {len(a-b)} novos · {count} alterados · {len(b-a)} removidos')
        d.update(snapshot=new,due=now+d['minutes']*60)
        if d['mode']=='ai':
            p=g.config()
            if identity(p)!=d['provider']:
                d.update(mode='off',remaining=0)
                note(d,'Rotina pausada. O perfil ou o modelo mudou.')
            elif d['remaining'] and (changed or action=='now'):
                d['remaining']-=1
                if not d['remaining']:d['mode']='off'
                v.put(key(),d)
                try:
                    task=hub.launch(review(d['prompt'],p))
                    note(d,'Abrir revisão · '+p['name'],task['chat'])
                except Exception:
                    d['mode']='off'
                    note(d,'Revisão pausada. Confira o perfil e as permissões.')
        elif changed and action=='tick' and os.environ.get('LUME_ANDROID')=='1':
            hub.notify(None,'Brasa · alterações no projeto')
    elif action!='status':raise v.Notice('Ação desconhecida.')
    if action!='status':v.put(key(),d)
    return dict({k:t for k,t in d.items() if k not in ('snapshot','provider')},profile=identity(g.config()))

def loop(lock):
    while True:
        time.sleep(20)
        with lock:
            try:api({'action':'tick'})
            except Exception:
                try:
                    d=state()
                    if d['mode']!='off':
                        d['mode']='off'
                        note(d,'Rotina pausada. Verifique a pasta e as permissões.')
                        v.put(key(),d)
                except Exception:pass
