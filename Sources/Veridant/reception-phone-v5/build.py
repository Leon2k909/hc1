"""Rounded desk telephone with an ergonomic handset and authored control legends."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Tools"))
import map_kit as K
import riverdale_parts as P

OUT=ROOT/"output/veridant/reception-phone-v5"
RESOURCE="models/props/veridant/reception_phone_v5"
MATERIAL="materials/veridant/reception-phone-v5"
stage=OUT/"stage/Assets"
destination=stage/RESOURCE
destination.mkdir(parents=True,exist_ok=True)
materials=stage/MATERIAL
materials.mkdir(parents=True,exist_ok=True)
font_path="C:/Windows/Fonts/arial.ttf"
atlas=Image.new("RGB",(2048,2048),(52,57,60))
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
screen.paste((77,96,85),(0,0,1024,512))
draw=ImageDraw.Draw(screen)
draw.text((68,88),"RECEPTION",font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",102),fill=(20,36,27))
draw.line((65,255,955,255),fill=(61,80,67),width=4)
draw.text((68,317),"LINE 1",font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",66),fill=(28,46,33))
for index in range(3):
    draw.rectangle((830+index*38,370-index*24,854+index*38,406),fill=(28,46,33))
screen.save(materials/"lcd.png")
rng=np.random.default_rng(2031)
grain=rng.normal(size=(512,512))
for _ in range(3):
    grain=(grain+np.roll(grain,1,0)+np.roll(grain,-1,0)+np.roll(grain,1,1)+np.roll(grain,-1,1))/5
grain/=grain.std()
gx=(np.roll(grain,-1,1)-np.roll(grain,1,1))*.012
gy=(np.roll(grain,-1,0)-np.roll(grain,1,0))*.012
normal=np.stack((-gx,-gy,np.ones_like(grain)),axis=-1)
normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
Image.fromarray(np.uint8(np.clip((normal*.5+.5)*255,0,255))).save(materials/"abs_normal.png")
Image.fromarray(np.uint8(np.clip(147+grain*3,0,255))).save(materials/"abs_rough.png")
for name,colour,roughness in (
    ("case","[0.060 0.067 0.072 0]",.56),
    ("handset","[0.043 0.049 0.053 0]",.49),
    ("rubber","[0.009 0.011 0.012 0]",.78),
    ("button","[0.052 0.057 0.060 0]",.58),
    ("seam","[0.013 0.017 0.019 0]",.72),
    ("keys",MATERIAL+"/legends.png",.55),
    ("lcd",MATERIAL+"/lcd.png",.32),
):
    normal_path=MATERIAL+"/abs_normal.png" if name in ("case","handset") else "materials/veridant/backbar-v2/flat_normal.png"
    roughness_value=MATERIAL+"/abs_rough.png" if name in ("case","handset") else f"[{roughness} {roughness} {roughness} 0]"
    roughness_scale=.87 if name=="handset" else 1
    (materials/(name+".vmat")).write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
        f'    F_SPECULAR "1"\n    TextureColor "{colour}"\n'
        f'    TextureNormal "{normal_path}"\n'
        f'    TextureRoughness "{roughness_value}"\n'
        f'    g_flRoughnessScaleFactor "{roughness_scale}"\n'
        '    g_flMetalness "0"\n}\n')
model=K.Model()
model.material_overrides.update({name:MATERIAL+"/"+name+".vmat"
                                 for name in ("case","handset","rubber","button","seam","keys","lcd")})
model.tile_overrides.update({name:12 for name in model.material_overrides})
model.tile_overrides.update({"case":1.5,"handset":1.5})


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
        for angle in np.linspace(start,start+90,13)[:-1]:
            a=np.deg2rad(angle)
            points.append((x+radius*np.cos(a),y+radius*np.sin(a)))
    return points


# Separate lower shell, fine case seam, and softly rolled upper perimeter.
rings=[]
for hx,hy,radius,height in (
    (3.05,3.28,.45,lambda x,y:.15),
    (3.37,3.63,.58,lambda x,y:.29),
    (3.45,3.70,.64,lambda x,y:.49),
    (3.45,3.70,.64,lambda x,y:.508),
    (3.43,3.68,.63,lambda x,y:roof(x,y)-.14),
    (3.34,3.59,.60,lambda x,y:roof(x,y)-.03),
    (3.18,3.43,.55,roof),
):
    rings.append([plan((x,y,height(x,y))) for x,y in rectangle(hx,hy,radius)])
rings=np.array(rings)
case_normals=np.empty_like(rings)
for row in range(len(rings)):
    a,b=max(row-1,0),min(row+1,len(rings)-1)
    for side in range(len(rings[0])):
        around=rings[row,(side+1)%len(rings[0])]-rings[row,(side-1)%len(rings[0])]
        upward=rings[b,side]-rings[a,side]
        case_normals[row,side]=P.unit(np.cross(around,upward))
for index in range(len(rings)-1):
    paint="rubber" if index==2 else "case"
    for side in range(len(rings[0])):
        nxt=(side+1)%len(rings[0])
        indices=((index,side),(index,nxt),(index+1,nxt),(index+1,side))
        model.polygon(paint,[rings[r,s] for r,s in indices],
                      normals=[case_normals[r,s] for r,s in indices])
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


# A sloped display pod supports the LCD over the case rather than laying it flat.
tilt=np.deg2rad(28)
display_centre=np.array((-1.90,.80,2.03))
display_along=np.array((np.cos(tilt),0,-np.sin(tilt)))
display_across=np.array((0,1,0))
display_normal=np.array((np.sin(tilt),0,np.cos(tilt)))
display_axes=np.array([plan(display_along),plan(display_across),plan(display_normal)])
for side in (-1,1):
    y=.80+side*1.47
    points=[(-2.75,y,roof(-2.75,y)),(-1.05,y,roof(-1.05,y)),
            (-1.05,y,2.03-.85*np.tan(tilt)),(-2.75,y,2.03+.85*np.tan(tilt))]
    model.polygon("case",[plan(p) for p in points],normal=plan((0,side,0)),both_sides=True)
points=[(-2.75,-.67,roof(-2.75,-.67)),(-2.75,2.27,roof(-2.75,2.27)),
        (-2.75,2.27,2.03+.85*np.tan(tilt)),(-2.75,-.67,2.03+.85*np.tan(tilt))]
model.polygon("case",[plan(p) for p in points],normal=plan((-1,0,0)))
P.bevel_box(model,plan(display_centre),display_axes,(1.92,3.06,.18),"case",bevel=.07)
P.bevel_box(model,plan(display_centre+display_normal*.098),display_axes,
            (1.66,2.79,.05),"rubber",bevel=.035)
display_points=[display_centre+display_along*a+display_across*b+display_normal*.128
                for a,b in ((-.72,-1.26),(.72,-1.26),(.72,1.26),(-.72,1.26))]
model.polygon("lcd",[plan(p) for p in display_points],normal=plan(display_normal),
              uv=[(0,1),(0,0),(1,0),(1,1)])
for y in (-.10,.57,1.24,1.91):
    x=-.49
    box((x,y,roof(x,y)+.06),(.21,.44,.11),"button",.045,True)
for index in range(16):
    row,column=divmod(index,4)
    x=.04+row*.67
    y=.05+column*.7
    height=roof(x,y)+.07
    box((x,y,height),(.55,.55,.15),"button",.085,True)
    uv=[(column/4,1-row/4),(column/4,1-(row+1)/4),
        ((column+1)/4,1-(row+1)/4),((column+1)/4,1-row/4)]
    control_face(x,y,.44,.44,height+.079,"keys",uv)
for x in np.linspace(-2.7,-.6,7):
    box((x,3.692,.73),(.10,.025,.18),"rubber",.012)
for x in np.linspace(-2.50,-1.08,8):
    box((x,2.96,roof(x,2.96)+.018),(.062,.76,.025),"rubber",.010,True)

# A continuous rounded-rectangle loft replaces the disconnected receiver blocks.
profiles=[
    (-3.25,.12,.12),(-3.20,.40,.30),(-3.10,.64,.40),(-2.85,.73,.42),
    (-2.30,.73,.42),(-1.95,.66,.38),(-1.65,.50,.30),(-1.40,.43,.25),
    (-.65,.40,.24),(0,.40,.24),(.65,.40,.24),(1.40,.43,.25),
    (1.65,.50,.30),(1.95,.66,.38),(2.30,.73,.42),(2.85,.73,.42),
    (3.10,.64,.40),(3.20,.40,.30),(3.25,.12,.12),
]


def receiver_z(x):
    return roof(x,-2.43)+.58+.12*max(0,1-(x/3.25)**2)


angles=np.sort(np.concatenate((np.linspace(0,2*np.pi,32,endpoint=False),
                               [.018,np.pi-.018,np.pi+.018,2*np.pi-.018])))
segments=len(angles)
handset=[]
for x,width,height in profiles:
    centre_z=receiver_z(x)
    ring=[]
    for angle in angles:
        c,s=np.cos(angle),np.sin(angle)
        y=-2.43+width*np.sign(c)*abs(c)**.55
        z=centre_z+height*np.sign(s)*abs(s)**.55
        ring.append(np.array((x,y,z)))
    handset.append(ring)
handset=np.array(handset)
smooth=np.empty_like(handset)
for row in range(len(handset)):
    a,b=max(row-1,0),min(row+1,len(handset)-1)
    for side in range(segments):
        tangent=handset[row,(side+1)%segments]-handset[row,(side-1)%segments]
        along=handset[b,side]-handset[a,side]
        smooth[row,side]=P.unit(np.cross(tangent,along))
for row in range(len(handset)-1):
    for side in range(segments):
        nxt=(side+1)%segments
        indices=((row,side),(row,nxt),(row+1,nxt),(row+1,side))
        mid=(angles[side]+(angles[nxt] if nxt else 2*np.pi))/2
        paint="seam" if abs(np.sin(mid))<.02 else "handset"
        model.polygon(paint,[plan(handset[r,s]) for r,s in indices],
                      normals=[plan(smooth[r,s]) for r,s in indices])
for ring,direction in ((handset[0],-1),(handset[-1],1)):
    centre=ring.mean(axis=0)
    for side in range(segments):
        nxt=(side+1)%segments
        a,b=(ring[nxt],ring[side]) if direction<0 else (ring[side],ring[nxt])
        model.polygon("handset",[plan(centre),plan(a),plan(b)],normal=plan((direction,0,0)))
def cradle_top(x,y):
    cosine=(abs(y)/.73)**(1/.55)
    return receiver_z(x)-.42*max(0,1-cosine*cosine)**.275+.003


for contact in (-2.5,2.5):
    gap=receiver_z(contact)-.42-cradle_top(contact,0)
    assert -.01<gap<=.002
    assert .1<cradle_top(contact,0)-roof(contact,-2.43)<.25
assert receiver_z(0)-.24-roof(0,-2.43)>.4
for x in (-2.5,2.5):
    cross_section=np.linspace(-.70,.70,11)
    for y0,y1 in zip(cross_section,cross_section[1:]):
        top_points=[(xx,-2.43+y,cradle_top(xx,y))
                    for xx,y in ((x-.44,y0),(x+.44,y0),(x+.44,y1),(x-.44,y1))]
        model.polygon("rubber",[plan(p) for p in top_points],normal=plan((0,0,1)))
        for direction in (-1,1):
            xx=x+direction*.44
            points=[(xx,-2.43+y0,roof(xx,-2.43+y0)+.008),
                    (xx,-2.43+y1,roof(xx,-2.43+y1)+.008),
                    (xx,-2.43+y1,cradle_top(xx,y1)),(xx,-2.43+y0,cradle_top(xx,y0))]
            model.polygon("case",[plan(p) for p in points],normal=plan((direction,0,0)),both_sides=True)
    for direction in (-1,1):
        offset=direction*.70
        y=-2.43+offset
        points=[(x-.44,y,roof(x-.44,y)+.008),(x+.44,y,roof(x+.44,y)+.008),
                (x+.44,y,cradle_top(x+.44,offset)),(x-.44,y,cradle_top(x-.44,offset))]
        model.polygon("case",[plan(p) for p in points],normal=plan((0,direction,0)),both_sides=True)

# The cable drops into a relaxed coil resting beside the case.
cord=[(2.85,-2.97,1.3),(3.15,-3.55,.7),(2.65,-3.88,.23)]
for t in np.linspace(0,1,161)[1:]:
    angle=t*2*np.pi*10
    centre=np.array((2.65-5.3*t,-4.05-.60*np.sin(np.pi*t),.23))
    direction=P.unit((-5.3,-.60*np.pi*np.cos(np.pi*t),0))
    across=np.cross(direction,(0,0,1))
    point=centre+across*.17*np.cos(angle)+np.array((0,0,.17*np.sin(angle)))
    cord.append(tuple(point))
cord.append((-2.65,-3.50,.67))
cord=np.array(cord)
tangents=np.gradient(cord,axis=0)
tangents=np.array([P.unit(t) for t in tangents])
previous=P.perp(tangents[0])[0]
cord_rings=[]
cord_normals=[]
for point,tangent in zip(cord,tangents):
    normal=P.unit(previous-tangent*np.dot(previous,tangent))
    binormal=np.cross(tangent,normal)
    radial=[normal*np.cos(angle)+binormal*np.sin(angle)
            for angle in np.linspace(0,2*np.pi,8,endpoint=False)]
    cord_rings.append([plan(point+direction*.045) for direction in radial])
    cord_normals.append([plan(direction) for direction in radial])
    previous=normal
for row in range(len(cord_rings)-1):
    for side in range(8):
        nxt=(side+1)%8
        indices=((row,side),(row,nxt),(row+1,nxt),(row+1,side))
        model.polygon("rubber",[cord_rings[r][s] for r,s in indices],
                      normals=[cord_normals[r][s] for r,s in indices])
model.polygon("rubber",cord_rings[0][::-1],normal=plan(-tangents[0]))
model.polygon("rubber",cord_rings[-1],normal=plan(tangents[-1]))
assert not model.boxes and not model.hulls
for paint,polygons in model.polygons.items():
    for points,normal in polygons:
        assert np.isfinite(points).all() and np.isfinite(normal).all()
        for index in range(1,len(points)-1):
            assert np.linalg.norm(np.cross(points[index]-points[0],points[index+1]-points[0]))>1e-8
K.write_model(destination,RESOURCE,"phone",model)
print(f"Telephone v5 triangles {model.triangle_count()}")
