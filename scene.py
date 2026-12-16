"""JSON primitives to GLB without running user scripts. Optional Blender rendering."""
import io,json,struct,re,sys,os,tempfile,subprocess,zipfile,math
from pathlib import Path
from math import sin,cos,pi
import vault as v
from vault import check,js,Notice
TYPES=['box','sphere','cylinder','cone','torus']
SAMPLE={'objects':[
 {'type':'cylinder','name':'Base','size':[3,3,.3],'color':'#253356','pos':[0,0,.15]},
 {'type':'cylinder','name':'Borda','size':[2.7,2.7,.1],'color':'#3DD9C3','pos':[0,0,.35]},
 {'type':'torus','name':'Órbita','size':[2.1,2.1,.65],'color':'#FFC966','pos':[0,0,1.7],'rot':[30,20,5]},
 {'type':'cone','name':'Cristal','size':[1.24,1.24,1.4],'color':'#7598FF','pos':[0,0,2.4],'segments':6},
 {'type':'cone','name':'Ponta','size':[1.24,1.24,.86],'color':'#5256BC','pos':[0,0,1.27],'rot':[180,0,0],'segments':6},
 {'type':'sphere','name':'Satélite','size':[.23,.23,.23],'pos':[1,0,1.4],'color':'#FA995B'}]}
def vec(a,positive=False):
    check(type(a)==list and len(a)==3 and all(type(x) in [float,int] and abs(x)<=1000 and (not positive or x>=.0001) for x in a),'Esperado vetor [x,y,z] válido.')
    return a
def validate(obj):
    data=obj['objects']
    check(isinstance(data,list) and 1<=len(data)<=160,'Use de 1 a 160 objetos.')
    result=[]
    for i,x in enumerate(data):
        typ=x['type']
        c=x.get('color','#879CFA')
        n=x.get('segments',12)
        check(typ in TYPES and re.fullmatch('#[0-9a-fA-F]{6}',c) and type(n)==int and 3<=n<=32,'Use box, sphere, cylinder, cone ou torus, cor #RRGGBB e 3–32 segmentos.')
        name=re.sub(r'[^\w .-]','_',str(x.get('name',typ+str(i))))[:48]
        result.append(dict(type=typ,color=c,name=name,pos=vec(x.get('pos',[0,0,0])),size=vec(x.get('size',[1,1,1]),True),rot=vec(x.get('rot',[0,0,0])),segments=n))
    return {'objects':result}
