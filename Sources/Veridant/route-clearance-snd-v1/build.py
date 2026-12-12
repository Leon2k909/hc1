"""Widen existing Veridant portals while retaining the current authored models."""
from pathlib import Path
import hashlib
import itertools
import json
import math
import re
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output/veridant/route-clearance-snd-v1"
RESOURCE = "models/maps/veridant/route-clearance-snd-v1"
STAGE = OUT / "stage" / RESOURCE
STAGE.mkdir(parents=True, exist_ok=True)
audit = json.loads((OUT / "audit-before.json").read_text())
foliage_meshes = set()
for item in audit["models"]:
    if item["Name"] == "Foliage and Balcony Planting":
        foliage_meshes.update(re.findall(r'filename = "([^"]+\.obj)"',(ROOT/"Assets"/item["render"]).read_text()))


def vector(value):
    return np.array([float(x) for x in value.split(",")])


portals = []
for item in audit["portals"]:
    width = round(item["width"])
    target = 112 if width >= 80 else 96
    portal = dict(item, oldWidth=width, newWidth=target)
    portal["newCentre"] = item["centre"]
    if item["name"] == "Reception glazed door":
        portal["newCentre"] = "208,-148,0"
    elif item["name"] == "Cafe south glazed door":
        portal["newCentre"] = "-115,268,0"
    elif item["name"] == "Cafe north glazed door":
        portal["newCentre"] = "115,268,0"
        portal["newWidth"] = 112
    portals.append(portal)
(OUT / "portals.json").write_text(json.dumps(portals, indent=2))

furniture = [
    ("f74de9ff-a3bf-5121-89fa-750a5b667710", "-300,600,0"),
    ("68317e94-be53-5d94-ac9c-2a11094da9d1", "-470,600,0"),
    ("ebc363b4-8870-54c4-817d-0df6c05fcd9e", "-380,242,0"),
    ("a2562aad-9ff6-43e4-83a0-99fa5f827db0", "-380,300,0"),
    ("102c095b-1a96-4c51-a0d2-42fef5fc4fe4", "-520,665,0"),
]
(OUT / "furniture.json").write_text(json.dumps(furniture, indent=2))


def in_box(points, low, high):
    return np.all((points >= low) & (points <= high), axis=1)


def bar_mask(points):
    return in_box(points, (-528,615,-0.05), (-292,655,65))


MOVE_BOXES = [
    ((-330,430,-0.05),(-270,530,65),(0,120,0)),
    ((-500,430,-0.05),(-440,530,65),(0,120,0)),
    ((-510,300,-0.05),(-410,360,65),(80,-88,0)),
    ((-418,392,-0.05),(-362,448,32),(10,-120,0)),
    ((-418,552,-0.05),(-362,608,32),(-130,85,0)),
    ((-160,298,-0.05),(-120,402,65),(0,186,0)),
    ((130,298,-0.05),(180,402,65),(0,72,0)),
    ((130,428,-0.05),(180,532,65),(0,80,0)),
    ((-564,-524,127.9),(-526,-376,172),(0,80,0)),
    ((-354,55,127.9),(-320.1,145,155),(32,0,0)),
    ((-354,-195,127.9),(-320.1,-105,155),(32,0,0)),
]


def pool_y(values):
    return np.where(values>113,values-26.2,np.where(values>0,values*(86.8/113),values))


def warp(points, force_z=None, foliage=False, pool=False):
    original = np.asarray(points, dtype=float).reshape((-1, 3))
    result = original.copy()
    if foliage:
        plants = in_box(original,(-370,20,20),(-300,180,200)) | in_box(original,(-370,-220,20),(-300,-80,200))
        result[plants,0] += 32
        return result
    furniture_mask = bar_mask(original)
    for low,high,shift in MOVE_BOXES:
        furniture_mask |= in_box(original,low,high)
    for p in portals:
        centre = vector(p["centre"])
        along = vector(p["along"])
        normal = vector(p["normal"])
        offset = original - centre
        u = offset @ along
        normal_distance = np.abs(offset @ normal)
        height = offset[:, 2] if force_z is None else np.full(len(original), force_z-centre[2])
        half = p["oldWidth"] / 2
        delta = (p["newWidth"] - p["oldWidth"]) / 2
        shift = float((vector(p["newCentre"]) - centre) @ along)
        influence = half + delta + abs(shift) + 28
        lo, hi = -influence, influence
        edge_band = 4
        if p["name"] == "Reception glazed door":
            hi = 50  # Preserve the adjacent room corner.
        if p["name"] == "Gallery balcony glazed door":
            lo, hi, edge_band = -50, 50, 1
        source = np.array([lo, -half-edge_band, -half+edge_band, half-edge_band, half+edge_band, hi])
        target = np.array([lo, -half-edge_band+shift-delta, -half+edge_band+shift-delta,
                           half-edge_band+shift+delta, half+edge_band+shift+delta, hi])
        assert np.all(np.diff(target) > 0), p["name"]
        mask = (normal_distance <= 32.5) & (height >= -0.05) & (height <= 112.05)
        mask &= ~in_box(original,(-16,208,-0.1),(52,258,80))
        mask &= ~furniture_mask
        displacement = np.interp(u, source, target-source, left=0, right=0)
        result += (displacement * mask)[:, None] * along
    for low, high, shift in MOVE_BOXES:
        result += in_box(original, low, high)[:,None] * np.array(shift)
    bar = bar_mask(original)
    result[bar,0] = -225 - (original[bar,1] - 635)
    result[bar,1] = 600 + (original[bar,0] + 410) * 190 / 220
    if pool:
        result[:,1] = pool_y(result[:,1])
    return result


