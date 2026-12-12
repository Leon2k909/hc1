"""Two thin guest magazines with printed covers and layered page edges."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P
import veridant_parts as V
import veridant_map as M

RESOURCE = "models/props/shared/veridant_waiting_magazines_v1"
STAGE = ROOT / "output/veridant/waiting-magazines-v1/stage"


def build():
    model = K.Model()
    for index, (e, n, z, cover) in enumerate(((0, 0, 0, "garden"), (1.1, -.6, .26, "sea"))):
        P.box(model, e-4.15, e+4.15, n-5.85, n+5.85, z, z+.025, "vr_dark")
        P.box(model, e-4.10, e+4.10, n-5.8, n+5.8, z+.025, z+.22, "vr_white")
        for height in (.07, .12, .17):
            P.box(model, e-4.105, e+4.105, n-5.805, n+5.805,
                  z+height, z+height+.009, "vr_concrete")
        P.box(model, e-4.15, e+4.15, n-5.85, n+5.85, z+.22, z+.245, "vr_white")
        points = [np.array(p) for p in ((e-3.8,n-5.4,z+.247),
                  (e+3.8,n-5.4,z+.247),(e+3.8,n+3.7,z+.247),(e-3.8,n+3.7,z+.247))]
        model.polygon(cover, points, normal=np.array((0,0,1)),
                      uv=[(0,1),(1,1),(1,0),(0,0)])
        V.letters(model, "logo", (e-2.8,n+4.6,z+.25), (1,0,0), .95,
                  up=np.array((0,1,0)), off=.002)
    M.configure(model)
    model.material_overrides.update({
        "garden":"materials/veridant/gallery-art-garden-v1/garden.vmat",
        "sea":"materials/veridant/gallery-art-sea-v1/sea.vmat",
    })
    K.write_model(STAGE/RESOURCE, RESOURCE, "magazines", model)


if __name__ == "__main__":
    build()
