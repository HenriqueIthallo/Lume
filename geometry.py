"""Bounded mesh primitives, procedural canopies, OBJ and local previews."""
import math,random,json,struct,re
from math import sin,cos,pi
import vault as v
from vault import check
def mesh(x):
    pts=x['points'];faces=x['faces']
    check(isinstance(pts,list) and 3<=len(pts)<=24000 and isinstance(faces,list) and 1<=len(faces)<=26000)
    for p in pts:
        check(len(p)==3 and all(type(n) in (int,float) and abs(n)<=10000 for n in p))
    for f in faces:
        check(3<=len(f)<=16 and all(type(i)==int and 0<=i<len(pts) for i in f) and len(set(f))==len(f))
    return dict(points=pts,faces=faces)
def tree(seed=17,density=5):
    check(1<=density<=9)
    rng=random.Random(seed)
    rnd=rng.uniform
    pieces=[]
    def piece(name,color):
        a=dict(type='mesh',name=name,color=color,points=[],faces=[])
        pieces.append(a)
        return a
    bark=piece('Casca','#74492E')
    dark=piece('Ramos','#956138')
    leaves=[piece('Folhas '+str(i),c) for i,c in enumerate(['#275839','#367245','#50944C','#7BB651','#AFCF57'])]
    def add(m,p):
        m['points'].append([round(n,4) for n in p])
    def branch(a,b,ra,rb):
        d=[y-x for x,y in zip(a,b)]
        l=math.hypot(*d)
        x,y,z=[n/l for n in d]
        yaw=math.atan2(y,x)
        u=(-sin(yaw),cos(yaw),0)
        w=(-z*cos(yaw),-z*sin(yaw),math.hypot(x,y))
        m=bark if ra>.13 else dark
        k=len(m['points'])
        sides=10 if ra>.13 else 5
        for center,r in [(a,ra),(b,rb)]:
            for j in range(sides):
                t=2*pi*j/sides
                add(m,[c+r*(cos(t)*s+sin(t)*q) for c,s,q in zip(center,u,w)])
        for j in range(sides):
            h=k+(j+1)%sides
            m['faces'].append([k+j,h,h+sides,k+j+sides])
        m['faces']+=[list(reversed(range(k,k+sides))),list(range(k+sides,k+2*sides))]
    def bush(c):
        for _ in range(16+density*6):
            t=rnd(0,pi*2);z=rnd(-1,1);r=rnd(.12,.72)*math.sqrt(1-z*z)
            p=[c[0]+r*cos(t),c[1]+r*sin(t),c[2]+z*.45]
            m=leaves[max(0,min(4,int(2+z*1.2+rnd(-1.2,1.8))))]
            k=len(m['points'])
            h=rnd(.13,.32)
            for x,y,b in [(0,0,-.38),(.65,0,.18),(0,1.45,.53),(-.65,0,.18),(0,.5,.65)]:
                add(m,[p[0]+h*(x*sin(t)+y*cos(t)),p[1]+h*(-x*cos(t)+y*sin(t)),p[2]+h*b])
            for j in range(4):m['faces'].append([k+j,k+(j+1)%4,k+4])
    trunk=[(0,0,0),(.08,0,.42),(.03,.08,1.45),(-.13,.03,2.62),(-.11,-.18,3.6),(.16,-.05,4.44),(.1,.08,5.24),(.32,.07,5.9)]
    radii=[.58,.38,.29,.24,.18,.126,.084,.02]
    for i in range(7):
        branch(trunk[i],trunk[i+1],radii[i],radii[i+1])
        t=i*2.4
        branch(trunk[1],(cos(t),sin(t),.025),.24,.036)
    for i in range(13+density):
        t=i*2.399+rnd(-.22,.22);q=i/(12+density)
        a=trunk[2+int(q*4)]
        l=rnd(1.7,2.6)*(1-q*.54)
        b=(a[0]+cos(t)*l*.48,a[1]+sin(t)*l*.48,a[2]+rnd(.45,.9))
        branch(a,b,.135-q*.078,.061)
        for j in range(3):
            th=t+(j-1)*.62
            c=(b[0]+cos(th)*l*rnd(.4,.65),b[1]+sin(th)*l*rnd(.4,.65),b[2]+rnd(.48,1.57))
            branch(b,c,.062,.014)
            bush(c)
    bush(trunk[-1])
    return {'objects':pieces}
def obj(parts):
    lines=[];k=1
    for m in parts:
        lines.append('o '+m['name'])
        for p in m['points']:lines.append('v '+' '.join(map(str,p)))
        for f in m['faces']:lines.append('f '+' '.join(str(i+k) for i in f))
        k+=len(m['points'])
    return ('\n'.join(lines)+'\n').encode()
