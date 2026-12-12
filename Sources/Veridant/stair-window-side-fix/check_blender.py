"""Read-only export validation in background Blender."""
from pathlib import Path
import json
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
path = ROOT / "Assets/models/maps/veridant/stair-window-side-fix/closure.obj"
vertices, normals, faces, normal_ids = [], [], [], []
for line in path.read_text().splitlines():
    if line.startswith('v '):vertices.append(tuple(map(float,line.split()[1:4])))
    elif line.startswith('vn '):normals.append(Vector(tuple(map(float,line.split()[1:4]))))
    elif line.startswith('f '):
        tokens=[token.split('/') for token in line.split()[1:]]
        faces.append(tuple(int(token[0])-1 for token in tokens))
        normal_ids.append(int(tokens[0][2])-1)
mesh=bpy.data.meshes.new('Stair closure validation')
mesh.from_pydata(vertices,[],faces)
assert not mesh.validate(verbose=True)
degenerate=0
reversed_faces=0
for face,normal_id in zip(faces,normal_ids):
    a,b,c=(Vector(vertices[i]) for i in face)
    cross=(b-a).cross(c-a)
    degenerate += cross.length<1e-7
    reversed_faces += cross.normalized().dot(normals[normal_id])<.99
assert degenerate==0 and reversed_faces==0,(degenerate,reversed_faces)
report=dict(blender=bpy.app.version_string,triangles=len(faces),
            degenerate=degenerate,reversed_faces=reversed_faces)
(ROOT/'output/veridant/stair-window-side-fix/mesh-check.json').write_text(json.dumps(report,indent=2))
print(report)
