"""Local queue tests, with a deterministic provider and no network."""
import time,threading,json,io,zipfile
from unittest.mock import patch
import agent,vault as v,projects as pr,queuehub as h,gateway as g,rate,geometry,scene,creative,islands,studio
def local(ok,reject):
    h.init()
    h.memory_low=lambda:False
    def wait(f):
        until=time.monotonic()+8
        while not f():
            if time.monotonic()>until:raise AssertionError('Espera: '+str([(x.role,x.current,x.t['error']) for x in h.running()]))
            time.sleep(.012)
    def join():
        wait(lambda:not h.jobs)
    def answered(text):return dict(role='assistant',content=text),12
    def calls(*pairs):
        return dict(role='assistant',content='',tool_calls=[dict(id=str(i),type='function',function=dict(name=n,arguments=v.js(a))) for i,(n,a) in enumerate(pairs)]),10
    old=pr.current()
    pr.select('Atividade',True)
    v.write('alvo.txt',b'alpha','-')
    x=agent.Job('','A','auto',False)
    y=agent.Job('','B','chat',False)
    ready=threading.Barrier(3)
    go=threading.Event()
    def mock(p,msgs,tools,j):
        if j.t['step']==1:
            ready.wait(6)
            go.wait(6)
            if j is y:return answered('inicial')
            return calls(('ler',dict(arquivo='alvo.txt')),('listar',{}))
        if j is y:return answered(msgs[-1]['content'])
        if j.t['step']==2:
            if 'alpha' not in msgs[-2]['content']:raise AssertionError('contexto incorreto')
            return calls(('escrever',dict(arquivo='alvo.txt',conteudo='beta')),('anexar',dict(arquivo='alvo.txt',titulo='teste')))
        return answered('pronto')
    with patch.object(g,'complete',mock):
        h.launch(x);h.launch(y)
        ready.wait(6)
        ok(len(h.running())==2 and h.active_calls==2)
        h.act(y,'steer',{'text':'correção'})
        h.act(y,'pause',{'paused':True})
        pr.select('Segundo',True)
        v.write('alvo.txt',b'gamma','-')
        go.set()
        wait(lambda:x.done)
        ok(y.paused.is_set() and not y.done)
        h.act(y,'pause',{'paused':False})
        join()
    ok(v.read('alvo.txt')==b'gamma')
    ok(x.t['answer']=='pronto' and y.t['answer']=='correção')
    ok(len(x.t['files'])==1)
    data=dict(chat=x.chat,id=x.t['files'][0]['id'])
    reject(h.attachment,data)
    pr.select('Atividade')
    ok(v.read('alvo.txt')==b'beta')
    v.write('alvo.txt',b'novo',v.digest(b'beta'))
    ok(h.attachment(data)==b'beta')
    reject(agent.run_tool,x,'escrever',dict(arquivo='alvo.txt',conteudo='conflito'))
    reject(agent.run_tool,x,'anexar',dict(arquivo='../../cred',titulo='inválido'))
    reject(h.attachment,dict(chat=y.chat,id=data['id']))
    ok(all(r['state']=='concluída' for r in h.finished()))
    j=agent.Job('','Equipe','dev',False)
    meet=threading.Barrier(2)
    def agents(p,msgs,tools,t):
        if t.parent:
            meet.wait(6)
            return answered('ok '+t.role)
        if t.t['step']==1:
            return calls(('delegar',dict(equipe=v.js([dict(papel=n,tarefa='revisar') for n in ('Revisão','Mapa')]))))
        return answered(msgs[-1]['content'])
    with patch.object(g,'complete',agents):
        h.launch(j);join()
    ok(j.delegated==2 and 'ok Revisão' in j.t['answer'] and 'ok Mapa' in j.t['answer'])
    ok(len(h.finished())==5)
    w=agent.Job('','Interrompida','auto',False)
    w.managed=True
    h.mark(w)
    h.init()
    ok(any(e['state']=='interrompida' for e in h.finished()))
    with patch.object(g,'complete',return_value=answered('retomada')):
        r=h.resume(w.id);join()
        ok(v.history(r['chat'])[-1]['answer']=='retomada')
    r=agent.Job('','cancelar','auto',False)
    r.paused.set()
    h.launch(r);h.act(r,'stop',{});join()
    ok(bool(r.t['error']))
    p=dict(g.DEFAULT,base='https://unit.example/v1',rpm=7)
    rate.reserve(p=p)
    ok(rate.meter(p)['cap']==7 and rate.meter(p)['used']==1)
    reject(rate.reserve,None,dict(p,name='Outra rota'))
    reject(g.profile,dict(g.DEFAULT,rpm=31))
    reject(g.profile,dict(g.DEFAULT,rpm=0))
    ok(rate.cap(dict(p,rpm=3))==3)
    game=islands.create('jogo.rbxlx','Ilhas',False,5)
    raw=v.read(game['mapa'])
    ok(game['pacote']=='jogo.zip')
    if studio.xml_ready():ok(len(studio.scripts(raw))==2 and len(islands.outline(raw))>=7)
    else:ok(game['relatorio'].get('sem_xml'))
    with patch.object(studio,'xml_ready',return_value=False):
        exported=islands.create('local.rbxlx','Ilhas',False,5)
        ok(exported['relatorio']['sem_xml'] and v.read('local.rbxlx')==raw)
        reject(studio.scripts,raw)
        reject(islands.validate,raw)
    with zipfile.ZipFile(io.BytesIO(v.read(game['pacote']))) as z:
        ok(z.read('Pomar.rbxlx')==raw and b'local save=false' in z.read('src/Pomar.server.luau'))
        ok('tree' in json.loads(z.read('default.project.json')))
    reject(islands.create,'jogo.rbxlx','Teste',False,42)
    reject(islands.create,'../out.rbxlx','Teste',False,42)
    tree=geometry.tree(18,2)
    glb=scene.generate(tree,'glb')
    ok(len(geometry.parse(glb,'a.glb'))==7)
    ok(len(geometry.parse(scene.generate(tree,'obj'),'a.obj')[0]['faces'])>1000)
    reject(geometry.tree,0,0)
    reject(geometry.mesh,dict(points=[[0,0,0]]*3,faces=[[0,1,99]]))
    reject(agent.run_tool,w,'anexar',dict(arquivo='token.key',titulo='x'))
    ok('delegar' not in w.names and 'arvore' in w.names and 'anexar' in w.names)
    ok('delegar' in j.names and not h.running())
    from unittest.mock import Mock
    pic=agent.Job('','Imagem','work',False)
    spec=dict(arquivo='azul.png',cor='#2E86DE',largura='512',altura='512')
    ok('imagem_cor' in pic.names and 'imagem_cor' not in agent.Job('','Leitura','read',False).names)
    with patch.object(pic,'ask',side_effect=v.Notice('Cancelado')):
        reject(agent.run_tool,pic,'imagem_cor',spec)
        ok(v.read('azul.png',True) is None)
    with patch.object(pic,'ask',Mock()) as ask:
        info=json.loads(agent.run_tool(pic,'imagem_cor',spec))['anexado']
        ok(ask.call_count==1 and len(pic.t['files'])==1)
        reject(agent.run_tool,pic,'imagem_cor',spec)
    data=h.attachment(dict(chat=pic.chat,id=info['id']))
    ok(data==v.read('azul.png') and data.startswith(b'\x89PNG\r\n\x1a\n'))
    ok(data[16:24]==(512).to_bytes(4,'big')*2 and b'PLTE'+bytes.fromhex('2e86de') in data)
    for key,bad in [('arquivo','../x.png'),('arquivo','a.txt'),('cor','fff'),('largura','0'),('altura','4097')]:
        reject(agent.run_tool,pic,'imagem_cor',{**spec,key:bad})
    pr.select('Busca',True)
    c=v.newchat('Teste')
    v.save(c,dict(user='Uma Árvore',answer='Fruta rara',notes=['Correção'],events=['oculto']))
    v.save(c,dict(user='Mais uma',answer='Árvore azul'))
    hit=v.search_chats('arvore')
    ok(len(hit)==1 and hit[0]['snippet']=='Árvore azul')
    ok(hit[0]['turnId']==v.history(c,ids=True)[-1]['turnId'] and 'turnId' not in v.history(c)[-1])
    ok(v.search_chats('frUTA')[0]['id']==c and v.search_chats('Correcao')[0]['id']==c)
    ok(not v.search_chats('oculto'))
    reject(v.search_chats,' ')
    reject(v.search_chats,'z'*101)
    pr.select(old)
    ok(not v.search_chats('Fruta rara') and not v.history(c,ids=True))

    import commands,atelier
    first=pr.new_session('Estúdio')
    ok(pr.isolated() and first==pr.current())
    owner=agent.Job('','Criar','auto',False)
    ok('terminal' in owner.names)
    def cli(s):return agent.run_tool(owner,'terminal',{'comando':s})
    for s in ['cat ../a','cat /etc/passwd','touch secret.txt','touch credentials/data','sh -c id','ls ; id','touch a.pem','touch .projetos/a']:
        reject(cli,s)
    cli('mkdir fotos')
    cli('touch fotos/base.txt')
    cli('cp fotos/base.txt copia.txt')
    reject(cli,'rm copia.txt')
    ok(cli('cat copia.txt')=='')
    cli('rm copia.txt')
    ok(v.read('copia.txt',True) is None)
    j=atelier.job('','Criar')
    ok({'ver_cena','modelar'}<=j.names)
    item=dict(objetos='[{"name":"Base","type":"box"}]',remover='[]')
    reject(agent.run_tool,j,'modelar',item)
    agent.run_tool(j,'ver_cena',{})
    agent.run_tool(j,'modelar',item)
    view=atelier.api({})
    ok(bool(view['parts']))
    ok('parts' not in atelier.api(dict(known=view['hash'])))
    agent.run_tool(j,'modelar',dict(objetos='[{"name":"Base","color":"#223344"}]',remover='[]'))
    ok(atelier.load()[1]['objects'][0]['color']=='#223344')
    reject(atelier.store,view['scene'],view['hash'])
    second=pr.new_session('Estúdio')
    ok(first!=second and pr.isolated() and not v.files())
    ok(atelier.load()[0]=='-')
    reject(commands.command,['cat','fotos/base.txt'])
    pr.select(first)
    ok(v.read('fotos/base.txt')==b'')
    pr.select(old)
    pr.new_session('Reconexão')
    missing=agent.Job('','Verificar','auto',False)
    ok('modelar' in missing.names and 'ainda não salva' in agent.run_tool(missing,'ler',dict(arquivo=atelier.PATH)))
    fail=atelier.job('','Crie uma torre de madeira')
    fail.p['model']='demo-free'
    fail.p['stream']=True
    v.put(rate.STORE,{})
    with patch.object(g,'request',side_effect=ConnectionResetError()),patch.object(fail.cancel,'wait'),patch.object(rate,'reserve'):
        fail.run()
    ok('ConnectionResetError' in fail.t['error'] and fail.t['requests']==2)
    ok(not v.files())
    fail.managed=True
    h.mark(fail,'falhou')
    cont=atelier.job(fail.chat,'Continua')
    cont.p['autoBlend']=False
    recorded=[]
    def resume_model(p,msgs,tools,j):
        recorded.append(v.js(msgs))
        if j.t['step']==1:return calls(('ver_cena',{}))
        if j.t['step']==2:return calls(('modelar',item))
        return answered('Feito')
    with patch.object(g,'complete',resume_model):cont.run()
    ok('torre de madeira' in recorded[0] and 'interrompida' in recorded[0])
    ok('Cena nova' in recorded[1] and not cont.t['error'])
    ok(atelier.load()[1]['objects'][0]['name']=='Base')
    with patch.object(h,'launch',side_effect=lambda j:j):
        recovered=h.resume(fail.id)
        ok(recovered.role=='Blender' and recovered.names==cont.names)
    class Response(io.BytesIO):
        def getheader(self,*args):return 'text/event-stream'
    def stream(text,finish=None):
        return Response(('data: '+v.js(dict(choices=[dict(delta=dict(content=text),finish_reason=finish)]))+'\n\n').encode())
    for model,first,count in [('demo-free','',2),('demo-free','Parcial',1),('demo','',1)]:
        j=atelier.job('','Teste')
        j.p.update(stream=True,model=model)
        with patch.object(g,'request',side_effect=[(io.BytesIO(),stream(first)),(io.BytesIO(),stream('Sucesso','stop'))]),patch.object(j.cancel,'wait'),patch.object(rate,'reserve'):
            j.run()
        ok(j.t['requests']==count and j.t['answer']==('Sucesso' if count==2 else first))
        ok(bool(j.t['error'])==(count==1))
    pr.select(old)
    pr.new_session('Materiais')
    meta=dict(id='model-x',context_length=120000,top_provider=dict(max_completion_tokens=16000),supported_parameters=dict(reasoning_effort=dict(enum=['low','high','max'])))
    p=g.profile(dict(g.config(),model='model-x',effort='high',quality='refinado'))
    with patch.object(g,'catalog',return_value=[dict(id='wrong',context_length=1),meta]):
        ok(g.capabilities(p)==dict(context=120000,output=16000,efforts=['low','high','max']))
        reject(g.capabilities,dict(p,model='model-x-free'))
    ok(g.metadata({'supported_parameters':['reasoning_effort']})==dict(context=None,output=None,efforts=[]))
    reject(g.profile,dict(p,effort='invalid value'))
    for effort in ['','max']:
        with patch.object(rate,'reserve'),patch.object(g,'request',return_value=(io.BytesIO(),stream('OK','stop'))) as api:
            j=agent.Job('','Pergunta','chat',False)
            g.complete(dict(p,effort=effort,stream=True),[dict(role='user',content='OK')],[],j)
            body=api.call_args.args[1]
            ok(body.get('reasoning_effort')==(effort or None))
    with patch.object(rate,'reserve'),patch.object(g,'request',return_value=(io.BytesIO(),io.BytesIO(b'{"choices":[{}]}'))) as api:
        ok(g.effort_test(p)['ok'] and api.call_args.args[1]['reasoning_effort']=='high')
    with patch.object(scene,'executable',return_value=None):
        j=atelier.job('','Criar')
        ok('modificar_blender' not in j.names)
    with patch.object(scene,'executable',return_value='blender'):
        ok('modificar_blender' in atelier.job('','Editar').names)
    reject(scene.validate,dict(objects=[dict(type='curve',path=[[1,2,3,1]])]))
    reject(scene.validate,dict(objects=[dict(type='sphere',metal=2)]))
    reject(atelier.bake,scene.validate(scene.SAMPLE),[dict(name='Base',subdivide=20)])
    agent.run_tool(j,'ver_cena',{})
    agent.run_tool(j,'base_fogo',{})
    reject(agent.run_tool,j,'base_fogo',{})
    fire=atelier.load()[1]
    parts=scene.meshes(fire)
    ok(len(parts)==57 and sum(len(x['faces']) for x in parts)==12032)
    ok(all(len(x['normals'])==len(x['points']) for x in parts))
    exported=geometry.parse(scene.glb(parts),'fire.glb')
    ok(len(exported)==57 and exported[0]['glow']>0)
    pr.select(old)
    pr.new_session('Ultra')
    initial=atelier.store(dict(objects=[dict(type='box',name='Base')]),'-')
    def cycle_mock(p,msgs,tools,j):
        cycle=j.t['cycle']
        if j.t['step']%3==1:return calls(('ver_cena',{}))
        if j.t['step']%3==2:return calls(('modelar',dict(objetos=v.js([dict(name='Base',size=[1,1,cycle+1])]),remover='[]')))
        return answered('Passe aplicado')
    def ultra_job():
        j=atelier.job('','Detalhe este objeto')
        j.p.update(quality='ultra',steps=36,autoBlend=False)
        return j
    u=ultra_job()
    with patch.object(g,'complete',cycle_mock):u.run()
    ok(not u.t['error'] and u.t['cycle']==6 and u.t['step']==18)
    ok(atelier.load()[1]['objects'][0]['size']==[1,1,7])
    rows=atelier.versions()
    ok(len(rows)==7 and rows[-1]['title']=='Antes do Ultra')
    reject(atelier.restore_version,rows[-1]['id'],initial)
    atelier.restore_version(rows[-1]['id'],atelier.load()[0])
    ok(atelier.load()[0]==initial)
    v.undo(atelier.PATH)
    ok(atelier.load()[1]['objects'][0]['size']==[1,1,7])
    u=ultra_job()
    def stall(p,msgs,tools,j):
        if j.t['cycle']==1:return cycle_mock(p,msgs,tools,j)
        return answered('Sem alterações')
    with patch.object(g,'complete',stall):u.run()
    ok(not u.t['error'] and u.t['step']==5 and u.t['cycle']==3)
    ok(len(atelier.versions())==8)
    u=ultra_job()
    u.p['steps']=2
    with patch.object(g,'complete',cycle_mock):u.run()
    ok(u.t['step']==2 and not u.t['error'])
    pr.new_session('Sem versões')
    ok(not atelier.versions())
    reject(atelier.restore_version,rows[0]['id'],'-')
    many=scene.validate(dict(objects=[dict(type='sphere',segments=20,name='Parte'+str(i)) for i in range(165)]))
    ok(sum(len(m['faces']) for m in scene.meshes(many))==33000)
    reject(scene.validate,dict(objects=[dict(type='box')]*257))
    ok(g.profile(dict(g.config(),quality='ultra'))['quality']=='ultra')
    pr.select(old)
    pr.new_session('Ao vivo')
    j=atelier.job('','Teste')
    agent.run_tool(j,'ver_cena',{})
    def projected(inner):
        j.draft3=v.js(dict(objetos=inner))[:-2]
        with patch.object(h,'running',return_value=[j]):return atelier.api(dict(live=True))
    proj=projected('[{"name":"A","type":"box"},{"name":"B","ty')
    ok(proj['draft'] and len(proj['delta'])==1 and not v.files())
    proj=projected('[{"name":"A","type":"mesh","points":[[0,0,0],[1,0,0],[0,1')
    cloud=list(proj['delta'].values())[0]
    ok(len(cloud['points'])==2 and not cloud['faces'])
    proj=projected('[{"name":"A","type":"mesh","points":[[0,0,0],[1,0,0],[0,1,0]],"faces":[[0,1,2],')
    ok(len(list(proj['delta'].values())[0]['faces'])==1 and not v.files())
    proj=projected('[{"name":"A","type":"curve","path":[[0,0,0,1],[1,0,0,0.2],')
    ok(proj['draft'] and len(proj['delta'])==1)
    j.stop()
    ok(not projected('[{"name":"A","type":"box"}]')['draft'])
    rev=atelier.store(dict(objects=[dict(name='A',type='box'),dict(name='B',type='sphere')]),'-')
    before=atelier.api(dict(live=True))
    partial=dict(name='A',type='mesh',points=[[1,1,0],[1,2,0],[1,1,1]],faces=[[0,1,2]])
    change=dict(base=rev,changes=[partial],removed=[])
    second=atelier.import_edit(change)
    ok(second!=rev)
    reject(atelier.import_edit,change)
    reject(atelier.import_edit,dict(base=second,changes=[dict(partial,name='../fora')],removed=[]))
    nextview=atelier.api(dict(live=True,display=rev,known=rev,pieces=before['order']))
    ok(len(nextview['delta'])==1 and nextview['order'][1]==before['order'][1])
    ok(atelier.load()[1]['objects'][0]['points']==partial['points'])
    history=atelier.api(dict(timeline=True))
    ok(len(history)==2 and len(atelier.replay(history[-1]['id'])['objects'])==2)
    ok(atelier.api(dict(restoreLive=history[-1]['id'],hash=second))['hash']==rev)
    j=atelier.job('','Teste')
    j.p['visionLive']=False
    with patch.object(atelier.engines,'render') as render:
        ok(atelier.visual_review(j,'Texto',rev)=='Texto' and not render.called)
    j.p['visionLive']=True
    with patch.object(scene,'executable',return_value=True),patch.object(atelier.engines,'render',return_value=[b'\x89PNG\r\n\x1a\n']*3):
        ok(len(atelier.visual_review(j,'Texto',rev))==4)
    pr.new_session('Histórico isolado')
    reject(atelier.replay,history[0]['id'])
    pr.select(old)
    import brasa
    pr.new_session('Brasa local')
    ok(brasa.state()['mode']=='off')
    reject(brasa.api,dict(action='save',mode='ai',minutes=5,prompt='teste'))
    reject(brasa.api,dict(action='save',mode='local',minutes=1))
    ok(brasa.api(dict(action='save',mode='local',minutes=15))['remaining']==0)
    ok(brasa.api(dict(action='tick')) is None)
    with patch.object(g,'complete') as provider:
        ok(brasa.api(dict(action='now'))['unread']==1 and not provider.called)
    ok(brasa.api(dict(action='seen'))['unread']==0)
    ok(len(studio.REPOS)==11)
    reject(studio.headless,'docs','file.rbxl','play')
    other=brasa.key()
    pr.select(old)
    ok(other!=brasa.key() and brasa.state()['mode']=='off')
    from unittest.mock import MagicMock
    dummy=MagicMock()
    dummy.names={'repositorio_pasta'}
    with patch.object(g,'request') as request:
        response=io.BytesIO(b'[{"path":"src","type":"dir"}]')
        request.return_value=(MagicMock(),response)
        ok('src' in agent.run_tool(dummy,'repositorio_pasta',dict(nome='rojo',arquivo='.')))
        ok(request.call_args.args[0]=='https://api.github.com/repos/rojo-rbx/rojo/contents/')
        reject(agent.run_tool,dummy,'repositorio_pasta',dict(nome='rojo',arquivo='../test'))
        ok(request.call_count==1)
    profile4=dict(g.DEFAULT,name='perfil teste',base='https://model.example/v1',rpm=3000,limit=132000,steps=10000)
    ok(rate.cap(g.profile(profile4))==3000)
    ok(rate.cap(g.profile(dict(profile4,rpm=6000)))==6000)
    for r in [0,1.2,6001,-1]:reject(g.profile,dict(profile4,rpm=r))
    reject(g.profile,dict(profile4,base=g.DEFAULT['base']))
    pr.new_session('Argila')
    j=atelier.job('','Escultura')
    ok('esculpir' in j.names)
    agent.run_tool(j,'ver_cena',{})
    agent.run_tool(j,'modelar',dict(objetos='[{"name":"Argila","type":"sphere","segments":24,"color":"#aa5522"}]',remover='[]'))
    def stroke(kind,n=0,**params):
        s=dict(tipo=kind,centro=[.5,0,0],raio=.34,forca=.45,espelho='x')
        s.update(params)
        return agent.run_tool(j,'esculpir',dict(nome='Argila',subdividir=str(n),pinceladas=v.js([s])))
    stroke('puxar',1,delta=[.2,0,0])
    piece=atelier.load()[1]['objects'][0]
    xs=[p[0] for p in piece['points']]
    ok(max(xs)>.55 and abs(max(xs)+min(xs))<.00001 and piece['color']=='#aa5522')
    ok(len(piece['faces'])>900 and piece['type']=='mesh')
    for kind in ['inflar','alisar','pinçar','vinco','achatar']:
        ok(json.loads(stroke(kind))['vertices_movidos']>0)
    rev,clay=atelier.load()
    ok(bool(atelier.api({})['parts']))
    ok(scene.glb(scene.meshes(clay))[:4]==b'glTF')
    reject(lambda:stroke('inflar',raio=-1))
    reject(lambda:stroke('inflar',centro=[80,80,80]))
    reject(stroke,'inflar',3)
    reject(stroke,'puxar')
    ok(atelier.load()[0]==rev)
    pr.select(old)
    pr.new_session('Vistas locais')
    rev=atelier.store(scene.SAMPLE,'-')
    j=atelier.job('','Vistas')
    j.p['visionLive']=True
    with patch.object(scene,'executable',return_value=None):
        content=atelier.visual_review(j,'Confira',rev)
        ok(len(content)==4 and len(j.t['files'])==3)
        ok(len(set(part['image_url']['url'] for part in content[1:]))==3)
        ok(all(part['image_url']['url'].startswith('data:image/png;base64,iVBOR') for part in content[1:]))
        ok(atelier.visual_review(j,'Mudou','-')=='Mudou')
    paths=[]
    for f in j.t['files']:
        paths.append(f['path'])
        v.write(f['path'],h.attachment(dict(chat=j.chat,id=f['id'])), '-')
    j=atelier.job('','Faça igual',paths)
    ok(len(j.pictures)==3)
    reject(atelier.job,'','Acima do limite',paths+paths)
    j.p.update(model='demo-free',stream=True,quality='detalhado')
    class Plain(io.BytesIO):
        def getheader(self,*args):return 'application/json'
    with patch.object(rate,'reserve'),patch.object(g,'request',side_effect=[(io.BytesIO(),stream('','stop')),(io.BytesIO(),Plain(b'{"choices":[{"message":{"content":"ok"},"finish_reason":"stop"}]}'))]) as api:
        j.run()
        ok(j.t['answer']=='ok' and j.t['requests']==2)
        ok(api.call_args.args[1]['stream'] is False)
        ok(len(api.call_args.args[1]['messages'][-1]['content'])==4)
    for finish,why in [('length','length'),('content_filter','filtragem'),('tool_calls','argumentos')]:
        j=atelier.job('','Teste')
        j.p.update(model='demo-free',stream=True,quality='detalhado')
        with patch.object(rate,'reserve'),patch.object(g,'request',return_value=(io.BytesIO(),stream('',finish))) as api:
            j.run()
            ok(api.call_count==1 and why in j.t['error'])
    pr.select(old)
