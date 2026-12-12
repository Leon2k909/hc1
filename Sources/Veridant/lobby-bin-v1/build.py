"""Compact open-top metal litter bin for the resort waiting area."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / "output/veridant/lobby-bin-v1"
RESOURCE = "models/props/veridant/lobby_bin_v1"
destination = OUT / "stage/Assets" / RESOURCE
destination.mkdir(parents=True, exist_ok=True)
model = K.Model()
model.material_overrides.update({
    "shell": "materials/veridant/backbar-v2/steel.vmat",
    "lid": "materials/veridant/sliding-entrance-detail-v2/anthracite.vmat",
    "liner": "materials/veridant/sliding-entrance-detail-v2/seal.vmat",
})
model.tile_overrides.update({key: 12 for key in model.material_overrides})
P.lathe_axis(model, (0,0,0), (0,0,1),
             [(0,.08),(5.8,.08),(6.05,.3),(6.05,1.1),(5.9,1.25)],
             "liner", sides=48)
P.lathe_axis(model, (0,0,0), (0,0,1),
             [(5.9,1),(6.25,1.3),(6.35,1.7),(6.35,24.1),(6.2,24.35)],
             "shell", sides=48)
P.lathe_axis(model, (0,0,0), (0,0,1),
             [(6.15,24.25),(6.6,24.4),(6.8,24.7),(6.8,25.4),
              (6.55,25.7),(4.35,25.7),(4.1,25.45),(4.1,24.3)],
             "lid", sides=48)
P.lathe_axis(model, (0,0,0), (0,0,1),
             [(4.1,24.3),(4.55,23.9),(4.55,17),(0,17)],
             "liner", sides=48)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points, normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination, RESOURCE, "bin", model)
print(f"Bin triangles {model.triangle_count()}")
