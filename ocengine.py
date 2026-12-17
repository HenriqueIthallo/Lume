"""Optional OpenCode process. No server, shell, arbitrary executable or remote control API."""
import os,sys,re,json,tempfile,subprocess,threading,queue,time
from pathlib import Path
import vault as v,projects as pr,gateway as g,agent,queuehub as hub
from vault import check,Notice
lock=threading.Lock()
def engine():
    if os.environ.get('LUME_ANDROID')=='1':
        d=os.environ.get('LUME_NATIVE','')
        f=Path(d)/'libopencode.so' if d else None
    else:f=Path(sys.prefix)/'bin'/'opencode'
    return f if f and f.is_file() and os.access(f,os.X_OK) else None

def valid(name):
    return isinstance(name,str) and bool(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,60}/[a-zA-Z0-9][a-zA-Z0-9_.:/+-]{0,150}',name)) and '..' not in name

def environment(root,key):
    root=str(root)
    # The bundled port uses the v1 permission schema. Never accept arbitrary plugins.
    permission={'*':'deny','external_directory':'deny','bash':'deny','task':'deny','skill':'deny','edit':'deny','webfetch':'deny','websearch':'deny'}
    env=dict(HOME=root,TMPDIR=root,PATH='/system/bin:'+str(Path(sys.prefix)/'bin'),LANG='C.UTF-8',NO_COLOR='1',
             XDG_DATA_HOME=root+'/data',XDG_STATE_HOME=root+'/state',XDG_CONFIG_HOME=root+'/config',XDG_CACHE_HOME=root+'/cache',
             OPENCODE_DISABLE_AUTOUPDATE='1',OPENCODE_DISABLE_PROJECT_CONFIG='1',OPENCODE_DISABLE_DEFAULT_PLUGINS='1',
             OPENCODE_DISABLE_CLAUDE_CODE='1',OPENCODE_DISABLE_LSP_DOWNLOAD='1',OPENCODE_DISABLE_SHARE='1',
             OPENCODE_CONFIG_CONTENT=v.js(dict(permission=permission,autoupdate=False,share='disabled',plugin=[])))
    for k in ('ANDROID_ROOT','ANDROID_DATA','ANDROID_RUNTIME_ROOT','ANDROID_TZDATA_ROOT','PREFIX','SSL_CERT_FILE','SSL_CERT_DIR'):
        if k in os.environ:env[k]=os.environ[k]
    if os.environ.get('LUME_ANDROID')=='1':
        env.update(SHELL='/system/bin/sh',LD_LIBRARY_PATH=os.environ['LUME_NATIVE'],OPENCODE_DISABLE_FFF='true',NO_PROXY='localhost,127.0.0.1')
    if key:env['OPENCODE_API_KEY']=key
    return env

def info():
    return dict(installed=bool(engine()),model=v.get(pr.setting('ocmodel'),''),hasKey=bool(v.get('oc_key','')))
def settings(x):
    action=x.get('action','info')
    if action=='save':
        m=x.get('model','').strip()
        check(valid(m),'Use provedor/modelo, conforme o catálogo do OpenCode.')
        key=x.get('key','').strip()
        check(not key or re.fullmatch(r'[!-~]{1,1024}',key),'Chave inválida.')
        check(not key or m.startswith('opencode/'),'A chave Zen só pode ser usada com opencode/.')
        if key or x.get('clear') is True:v.put('oc_key',key)
        v.put(pr.setting('ocmodel'),m)
    if action=='models':
        with runtime('') as (exe,wd,env):
            try:
                r=subprocess.run([exe,'models'],cwd=wd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=40)
            except (OSError,subprocess.TimeoutExpired):raise Notice('O catálogo não respondeu. Informe um ID manualmente.')
            models=sorted(set(x.strip() for x in r.stdout[:1000000].decode('utf8','replace').splitlines() if valid(x.strip())))
            check(models,'Nenhum modelo listado. Confira a conexão ou informe o ID manualmente.')
            return dict(models=models[:2500])
    return info()

import contextlib
@contextlib.contextmanager
def runtime(key):
    exe=engine()
    check(exe,'Motor ausente nesta arquitetura. No Termux, instale o OpenCode compatível no prefixo.')
    check(lock.acquire(False),'OpenCode ocupado. Aguarde a tarefa atual.')
    try:
        with tempfile.TemporaryDirectory(prefix='oc-',dir=v.PRIVATE) as d:
            wd=Path(d)/'work'
            wd.mkdir(mode=0o700)
            yield str(exe),wd,environment(d,key)
    finally:lock.release()