def parse(raw,path):
    check(len(raw)<8000000)
    if path.lower().endswith('.json'):
        import scene
        return scene.meshes(scene.validate(json.loads(raw)))
    if path.lower().endswith('.obj'):
        m=dict(name='OBJ',color='#8292dc',points=[],faces=[])
        for line in raw.decode().splitlines():
            fields=line.split()
            if not fields:continue
            if fields[0]=='v':m['points'].append(list(map(float,fields[1:4])))
            if fields[0]=='f':m['faces'].append([int(q.split('/')[0])-1 for q in fields[1:]])
            check(len(m['points'])<=24000 and len(m['faces'])<=26000)
        mesh(m)
        return [m]
    check(raw[:4]==b'glTF')
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n]);buf=memoryview(raw)[28+n:]
    check(doc['asset'].get('generator')=='Lume','A prévia GLB aceita modelos exportados pelo Lume.')
    def read(i,fmt):
        a=doc['accessors'][i];view=doc['bufferViews'][a['bufferView']]
        start=view['byteOffset'];length=view['byteLength']
        check(0<=start<start+length<=len(buf) and length<=1200000)
        return struct.iter_unpack(fmt,buf[start:start+length])
    result=[];total=0
    for i,m in enumerate(doc['meshes']):
        p=m['primitives'][0]
        pts=[[x,-z,y] for x,y,z in read(p['attributes']['POSITION'],'<fff')]
        faces=list(read(p['indices'],'<III'))
        total+=len(faces)+len(pts)
        check(total<=235000)
        col=doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor']
        color='#'+''.join('%02x'%round(max(0,min(1,q))**(1/2.2)*255) for q in col[:3])
        check(re.fullmatch('#[a-f0-9]{6}',color))
        item=dict(name=str(i),points=pts,faces=faces,color=color)
        mat=doc['materials'][p['material']]
        item.update(metal=mat['pbrMetallicRoughness'].get('metallicFactor',0),rough=mat['pbrMetallicRoughness'].get('roughnessFactor',.4),glow=max(mat.get('emissiveFactor',[0])))
        mesh(item)
        if 'NORMAL' in p['attributes']:item['normals']=normals(item)
        result.append(item)
    check(result)
    return result


def cross(a,b):
    return [a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3)]
def unit(a):
    n=math.hypot(*a)
    return [x/n for x in a] if n>1e-10 else [0,0,1]
def normals(m):
    points=m['points']
    sums={}
    for f in m['faces']:
        a=points[f[0]]
        for i in range(2,len(f)):
            b,c=points[f[i-1]],points[f[i]]
            v=cross([x-y for x,y in zip(b,a)],[x-y for x,y in zip(c,a)])
            for p in (a,b,c):
                row=sums.setdefault(tuple(p),[0,0,0])
                for j in range(3):row[j]+=v[j]
    return [[round(q,6) for q in unit(sums.get(tuple(p),[0,0,1]))] for p in points]
def tube(path,n):
    rows=[];pts=[];faces=[]
    for i in range(len(path)-1):
        a,b,c,d=[path[max(0,min(len(path)-1,k))] for k in range(i-1,i+3)]
        for k in range(5):
            t=k/5
            row=[.5*(2*y+(-x+z)*t+(2*x-5*y+4*z-w)*t*t+(-x+3*y-3*z+w)*t**3) for x,y,z,w in zip(a,b,c,d)]
            row[3]=b[3]*(1-t)+c[3]*t
            rows.append(row)
    rows.append(path[-1])
    axis=None
    for j,p in enumerate(rows):
        direction=unit([x-y for x,y in zip(rows[min(j+1,len(rows)-1)][:3],rows[max(0,j-1)][:3])])
        if axis is None or abs(sum(a*b for a,b in zip(axis,direction)))>.995:
            axis=[0,0,1] if abs(direction[2])<.9 else [1,0,0]
        side=unit(cross(direction,axis));axis=unit(cross(side,direction))
        for i in range(n):
            t=2*pi*i/n
            pts.append([p[k]+p[3]*(cos(t)*axis[k]+sin(t)*side[k]) for k in range(3)])
            if j:
                a=(j-1)*n+i;b=(j-1)*n+(i+1)%n
                faces.append([a,b,b+n,a+n])
    for ring,reverse in [(0,True),(len(rows)-1,False)]:
        idx=len(pts);pts.append(rows[ring][:3])
        for i in range(n):
            f=[idx,ring*n+i,ring*n+(i+1)%n]
            faces.append(f[::-1] if reverse else f)
    return pts,faces

