"""Lume · Python zip application for Termux."""
import sys,os,stat,shutil,shlex,zipfile,tempfile,subprocess,secrets,threading,json,base64,time,fcntl,getpass
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import vault as v, gateway as g, agent, rate, extension, projects as pr, releases
from vault import check,Notice,js

import brasa,ocengine
APP=Path(sys.argv[0]).absolute()
def install():
    prefix=Path(os.environ.get('PREFIX',sys.prefix))
    binary=prefix/'bin'/'lume-lab'
    check(not binary.is_symlink() and (not binary.exists() or b'# Lume launcher' in binary.read_bytes()[:300]),'Já existe outro comando lume.')
    check(not v.PRIVATE.is_symlink() and not v.WORK.is_symlink(),'Instalação bloqueada. Pasta com link.')
    v.PRIVATE.mkdir(exist_ok=True,mode=0o700)
    dest=v.PRIVATE/'lume.pyz'
    with zipfile.ZipFile(APP) as z:
        check(z.testzip() is None,'Pacote corrompido.')
    def atomic(file,data):
        with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as f:
            f.write(data)
        os.chmod(f.name,0o700)
        os.replace(f.name,file)
    blob=APP.read_bytes()
    releases.audited(blob)
    releases.check_runtime()
    if len(sys.argv)>2:releases.track(sys.argv[2])
    if dest.is_file() and dest.read_bytes()!=blob:
        atomic(v.PRIVATE/'previous.pyz',dest.read_bytes())
    atomic(dest,blob)
    shell=prefix/'bin'/'sh'
    if not shell.exists(): shell=Path('/bin/sh')
    atomic(binary,(f'#!{shell}\n# Lume launcher\nexec {shlex.quote(sys.executable)} -I {shlex.quote(str(dest))} "$@"\n').encode())
    print('Lume Lab instalado. Digite lume-lab.')

import queuehub as hub, atelier
control=threading.RLock()
token=secrets.token_urlsafe(32)
def status():
    active=hub.running(pr.current())
    return dict(oc=ocengine.info(),mobile=os.environ.get('LUME_ANDROID')=='1',unread=brasa.state()['unread'],dark=v.get('dark4',None),**g.public(),**pr.settings(),version=releases.VERSION,desktop=atelier.active==pr.current(),recent=pr.recent(),follow=v.get("follow_chat",False),quota=rate.meter(g.config()),chats=v.chats(),running=active[0].chat if active else '',roles=hub.ROLES)
