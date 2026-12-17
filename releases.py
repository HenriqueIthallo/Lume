"""Manual, authenticated software channel. Never exposed as an AI tool."""
import os,sys,json,base64,re,hashlib,tempfile,subprocess,shutil,ssl,zipfile,io
from pathlib import Path
import vault as v, gateway as g
from vault import check,Notice
VERSION='5.0.0'
def exe(name):
    for d in [Path(sys.prefix)/'bin',Path('/data/data/com.termux/files/usr/bin'),Path('/usr/bin'),Path('/usr/local/bin')]:
        if (d/name).is_file(): return str(d/name)
    raise Notice('Instale '+name+' para usar esse recurso.')
def run(args,cwd=None):
    r=subprocess.run(args,cwd=cwd or v.PRIVATE,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
    check(r.returncode==0,'Falha ao validar com OpenSSL.' if 'openssl' in str(args[0]) else 'Falha do GitHub CLI. Confira gh auth status e as permissões do repositório.')
    return r.stdout
def atomic(dst,data):
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,dst)
def repo(s):
    check(isinstance(s,str) and s.lower() not in ('dono/repo','dono/lume','owner/repo'),'Substitua o exemplo pelo usuário e repositório reais do GitHub.')
    check(isinstance(s,str) and re.fullmatch('[A-Za-z0-9][-A-Za-z0-9]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,90}',s),'Use usuário/repositório.')
    return s
def semver(x):
    check(re.fullmatch(r'[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}',x),'Versão inválida.')
    return tuple(map(int,x.split('.')))
def paths():
    return [v.PRIVATE/x for x in ('lume.pyz','previous.pyz','release-private.pem','release-public.pem','channel.json')]
def channel():
    _,_,_,pub,c=paths()
    check(c.is_file() and pub.is_file(),'Sem origem. Use lume update source com o nome real da conta e do repositório.')
    return repo(json.loads(c.read_bytes())['repo'])
def init(origin,encoded=None):
    repo(origin)
    _,_,key,pub,c=paths()
    check(not c.exists() and not key.exists() and not pub.exists(),'Este aparelho já tem uma chave ou canal. Nenhum arquivo substituído.')
    tool=exe('openssl')
    if not encoded:
        run([tool,'genpkey','-algorithm','ED25519','-out',key])
        key.chmod(0o600)
        run([tool,'pkey','-in',key,'-pubout','-out',pub])
    else:
        data=base64.b64decode(encoded,validate=True)
        check(len(data)==113 and data.startswith(b'-----BEGIN PUBLIC KEY-----'))
        atomic(pub,data)
        run([tool,'pkey','-pubin','-in',pub,'-noout'])
    atomic(c,json.dumps({'repo':origin}).encode())
    print('Canal:',origin,'\nChave pública:',base64.b64encode(pub.read_bytes()).decode())
def package_info(raw):
    check(len(raw)<=12*1024*1024,'Pacote muito grande.')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check(len(z.namelist())<120 and len(z.namelist())==len(set(z.namelist())) and
              all('/' not in n and '\\' not in n and not n.startswith('.') for n in z.namelist()))
        check(sum(x.file_size for x in z.infolist())<=32*1024*1024 and not z.testzip())
        check({'__main__.py','ui.js','gateway.py','vault.py','checks.py','VERSION'}<=set(z.namelist()))
        ver=z.read('VERSION').decode().strip()
        semver(ver)
        return ver
def sign(src,clean=None):
    origin=channel()
    _,_,key,_,_=paths()
    check(key.is_file(),'Este dispositivo apenas verifica. A assinatura exige o aparelho do mantenedor.')
    raw=Path(src).read_bytes() if clean is None else clean
    version=package_info(raw)
    out=v.PRIVATE/'releases'/version
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    atomic(out/'Lume.zip',raw)
    data=json.dumps(dict(version=version,repo=origin,sha256=v.digest(raw),size=len(raw)),sort_keys=True).encode()
    atomic(out/'manifest.json',data)
    run([exe('openssl'),'pkeyutl','-sign','-rawin','-inkey',key,'-in',out/'manifest.json','-out',out/'manifest.sig'])
    verify(data,(out/'manifest.sig').read_bytes(),raw)
    return out
