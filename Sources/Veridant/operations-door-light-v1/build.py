"""Reuse the approved reception fixture around the operations doorway light."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import veridant_map as V
import veridant_reception_light as Light

OUT = ROOT / "output/veridant/operations-door-light-v1"
RESOURCE = "models/props/veridant/operations_door_light_v1"
destination = OUT / "stage/Assets" / RESOURCE
destination.mkdir(parents=True, exist_ok=True)
source = K.Model()
Light.build_into(source)
model = K.Model()
origin = np.array((170, 200, 108))
reflection = np.array((1, -1, 1))
for material, polygons in source.polygons.items():
    for points, normal in polygons:
        model.polygon(material, [(p - origin) * reflection for p in points[::-1]],
                      normal=normal * reflection)
V.configure(model)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points, normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination, RESOURCE, "fixture", model)
print(f"Fixture triangles {model.triangle_count()}")