guards = {}
meshes = {}
models = {}


def guard(path):
    data = path.read_bytes()
    relative = path.relative_to(ROOT).as_posix()
    guards[relative] = hashlib.sha256(data).hexdigest()
    return data


def split_portal_faces(lines, world):
    """Add storey-plane vertices before deforming tall, shared wall triangles."""
    uv = [np.array([float(x) for x in line.split()[1:3]]) for line in lines if line.startswith("vt ")]
    normals = [np.array([float(x) for x in line.split()[1:4]]) for line in lines if line.startswith("vn ")]
    if not uv or not normals:
        return lines, world
    vertices_added,uv_added,normals_added = [],[],[]
    faces = []
    replaced = False
    def clipped(rows, height, above):
        result = []
        for a,b in zip(rows,rows[1:]+rows[:1]):
            inside_a = a[0][2]>=height if above else a[0][2]<=height
            inside_b = b[0][2]>=height if above else b[0][2]<=height
            if inside_a:
                result.append(a)
            if inside_a != inside_b:
                t=(height-a[0][2])/(b[0][2]-a[0][2])
                result.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
        return result
    for line in lines:
        if not line.startswith("f "):
            if line.startswith(("g ","s ","usemtl ")):
                faces.append(line)
            continue
        tokens = [token.split("/") for token in line.split()[1:]]
        points = world[[int(token[0])-1 for token in tokens]]
        cuts = [z for z in (0,112,128,240) if points[:,2].min()+.00001<z<points[:,2].max()-.00001]
        eligible = False
        if cuts:
            for p in portals:
                offset=points-vector(p["centre"])
                n=offset@vector(p["normal"])
                u=offset@vector(p["along"])
                reach=p["oldWidth"]/2+(p["newWidth"]-p["oldWidth"])/2+abs(float((vector(p["newCentre"])-vector(p["centre"]))@vector(p["along"])))+28
                if n.min()<=32.5 and n.max()>=-32.5 and u.min()<=reach and u.max()>=-reach:
                    eligible=True
                    break
        if not eligible or any(len(token)<3 or not token[1] or not token[2] for token in tokens):
            faces.append(line)
            continue
        rows=[(point,uv[int(token[1])-1],normals[int(token[2])-1]) for point,token in zip(points,tokens)]
        polygons=[rows]
        for z in cuts:
            next_polygons=[]
            for polygon in polygons:
                if min(row[0][2] for row in polygon)+.00001<z<max(row[0][2] for row in polygon)-.00001:
                    next_polygons.extend([clipped(polygon,z,False),clipped(polygon,z,True)])
                else:
                    next_polygons.append(polygon)
            polygons=next_polygons
        for polygon in polygons:
            for i in range(1,len(polygon)-1):
                triangle=[polygon[0],polygon[i],polygon[i+1]]
                if np.linalg.norm(np.cross(triangle[1][0]-triangle[0][0],triangle[2][0]-triangle[0][0]))<.000001:
                    continue
                refs=[]
                for point,coords,normal in triangle:
                    vertices_added.append(point)
                    uv_added.append(coords)
                    normal=normal/max(np.linalg.norm(normal),1e-12)
                    normals_added.append(normal)
                    refs.append(f"{len(world)+len(vertices_added)}/{len(uv)+len(uv_added)}/{len(normals)+len(normals_added)}")
                faces.append("f "+" ".join(refs)+"\n")
        replaced=True
    if not replaced:
        return lines,world
    header=[line for line in lines if line.startswith(("#","mtllib ","o "))]
    attributes=[line for line in lines if line.startswith("v ")]
    attributes += ["v "+" ".join(f"{x:.8f}" for x in point[[1,2,0]])+"\n" for point in vertices_added]
    attributes += [line for line in lines if line.startswith("vt ")]
    attributes += ["vt "+" ".join(f"{x:.8f}" for x in coords)+"\n" for coords in uv_added]
    attributes += [line for line in lines if line.startswith("vn ")]
    attributes += ["vn "+" ".join(f"{x:.8f}" for x in normal)+"\n" for normal in normals_added]
    return header+attributes+faces,np.concatenate([world,np.array(vertices_added)])


