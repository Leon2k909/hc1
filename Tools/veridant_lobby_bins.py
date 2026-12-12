"""Matching compact litter bins at the resort seating and service areas."""
import map_kit as K

PLACEMENTS = (
    ("Operations waiting area", (-346, -140, 0)),
    ("Operations south seating", (-346, -530, 0)),
    ("Operations upper lobby", (-674, -340, 128)),
    ("Reception", (550, 115, 0)),
    ("Cafe", (176, 650, 0)),
    ("Lounge", (-534, 530, 0)),
    ("North terrace", (750, 125, 128)),
)


def scene_objects(ids):
    objects = []
    for label, position in PLACEMENTS:
        key = "veridant/litter-bin/" + label.lower().replace(" ", "-")
        objects.append(K.game_object(
            ids, label + " litter bin", key, position,
            components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                            Model="models/props/veridant/lobby_bin_v1/bin.vmdl"),
                K.component(ids, "Sandbox.BoxCollider", key + "/collider",
                            Scale="13.6,13.6,25.7", Center="0,0,12.85", Static=True),
            ],
        ))
    return objects
