"""Build a 22-inch staff touchscreen in inches, using existing Veridant materials."""
from pathlib import Path
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as R
import veridant_parts as P
import veridant_map as V

RESOURCE = "models/props/shared/veridant_reception_terminal_v1"
STAGE = ROOT / "output/veridant/reception-terminal-v1/stage"


def build(resource=RESOURCE, stage=STAGE, screen_material=None):
    model = K.Model()
    x, y, z = np.eye(3)
    right = -x
    tilt = math.radians(12)
    up = np.array((0, -math.sin(tilt), math.cos(tilt)))
    front = np.cross(right, up)
    axes = (right, -front, up)
    center = np.array((0, 0, 12.2))

    R.bevel_box(model, (0, 0, .40), (x, y, z), (9.0, 7.0, .65), "vr_dark", bevel=.16)
    for e in (-3.3, 3.3):
        for n in (-2.4, 2.4):
            R.box(model, e-.45, e+.45, n-.45, n+.45, 0, .10, "vr_black")
    R.bevel_box(model, (0, -1.0, 4.5), (x, y, z), (2.2, 1.8, 7.6), "vr_dark", bevel=.24)
    R.cylinder(model, (0, -1), 1.7, 7.9, 8.5, "vr_black", sides=24)
    R.bevel_box(model, center, axes, (22, 1.5, 14), "vr_black", bevel=.18)
    R.bevel_box(model, center+front*.77, axes, (21.1, .10, 13.1), "vr_dark", bevel=.055)

    def screen_rect(at, width, height, paint):
        points = [at-right*width/2-up*height/2, at+right*width/2-up*height/2,
                  at+right*width/2+up*height/2, at-right*width/2+up*height/2]
        R.card(model, paint, points, front)

    screen = center + front*.835
    if screen_material:
        points = [screen-right*10-up*5.95, screen+right*10-up*5.95,
                  screen+right*10+up*5.95, screen-right*10+up*5.95]
        R.card(model, "security_screen", points, front,
               uv=[(0,1),(1,1),(1,0),(0,0)])
    else:
        screen_rect(screen, 20.0, 11.9, "vr_window_dark")
        P.letters(model, "logo", screen+up*2.0, right, 1.8, "light", off=.01, up=up)
        P.letters(model, "reception", screen-up*.1, right, .65, "light", off=.012, up=up)
        screen_rect(screen-up*2.15+front*.015, 9.0, .12, "vr_interior_dark")
        screen_rect(screen-up*2.65+front*.015, 6.3, .08, "vr_interior_dark")

    # Recessed-looking rear ventilation strips and a small cable service loop.
    for e in np.linspace(-6.6, 6.6, 12):
        at = center + right*e - up*3.7 - front*.758
        points = [at-right*.10-up*.6, at+right*.10-up*.6,
                  at+right*.10+up*.6, at-right*.10+up*.6]
        R.card(model, "vr_dark", points, -front)
    P.tube(model, [(0,-1.0,9.0), (0,-1.5,7.5), (0,-1.8,4.0), (0,-1.8,.76)],
           [.10]*4, "vr_black", sides=8, cap=True)
    model.collision_box((-11,-2.5,5.2), (11,2.5,19.3), "plastic")
    model.collision_box((-4.5,-3.5,0), (4.5,3.5,.73), "plastic")
    V.configure(model)
    if screen_material:
        model.material_overrides["security_screen"] = screen_material
    K.write_model(stage / resource, resource, "terminal", model)
    print(stage / resource / "terminal.vmdl")


if __name__ == "__main__":
    build()
