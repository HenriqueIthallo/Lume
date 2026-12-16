import engines,geometry as geo
"""JSON primitives to GLB without running user scripts. Optional Blender rendering."""
import io,json,struct,re,sys,os,tempfile,subprocess,zipfile,math
from pathlib import Path
from math import sin,cos,pi
import vault as v
from vault import check,js,Notice
TYPES=['box','sphere','cylinder','cone','torus','mesh','curve']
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
    check(isinstance(data,list) and 1<=len(data)<=256,'Use de 1 a 256 objetos.')
    result=[]
    for i,x in enumerate(data):
        typ=x['type']
        c=x.get('color','#879CFA')
        n=x.get('segments',12 if typ=='curve' else 20)
        check(typ in TYPES and re.fullmatch('#[0-9a-fA-F]{6}',c) and type(n)==int and 3<=n<=32,'Use box, sphere, cylinder, cone, torus, curve ou mesh, cor #RRGGBB e 3–32 segmentos.')
        name=re.sub(r'[^\w .-]','_',str(x.get('name',typ+str(i))))[:48]
        extra=geo.mesh(x) if typ=='mesh' else {}
        if typ=='curve':
            path=x.get('path')
            check(isinstance(path,list) and 2<=len(path)<=32,'Curva exige de 2 a 32 pontos [x,y,z,raio].')
            for p in path:
                check(isinstance(p,list) and len(p)==4 and all(type(t) in (int,float) and abs(t)<=1000 for t in p) and p[3]>0,'Cada ponto precisa de XYZ e raio positivo.')
            extra['path']=path
        for key,default,maximum in [('metal',.06,1),('rough',.4,1),('glow',0,8)]:
            val=x.get(key,default)
            check(type(val) in (float,int) and 0<=val<=maximum,'Material fora da faixa.')
            extra[key]=val
        extra['smooth']=x.get('smooth',typ in ('sphere','torus','curve')) is True
        result.append(dict(**extra,type=typ,color=c,name=name,pos=vec(x.get('pos',[0,0,0])),size=vec(x.get('size',[1,1,1]),True),rot=vec(x.get('rot',[0,0,0])),segments=n))
    return {'objects':result}
def geometry(item):
    n=item['segments']
    t=item['type']
    pts=[]
    faces=[]
    if t=='mesh':pts=item['points'];faces=item['faces']
    elif t=='curve':pts,faces=geo.tube(item['path'],n)
    elif t=='box':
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
    out={k:item[k] for k in ('name','color','metal','rough','glow','smooth') if k in item}
    out.update(points=[transform(p) for p in pts],faces=faces)
    if out.get('smooth'):out['normals']=geo.normals(out)
    return out
def meshes(scene):
    result=[]
    count=vertices=triangles=0
    for item in scene['objects']:
        m=geometry(item)
        count+=len(m['faces'])
        vertices+=len(m['points'])
        triangles+=sum(len(f)-2 for f in m['faces'])
        check(count<=64000 and vertices<=105000 and triangles<=130000,'Reduza a cena para 64 mil faces, 105 mil vértices e 130 mil triângulos.')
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
        check(tri,'Malha degenerada.')
        doc['materials'].append({'doubleSided':True,'pbrMetallicRoughness':dict(baseColorFactor=color,metallicFactor=item.get('metal',.06),roughnessFactor=item.get('rough',.4)), 'emissiveFactor':[min(1,x*item.get('glow',0)) for x in color[:3]]})
        doc['meshes'].append(dict(primitives=[dict(attributes={'POSITION':acc(points,3)},indices=acc(tri,1),material=i)]))
        if item.get('normals'):
            doc['meshes'][-1]['primitives'][0]['attributes']['NORMAL']=acc([q for x,y,z in item['normals'] for q in (x,z,-y)],3)
        doc['nodes'].append(dict(name=item['name'],mesh=i))
        doc['scenes'][0]['nodes'].append(i)
    doc['buffers']=[{'byteLength':len(payload)}]
    j=js(doc).encode()
    j+=b' '*(-len(j)%4)
    return struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(payload),len(j),0x4e4f534a)+j+struct.pack('<II',len(payload),0x004e4942)+payload
def executable():return engines.engine()
def driver():
    if zipfile.is_zipfile(sys.argv[0]):
        with zipfile.ZipFile(sys.argv[0]) as z: return z.read('blender_driver.py')
    return Path(__file__).with_name('blender_driver.py').read_bytes()
def generate(obj,kind):
    items=meshes(validate(obj))
    if kind=='obj': return geo.obj(items)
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
    check(kind in ('blend','png','mp4'))
    exe=executable()
    check(exe,'Renderização 3D indisponível. Instale com lume install blender. Para PNG de cor sólida use imagem_cor.')
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as tmp:
        d=Path(tmp)
        (d/'malhas.json').write_text(js(items))
        (d/'gerar.py').write_bytes(driver())
        return engines.render(d,kind)
def export(path,kind):
    check(path.endswith('.json'),'Escolha um arquivo JSON de cena.')
    raw=v.read(path)
    check(len(raw)<=4000000)
    dest=path[:-5]+'.'+kind
    v.write(dest,generate(json.loads(raw),kind),'-')
    return dest

