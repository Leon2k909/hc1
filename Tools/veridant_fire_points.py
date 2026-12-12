"""Extinguisher props and exit markers at the interior circulation routes."""
import map_kit as K


def scene_objects(ids):
    objects = []
    placements = (("Reception", (240, 183.97, 20), -90),
                  ("Operations", (-683.97, -410, 20), 0))
    for label, position, yaw in placements:
        key = f"fire-point/{label.lower()}"
        objects.append(K.game_object(
            ids, label + " stair fire point", key, position, K.angles_rotation(0, yaw), components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                            Model="models/props/extinguisher-v2/extinguisher.vmdl"),
                K.component(ids, "Sandbox.BoxCollider", key + "/collider",
                            Center="3.55,0,12", Scale="7.1,9.5,24", Static=True),
            ]))
    exits = (("Reception", (216.03, -170, 106), 0),
             ("Operations", (-336.03, -320, 106), 180))
    for label, position, yaw in exits:
        key = f"exit-marker/{label.lower()}"
        objects.append(K.game_object(
            ids, label + " courtyard exit marker", key, position, K.angles_rotation(0, yaw), components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                            Model="models/props/shared/veridant_exit_marker_v1/marker.vmdl"),
            ]))
    return objects
