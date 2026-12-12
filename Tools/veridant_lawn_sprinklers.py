"""Operating pop-up irrigation heads aimed into four lawn pockets."""
import map_kit as K

PLACEMENTS = (
    ("Lounge lawn south", (-688, 350, .02), 96, 0),
    ("Lounge lawn north", (-688, 610, .02), 96, 2.25),
    ("South garden lawn", (-1055, -300, .02), 72, 4.5),
    ("East garden lawn", (-1058, -1650, .02), 72, 6.75),
)


def scene_objects(ids):
    objects = []
    for label, position, distance, phase in PLACEMENTS:
        key = "lawn-sprinkler/" + label.lower().replace(" ", "-")
        objects.append(K.game_object(
            ids, label + " running sprinkler", key, position, components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/body",
                            Model="models/props/veridant/lawn_sprinkler_v1/body.vmdl"),
                K.component(ids, "Facepunch.LawnSprinklerFlow", key + "/flow",
                            Running=True, ThrowDistance=distance, ArcDegrees=70,
                            SweepSeconds=9, Phase=phase),
            ],
        ))
    return objects
