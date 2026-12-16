"""Project-scoped capabilities. No command lines supplied by the model."""
import json,io,zipfile,re,time,subprocess,os,tempfile,base64,struct
from pathlib import Path
import vault as v, projects as pr, gateway as g, scene, geometry, engines, queuehub as hub, islands, studio
from vault import js,check,Notice
def specs(s,rights):
    out=[
        s('anexar','Mostre no chat uma cópia de um arquivo pronto, inclusive imagens ou vídeo. Não envia ao provedor.',arquivo='Caminho',titulo='Legenda'),
        s('inspecionar','Veja tamanho, tipo e SHA-256.',arquivo='Caminho'),
        s('compactar','Crie ZIP dos arquivos indicados e anexe.',arquivo='Novo .zip',itens='Array JSON serializado de caminhos'),
        s('criar_jogo','Crie novo jogo Pomar em RBXLX com cinco biomas, colheita, economia, interface e projeto Rojo. Personalize depois. Sem publicar.',arquivo='Novo .rbxlx',titulo='Nome do jogo',semente='Inteiro positivo'),
        s('validar_jogo','Verifique estrutura e scripts de um mapa local.',arquivo='Mapa'),
        s('analisar_luau','Triagem textual de script Luau, sem executá-lo.',arquivo='Caminho .lua ou .luau'),
        s('habilidade','Releia um guia aprovado no projeto.',nome='Nome de uma habilidade da biblioteca'),
        s('midia','Converta PNG/JPEG em miniatura ou extraia quadro/áudio MP3 de MP4 com FFmpeg.',arquivo='Entrada',tipo='miniatura, quadro ou audio',destino='Novo .png ou .mp3')]
    if rights.get('studio',True):
        out+=[s('revisar_imagem','Solicite aprovação para análise visual de uma imagem pelo provedor ativo na próxima etapa.',arquivo='PNG/JPEG/WebP de até 2 MiB',objetivo='O que analisar'),
              s('arvore','Gere uma árvore de malha detalhada como cena JSON e GLB anexado. Use blender para exportar outros formatos.',arquivo='Novo .json',semente='Inteiro',densidade='1 a 9'),
              s('prever_cena','Mostre contagem de faces, objetos e limites geométricos de uma cena.',arquivo='Cena JSON/OBJ/GLB')]
    if rights.get('repos',True):
        out+=[s('repositorio_arquivo','Leia conteúdo textual público de um repositório integrado com aprovação.',nome='testes ou render',arquivo='Caminho relativo no repositório')]
    return out
def probe():
    import agent
    p=g.config()
    check(p['key'] or p['auth']=='Nenhuma','Configure o perfil.')
    start=time.monotonic()
    job=agent.Job('','Teste de resposta. Responda apenas OK.','chat',False)
    try:
        job.p['limit']=min(p['limit'],512)
        job.t['step']=1
        reply,usage=g.complete(job.p,[{'role':'user','content':job.t['user']}],[],job)
        return dict(tempo=round(time.monotonic()-start,2),primeiro=job.t.get('ttft'),uso=usage,recebeu=bool(reply['content']),raciocinio=bool(job.thinking))
    finally:v.forget(job.chat)
def analyze(raw):
    text=pr.clean(raw.decode())
    alerts=[]
    for i,l in enumerate(text.splitlines(),1):
        for p,h in [(r'\bwhile\s+true\s+do','Confira se o laço cede controle.'),(r'\bWaitForChild\([^,)]*\)','Confira se o objeto existe.'),(r'\bTODO\b','Pendência'),(r':Connect\(','Confira a duração da conexão.')]:
            if re.search(p,l):alerts.append([i,h])
        if len(alerts)>=60:break
    return {'linhas':len(text.splitlines()),'revisar':alerts,'tipo':'Triagem textual, sem execução'}
