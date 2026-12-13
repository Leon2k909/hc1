"""The south garden pergola and coffee table. Built by veridant_stair_finish.py.

The frame itself is the existing 'South garden teak pergola 1' scene object
at (-1284,460,0). The vines, post colliders and shoes move with that frame.
All placements here are in world inches, X north and Y west.
"""
import math
from pathlib import Path
import re

import numpy as np

import riverdale_parts as geo
import veridant_terrace_detail as china
from veridant_chair_authored import transform

ROOT = Path(__file__).resolve().parents[1]/"Assets"
BASE = Path("models/maps/veridant")
OUT = BASE/"garden-coffee-v1"
FOLIAGE = BASE/"route-clearance-snd-v1/model-4608967c2cfe.vmdl"
POSTS = [(-1344,360),(-1224,360),(-1344,560),(-1224,560)]
X, Y, UP = china.X, china.Y, geo.UP
CX,CY = -1284,444
FLOOR = .36
MATERIALS = {
    "celadon":"terrace-v1/celadon",
    "porcelain":"terrace-v1/porcelain",
    "sprigs":"terrace-v1/sprigs",
    "ceramic":"spa-windows-v2/ceramic",
    "steel":"backbar-v2/steel",
    "espresso":"garden-coffee-v1/espresso",
    "vr_cafe_pavers":"garden-coffee-v1/pavers",
}


def move_table(vertices):
    """The pedestal and top share a tightly bounded island in the dressing mesh."""
    moved = 0
    for index,line in enumerate(vertices):
        if not line.startswith("v "):
            continue
        y,z,x = map(float,line.split()[1:])
        if abs(x+1240)<=15.01 and abs(y-460)<=15.01 and 0<=z<=29.51:
            vertices[index] = f"v {y+CY-460:.6f} {z+FLOOR:.6f} {x+CX+1240:.6f}"
            moved += 1
    assert moved==2240, f"Unexpected table mesh ({moved} vertices)"


def write_chairs(dest,name,places):
    """Keep the original leather mesh, normals, UVs and inward facing seats.
    A small difference in pull-out keeps each back clear of the other three.
    """
    lines = [f"mtllib {name}.mtl",f"o {name}"]
    triangles = ["usemtl vr_chair_authored"]
    index = 1
    contacts = []
    for yaw,distance in places:
        a = math.radians(yaw)
        dx,dy = math.cos(a),math.sin(a)
        pos = (-CY-dy*distance,CX+dx*distance)
        p,n,uv,faces = transform(pos,(dy,-dx),FLOOR)
        # Locate each actual foot, including the swept rear legs.
        feet = p[p[:,2] < FLOOR+.28,:2]
        xy = np.column_stack((feet[:,1]-CX,-feet[:,0]-CY))
        legs = []
        while len(xy):
            cluster = np.linalg.norm(xy-xy[0],axis=1)<3
            legs.append(xy[cluster].mean(axis=0))
            xy = xy[~cluster]
        assert len(legs)==4
        contacts.append(((dx*distance,dy*distance),legs))
        # Plan (east, north, height) to OBJ (west, height, north).
        for values,op in ((p,"v"),(n,"vn")):
            lines.extend(f"{op} {-e:.6f} {z:.6f} {north:.6f}" for e,north,z in values)
        lines.extend(f"vt {u:.7f} {v:.7f}" for u,v in uv)
        for tri in faces+index:
            triangles.append("f "+" ".join(f"{k}/{k}/{k}" for k in tri))
        index += len(p)
        assert abs(p[:,2].min()-FLOOR)<.01
        assert p[:,1].max()<-1245 and p[:,1].min()>-1324
        assert -p[:,0].min()<484 and -p[:,0].max()>404
        print(f"Chair {yaw} deg, path clearance {-1220-p[:,1].max():.1f} inches")
    (dest/OUT/(name+".obj")).write_text("\n".join(lines+triangles)+"\n")
    (dest/OUT/(name+".mtl")).write_text("newmtl vr_chair_authored\nKd 1 1 1\nd 1\n")
    return contacts


