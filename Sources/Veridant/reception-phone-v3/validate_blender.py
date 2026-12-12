"""Validate the exported OBJ and retain an editable Blender copy."""
from pathlib import Path
import json
import math

import bpy

ROOT=Path(__file__).resolve().parents[3]
source=ROOT/"output/veridant/reception-phone-v3/stage/Assets/models/props/veridant/reception_phone_v3/phone.obj"
vertices=[]
normals=[]
uvs=[]
faces=[]
face_normals=[]
face_uvs=[]
face_materials=[]
materials=[]
material=0
for line in source.read_text().splitlines():
    items=line.split()
    if not items:
        continue
    if items[0]=="v":
        y,z,x=map(float,items[1:])
        vertices.append((x*.0254,y*.0254,z*.0254))
    elif items[0]=="vn":
        y,z,x=map(float,items[1:])
        normals.append((x,y,z))
    elif items[0]=="vt":
        uvs.append(tuple(map(float,items[1:])))
    elif items[0]=="usemtl":
        if items[1] not in materials:
            materials.append(items[1])
        material=materials.index(items[1])
    elif items[0]=="f":
        indices=[tuple(int(v)-1 for v in token.split("/")) for token in items[1:]]
        faces.append([v[0] for v in indices])
        face_uvs.append([uvs[v[1]] for v in indices])
        face_normals.append([normals[v[2]] for v in indices])
        face_materials.append(material)
assert all(math.isfinite(value) for point in vertices for value in point)
mesh=bpy.data.meshes.new("Reception telephone v3 export")
mesh.from_pydata(vertices,[],faces)
mesh.update()
assert not mesh.validate(clean_customdata=False),"Blender found invalid exported mesh data"
bad=[polygon.index for polygon in mesh.polygons if polygon.area<=1e-12]
if bad:
    print("DEGENERATE",[(index,materials[face_materials[index]],faces[index],
          [vertices[v] for v in faces[index]]) for index in bad[:12]])
assert not bad,"Degenerate exported face"
uv_layer=mesh.uv_layers.new(name="UVMap")
for polygon,coordinates in zip(mesh.polygons,face_uvs):
    for loop_index,coordinate in zip(polygon.loop_indices,coordinates):
        uv_layer.data[loop_index].uv=coordinate
if hasattr(mesh,"normals_split_custom_set"):
    mesh.normals_split_custom_set([normal for face in face_normals for normal in face])
    for polygon in mesh.polygons:
        polygon.use_smooth=True
for name in materials:
    material_data=bpy.data.materials.new(name)
    mesh.materials.append(material_data)
for polygon,material_index in zip(mesh.polygons,face_materials):
    polygon.material_index=material_index
scene=bpy.data.scenes.new("Reception telephone v3")
scene.unit_settings.system="METRIC"
collection=bpy.data.collections.new("Telephone editable export")
scene.collection.children.link(collection)
obj=bpy.data.objects.new("Reception telephone v3",mesh)
collection.objects.link(obj)
bpy.context.window.scene=scene
mesh.calc_loop_triangles()
report={
    "blenderVersion":bpy.app.version_string,
    "triangles":len(mesh.loop_triangles),
    "degenerateFaces":0,
    "invalidMeshData":False,
    "materials":materials,
    "vertices":len(vertices),
}
output=ROOT/"output/veridant/reception-phone-v3/blender-checks.json"
output.write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_name("reception-phone-v3.blend")))
print(json.dumps(report))
