"""Per-project state, credential boundary and reversible project imports."""
import re, io, json, os, stat, zipfile, time, tempfile
from pathlib import Path
import vault as v
from vault import check,Notice
DEFAULT='Principal'
def names():
    return v.get('projects',[DEFAULT])
def current(): return v.current()
def setting(key): return 'scope/'+current()+'/'+key
def select(name,create=False):
    check(isinstance(name,str) and re.fullmatch(r'[\w][- \w]{0,47}',name),'Nome de projeto inválido.')
    with v.LOCK:
        ns=names()
        if create and name not in ns:
            check(len(ns)<2000,'Limite de 2000 projetos.')
            ns.append(name)
            v.put('projects',ns)
        check(name in ns,'Projeto não encontrado.')
        base=os.open(v.WORK,v.DIR)
        if name!=DEFAULT:
            try:
                for item in ('.projetos',name):
                    try: os.mkdir(item,0o700,dir_fd=base)
                    except FileExistsError: pass
                    n=os.open(item,v.DIR,dir_fd=base)
                    os.close(base)
                    base=n
                    check(os.fstat(base).st_dev==v.device)
            except Exception:
                os.close(base)
                raise
        old=v.root
        v.root=base
        v.project=name
        os.close(old)
        v.put('active_project',name)
def init():
    for table in ['chats','edits']:
        if not any(r['name']=='project' for r in v.sql('PRAGMA table_info('+table+')')):
            v.sql("ALTER TABLE "+table+" ADD COLUMN project TEXT DEFAULT 'Principal'")
    select(v.get('active_project',DEFAULT))
def settings():
    return dict(isolated=isolated(),project=current(),projects=names(),memory=v.get(setting('notes'),''),rights=v.get(setting('rights'),{}))
def secrets():
    values=[p.get('key','') for p in v.get('providers',{}).values()]
    values.extend(json.loads(x['v']) for x in v.sql("SELECT v FROM settings WHERE k LIKE 'scope/%/roblox-key'"))
    values.append(v.get('oc_key',''))
    return sorted([k for k in values if k],key=len,reverse=True)
def clean(text):
    for item in secrets():
        text=text.replace(item,'[oculto]')
    return scrub(text)
def scrub(text):
    text=re.sub(r'(?i)\b(?:gh[pousr]_[a-z0-9_]{16,}|github_pat_[a-z0-9_]+|sk-[a-z0-9_-]{12,}|Bearer\s+[\w.+/=-]{10,})','[oculto]',text)
    text=re.sub(r'(?im)(["\x27]?(?:api[_-]?key|x-api-key|password|roblosecurity|access_token|client_secret|senha)["\x27]?\s*[:=]\s*)[^\r\n]{4,}',r'\1[oculto]',text)
    return re.sub(r'(?si)-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----','[oculto]',text)
def sanitized(text):
    check(clean(text)==text,'Possível segredo detectado. Remova a credencial antes de continuar.')
    return text
def safer_file(path):
    v.parts(path)
    check(not re.search(r'(?i)(?:^|/)(?:credentials?|secrets?|private|senhas?|tokens?|chaves?|auth)(?:/|$)|[.](?:keystore|jks|pfx|p12|kdbx|env|sqlite3?)(?:[.-]|$)',path),'Arquivo confidencial bloqueado.')
    check(not re.search(r'(?i)(?:^|/)(?:env|credentials?|secrets?|id_rsa|id_ed25519|tokens?|passwd|cookies?)(?:\.|/|$)|\.(?:env|key|pem|pfx|p12|kdbx|db|sqlite3?)$',path),'Arquivo confidencial bloqueado.')
    return path
def unpack(raw,prefix=''):
    entries={}
    size=0
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            check(len(z.infolist())<=1500,'Muitos arquivos.')
            for f in z.infolist():
                if f.is_dir(): continue
                path=prefix+f.filename
                v.parts(path)
                check(path not in entries and f.file_size<=v.LIMIT and not stat.S_ISLNK(f.external_attr>>16),'Arquivo ou link inválido no ZIP.')
                size+=f.file_size
                check(size<=v.QUOTA and len(entries)<1200,'Projeto excede o limite.')
                check(not any('/'.join(path.split('/')[:i]) in entries for i in range(1,len(path.split('/')))))
                entries[path]=z.read(f)
        check(not any(a.startswith(b+'/') for a in entries for b in entries if a!=b),'Pastas em conflito.')
    except zipfile.BadZipFile: raise Notice('ZIP inválido.')
    return entries
