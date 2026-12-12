"""Stone return joining the cafe's final colonnade pier to reception."""
from pathlib import Path
import numpy as np
import map_kit as K
import riverdale_parts as P

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = "models/props/shared/veridant_colonnade_end_closure_v1"
STAGE = ROOT / "output/veridant/colonnade-end-gap-v1/stage"


def build():
    import veridant_map as V
    model = K.Model()
    model.uv_source_name = "veridant_buildings"
    for lo, hi in (((-218,169,0),(-202,216,112)),
                   ((-202,200,0),(-184,216,112)),
                   ((-260,184,0),(-218,200,112))):
        P.box(model, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], "vr_stone")
        model.collision_box(lo, hi, "default")
    V.configure(model)
    assert all(np.isfinite(pts).all() for rows in model.polygons.values() for pts,_ in rows)
    K.write_model(STAGE/RESOURCE, RESOURCE, "closure", model)


def scene_objects(ids):
    key = "cafe/north-colonnade-wall-return"
    model = RESOURCE + "/closure.vmdl"
    return [K.game_object(ids,"Cafe north colonnade stone wall return",key,
        components=[
            K.component(ids,"Sandbox.ModelRenderer",key+"/renderer",Model=model),
            K.component(ids,"Sandbox.ModelCollider",key+"/collider",Model=model,Static=True),
        ])]


if __name__ == "__main__":
    build()
