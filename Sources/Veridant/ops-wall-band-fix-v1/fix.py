"""Remove the overlapping stone band from the separate wall-return patch."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output/veridant/ops-wall-band-fix-v1"
STAGE = OUT / "stage/Assets"
parent = Path("models/maps/veridant/route-clearance-snd-v1/model-50d466d99570.vmdl")
mesh = Path("models/maps/veridant/route-clearance-snd-v1/mesh-86bd157acd1f.obj")
backup = OUT / "before"
for name in ("closure.obj", "closure.vmdl", "closure.mtl"):
    shutil.copy2(backup / name, STAGE / "models/maps/veridant/ops-wall-band" / name)
for path in (parent, mesh):
    saved = backup / path.name
    if not saved.exists():
        shutil.copy2(ROOT / "Assets" / path, saved)
lines = (backup / mesh.name).read_text().splitlines(keepends=True)
vertices = []
result = []
removed = 0
for line in lines:
    if line.startswith("v "):
        y,z,x=map(float,line.split()[1:])
        vertices.append((x,y,z))
    if line.startswith("f "):
        points=[vertices[int(t.split("/")[0])-1] for t in line.split()[1:]]
        if all(x == -684 and -607 <= y <= -420 and 112 <= z <= 128 for x,y,z in points):
            removed += 1
            continue
    result.append(line)
assert removed == 2, removed
target = STAGE / "models/maps/veridant/ops-wall-band-fix-v1/wall-ends.obj"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("".join(result))
for line in lines:
    if line.startswith("mtllib "):
        name = line.split(maxsplit=1)[1].strip()
        shutil.copy2(ROOT / "Assets" / mesh.parent / name, target.parent / name)
before=(backup / parent.name).read_text()
after=before.replace(mesh.as_posix(),target.relative_to(STAGE).as_posix())
assert before != after
if "PhysicsShapeList" in before:
    assert before.split("PhysicsShapeList",1)[1] == after.split("PhysicsShapeList",1)[1]
(STAGE / parent).parent.mkdir(parents=True, exist_ok=True)
(STAGE / parent).write_text(after)
assert [x for x in lines if not x.startswith("f ")] == [x for x in result if not x.startswith("f ")]
print("Removed 2 overlapping stone triangles. Wall-band model restored. Physics retained.")
