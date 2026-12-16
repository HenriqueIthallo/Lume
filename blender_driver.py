"""Fixed Blender driver. No dynamic imports or code from the input mesh."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
points=[]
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
    shader.inputs['Roughness'].default_value=.4
    obj.data.materials.append(mat)
    points.extend(Vector(x) for x in piece['points'])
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
scene.cycles.samples=10
scene.cycles.use_denoising=False
scene.render.resolution_x=scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.filepath='//render.png'
scene.render.image_settings.file_format='PNG'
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

