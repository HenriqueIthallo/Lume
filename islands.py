"""Original cooperative Roblox starter. Local generation only, no publication."""
import io,zipfile,json,re
import vault as v,projects as pr,studio
from vault import check,js
SERVER=r'''-- Pomar das Ilhas. ServerScriptService. No external modules.
local Players=game:GetService("Players")
local Tween=game:GetService("TweenService")
local save=__SAVE__
local store
if save then
    store=game:GetService("DataStoreService"):GetDataStore("LumeOrchard_v1")
end
local rng=Random.new(__SEED__)
local world=Instance.new("Folder",workspace)
world.Name="Pomar"
local zones={
 {"Jardim",Color3.fromRGB(88,169,102),Color3.fromRGB(255,109,87)},
 {"Duna",Color3.fromRGB(240,181,94),Color3.fromRGB(180,83,199)},
 {"Geada",Color3.fromRGB(166,221,247),Color3.fromRGB(57,106,224)},
 {"Outono",Color3.fromRGB(219,123,60),Color3.fromRGB(255,201,64)},
 {"Aurora",Color3.fromRGB(100,93,184),Color3.fromRGB(49,242,211)}
}
local function part(name,size,pos,col,shape)
    local b=Instance.new("Part")
    b.Name=name
    b.Anchored=true
    b.Size=size
    b.Position=pos
    b.Color=col
    b.Material=Enum.Material.SmoothPlastic
    if shape then b.Shape=shape end
    b.Parent=world
    return b
end
local function tag(obj,txt)
    local gui=Instance.new("BillboardGui",obj)
    gui.Size=UDim2.fromOffset(180,42)
    gui.StudsOffset=Vector3.new(0,4,0)
    gui.MaxDistance=48
    local label=Instance.new("TextLabel",gui)
    label.Size=UDim2.fromScale(1,1)
    label.Text=txt
    label.BackgroundTransparency=1
    label.Font=Enum.Font.GothamBold
    label.TextColor3=Color3.new(1,1,1)
    label.TextStrokeTransparency=.4
    label.TextSize=16
end
local state={}
local function message(p,s)
    p:SetAttribute("Dica",s)
end
local function display(p,d)
    for _,k in ipairs({"Frutas","Cristais","Nivel","Missao","Ovos","Valor"}) do
        p:SetAttribute(k,d[k])
    end
end
local function joined(p)
    if state[p] then return end
    local d={Frutas=0,Cristais=0,Nivel=1,Missao=0,Ovos=0,Valor=0,ready=false}
    state[p]=d
    if save then
        local ok,data=pcall(function() return store:GetAsync(tostring(p.UserId)) end)
        if not ok then
            p:Kick("Progresso temporariamente indisponível. Tente de novo.")
            return
        end
        if type(data)=="table" then
            for k,x in pairs(d) do
                if type(x)=="number" and type(data[k])=="number" then d[k]=data[k] end
            end
        end
    end
    d.ready=true
    p:SetAttribute("Jogo",__TITLE__)
    display(p,d)
    message(p,"Colha frutas e leve ao guardião no centro.")
end
local function persist(p)
    local d=state[p]
    if not save or not d or not d.ready then return end
    local copy=table.clone(d)
    local ok=pcall(function()
        store:UpdateAsync(tostring(p.UserId),function() return copy end)
    end)
    if not ok then warn("Falha ao salvar progresso") end
end
Players.PlayerAdded:Connect(joined)
for _,p in ipairs(Players:GetPlayers()) do task.spawn(joined,p) end
Players.PlayerRemoving:Connect(function(p) persist(p) state[p]=nil end)
game:BindToClose(function()
    if not save then return end
    local remaining=0
    for _,p in ipairs(Players:GetPlayers()) do
        remaining=remaining+1
        task.spawn(function() persist(p) remaining=remaining-1 end)
    end
    local started=os.clock()
    while remaining>0 and os.clock()-started<25 do task.wait(.1) end
end)
local function prompt(b,what,fn)
    local q=Instance.new("ProximityPrompt",b)
    q.ActionText=what
    q.ObjectText=b.Name
    q.MaxActivationDistance=10
    q.HoldDuration=.22
    q.RequiresLineOfSight=false
    q.Triggered:Connect(function(p)
        local root=p.Character and p.Character:FindFirstChild("HumanoidRootPart")
        local d=state[p]
        if not root or not d or not d.ready or not q.Enabled or (root.Position-b.Position).Magnitude>12 then return end
        fn(p,d,q)
        display(p,d)
    end)
end
local wood=Color3.fromRGB(129,84,59)
local ball=Enum.PartType.Ball
part("Praça",Vector3.new(52,6,52),Vector3.new(0,-3,0),Color3.fromRGB(86,169,149))
local guide=part("Guardião",Vector3.new(3,4,3),Vector3.new(0,2,-9),Color3.fromRGB(35,61,95))
local head=part("Sol",Vector3.new(3,3,3),Vector3.new(0,5,-9),Color3.fromRGB(255,194,70),ball)
for _,x in ipairs({-.55,.55}) do
    part("Olho",Vector3.new(.32,.5,.32),Vector3.new(x,5,-7.63),Color3.new(.1,.1,.18),ball)
end
tag(head,"Entrega · 10 frutas = 1 ovo")
prompt(guide,"Entregar",function(p,d)
    if d.Frutas==0 then message(p,"Leve frutas ao guardião.") return end
    d.Cristais=d.Cristais+d.Valor
    d.Missao=d.Missao+d.Frutas
    d.Frutas=0
    d.Valor=0
    while d.Missao>=10 do d.Missao=d.Missao-10 d.Ovos=d.Ovos+1 end
    message(p,d.Ovos>=5 and "Coleção completa! Continue explorando." or "Entrega feita! Melhore a mochila na bancada.")
end)
local shop=part("Bancada",Vector3.new(5,3,4),Vector3.new(10,1.5,0),wood)
tag(shop,"Mochila · 25 cristais")
prompt(shop,"Melhorar",function(p,d)
    if d.Nivel>=6 then message(p,"Mochila máxima") return end
    if d.Cristais<25 then message(p,"Faltam cristais") return end
    d.Cristais=d.Cristais-25 d.Nivel=d.Nivel+1
    message(p,"Espaço para mais 3 frutas!")
end)
local water=part("Mar",Vector3.new(310,2,310),Vector3.new(0,-12,0),Color3.fromRGB(52,139,185))
water.Touched:Connect(function(hit)
    if Players:GetPlayerFromCharacter(hit.Parent) then hit.Parent:PivotTo(CFrame.new(0,6,0)) end
end)
for i,z in ipairs(zones) do
    local angle=(i-1)*math.pi*2/5
    local center=Vector3.new(math.sin(angle)*81,0,math.cos(angle)*81)
    local bridge=part("Ponte",Vector3.new(9,.9,49),center*.51-Vector3.new(0,.45,0),wood)
    bridge.CFrame=CFrame.new(bridge.Position)*CFrame.Angles(0,angle,0)
    bridge.Material=Enum.Material.WoodPlanks
    local island=part(z[1],Vector3.new(56,8,56),center-Vector3.new(0,4,0),z[2])
    tag(island,z[1])
    for k=1,9 do
        local t=k*2*math.pi/9
        local pos=center+Vector3.new(math.sin(t)*18,0,math.cos(t)*18)
        local h=rng:NextNumber(6,9)
        part("Tronco",Vector3.new(2,h,2),pos+Vector3.new(0,h/2,0),wood).Material=Enum.Material.Wood
        for n=1,3 do
            local a=n*math.pi*2/3
            part("Copa",Vector3.new(7,6,7),pos+Vector3.new(2*math.sin(a),h,2*math.cos(a)),z[2]:Lerp(Color3.new(1,1,1),.08*n),ball)
        end
        local fruit=part("Fruta",Vector3.new(2,2,2),pos+Vector3.new(-math.sin(t)*3,3,-math.cos(t)*3),z[3],ball)
        fruit.CanCollide=false
        local rare=k==i
        if rare then fruit.Material=Enum.Material.Neon fruit.Name="Fruta solar" end
        prompt(fruit,"Colher",function(p,d,q)
            if d.Frutas>=5+d.Nivel*3 then message(p,"Mochila cheia! Volte ao centro.") return end
            q.Enabled=false
            local bonus=math.floor(workspace:GetServerTimeNow()/60)%5+1==i
            d.Frutas=d.Frutas+1
            d.Valor=d.Valor+(rare and 6 or 2)*(bonus and 2 or 1)
            message(p,bonus and "Safra dupla!" or "Fruta colhida")
            Tween:Create(fruit,TweenInfo.new(.2),{Transparency=1,Size=Vector3.new(.15,.15,.15)}):Play()
            task.delay(12,function()
                Tween:Create(fruit,TweenInfo.new(.38),{Transparency=0,Size=Vector3.new(2,2,2)}):Play()
                q.Enabled=true
            end)
        end)
    end
end
'''
CLIENT=r'''local p=game:GetService("Players").LocalPlayer
local gui=Instance.new("ScreenGui")
gui.Name="PainelPomar"
gui.ResetOnSpawn=false
gui.Parent=p:WaitForChild("PlayerGui")
local card=Instance.new("TextLabel")
card.Position=UDim2.new(.03,0,.035,0)
card.Size=UDim2.new(.94,0,0,96)
local max=Instance.new("UISizeConstraint",card)
max.MaxSize=Vector2.new(440,96)
card.BackgroundColor3=Color3.fromRGB(18,40,54)
card.BackgroundTransparency=.08
card.Font=Enum.Font.GothamBold
card.TextColor3=Color3.fromRGB(185,246,208)
card.TextSize=14
card.TextWrapped=true
card.Parent=gui
Instance.new("UICorner",card).CornerRadius=UDim.new(0,16)
local function refresh()
    local function a(k) return p:GetAttribute(k) or 0 end
    card.Text=(p:GetAttribute("Jogo") or "Pomar").."   ·   Ovos "..a("Ovos").."/5   ·   "..a("Missao").."/10\nFrutas "..a("Frutas").."/"..(5+3*a("Nivel")).."    Cristais "..a("Cristais").."\n"..(p:GetAttribute("Dica") or "Carregando…")
end
p.AttributeChanged:Connect(refresh)
refresh()
'''
def xml(title,save,seed):
    from xml.etree import ElementTree as E
    check(type(seed)==int and 0<=seed<=2147483646)
    check(isinstance(title,str) and 1<=len(title)<=42 and title.isprintable())
    pr.sanitized(title)
    server=SERVER.replace('__SAVE__','true' if save else 'false').replace('__SEED__',str(seed)).replace('__TITLE__',json.dumps(title,ensure_ascii=False))
    root=E.Element('roblox',version='4')
    for val in ('null','nil'):E.SubElement(root,'External').text=val
    def item(parent,cls,name,src=None):
        b=E.SubElement(parent,'Item',{'class':cls,'referent':'RBX'+str(len(list(root.iter('Item')))+1)})
        p=E.SubElement(b,'Properties')
        E.SubElement(p,'string',name='Name').text=name
        if src:E.SubElement(p,'ProtectedString',name='Source').text=src
        return b
    w=item(root,'Workspace','Workspace')
    spawn=item(w,'SpawnLocation','Início').find('Properties')
    for key,val in [('Anchored','true'),('Neutral','true'),('CanCollide','true')]:
        E.SubElement(spawn,'bool',name=key).text=val
    cf=E.SubElement(spawn,'CoordinateFrame',name='CFrame')
    for k in ['X','Y','Z']+['R'+str(i)+str(j) for i in range(3) for j in range(3)]:
        E.SubElement(cf,k).text='1' if k in ('Y','R00','R11','R22') else '0'
    item(item(root,'ServerScriptService','ServerScriptService'),'Script','Pomar',server)
    pl=item(root,'StarterPlayer','StarterPlayer')
    item(item(pl,'StarterPlayerScripts','StarterPlayerScripts'),'LocalScript','Painel',CLIENT)
    return E.tostring(root,encoding='utf-8'),server
