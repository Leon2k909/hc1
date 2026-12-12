"""Security-only terminal variant. Original reception terminal retained."""
from pathlib import Path
import importlib.util
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
STAGE = ROOT / "output/veridant/security-terminal-v1/stage"
RESOURCE = "models/props/shared/veridant_security_terminal_v1"
MATERIAL = "materials/veridant/security-terminal-v1"


def build():
    folder = STAGE / MATERIAL
    folder.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1024, 1024), (10, 18, 23))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 28)
    small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 21)
    draw.rectangle((0, 0, 1024, 104), fill=(22, 42, 49))
    draw.text((34, 27), "VERIDANT  /  SECURITY", font=font, fill=(209, 226, 227))
    draw.text((34, 125), "SITE OVERVIEW       ACCESS / CAMERA STATUS", font=small, fill=(101, 165, 171))
    for index, label in enumerate(("01  COURTYARD", "02  GARDEN", "03  OPERATIONS", "04  PROMENADE")):
        x = 34 + (index % 2) * 490
        y = 190 + (index // 2) * 350
        draw.rectangle((x, y, x+458, y+312), fill=(17, 30, 37), outline=(48, 75, 82), width=2)
        draw.text((x+18, y+18), label, font=small, fill=(170, 202, 205))
        # Diagrammatic floor-plan panels, rather than simulated camera footage.
        for offset in (0, 1, 2):
            left = x+55+offset*100
            draw.rectangle((left, y+91, left+75, y+206), outline=(64, 101, 108), width=3)
        draw.line((x+40,y+244,x+413,y+244), fill=(76,147,147), width=3)
        draw.ellipse((x+20,y+277,x+29,y+286), fill=(92,180,154))
        draw.text((x+41,y+266), "ACCESS MONITOR", font=small, fill=(123,164,163))
    draw.line((34, 925, 990, 925), fill=(48,75,82), width=2)
    draw.text((34, 949), "OPERATIONS DESK   /   SITE SECURITY", font=small, fill=(139,170,174))
    image.save(folder / "dashboard.png")
    (folder / "screen.vmat").write_text('Layer0\n{\n shader "shaders/complex.shader"\n'
        f' TextureColor "{MATERIAL}/dashboard.png"\n'
        ' TextureNormal "materials/default/default_normal.tga"\n'
        ' TextureRoughness "[0.65 0.65 0.65 0]"\n g_flMetalness "0"\n}\n')
    source = ROOT / "Sources/Veridant/reception-terminal-v1/build.py"
    spec = importlib.util.spec_from_file_location("terminal_builder", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build(RESOURCE, STAGE, MATERIAL + "/screen.vmat")


if __name__ == "__main__":
    build()
