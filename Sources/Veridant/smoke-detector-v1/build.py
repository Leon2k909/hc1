"""A ceiling-mounted detector with open vents, ribs, test button and indicator."""
from pathlib import Path
import math
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

RESOURCE = "models/props/shared/veridant_smoke_detector_v1"
STAGE = ROOT / "output/veridant/smoke-detectors/stage"


def build():
    model = K.Model()
    P.lathe(model, (0,0), [(2.55,-.28),(2.8,-.2),(2.8,-.08),(2.65,-.03)], "white", sides=36, cap="white")
    profile = [(0,-1.6),(1.8,-1.6),(2.4,-1.4),(2.55,-1.1),(2.6,-.55),(2.6,-.35),(2.5,-.25)]
    P.lathe(model, (0,0), profile, ["white","white","white",None,"white","white"], sides=36, cap="white")
    P.lathe(model, (0,0), [(2.4,-1.15),(2.4,-.5)], "dark", sides=36)
    for angle in np.linspace(0, math.tau, 20, endpoint=False):
        direction = np.array((math.cos(angle),math.sin(angle),0))
        P.rod(model, direction*2.55+(0,0,-1.1), direction*2.6+(0,0,-.55), .085, "white", sides=8, caps=True)
    P.lathe(model, (0,0), [(0,-1.69),(.52,-1.69),(.58,-1.61)], "white", sides=24, cap="white")
    P.lathe(model, (1.15,0), [(0,-1.66),(.075,-1.66),(.075,-1.60)], "indicator", sides=12, cap="indicator")
    model.material_overrides.update({"white":"materials/veridant/vr_white.vmat",
                                     "dark":"materials/veridant/vr_black.vmat",
                                     "indicator":"materials/props/extinguisher-v2/red.vmat"})
    model.tile_overrides.update({name:32 for name in model.polygons})
    K.write_model(STAGE/RESOURCE,RESOURCE,"detector",model)
    print(STAGE/RESOURCE/"detector.vmdl")


if __name__ == "__main__":
    build()