def media(raw,kind):
    tool=engines.binary('ffmpeg')
    check(tool,'Use lume install video.')
    if kind=='miniatura':
        fmt='png_pipe' if raw.startswith(b'\x89PNG\r\n') else 'jpeg_pipe'
        check(fmt=='png_pipe' or raw.startswith(b'\xff\xd8'))
    else:
        check(kind in ('quadro','audio') and raw[4:8]==b'ftyp','Use MP4.')
        fmt='mov'
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as td,engines.render_lock:
        out=Path(td)/('saida.mp3' if kind=='audio' else 'saida.png')
        args=[tool,'-nostdin','-loglevel','error','-max_alloc','67108864','-threads','2','-protocol_whitelist','pipe','-f',fmt,'-i','pipe:0','-map_metadata','-1']
        args+=['-vn','-t','180','-b:a','128k'] if kind=='audio' else ['-frames:v','1','-vf','scale=720:720:force_original_aspect_ratio=decrease']
        r=subprocess.run(args+[str(out)],cwd=td,input=raw,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=65)
        check(r.returncode==0 and out.is_file() and out.stat().st_size<=v.LIMIT,'Não foi possível converter a mídia.')
        return out.read_bytes()
def run(j,name,a):
    path=a.get('arquivo','')
    def allow(label,target):
        if not j.autonomous:j.ask(label,target,js(a)[:3000])
        j.gate()
    if name=='revisar_imagem':
        check(j.managed and not j.terminal,'Revisão visual disponível no painel.')
        image=j.pics([path])
        j.ask('Enviar imagem ao modelo?',path+' · '+j.p['name'],a['objetivo'])
        with j.inbox_lock:
            check(j.picture_count<6,'Limite de imagens.')
            j.picture_count+=1
            j.inbox.append((a['objetivo'],image))
        return 'Imagem aprovada. Analise na próxima etapa.'
    if name=='anexar':return js(hub.attach(j,path,a['titulo']))
    if name=='inspecionar':
        b=v.read(path)
        return js(dict(bytes=len(b),sha256=v.digest(b),extensao=Path(path).suffix))
    if name=='compactar':
        items=json.loads(a['itens'])
        check(path.endswith('.zip') and isinstance(items,list) and 1<=len(items)<=100)
        allow('Criar ZIP?',path)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            size=0
            for item in dict.fromkeys(items):
                raw=v.read(pr.safer_file(item));size+=len(raw)
                check(size<=v.QUOTA)
                z.writestr(item,raw)
                check(buf.tell()<=v.LIMIT)
        v.write(path,buf.getvalue(),'-')
        return js(hub.attach(j,path,'Pacote'))
    if name=='prever_cena':
        parts=geometry.parse(v.read(path),path)
        points=[p for m in parts for p in m['points']]
        return js(dict(objetos=len(parts),faces=sum(len(m['faces']) for m in parts),vertices=len(points),
                       limites=[[min(q),max(q)] for q in zip(*points)]))
    if name=='arvore':
        check(path.endswith('.json'))
        dest=path[:-5]+'.glb'
        allow('Criar árvore e modelo?',path+' · '+dest)
        tree=geometry.tree(int(a['semente']),int(a['densidade']))
        data=scene.generate(tree,'glb')
        with v.LOCK:
            check(v.read(dest,True) is None,'Modelo já existe.')
            v.write(path,js(tree).encode(),'-')
            v.write(dest,data,'-')
        return js(hub.attach(j,dest,'Árvore · arraste para girar'))
    if name=='criar_jogo':
        allow('Gerar mapa e projeto Rojo?',path)
        info=islands.create(path,a['titulo'],False,int(a['semente']))
        for key in ['mapa','pacote']:hub.attach(j,info[key],key.capitalize())
        return js(info)
    if name=='validar_jogo':return js(islands.validate(v.read(path)))
    if name=='analisar_luau':return js(analyze(v.read(path)))
    if name=='midia':
        dest=pr.safer_file(a['destino'])
        check(dest.endswith('.mp3' if a['tipo']=='audio' else '.png'))
        allow('Converter mídia?',dest)
        v.write(dest,media(v.read(path),a['tipo']),'-')
        return js(hub.attach(j,dest,a['tipo']))
    if name=='habilidade':
        return pr.clean(v.get(pr.setting('skills'),{})[a['nome']])
    if name=='repositorio_arquivo':
        check(re.fullmatch(r'[\w./-]+',path,re.ASCII))
        url='https://api.github.com/repos/'+studio.REPOS[a['nome']]+'/contents/'+path
        j.ask('Ler arquivo público?',url,'O texto será enviado ao provedor.')
        conn,r=g.request(url)
        try:
            data=json.loads(r.read(800000))
            check(data['type']=='file' and data['encoding']=='base64')
            return pr.clean(base64.b64decode(data['content']).decode())[:32000]
        finally:conn.close()
    raise Notice('Ferramenta inválida.')

