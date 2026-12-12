"""Countertop service bell, dimensions in inches, using existing finishes."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

RESOURCE = "models/props/shared/veridant_service_bell_v1"
STAGE = ROOT / "output/veridant/reception-bell-v1/stage"


def build():
    model = K.Model()
    P.lathe(model, (0, 0), [(0, 0), (1.65, 0), (1.82, .10),
            (1.82, .24), (1.7, .34), (0, .34)], "black", sides=48)
    P.lathe(model, (0, 0), [(1.48, .35), (1.61, .39), (1.64, .47),
            (1.60, .54), (1.48, .58), (1.42, .86), (1.28, 1.15),
            (1.05, 1.43), (.73, 1.66), (.35, 1.81), (.16, 1.83)],
            "brass", sides=48, cap="brass")
    P.lathe(model, (0, 0), [(.11, 1.81), (.11, 2.12), (.28, 2.15),
            (.34, 2.21), (.34, 2.29), (.27, 2.35), (0, 2.35)],
            "brass", sides=32)
    model.material_overrides.update({
        "black": "materials/veridant/vr_black.vmat",
        "brass": "materials/veridant/vr_brass.vmat",
    })
    model.tile_overrides.update({name: 16 for name in model.polygons})
    K.write_model(STAGE / RESOURCE, RESOURCE, "bell", model)


if __name__ == "__main__":
    build()
