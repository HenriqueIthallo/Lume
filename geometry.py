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
        check(total<=140000)
        col=doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor']
        color='#'+''.join('%02x'%round(max(0,min(1,q))**(1/2.2)*255) for q in col[:3])
        check(re.fullmatch('#[a-f0-9]{6}',color))
        item=dict(name=str(i),points=pts,faces=faces,color=color)
        mesh(item);result.append(item)
    check(result)
    return result