def outline(raw):
    if raw.startswith(b'<roblox!'):return studio.scripts(raw)
    studio.scripts(raw)
    from xml.etree import ElementTree as E
    root=E.fromstring(raw)
    rows=[]
    for el in root.iter('Item'):
        p=el.find('Properties')
        if p is None:continue
        rows.append(dict(kind=el.get('class'),name=p.findtext("*[@name='Name']",default='')[:100],properties=[e.get('name') for e in list(p)[:50]]))
        if len(rows)>=500:break
    return rows
def validate(raw,simulate=False):
    scripts=studio.scripts(raw)
    report=dict(scripts=len(scripts),objetos_inspecionados=len(outline(raw)),avisos=[],escopo='Estrutura local. Teste a execução no Studio.')
    kinds={s['kind'] for s in scripts}
    if 'Script' not in kinds:report['avisos'].append('Sem Script de servidor visível')
    if 'LocalScript' not in kinds:report['avisos'].append('Sem LocalScript visível')
    if simulate:
        check(any(s['name']=='Pomar' for s in scripts),'A simulação econômica é específica do Pomar.')
        state=[dict(frutas=0,ovos=0,cristais=0,missao=0) for _ in range(2)]
        for step in range(100):
            d=state[step%2]
            d['frutas']+=1
            if d['frutas']==5:
                d['missao']+=5;d['cristais']+=10;d['frutas']=0
                if d['missao']>=10:d['ovos']+=1;d['missao']-=10
        report['economia_teorica']=state
        report['escopo']='Modelo matemático da regra original. Não executa o Luau do mapa.'
    return report
