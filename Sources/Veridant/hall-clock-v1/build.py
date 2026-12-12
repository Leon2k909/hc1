"""Fourteen-inch minimalist wall clock using the hall's existing finishes."""
from pathlib import Path
import math
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

RESOURCE = "models/props/shared/veridant_hall_clock_v1"
STAGE = ROOT / "output/veridant/hall-clock-v1/stage"


def build():
    model = K.Model()
    P.lathe(model, (0,0), [(0,0),(6.7,0),(7,.15),(7,.65),(6.85,.8),
            (6.5,.8),(6.4,.65)], "brass", sides=64)
    P.lathe(model, (0,0), [(0,.64),(6.4,.64),(6.4,.68),(0,.68)], "white", sides=64)
    for index in range(60):
        a = index * math.tau / 60
        radius = 5.65 if index % 5 == 0 else 6.05
        direction = np.array((math.sin(a), math.cos(a), 0))
        P.rod(model, direction*radius+(0,0,.72), direction*6.25+(0,0,.72),
              .065 if index % 5 == 0 else .025, "black", sides=6, caps=True)
    # Static display at 10:10, visible as a decorative prop.
    for angle, length, width, height in ((-55,3.5,.105,.8),(60,4.9,.075,.85)):
        a = math.radians(angle)
        P.rod(model, (0,0,height), (math.sin(a)*length,math.cos(a)*length,height),
              width, "black", sides=8, caps=True)
    P.lathe(model, (0,0), [(0,.84),(.2,.84),(.2,.94),(0,.94)], "brass", sides=24)
    model.material_overrides.update({
        "brass":"materials/veridant/vr_brass.vmat",
        "white":"materials/veridant/vr_white.vmat",
        "black":"materials/veridant/vr_black.vmat",
    })
    model.tile_overrides.update({name:32 for name in model.polygons})
    K.write_model(STAGE/RESOURCE, RESOURCE, "clock", model)


if __name__ == "__main__":
    build()
