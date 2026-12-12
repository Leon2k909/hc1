"""Flush bolted inspection covers on the operations glass-balustrade base shoe."""
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import riverdale_parts as P

OUT=ROOT/"output/veridant/stair-shoe-fixings-v1"
RESOURCE="models/props/veridant/stair_shoe_fixings_v1"
destination=OUT/"stage/Assets"/RESOURCE
destination.mkdir(parents=True,exist_ok=True)
model=K.Model()
model.material_overrides.update({
    "cover":"materials/veridant/sliding-entrance-detail-v2/anthracite.vmat",
    "bolt":"materials/veridant/backbar-v2/steel.vmat",
    "slot":"materials/veridant/sliding-entrance-detail-v2/seal.vmat",
})
model.tile_overrides.update({key:12 for key in model.material_overrides})


def plan(point):
    x,y,z=point
    return np.array((-y,x,z))


along=P.unit(plan((0,-187,121)))
outward=plan((1,0,0))
across=P.unit(np.cross(outward,along))
axes=np.array([outward,along,across])
for fraction in (.125,.375,.625,.875):
    centre=plan((-620.31,-420-187*fraction,9+121*fraction))
    P.bevel_box(model,centre,axes,(.14,5,1.9),"cover",bevel=.035)
    for offset in (-1.7,1.7):
        point=centre+along*offset
        P.rod(model,point+outward*.075,point+outward*.13,.14,"bolt",12,True)
        P.bevel_box(model,point+outward*.135,axes,(.01,.15,.025),"slot",bevel=.003)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points,normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination,RESOURCE,"covers",model)
print(f"Channel fixing triangles {model.triangle_count()}")
