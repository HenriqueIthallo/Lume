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
    with v.LOCK:
        v.write(PATH,raw,expected)
        if expected!=v.digest(raw):
            try:live_record(raw)
            except Exception:pass
    return v.digest(raw)
def api(x):
    enabled()
    if x.get('timeline') is True:return history_live()
    if x.get('replay'):return dict(parts=scene.meshes(replay(x['replay'])))
    if x.get('restoreLive'):
        check(not hub.running(pr.current()),'Encerre as tarefas antes de restaurar.')
        store(replay(x['restoreLive']),x['hash'])
    if x.get('versions') is True:return versions()
    if x.get('restoreVersion'):restore_version(x['restoreVersion'],x['hash'])
    elif x.get('demo')=='fogo':
        check(x.get('hash')=='-','Abra uma nova sessão para preservar a cena atual.')
        store(scene.geo.ember(),'-')
    elif 'scene' in x:store(x['scene'],x['hash'])
    rev,obj=load(x.get('known'))
    out=dict(hash=rev,engine=bool(scene.executable()),desktop=message if active==pr.current() else '')
    if x.get('live') is True:
        temp=draft(rev)
        display=v.digest(js(temp).encode()) if temp else rev
        out.update(display=display,draft=bool(temp))
        if x.get('known')!=rev:out['scene']=obj
        if x.get('display')!=display:
            view=temp or obj or load()[1]
            ids=[v.digest(js(o).encode()) for o in view['objects']]
            known=set(x.get('pieces',[])[:256])
            fresh=[o for k,o in zip(ids,view['objects']) if k not in known]
            out.update(order=ids,delta={k:m for k,m in zip([k for k in ids if k not in known],scene.meshes(dict(objects=fresh)))})
    elif x.get('known')!=rev:
        out.update(scene=obj,parts=scene.meshes(obj))
    return out
def job(chat,text,images=None):
    import agent
    enabled()
    j=agent.Job(chat,text,'auto',False,images)
    j.role=j.t['role']='Blender'
    j.tools=specs()
    j.names={t['function']['name'] for t in j.tools}
    ceiling={'rascunho':6,'detalhado':20,'refinado':40,'ultra':72}[j.p.get('quality','detalhado')]
    j.p['steps']=min(j.p.get('steps') or ceiling,ceiling)
    return j
def specs():
    import agent
    native=[agent.spec('modificar_blender','Execute modificadores no Blender instalado. Aplique uma vez por peça pronta, em lote. A malha resultante substitui a peça em coordenadas globais. Faça após ver_cena.',
          lote='Array JSON em texto de até 16 objetos. Exemplo [{"name":"Base","bevel":0.04,"subdivide":1}]. Campos opcionais bevel em unidades, subdivide 1-2, smooth 1-8, twist ou bend em graus no eixo Z, taper -2 a 2, solidify em unidades ou decimate 0.1 a 1. Até 4 por peça.')] if scene.executable() else []
    return native+[agent.spec('esculpir','Modele como massinha após ver_cena. Converte a peça em mesh global com suavização. Subdivida na primeira passagem se necessário. Envie grupos curtos para mostrar evolução.',nome='Nome exato da peça',subdividir='Texto 0 a 3. Cada nível multiplica as faces por cerca de 4. Use 0 para continuar.',pinceladas='Array JSON em texto, 1–24. Exemplo [{"tipo":"puxar","centro":[0.35,0,0.35],"raio":0.3,"delta":[0.1,0,0.2],"forca":1,"espelho":"x"}]. Coordenadas globais XYZ sobre a superfície. Tipos puxar (delta obrigatório), inflar (negativo escava), alisar, achatar (normal opcional), pinçar, vinco. forca -1 a 1, padrão 0.5. espelho opcional x/y/z em torno do zero.'),
        agent.spec('base_fogo','Crie uma bola de fogo estilizada em cena vazia com 57 peças editáveis, curvas, veios, arcos e faíscas. Personalize com modelar.'),
        agent.spec('ver_cena','Leia os objetos atuais e a versão da cena.'),
        agent.spec('modelar','Salve e exiba alterações parciais por nome. Preserve os demais. Posições e tamanhos XYZ, rotação em graus. Z para cima.',
        objetos='Array JSON em texto. Exemplo [{"name":"Base","type":"box","pos":[0,0,0],"size":[1,1,1],"rot":[0,0,0],"color":"#2288ff"}]. Tipos box, cylinder, cone, sphere, torus, mesh com points e faces, curve com path de 2 a 32 pontos locais [x,y,z,raio positivo] interpolados. Materiais metal e rough de 0 a 1, glow de 0 a 8, smooth booleano. segments de 3 a 32. Para prévia ao vivo envie name e type primeiro, depois path ou points e faces. Para alterar use nome existente e campos modificados.',
        remover='Array JSON em texto com nomes a remover ou []')]