def api(op,x):
    path=x.get('path','')
    chat=x.get('chat','')
    if op=='status': return status()
    if op=='ocLicense':
        with zipfile.ZipFile(APP) as archive:return archive.read('OPENCODE-LICENSE.txt').decode()
    if op=='oc':return ocengine.settings(x)
    if op=='brasa':
        with control:return brasa.api(x)
    if op=='theme':v.put('dark4',x.get('dark') is True);return {}
    if op=='poll':
        job=hub.current(chat)
        return dict(**job.state(),quota=rate.meter(job.p)) if job else {}
    if op=='quota': return rate.meter(g.config())
    if op=='dashboard':return hub.dashboard()
    if op=='options':return hub.settings(x)
    if op=='attachment':return hub.attachment(x)
    if op in ('stop','decide','pause','steer'):return hub.act(hub.find(x['id']),op,x)
    if op=='resume':return hub.resume(x['id'])
    if op=='follow':
        v.put('follow_chat',x.get('value') is True)
        return {}
    if op=='fresh':
        pr.new_session()
        return status()
    if op=='atelier':return atelier.api(x)
    if op=='start':
        if x.get('mode') in ('oc','restricted'):
            check(not x.get('images') and not x.get('web') and not x.get('studio'),'Neste modo, envie apenas texto. Desative Web e o estúdio.')
            check(not chat or not hub.current(chat),'Conversa ocupada.')
            launch=ocengine.job if x['mode']=='oc' else ocengine.restricted
            return hub.launch(launch(chat,x['prompt']))
        if x.get('studio') is True:
            check(not chat or not hub.current(chat),'Conversa ocupada.')
            return hub.launch(atelier.job(chat,x['prompt'],x.get('images')))
        check(not chat or not hub.current(chat),'A conversa já tem uma tarefa.')
        return hub.launch(agent.Job(chat,x['prompt'],x['mode'],x.get('web') is True,x.get('images')))
    if op in ('restore','preferences','configure','importzip','cloud'):
        check(not hub.running(pr.current()),'Aguarde as tarefas deste projeto ou interrompa-as.')
    if op in ('save','remove'):
        check(not any(j.p['name']==x['name'] for j in hub.running()),'Perfil em uso por um agente.')
    if op=='forget':check(not hub.current(chat),'Conversa em andamento.')
    if op=='turns': return v.history(chat,300,ids=True)
    if op=='search_chats':return v.search_chats(x.get('query'))
    if op=='capabilities':return g.capabilities(g.profile(x))
    if op=='effort_test':
        check(x.get('confirm') is True)
        return g.effort_test(g.profile(x))
    if op=='models': return g.models(g.profile(x))
    if op=='files':
        return dict(files=v.files(),edits=v.sql('SELECT path,stamp,after FROM edits WHERE project=? ORDER BY rowid DESC',pr.current()))
    if op=='download': return v.archive() if not path else v.read(path)
    if op=='open':
        a=v.read(path)
        check(len(a)<=512000,'Use o download para arquivos acima de 512 kB.')
        return dict(text=agent.as_text(a),hash=v.digest(a))
    if op in ('generate','headless','repo','mesh','inspect3d','makegame','validate_game','rehearse','probe'):return extension.response(op,x)
    with control:
        if op=='save':
            g.profile(x,True)
            return status()
        if op=='remove':
            db=v.get('providers',{})
            db.pop(x['name'],None)
            v.put('providers',db)
            if v.get('active')==x['name']: v.put('active','SandBase')
            return status()
        if op in ('forget','rename'): check(any(c['id']==chat for c in v.chats()))
        if op=='switch':
            pr.select(x['name'],x.get('create') is True)
            return status()
        if op=='forget':
            v.forget(chat)
            v.sql('DELETE FROM attachments WHERE chat=?',chat)
            v.sql('DELETE FROM tasks WHERE chat=?',chat)
        elif op=='rename':
            check(x['title'].strip())
            v.sql('UPDATE chats SET title=? WHERE id=?',x['title'].strip()[:80],chat)
        elif op=='undo': v.undo(path)
        elif op=='upload': v.write(path,base64.b64decode(x['data'],validate=True),'-')
        elif op=='edit': v.write(path,x['text'].encode(),x['hash'])
        elif op=='delete': v.write(path,None,x['hash'])
        else: return extension.response(op,x)
        return {}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def handle(self):
        self.request.settimeout(20)
        try: super().handle()
        except (ConnectionError,TimeoutError): pass
    def respond(self,code,data,typ='application/json; charset=utf-8'):
        if not isinstance(data,bytes): data=js(data).encode()
        self.send_response(code)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; frame-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
        if typ=='application/octet-stream': self.send_header('Content-Disposition','attachment')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=host: return self.respond(403,{})
        if self.path not in assets: return self.respond(404,{})
        self.respond(200,*assets[self.path])
    def do_POST(self):
        if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
            not secrets.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode()) or
            self.headers.get('Content-Type')!='application/json' or not self.path.startswith('/api/')):
            return self.respond(403,dict(error='Sessão inválida. Use o link atual do Termux.'))
        try:
            self.connection.settimeout(30)
            n=int(self.headers.get('Content-Length',0))
            check(0<n<34000000,'Tamanho inválido.')
            obj=json.loads(self.rfile.read(n))
            check(isinstance(obj,dict),'Requisição inválida.')
            op=self.path[5:]
            if op=='stream':
                target=hub.find(obj.get('id'))
                check(self.headers.get('X-Lume-Project')==base64.b64encode(target.project.encode()).decode())
                try: extension.stream(self,target)
                except (OSError,TimeoutError): pass
                return
            with control:
                scope=self.headers.get('X-Lume-Project')
                if scope and op not in ('status','quota'):
                    check(scope==base64.b64encode(pr.current().encode()).decode(),'Projeto alterado em outra aba. Recarregue.')
                if (op=='oc' and obj.get('action')=='models') or op in ('generate','headless','models','capabilities','effort_test','repo','mesh','inspect3d','cloud','makegame','validate_game','rehearse','probe'):
                    scopefd=os.dup(v.rootfd())
                    scopeproject=pr.current()
                else:
                    scopefd=None
                    r=api(op,obj)
            if scopefd is not None:
                with v.scope(scopeproject,scopefd):
                    try:r=api(op,obj)
                    finally:os.close(scopefd)
            data=r if isinstance(r,bytes) else js(r).encode()
        except Exception as e:
            return self.respond(400,dict(error=agent.explain(e)))
        self.respond(200,data,'application/octet-stream' if isinstance(r,bytes) else 'application/json; charset=utf-8')

