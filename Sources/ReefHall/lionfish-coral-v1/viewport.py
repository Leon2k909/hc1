"""Native, on-screen Blender asset editor views. No render cameras or lights."""
import bpy, math, sys, traceback, json
from mathutils import Vector
from pathlib import Path
sys.dont_write_bytecode=True
folder=Path(__file__).resolve().parent
source=Path(r"C:/sbox-projects/hc1/forked-shooter-main/Assets/models/maps/reefhall/fauna")
output=folder/"Assets/models/maps/reefhall/fauna"
mode=sys.argv[sys.argv.index("--")+1]
assert not bpy.data.filepath and not bpy.app.background
sc=bpy.context.scene
print("Factory editor",bpy.app.version_string,sc.unit_settings.system,[(o.name,o.type) for o in sc.objects],flush=True)
assert all(o.name in {"Cube","Camera","Light"} for o in sc.objects)
for ob in list(sc.objects):
    bpy.data.objects.remove(ob,do_unlink=True)
sc.unit_settings.system='IMPERIAL'
sc.unit_settings.scale_length=.0254
sc.unit_settings.length_unit='INCHES'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
bpy.context.preferences.view.show_splash=False
def model(name,path):
    pos=[]; vt=[]; normals=[]; polygons=[]; face_uv=[]; face_norm=[]
    for row in (path/(name+".obj")).read_text().splitlines():
        w=row.split()
        if not w:continue
        if w[0] in ("v","vn"):
            a,b,c=map(float,w[1:])
            (pos if w[0]=="v" else normals).append((c,a,b))
        if w[0]=="vt": vt.append(tuple(map(float,w[1:3])))
        if w[0]=="f":
            corners=[tuple(int(part)-1 for part in ref.split('/')) for ref in w[1:]]
            polygons.append(tuple(tri[0] for tri in corners))
            face_uv.extend(vt[tri[1]] for tri in corners)
            face_norm.extend(normals[tri[2]] for tri in corners)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pos,[],polygons)
    mesh.update()
    layer=mesh.uv_layers.new(name="Swim UV")
    layer.data.foreach_set('uv',[i for pair in face_uv for i in pair])
    for f in mesh.polygons: f.use_smooth=True
    mesh.normals_split_custom_set(face_norm)
    mat=bpy.data.materials.new(name)
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value=.5
    tex=nt.nodes.new("ShaderNodeTexImage")
    tex.location=(-450,250)
    tex.image=bpy.data.images.load(str(path/(name+'_color.png')))
    tex.image.pack()
    nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    nt.nodes.active=tex
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(name,mesh)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob
    bpy.context.view_layer.update()
    print("Mesh",name,len(mesh.vertices),len(mesh.loop_triangles),tuple(ob.dimensions),flush=True)
    return ob

views={
   'hero':((.69,-1,.21),(-.39,0,.92),10.8),
   'side':((0,-1,.035),(-.49,0,.92),10.7),
   'face':((.8,-1,.13),(2.88,0,.32),4.1),
   'front':((1,-.075,.06),(0,0,.92),10.8),
   'wire':((.57,-1,.29),(-.44,0,.86),10.8),
   'pieces':((-.32,-1,.31),(-.44,0,.86),10.8),
}
def layout():
    win=bpy.context.window_manager.windows[0]
    area=max((a for a in win.screen.areas if a.type=="VIEW_3D"),key=lambda a:a.width*a.height)
    region=next(r for r in area.regions if r.type=='WINDOW')
    return win,area,region
def setup():
    win,a,r=layout()
    with bpy.context.temp_override(window=win,area=a,region=r):
        bpy.ops.screen.screen_full_area(use_hide_panels=True)
def frame(view):
    w,a,r=layout()
    sp=a.spaces.active
    sp.overlay.show_overlays=False
    sp.show_gizmo=False
    sp.show_region_toolbar=False
    sp.show_region_ui=False
    sh=sp.shading
    sh.type="SOLID"
    sh.light='STUDIO'
    sh.color_type="TEXTURE"
    sh.show_object_outline=False
    sh.show_cavity=True
    sh.cavity_type="WORLD"
    sh.background_type="VIEWPORT"
    sh.background_color=(.029,.065,.095)
    rv=sp.region_3d
    viewdir,tgt,d=views[view]
    rv.view_perspective='ORTHO'
    rv.view_rotation=(-Vector(viewdir)).to_track_quat('-Z','Y')
    rv.view_location=tgt
    rv.view_distance=d*max(1.0,(r.width/r.height)/1.167)
    if view=='wire':
        sp.overlay.show_overlays=True
        sp.overlay.show_wireframes=True
        sp.overlay.show_floor=False
        sp.overlay.show_axis_x=sp.overlay.show_axis_y=False
        sp.overlay.show_text=False
        sp.overlay.show_cursor=False
        sp.overlay.show_ortho_grid=False
    if view=='pieces':
        sh.color_type='RANDOM'
    a.tag_redraw()
def capture(path):
    win,a,r=layout()
    with bpy.context.temp_override(window=win,area=a,region=r):
        assert bpy.ops.screen.screenshot_area(filepath=str(folder/(path+".png")),check_existing=False)=={'FINISHED'}
    print("Captured",path,a.width,a.height,flush=True)
def main():
    yield .6
    setup()
    yield .62
    for item in (['before'] if mode=='before' else ['after'] if mode in ('draft','final') else ['before','after']):
        new=item=='after'
        ob=model('lionfish_coral' if new else 'lionfish',output if new else source)
        if new:
            sys.path.insert(0,str(folder))
            from validate import inspect
            inspect(ob)
        for v in (['hero','side','face','front','pieces','wire'] if new and mode!='draft' else ['hero','side','face','front']):
            frame(v)
            yield 1.4 if v=="hero" else .75
            capture(item+"_"+v)
            yield .15
        if new and mode!='draft':
            frame("hero")
            yield .25
            w,a,r=layout()
            with bpy.context.temp_override(window=w,area=a,region=r):
                bpy.ops.screen.screen_full_area(use_hide_panels=True)
            yield .55
            frame("hero")
            bpy.ops.wm.save_as_mainfile(filepath=str(folder/"Lionfish_Coral.blend"),compress=True,copy=True)
        if not new and mode!='before':
            me=ob.data
            mat=me.materials[0]
            tex=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
            bpy.data.objects.remove(ob,do_unlink=True)
            if not me.users:bpy.data.meshes.remove(me)
            if not mat.users:bpy.data.materials.remove(mat)
            if not tex.users:bpy.data.images.remove(tex)
    yield .15
run=main()
def tick():
    try:return next(run)
    except StopIteration:pass
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(tick,first_interval=.35)