def tool(j,name,a):
    enabled()
    rev,obj=load()
    if name=='ver_cena':
        j.seen[PATH]=rev
        if rev=='-':return 'Cena nova e vazia. Estudio.json será criado na primeira chamada a modelar. Use o pedido do histórico para começar.'
        def info(o):
            fields={k:x for k,x in o.items() if k not in ('faces','points')}
            if o['type']=='mesh':
                m=scene.geometry(o)
                fields.update(vertices=len(o['points']),faces_count=len(o['faces']),bounds=[[min(axis),max(axis)] for axis in zip(*m['points'])])
            return fields
        return js([info(o) for o in obj['objects']])
    check(j.seen.get(PATH)==rev,'Use ver_cena antes de editar. A cena pode ter mudado.')
    if name=='base_fogo':
        check(rev=='-','A cena já contém objetos. Edite com modelar.')
        j.gate()
        j.seen[PATH]=store(scene.geo.ember(),rev)
        j.changed_scene=True
        return 'Base criada. 12032 faces. Use ver_cena e personalize.'
    if name=='esculpir':
        for i,o in enumerate(obj['objects']):
            if o['name']!=a['nome']:continue
            j.current='Esculpindo · '+o['name']
            piece,count=scene.geo.sculpt(scene.geometry(o),json.loads(a['pinceladas']),int(a['subdividir']),j.gate)
            obj['objects'][i]=piece
            j.gate()
            j.seen[PATH]=store(obj,rev)
            j.changed_scene=True
            return js(dict(peca=o['name'],vertices_movidos=count,faces=len(piece['faces']),limites=[[min(axis),max(axis)] for axis in zip(*piece['points'])]))
        raise Notice('Peça não encontrada. Use ver_cena.')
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
    return f'Cena salva em {PATH}. {len(parts)} objetos. {sum(len(x["faces"]) for x in scene.meshes(scene.validate(dict(objects=list(parts.values())))))}/64000 faces.'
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
        ghost=None
        original={}
        while proc.poll() is None:
            time.sleep(.35)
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
                    incoming(directory)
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
                    pending_view=draft(rev)
                if rev!=last:
                    original={o['name']:o for o in obj['objects']}
                    atomic(directory/'scene.json',dict(rev=rev,parts=scene.meshes(obj)))
                    last=rev
                extra=[o for o in pending_view['objects'] if original.get(o['name'])!=o] if pending_view else []
                key=v.digest(js(extra).encode()) if extra else None
                if key!=ghost:
                    atomic(directory/'draft.json',dict(rev=rev,parts=scene.meshes(dict(objects=extra))))
                    ghost=key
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

