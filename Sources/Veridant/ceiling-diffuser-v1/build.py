"""A 24-inch four-way ceiling diffuser using existing resort materials."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

RESOURCE = "models/props/shared/veridant_ceiling_diffuser_v1"
STAGE = ROOT / "output/veridant/ceiling-diffusers/stage"


def build():
    model = K.Model()
    axes = tuple(np.eye(3))
    for side in (-1, 1):
        P.bevel_box(model, (side*11.5,0,-.3), axes, (1,24,.5), "white", bevel=.08)
        P.bevel_box(model, (0,side*11.5,-.3), axes, (22,1,.5), "white", bevel=.08)
    P.card(model, "dark", [(-11,-11,-.08),(-11,11,-.08),(11,11,-.08),(11,-11,-.08)], (0,0,-1))
    for outer, inner, high, low in ((10.5,9,-.25,-.7),(7.9,6.4,-.65,-1.0),(5.3,3.8,-.95,-1.3)):
        outside = [(-outer,-outer,high),(outer,-outer,high),(outer,outer,high),(-outer,outer,high)]
        inside = [(-inner,-inner,low),(inner,-inner,low),(inner,inner,low),(-inner,inner,low)]
        for index in range(4):
            following = (index+1)%4
            P.card(model, "white", [outside[index],outside[following],inside[following],inside[index]], (0,0,-1))
    P.bevel_box(model, (0,0,-1.3), axes, (6,6,.16), "white", bevel=.06)
    for e in (-2.3,2.3):
        P.box(model,e-.15,e+.15,-.15,.15,-1.2,-.08,"dark")
    model.material_overrides.update({"white":"materials/veridant/vr_white.vmat","dark":"materials/veridant/vr_black.vmat"})
    model.tile_overrides.update({"white":32,"dark":32})
    K.write_model(STAGE/RESOURCE,RESOURCE,"diffuser",model)
    print(STAGE/RESOURCE/"diffuser.vmdl")


if __name__ == "__main__":
    build()
