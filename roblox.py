"""Roblox Open Cloud. Only typed actions from a fixed, project-bound registry."""
import re,ssl,json,secrets,urllib.parse,hashlib,time,io
import vault as v, projects as p, gateway as g
from vault import check,Notice,js
ACTIONS={
 'universo':'Ler experiência','lugar':'Ler place','passes':'Listar Game Passes',
 'produtos':'Listar produtos','lojas':'Listar DataStores','config':'Ler configuração de teste',
 'midia':'Consultar imagens','mapa':'Baixar mapa','backup':'Backup privado do mapa',
 'publicar':'Publicar versão','editar':'Nome e descrição do place',
 'icone':'Definir ícone por ID','previas':'Substituir prévias por IDs','imagem':'Enviar PNG',
 'miniatura':'Enviar thumbnail localizada','passe':'Criar ou editar passe','produto':'Criar ou editar produto',
 'mensagem':'Enviar via MessagingService','gravar_config':'Gravar configuração de teste',
 'operacao':'Consultar upload','teste':'Criar teste Luau no Roblox','logs':'Ler logs de teste'}
EXAMPLES={
 'config':{'chave':'clima'},'gravar_config':{'chave':'clima','valor':{'chuva':False}},
 'mapa':{'arquivo':'backup/mapa.rbxl'},'publicar':{'arquivo':'mapa.rbxlx'},
 'editar':{'nome':'','descricao':''},'icone':{'id':''},'previas':{'ids':['']},
 'imagem':{'arquivo':'icone.png','nome':'Ícone do jogo'},
 'miniatura':{'arquivo':'capa.png','idioma':'pt-br'},
 'passe':{'id':'','nome':'Passe','descricao':'','venda':False,'preco':10},
 'produto':{'id':'','nome':'Produto','descricao':'','preco':10},
 'mensagem':{'topico':'Lume','texto':'Atualização'},
 'operacao':{'operacao':''},'teste':{'arquivo':'testes/Mapa.luau'},'logs':{'sessao':'','tarefa':''}}
READ={'universo','lugar','passes','produtos','lojas','midia','operacao'}
def info():
    return {**v.get(p.setting('roblox'),{}),'hasKey':bool(v.get(p.setting('roblox-key'))),'actions':ACTIONS,'examples':EXAMPLES}
def number(n):
    check(re.fullmatch('[1-9][0-9]{0,19}',str(n)),'ID numérico inválido.')
    return str(n)
def short(x,n=80):
    check(isinstance(x,str) and len(x)<=n and '\x00' not in x,'Texto inválido ou muito longo.')
    return x
def token(x):
    check(re.fullmatch('[a-zA-Z0-9_-]{1,100}',x),'Identificador inválido.')
    return x
def configure(d):
    key=d.get('key','').strip()
    old=info()
    if d.get('clear'):
        v.put(p.setting('roblox-key'),'')
        return info()
    u=number(d['universe'])
    l=number(d['place'])
    if (old.get('universe'),old.get('place'))!=(u,l):
        v.put(p.setting('roblox-key'),'')
    if key:
        check(re.fullmatch(r'[!-~]{8,12000}',key),'Use somente a chave da Open Cloud.')
        v.put(p.setting('roblox-key'),key)
    v.put(p.setting('roblox'),dict(universe=u,place=l,creator=number(d['creator']) if d.get('creator') else '',group=bool(d.get('group'))))
    return info()
def form(fields,file=None):
    b='Lume'+secrets.token_hex(16)
    buf=io.BytesIO()
    for k,x in fields.items():
        buf.write(('--'+b+'\r\nContent-Disposition: form-data; name="'+k+'"\r\n').encode())
        if k=='request': buf.write(b'Content-Type: application/json\r\n')
        buf.write(('\r\n'+str(x)+'\r\n').encode())
    if file:
        k,data=file
        buf.write(('--'+b+'\r\nContent-Disposition: form-data; name="'+k+'"; filename="image.png"\r\nContent-Type: image/png\r\n\r\n').encode())
        buf.write(data+b'\r\n')
    buf.write(('--'+b+'--\r\n').encode())
    return buf.getvalue(),'multipart/form-data; boundary='+b
