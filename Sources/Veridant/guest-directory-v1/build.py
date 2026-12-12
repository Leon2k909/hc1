"""A wall-mounted resort directory with a brass frame and printed insert."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import riverdale_parts as P

RESOURCE = "models/props/shared/veridant_guest_directory_v1"
MATERIAL = "materials/veridant/guest-directory-v1"
STAGE = ROOT / "output/veridant/guest-directory-v1/stage"


def build():
    folder = STAGE / MATERIAL
    folder.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1024, 1024), (226, 220, 205))
    draw = ImageDraw.Draw(image)
    font = lambda size: ImageFont.truetype("C:/Windows/Fonts/arial.ttf", size)
    serif = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 67)
    ink = (40, 53, 53)
    draw.text((85, 80), "VERIDANT", font=serif, fill=ink)
    draw.text((89, 164), "R E S O R T", font=font(27), fill=ink)
    draw.line((88, 232, 936, 232), fill=(153, 130, 87), width=3)
    draw.text((88, 270), "GUEST INFORMATION", font=font(39), fill=ink)
    rows = (("COURTYARD", "Reflecting pool and promenade"),
            ("GARDEN TERRACE", "Upper-level outdoor seating"),
            ("CAFE", "Coffee and refreshments"),
            ("GALLERY LOUNGE", "Reading and relaxation"))
    for index, (title, subtitle) in enumerate(rows):
        y = 375 + index * 124
        draw.text((90, y), title, font=font(31), fill=ink)
        draw.text((90, y+45), subtitle, font=font(25), fill=(91, 99, 93))
        draw.line((90, y+93, 934, y+93), fill=(191, 182, 159), width=1)
    draw.text((90, 919), "For assistance, please visit reception.", font=font(25), fill=ink)
    image.save(folder / "directory.png")
    (folder / "print.vmat").write_text('Layer0\n{\n shader "shaders/complex.shader"\n'
        f' TextureColor "{MATERIAL}/directory.png"\n'
        ' TextureNormal "materials/default/default_normal.tga"\n'
        ' TextureRoughness "[0.85 0.85 0.85 0]"\n g_flMetalness "0"\n}\n')
    model = K.Model()
    axes = tuple(np.eye(3))
    P.bevel_box(model, (0,.25,0), axes, (24,.5,32), "dark", bevel=.10)
    for e in (-11.65,11.65):
        P.bevel_box(model, (e,.51,0), axes, (.7,.44,32), "brass", bevel=.06)
    for z in (-15.65,15.65):
        P.bevel_box(model, (0,.51,z), axes, (22.6,.44,.7), "brass", bevel=.06)
    model.polygon("print", [np.array(p) for p in ((11.25,.515,-15.25),
        (-11.25,.515,-15.25),(-11.25,.515,15.25),(11.25,.515,15.25))],
        normal=np.array((0,1,0)), uv=[(0,0),(1,0),(1,1),(0,1)])
    model.material_overrides.update({"dark":"materials/veridant/vr_dark.vmat",
        "brass":"materials/veridant/vr_brass.vmat", "print":MATERIAL+"/print.vmat"})
    model.tile_overrides.update({name:32 for name in model.polygons})
    K.write_model(STAGE/RESOURCE, RESOURCE, "directory", model)


if __name__ == "__main__":
    build()
