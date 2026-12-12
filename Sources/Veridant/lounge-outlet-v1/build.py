"""Double switched outlet with recessed pin apertures and a bevelled faceplate."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / "output/veridant/lounge-outlet-v1"
RESOURCE = "models/props/veridant/lounge_outlet_v1"
MATERIAL = "materials/veridant/lounge-outlet-v1"
stage = OUT / "stage/Assets"
destination = stage / RESOURCE
destination.mkdir(parents=True, exist_ok=True)
materials = stage / MATERIAL
materials.mkdir(parents=True, exist_ok=True)
(materials / "plastic.vmat").write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
    '    F_SPECULAR "1"\n    TextureColor "[0.71 0.70 0.65 0]"\n'
    '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
    '    TextureRoughness "[0.48 0.48 0.48 0]"\n    g_flMetalness "0"\n}\n')
model = K.Model()
model.material_overrides.update({
    "plastic": MATERIAL + "/plastic.vmat",
    "dark": "materials/veridant/sliding-entrance-detail-v2/seal.vmat",
    "steel": "materials/veridant/backbar-v2/steel.vmat",
})
model.tile_overrides.update({key: 12 for key in model.material_overrides})


def plan(point):
    x, y, z = point
    return np.array((-y, x, z))


def box(centre, size, paint, bevel):
    dx, dy, dz = size
    P.bevel_box(model, plan(centre), np.eye(3), (dy, dx, dz), paint, bevel=bevel)


box((.06,0,0), (.1,5.75,3.4), "plastic", .045)
holes = []
for centre in (-1.35,1.35):
    holes.append((centre-.1,centre+.1,-.05,.4))
    for offset in (-.52,.52):
        holes.append((centre+offset-.19,centre+offset+.19,-.76,-.54))
    holes.append((centre+.48,centre+.96,.63,1.28))

ys = sorted({-2.78,2.78,*[v for h in holes for v in h[:2]]})
zs = sorted({-1.6,1.6,*[v for h in holes for v in h[2:]]})
for y0,y1 in zip(ys,ys[1:]):
    for z0,z1 in zip(zs,zs[1:]):
        y,z=(y0+y1)/2,(z0+z1)/2
        if any(a<y<b and c<z<d for a,b,c,d in holes):
            continue
        model.polygon("plastic", [plan(p) for p in ((.19,y0,z0),(.19,y1,z0),
                       (.19,y1,z1),(.19,y0,z1))], normal=plan((1,0,0)))
for y0,y1,z0,z1 in holes:
    box((.119,(y0+y1)/2,(z0+z1)/2),(.012,y1-y0,z1-z0),"dark",.003)
    for y in (y0,y1):
        box((.15,y,(z0+z1)/2),(.08,.025,z1-z0),"plastic",.005)
    for z in (z0,z1):
        box((.15,(y0+y1)/2,z),(.08,y1-y0,.025),"plastic",.005)
for centre in (-1.35,1.35):
    box((.185,centre+.72,.955),(.06,.37,.54),"plastic",.025)
for y in (-2.55,2.55):
    P.rod(model,plan((.19,y,0)),plan((.22,y,0)),.095,"steel",12,True)
    box((.224,y,0),(.008,.11,.016),"dark",.002)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points, normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination,RESOURCE,"outlet",model)
print(f"Outlet triangles {model.triangle_count()}")
