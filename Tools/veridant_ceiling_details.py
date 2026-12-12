"""Low-profile air diffusers and detector props for the resort interiors."""
import map_kit as K


def scene_objects(ids):
    objects = []
    for label, position in (("Reception", (350, 40, 112)), ("Cafe", (0, 510, 112)),
                            ("Operations", (-520, -320, 112))):
        key = f"ceiling-diffuser/{label.lower()}"
        objects.append(K.game_object(ids, label + " ceiling air diffuser", key, position, components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/shared/veridant_ceiling_diffuser_v1/diffuser.vmdl"),
        ]))
    key = "ceiling-sprinkler/reception"
    objects.append(K.game_object(
        ids, "Reception recessed ceiling sprinkler", key, (450, 20, 112),
        components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/veridant/ceiling_sprinkler_v1/sprinkler.vmdl"),
        ],
    ))
    detectors = (("Reception", (380, -70, 112)), ("Operations", (-550, 30, 112)))
    for label, position in detectors:
        key = f"smoke-detector/{label.lower()}"
        objects.append(K.game_object(ids, label + " ceiling smoke detector", key, position, components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/shared/veridant_smoke_detector_v1/detector.vmdl"),
        ]))
    return objects
