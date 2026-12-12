"""Thin aluminium-framed anti-slip inserts for the existing operations stair."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / "output/veridant/operations-stair-inserts-v1"
RESOURCE = "models/props/veridant/operations_stair_inserts_v1"
destination = OUT / "stage/Assets" / RESOURCE
destination.mkdir(parents=True, exist_ok=True)
model = K.Model()
model.material_overrides.update({
    "insert": "materials/veridant/sliding-entrance-detail-v2/seal.vmat",
    "rim": "materials/veridant/backbar-v2/steel.vmat",
})
model.tile_overrides.update({"insert": 12, "rim": 12})


def box(centre, size, material, bevel):
    x, y, z = centre
    dx, dy, dz = size
    P.bevel_box(model, (-y, x, z), np.eye(3), (dy, dx, dz),
                material, bevel=bevel)


for index in range(17):
    front = -11 * index
    top = 128 * (index + 1) / 17
    box((0, front - .65, top + .024), (55, 2, .048), "rim", .018)
    box((0, front - .65, top + .052), (54.8, 1.8, .028), "insert", .012)

assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points, normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination, RESOURCE, "inserts", model)
print(f"Insert triangles {model.triangle_count()}")