def mesh_variant(relative):
    if relative in meshes:
        return meshes[relative]
    source = ROOT / "Assets" / relative
    lines = guard(source).decode("utf-8-sig").splitlines(keepends=True)
    indices = [i for i, line in enumerate(lines) if line.startswith("v ")]
    obj = np.array([[float(x) for x in lines[i].split()[1:4]] for i in indices])
    # The project's OBJ convention is (world Y, world Z, world X).
    world = obj[:, [2, 0, 1]]
    is_foliage = relative in foliage_meshes or "foliage" in relative
    if not is_foliage:
        lines,world=split_portal_faces(lines,world)
        indices=[i for i,line in enumerate(lines) if line.startswith("v ")]
    changed = warp(world,foliage=is_foliage)
    rail_vertices = np.zeros(len(world),dtype=bool)
    pool_vertices = np.zeros(len(world),dtype=bool)
    pool_faces = set()
    material = ""
    for line_index,line in enumerate(lines):
        if line.startswith("usemtl "):
            material = line.split()[1]
        elif line.startswith("f "):
            face = [int(token.split("/")[0])-1 for token in line.split()[1:]]
            if material == "vr_steel" and in_box(world[face],(-326,-762,127.9),(-314,202,205)).all():
                rail_vertices[face] = True
            if ((material.startswith("vr_pool") and "rock" not in material) or material=="vr_led") and in_box(world[face],(-167,-127,-0.1),(67,127,19)).all():
                pool_vertices[face] = True
                pool_faces.add(line_index)
    changed[rail_vertices,0] += 32
    changed[pool_vertices,1] = pool_y(changed[pool_vertices,1])
    if "ground" in relative:
        paving = (np.abs(world[:,1]-125)<.01) & (world[:,0]>=-200.1) & (world[:,0]<=200.1) & (np.abs(world[:,2])<.1)
        changed[paving,1] -= 26.2
    mask = np.max(np.abs(changed - world), axis=1) > 0.00001
    count = int(mask.sum())
    if not count:
        meshes[relative] = (relative, 0)
        return meshes[relative]
    out = changed[:, [1, 2, 0]]
    for index, point, moved in zip(indices, out, mask):
        if moved:
            lines[index] = "v " + " ".join(f"{value:.6f}" for value in point) + "\n"
    # Rotated counter faces need their own transformed normals. Shared wall
    # normals retain their original indices and directions.
    normals = [np.array([float(x) for x in line.split()[1:4]]) for line in lines if line.startswith("vn ")]
    added_normals = []
    normal_indices = {}
    for index, line in enumerate(lines):
        if not line.startswith("f "):
            continue
        tokens = [token.split("/") for token in line.split()[1:]]
        points = world[[int(token[0])-1 for token in tokens]]
        is_bar = bar_mask(points).all()
        pool_scale = 86.8/113 if index in pool_faces and 0<points[:,1].mean()<=113 else 1
        if not is_bar and pool_scale==1:
            continue
        for token in tokens:
            if len(token)<3 or not token[2]:
                continue
            old_index = int(token[2])
            key = (old_index,is_bar,pool_scale)
            if key not in normal_indices:
                normal = normals[old_index-1][[2,0,1]]
                if is_bar:
                    normal = np.array([-normal[1],normal[0]*220/190,normal[2]])
                else:
                    normal[1] /= pool_scale
                normal /= np.linalg.norm(normal)
                normal_indices[key] = len(normals)+len(added_normals)+1
                added_normals.append("vn " + " ".join(f"{x:.8f}" for x in normal[[1,2,0]]) + "\n")
            token[2] = str(normal_indices[key])
        lines[index] = "f " + " ".join("/".join(token) for token in tokens) + "\n"
    if added_normals:
        header = [line for line in lines if line.startswith(("#","mtllib ","o "))]
        attributes = [line for line in lines if line.startswith("v ")]
        attributes += [line for line in lines if line.startswith("vt ")]
        attributes += [line for line in lines if line.startswith("vn ")] + added_normals
        faces = [line for line in lines if line.startswith(("g ","s ","usemtl ","f "))]
        lines = header + attributes + faces
    ident = hashlib.sha256(relative.encode()).hexdigest()[:12]
    name = f"mesh-{ident}"
    text = "".join(lines)
    materials = re.findall(r"^usemtl (.+)$", text, re.M)
    mtl = re.search(r"^mtllib (.+)$", text, re.M)
    if mtl:
        mtl_source = source.parent / mtl.group(1).strip()
        mtl_text = guard(mtl_source).decode("utf-8-sig") if mtl_source.exists() else "\n".join("newmtl " + m for m in sorted(set(materials)))
        (STAGE / (name + ".mtl")).write_text(mtl_text)
        text = text.replace(mtl.group(), "mtllib " + name + ".mtl", 1)
    (STAGE / (name + ".obj")).write_text(text)
    meshes[relative] = (RESOURCE + "/" + name + ".obj", count)
    return meshes[relative]


