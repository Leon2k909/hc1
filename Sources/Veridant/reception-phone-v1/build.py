"""Reception telephone with a tilted keypad, moulded handset and coiled cord."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import riverdale_parts as P

OUT=ROOT/"output/veridant/reception-phone-v1"
RESOURCE="models/props/veridant/reception_phone_v1"
MATERIAL="materials/veridant/reception-phone-v1"
stage=OUT/"stage/Assets"
destination=stage/RESOURCE
destination.mkdir(parents=True,exist_ok=True)
materials=stage/MATERIAL
materials.mkdir(parents=True,exist_ok=True)
atlas=Image.new("RGB",(768,1024),(32,34,35))
draw=ImageDraw.Draw(atlas)
font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",130)
for index,label in enumerate("123456789*0#"):
    row,column=divmod(index,3)
    draw.text((column*256+128,row*256+128),label,font=font,anchor="mm",fill=(222,223,213))
atlas.resize((1024,1024),Image.Resampling.LANCZOS).save(materials/"keypad.png")
(materials/"keypad.vmat").write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
    f'    TextureColor "{MATERIAL}/keypad.png"\n'
    '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
    '    TextureRoughness "[0.6 0.6 0.6 0]"\n}\n')
model=K.Model()
model.material_overrides.update({
    "body":"materials/veridant/sliding-entrance-detail-v2/anthracite.vmat",
    "rubber":"materials/veridant/sliding-entrance-detail-v2/seal.vmat",
    "screen":"materials/veridant/sliding-entrance-detail-v2/lens.vmat",
    "keys":MATERIAL+"/keypad.vmat",
})
model.tile_overrides.update({key:12 for key in model.material_overrides})


def plan(point):
    x,y,z=point
    return np.array((-y,x,z))


def box(centre,size,paint="body",bevel=.1,tilted=False):
    dx,dy,dz=size
    axes=np.array([P.unit(plan((1,0,-.16))),plan((0,1,0)),P.unit(plan((.16,0,1)))]) if tilted else np.eye(3)
    dimensions=(dx,dy,dz) if tilted else (dy,dx,dz)
    P.bevel_box(model,plan(centre),axes,dimensions,paint,bevel=bevel)


def rod(a,b,radius,paint="body",sides=16):
    P.rod(model,plan(a),plan(b),radius,paint,sides,True)


box((0,0,.37),(6.8,7.6,.66),bevel=.22)
top=lambda x:1.9-(x+3.4)*.16
for side in (-1,1):
    # The case sides define the inclined control face.
    y=side*3.68
    points=[(-3.3,y,.60),(3.3,y,.60),(3.3,y,top(3.3)),(-3.3,y,top(-3.3))]
    model.polygon("body",[plan(p) for p in points],normal=plan((0,side,0)),both_sides=True)
model.polygon("body",[plan(p) for p in ((-3.3,-3.68,top(-3.3)),
    (3.3,-3.68,top(3.3)),(3.3,3.68,top(3.3)),(-3.3,3.68,top(-3.3)))])
for x in (-3.3,3.3):
    box((x,0,(top(x)+.6)/2),(.18,7.3,top(x)-.6),bevel=.055)
box((-1.7,.6,top(-1.7)+.06),(1.55,2.65,.18),"rubber",.08,tilted=True)
box((-1.7,.6,top(-1.7)+.16),(1.35,2.40,.05),"screen",.04,tilted=True)
for index in range(12):
    row,column=divmod(index,3)
    x=.05+row*.67
    y=.05+column*.7
    z=top(x)+.08
    box((x,y,z),(.53,.53,.17),"rubber",.06,tilted=True)
    u0,u1=column/3,(column+1)/3
    v0,v1=1-row/4,1-(row+1)/4
    points=[(x-.21,y-.21,z+.12),(x+.21,y-.21,z+.053),
            (x+.21,y+.21,z+.053),(x-.21,y+.21,z+.12)]
    model.polygon("keys",[plan(p) for p in points],normal=plan((.16,0,1)),
                  uv=[(u0,v0),(u0,v1),(u1,v1),(u1,v0)])
for x in (-2.2,2.2):
    box((x,-2.55,2.06),(1.55,1.60,.85),bevel=.32)
box((2.2,-2.55,1.38),(1.2,1.3,.72),bevel=.10)
rod((-2.2,-2.55,2.3),(2.2,-2.55,2.3),.38,sides=24)
for y in (-2.95,-2.55,-2.15):
    box((2.2,y,2.494),(.6,.045,.016),"rubber",.007)
points=[(2.6,-3.1,1.9),(3.0,-3.7,.8),(2.6,-3.96,.32)]
for t in np.linspace(0,1,129)[1:]:
    angle=t*2*np.pi*8
    points.append((2.6-5.2*t,-4.2+.24*np.cos(angle),.32+.24*np.sin(angle)))
points.append((-2.6,-3.65,.8))
for a,b in zip(points,points[1:]):
    rod(a,b,.045,"rubber",6)
assert not model.boxes and not model.hulls
for polygons in model.polygons.values():
    for points,normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
K.write_model(destination,RESOURCE,"phone",model)
print(f"Telephone triangles {model.triangle_count()}")
