"""Operations hall waiting furniture, kept beside the courtyard wall."""
import map_kit as K


def scene_objects(ids):
    objects = []
    for y in (-470, -200):
        for name, model, x, size, center in (
            ("sofa", "models/props/veridant/sofa_v2/sofa_84.vmdl", -360,
             "36,84,30", "0,0,15"),
            ("table", "models/props/shared/lounge_coffee_table_v1/coffee_table.vmdl", -407,
             "30,30,16", "0,0,8"),
        ):
            key = f"operations/waiting/{y}/{name}"
            objects.append(K.game_object(
                ids, f"Operations waiting {name}", key, (x, y, 0),
                K.angles_rotation(0, 180 if name == "sofa" else 0),
                components=[
                    K.component(ids, "Sandbox.ModelRenderer", key + "/renderer", Model=model),
                    K.component(ids, "Sandbox.BoxCollider", key + "/collider",
                                Scale=size, Center=center, Static=True),
                ],
            ))
    for kind, y, yaw in (("sea", -470, -90), ("garden", -200, 90)):
        key = f"operations/waiting/art/{kind}"
        objects.append(K.game_object(
            ids, f"Operations waiting {kind} artwork", key, (-336.1, y, 74),
            K.angles_rotation(0, yaw), components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                            Model=f"models/props/shared/gallery_art_{kind}_v1/art.vmdl"),
            ],
        ))
    for y, yaw in ((-470, 12), (-200, -18)):
        key = f"operations/waiting/magazines/{y}"
        objects.append(K.game_object(
            ids, "Operations waiting magazines", key, (-407, y, 16),
            K.angles_rotation(0, yaw), components=[
                K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                            Model="models/props/shared/veridant_waiting_magazines_v1/magazines.vmdl"),
            ],
        ))
    key = "operations/waiting/coffee-service"
    objects.append(K.game_object(
        ids, "Operations waiting coffee cup and saucer", key, (-416.5, -194.5, 16.02),
        components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/veridant/coffee_service_v1/cup_saucer.vmdl"),
        ],
    ))
    key = "operations/waiting/woven-rug"
    objects.append(K.game_object(
        ids, "Operations waiting area woven rug", key, (-399, -200, .01),
        scale="0.4,0.31764706,1", components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/shared/gallery_rug_v1/rug.vmdl"),
        ],
    ))
    key = "operations/hall-clock"
    objects.append(K.game_object(
        ids, "Operations hall wall clock", key, (-683.8, -20, 82),
        K.angles_rotation(90, 0), components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/shared/veridant_hall_clock_v1/clock.vmdl"),
        ],
    ))
    for y in (-55, 65):
        for name, model, x, yaw, size, center in (
            ("table", "models/maps/cerroblanco/cafe_table_v2/table.vmdl", -600, 0,
             "28,28,29.5", "0,0,14.75"),
            ("chair west", "models/maps/cerroblanco/cafe_chair_v2/chair.vmdl", -631, 0,
             "16,16,32", "0,0,16"),
            ("chair east", "models/maps/cerroblanco/cafe_chair_v2/chair.vmdl", -569, 180,
             "16,16,32", "0,0,16"),
        ):
            key = f"operations/reading/{y}/{name}"
            objects.append(K.game_object(
                ids, f"Reading {name}", key, (x, y, 0), K.angles_rotation(0, yaw),
                components=[
                    K.component(ids, "Sandbox.ModelRenderer", key + "/renderer", Model=model),
                    K.component(ids, "Sandbox.BoxCollider", key + "/collider",
                                Scale=size, Center=center, Static=True),
                ],
            ))
        if y == -55:
            key = f"operations/reading/{y}/magazines"
            objects.append(K.game_object(
                ids, "Reading table magazines", key, (-600, y, 29.5),
                K.angles_rotation(0, 25), components=[
                    K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                                Model="models/props/shared/veridant_waiting_magazines_v1/magazines.vmdl"),
                ],
            ))
    key = "operations/reading/rug"
    objects.append(K.game_object(
        ids, "Operations reading area rug", key, (-600, 5, 0),
        scale="0.5,0.65,1", components=[
            K.component(ids, "Sandbox.ModelRenderer", key + "/renderer",
                        Model="models/props/shared/gallery_rug_v1/rug.vmdl"),
        ],
    ))
    return objects