def verify(data,sig,raw):
    origin=channel()
    check(len(sig)==64 and len(data)<=4096,'Assinatura inválida.')
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
        f=Path(tmp)/'manifest'
        f.write_bytes(data)
        (Path(tmp)/'sig').write_bytes(sig)
        run([exe('openssl'),'pkeyutl','-verify','-rawin','-pubin','-inkey',paths()[3],'-in',f,'-sigfile',Path(tmp)/'sig'])
    m=json.loads(data)
    check(m['repo']==origin and m['size']==len(raw) and m['sha256']==v.digest(raw),'Integridade ou origem incorreta.')
    check(package_info(raw)==m['version'],'Versão diferente do manifesto.')
    return m['version']
def fetch(url,limit,redirects=3):
    u=g.urlparts(url)
    check(u.hostname in ('raw.githubusercontent.com','github.com','api.github.com','objects.githubusercontent.com','release-assets.githubusercontent.com'),'Destino de atualização recusado.')
    conn=g.PublicHTTPS(u.hostname,timeout=50,context=ssl.create_default_context())
    try:
        conn.request('GET',u.path+('?'+u.query if u.query else ''),headers={'User-Agent':'Lume-Updater/2.0'})
        r=conn.getresponse()
        if r.status in (301,302,303,307,308) and redirects:
            return fetch(r.getheader('Location'),limit,redirects-1)
        check(r.status==200,'GitHub HTTP '+str(r.status)+' · confira se há uma release pública.')
        data=r.read(limit+1)
        check(len(data)<=limit,'Resposta acima do limite.')
        return data
    finally: conn.close()
