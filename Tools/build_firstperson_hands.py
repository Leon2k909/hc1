"""Bake the stock human hand pair for close-ups. Run with Blender 5.3 -b -P this_file -- <sbox folder>."""
from pathlib import Path
import bpy
import math
import sys
import re

engine = Path(sys.argv[sys.argv.index("--")+1])
source = engine/"addons/citizen/Assets/models/citizen_human"
directory = "models/operators/first_person/hands"
out = Path(__file__).resolve().parents[1]/"Assets"/directory
out.mkdir(parents=True,exist_ok=True)
doc = (source/"human.vmdl").read_text(encoding="utf-8-sig")


def model(sex):
    groups = []
    for name, remaps in re.findall(r'_class = "MaterialGroup"\s+name = "(\w+)"\s+remaps\s*=\s*\[([^\]]*)\]',doc):
        if not name.startswith("body_" if sex=="male" else "female_body_"):
            continue
        match = re.search(f'to = "(models/citizen_human/bodies/{sex}/[^"]+)"',remaps)
        assert match, name
        groups.append((name,match[1]))
    assert len(groups) == (7 if sex == 'male' else 4)
    original = groups[0][1]
    materials = '\n'.join(
        f'            {{ _class = "MaterialGroup" name = "{name}" remaps = [ {{ from = "{original}" to = "{path}" }} ] }},'
        for name,path in groups)
    result = doc.splitlines()[0] + f"""
{{
    rootNode =
    {{
        _class = "RootNode"
        children =
        [
            {{ _class = "MaterialGroupList" children = [
                {{ _class = "DefaultMaterialGroup" remaps = [ {{ from = "{sex}_body.vmat" to = "{original}" }} ] }},
{materials}
            ] }},
            {{ _class = "RenderMeshList" children = [
                {{ _class = "RenderMeshFile" name = "hands" filename = "{directory}/{sex}.fbx" import_scale = 39.37007874 }}
            ] }},
        ]
    }}
}}
"""
    (out/f'{sex}.vmdl').write_text(result,encoding='utf-8',newline='\n')


def build(sex):
    original=set(bpy.data.objects)
    src = source/"bodies"/sex/f"citizen_human_body_{sex}.fbx"
    assert bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,use_custom_props=False,
                                    use_image_search=False)=={'FINISHED'}
    hands,=[o for o in set(bpy.data.objects)-original if o.name == f"human_{sex}_hands"]
    rig=hands.parent
    assert rig.type=='ARMATURE' and len(hands.data.uv_layers)==1
    assert hands.data.materials[0].name == f'{sex}_body'
    rig.data.pose_position='REST'
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    hands.select_set(True)
    bpy.context.view_layer.objects.active=hands
    before=len(hands.data.polygons)
    # One pass at authoring time. Smooth UVs within each island and keep the wrist border.
    mod=hands.modifiers.new("Close up", "SUBSURF")
    mod.levels=mod.render_levels=1
    mod.uv_smooth='PRESERVE_BOUNDARIES'
    mod.boundary_smooth='PRESERVE_CORNERS'
    hands.modifiers.move(len(hands.modifiers)-1,0)
    assert bpy.ops.object.modifier_apply(modifier=mod.name)=={'FINISHED'}
    if hands.data.has_custom_normals:
        assert bpy.ops.mesh.customdata_custom_splitnormals_clear()=={'FINISHED'}
    for face in hands.data.polygons:
        face.use_smooth=True
    assert bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)=={'FINISHED'}
    assert bpy.ops.object.vertex_group_normalize_all(lock_active=False)=={'FINISHED'}
    assert all(0<len(v.groups)<=4 and math.isclose(sum(g.weight for g in v.groups),1,abs_tol=.0001)
               for v in hands.data.vertices)
    bpy.context.view_layer.update()
    if '--qa' in sys.argv:
        sys.path.insert(0,sys.argv[sys.argv.index('--qa')+1])
        import qa_check
        # The left and right hands are separate by design. Inspect each in isolation.
        import bmesh
        check=hands.copy()
        check.data=hands.data.copy()
        bpy.context.collection.objects.link(check)
        for side in (-1,1):
            check.data=hands.data.copy()
            bm=bmesh.new()
            bm.from_mesh(check.data)
            remove=[v for v in bm.verts if (check.matrix_world @ v.co).x*side<0]
            assert len(remove)*2==len(bm.verts)
            bmesh.ops.delete(bm,geom=remove,context='VERTS')
            bm.to_mesh(check.data)
            bm.free()
            bpy.context.view_layer.update()
            report=qa_check.run(objects=[check.name],profile='game',eps=.00001)
            print("QA",sex,side,report['pass'],report['errors'][:5],report['warnings'][:8])
            assert report['pass']
        check.select_set(False)
    rig.select_set(True)
    target=out/f'{sex}.fbx'
    assert bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,object_types={'MESH','ARMATURE'},
        use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,use_custom_props=False,
        axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_UNITS')=={'FINISHED'}
    assert target.stat().st_size>0
    print(sex,before,"->",len(hands.data.loop_triangles),"triangles",tuple(hands.dimensions),target.stat().st_size)
    model(sex)


for gender in ('male','female'):
    build(gender)