def ember():
    """Editable study in layered, swept flame silhouettes."""
    rng=random.Random(497)
    parts=[dict(name='Núcleo',type='sphere',size=[1.58,1.56,1.75],color='#FFB124',glow=2,segments=32)]
    def strand(name,path,tint,glow):
        parts.append(dict(type='curve',name=name,path=[[round(v,5) for v in p] for p in path],color=tint,segments=10,glow=glow))
    for i in range(18):
        a=i*2*pi/18
        h=rng.uniform(1.35,2.65)*(1 if i%2 else .75)
        w=rng.uniform(.14,.24)
        r=rng.uniform(.72,.93)
        offset=rng.uniform(-.28,.24)
        points=[]
        for s,d,z,b in [(-.7,.38,-.66,.48),(-.27,.84,-.38,.94),(0,1,.13,1),(.22,.92,.36*h,.72),(.48,.73,.56*h,.38),(.72,.83,.78*h,.22),(.94,.53,h,.018)]:
            points.append([r*d*cos(a+s)+offset*max(0,z),r*d*sin(a+s),z,w*b])
        strand('Língua '+str(i),points,['#FA3712','#FF7410','#FFB711'][i%3],.48 if i%3==0 else 1.1)
        if i%2==0:
            strand('Veio '+str(i),[[x*1.16,y*1.16,z,b*.32] for x,y,z,b in points],'#FFE477',2)
    for i in range(4):
        a=i*pi/2
        strand('Arco '+str(i),[[1.24*cos(a+t*2.9),1.24*sin(a+t*2.9),-.81+t*1.37,.005+.036*sin(t*pi)] for t in [k/10 for k in range(11)]],'#FF9214',1.45)
    for i in range(25):
        a=rng.random()*pi*2;r=rng.uniform(1.16,1.58);w=rng.uniform(.022,.072)
        parts.append(dict(name='Faísca '+str(i),type='sphere',segments=8,pos=[r*cos(a),r*sin(a),rng.uniform(-.66,2.35)],size=[w,w,w*rng.uniform(1.3,3.8)],color='#FFD342',glow=2))
    return dict(objects=parts)

def sculpt(m,strokes,level,gate):
    """Weld seams once, then deform a bounded mesh in world coordinates."""
    check(type(level)==int and 0<=level<=3,'Use 0 a 3 subdivisões.')
    check(isinstance(strokes,list) and 1<=len(strokes)<=24,'Use de 1 a 24 pinceladas.')
    points=[];indices={};idx=[]
    for p in m['points']:
        k=tuple(p)
        if k not in indices:
            indices[k]=len(points)
            points.append(p)
        idx.append(indices[k])
    faces=[]
    for f in m['faces']:
        ring=list(dict.fromkeys(idx[i] for i in f))
        if len(ring)>16:
            faces.extend([[ring[0],ring[k-1],ring[k]] for k in range(2,len(ring))])
        elif len(ring)>=3:faces.append(ring)
    check(faces,'Malha sem superfície.')
    def center(ids):
        return [sum(points[i][axis] for i in ids)/len(ids) for axis in range(3)]
    def add(ids):
        check(len(points)<24000,'Reduza subdividir. Máximo de 24 mil vértices por peça.')
        points.append(center(ids))
        return len(points)-1
    for _ in range(level):
        gate()
        check(sum(map(len,faces))<=26000,'Reduza subdividir. Máximo de 26 mil faces por peça.')
        edges={};out=[]
        for f in faces:
            mid=[]
            for a,b in zip(f,f[1:]+f[:1]):
                key=min(a,b),max(a,b)
                if key not in edges:edges[key]=add(key)
                mid.append(edges[key])
            c=add(f)
            for i,x in enumerate(f):out.append([x,mid[i],c,mid[i-1]])
        faces=out
    neighbors=[set() for _ in points]
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            neighbors[a].add(b);neighbors[b].add(a)
    def vec(x):
        check(type(x)==list and len(x)==3 and all(type(q) in (float,int) and abs(q)<=10000 for q in x),'Use coordenadas XYZ finitas.')
        return x
    moved=set()
    for s in strokes:
        gate()
        check(type(s)==dict and s.get('tipo') in ('puxar','inflar','alisar','achatar','pinçar','vinco'),'Pincel desconhecido.')
        mode=s['tipo'];at=vec(s.get('centro'));r=s.get('raio');power=s.get('forca',.5)
        check(type(r) in (int,float) and .00001<=r<=1000 and type(power) in (int,float) and -1<=power<=1,'Confira raio e força.')
        shift=vec(s.get('delta')) if mode=='puxar' else [0,0,0]
        mirror=s.get('espelho','')
        check(mirror in ('','x','y','z'),'Use espelho x, y ou z.')
        axis='xyz'.index(mirror) if mirror else -1
        reflected=[-x if k==axis else x for k,x in enumerate(at)]
        ns=normals(dict(points=points,faces=faces)) if mode in ('inflar','vinco','achatar') else None
        if mode=='achatar':
            plane=ns[min(range(len(points)),key=lambda i:math.dist(at,points[i]))]
            if 'normal' in s:
                raw=vec(s['normal'])
                check(math.hypot(*raw)>1e-8)
                plane=unit(raw)
        updated={}
        for i,p in enumerate(points):
            flip=axis>=0 and (p[axis]*at[axis]<0 or (at[axis]==0 and p[axis]<0))
            origin=reflected if flip else at
            d=math.dist(origin,p)
            if d>=r:continue
            w=(1-d/r)**2*(1+2*d/r)*power
            def reflect(v):return [-x if axis==k and flip else x for k,x in enumerate(v)]
            if mode=='puxar':delta=reflect(shift)
            elif mode=='inflar':delta=[x*r*.45 for x in ns[i]]
            elif mode=='alisar':
                if not neighbors[i]:continue
                delta=[a-b for a,b in zip(center(neighbors[i]),p)]
            else:
                toward=[a-b for a,b in zip(origin,p)]
                if mode=='achatar':
                    normal=reflect(plane)
                    depth=sum(a*b for a,b in zip(normal,toward))
                    delta=[depth*x for x in normal]
                elif mode=='vinco':delta=[.6*a-.2*r*b for a,b in zip(toward,ns[i])]
                else:delta=toward
            if axis>=0 and abs(p[axis])<1e-8:delta[axis]=0
            q=[round(x+w*a,6) for x,a in zip(p,delta)]
            if math.dist(q,p)>1e-6:updated[i]=q
        for i,q in updated.items():points[i]=q
        moved.update(updated)
    check(moved,'Nenhum vértice mudou. Confira a superfície, aumente o raio ou subdivida.')
    result={k:m[k] for k in ('name','color','metal','rough','glow')}
    result.update(type='mesh',points=points,faces=faces,smooth=True)
    mesh(result)
    return result,len(moved)

