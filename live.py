"""Lume Live. Synchronize the dedicated collection only."""
import bpy,os,json,sys,hashlib,time
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
seen=last_status=current=None
revision=pending=None
status='Pronto para modelar'
cache={}
dirty=False
changed_at=0.
conflict=False
applying=False
def send_file(name,data):
    tmp=root/(name+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8')
    if tmp.stat().st_size>4000000:
        tmp.unlink()
        raise ValueError('Cena muito grande')
    os.replace(tmp,root/name)
def signature(p):
    return hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
def apply(parts):
    global current,applying
    applying=True
    try:
        if current is None:
            current=bpy.data.collections.new('Lume · ao vivo')
            bpy.context.scene.collection.children.link(current)
        incoming={p['name']:p for p in parts}
        for name in list(cache):
            if name in incoming:continue
            _,ob,_=cache.pop(name)
            try:
                if ob.name in current.objects:
                    current.objects.unlink(ob)
                    if not ob.users_collection:
                        old=ob.data
                        bpy.data.objects.remove(ob,do_unlink=True)
                        if old.users==0:bpy.data.meshes.remove(old)
            except ReferenceError:pass
        for name,p in incoming.items():
            sig=signature(p)
            prior=cache.get(name)
            ob=None
            if prior:
                try:
                    if prior[1].name in current.objects:
                        if prior[0]==sig:continue
                        ob=prior[1]
                except ReferenceError:pass
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata(p['points'],[],p['faces'])
            mesh.validate()
            mesh.update()
            if ob is None:
                ob=bpy.data.objects.new(name,mesh)
                current.objects.link(ob)
            else:
                old=ob.data
                previous=ob.active_material
                ob.data=mesh
                ob.matrix_world.identity()
                if old.users==0:bpy.data.meshes.remove(old)
                if previous and previous.users==0:bpy.data.materials.remove(previous)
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
            cache[name]=(sig,ob,fingerprint(ob))
    finally:applying=False

def capture(ob):
    if len(ob.data.vertices)>24000 or len(ob.data.polygons)>26000:raise ValueError()
    data=dict(type='mesh',points=[[round(x,6) for x in ob.matrix_world @ v.co] for v in ob.data.vertices],faces=[list(p.vertices) for p in ob.data.polygons],smooth=bool(len(ob.data.polygons) and ob.data.polygons[0].use_smooth))
    mat=ob.active_material
    if mat:
        bs=mat.node_tree.nodes.get('Principled BSDF') if mat.use_nodes else None
        col=bs.inputs['Base Color'].default_value if bs else mat.diffuse_color
        data.update(color='#'+''.join('%02x'%round(max(0,min(x,1))**(1/2.2)*255) for x in col[:3]),metal=round(bs.inputs['Metallic'].default_value if bs else mat.metallic,4),rough=round(bs.inputs['Roughness'].default_value if bs else mat.roughness,4),glow=round(bs.inputs['Emission Strength'].default_value,4) if bs else 0)
    return data
def fingerprint(ob):return signature(capture(ob))
def mark(scene,graph):
    global dirty,changed_at
    if not applying and current and bpy.context.window_manager.lume_return and any(isinstance(u.id,(bpy.types.Mesh,bpy.types.Object,bpy.types.Material,bpy.types.Collection)) for u in graph.updates):
        dirty=True;changed_at=time.monotonic()
def push():
    global pending,dirty,status,submitted
    if current is None or revision is None or pending or conflict:return
    changes=[];removed=[];tracked=set()
    for name,(_,ob,baseline) in cache.items():
        try:linked=ob.name in current.objects
        except ReferenceError:linked=False
        if not linked:
            removed.append(name);continue
        tracked.add(ob.as_pointer())
        data=capture(ob)
        if signature(data)!=baseline:changes.append(dict(data,name=name))
    for ob in current.objects:
        if ob.type=='MESH' and ob.as_pointer() not in tracked:
            if ob.name in cache:raise ValueError()
            changes.append(dict(capture(ob),name=ob.name,new=True))
    dirty=False
    if not changes and not removed:return
    token=os.urandom(8).hex()
    send_file('edit.json',dict(id=token,base=revision,changes=changes,removed=removed))
    for ob in current.objects:
        if ob.type=='MESH' and ob.as_pointer() not in tracked:cache[ob.name]=('',ob,fingerprint(ob))
    submitted={ob.as_pointer():fingerprint(ob) for ob in current.objects if ob.type=='MESH'}
    pending=token
    status='Enviando edições locais…'
ghost_stamp=None
ghost_lines=[]
ghost_points=[]
def wire_preview():
    global ghost_stamp,ghost_points,ghost_lines
    p=root/'draft.json'
    if not p.exists() or p.stat().st_mtime_ns==ghost_stamp:return
    ghost_stamp=p.stat().st_mtime_ns
    data=json.loads(p.read_bytes())
    ghost_points=[];ghost_lines=[]
    if data['rev']==revision:
        for part in data['parts']:
            pts=part['points']
            if not part['faces']:ghost_points.extend(pts)
            for f in part['faces']:
                for i,n in enumerate(f):ghost_lines.extend([pts[f[i-1]],pts[n]])
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type=='VIEW_3D':area.tag_redraw()
def draw_ghost():
    if conflict or bpy.context.window_manager.lume_pause or not (ghost_points or ghost_lines):return
    import gpu
    from gpu_extras.batch import batch_for_shader
    shader=gpu.shader.from_builtin('UNIFORM_COLOR')
    shader.bind()
    shader.uniform_float('color',(1.,.46,.08,1.))
    if ghost_lines:batch_for_shader(shader,'LINES',{'pos':ghost_lines}).draw(shader)
    if ghost_points:
        gpu.state.point_size_set(4)
        try:batch_for_shader(shader,'POINTS',{'pos':ghost_points}).draw(shader)
        finally:gpu.state.point_size_set(1)
if not bpy.app.background:bpy.types.SpaceView3D.draw_handler_add(draw_ghost,(),'WINDOW','POST_VIEW')
def tick():
    global status,seen,last_status,revision,pending,conflict,dirty
    try:
        before=(seen,last_status,status)
        props=bpy.context.window_manager
        source=root/'scene.json'
        if not props.lume_pause and bpy.context.mode=='OBJECT' and source.exists():
            if dirty and not props.lume_return:dirty=False
            ack=root/'ack.json'
            if pending and ack.exists():
                reply=json.loads(ack.read_bytes())
                if reply['id']==pending:
                    pending=None
                    now={ob.as_pointer():fingerprint(ob) for ob in current.objects if ob.type=='MESH'}
                    conflict=not reply['ok'] or now!=submitted
                    status='Edição aceita' if not conflict else 'Conflito. Separe ou recarregue a cena.'
                    if not conflict:
                        revision=reply['rev']
                        dirty=False
            if dirty and props.lume_return and current is not None and revision is not None and not pending and not conflict:
                if time.monotonic()-changed_at<.45:return .2
                push()
            stamp=source.stat().st_mtime_ns
            if stamp!=seen and not pending and not conflict:
                data=json.loads(source.read_bytes())
                apply(data['parts'])
                revision=data.get('rev')
                seen=stamp
                status='Cena sincronizada'
        if not props.lume_pause:wire_preview()
        f=root/'status.json'
        if not conflict and f.exists() and f.stat().st_mtime_ns!=last_status:
            status=str(json.loads(f.read_bytes()))
            last_status=f.stat().st_mtime_ns
        if before!=(seen,last_status,status):
            for win in props.windows:
                for area in win.screen.areas:
                    if area.type=='VIEW_3D':area.tag_redraw()
    except Exception:
        conflict=True
        status='Edição inválida. Separe para preservar.'
    return .25
class LUME_OT_reload(bpy.types.Operator):
    bl_idname='lume.reload'
    bl_label='Descartar edições e recarregar'
    def execute(self,ctx):
        global conflict,seen,dirty,current
        if pending:return {'CANCELLED'}
        if current:
            current.name='Lume · cópia local'
            current.hide_viewport=True;current.hide_render=True
        cache.clear();current=None;conflict=False;seen=None;dirty=False
        return {'FINISHED'}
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
        global current,status,conflict,dirty,seen
        if current:
            current.name='Lume · manual'
            cache.clear();conflict=False;dirty=False;seen=None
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
        l.prop(ctx.window_manager,'lume_return')
        if conflict:l.operator('lume.reload')
        l.operator('lume.keep')
        for i in range(0,min(180,len(status)),30):l.label(text=status[i:i+30])
        l.label(text='Salve com Arquivo > Salvar como')
for c in (LUME_OT_reload,LUME_OT_send,LUME_OT_keep,LUME_PT_panel):bpy.utils.register_class(c)
bpy.types.WindowManager.lume_text=bpy.props.StringProperty(name='Pedido',maxlen=3000)
bpy.types.WindowManager.lume_pause=bpy.props.BoolProperty(name='Pausar sincronização')
bpy.types.WindowManager.lume_return=bpy.props.BoolProperty(name='Enviar malhas editadas ao Lume',default=False)
bpy.app.handlers.depsgraph_update_post.append(mark)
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