def pavers(folder,contacts):
    """A single field of honed stone. Modelled seams, static contact occlusion."""
    import veridant_materials as vm
    size = 1024
    colour,rough,height,ppi = vm.stone(seed=13,base=(192,188,178),tile=120,n=size,
                                        panel=(120,120),pits=.43,rough=.58)
    axis = 60-(np.arange(size,dtype=np.float32)+.5)/ppi
    x,y = axis[:,None],axis[None,:]
    # Individual limestone slabs and a slightly darker, more porous border.
    tone = np.random.default_rng(411).uniform(.955,1.045,(4,4)).astype(np.float32)
    index = np.floor((axis+52)/26).astype(int).clip(0,3)
    edge = np.maximum(abs(x),abs(y))>=53.3
    colour *= np.where(edge,.64,tone[index[:,None],index[None,:]])[...,None]
    rough[edge] += .075
    # Keep directional light and reflections dynamic. Only occlude ambient
    # light at the pedestal and feet, with a wider penumbra below each seat.
    r = np.hypot(x,y)
    ao = (1-.28*np.exp(-(r/20)**2))*(1-.72*np.exp(-(np.maximum(r-8.9,0)/1.58)**2))
    for (cx,cy),legs in contacts:
        ao *= 1-.32*np.exp(-((x-cx)**2+(y-cy)**2)/170)
        for fx,fy in legs:
            d2 = (x-fx)**2+(y-fy)**2
            ao *= 1-.57*np.exp(-d2/.97)-.23*np.exp(-d2/8)
    vm.save_rgb(folder/"pavers_color.jpg",vm.T.linear_to_srgb(colour))
    vm.save_rgb(folder/"pavers_normal.jpg",(vm.RM.normal_map(height,ppi)*.5+.5)*255,quality=94)
    vm.save_grey(folder/"pavers_rough.png",rough)
    vm.save_grey(folder/"pavers_ao.png",ao)
    prefix = "materials/veridant/garden-coffee-v1/pavers_"
    spec = vm.vmat(prefix+"color.jpg",prefix+"normal.jpg",prefix+"rough.png",tint=(.78,.78,.8))
    (folder/"pavers.vmat").write_text(spec.replace(vm.DEFAULT_AO,prefix+"ao.png"))


def patio(m):
    """Flush limestone setts with eased arrises and a narrow slate inlay."""
    centre = CX*X+CY*Y
    def tile(x0,x1,y0,y1,finish,bevel=.087):
        edges = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        low = [centre+x*X+y*Y+UP*(FLOOR-bevel) for x,y in edges]
        cap = [centre+(x+sx*bevel)*X+(y+sy*bevel)*Y+UP*FLOOR
               for (x,y),(sx,sy) in zip(edges,[(1,1),(-1,1),(-1,-1),(1,-1)])]
        if finish=="vr_stone_dark":
            geo.card(m,finish,cap,UP)
        else:
            uv = [(.5-(p-centre)@Y/120,.5+(p-centre)@X/120) for p in cap]
            geo.card(m,"vr_cafe_pavers",cap,UP,uv=uv)
        for i,n in enumerate((-Y,X,Y,-X)):
            j = (i+1)%4
            geo.card(m,finish,[low[i],low[j],cap[j],cap[i]],n+UP)
    # Grout bed, with only a third of an inch proud of the lawn.
    geo.box(m,-CY-60,-CY+60,CX-60,CX+60,-.08,FLOOR-.11,"vr_stone_dark",skip=("-z",))
    for i in range(4):
        for j in range(4):
            x,y = i*26-52,j*26-52
            tile(x+.048,x+25.952,y+.048,y+25.952,"vr_stone_light")
    for sign in (-1,1):
        x0,x1 = sorted((sign*52.04,sign*53.28))
        tile(x0,x1,-53.28,53.28,"vr_stone_dark",.055)
        tile(-52,52,x0,x1,"vr_stone_dark",.055)
        x0,x1 = sorted((sign*53.34,sign*60))
        for a,b in zip((-60,-30,0,30),(-30,0,30,60)):
            tile(x0,x1,a+.04,b-.04,"vr_stone")
        for a,b in zip((-53.3,-26.65,0,26.65),(-26.65,0,26.65,53.3)):
            tile(a+.04,b-.04,x0,x1,"vr_stone")


