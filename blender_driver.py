"""Fixed Blender driver. No dynamic imports or code from the input mesh."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
points=[]
baked=[]
for piece in json.loads((root/'malhas.json').read_text(encoding='utf-8')):
    m=bpy.data.meshes.new(piece['name'])
    m.from_pydata(piece['points'],[],piece['faces'])
    m.validate()
    m.update()
    obj=bpy.data.objects.new(piece['name'],m)
    scene.collection.objects.link(obj)
    mat=bpy.data.materials.new(piece['color'])
    col=tuple((int(piece['color'][i:i+2],16)/255)**2.2 for i in [1,3,5])+(1.,)
    mat.diffuse_color=col
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=col
    shader.inputs['Roughness'].default_value=piece.get('rough',.4)
    shader.inputs['Metallic'].default_value=piece.get('metal',.06)
    if piece.get('glow'):
        shader.inputs['Emission Color'].default_value=col
        shader.inputs['Emission Strength'].default_value=piece['glow']
    if piece.get('smooth'):
        for poly in m.polygons:poly.use_smooth=True
    if args[1:]==['bake']:
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        bm.to_mesh(m);bm.free()
        for op,value in piece['ops']:
            if op=='bevel':
                mod=obj.modifiers.new('Chanfro','BEVEL')
                mod.width=value;mod.segments=3;mod.limit_method='ANGLE';mod.use_clamp_overlap=True
            elif op=='subdivide':
                mod=obj.modifiers.new('Superfície','SUBSURF');mod.levels=int(value)
            elif op=='smooth':
                mod=obj.modifiers.new('Suavizar','SMOOTH');mod.iterations=int(value)
            elif op=='solidify':
                mod=obj.modifiers.new('Espessura','SOLIDIFY');mod.thickness=value
            elif op=='decimate':
                mod=obj.modifiers.new('Reduzir','DECIMATE');mod.ratio=value
            else:
                mod=obj.modifiers.new('Deformar','SIMPLE_DEFORM')
                mod.deform_method=op.upper();mod.deform_axis='Z'
                if op=='taper':mod.factor=value
                else:mod.angle=math.radians(value)
        bpy.context.view_layer.update()
        result=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        result.calc_loop_triangles()
        if len(result.loop_triangles)>26000 or len(result.vertices)>24000:raise ValueError('Limite de malha')
        baked.append(dict(points=[[round(x,6) for x in v.co] for v in result.vertices],faces=[list(t.vertices) for t in result.loop_triangles]))
    obj.data.materials.append(mat)
    points.extend(Vector(x) for x in piece['points'])
if args[1:]==['bake']:
    (root/'baked.json').write_text(json.dumps(baked))
    sys.exit(0)
center=Vector([(min(q[i] for q in points)+max(q[i] for q in points))*.5 for i in range(3)])
radius=max(.01,max((q-center).length for q in points))
def aim(o,pos):
    o.location=center+radius*Vector(pos)
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('Lume')
cam.type='ORTHO'
cam.ortho_scale=radius*2.35
cam.clip_end=radius*30
cam.clip_start=radius*.01
scene.camera=bpy.data.objects.new('Câmera',cam)
scene.collection.objects.link(scene.camera)
aim(scene.camera,(3,-5,2.5))
for name,loc,watts,color in [('Key',(2,-3,4),360,(1,.92,.84)),('Fill',(-3,-1,2),190,(.62,.8,1)),('Rim',(0,3,3),410,(.7,.87,1))]:
    light=bpy.data.lights.new(name,'AREA')
    light.energy=watts*radius*radius
    light.color=color
    light.shape='DISK'
    light.size=radius*2
    ob=bpy.data.objects.new(name,light)
    scene.collection.objects.link(ob)
    aim(ob,loc)
world=bpy.data.worlds.new('Ambiente')
scene.world=world
world.color=(.15,.16,.18)
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=16
scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=-1.25
scene.cycles.use_denoising=False
scene.render.resolution_x=scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.filepath='//render.png'
scene.render.image_settings.file_format='PNG'
if args[1:]==['views']:
    scene.cycles.samples=4
    scene.render.film_transparent=False
    scene.render.resolution_x=scene.render.resolution_y=320
    for i,location in enumerate([(3,-5,2.5),(-5,2,1.5),(0,-.1,6)]):
        aim(scene.camera,location)
        scene.render.filepath=str(root/('view%d.png'%i))
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'modelo.blend'),compress=True)
if args[1:]==['mp4']:
    scene.render.film_transparent=False
    scene.render.resolution_x=scene.render.resolution_y=384
    scene.cycles.samples=3
    for i in range(36):
        angle=2*math.pi*i/36
        aim(scene.camera,(5*math.cos(angle),5*math.sin(angle),2.35))
        scene.render.filepath=str(root/('f%04d.png'%i))
        bpy.ops.render.render(write_still=True)
elif args[1:]!=['blend']:
    bpy.ops.render.render(write_still=True)