def snapdir():
    d=v.PRIVATE/'checkpoints'/current()
    d.mkdir(mode=0o700,parents=True,exist_ok=True)
    return d
def snapshots():
    return [dict(name=p.stem,size=p.stat().st_size) for p in sorted(snapdir().glob('*.zip'),reverse=True)]
def checkpoint():
    with v.LOCK:
        stamp=time.strftime('%Y-%m-%d_%H-%M-%S')+'_'+str(time.time_ns()%1000000000).zfill(9)
        d=snapdir()
        blob=v.archive()
        with tempfile.NamedTemporaryFile(dir=d,delete=False) as tmp:
            tmp.write(blob)
        os.replace(tmp.name,d/(stamp+'.zip'))
        for p in sorted(d.glob('*.zip'),reverse=True)[8:]: p.unlink()
        return stamp
def snapbytes(name):
    check(name in {i['name'] for i in snapshots()},'Checkpoint inexistente.')
    return (snapdir()/(name+'.zip')).read_bytes()
def restore(name):
    with v.LOCK:
        content=unpack(snapbytes(name))
        safety=checkpoint()
        for item in v.files():
            p=item['path']
            if p not in content: v.write(p,None,v.digest(v.read(p)),False)
        for p,b in sorted(content.items(),key=lambda e:len(e[1])-len(v.read(e[0],True) or b'')):
            v.write(p,b,v.digest(v.read(p,True)),False)
        v.sql('DELETE FROM edits WHERE project=?',current())
        return safety
def importzip(blob,folder):
    v.parts(folder)
    check('/' not in folder,'Escolha uma pasta nova na raiz.')
    content=unpack(blob,folder+'/')
    check(content,'ZIP vazio.')
    with v.LOCK:
        allfiles=v.files()
        check(len(allfiles)+len(content)<=1200 and sum(x['size'] for x in allfiles)+sum(map(len,content.values()))<=v.QUOTA)
        check(not any(f['path']==folder or f['path'].startswith(folder+'/') for f in allfiles),'Pasta já usada.')
        checkpoint()
        done=[]
        try:
            for p,b in content.items():
                v.write(p,b,'-',False)
                done.append(p)
        except Exception:
            for p in reversed(done):
                v.write(p,None,v.digest(content[p]),False)
            raise
        return len(content)
def workspace(op,d):
    if op=='projects': return settings()
    if op=='switch':
        select(d['name'],d.get('create') is True)
        return settings()
    if op=='preferences':
        sanitized(d['memory'])
        v.put(setting('notes'),d['memory'][:12000])
        v.put(setting('rights'),{k:d['rights'].get(k) is True for k in ('read','write','web','rbx','studio','repos')})
        return settings()
    if op=='snapshots': return snapshots()
    if op=='checkpoint': return {'name':checkpoint()}
    if op=='restore': return {'before':restore(d['name'])}
    if op=='snapshot_file': return snapbytes(d['name'])
    if op=='importzip': return {'total':importzip(v.read(d['path']),d['folder'])}
    raise Notice('Ação inválida.')


def new_session(label=''):
    """Allocate a new private project. Never reuse an existing directory."""
    sanitized(label)
    base=re.sub(r'[^\w -]','',label).strip(' -')[:30] or 'Sessão'
    check(len(names())<2000,'Limite de projetos atingido.')
    with v.LOCK:
        name=base+'-'+v.uid()[:8]
        check(name not in names())
        root=os.open(v.WORK,v.DIR)
        try:
            try:os.mkdir('.projetos',0o700,dir_fd=root)
            except FileExistsError:pass
            parent=os.open('.projetos',v.DIR,dir_fd=root)
            try:os.mkdir(name,0o700,dir_fd=parent)
            finally:os.close(parent)
        finally:os.close(root)
        select(name,True)
        v.put(setting('isolated'),True)
        return name
def isolated():return bool(v.get(setting('isolated'),False))
def recent():
    hidden=set()
    for row in v.sql('SELECT chat,data FROM tasks WHERE project=?',current()):
        data=json.loads(row['data'])
        if data.get('parent'):hidden.add(row['chat'])
    return next((c['id'] for c in v.chats() if c['id'] not in hidden),'')
