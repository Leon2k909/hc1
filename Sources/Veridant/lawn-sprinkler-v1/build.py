"""Pop-up irrigation body and rotating nozzle, with a physical open brass outlet."""
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import riverdale_parts as P

OUT=ROOT/"output/veridant/lawn-sprinkler-v1"
RESOURCE="models/props/veridant/lawn_sprinkler_v1"
destination=OUT/"stage/Assets"/RESOURCE
destination.mkdir(parents=True,exist_ok=True)


def plan(point):
    x,y,z=point
    return np.array((-y,x,z))


def prepare(model):
    model.material_overrides.update({
        "black":"materials/veridant/sliding-entrance-detail-v2/anthracite.vmat",
        "rubber":"materials/veridant/sliding-entrance-detail-v2/seal.vmat",
        "brass":"materials/veridant/backbar-v2/brass.vmat",
    })
    model.tile_overrides.update({name:8 for name in model.material_overrides})
    assert not model.boxes and not model.hulls
    return model


body=prepare(K.Model())
P.lathe_axis(body,(0,0,0),(0,0,1),
    [(0,.015),(1.15,.015),(1.37,.06),(1.43,.16),(1.40,.27),
     (1.18,.34),(.59,.34),(.48,.46),(.44,3.15),(.38,3.25)],
    "black",sides=32,cap="black")
P.torus(body,(0,0,.31),(0,0,1),1.10,.035,"rubber",seg=32,sides=6)
K.write_model(destination,RESOURCE,"body",body)

rotor=prepare(K.Model())
P.lathe_axis(rotor,(0,0,0),(0,0,1),
    [(.38,2.92),(.61,3.02),(.73,3.14),(.73,3.49),
     (.66,3.64),(.49,3.70),(0,3.70)],
    "black",sides=32)
axis=plan((.90,0,.45))
P.lathe_axis(rotor,plan((.45,0,3.42)),axis,
    [(.18,0),(.18,.08),(.13,.16),(.13,.64),(.16,.67),
     (.16,.70),(.08,.70),(.08,.06),(.18,0)],"brass",sides=20)
P.bevel_box(rotor,(0,0,3.706),np.eye(3),(.38,.065,.012),"rubber",bevel=.004)
K.write_model(destination,RESOURCE,"rotor",rotor)
for name,model in (("body",body),("rotor",rotor)):
    for polygons in model.polygons.values():
        for points,normal in polygons:
            assert np.isfinite(points).all() and np.isfinite(normal).all()
    print(name,model.triangle_count())
