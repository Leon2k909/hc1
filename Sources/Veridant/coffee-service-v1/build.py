"""Glazed ceramic cup and saucer, with a hollow bowl and inset coffee surface."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / "output/veridant/coffee-service-v1"
RESOURCE = "models/props/veridant/coffee_service_v1"
MATERIAL = "materials/veridant/coffee-service-v1"
stage = OUT / "stage/Assets"
destination = stage / RESOURCE
destination.mkdir(parents=True,exist_ok=True)
materials = stage / MATERIAL
materials.mkdir(parents=True,exist_ok=True)
for name,colour,roughness in (
    ("ceramic","[0.66 0.63 0.56 0]",.24),
    ("coffee","[0.022 0.009 0.003 0]",.17),
):
    (materials / (name+".vmat")).write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
        f'    F_SPECULAR "1"\n    TextureColor "{colour}"\n'
        '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
        f'    TextureRoughness "[{roughness} {roughness} {roughness} 0]"\n'
        '    g_flMetalness "0"\n}\n')
model=K.Model()
model.material_overrides.update({name:MATERIAL+"/"+name+".vmat" for name in ("ceramic","coffee")})
model.material_overrides["steel"]="materials/veridant/backbar-v2/steel.vmat"
model.tile_overrides.update({"ceramic":8,"coffee":8,"steel":8})
P.lathe_axis(model,(0,0,0),(0,0,1),
    [(0,.06),(.85,.06),(.94,.015),(1.15,.015),(1.24,.07),
     (2.6,.13),(3.08,.26),(3.15,.32),(3.13,.39),(3.04,.42),
     (2.5,.27),(1.35,.20),(1.18,.22),(0,.22)],"ceramic",sides=64)
P.lathe_axis(model,(0,0,0),(0,0,1),
    [(.85,.22),(.95,.28),(.98,.46),(1.06,.62),(1.25,1.4),
     (1.5,2.6),(1.57,3.15),(1.55,3.28),(1.49,3.32),
     (1.43,3.26),(1.42,3.10),(1.36,2.6),(1.1,1.3),(.89,.65),(0,.65)],
    "ceramic",sides=64)
P.torus(model,(2.0,0,1.8),(0,1,0),.85,.14,"ceramic",seg=48,sides=10)
P.lathe_axis(model,(0,0,0),(0,0,1),[(1.414,3.04),(1.40,3.005),(0,3.005)],
             "coffee",sides=64)

# An elliptical dished bowl, with its underside following the raised saucer rim.
bowl=K.Model()
P.lathe_axis(bowl,(0,0,0),(0,0,1),
    [(0,.32),(.22,.34),(.42,.39),(.50,.46),(.50,.49),
     (.44,.44),(.22,.38),(0,.36)],"steel",sides=48)
stretch=np.array((1.55,.9,1))
for index,(points,normal) in enumerate(bowl.polygons["steel"]):
    smooth=bowl.polygon_normals.get(("steel",index))
    normals=[P.unit(n/stretch) for n in smooth] if smooth is not None else None
    model.polygon("steel",[p*stretch+np.array((-1.7,1.9,0)) for p in points],
                  normal=P.unit(normal/stretch),normals=normals)

# Flattened oval handle, tapered at the neck and softly rounded at the tip.
profiles=[(-1.0,.075,.455),(-.7,.07,.43),(-.3,.09,.42),
          (.4,.12,.43),(1.3,.16,.47),(1.9,.18,.51),(2.2,.12,.54),(2.3,.015,.54)]
angles=np.linspace(0,2*np.pi,16,endpoint=False)
rings=[]
for e,width,height in profiles:
    rings.append([np.array((e,1.9+width*np.cos(a),height+.025*np.sin(a))) for a in angles])
for index in range(len(rings)-1):
    for side in range(16):
        next_side=(side+1)%16
        points=[rings[index][side],rings[index][next_side],
                rings[index+1][next_side],rings[index+1][side]]
        normals=[]
        for ring,angle in ((index,side),(index,next_side),(index+1,next_side),(index+1,side)):
            normals.append(P.unit((0,np.cos(angles[angle])/profiles[ring][1],np.sin(angles[angle])/.025)))
        model.polygon("steel",points,normals=normals)
model.polygon("steel",rings[0][::-1],normal=(-1,0,0))
model.polygon("steel",rings[-1],normal=(1,0,0))
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points,normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination,RESOURCE,"cup_saucer",model)
print(f"Coffee service triangles {model.triangle_count()}")