def views(parts,gate,n=360):
    """Three orthographic PNGs with depth testing, independent of the UI and Blender."""
    import zlib
    def chunk(k,b):
        return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
    def render(yaw,pitch):
        gate()
        co,si,ct,st=cos(yaw),sin(yaw),cos(pitch),sin(pitch)
        def view(x,y,z):
            d=si*x-co*y
            return (co*x+si*y,st*d-ct*z,ct*d+st*z)
        projected=[[view(*p) for p in m['points']] for m in parts]
        xs,ys=([p[k] for pts in projected for p in pts] for k in range(2))
        cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
        scale=.90*n/max(max(xs)-min(xs),max(ys)-min(ys),.00001)
        buf=bytearray(bytes((39,44,54))*n*n)
        zbuf=[-math.inf]*(n*n)
        work=triangles=hits=0
        for m,pts in zip(parts,projected):
            pts=[((x-cx)*scale+n/2,(y-cy)*scale+n/2,z*scale) for x,y,z in pts]
            color=bytes.fromhex(m['color'][1:])
            for f in m['faces']:
                x,y,z=pts[f[0]]
                for j in range(2,len(f)):
                    triangles+=1
                    if triangles%512==0:gate()
                    a,b,c=pts[f[j-1]];d,e,h=pts[f[j]]
                    u,vv,w=a-x,b-y,c-z
                    i,k,l=d-x,e-y,h-z
                    det=u*k-vv*i
                    if abs(det)<1e-8:continue
                    x0,x1=math.ceil(min(x,a,d)),math.floor(max(x,a,d))
                    y0,y1=math.ceil(min(y,b,e)),math.floor(max(y,b,e))
                    if x1<x0 or y1<y0:continue
                    work+=(x1-x0+1)*(y1-y0+1)
                    check(work<15000000,'Muitas superfícies sobrepostas para captura local.')
                    nx,ny,nz=unit((vv*l-w*k,w*i-u*l,det))
                    light=.48+.68*max(0,(-.42*nx-.65*ny+.63*nz)*(1 if det>0 else -1))
                    rgb=bytes(min(255,int(t*light+5)) for t in color)
                    du,dv=k/det,-vv/det
                    for yy in range(y0,y1+1):
                        aa=((x0-x)*k-(yy-y)*i)/det
                        bb=((yy-y)*u-(x0-x)*vv)/det
                        pos=yy*n+x0
                        for xx in range(x0,x1+1):
                            if aa>=-1e-7 and bb>=-1e-7 and aa+bb<=1.0000001:
                                depth=z+aa*w+bb*l
                                if depth>zbuf[pos]:
                                    zbuf[pos]=depth
                                    buf[pos*3:pos*3+3]=rgb
                                    hits+=1
                            pos+=1;aa+=du;bb+=dv
        check(hits>0,'Vista sem superfície visível.')
        scan=b''.join(b'\0'+buf[t:t+n*3] for t in range(0,len(buf),n*3))
        return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan,3))+chunk(b'IEND',b'')
    return [render(*angles) for angles in ((.55,.28),(-2.35,.18),(.15,1.36))]
