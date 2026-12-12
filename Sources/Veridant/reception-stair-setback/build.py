"""Stage a scoped 48-inch reception stair and stairwell relocation."""
from pathlib import Path
from collections import Counter
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import veridant_map as V
import veridant_parts as P

OUT = ROOT / "output/veridant/reception-stair-setback"
RESOURCE = "models/maps/veridant/reception-stair-setback"
STAGE = OUT / "stage" / RESOURCE
STAGE.mkdir(parents=True, exist_ok=True)


def structure(delta):
    m = K.Model()
    opening_start = 300 + delta - (24 if delta else 0)
    for a, b, c, d, hide in (
        (-200, 220, 200, opening_start, ()),
        (-200, -184, opening_start, 447 + delta, ("-e",)),
        (-78, 220, opening_start, 447 + delta, ()),
        (-200, 220, 447 + delta, 760, ("+n",)),
    ):
        paints = {"default": "vr_stone", "+z": None, "-z": "vr_ceiling", "+n": None}
        for face in hide:
            paints[face] = None
        if a <= -200:
            paints["-e"] = None
        V.solid(m, a, b, c, d, 112, 128, paints)
        V.floor(m, a, b, c, d, 128, "vr_paving")
    if delta:
        P.card(m, "vr_stone", [(-184, opening_start, 112), (-78, opening_start, 112),
                                (-78, opening_start, 128), (-184, opening_start, 128)], (0, 1, 0))
    P.stone_stair(m, (-134, 260 + delta), (-134, 447 + delta), 100, 0, 128,
                  sides=(True, False), name="reception stair", closed=True)
    V.configure(m)
    m.uv_source_name = "veridant_buildings"
    return m


def face_keys(lines):
    vertices = []
    material = ""
    keys = []
    for line in lines:
        if line.startswith("v "):
            vertices.append(tuple(round(float(x), 3) for x in line.split()[1:4]))
        elif line.startswith("usemtl "):
            material = line.split()[1]
        elif line.startswith("f "):
            keys.append((material, tuple(sorted(vertices[int(x.split("/")[0]) - 1]
                                                  for x in line.split()[1:]))))
    return keys


def shift_upper_rail(lines):
    vertices = [tuple(map(float, line.split()[1:4])) for line in lines if line.startswith("v ")]
    keys = iter(face_keys(lines))
    replacements = {}
    new_vertices = []
    result = []
    moved = 0
    for line in lines:
        if line.startswith("f "):
            paint, points = next(keys)
            if paint == "vr_steel" and all(74 <= x <= 187 and 127 <= y <= 173 and 296 <= z <= 450 for x, y, z in points):
                tokens = []
                for token in line.split()[1:]:
                    parts = token.split("/")
                    old_index = int(parts[0])
                    if old_index not in replacements:
                        x, y, z = vertices[old_index - 1]
                        replacements[old_index] = len(vertices) + len(new_vertices) + 1
                        new_z = z + 24 if z <= 300.6 else 323 + (z - 299) * 172 / 148
                        new_vertices.append(f"v {x:.6f} {y:.6f} {new_z:.6f}\n")
                    parts[0] = str(replacements[old_index])
                    tokens.append("/".join(parts))
                line = "f " + " ".join(tokens) + "\n"
                moved += 1
        result.append(line)
    if not moved:
        return result, 0
    # Imported sources contain interleaved OBJ chunks. Forward vertex references
    # compile with corrupt bounds, so emit every attribute before the faces.
    header = [line for line in result if line.startswith(("#", "mtllib ", "o "))]
    attributes = [line for line in result if line.startswith("v ")] + new_vertices
    attributes += [line for line in result if line.startswith("vt ")]
    attributes += [line for line in result if line.startswith("vn ")]
    faces = [line for line in result if line.startswith(("usemtl ", "g ", "s ", "f "))]
    return header + attributes + faces, moved


old = structure(0)
new = structure(48)
for name, model in (("old", old), ("new", new)):
    K.write_obj(OUT / (name + ".obj"), model, "veridant_buildings")
    K.write_vmdl(OUT / (name + ".vmdl"), RESOURCE, name, model)
