"""Compact wall-mounted exit markers using the existing running-person artwork."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

RESOURCE = "models/props/shared/veridant_exit_marker_v1"
MATERIALS = "materials/veridant/exit-markers-v1"
STAGE = ROOT / "output/veridant/exit-markers-v1/stage"


def build():
    material_dir = STAGE / MATERIALS
    material_dir.mkdir(parents=True, exist_ok=True)
    original = (ROOT / "Assets/materials/cerroblanco/fitout/cb_exit.vmat").read_text()
    icon = original.replace('g_flSelfIllumBrightness "2.2"', 'g_flSelfIllumBrightness "1.1"')
    white = icon.replace('materials/cerroblanco/fitout/exit_color.png', 'materials/default/default_ao.tga')
    green = white.replace('g_vColorTint "[1 1 1 1]"', 'g_vColorTint "[0 0.517647 0.282353 1]"')
    for name, text in (("icon", icon), ("white", white), ("green", green)):
        (material_dir / f"{name}.vmat").write_text(text)

    model = K.Model()
    P.bevel_box(model, (0,.6,0), tuple(np.eye(3)), (18,1.2,8), "housing", bevel=.12)
    front = (0,1,0)
    P.card(model, "green", [(8.7,1.23,-3.7),(-8.7,1.23,-3.7),(-8.7,1.23,3.7),(8.7,1.23,3.7)], front)
    left, right = 7.375, 1.825
    P.card(model, "icon", [(left,1.235,-3.7),(right,1.235,-3.7),(right,1.235,3.7),(left,1.235,3.7)], front,
           uv=[(0,0),(.375,0),(.375,1),(0,1)])
    # Down arrow indicates the doorway directly below the marker.
    P.card(model, "white", [(-3.35,1.24,-.25),(-4.65,1.24,-.25),(-4.65,1.24,2),(-3.35,1.24,2)], front)
    P.card(model, "white", [(-2.1,1.24,-.25),(-4,1.24,-2.2),(-5.9,1.24,-.25)], front)
    model.material_overrides.update({"housing":"materials/veridant/vr_white.vmat",
                                     **{name:f"{MATERIALS}/{name}.vmat" for name in ("icon","white","green")}})
    model.tile_overrides.update({name:32 for name in model.polygons})
    K.write_model(STAGE / RESOURCE, RESOURCE, "marker", model)
    print(STAGE / RESOURCE / "marker.vmdl")


if __name__ == "__main__":
    build()
