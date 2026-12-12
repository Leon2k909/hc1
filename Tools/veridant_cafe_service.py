"""Sparse cup-and-saucer dressing on two cafe tables."""
import map_kit as K


def scene_objects(ids):
    objects = []
    placements = (("Window table cappuccino one", (155, 474.5, 29.5), 30, "cup"),
                  ("Window table cappuccino two", (155, 485.5, 29.5), -150, "cup"),
                  ("Inner table used cup and spoon", (-136, 351, 29.5), 20, "cup_empty"))
    for index, (name, position, yaw, model) in enumerate(placements):
        key = f"cafe/table-service/{index}"
        objects.append(K.game_object(ids, name, key, position, K.angles_rotation(0, yaw), components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model=f"models/maps/cerroblanco/cafe_cup_v2/{model}.vmdl"),
        ]))
    return objects