def shoes(m):
    for x,y in POSTS:
        for half,z0,z1 in [(5.05,0,.45),(4.35,.45,3.9),(4.44,3.9,4.15)]:
            geo.box(m,-y-half,-y+half,x-half,x+half,z0,z1,"vr_steel",skip=("-z",))
        for side in (X,Y,-X,-Y):
            c = x*X+y*Y+UP*2.1+side*4.32
            geo.rod(m,c,c+side*.23,.38,"steel",6,True)


def coffee(m):
    z = 29.5+FLOOR
    china.planter(m,CX-2.85,CY+2.05,z,2.62,422)
    for dx,dy,angle in [(6.15,6.45,-.63),(-5.85,-6.36,2.5)]:
        c = (CX+dx)*X+(CY+dy)*Y+UP*z
        china.saucer(m,c)
        china.demitasse(m,c+UP*.16,angle)
        china.lathe(m,c,[(2.12,1.57,"espresso"),(2.18,1.574,"espresso"),
                         (2.146,1.5,"espresso")],28)
    # Rest a spoon beside the near saucer, with its tip on the stone.
    china.teaspoon(m,(CX+4.1)*X+(CY-1.6)*Y+UP*(z+.01),handle_slope=-.05)


def add_detail(m):
    m.tile_overrides.update({"vr_stone":192,"vr_stone_dark":192,"vr_dark":32,
                             "vr_soil":48,**{name:32 for name in MATERIALS}})
    patio(m)
    shoes(m)
    coffee(m)


def stage(dest,dressing):
    """Write the chair batches and update just the matching render and physics entries."""
    import veridant_materials as vm
    (dest/OUT).mkdir(exist_ok=True,parents=True)
    contacts = write_chairs(dest,"south",[(-49,23.75)])
    contacts += write_chairs(dest,"garden",[(42,22.75),(136,23.5),(223,22.6)])
    coffee_path = Path("materials/veridant/garden-coffee-v1/espresso.vmat")
    (dest/coffee_path).parent.mkdir(exist_ok=True,parents=True)
    (dest/coffee_path).write_text(vm.painted_vmat((65,31,16),0,.14,0))
    pavers((dest/coffee_path).parent,contacts)

    def change(data,old,new):
        before,after = old.encode(),new.encode()
        assert data.count(before)+data.count(after)==1,old
        return data.replace(before,after)

    path = dest/BASE/dressing
    data = path.read_bytes()
    for old,new in [("garden-without-pavilion/part_3","south"),("chair-v5/chairs-3","garden")]:
        data = change(data,(BASE/(old+".obj")).as_posix(),(OUT/(new+".obj")).as_posix())
    for name,resource in MATERIALS.items():
        to = "materials/veridant/"+resource+".vmat"
        assert (ROOT/to).exists() or (dest/to).exists(),to
        entry = f'{{ from = "{name}.vmat" to = "{to}" }},'.encode()
        if entry not in data:
            assert f'from = "{name}.vmat"'.encode() not in data
            match = re.search(rb'(?m)^\t+\{ from = "vr_steel.vmat".+?,\r*\n',data)
            assert match
            clone = re.sub(rb'\{ from = .+?,',entry,match[0])
            data = data[:match.end()]+clone+data[match.end():]

    def origin(x,y,z):
        return f"origin = [ {x:.4f}, {y:.4f}, {z:.4f} ]"
    for x,y in POSTS:
        data = change(data,origin(x+44,y,55),origin(x,y,55))
    data = change(data,origin(-1240,460,14.75),origin(CX,CY,14.75+FLOOR))
    path.write_bytes(data)

    # All the flower clusters and the two winding stems live in this render
    # mesh. A single model-space offset preserves their alignment and UVs.
    foliage = (ROOT/FOLIAGE).read_bytes()
    pattern = rb'(filename = "[^"]+/pergola-flowers-v2/flowers.obj"\s+import_translation = )\[ [^\]]+ \]'
    foliage,count = re.subn(pattern,rb'\g<1>[ -44.0, 0.0, 0.0 ]',foliage)
    assert count==1
    (dest/FOLIAGE).write_bytes(foliage)