def transport(method,path,body=None,ctype='application/json',*,binary=False,cdn=None):
    host='apis.roblox.com'
    headers={'User-Agent':'Lume/2.0','Accept':'*/*'}
    if cdn:
        u=g.urlparts(cdn)
        check(u.hostname.endswith('.rbxcdn.com'),'CDN fora da lista permitida.')
        host=u.hostname
        path=u.path+('?'+u.query if u.query else '')
    else:
        key=v.get(p.setting('roblox-key'))
        check(key,'Vincule a chave Roblox neste projeto.')
        headers['x-api-key']=key
    if body is not None:
        headers['Content-Type']=ctype
        if not isinstance(body,bytes): body=js(body).encode()
    conn=g.PublicHTTPS(host,timeout=55,context=ssl.create_default_context())
    try:
        conn.request(method,path,body,headers)
        r=conn.getresponse()
        if binary and not cdn and r.status in (301,302,307,308):
            return transport('GET','',binary=True,cdn=r.getheader('Location'))
        check(200<=r.status<300,f'Roblox HTTP {r.status} · confira escopos, recurso, parâmetros e limites.')
        raw=r.read(v.LIMIT+1 if binary else 2000001)
        check(len(raw)<=(v.LIMIT if binary else 2000000),'Resposta muito grande.')
        if binary:
            if not cdn and raw.lstrip().startswith(b'{'):
                loc=json.loads(raw).get('location')
                check(loc,'Mapa indisponível.')
                return transport('GET','',binary=True,cdn=loc)
            check(raw.lstrip().startswith((b'<roblox',b'<?xml')),'Mapa inválido.')
            return raw
        return json.loads(raw) if raw.strip() else {'ok':True}
    finally: conn.close()
def project():
    cfg=info()
    u=number(cfg.get('universe'))
    l=number(cfg.get('place'))
    return cfg,u,l,'/cloud/v2/universes/'+u
def backup(data,l):
    path=p.snapdir()/'maps'
    path.mkdir(mode=0o700,exist_ok=True)
    ext='rbxl' if data.startswith(b'<roblox!') else 'rbxlx'
    name=time.strftime('%Y%m%d-%H%M%S')+'-'+v.uid()[:6]+'.'+ext
    check(data.lstrip().startswith((b'<roblox',b'<?xml')),'Backup inválido.')
    with (path/name).open('xb') as f:
        import os
        f.write(data); f.flush(); os.fsync(f.fileno())
    check((path/name).read_bytes()==data,'Falha ao conferir o backup.')
    return name
def backup_list():
    d=p.snapdir()/'maps'
    return [f.name for f in sorted(d.glob('*.rbxl*'),reverse=True) if f.is_file() and not f.is_symlink()]
def backup_file(name):
    check(name in backup_list())
    return (p.snapdir()/'maps'/name).read_bytes()
def image(path,frozen=None):
    data=v.read(path) if frozen is None else frozen
    check(data.startswith(b'\x89PNG\r\n\x1a\n') and len(data)<=8*1024*1024,'Use PNG de até 8 MiB.')
    return data
import threading
cloud_lock=threading.RLock()
def execute(action,d,*,agent=False,frozen=None):
    with cloud_lock:
        return _execute(action,d,agent,frozen)