def vector_field(node, field):
    match = re.search(rf"{field} = \[([^\]]+)\]", node)
    return np.array([float(x) for x in match.group(1).split(",")])


def replace_vector(node, field, value):
    return re.sub(rf"({field} = )\[[^\]]+\]", lambda m: m.group(1) + "[ " + ", ".join(f"{x:.6f}" for x in value) + " ]", node, count=1)


def box_variant(match):
    node = match.group()
    centre = vector_field(node, "origin")
    angles = vector_field(node, "angles")
    size = vector_field(node, "dimensions")
    pitch, yaw, roll = np.radians(angles)
    cp, sp, cy, sy, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw), math.cos(roll), math.sin(roll)
    rotation = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    signs = np.array(list(itertools.product((-1, 1), repeat=3)))
    all_corners = (signs*size/2)@rotation.T+centre
    pool_box = in_box(all_corners,(-167,-127,-0.1),(67,127,19)).all()
    # A jamb can share a 140/272-inch-tall collision box with the upper wall.
    # Split at storey boundaries so the widened lower opening has vertical sides.
    bottom, top = centre[2]-size[2]/2, centre[2]+size[2]/2
    cuts = sorted(set([bottom,top]+[z for z in (0,112,128,240) if bottom<z<top])) if abs(pitch)+abs(roll)<0.00001 else [bottom,top]
    pieces = []
    moved = False
    for start,end in zip(cuts,cuts[1:]):
        slice_centre = centre.copy()
        slice_size = size.copy()
        slice_centre[2] = (start+end)/2
        slice_size[2] = end-start
        world = (signs*slice_size/2) @ rotation.T + slice_centre
        changed = warp(world,force_z=(start+end)/2,pool=pool_box)
        moved |= np.max(np.abs(changed-world))>0.00001
        local = (changed-slice_centre) @ rotation
        low,high = local.min(axis=0),local.max(axis=0)
        new_centre = slice_centre+rotation@((low+high)/2)
        assert np.all(high-low>0), ("Collapsed collider", centre.tolist(),size.tolist())
        piece = replace_vector(node,"origin",new_centre)
        pieces.append(replace_vector(piece,"dimensions",high-low))
    return "\n".join(pieces) if moved else node


def model_variant(relative):
    if not relative:
        return None
    if relative in models:
        return models[relative]
    source = ROOT / "Assets" / relative
    original = guard(source).decode("utf-8-sig")
    text = original
    count = 0
    for obj in set(re.findall(r'filename = "([^"]+\.obj)"', original)):
        replacement, moved = mesh_variant(obj)
        if moved:
            text = text.replace('filename = "' + obj + '"', 'filename = "' + replacement + '"')
            count += moved
    text = re.sub(r'\{\s*_class = "PhysicsShapeBox".*?\n\s*\},', box_variant, text, flags=re.S)
    if text == original:
        models[relative] = relative
        return relative
    ident = hashlib.sha256(relative.encode()).hexdigest()[:12]
    target = RESOURCE + "/model-" + ident + ".vmdl"
    (STAGE / Path(target).name).write_text(text)
    models[relative] = target
    print(source.name, "->", Path(target).name, count, "vertices")
    return target


bindings = []
for item in audit["models"]:
    if item["position"] != "0,0,0" or item["rotation"] != "0,0,0,1" or item["scale"] != "1,1,1":
        continue
    if item["Name"] in ("Sea", "Backdrop", "Backdrop Props"):
        continue
    new_render = model_variant(item["render"])
    new_collision = model_variant(item["collision"])
    if new_render != item["render"] or new_collision != item["collision"]:
        bindings.append(dict(item, newRender=new_render, newCollision=new_collision))

(OUT / "bindings.json").write_text(json.dumps(bindings, indent=2))
(OUT / "source-guards.json").write_text(json.dumps(guards, indent=2))
(OUT / "mesh-changes.json").write_text(json.dumps(meshes, indent=2))
assert len(portals) == 15
assert bindings
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import veridant_map as V
extension = K.Model()
extension.uv_source_name = "veridant_buildings"
extension.box((-200,-320,112),(760,-288,128),{"default":"vr_stone","+z":"vr_paving","-z":"vr_ceiling"},"default")
V.configure(extension)
K.write_model(STAGE,RESOURCE,"balcony_extension",extension)
print(json.dumps({"portals": len(portals), "objects": len(bindings), "meshVariants": sum(count > 0 for _, count in meshes.values())}))
