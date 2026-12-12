"""Narrow planted border wrapping the east courtyard retaining-wall corner."""
from pathlib import Path
import numpy as np

import map_kit as K
import riverdale_parts as P
import veridant_ivy as Ivy
import veridant_wall_rosemary as Shrub

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = "models/props/shared/veridant_east_corner_planting_v1"
STAGE = ROOT / "output/veridant/east-corner-planting-v1/stage"


def build():
    import veridant_map as V

    model = K.Model()
    axes = tuple(np.eye(3))
    # Two soil rectangles meet without an overlapping corner surface.
    for e0, e1, n0, n1 in ((550, 759, 255, 279), (735, 759, 154, 255)):
        P.card(model, "soil", [(e0,n0,1.1),(e1,n0,1.1),
                              (e1,n1,1.1),(e0,n1,1.1)], (0,0,1),
               uv=[(e0/12,n0/12),(e1/12,n0/12),(e1/12,n1/12),(e0/12,n1/12)])
    # Low stone edging follows the inside L, with closed ends.
    for center, size in (((643,254,1.25),(188,2,2.5)),
                         ((734,203.5,1.25),(2,101,2.5)),
                         ((550,267,1.25),(2,26,2.5)),
                         ((746.5,154,1.25),(25,2,2.5))):
        P.bevel_box(model, center, axes, size, "stone", bevel=.12)
    model.material_overrides.update({
        "soil": "materials/veridant/shrub-volume-v1/soil.vmat",
        "stone": "materials/veridant/vr_stone.vmat",
        **Shrub.MATERIALS,
    })
    rng = np.random.default_rng(97122)
    feet = [(e,267,1.2) for e in np.linspace(560,746,18)]
    feet += [(747,n,1.2) for n in np.linspace(164,252,9)]
    for index, foot in enumerate(feet):
        Shrub.shrub(model, foot, float(rng.uniform(18,22)), 971220+index)
    # Existing individual-leaf ivy continues from coping down both wall faces.
    Ivy.build_into(model, (650,279,177), (1,0,0), 180, 154, seed=97123, off=1.2)
    Ivy.build_into(model, (759,226,177), (0,-1,0), 100, 145, seed=97124, off=1.2)
    V.configure(model)
    model.tile_overrides.update({name:8 for name in Shrub.MATERIALS})
    model.tile_overrides.update({"soil":12,"stone":64})
    points = np.concatenate([np.asarray(pts) for rows in model.polygons.values() for pts,_ in rows])
    assert np.isfinite(points).all()
    assert points[:,0].min()>540 and points[:,0].max()<780
    assert points[:,1].min()>145 and points[:,1].max()<290
    assert not model.boxes and not model.hulls
    triangles = K.write_model(STAGE/RESOURCE, RESOURCE, "planting", model)
    print({"triangles":triangles,"shrubs":len(feet),"ivy":model.ivy_stats,
           "plan_bounds":[points.min(0).tolist(),points.max(0).tolist()]})


def scene_objects(ids):
    key = "east-courtyard/corner-planting"
    return [K.game_object(ids, "East courtyard L-shaped corner planting", key, tags="navskip",
        components=[K.component(ids,"Sandbox.ModelRenderer",key+"/renderer",
                                Model=RESOURCE+"/planting.vmdl")])]


if __name__ == "__main__":
    build()
