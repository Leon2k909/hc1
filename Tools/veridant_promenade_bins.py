"""Hooded litter bins beside the two promenade seating planters."""
import map_kit as K


def scene_objects(ids):
    objects = []
    for label, x in (("south", -150), ("north", 250)):
        key = f"promenade/litter-bin/{label}"
        objects.append(K.game_object(
            ids, f"Promenade {label} hooded litter bin", key,
            (x, 1153, 0), K.angles_rotation(0, 90), components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                            Model="models/props/cerroblanco/hooded_bin_v1/bin.vmdl"),
                K.component(ids, "Sandbox.BoxCollider", key + "/collider",
                            Center="0,0,17", Scale="18,18,34", Static=True),
            ]))
    return objects