def _execute(action,d,agent,frozen):
    check(action in ACTIONS and isinstance(d,dict))
    check(not agent or action not in ('teste','logs','config','gravar_config'),'Ação restrita ao painel do proprietário.')
    cfg,u,l,base=project()
    path=base+'/places/'+l
    asset='/assets/v1/assets/'+l
    passes=f'/game-passes/v1/universes/{u}/game-passes'
    products=f'/developer-products/v2/universes/{u}/developer-products'
    db=base+'/data-stores'
    mapping={'universo':base,'lugar':path,'passes':passes+'/creator','produtos':products+'/creator','lojas':db,'midia':asset}
    if action in mapping: return transport('GET',mapping[action])
    if action=='operacao': return transport('GET','/assets/v1/operations/'+token(d['operacao']))
    if action in ('mapa','backup','publicar'):
        transport('GET',path)
        if action=='publicar':
            raw=v.read(d['arquivo']) if frozen is None else frozen
            check(raw.lstrip().startswith((b'<roblox',b'<?xml')),'Arquivo de place inválido.')
        old=transport('GET','/asset-delivery-api/v1/assetId/'+l,binary=True)
        name=backup(old,l)
        if action=='backup': return {'backup':name}
        if action=='mapa':
            v.write(d['arquivo'],old,'-')
            return {'arquivo':d['arquivo'],'backup':name}
        mime='application/octet-stream' if raw.startswith(b'<roblox!') else 'application/xml'
        ans=transport('POST',f'/universes/v1/{u}/places/{l}/versions?versionType=Published',raw,mime)
        return {'backup':name,'versionNumber':ans.get('versionNumber'),'ok':True}
    if action=='editar':
        data={}
        if d.get('nome'): data['displayName']=short(d['nome'],50)
        if d.get('descricao'): data['description']=short(d['descricao'],1000)
        check(data,'Preencha nome ou descrição.')
        return transport('PATCH',path+'?updateMask='+','.join(data),data)
    if action in ('icone','previas'):
        prop='icon' if action=='icone' else 'previews'
        if action=='previas': check(isinstance(d['ids'],list) and 1<=len(d['ids'])<=10)
        obj={'assetId':l,prop:('assets/'+number(d['id']) if action=='icone' else [{'asset':'assets/'+number(n)} for n in d['ids']])}
        return transport('PATCH',asset+'?updateMask='+prop,*form({'request':js(obj)}))
    if action=='imagem':
        typ='groupId' if cfg['group'] else 'userId'
        obj={'assetType':'Image','displayName':short(d['nome']),'description':'','creationContext':{'creator':{typ:number(cfg['creator'])}}}
        return transport('POST','/assets/v1/assets',*form({'request':js(obj)},('fileContent',image(d['arquivo'],frozen))))
    if action=='miniatura':
        url=f'/legacy-game-internationalization/v1/game-thumbnails/games/{u}/language-codes/'+token(d['idioma'])+'/image'
        return transport('POST',url,*form({},('files',image(d['arquivo'],frozen))))
    if action in ('passe','produto'):
        ident='/'+number(d['id']) if d.get('id') else ''
        url=passes if action=='passe' else products
        fields={'name':short(d['nome'],50),'description':short(d.get('descricao',''),1000)}
        if action=='passe': fields['isForSale']='true' if d.get('venda') is True else 'false'
        if d.get('preco') or action=='produto' or d.get('venda'): fields['price']=number(d['preco'])
        file=('imageFile',image(d['arquivo'],frozen)) if d.get('arquivo') else None
        return transport('PATCH' if ident else 'POST',url+ident,*form(fields,file))
    if action=='mensagem':
        return transport('POST',base+':publishMessage',{'topic':token(d['topico']),'message':short(d['texto'],950)})
    if action in ('config','gravar_config'):
        entry=db+'/LumeTest/entries/'+token(d['chave'])
        if action=='config': return transport('GET',entry)
        return transport('PATCH',entry+'?allowMissing=true',{'value':d['valor']})
    if action=='teste':
        script=v.read(d['arquivo']).decode()
        return transport('POST',path+'/luau-execution-session-tasks',{'script':short(script,140000)})
    if action=='logs':
        return transport('GET',path+'/luau-execution-sessions/'+token(d['sessao'])+'/tasks/'+token(d['tarefa'])+'/logs')
    raise Notice('Ação não disponível.')
def public_answer(raw):
    allowed={'displayName','name','description','versionNumber','id','price','isForSale','defaultPrice','gamePassId','productId','serverSize','state','done','arquivo','backup','ok','path','assetId','assetType','createTime','updateTime'}
    lists={'gamePasses','developerProducts','dataStores','previews','data','items','response','icon'}
    def filter_obj(x):
        if isinstance(x,list): return [filter_obj(i) for i in x[:50] if isinstance(i,dict)]
        if isinstance(x,dict):
            return {k:(filter_obj(y) if isinstance(y,(list,dict)) else y) for k,y in x.items() if k in allowed|lists}
        return None
    out=filter_obj(raw)
    return p.clean(js(out or {'ok':True}))[:15000]
def run(job,action,args):
    cfg,u,l,base=project()
    p.sanitized(js(args))
    check(action in ACTIONS)
    details=js(args)
    data=None
    if args.get('arquivo') and action!='mapa':
        data=v.read(p.safer_file(args['arquivo']))
        details+='\n'+str(len(data))+' bytes · SHA-256 '+v.digest(data)
    if action=='publicar': details+='\nSubstitui a versão publicada. Exige backup do mapa atual.'
    job.ask(ACTIONS[action]+'?',f'Roblox · {u} / {l}',details)
    if args.get('arquivo') and action!='mapa':
        check(data==v.read(args['arquivo']),'Arquivo alterado durante a confirmação.')
    return public_answer(execute(action,args,agent=True,frozen=data))

