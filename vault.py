"""Storage owned by the trusted local service. Never give the model a shell."""
import os, stat, re, secrets, sqlite3, json, threading, time, contextlib, io, zipfile, hashlib
from pathlib import Path

HOME = Path.home()
PRIVATE = HOME/'.lume-lab'
WORK = HOME/'LumeLab'
LIMIT = 24*1024*1024
QUOTA = 128*1024*1024
LOCK = threading.RLock()
DIR = os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW

class Notice(Exception): pass

def check(ok, msg='Operação bloqueada.'):
    if not ok: raise Notice(msg)

def uid(): return secrets.token_hex(12)
def digest(data): return hashlib.sha256(data).hexdigest() if data is not None else '-'
def js(x): return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def init():
    global db,root,device
    os.umask(0o077)
    for p in [PRIVATE,WORK]:
        p.mkdir(mode=0o700,exist_ok=True)
        check(not p.is_symlink() and p.is_dir() and p.stat().st_uid==os.getuid(),'Pasta insegura.')
        p.chmod(0o700)
    root=os.open(WORK,DIR)
    device=os.fstat(root).st_dev
    db=sqlite3.connect(PRIVATE/'data.sqlite',check_same_thread=False)
    db.row_factory=sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY, title TEXT, stamp REAL);
    CREATE TABLE IF NOT EXISTS turns(chat TEXT, body TEXT);
    CREATE TABLE IF NOT EXISTS edits(path TEXT, old BLOB, after TEXT, stamp REAL);
    """)

    import projects
    projects.init()

def sql(query,*args):
    with LOCK,db:
        return [dict(r) for r in db.execute(query,args)]
def get(k,d=None):
    a=sql('SELECT v FROM settings WHERE k=?',k)
    return json.loads(a[0]['v']) if a else d
def put(k,x):
    sql('INSERT OR REPLACE INTO settings VALUES (?,?)',k,js(x))

import contextvars
scope_info=contextvars.ContextVar('project_fd',default=None)
def rootfd():return (scope_info.get() or (project,root))[1]
def current():return (scope_info.get() or (project,root))[0]
@contextlib.contextmanager
def scope(name,fd):
    token=scope_info.set((name,fd))
    try:yield
    finally:scope_info.reset(token)
def parts(path):
    check(isinstance(path,str) and 0<len(path.encode())<=512,'Nome inválido.')
    items=path.split('/')
    check(len(items)<=12 and all(s and not s.startswith(('.','~')) and s.strip()==s
        and len(s.encode())<=160 and not re.search(r'[\\:\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]',s) for s in items),
        'Use um caminho relativo dentro de Lume, sem pontos iniciais, links ou caracteres especiais.')
    return items

@contextlib.contextmanager
def parent(path,create=False):
    names=parts(path)
    fd=os.dup(rootfd())
    try:
        for s in names[:-1]:
            if create:
                try: os.mkdir(s,0o700,dir_fd=fd)
                except FileExistsError: pass
            nxt=os.open(s,DIR,dir_fd=fd)
            os.close(fd)
            fd=nxt
            check(os.fstat(fd).st_dev==device)
        yield fd,names[-1]
    finally: os.close(fd)

def regular(st):
    return stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_dev==device

def read(path,missing=False):
    try:
        with parent(path) as (fd,name):
            st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            check(regular(st),'Somente arquivos comuns, sem links.')
            with os.fdopen(os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
                st2=os.fstat(f.fileno())
                check(regular(st2) and st.st_ino==st2.st_ino)
                value=f.read(LIMIT+1)
                check(len(value)<=LIMIT,'Limite de 24 MiB por arquivo.')
                return value
    except FileNotFoundError:
        if missing: return None
        raise Notice('Arquivo não encontrado.')
    except OSError: raise Notice('Acesso bloqueado ou caminho inválido.')

def files():
    found=[]
    def walk(fd,prefix):
        for name in sorted(os.listdir(fd)):
            path=prefix+name
            try:
                try: parts(path)
                except (Notice,UnicodeError): continue
                st=os.stat(name,dir_fd=fd,follow_symlinks=False)
                if stat.S_ISDIR(st.st_mode) and st.st_dev==device:
                    nested=os.open(name,DIR,dir_fd=fd)
                    try: walk(nested,path+'/')
                    finally: os.close(nested)
                elif regular(st):
                    found.append(dict(path=path,size=st.st_size))
                    check(len(found)<=1200,'Mais de 1200 arquivos na pasta.')
            except OSError: continue
    walk(rootfd(),'')
    return found

def write(path,data,expected,record=True):
    with LOCK:
        old=read(path,True)
        check(digest(old)==expected,'O arquivo mudou. Abra a versão atual primeiro.')
        if data==old: return
        with parent(path,create=data is not None) as (fd,name):
            if data is None:
                os.unlink(name,dir_fd=fd)
            else:
                check(len(data)<=LIMIT,'Máximo de 24 MiB.')
                entries=files()
                check(len(entries)<1200 or old is not None,'Limite de arquivos atingido.')
                check(sum(i['size'] for i in entries)+len(data)-len(old or b'')<=QUOTA,'Limite de 128 MiB.')
                tmp='.'+uid()
                try:
                    with os.fdopen(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd),'wb') as f:
                        f.write(data)
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(tmp,name,src_dir_fd=fd,dst_dir_fd=fd)
                finally:
                    try: os.unlink(tmp,dir_fd=fd)
                    except FileNotFoundError: pass
        if record:
            sql('INSERT INTO edits VALUES (?,?,?,?,?)',path,old,digest(data),time.time(),current())
            sql('DELETE FROM edits WHERE project=? AND rowid NOT IN (SELECT rowid FROM edits WHERE project=? ORDER BY rowid DESC LIMIT 25)',current(),current())

def undo(path):
    with LOCK:
        rows=sql('SELECT rowid,* FROM edits WHERE path=? AND project=? ORDER BY rowid DESC LIMIT 1',path,current())
        check(rows,'Nenhuma mudança para desfazer.')
        row=rows[0]
        write(path,row['old'],row['after'],False)
        sql('DELETE FROM edits WHERE rowid=?',row['rowid'])

def archive():
    out=io.BytesIO()
    with LOCK,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        total=0
        for item in files():
            p=item['path']
            data=read(p)
            total+=len(data)
            check(total<=QUOTA,'Projeto grande demais.')
            z.writestr(p,data)
    return out.getvalue()

def newchat(title):
    ident=uid()
    sql('INSERT INTO chats VALUES (?,?,?,?)',ident,title[:64],time.time(),current())
    return ident
def history(chat,n=60,ids=False):
    if not sql("SELECT id FROM chats WHERE id=? AND project=?",chat,current()): return []
    rows=sql('SELECT rowid,body FROM turns WHERE chat=? ORDER BY rowid DESC LIMIT ?',chat,n)
    return [dict(json.loads(r['body']),turnId=r['rowid']) if ids else json.loads(r['body']) for r in reversed(rows)]
def search_chats(query):
    import unicodedata
    check(isinstance(query,str) and 2<=len(query.strip())<=100,'Digite de 2 a 100 caracteres.')
    def fold(s):
        return re.sub(r'[\u0300-\u036f]','',unicodedata.normalize('NFD',s.casefold()))
    q=fold(query.strip())
    check(len(q)>=2,'Digite pelo menos duas letras ou números.')
    results={}
    budget=8*1024*1024
    # Restrict both the project and the amount of history decoded per keystroke.
    with LOCK:
        rows=db.execute('''SELECT t.chat,t.rowid,t.body FROM turns t JOIN chats c ON t.chat=c.id
            WHERE c.project=? ORDER BY t.rowid DESC LIMIT 300''',(current(),))
        try:
            for row in rows:
                chat=row['chat']
                if chat in results:continue
                budget-=len(row['body'])
                if budget<0:break
                body=json.loads(row['body'])
                for value in (body.get('user'),body.get('answer'),*body.get('notes',[])):
                    if not isinstance(value,str):continue
                    idx=fold(value).find(q)
                    if idx<0:continue
                    start=max(0,idx-32)
                    end=idx+len(query)+52
                    snippet=('…' if start else '')+value[start:end].strip()+('…' if end<len(value) else '')
                    results[chat]=dict(id=chat,turnId=row['rowid'],snippet=snippet)
                    break
                if len(results)>=40:break
        finally:rows.close()
    return list(results.values())
def save(chat,t):
    with LOCK,db:
        db.execute('INSERT INTO turns VALUES (?,?)',(chat,js(t)))
        db.execute('UPDATE chats SET stamp=? WHERE id=?',(time.time(),chat))
def chats(): return sql('SELECT * FROM chats WHERE project=? ORDER BY stamp DESC',current())
def forget(chat):
    with LOCK,db:
        db.execute('DELETE FROM turns WHERE chat=?',(chat,))
        db.execute('DELETE FROM chats WHERE id=?',(chat,))
