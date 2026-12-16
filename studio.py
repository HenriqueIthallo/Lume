"""Roblox project tools. XML, binary chunks and fail-closed headless runners."""
import io,sys,subprocess,struct,os,tempfile,json,re,zipfile
from pathlib import Path
import projects as p, vault as v,gateway as g
from vault import check,Notice,js
from releases import exe
REPOS={'rojo':'rojo-rbx/rojo','luau':'luau-lang/luau','testez':'Roblox/testez','stylua':'JohnnyMorganz/StyLua','gltf':'KhronosGroup/glTF','three':'mrdoob/three.js','blender':'blender/blender','docs':'Roblox/creator-docs','selene':'Kampfkarren/selene','testes':'Intelfy-Co/rbx-headless','render':'TabooHarmony/roblox-headless-renderer'}
def repo_info(name):
    check(name in REPOS)
    url='https://api.github.com/repos/'+REPOS[name]
    conn,r=g.request(url)
    try:
        a=json.loads(r.read(300000))
        return {k:a.get(k) for k in ('full_name','description','default_branch','updated_at','stargazers_count','license')}
    finally: conn.close()
def lz4(raw,size):
    i=0
    b=bytearray()
    def length(n):
        nonlocal i
        if n==15:
            while True:
                a=raw[i];i+=1;n+=a
                if a!=255: break
        return n
    while i<len(raw):
        flags=raw[i];i+=1
        n=length(flags>>4)
        check(i+n<=len(raw) and len(b)+n<=size)
        b.extend(raw[i:i+n]);i+=n
        if i==len(raw): break
        distance=int.from_bytes(raw[i:i+2],'little');i+=2
        check(0<distance<=len(b))
        n=length(flags&15)+4
        check(len(b)+n<=size)
        chunk=b[-distance:][:n]
        b.extend((chunk*((n+len(chunk)-1)//len(chunk)))[:n])
    check(len(b)==size)
    return bytes(b)
def zstd(data,size):
    with tempfile.TemporaryFile() as out:
        proc=subprocess.Popen([exe('zstd'),'-q','-d','-c','-M64MB'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=v.PRIVATE)
        import threading
        def feed():
            try: proc.stdin.write(data)
            except BrokenPipeError: pass
            finally: proc.stdin.close()
        t=threading.Thread(target=feed,daemon=True);t.start()
        try:
            b=proc.stdout.read(size+1)
            check(len(b)==size and proc.wait(8)==0,'Bloco Zstd inválido.')
            return b
        finally:
            if proc.poll() is None: proc.kill()
            proc.wait()
def num(b,pos): return struct.unpack_from('<I',b,pos)[0]
def string(b,i):
    end=i+4+num(b,i)
    check(end<=len(b))
    return b[i+4:end],end
def binary(raw,idx=None,code=None):
    check(raw.startswith(b'<roblox!\x89\xff\r\n\x1a\n') and len(raw)>=32)
    out=io.BytesIO()
    out.write(raw[:32]);i=32
    classes={};props=[];total=0;count=0;found=None
    while i<len(raw):
        typ,cl,ul,extra=struct.unpack_from('<4sIII',raw,i)
        last=i+16+(cl or ul)
        check(last<=len(raw) and ul<=v.LIMIT)
        block=raw[i:last]
        if typ in [b'INST',b'PROP']:
            total+=ul
            check(total<=96*1024*1024,'Mapa complexo demais.')
            b=block[16:]
            if cl: b=zstd(b,ul) if b.startswith(b'\x28\xb5\x2f\xfd') else lz4(b,ul)
            cid=num(b,0)
            name,j=string(b,4)
            if typ==b'INST':
                n=num(b,j+1)
                check(n<=1000000)
                classes[cid]=[name.decode(),n,{}]
            elif name in (b'Name',b'Source') and b[j]==1 and cid in classes and classes[cid][0] in ('Script','LocalScript','ModuleScript'):
                clname,n,columns=classes[cid]
                check(n<=10000)
                start=j+1;vals=[]
                for _ in range(n):
                    value,start=string(b,start)
                    vals.append(value)
                columns[name]=vals
                if name==b'Source':
                    if idx is not None and count<=idx<count+n:
                        found=vals[idx-count].decode()
                        if code is not None:
                            vals[idx-count]=code.encode()
                            new=b[:j+1]+b''.join(struct.pack('<I',len(x))+x for x in vals)+b[start:]
                            block=struct.pack('<4sIII',typ,0,len(new),extra)+new
                    props.append((cid,count))
                    count+=n
        out.write(block);i=last
    scripts=[]
    for c,start in props:
        cls,n,cols=classes[c]
        names=cols.get(b'Name',[b'']*n)
        for j,s in enumerate(cols[b'Source']):
            scripts.append(dict(index=start+j,name=names[j].decode(errors='replace')[:150],kind=cls,bytes=len(s)))
    return result(scripts,idx,code,found,out.getvalue())
def result(ls,idx,code,found,data):
    if idx is None: return ls
    check(found is not None,'Script não encontrado.')
    if code is not None: return data
    return found
XML_HINT='Leitura de XML indisponível (pyexpat). Rode lume repair no Termux e reabra o Lume.'
def xml_ready():
    try:
        import pyexpat
        pyexpat.ParserCreate().Parse(b'<roblox/>',True)
        return True
    except (ImportError,OSError,AttributeError):return False
def scripts(raw,idx=None,code=None):
    if raw.startswith(b'<roblox!'): return binary(raw,idx,code)
    check(not re.search(br'<!DOCTYPE|<!ENTITY',raw,re.I) and b'\x00' not in raw,'XML não permitido.')
    check(xml_ready(),XML_HINT)
    import xml.etree.ElementTree as ET
    root=ET.fromstring(raw)
    check(root.tag=='roblox')
    found=None;ls=[]
    for item in root.iter('Item'):
        cls=item.get('class')
        if cls not in ('Script','LocalScript','ModuleScript'): continue
        prop=item.find('Properties')
        if prop is None: continue
        src=prop.find("*[@name='Source']")
        if src is None: continue
        name=prop.findtext("*[@name='Name']",default=cls)
        if len(ls)==idx:
            found=src.text or ''
            if code is not None: src.text=code
        ls.append(dict(index=len(ls),name=name,kind=cls,bytes=len((src.text or '').encode())))
    return result(ls,idx,code,found,ET.tostring(root,encoding='utf-8') if code is not None else raw)
def edit(path,index,source,expected):
    raw=v.read(path)
    check(v.digest(raw)==expected,'Mapa alterado.')
    p.sanitized(source)
    updated=scripts(raw,index,source)
    check(scripts(updated,index)==source)
    p.checkpoint()
    v.write(path,updated,expected)
def available():
    return {key:bool(Path('/usr/bin/bwrap').exists() and (Path('/usr/bin')/binary).is_file()) for key,binary in [('testes','rbx-headless'),('render','rhr')]}
def headless(name,path,mode):
    check(name in ('testes','render'))
    ext=Path(path).suffix.lower()
    check(ext in ('.rbxlx','.rbxl','.rbxm','.rbxmx'))
    b=v.read(path)
    local='place'+ext
    check(mode in ['scene','ui','play'])
    command=['rbx-headless','--play',local,'--players','2','--json'] if name=='testes' else ['rhr','scene' if mode=='scene' else 'ui',local,'--out','preview.png']
    if not available()[name]:
        z=io.BytesIO()
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
            f.writestr(local,b)
            f.writestr('INSTRUCOES.txt','Ferramenta: https://github.com/'+REPOS[name]+'\nUse uma máquina isolada, sem chaves. Depois de instalar a ferramenta, na pasta extraída:\n'+' '.join(command)+'\n')
        dest=path+'.'+name+'-'+mode+'.zip'
        v.write(dest,z.getvalue(),'-')
        return 'Motor indisponível localmente. Pacote preparado em '+dest+'. Nenhum teste executado.'
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as td:
        work=Path(td)
        (work/local).write_bytes(b)
        args=['/usr/bin/bwrap','--die-with-parent','--new-session','--unshare-all','--clearenv','--setenv','PATH','/usr/bin','--setenv','HOME','/tmp','--proc','/proc','--dev','/dev','--tmpfs','/tmp']
        for x in ['/usr/bin','/usr/lib','/usr/lib64','/usr/share','/lib','/lib64']:
            if Path(x).exists(): args+=['--ro-bind',x,x]
        args+=['--bind',td,'/work','--chdir','/work','--']+command
        with tempfile.TemporaryFile() as log:
            result=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=log,stderr=log,timeout=100,cwd=td)
            check(result.returncode==0,'Motor ou isolamento indisponível. Execução externa recusada.')
            if name=='render':
                file=work/'preview.png'
                check(file.is_file() and not file.is_symlink() and file.stat().st_size<v.LIMIT)
                v.write(path+'.png',file.read_bytes(),'-')
                return 'Imagem salva em '+path+'.png'
            log.seek(0)
            return p.clean(log.read(8000).decode(errors='replace'))
LOBBY="""-- Coloque em ServerScriptService. Acione com um ProximityPrompt em Portal.
local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local TeleportService = game:GetService("TeleportService")
local prompt = workspace:WaitForChild("Portal"):WaitForChild("ProximityPrompt")
local busy = {}
local ids = {}
local function release(player)
    busy[player] = nil
end
TeleportService.TeleportInitFailed:Connect(release)
Players.PlayerRemoving:Connect(function(player)
    busy[player] = nil
    ids[player] = nil
end)
local returning = game.PrivateServerId ~= ""
prompt.ActionText = returning and "Voltar ao lobby" or "Entrar no mundo"
prompt.Triggered:Connect(function(player)
    if busy[player] or not player.Character then return end
    busy[player] = true
    local ok = pcall(function()
        local options = Instance.new("TeleportOptions")
        if not returning then
            ids[player] = ids[player] or HttpService:GenerateGUID(false)
            options.ReservedServerId = ids[player]
        end
        TeleportService:TeleportAsync(game.PlaceId, {player}, options)
    end)
    if not ok then release(player) end
end)
"""

