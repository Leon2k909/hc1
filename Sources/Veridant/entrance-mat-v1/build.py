"""Build a low-profile aluminium and rubber entrance scraper mat."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / "output/veridant/entrance-mat-v1"
RESOURCE = "models/props/veridant/entrance_mat_v1"
DEST = OUT / "stage/Assets" / RESOURCE
DEST.mkdir(parents=True, exist_ok=True)
model = K.Model()
model.material_overrides.update({
    "rubber": "materials/veridant/sliding-entrance-detail-v2/seal.vmat",
    "metal": "materials/veridant/backbar-v2/steel.vmat",
})
model.tile_overrides.update({"rubber": 12, "metal": 12})


def box(centre, size, material, bevel):
    x, y, z = centre
    dx, dy, dz = size
    P.bevel_box(model, (-y, x, z), np.eye(3), (dy, dx, dz),
                material, bevel=bevel)


box((0, 0, .10), (40, 108, .20), "rubber", .06)
for y in (-53.6, 53.6):
    box((0, y, .16), (40, .8, .32), "metal", .12)
for x in (-19.6, 19.6):
    box((x, 0, .16), (.8, 106.4, .32), "metal", .12)

for index in range(19):
    x = -18 + index * 2
    box((x, 0, .24), (1.85, 106.2, .28), "rubber", .06)
    for offset in (-.56, 0, .56):
        box((x + offset, 0, .39), (.22, 106, .12), "rubber", .04)
    if index < 18:
        box((x + 1, 0, .25), (.12, 106.2, .22), "metal", .025)

assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points, normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(DEST, RESOURCE, "mat", model)
print(f"Mat triangles {model.triangle_count()}")