def serve(auto,service=None):
    global host,assets
    with zipfile.ZipFile(APP) as z:
        assets={'/':(z.read('index.html'),'text/html; charset=utf-8'),
                '/extra.js':(z.read('extra.js'),'text/javascript; charset=utf-8'),
                '/work.js':(z.read('work.js'),'text/javascript; charset=utf-8'),
                '/ui.js':(z.read('ui.js'),'text/javascript; charset=utf-8'),
                '/ui.css':(z.read('ui.css'),'text/css; charset=utf-8')}
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
        host='127.0.0.1:'+str(srv.server_port)
        link='http://'+host+'/#'+token
        if service is not None:service.ready(link)
        threading.Thread(target=brasa.loop,args=(control,),daemon=True).start()
        if service is None:print('\n  ✳  Lume  /  '+agent.safe(g.config()['name'])+'\n  Abra no navegador do celular. Não compartilhe o link.\n\n  '+link+'\n\n  Ctrl+C encerra o servidor.\n',flush=True)
        opener=Path(sys.prefix)/'bin'/'termux-open-url'
        if auto and opener.is_file():
            try: subprocess.Popen([str(opener),link],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError: pass
        threading.Thread(target=hub.notifier,daemon=True).start()
        try: srv.serve_forever()
        finally:
            hub.shutdown()

def terminal():
    print('Lume · /novo /arquivos /historico /abrir N /modo chat|read|work|auto /cli COMANDO /web /sair')
    mode='auto' if pr.isolated() else 'work'
    web=False
    chat=pr.recent()
    while True:
        s=input(f'\n{mode}{" + web" if web else ""} › ').strip()
        if not s: continue
        if s=='/sair': return
        if s=='/novo':
            print(pr.new_session());chat='';mode='auto';web=False;continue
        if s.startswith('/cli '):
            import commands
            try:print(agent.safe(commands.command(shlex.split(s[5:]))))
            except (Notice,ValueError) as e:print(agent.explain(e))
            continue
        if s=='/arquivos':
            for i in v.files(): print(agent.safe(i['path']),i['size'])
            continue
        if s=='/historico':
            for n,c in enumerate(v.chats(),1): print(n,agent.safe(c['title']))
            continue
        if s.startswith('/abrir '):
            try:
                chat=v.chats()[int(s.split()[1])-1]['id']
                for t in v.history(chat,5): print('›',agent.safe(t['user']),'\n',agent.safe(t['answer'] or t['error']))
            except (IndexError,ValueError): print('Número inválido.')
            continue
        if s in ['/modo read','/modo chat','/modo work','/modo auto']: mode=s.split()[1]; continue
        if s=='/web': web=not web; continue
        try:
            j=agent.Job(chat,s,mode,web,terminal=True)
            chat=j.chat
            j.run()
            print('' if j.phase else agent.safe(j.t['answer']),agent.safe(j.t['error']))
        except Notice as e: print(e)
def main():
    os.umask(0o077)
    cmd=sys.argv[1] if len(sys.argv)>1 else 'web'

    if sys.argv[1:]==['update','status']:return releases.update_status()
    if cmd in ('--help','ajuda','-h'):
        with zipfile.ZipFile(APP) as z: print(z.read('LEIA-ME.md').decode())
        return
    if cmd=='agents' and (v.PRIVATE/'data.sqlite').is_file():
        if cmd=='brasa':return print(agent.safe(js(brasa.api(dict(action='now' if sys.argv[2:]==['scan'] else 'status')))))
        import sqlite3
        v.db=sqlite3.connect('file:'+str(v.PRIVATE/'data.sqlite')+'?mode=ro',uri=True)
        v.db.row_factory=sqlite3.Row
        return hub.report()
    v.PRIVATE.mkdir(exist_ok=True,mode=0o700)
    check(not v.PRIVATE.is_symlink())
    with open(v.PRIVATE/'session.lock','a') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:
            import errno
            if e.errno in (errno.ENOSYS,errno.EOPNOTSUPP):
                try: fcntl.lockf(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except OSError: raise Notice('Não foi possível reservar a sessão privada do Lume.')
            else: raise Notice('Lume já aberto. Use o link do outro terminal ou encerre com Ctrl+C.')
        if cmd=='instalar':return install()
        v.init()
        hub.init()
        if cmd=='opencode':
            args=sys.argv[2:]
            if args==['modelos']:return print('\n'.join(ocengine.settings(dict(action='models'))['models']))
            if args==['chave']:return ocengine.settings(dict(action='save',model=ocengine.info()['model'],key=getpass.getpass('Chave Zen › ')))
            if len(args)==2 and args[0]=='modelo':return ocengine.settings(dict(action='save',model=args[1]))
            if not args:return print('lume-lab opencode modelos | modelo PROVEDOR/ID | chave | TEXTO')
            j=ocengine.job('', ' '.join(args),True)
            j.run()
            if j.t['error']:raise Notice(j.t['error'])
            return
        if cmd=='studio':
            atelier.start(control)
            return serve(True)
        if cmd=='agents':return hub.report()
        if cmd=='brasa':return print(agent.safe(js(brasa.api(dict(action='now' if sys.argv[2:]==['scan'] else 'status')))))
        if cmd=='resume':
            print('Abra Tarefas para revisar e retomar as tarefas interrompidas.')
            return serve(True)
        if cmd in ('install','repair'):
            import engines
            return engines.cli(cmd,sys.argv[2:])
        if cmd in ('web','manual'): serve(cmd=='web')
        elif cmd=='chat': terminal()
        elif cmd=='chave':
            key=getpass.getpass('Chave SandBase (oculta) › ').strip()
            check(key,'Cancelado.')
            g.profile({**g.DEFAULT,'key':key},True)
            print('SandBase configurada na rota gratuita.')
        elif cmd=='limite':
            meter=rate.meter(g.config())
            print(f"Perfil · {meter['used']}/{meter['cap']} nos últimos 60 s · próxima chamada em {meter['wait']} s")
        elif cmd=='qualidade' and len(sys.argv)==3:
            g.profile({**g.config(),'quality':sys.argv[2]},True)
            print('Qualidade salva.')
        elif cmd=='capacidades':print(v.js(g.capabilities(g.config())))
        elif cmd=='esforco' and len(sys.argv)==3:
            g.profile({**g.config(),'effort':'' if sys.argv[2]=='auto' else sys.argv[2]},True)
            print('Esforço salvo.')
        elif cmd=='modelos':
            for m in g.models(g.config()): print(agent.safe(m))
        elif cmd=='modelo' and len(sys.argv)==3:
            g.profile({**g.config(),'model':sys.argv[2],'effort':'','visionLive':False},True)
            print('Modelo atualizado.')
        elif cmd=='teste':
            import checks
            checks.local()
        else:
            import commands
            if cmd in commands.READ|commands.WRITE|{'nova','sessoes','abrir','historico','put','undo','exec','modelar'}:
                return commands.cli(cmd,sys.argv[2:])
            extension.cli(cmd,sys.argv[2:])

if __name__=='__main__':
    try: main()
    except (KeyboardInterrupt,EOFError): print('\nLume encerrado.')
    except Exception as e:
        if sys.argv[1:2]==['teste'] and not isinstance(e,Notice):
            # Report only locations in bundled modules, never raw exception data.
            tb=e.__traceback__
            where=''
            while tb:
                name=Path(tb.tb_frame.f_code.co_filename).name
                if name in releases.FILES:
                    where=f'{name}, linha {tb.tb_lineno}'
                tb=tb.tb_next
            print('Autoteste interrompido ·',type(e).__name__,'·',where or 'inicialização',file=sys.stderr)
        else:print(agent.explain(e),file=sys.stderr)
        sys.exit(1)
