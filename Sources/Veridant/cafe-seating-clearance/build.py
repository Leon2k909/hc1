"""Stage a cafe-only seating replacement against the current building model."""
from collections import Counter
from pathlib import Path
import hashlib
import importlib.util
import json
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import veridant_map as V
import veridant_table as T
import veridant_cafe_seating as S

chair_spec = importlib.util.spec_from_file_location("chair_export", ROOT / "Sources/Veridant/chair-v5/prepare.py")
chair_export = importlib.util.module_from_spec(chair_spec)
chair_spec.loader.exec_module(chair_export)

OUT = ROOT / "output/veridant/cafe-seating-clearance"
RESOURCE = "models/maps/veridant/cafe-seating-clearance"
STAGE = OUT / "stage" / RESOURCE
STAGE.mkdir(parents=True, exist_ok=True)
PARENT = ROOT / "Assets/models/maps/veridant/reception-stair-setback/buildings.vmdl"
OLD = ((-520, -100), (-520, 40), (-400, -120), (-400, 20), (-400, 140), (-520, 150))


def keys(lines):
    vertices = []
    paint = ""
    result = []
    for line in lines:
        if line.startswith("v "):
            vertices.append(tuple(round(float(x), 3) for x in line.split()[1:4]))
        elif line.startswith("usemtl "):
            paint = line.split()[1]
        elif line.startswith("f "):
            result.append((paint, tuple(sorted(vertices[int(token.split("/")[0]) - 1]
                                                for token in line.split()[1:]))))
    return result


old = K.Model()
for centre in OLD:
    T.build_top_into(old, centre)
    T.build_pedestal_into(old, centre)
V.configure(old)
K.write_obj(OUT / "old-tables.obj", old, "veridant_buildings")
remaining = Counter(keys((OUT / "old-tables.obj").read_text().splitlines()))
expected = sum(remaining.values())
parent = PARENT.read_text()
(OUT / "before.vmdl").write_bytes(PARENT.read_bytes())
guards = {PARENT.relative_to(ROOT).as_posix(): hashlib.sha256(PARENT.read_bytes()).hexdigest()}
mesh_pattern = r'\{\s*_class = "RenderMeshFile".*?\n\s*\},'
removed_chair_imports = 0
removed_faces = 0
for index, node in enumerate(re.findall(mesh_pattern, parent, re.S)):
    path = re.search(r'filename = "([^"]+)"', node).group(1)
    source = ROOT / "Assets" / path
    guards[source.relative_to(ROOT).as_posix()] = hashlib.sha256(source.read_bytes()).hexdigest()
    if re.fullmatch(r"models/maps/veridant/cafe-chair-fix/chairs-[0-4]\.obj", path):
        parent = parent.replace(node, "", 1)
        removed_chair_imports += 1
        continue
    lines = source.read_text().splitlines(keepends=True)
    faces = iter(keys(lines))
    kept = []
    count = 0
    for line in lines:
        if line.startswith("f "):
            key = next(faces)
            if remaining[key]:
                remaining[key] -= 1
                count += 1
                continue
        kept.append(line)
    if count:
        target = STAGE / f"retained-{index}.obj"
        target.write_text("".join(kept))
        for mtl in re.findall(r"^mtllib (.+)$", "".join(kept), re.M):
            shutil.copy2(source.parent / mtl.strip(), STAGE / mtl.strip())
        parent = parent.replace(path, RESOURCE + "/" + target.name, 1)
        removed_faces += count
assert removed_chair_imports == 5, removed_chair_imports
assert sum(remaining.values()) == 0, (expected, removed_faces, repr(+remaining)[:1500])

box_pattern = r'\{\s*_class = "PhysicsShapeBox".*?\n\s*\},'
removed_boxes = 0
for node in re.findall(box_pattern, parent, re.S):
    centre = tuple(map(float, re.search(r'origin = \[ ([^\]]+) \]', node).group(1).split(",")))
    dimensions = tuple(map(float, re.search(r'dimensions = \[ ([^\]]+) \]', node).group(1).split(",")))
    if centre in {(float(n), float(-e), 14.75) for e, n in OLD} and dimensions == (24, 24, 29.5):
        parent = parent.replace(node, "", 1)
        removed_boxes += 1
assert removed_boxes == 6, removed_boxes

template = re.search(mesh_pattern, parent, re.S).group()
new_nodes = []
new_boxes = []
for index, centre in enumerate(S.PLACEMENTS):
    group = K.Model()
    e, n = centre
    T.build_pedestal_into(group, centre)
    T.build_top_into(group, centre)
    group.collision_box((e - 12, n - 12, 0), (e + 12, n + 12, 29.5), "metal")
    V.configure(group)
    group.uv_source_name = "veridant_buildings"
    name = f"seating-{index}"
    K.write_obj(STAGE / (name + ".obj"), group, "veridant_buildings")
    K.write_vmdl(OUT / (name + ".vmdl"), RESOURCE, name, group)
    group_text = (OUT / (name + ".vmdl")).read_text()
    new_boxes.extend(re.findall(box_pattern, group_text, re.S))
    node = re.sub(r'name = "[^"]+"', f'name = "cafe_seating_{index}"', template, count=1)
    node = re.sub(r'filename = "[^"]+"', f'filename = "{RESOURCE}/{name}.obj"', node, count=1)
    new_nodes.append(node)
    chair_name = f"chairs-{index}"
    rows = [((e + offset, n), (-offset, 0), 0) for offset in (-24.0, 24.0)]
    chair_export.write_obj(STAGE / (chair_name + ".obj"), rows)
    chair_node = re.sub(r'name = "[^"]+"', f'name = "cafe_wall_chairs_{index}"', template, count=1)
    chair_node = re.sub(r'filename = "[^"]+"', f'filename = "{RESOURCE}/{chair_name}.obj"', chair_node, count=1)
    new_nodes.append(chair_node)
    counts = Counter(line.split()[0] for line in (STAGE / (name + ".obj")).read_text().splitlines() if line)
    assert max(counts.get(kind, 0) for kind in ("v", "vt", "vn")) < 65536, counts

position = parent.index(template) + len(template)
parent = parent[:position] + "\n" + "\n".join(new_nodes) + parent[position:]
position = parent.index("[", parent.index("children =", parent.index('_class = "PhysicsShapeList"'))) + 1
parent = parent[:position] + "\n" + "\n".join(new_boxes) + parent[position:]
(STAGE / "buildings.vmdl").write_text(parent)
manifest = {"guards": guards, "baseline_model": PARENT.relative_to(ROOT / "Assets").as_posix(),
            "removed_tables": 6, "removed_chairs": 15, "removed_table_faces": removed_faces,
            "tables": 3, "chairs": 6, "placements": S.PLACEMENTS}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
print(json.dumps({key: value for key, value in manifest.items() if key != "guards"}, indent=2))
