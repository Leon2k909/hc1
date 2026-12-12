"""Recessed pendent sprinkler with a trim ring, frame, bulb and slotted deflector."""
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import riverdale_parts as P

OUT=ROOT/"output/veridant/ceiling-sprinkler-v1"
RESOURCE="models/props/veridant/ceiling_sprinkler_v1"
MATERIAL="materials/veridant/ceiling-sprinkler-v1"
stage=OUT/"stage/Assets"
destination=stage/RESOURCE
destination.mkdir(parents=True,exist_ok=True)
materials=stage/MATERIAL
materials.mkdir(parents=True,exist_ok=True)
(materials/"bulb.vmat").write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
    '    F_SPECULAR "1"\n    TextureColor "[0.40 0.012 0.008 0]"\n'
    '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
    '    TextureRoughness "[0.16 0.16 0.16 0]"\n    g_flMetalness "0"\n}\n')
model=K.Model()
model.material_overrides.update({
    "trim":"materials/veridant/lounge-outlet-v1/plastic.vmat",
    "brass":"materials/veridant/backbar-v2/brass.vmat",
    "bulb":MATERIAL+"/bulb.vmat",
    "dark":"materials/veridant/sliding-entrance-detail-v2/seal.vmat",
})
model.tile_overrides.update({name:4 for name in model.material_overrides})
down=(0,0,-1)
P.lathe_axis(model,(0,0,0),down,
    [(.43,.025),(1.10,.025),(1.34,.07),(1.38,.14),
     (1.34,.21),(1.12,.24),(.52,.24),(.43,.15),(.43,.025)],
    "trim",sides=48)
P.lathe_axis(model,(0,0,0),down,
    [(.27,.16),(.31,.22),(.31,.43),(.25,.50),(.15,.61)],
    "brass",sides=24,cap="brass")
P.lathe_axis(model,(0,0,0),down,
    [(.04,.61),(.065,.69),(.07,.79),(.06,1.05),(.035,1.14)],
    "bulb",sides=16,cap="bulb")
for side in (-1,1):
    points=[(.26*side,0,-.39),(.36*side,0,-.57),
            (.35*side,0,-1.02),(.14*side,0,-1.26)]
    for a,b in zip(points,points[1:]):
        P.rod(model,a,b,.047,"brass",10,True)
P.rod(model,(0,0,-1.12),(0,0,-1.39),.075,"brass",12,True)
P.lathe_axis(model,(0,0,0),down,
    [(.10,1.29),(.36,1.34),(.48,1.37),(.48,1.41),(.10,1.38)],
    "brass",sides=32)
# Separated fingers form real radial slots in the deflector.
for index in range(12):
    a0=2*np.pi*index/12+.035
    a1=2*np.pi*(index+1)/12-.035
    points=[(.36*np.cos(a0),.36*np.sin(a0),-1.36),
            (.63*np.cos(a0),.63*np.sin(a0),-1.45),
            (.63*np.cos(a1),.63*np.sin(a1),-1.45),
            (.36*np.cos(a1),.36*np.sin(a1),-1.36)]
    model.polygon("brass",points,both_sides=True)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points,normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination,RESOURCE,"sprinkler",model)
print(f"Sprinkler triangles {model.triangle_count()}")