def create(path,title,save,seed):
    check(path.endswith('.rbxlx'))
    raw,server=xml(title,save,seed)
    if studio.xml_ready():report=validate(raw,True)
    else:
        # Only the template just generated here can be exported without reading XML.
        report=dict(scripts=2,avisos=[studio.XML_HINT],sem_xml=True,escopo='Exportado sem releitura. Confira o RBXLX no Studio.')
    pack=io.BytesIO()
    with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('Pomar.rbxlx',raw)
        z.writestr('src/Pomar.server.luau',server)
        z.writestr('src/Painel.client.luau',CLIENT)
        z.writestr('default.project.json',js({'name':'Pomar','tree':{'$className':'DataModel','Workspace':{'$className':'Workspace','Inicio':{'$className':'SpawnLocation','$properties':{'Anchored':True,'Neutral':True}}},'ServerScriptService':{'$className':'ServerScriptService','Pomar':{'$path':'src/Pomar.server.luau'}},'StarterPlayer':{'$className':'StarterPlayer','StarterPlayerScripts':{'$className':'StarterPlayerScripts','Painel':{'$path':'src/Painel.client.luau'}}}}}))
        z.writestr('GUIA.txt','Abra Pomar.rbxlx no Studio e escolha Play. O cenário aparece ao iniciar o servidor. Alternativa para Rojo: use default.project.json. Teste com dois clientes, entrega de frutas, mochila cheia e renascimento. Use um place de testes. Salvamento '+('ativado, requer acesso a APIs.' if save else 'desativado.'))
    dest=path[:-6]+'.zip'
    with v.LOCK:
        check(v.read(dest,True) is None and v.read(path,True) is None,'Use um nome novo para o jogo.')
        pr.checkpoint()
        v.write(path,raw,'-')
        try:v.write(dest,pack.getvalue(),'-')
        except Exception:
            v.write(path,None,v.digest(raw),False)
            raise
    return dict(mapa=path,pacote=dest,relatorio=report)

