"""Blender UI. Read fixed, validated mesh data only. No model-supplied Python."""
import bpy,os,json,sys,hashlib
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
seen=None
status='Pronto para modelar'
last_status=None
current=None
def apply(parts):
    global current
    if not parts and not current:return
    target=bpy.data.collections.new('Lume · ao vivo')
    for p in parts:
        mesh=bpy.data.meshes.new(p['name'])
        mesh.from_pydata(p['points'],[],p['faces'])
        mesh.validate()
        mesh.update()
        ob=bpy.data.objects.new(p['name'],mesh)
        target.objects.link(ob)
        mat=bpy.data.materials.new(p['color'])
        mat.diffuse_color=tuple((int(p['color'][i:i+2],16)/255)**2.2 for i in (1,3,5))+(1.,)
        mat.metallic=p.get('metal',.06);mat.roughness=p.get('rough',.4)
        mat.use_nodes=True
        shader=mat.node_tree.nodes.get('Principled BSDF')
        for key,value in [('Base Color',mat.diffuse_color),('Metallic',mat.metallic),('Roughness',mat.roughness),('Emission Color',mat.diffuse_color),('Emission Strength',p.get('glow',0))]:
            shader.inputs[key].default_value=value
        if p.get('smooth'):
            for poly in mesh.polygons:poly.use_smooth=True
        mesh.materials.append(mat)
    bpy.context.scene.collection.children.link(target)
    if current and current.name in bpy.data.collections:
        current.name='Lume · versão anterior'
        current.hide_viewport=True
        current.hide_render=True
    current=target
def tick():
    global status,seen,last_status
    try:
        before=(seen,last_status)
        props=bpy.context.window_manager
        source=root/'scene.json'
        if not props.lume_pause and bpy.context.mode=='OBJECT' and source.exists():
            stamp=source.stat().st_mtime_ns
            if stamp!=seen:
                data=json.loads(source.read_bytes())
                apply(data['parts'])
                seen=stamp
                status='Cena sincronizada'
        f=root/'status.json'
        if f.exists() and f.stat().st_mtime_ns!=last_status:
            status=str(json.loads(f.read_bytes()))
            last_status=f.stat().st_mtime_ns
        if before==(seen,last_status):return .65
        for win in props.windows:
            for area in win.screen.areas:
                if area.type=='VIEW_3D':area.tag_redraw()
    except Exception:status='Confira a cena no painel do Lume'
    return .65
class LUME_OT_send(bpy.types.Operator):
    bl_idname='lume.send'
    bl_label='Enviar e atualizar cena'
    def execute(self,ctx):
        global status
        wm=ctx.window_manager
        text=wm.lume_text.strip()
        if not text or (root/'request.json').exists():return {'CANCELLED'}
        temp=root/'request.tmp'
        temp.write_text(json.dumps(text,ensure_ascii=False),encoding='utf8')
        os.replace(temp,root/'request.json')
        wm.lume_text=''
        status='Aguardando o Lume…'
        return {'FINISHED'}
class LUME_OT_keep(bpy.types.Operator):
    bl_idname='lume.keep'
    bl_label='Separar coleção para editar'
    def execute(self,ctx):
        global current,status
        if current:
            current.name='Lume · manual'
            current=None
            status='Coleção preservada. Oculte-a para comparar.'
        return {'FINISHED'}
class LUME_PT_panel(bpy.types.Panel):
    bl_label='Lume · Modelagem'
    bl_idname='LUME_PT_panel'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Lume'
    def draw(self,ctx):
        l=self.layout
        l.label(text='Usa o perfil de IA ativo')
        l.label(text='Envia pedido e dados da cena')
        l.prop(ctx.window_manager,'lume_text',text='')
        l.operator('lume.send',icon='PLAY')
        l.prop(ctx.window_manager,'lume_pause')
        l.operator('lume.keep')
        for i in range(0,min(180,len(status)),30):l.label(text=status[i:i+30])
        l.label(text='Salve com Arquivo > Salvar como')
for c in (LUME_OT_send,LUME_OT_keep,LUME_PT_panel):bpy.utils.register_class(c)
bpy.types.WindowManager.lume_text=bpy.props.StringProperty(name='Pedido',maxlen=3000)
bpy.types.WindowManager.lume_pause=bpy.props.BoolProperty(name='Pausar sincronização')
# The launcher always starts an empty factory session, never an existing .blend.
for ob in list(bpy.context.scene.objects):bpy.data.objects.remove(ob,do_unlink=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.show_region_ui=True
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.region_3d.view_distance=8
bpy.app.timers.register(tick,first_interval=.5)
(root/'ready').touch()