old_keys = Counter(face_keys((OUT / "old.obj").read_text().splitlines()))
new_keys = Counter(face_keys((OUT / "new.obj").read_text().splitlines()))
remove = old_keys - new_keys
add = new_keys - old_keys
parent_path = ROOT / "Assets/models/maps/veridant/cafe-backbar-relocated/buildings.vmdl"
parent = parent_path.read_text()
(OUT / "before.vmdl").write_text(parent)
remaining = remove.copy()
removed = 0
trim_removed = 0
for index, node in enumerate(re.findall(r'\{\s*_class = "RenderMeshFile".*?\n\s*\},', parent, re.S)):
    source_path = re.search(r'filename = "([^"]+)"', node).group(1)
    source = ROOT / "Assets" / source_path
    lines = source.read_text().splitlines(keepends=True)
    keys = iter(face_keys(lines))
    kept = []
    count = 0
    trim_count = 0
    for line in lines:
        if line.startswith("f "):
            key = next(keys)
            paint, points = key
            timber = paint == "vr_timber" and all(191.99 <= x <= 200.01 and -.01 <= y <= 112.01 and -317.11 <= z <= -307.89 for x, y, z in points)
            backing = paint == "vr_window_lit" and all(199.39 <= x <= 199.91 and 1.99 <= y <= 108.01 and -320.01 <= z <= -299.99 for x, y, z in points)
            if timber or backing:
                trim_count += 1
                continue
            if remaining[key]:
                remaining[key] -= 1
                count += 1
                continue
        kept.append(line)
    shifted_rail = "reception-stair-rail-v1/rail.obj" in source_path
    upper_rail_count = 0
    if not shifted_rail:
        kept, upper_rail_count = shift_upper_rail(kept)
    trim_removed += trim_count
    if count or shifted_rail or upper_rail_count or trim_count:
        if not any(line.startswith("f ") for line in kept):
            parent = parent.replace(node, "", 1)
            removed += count
            continue
        if shifted_rail:
            translated = []
            for line in kept:
                if line.startswith("v "):
                    x, y, z = map(float, line.split()[1:4])
                    line = f"v {x:.6f} {y:.6f} {z + 48:.6f}\n"
                translated.append(line)
            kept = translated
        target = STAGE / f"part-{index}.obj"
        target.write_text("".join(kept))
        for mtl in re.findall(r"^mtllib (.+)$", "".join(kept), re.M):
            (STAGE / mtl.strip()).write_bytes((source.parent / mtl.strip()).read_bytes())
        parent = parent.replace(source_path, RESOURCE + "/" + target.name, 1)
        removed += count
missing = sum(remaining.values())
(OUT / "matching.json").write_text(json.dumps({"removed": removed, "expected": sum(remove.values()),
                                               "missing": missing, "unmatched": repr(+remaining)}, indent=2))
assert missing == 0, (removed, sum(remove.values()), repr(+remaining)[:1500])

# Keep all vertex/UV/normal indices in the generated addition, emitting only changed faces.
lines = (OUT / "new.obj").read_text().splitlines(keepends=True)
keys = iter(face_keys(lines))
kept = []
for line in lines:
    if line.startswith("f "):
        key = next(keys)
        if not add[key]:
            continue
        add[key] -= 1
    kept.append(line.replace("mtllib new.mtl", "mtllib additions.mtl"))
(STAGE / "additions.obj").write_text("".join(kept))
(STAGE / "additions.mtl").write_bytes((OUT / "new.mtl").read_bytes())
node = re.search(r'\{\s*_class = "RenderMeshFile".*?\n\s*\},', parent, re.S)
extra = re.sub(r'name = "[^"]+"', 'name = "reception_stair_setback"', node.group(), count=1)
extra = re.sub(r'filename = "[^"]+"', f'filename = "{RESOURCE}/additions.obj"', extra, count=1)
parent = parent[:node.end()] + "\n" + extra + parent[node.end():]

# Replace only changed slab collision boxes and the walking wedge from the same generator.
box_pattern = r'\{\s*_class = "PhysicsShapeBox".*?\n\s*\},'
old_text = (OUT / "old.vmdl").read_text()
new_text = (OUT / "new.vmdl").read_text()
old_boxes = Counter(re.findall(box_pattern, old_text, re.S))
new_boxes = Counter(re.findall(box_pattern, new_text, re.S))
for box, count in (old_boxes - new_boxes).items():
    assert parent.count(box) >= count
    parent = parent.replace(box, "", count)
insert = parent.index('children =', parent.index('_class = "PhysicsShapeList"'))
insert = parent.index('[', insert) + 1
parent = parent[:insert] + "\n" + "\n".join((new_boxes - old_boxes).elements()) + parent[insert:]

assert len(old.hulls) == len(new.hulls) == 1
hull_path = "models/maps/veridant/veridant_buildings_hulls_default.obj"
source = ROOT / "Assets/models/maps/veridant/hall-open-hulls.obj"
lines = source.read_text().splitlines(keepends=True)
old_hull_obj = OUT / "old_hull.obj"
K.write_hulls_obj(old_hull_obj, [old.hulls[0][0]])
target_keys = Counter(key[1] for key in face_keys(old_hull_obj.read_text().splitlines()))
keys = iter(face_keys(lines))
kept = []
for line in lines:
    if line.startswith("f "):
        key = next(keys)[1]
        if target_keys[key]:
            target_keys[key] -= 1
            continue
    kept.append(line)
assert sum(target_keys.values()) == 0, "Old walking wedge missing"
(STAGE / "hulls.obj").write_text("".join(kept))
parent = parent.replace(hull_path, RESOURCE + "/hulls.obj")
K.write_hulls_obj(STAGE / "stair_hull.obj", [new.hulls[0][0]])
hull_node = re.search(r'\{\s*_class = "PhysicsHullFile".*?\n\s*\},', parent, re.S)
extra = re.sub(r'filename = "[^"]+"', f'filename = "{RESOURCE}/stair_hull.obj"', hull_node.group())
extra = re.sub(r'name = "[^"]+"', 'name = "reception_stair_walking_hull"', extra, count=1)
parent = parent[:hull_node.end()] + "\n" + extra + parent[hull_node.end():]
(STAGE / "buildings.vmdl").write_text(parent)
print(json.dumps({"removed_triangles": removed, "added_triangles": sum((new_keys - old_keys).values()),
                  "setback": 48, "jamb_trim_removed": trim_removed, "stage": str(STAGE)}, indent=2))
