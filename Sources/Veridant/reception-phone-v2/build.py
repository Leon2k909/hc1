"""Rounded desk telephone with an ergonomic handset and authored control legends."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import riverdale_parts as P

OUT=ROOT/"output/veridant/reception-phone-v2"
RESOURCE="models/props/veridant/reception_phone_v2"
MATERIAL="materials/veridant/reception-phone-v2"
stage=OUT/"stage/Assets"
destination=stage/RESOURCE
destination.mkdir(parents=True,exist_ok=True)
materials=stage/MATERIAL
materials.mkdir(parents=True,exist_ok=True)
font_path="C:/Windows/Fonts/arial.ttf"
atlas=Image.new("RGB",(2048,2048),(32,35,37))
draw=ImageDraw.Draw(atlas)
digit_font=ImageFont.truetype(font_path,180)
small_font=ImageFont.truetype(font_path,54)
letters=["","ABC","DEF","GHI","JKL","MNO","PQRS","TUV","WXYZ","","",""]
for index,digit in enumerate("123456789*0#"):
    row,column=divmod(index,3)
    draw.text((column*512+256,row*512+210),digit,font=digit_font,anchor="mm",fill=(226,228,221))
    draw.text((column*512+256,row*512+365),letters[index],font=small_font,anchor="mm",fill=(172,181,180))
for row,label in enumerate(("VOL +","VOL -","MUTE","REDIAL")):
    draw.text((1792,row*512+256),label,font=small_font,anchor="mm",fill=(211,219,213))
atlas.save(materials/"legends.png")
screen=Image.new("RGB",(1024,512),(111,132,119))
draw=ImageDraw.Draw(screen)
draw.text((68,110),"RECEPTION",font=ImageFont.truetype(font_path,104),fill=(26,43,34))
draw.line((65,255,955,255),fill=(61,80,67),width=4)
draw.text((68,317),"LINE 1",font=ImageFont.truetype(font_path,66),fill=(37,56,43))
screen.save(materials/"lcd.png")
for name,colour,roughness in (
    ("case","[0.032 0.038 0.041 0]",.49),
    ("handset","[0.025 0.030 0.032 0]",.40),
    ("rubber","[0.009 0.011 0.012 0]",.78),
    ("keys",MATERIAL+"/legends.png",.55),
    ("lcd",MATERIAL+"/lcd.png",.32),
):
    (materials/(name+".vmat")).write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
        f'    F_SPECULAR "1"\n    TextureColor "{colour}"\n'
        '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
        f'    TextureRoughness "[{roughness} {roughness} {roughness} 0]"\n'
        '    g_flMetalness "0"\n}\n')
model=K.Model()
model.material_overrides.update({name:MATERIAL+"/"+name+".vmat"
                                 for name in ("case","handset","rubber","keys","lcd")})
model.tile_overrides.update({name:12 for name in model.material_overrides})


def plan(point):
    x,y,z=point
    return np.array((-y,x,z))


def roof(x,y=0):
    return 1.85-.145*(x+3.4)+.06*(1-(x/3.5)**2)*(1-(y/3.75)**2)


def box(centre,size,paint="case",bevel=.08,tilted=False):
    dx,dy,dz=size
    axes=np.array([P.unit(plan((1,0,-.145))),plan((0,1,0)),P.unit(plan((.145,0,1)))]) if tilted else np.eye(3)
    dimensions=(dx,dy,dz) if tilted else (dy,dx,dz)
    P.bevel_box(model,plan(centre),axes,dimensions,paint,bevel=bevel)


def rectangle(half_x,half_y,radius):
    points=[]
    for x,y,start in ((half_x-radius,half_y-radius,0),
                      (-half_x+radius,half_y-radius,90),
                      (-half_x+radius,-half_y+radius,180),
                      (half_x-radius,-half_y+radius,270)):
        for angle in np.linspace(start,start+90,9)[:-1]:
            a=np.deg2rad(angle)
            points.append((x+radius*np.cos(a),y+radius*np.sin(a)))
    return points


# Separate lower shell, fine case seam, and softly rolled upper perimeter.
rings=[]
for hx,hy,radius,height in (
    (3.05,3.28,.45,lambda x,y:.15),
    (3.37,3.63,.58,lambda x,y:.29),
    (3.45,3.70,.64,lambda x,y:.49),
    (3.45,3.70,.64,lambda x,y:.53),
    (3.43,3.68,.63,lambda x,y:roof(x,y)-.14),
    (3.34,3.59,.60,lambda x,y:roof(x,y)-.03),
    (3.18,3.43,.55,roof),
):
    rings.append([plan((x,y,height(x,y))) for x,y in rectangle(hx,hy,radius)])
for index in range(len(rings)-1):
    paint="rubber" if index==2 else "case"
    for side in range(32):
        nxt=(side+1)%32
        model.polygon(paint,[rings[index][side],rings[index][nxt],
                             rings[index+1][nxt],rings[index+1][side]])
model.polygon("case",rings[0][::-1],normal=(0,0,-1))
model.polygon("case",rings[-1],normal=plan((.145,0,1)))
for x in (-2.6,2.6):
    for y in (-2.8,2.8):
        box((x,y,.105),(.7,.7,.17),"rubber",.07)


def control_face(x,y,depth,width,height,paint,uv=None):
    points=[(x-depth/2,y-width/2,height+.145*depth/2),
            (x+depth/2,y-width/2,height-.145*depth/2),
            (x+depth/2,y+width/2,height-.145*depth/2),
            (x-depth/2,y+width/2,height+.145*depth/2)]
    model.polygon(paint,[plan(p) for p in points],normal=plan((.145,0,1)),
                  uv=uv or [(0,1),(0,0),(1,0),(1,1)])


box((-1.83,.80,roof(-1.83,.80)+.05),(1.55,2.9,.17),"rubber",.09,True)
control_face(-1.83,.80,1.32,2.63,roof(-1.83,.80)+.14,"lcd")
for index in range(16):
    row,column=divmod(index,4)
    x=.04+row*.67
    y=.05+column*.7
    height=roof(x,y)+.07
    box((x,y,height),(.55,.55,.15),"rubber",.085,True)
    uv=[(column/4,1-row/4),(column/4,1-(row+1)/4),
        ((column+1)/4,1-(row+1)/4),((column+1)/4,1-row/4)]
    control_face(x,y,.44,.44,height+.079,"keys",uv)
for x in np.linspace(-2.7,-.6,7):
    box((x,3.56,.73),(.10,.035,.22),"rubber",.015)

# A continuous rounded-rectangle loft replaces the disconnected receiver blocks.
profiles=[
    (-3.12,.025,.025),(-3.02,.36,.23),(-2.82,.67,.39),(-2.45,.75,.43),
    (-2.05,.72,.42),(-1.65,.55,.34),(-1.25,.39,.26),(-.6,.34,.23),
    (0,.33,.23),(.6,.34,.23),(1.25,.39,.26),(1.65,.55,.34),
    (2.05,.72,.42),(2.45,.75,.43),(2.82,.67,.39),(3.02,.36,.23),(3.12,.025,.025),
]
angles=np.linspace(0,2*np.pi,32,endpoint=False)
handset=[]
for x,width,height in profiles:
    centre_z=2.10+.56*max(0,1-(x/3.12)**2)-.055*x
    ring=[]
    for angle in angles:
        c,s=np.cos(angle),np.sin(angle)
        y=-2.43+width*np.sign(c)*abs(c)**.72
        z=centre_z+height*np.sign(s)*abs(s)**.72
        ring.append(np.array((x,y,z)))
    handset.append(ring)
handset=np.array(handset)
smooth=np.empty_like(handset)
for row in range(len(handset)):
    a,b=max(row-1,0),min(row+1,len(handset)-1)
    for side in range(32):
        tangent=handset[row,(side+1)%32]-handset[row,(side-1)%32]
        along=handset[b,side]-handset[a,side]
        smooth[row,side]=P.unit(np.cross(tangent,along))
for row in range(len(handset)-1):
    for side in range(32):
        nxt=(side+1)%32
        indices=((row,side),(row,nxt),(row+1,nxt),(row+1,side))
        model.polygon("handset",[plan(handset[r,s]) for r,s in indices],
                      normals=[plan(smooth[r,s]) for r,s in indices])
for ring,direction in ((handset[0],-1),(handset[-1],1)):
    centre=ring.mean(axis=0)
    for side in range(32):
        nxt=(side+1)%32
        a,b=(ring[nxt],ring[side]) if direction<0 else (ring[side],ring[nxt])
        model.polygon("handset",[plan(centre),plan(a),plan(b)],normal=plan((direction,0,0)))
for x in (-2.4,2.4):
    top=2.10+.56*(1-(x/3.12)**2)-.055*x-.40
    bottom=roof(x,-2.43)
    box((x,-2.43,(top+bottom)/2),(1.10,1.38,top-bottom+.12),"rubber",.055)

# The cable drops into a relaxed coil resting beside the case.
cord=[(2.65,-2.95,1.7),(3.05,-3.55,.8),(2.65,-3.88,.23)]
for t in np.linspace(0,1,161)[1:]:
    angle=t*2*np.pi*10
    cord.append((2.65-5.3*t,-4.05+.17*np.cos(angle)-.12*np.sin(np.pi*t),
                 .23+.17*np.sin(angle)))
cord.append((-2.65,-3.50,.67))
for a,b in zip(cord,cord[1:]):
    P.rod(model,plan(a),plan(b),.035,"rubber",6,True)
assert not model.boxes and not model.hulls
for paint,polygons in model.polygons.items():
    for points,normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
        for index in range(1,len(points)-1):
            assert np.linalg.norm(np.cross(points[index]-points[0],points[index+1]-points[0]))>1e-8
K.write_model(destination,RESOURCE,"phone",model)
print(f"Telephone v2 triangles {model.triangle_count()}")