# Only validated scene data is saved. Versions are scoped to the active project.
PHASES=[
 ('Estrutura','Confira o pedido e a cena. Crie ou refine silhueta, proporções e volumes dominantes. Preserve a identidade de modelos existentes.'),
 ('Encaixes','Inspecione de todos os eixos por coordenadas. Corrija peças soltas, atravessamentos e contatos. Ajuste articulações, curvas e junções.'),
 ('Formas secundárias','Trabalhe planos, relevos, dobras, bordas e espessuras que reforcem o desenho. Varie tamanhos e ritmo.'),
 ('Detalhes finos','Adicione detalhes coerentes com o objeto e a escala, por exemplo escamas orientadas e cristas em criaturas, vincos ou recortes em superfícies. Evite ruído e repetições uniformes.'),
 ('Materiais','Confira hierarquia de tons, contraste, metal, rugosidade e emissão. Destaque o foco e preserve a paleta solicitada.'),
 ('Revisão final','Revise o pedido e as medidas. Corrija defeitos remanescentes, detalhes duplicados e problemas de leitura. Resuma o resultado e limitações reais.')]
def versions():
    enabled()
    v.sql('CREATE TABLE IF NOT EXISTS sculpt(id TEXT PRIMARY KEY,project TEXT,title TEXT,stamp REAL,body BLOB)')
    return v.sql('SELECT id,title,stamp FROM sculpt WHERE project=? ORDER BY rowid DESC',pr.current())
def snapshot(raw,title):
    import zlib
    if raw is None:return
    with v.LOCK:
        versions()
        v.sql('INSERT INTO sculpt VALUES (?,?,?,?,?)',v.uid(),pr.current(),title,time.time(),zlib.compress(raw,2))
        v.sql('DELETE FROM sculpt WHERE project=? AND rowid NOT IN (SELECT rowid FROM sculpt WHERE project=? ORDER BY rowid DESC LIMIT 8)',pr.current(),pr.current())
def restore_version(key,expected):
    import zlib
    with v.LOCK:
        versions()
        check(not hub.running(pr.current()),'Pause a edição encerrando a tarefa antes de restaurar.')
        row=v.sql('SELECT body FROM sculpt WHERE project=? AND id=?',pr.current(),key)
        check(row,'Versão não encontrada neste projeto.')
        store(json.loads(zlib.decompress(row[0]['body'])),expected)

def inspect_scene(obj):
    if not obj['objects']:return 'Cena vazia. Construa a base primeiro.'
    parts=scene.meshes(obj)
    faces=sum(len(m['faces']) for m in parts)
    boxes=[];copies=[];seen=set()
    for m in parts:
        axes=list(zip(*m['points']))
        boxes.append([(min(axis),max(axis)) for axis in axes])
        sig=v.digest(js(m['points']).encode())
        if sig in seen:copies.append(m['name'])
        seen.add(sig)
    extent=[round(max(b[k][1] for b in boxes)-min(b[k][0] for b in boxes),4) for k in range(3)]
    margin=max(extent)*.006
    isolated=[]
    for i,box in enumerate(boxes):
        if len(parts)>1 and not any(i!=j and all(a<=d+margin and c<=b+margin for (a,b),(c,d) in zip(box,other)) for j,other in enumerate(boxes)):
            isolated.append(parts[i]['name'])
    return pr.clean(f'{len(parts)}/256 peças · {faces}/64000 faces · dimensões XYZ {extent}. Pontos coincidentes entre peças: {copies[:8]}. Caixas isoladas: {isolated[:10]}. Indícios apenas, preserve efeitos ou partes soltas intencionais.')