def activate(raw,rollback=False):
    app,previous,*_=paths()
    check(app.exists(),'Primeiro instale o Lume.')
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
        z=Path(tmp)/'lume.zip'
        z.write_bytes(raw)
        env={**os.environ,'HOME':tmp}
        r=subprocess.run([sys.executable,'-I',z,'teste'],cwd=tmp,env=env,timeout=90,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        check(r.returncode==0 and b'verifica' in r.stdout,'Autoteste falhou. Versão atual preservada.')
        old=app.read_bytes()
        if not rollback: atomic(previous,old)
        atomic(app,raw)
        if rollback: atomic(previous,old)
def check_runtime():
    import engines
    check(sys.version_info>=(3,10),'Atualize o Python.')
    import studio
    try:import ssl,sqlite3,zlib
    except ImportError as e:raise Notice('Biblioteca obrigatória ausente: '+str(e.name))
    if not studio.xml_ready():print(studio.XML_HINT)
    check(shutil.disk_usage(v.PRIVATE).free>48000000,'Libere espaço antes de atualizar.')
    missing=[x for x in ['openssl','zstd'] if not engines.binary(x)]
    if missing:print('Componentes opcionais ausentes:',', '.join(missing),'· lume repair')
def track(name):
    repo(name)
    f=v.PRIVATE/'source.json'
    if f.is_file():check(json.loads(f.read_bytes())['repo']==name,'Já há outra origem configurada.')
    atomic(f,json.dumps({'repo':name}).encode())
    signed=paths()[4]
    if signed.is_file() and not signed.is_symlink() and signed.stat().st_size<1024:
        try: old=json.loads(signed.read_bytes())
        except ValueError:old=None
        if old=={'repo':'DONO/REPO'}:
            backup=v.PRIVATE/('channel.example-'+v.uid()+'.json')
            signed.rename(backup)
            print('Canal de exemplo arquivado. Chaves preservadas.')
        else:print('O canal assinado existente mantém prioridade.')
    print('Origem de versões públicas registrada:',name)
UPDATE_PUB='-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAjMuwD2YMJF9EPj9C7dc8cMUDXWqSeck7Qv+frtDd4gA=\n-----END PUBLIC KEY-----\n'
def verify_update(raw,ver,signature):
    check(len(signature)==64,'Assinatura de atualização inválida.')
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
        d=Path(tmp)
        (d/'pub').write_text(UPDATE_PUB)
        (d/'sig').write_bytes(signature)
        (d/'manifest').write_text('Lume CLI '+ver+' '+v.digest(raw)+'\n',encoding='ascii')
        run([exe('openssl'),'pkeyutl','-verify','-rawin','-pubin','-inkey',d/'pub','-in',d/'manifest','-sigfile',d/'sig'])
    check(package_info(raw)==ver,'Pacote de outra versão.')
def pinned(args):
    check(args in ([],['check']) or len(args)==2 and args[0]=='sha256','Use lume update [check] ou lume update sha256 HASH.')
    origin=repo(json.loads((v.PRIVATE/'source.json').read_bytes())['repo'])
    root='https://raw.githubusercontent.com/'+origin+'/lume-lab/'
    ver=fetch(root+'VERSION',64).decode('ascii').strip()
    if semver(ver)<=semver(VERSION):
        print('Lume',VERSION,'está atualizado.')
        return
    print('Atualização disponível:',ver,'·',origin)
    if args==['check']:return
    raw=fetch('https://github.com/'+origin+'/releases/download/lab-latest/Lume-Lab.zip',12*1024*1024)
    if args:
        check(re.fullmatch('[a-fA-F0-9]{64}',args[1]) and v.digest(raw)==args[1].lower() and package_info(raw)==ver,'Hash ou versão divergente. Aplicativo atual preservado.')
    else:
        signature=base64.b64decode(fetch(root+'cli-signature.b64',256).strip(),validate=True)
        verify_update(raw,ver,signature)
        print('Assinatura do Lume verificada.')
    activate(raw)
    print('Atualizado para',ver)
def update_status():
    app,backup,_,_,signed=paths()
    src=v.PRIVATE/'source.json'
    print('Lume',VERSION)
    try:
        if signed.exists(): print('Canal assinado ·',channel())
        elif src.is_file(): print('GitHub com assinatura digital ·',repo(json.loads(src.read_bytes())['repo']))
        else: print('Sem origem. Consulte lume ajuda e informe a conta e o repositório reais.')
    except (ValueError,Notice,KeyError,TypeError,OSError):
        print('Origem inválida. Confira a configuração local.')
    if backup.is_file():
        try:
            check(backup.stat().st_size<=12*1024*1024)
            ver=package_info(backup.read_bytes())
            print('Cópia local ·',ver,'·','lume update rollback' if semver(ver)[0] in (5,) else 'incompatível')
        except (OSError,ValueError,Notice,zipfile.BadZipFile,RuntimeError):
            print('Cópia local inválida.')
    else: print('Nenhuma cópia para reversão.')
def update(args):
    if args==['status']:return update_status()
    if args and args[0]=='source':
        check(len(args)==2,'Use lume update source DONO/REPO')
        return track(args[1])
    if args and args[0]=='init':
        check(len(args) in [2,3],'Use lume update init usuário/repositório [chave-pública-base64]')
        return init(*args[1:])
    if args and args[0]=='rollback':
        backup=paths()[1]
        check(backup.is_file(),'Nenhuma versão anterior disponível.')
        with zipfile.ZipFile(backup) as z:
            check('VERSION' in z.namelist() and semver(z.read('VERSION').decode().strip())[0] in (5,),'Reversão incompatível com os projetos atuais.')
        activate(backup.read_bytes(),True)
        print('Versão anterior restaurada. Dados locais mantidos.')
        return
    if args and args[0]=='sign':
        print('Arquivos assinados em',sign(args[1] if len(args)>1 else paths()[0]))
        return
    check_runtime()
    if not paths()[4].exists() and (v.PRIVATE/'source.json').is_file():return pinned(args)
    source=channel()
    if args and args[0]=='key':
        print(source,base64.b64encode(paths()[3].read_bytes()).decode())
        return
    if args and args[0]=='offline':
        d=Path(args[1])
        bundle=[(d/s).read_bytes() for s in ('manifest.json','manifest.sig','Lume.zip')]
        expected=None
    else:
        check(not args or args==['check'],'Comando de atualização inválido.')
        release=json.loads(fetch('https://api.github.com/repos/'+source+'/releases/latest',2000000))
        tag=release['tag_name']
        check(tag.startswith('v'))
        expected=tag[1:]
        if semver(expected)<=semver(VERSION):
            print('Nenhuma versão mais recente que',VERSION)
            return
        prefix='https://github.com/'+source+'/releases/download/'+tag+'/'
        bundle=[fetch(prefix+n,limit) for n,limit in [('manifest.json',4096),('manifest.sig',64),('Lume.zip',12*1024*1024)]]
    version=verify(*bundle)
    check(expected in [None,version] and semver(version)>semver(VERSION),'Versão antiga ou etiqueta incorreta.')
    if args==['check']: print('Atualização verificada:',version);return
    activate(bundle[2])
    print('Lume atualizado para',version,'· execute lume novamente.')

FILES="ocengine.py OPENCODE-LICENSE.txt __main__.py agent.py brasa.py gateway.py vault.py checks.py rate.py releases.py scene.py blender_driver.py roblox.py studio.py projects.py extension.py index.html ui.js extra.js ui.css VERSION LEIA-ME.md build.py engines.py geometry.py creative.py islands.py queuehub.py work.js tests3.py atelier.py live.py commands.py".split()
STAMP='fb68ac2e6c9aa3221735ab52f2c59572b19de680e5a223ee8babc87fc747b16d'
def audited(raw):
    check(package_info(raw)==VERSION,'Versão inesperada.')
    text={}
    out=io.BytesIO()
    digest=hashlib.sha256()
    with zipfile.ZipFile(io.BytesIO(raw)) as src,zipfile.ZipFile(out,'w') as dst:
        check(set(src.namelist())==set(FILES),'Lista de arquivos não aprovada.')
        for name in FILES:
            data=src.read(name)
            text[name]=data.decode('utf-8')
            if name=='releases.py':
                marker=("STAMP='"+STAMP+"'").encode()
                check(data.count(marker)==1)
                block=data.replace(marker,b"STAMP='REPLACE_AT_BUILD'")
            else: block=data
            digest.update(name.encode()+b'\0'+hashlib.sha256(block).digest())
            meta=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            meta.external_attr=0o600<<16
            dst.writestr(meta,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    check(digest.hexdigest()==STAMP,'O conteúdo mudou desde a revisão. Publicação bloqueada.')
    return text,out.getvalue()
def api(path,method='GET',data=None):
    cmd=[exe('gh'),'api','--hostname','github.com','-X',method,path]
    if data is not None: cmd+=['--input','-']
    r=subprocess.run(cmd,input=json.dumps(data).encode() if data is not None else b'',cwd=v.PRIVATE,
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=80)
    check(r.returncode==0,'O GitHub recusou a operação. Confira gh auth status, permissões e se o nome está livre.')
    return json.loads(r.stdout)
def github(name='Lume'):
    owner=api('user')['login']
    dest=repo(owner+'/'+name)
    if not paths()[4].exists(): init(dest)
    check(channel()==dest,'Outro canal já configurado. Nenhum repositório foi criado.')
    publish(True)
def publish(create=False):
    gh=exe('gh')
    dest=channel()
    owner,name=dest.split('/')
    check(api('user')['login'].lower()==owner.lower(),'O repositório deve pertencer à conta conectada.')
    sources,raw=audited(paths()[0].read_bytes())
    out=sign(None,raw)
    print('Destino público:',dest,'v'+VERSION)
    if create:
        print('Novo repositório. Sua conta aparecerá como proprietária. Código revisado:',', '.join(FILES))
    print('Release pública: Lume.zip, manifest.json e manifest.sig. SHA-256:',v.digest(raw))
    if input('Digite PUBLICAR para prosseguir: ')!='PUBLICAR': return
    base='repos/'+dest
    if create:
        result=api('user/repos','POST',dict(name=name,private=False,auto_init=False,description='Lume para Termux'))
        check(result['full_name'].lower()==dest.lower() and result['private'] is False)
        who=dict(name='Lume',email='noreply@github.com')
        first=api(base+'/contents/README.md','PUT',dict(message='Guia do Lume',author=who,committer=who,
            content=base64.b64encode(sources['LEIA-ME.md'].encode()).decode()))
        parent=first['commit']['sha']
        branch=api(base)['default_branch']
        tree=api(base+'/git/trees','POST',dict(base_tree=first['commit']['tree']['sha'],
            tree=[dict(path=n,mode='100644',type='blob',content=s) for n,s in sources.items()]))
        commit=api(base+'/git/commits','POST',dict(message='Lume '+VERSION,tree=tree['sha'],parents=[parent],author=who,committer=who))
        api(base+'/git/refs/heads/'+branch,'PATCH',dict(sha=commit['sha'],force=False))
    else:
        info=api(base)
        check(info['full_name'].lower()==dest.lower() and info['private'] is False,'Canal público inválido.')
    bundle=[out/n for n in ['Lume.zip','manifest.json','manifest.sig']]
    check(bundle[0].read_bytes()==raw)
    verify(bundle[1].read_bytes(),bundle[2].read_bytes(),raw)
    run([gh,'release','create','v'+VERSION,*bundle,'-R','github.com/'+dest,'--title','Lume '+VERSION,'--notes','Aplicativo e código-fonte da versão incluídos no ZIP.'])
    print('https://github.com/'+dest+'/releases/latest/download/Lume.zip')