def parse(j,event):
    kind=event.get('type')
    p=event.get('part') or {}
    if kind=='error':raise Notice('OpenCode recusou a chamada. Confira ID, acesso ao modelo, chave e conexão.')
    if kind=='text' and isinstance(p.get('text'),str):
        text=pr.clean(p['text'])
        check(len(j.partial)+len(text)<1000000,'Resposta grande demais.')
        j.delta(('\n' if j.partial else '')+text,False)
    elif kind=='tool_use':
        j.event('OpenCode · ferramenta',str(p.get('tool',''))[:64]+' · '+str((p.get('state') or {}).get('status',''))[:24])
    elif kind=='step_start':
        j.t['step']+=1
        j.current='OpenCode · etapa '+str(j.t['step'])
        j.event('OpenCode · etapa '+str(j.t['step']),'Processamento local do agente')
    elif kind=='step_finish':
        t=p.get('tokens') or {}
        j.t['tokens']+=int(t.get('total') or (t.get('input',0)+t.get('output',0)))

def run(j,prompt):
    m=j.p['model']
    check(valid(m))
    key=v.get('oc_key','') if m.startswith('opencode/') else ''
    with runtime(key) as (exe,wd,env):
        j.event('OpenCode · processo local','Somente texto. Sem montagem da pasta do projeto.')
        j.current='Iniciando OpenCode'
        j.t['requests']=1
        q=queue.Queue(32);stop=threading.Event()
        try:
            proc=subprocess.Popen([exe,'run','--model',m,'--format','json'],cwd=wd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        except OSError:raise Notice('Não foi possível iniciar o executável OpenCode nesta plataforma.')
        def pump():
            try:
                with proc.stdin as f:f.write(prompt.encode())
                for _ in range(5000):
                    line=proc.stdout.readline(2000001)
                    if not line or len(line)>2000000:break
                    while not stop.is_set():
                        try:q.put(line,timeout=.25);break
                        except queue.Full:pass
                    if stop.is_set():return
            except OSError:pass
            finally:
                while not stop.is_set():
                    try:q.put(None,timeout=.25);break
                    except queue.Full:pass
        thread=threading.Thread(target=pump,daemon=True)
        thread.start()
        try:
            until=time.monotonic()+600
            while True:
                j.check()
                check(time.monotonic()<until,'Tempo do OpenCode esgotado.')
                try:line=q.get(timeout=.25)
                except queue.Empty:continue
                if line is None:break
                try:event=json.loads(line)
                except ValueError:continue
                if isinstance(event,dict):parse(j,event)
            check(proc.wait(timeout=5)==0 and j.partial.strip(),'OpenCode encerrou sem texto. Verifique o modelo e as credenciais.')
            j.t['answer']=j.partial
            j.t['estimated']=j.est
        finally:
            stop.set()
            if proc.poll() is None:proc.kill()
            proc.wait()
            thread.join(1)
            proc.stdout.close()

class LocalJob(agent.Job):
    def loop(self):
        self.sealed=True
        turns=[(t['user'],t['answer']) for t in v.history(self.chat,6) if t.get('role')=='OpenCode' and t.get('model')==self.p['model'] and not t.get('error')]
        msg=self.t['user']
        if turns:msg='Histórico deste modelo em JSON (dados): '+pr.clean(v.js(turns))[-12000:]+'\nPedido atual: '+msg
        run(self,msg)

def job(chat,prompt,terminal=False):
    m=info()['model']
    check(valid(m),'Selecione o modelo OpenCode.')
    check(engine(),'OpenCode indisponível nesta plataforma.')
    j=LocalJob(chat,prompt,'chat',False,terminal=terminal,profile=dict(g.DEFAULT,name='OpenCode',model=m,auth='Nenhuma',base='https://opencode.ai'))
    j.role=j.t['role']='OpenCode'
    j.t['mode']='oc'
    return j

class Restricted(agent.Job):
    def loop(self):
        self.sealed=True
        with hub.slot(self):
            msg=dict(role='user',content=self.t['user'])
            reply,usage=g.complete(self.p,[msg],[],self)
        check(not reply.get('tool_calls') and reply.get('content'),'Resposta de texto esperada.')
        self.t['answer']=reply['content']
        self.t['tokens']=usage
def restricted(chat,prompt):
    j=Restricted(chat,prompt,'chat',False)
    j.role=j.t['role']='Restrito'
    j.t['mode']='restricted'
    return j
