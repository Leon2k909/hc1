"""Build a standoff-mounted, printed aluminium wayfinding plaque."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / "output/veridant/operations-plaque-v1"
STAGE = OUT / "stage/Assets"
RESOURCE = "models/props/veridant/operations_plaque_v1"
MATERIAL = "materials/veridant/operations-plaque-v1"
materials = STAGE / MATERIAL
materials.mkdir(parents=True, exist_ok=True)
image = Image.new("RGB", (1024, 512), (26, 29, 31))
draw = ImageDraw.Draw(image)
font = "C:/Windows/Fonts/bahnschrift.ttf"
draw.text((74, 75), "VERIDANT", font=ImageFont.truetype(font, 39), fill=(163, 172, 174))
draw.line((74, 148, 950, 148), fill=(111, 124, 128), width=2)
draw.text((70, 217), "OPERATIONS", font=ImageFont.truetype(font, 116), fill=(231, 232, 226))
image.save(materials / "face.png")
(materials / "face.vmat").write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
    '    F_SPECULAR "1"\n'
    f'    TextureColor "{MATERIAL}/face.png"\n'
    '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
    '    TextureRoughness "[0.52 0.52 0.52 0]"\n'
    '    g_flMetalness "0.05"\n}\n')
model = K.Model()
model.material_overrides.update({
    "face": MATERIAL + "/face.vmat",
    "body": "materials/veridant/sliding-entrance-detail-v2/anthracite.vmat",
    "steel": "materials/veridant/backbar-v2/steel.vmat",
})
model.tile_overrides.update({key: 12 for key in model.material_overrides})


def plan(point):
    x, y, z = point
    return np.array((-y, x, z))


P.bevel_box(model, (0, .4, 0), np.eye(3), (24, .22, 12), "steel", bevel=.08)
P.bevel_box(model, (0, .54, 0), np.eye(3), (23.65, .12, 11.65), "body", bevel=.045)
points = [(.607,-11.65,5.65), (.607,-11.65,-5.65),
          (.607,11.65,-5.65), (.607,11.65,5.65)]
model.polygon("face", [plan(p) for p in points], (0,1,0),
              uv=[(0,1), (0,0), (1,0), (1,1)])
for y in (-11.1,11.1):
    for z in (-5.1,5.1):
        P.rod(model, plan((.03,y,z)), plan((.28,y,z)), .23, "steel", 12, True)
        P.rod(model, plan((.60,y,z)), plan((.68,y,z)), .15, "steel", 12, True)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points, normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
destination = STAGE / RESOURCE
destination.mkdir(parents=True, exist_ok=True)
K.write_model(destination, RESOURCE, "plaque", model)
print(f"Plaque triangles {model.triangle_count()}")