def geometry(item):
    n=item['segments']
    t=item['type']
    pts=[]
    faces=[]
    if t=='box':
        pts=[(x,y,z) for z in [-.5,.5] for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
        faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
    else:
        m={'sphere':max(4,n//2),'torus':8}.get(t,1)
        for j in range(m+1):
            if t=='sphere':
                b=(j/m-.5)*pi
                r,z=.5*cos(b),.5*sin(b)
            elif t=='torus':
                b=2*pi*j/m
                r,z=.405+.095*cos(b),.095*sin(b)
            else: r,z=(0 if t=='cone' and j else .5),j-.5
            for i in range(n):
                a=2*pi*i/n
                pts.append((r*cos(a),r*sin(a),z))
                if j<m:
                    u,w=j*n+i,j*n+(i+1)%n
                    faces.append((u,w,w+n,u+n))
        if t in ['cylinder','cone']: faces.append(tuple(reversed(range(n))))
        if t=='cylinder': faces.append(tuple(range(n,2*n)))
    def transform(pt):
        x,y,z=[b*s for b,s in zip(pt,item['size'])]
        a,b,c=[math.radians(q) for q in item['rot']]
        y,z=y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)
        z,x=z*cos(b)-x*sin(b),z*sin(b)+x*cos(b)
        x,y=x*cos(c)-y*sin(c),x*sin(c)+y*cos(c)
        return [round(a+b,6) for a,b in zip((x,y,z),item['pos'])]
    return {'name':item['name'],'points':[transform(p) for p in pts],'faces':faces,'color':item['color']}
def meshes(scene):
    result=[]
    count=0
    for item in scene['objects']:
        m=geometry(item)
        count+=len(m['faces'])
        check(count<=26000,'Cena acima de 26 mil faces.')
        result.append(m)
    return result
def glb(parts):
    payload=bytearray()
    doc={'asset':{'version':'2.0','generator':'Lume'},'scenes':[{'nodes':[]}],'scene':0,
         'nodes':[],'meshes':[],'materials':[],'bufferViews':[],'accessors':[]}
    def acc(values,width):
        idx=len(doc['accessors'])
        fmt='I' if width==1 else 'f'
        packed=struct.pack('<'+fmt*len(values),*values)
        doc['bufferViews'].append({'buffer':0,'byteOffset':len(payload),'byteLength':len(packed),'target':34963 if width==1 else 34962})
        payload.extend(packed)
        doc['accessors'].append(dict(bufferView=idx,componentType=5125 if width==1 else 5126,
           count=len(values)//width,type='SCALAR' if width==1 else 'VEC3',
           min=[min(values[i::width]) for i in range(width)],max=[max(values[i::width]) for i in range(width)]))
        return idx
    for i,item in enumerate(parts):
        points=[q for x,y,z in item['points'] for q in [x,z,-y]]
        tri=[q for f in item['faces'] for k in range(1,len(f)-1) for q in [f[0],f[k],f[k+1]] if len({tuple(item['points'][j]) for j in (f[0],f[k],f[k+1])})==3]
        color=[(int(item['color'][j:j+2],16)/255)**2.2 for j in [1,3,5]]+[1.]
        doc['materials'].append({'pbrMetallicRoughness':dict(baseColorFactor=color,metallicFactor=.12,roughnessFactor=.48)})
        doc['meshes'].append(dict(primitives=[dict(attributes={'POSITION':acc(points,3)},indices=acc(tri,1),material=i)]))
        doc['nodes'].append(dict(name=item['name'],mesh=i))
        doc['scenes'][0]['nodes'].append(i)
    doc['buffers']=[{'byteLength':len(payload)}]
    j=js(doc).encode()
    j+=b' '*(-len(j)%4)
    return struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(payload),len(j),0x4e4f534a)+j+struct.pack('<II',len(payload),0x004e4942)+payload
def executable():
    paths=[Path(sys.prefix)/'bin'/'blender',Path('/usr/bin/blender'),Path('/usr/local/bin/blender')]
    return next((str(x) for x in paths if x.is_file() and os.access(x,os.X_OK)),None)
def driver():
    if zipfile.is_zipfile(sys.argv[0]):
        with zipfile.ZipFile(sys.argv[0]) as z: return z.read('blender_driver.py')
    return Path(__file__).with_name('blender_driver.py').read_bytes()
def generate(obj,kind):
    items=meshes(validate(obj))
    if kind=='glb': return glb(items)
    if kind=='zip':
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('modelo.glb',glb(items))
            z.writestr('cena.json',js(validate(obj)))
            z.writestr('malhas.json',js(items))
            z.writestr('gerar.py',driver())
            z.writestr('LEIA-ME.txt','Extraia em pasta nova. Importe modelo.glb no Blender ou execute nesta pasta com Blender 4.x:\nblender -b --factory-startup --disable-autoexec --python-exit-code 1 -P gerar.py -- .\nO programa gera modelo.blend e render.png. Use somente o pacote original gerado pelo Lume.')
        return out.getvalue()
    check(kind in ('blend','png'))
    exe=executable()
    check(exe,'Blender ausente. Use GLB ou o pacote de renderização ZIP.')
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
        d=Path(tmp)
        (d/'malhas.json').write_text(js(items))
        (d/'gerar.py').write_bytes(driver())
        env={k:os.environ[k] for k in ['PATH','PREFIX','LD_LIBRARY_PATH','LANG','ANDROID_ROOT','ANDROID_DATA'] if k in os.environ}
        env.update(HOME=tmp,TMPDIR=tmp,XDG_CONFIG_HOME=tmp)
        try:
            r=subprocess.run([exe,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-t','2','-P',str(d/'gerar.py'),'--',tmp,kind],
                            cwd=tmp,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180)
        except subprocess.TimeoutExpired: raise Notice('O Blender ultrapassou 180 s.')
        check(r.returncode==0,'Falha do Blender. Verifique memória e versão.')
        return (d/('modelo.blend' if kind=='blend' else 'render.png')).read_bytes()
def export(path,kind):
    check(path.endswith('.json'),'Escolha um arquivo JSON de cena.')
    raw=v.read(path)
    check(len(raw)<=512000)
    dest=path[:-5]+'.'+kind
    v.write(dest,generate(json.loads(raw),kind),'-')
    return dest