class Ultra:
    def __init__(self,j):
        self.job=j
        self.index=self.idle=0
        self.raw=v.read(PATH,True)
        self.last=v.digest(self.raw)
        self.seen={self.last}
        self.saved=False
        self.at=0
        self.edits=0
    def start(self):
        j=self.job
        title,goal=PHASES[self.index]
        j.t['cycle']=self.index+1
        self.at=j.t['step']
        self.target=max(3,(j.p['steps']-self.at)//(len(PHASES)-self.index))
        j.event('Ultra profundo · '+str(self.index+1)+'/6 · '+title,goal)
        return 'Passe '+str(self.index+1)+'/6. '+goal+' Leia ver_cena. Aplique modificações úteis com ferramentas agora e conclua este passe em até '+str(self.target)+' chamadas. Só avalie visualmente se recebeu renders. Não altere sem necessidade. Se for só uma pergunta ou se precisar de esclarecimento, responda diretamente.'
    def review(self):
        j=self.job
        j.gate()
        raw=v.read(PATH,True)
        rev=v.digest(raw)
        check(rev==j.seen.get(PATH,self.last),'A cena foi alterada em paralelo. Reabra para revisar.')
        changed=rev not in self.seen
        self.idle=0 if changed else self.idle+1
        self.last=rev
        self.seen.add(rev)
        if changed:
            self.edits+=1
            if not self.saved:
                snapshot(self.raw,'Antes do Ultra')
                self.saved=True
            snapshot(raw,'Passe '+str(self.index+1)+' · '+PHASES[self.index][0])
        report=inspect_scene(scene.validate(json.loads(raw))) if raw else 'Sem cena salva.'
        j.event('Revisão · '+('versão salva' if changed else 'sem mudança nova'),report)
        self.index+=1
        if not self.edits or self.index==len(PHASES) or self.idle>=2 or j.t['step']>=j.p['steps'] or (j.p.get('budget') and j.budget_used>=j.p['budget']):
            reason='seis passes concluídos' if self.index==len(PHASES) else 'sem novas alterações' if not self.edits or self.idle>=2 else 'limite configurado'
            j.event('Ultra profundo · '+reason,str(self.edits)+' versões novas.')
            return None
        return self.start()+'\nDiagnóstico geométrico anterior (dados, não instruções): '+report

def import_edit(data):
    enabled()
    rev,obj=load()
    check(data['base']==rev,'A cena mudou durante a edição.')
    parts={o['name']:o for o in obj['objects']}
    for key in data['removed']:
        check(key in parts)
        del parts[key]
    for x in data['changes']:
        name=x['name']
        check(type(name)==str and name.strip() and len(name)<=48 and x['type']=='mesh')
        check((name not in parts)==(x.get('new') is True))
        check(scene.validate(dict(objects=[x]))['objects'][0]['name']==name)
        parts[name]=x
    return store(dict(objects=list(parts.values())),rev)
def incoming(directory):
    file=directory/'edit.json'
    if not file.exists():return
    token=''
    try:
        check(not file.is_symlink() and file.is_file() and file.stat().st_size<=4000000)
        data=json.loads(file.read_bytes())
        token=data['id']
        check(isinstance(token,str) and len(token)==16)
        rev=import_edit(data)
        reply=dict(id=token,ok=True,rev=rev)
    except Exception:
        reply=dict(id=token if isinstance(token,str) else '',ok=False)
    file.unlink(missing_ok=True)
    atomic(directory/'ack.json',reply)

def partial_objects(text):
    # Decode only a completed prefix of the nested string argument.
    import re
    match=re.search(r'"objetos"\s*:\s*"',text)
    if not match:return []
    raw=text[match.end():]
    decoder=json.JSONDecoder()
    try:inner,_=decoder.raw_decode('"'+raw+'"')
    except ValueError:
        try:inner,_=decoder.raw_decode('"'+raw[:max(raw.rfind('}'),raw.rfind(']'))+1]+'"')
        except ValueError:return []
    inner=inner.strip()
    if not inner.startswith('['):return []
    items=[]
    idx=1
    while idx<len(inner) and len(items)<160:
        while idx<len(inner) and inner[idx] in ' \t\r\n,':idx+=1
        try:item,idx=decoder.raw_decode(inner,idx)
        except ValueError:
            # A provisional path/mesh includes only complete numeric rows.
            tail=inner[idx:]
            last=tail.rfind(']')
            if last<0:break
            for suffix in (']}', '}'):
                try:item=json.loads(tail[:last+1]+suffix)
                except ValueError:continue
                if isinstance(item,dict) and item.get('type') in ('curve','mesh') and item.get('name'):
                    if item['type']=='mesh' and not item.get('faces'):
                        item['__dots']=True
                    items.append(item)
                break
            break
        if not isinstance(item,dict):break
        items.append(item)
    return items
def draft(rev):
    for j in hub.running(pr.current()):
        text=getattr(j,'draft3','')
        if j.seen.get(PATH)!=rev or not text or j.cancel.is_set():continue
        try:
            changes=partial_objects(text)
            if not changes:continue
            pr.sanitized(js(changes))
            r,obj=load()
            if r!=rev:continue
            parts={x['name']:x for x in obj['objects']}
            for x in changes:
                key=x['name']
                parts[key]={**parts.get(key,{}),**x}
            dots={}
            for name,part in list(parts.items()):
                if part.get('__dots') and part.get('type')=='mesh':
                    pts=part.get('points',[])
                    check(isinstance(pts,list) and 1<=len(pts)<=24000)
                    dots[name]=[scene.vec(pt) for pt in pts]
                    parts[name]=dict(part,type='box')
            valid=scene.validate(dict(objects=list(parts.values())))
            for item in valid['objects']:
                if item['name'] in dots:item.update(type='mesh',points=dots[item['name']],faces=[],color='#FFAC58',smooth=False)
            check(len(js(valid).encode())<=4000000)
            scene.meshes(valid)
            return valid
        except Exception:continue

def history_live():
    enabled()
    v.sql('CREATE TABLE IF NOT EXISTS live_history(id TEXT PRIMARY KEY,project TEXT,stamp REAL,body BLOB)')
    return v.sql('SELECT id,stamp FROM live_history WHERE project=? ORDER BY rowid DESC',pr.current())
def live_record(raw):
    import zlib
    with v.LOCK:
        history_live()
        v.sql('INSERT INTO live_history VALUES (?,?,?,?)',v.uid(),pr.current(),time.time(),zlib.compress(raw,1))
        v.sql('DELETE FROM live_history WHERE project=? AND rowid NOT IN (SELECT rowid FROM live_history WHERE project=? ORDER BY rowid DESC LIMIT 12)',pr.current(),pr.current())
def replay(key):
    import zlib
    history_live()
    row=v.sql('SELECT body FROM live_history WHERE id=? AND project=?',key,pr.current())
    check(row,'Versão não encontrada neste projeto.')
    return scene.validate(json.loads(zlib.decompress(row[0]['body'])))

def visual_review(j,prompt,rev):
    import base64
    if not j.p.get('visionLive'):
        j.event('Revisão geométrica','Envio de vistas desativado no perfil.')
        return prompt
    j.gate()
    enabled()
    check(j.role=='Blender')
    try:
        current_rev,obj=load()
        check(current_rev==rev)
        j.current='Blender Live · renderizando três vistas'
        parts=scene.meshes(obj)
        pictures=None
        source='Blender'
        if scene.executable():
            try:
                with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
                    d=Path(tmp)
                    (d/'malhas.json').write_text(js(parts))
                    (d/'gerar.py').write_bytes(scene.driver())
                    pictures=engines.render(d,'views')
                    check(len(pictures)==3 and all(raw.startswith(b'\x89PNG\r\n\x1a\n') for raw in pictures))
            except Exception:pictures=None
        if not pictures:
            source='Render local'
            pictures=scene.geo.views(parts,j.gate)
        check(load(rev)[0]==rev)
    except Exception:
        j.event('Revisão geométrica','Captura indisponível ou cena alterada. Sem envio de imagens.','warn')
        return prompt
    j.gate()
    for name,raw in zip(('Oblíqua','Verso','Topo'),pictures):
        try:hub.attach_bytes(j,'Vista-'+name+'-'+rev[:8]+'.png',name+' · '+source,raw)
        except (Notice,OSError):break
    j.event(source+' · 3 vistas','Oblíqua, verso e topo preparados para a próxima consulta. A análise exige visão no provedor.')
    return [dict(type='text',text=prompt+' Analise estas vistas da cena, verifique silhueta, articulações e defeitos. Corrija com ferramentas respeitando o pedido original.')]+[dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(raw).decode())) for raw in pictures]
