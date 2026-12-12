"""Build the Veridant hotel fit-out from the current shell. All dimensions are in world inches.

Run veridant_terrace_print.py before building the hotel for the first time.
The building model contains both the authored mesh and the matching solid shapes.
"""
from pathlib import Path
import math
import re
import numpy as np

import map_kit as kit
import veridant_spa_windows as spa
import riverdale_parts as parts
import veridant_parts as vp
from veridant_terrace_detail import placard, planter, print_face, tray

ROOT = Path(__file__).resolve().parents[1] / "Assets"
RES = "models/maps/veridant/resort-interiors-v1"
OUT = ROOT / RES
SOURCE = ROOT / "models/maps/veridant"
OUT.mkdir(parents=True, exist_ok=True)


def building():
    # Move the finished edges rather than scaling the stone, light strips or their returns.
    src = SOURCE / "operations-light-removed-v1/mesh-21ad2d81317a.obj"
    lines = src.read_text().splitlines()
    vertices = [None]
    for i, line in enumerate(lines):
        if line.startswith("v "):
            y, z, x = map(float, line[2:].split())
            vertices.append((i, x, y, z))

    counters = [
        ((-127, 127, 595, 638), 0, 82, lambda x, y: (x - math.copysign(50, x), y)),
        ((-245, -205, 501, 698), 0, 70, lambda x, y: (x + 11, y + (32 if y < 600 else -13))),
        ((417, 454, -173, -26), 0, 70, lambda x, y: (x, y + 52)),
        ((-566, -525, -445, -294), 128, 70, lambda x, y: (x, y + (37 if y < -370 else -4))),
    ]
    by_counter = [set() for _ in counters]
    untouched = set()
    counts = [0] * len(counters)
    # The original indoor lightbox uses the same glow as the distant hotel
    # windows. Omit just that box, leaving its concrete wall and all glazing.
    lightbox = set()
    for index, line in enumerate(lines):
        if line.startswith("usemtl "):
            mat = line[7:].strip()
        if not line.startswith("f "):
            continue
        ids = [int(s.split("/")[0]) for s in line.split()[1:]]
        if mat == "vr_window_lit" and all(
            -650 <= vertices[k][1] <= -460 and 182.27 <= vertices[k][2] <= 182.88
            and 138 <= vertices[k][3] <= 230 for k in ids
        ):
            lightbox.add(index)
            continue
        for j, ((x0,x1,y0,y1), floor, _, _) in enumerate(counters):
            if mat in ("vr_stone", "vr_dark", "vr_led") and all(
                x0 < vertices[k][1] < x1 and y0 < vertices[k][2] < y1 and floor-1 < vertices[k][3] < floor+48
                for k in ids
            ):
                by_counter[j].update(ids)
                counts[j] += 1
                break
        else:
            untouched.update(ids)
    for ids, (_, _, expected_faces, transform), count in zip(by_counter, counters, counts):
        assert count == expected_faces and ids.isdisjoint(untouched), "Counter topology changed"
        for k in ids:
            i,x,y,z = vertices[k]
            x,y = transform(x,y)
            lines[i] = f"v {y:.6f} {z:.6f} {x:.6f}"
    assert lines[0].startswith("mtllib ")
    lines[0] = "mtllib shell.mtl"
    kit.write_text(OUT/"shell.mtl", src.with_suffix(".mtl").read_text())
    assert len(lightbox) == 12, "Still-life lightbox changed"
    kit.write_text(OUT/"shell.obj", "\n".join(line for i,line in enumerate(lines) if i not in lightbox) + "\n")

    model = (SOURCE/"bar-glass-render-v4/buildings.vmdl").read_text()
    old = (SOURCE/"route-clearance-snd-v1/model-98ef08d69922.vmdl").read_text()
    def numbers(s):
        return tuple(float(i) for i in s.split(","))
    def shapes(s):
        return [tuple(map(numbers, a)) for a in re.findall(
            r'PhysicsShapeBox"[^}]+?origin = \[ ([^\]]+)\].*?angles = \[ ([^\]]+)\].*?dimensions = \[ ([^\]]+)\]', s, re.S)]
    assert len(shapes(model)) == 243 and shapes(old) == shapes(model)
    def hulls(s):
        return re.findall(r'PhysicsHullFile"[^}]+?filename = "([^"]+)"', s, re.S)
    assert hulls(model) == hulls(old)
    original = src.relative_to(ROOT).as_posix()
    assert model.count(original) == 1
    model = model.replace(original, RES+"/shell.obj")
    # Dimensions are local to each physics box. The counters are rotated -90 degrees.
    changes = {
        (0,615,20): ((0,615,20),(30,140,40)),
        (-225,600,20): ((-214,609.5,20),(145,30,40)),
        (435,-100,20): ((435,-48,20),(140,30,40)),
        (-300,600,15): ((-311,600,15),(36,84,30)),
        (-470,600,15): ((-458,600,15),(36,84,30)),
        (-545,-370,148): ((-545,-353.5,148),(99,30,40)),
        # A 70-inch sofa fits between the stair-head turn and the window aisle.
        (-500,-660,143): ((-525,-660,143),(36,70,30)),
        (-500,-240,143): ((-534,-172,143),(36,84,30)),
    }
    box_count = len(changes)
    def change(m):
        key = numbers(m[1])
        if key not in changes:
            return m[0]
        center, size = changes.pop(key)
        s = re.sub(r'origin = \[ [^\]]+\]', "origin = "+kit.vec3(center),m[0])
        return re.sub(r'dimensions = \[ [^\]]+\]', "dimensions = "+kit.vec3(size),s)
    model = re.sub(r'PhysicsShapeBox"[^}]+?origin = \[ ([^\]]+)\][^}]+?dimensions = \[ [^\]]+\]',change,model)
    assert not changes, changes
    kit.write_text(OUT/"hotel.vmdl", model)
    print("Hotel shell:", len(lightbox), "lightbox faces omitted;", counts, "counter faces relocated;", box_count, "matching collision boxes")


# Model kit coordinates are east/north/up. Keep the schedule in editor coordinates.
def p(x, y, z=0):
    return np.array((-y, x, z), dtype=float)


def box(m, x0, x1, y0, y1, z0, z1, mat, bevel=0):
    assert x1 > x0 and y1 > y0 and z1 > z0
    if bevel:
        spa.rounded(m, p((x0+x1)/2, (y0+y1)/2, (z0+z1)/2),
                    (y1-y0, x1-x0, z1-z0), mat, bevel)
    else:
        m.box(p(x0, y1, z0), p(x1, y0, z1), mat)


class Wall:
    """Offsets increase into the room. The horizontal coordinate stays in world inches."""
    def __init__(self, model, axis, base, sign):
        self.m, self.axis, self.base, self.sign = model, axis, base, sign
        self.right = p(0, sign) if axis == "x" else p(-sign, 0)

    def xy(self, u, d):
        v = self.base + self.sign*d
        return (v, u) if self.axis == "x" else (u, v)

    def slab(self, a, b, bottom, top, near, far, mat, bevel=0):
        x, y = self.xy(a, near)
        x1, y1 = self.xy(b, far)
        box(self.m, min(x,x1), max(x,x1), min(y,y1), max(y,y1), bottom, top, mat, bevel)

    def kick_plate(self, a, b, floor=0):
        # Keep the original counter face exposed down to a narrow metal foot.
        self.slab(a,b,floor,floor+3,-.04,.22,"bronze",.06)

    def frame(self, u, z, name, w, h, d=.05):
        self.slab(u-w/2-2.75, u+w/2+2.75, z-h/2-2.75, z+h/2+2.75,
                  d-.05, d+.72, "walnut_dark")
        self.slab(u-w/2-2.14, u+w/2+2.14, z-h/2-2.14, z+h/2+2.14,
                  d+.71, d+.8, "ceramic")
        for sign in (-1,1):
            x = u + sign*(w/2+2.5)
            y = z + sign*(h/2+2.5)
            self.slab(x-.4, x+.4, z-h/2-2.9, z+h/2+2.9, d+.7,d+1.29,"brass")
            self.slab(u-w/2-2.1, u+w/2+2.1, y-.4, y+.4, d+.7,d+1.29,"brass")
        centre = p(*self.xy(u, d+.85), z)
        if name=="poster":
            print_face(self.m,centre,self.right,w,h,1)
        elif name in {"garden","sea","olive"}:
            self.m.material_overrides[name] = f"materials/veridant/gallery-art-{name}-v1/{name}.vmat"
            half = self.right*w/2
            up = p(0,0,h/2)
            parts.card(self.m,name,[centre-half-up,centre+half-up,centre+half+up,centre-half+up],
                       np.cross(half,up),uv=[(0,0),(1,0),(1,1),(0,1)])
        else:
            vp.picture(self.m,name,centre,self.right,h,w,off=0)

    def sconce(self, u, z, d=.09):
        self.slab(u-1.9, u+1.9, z-8, z+8, d-.15, d+.64, "bronze", .12)
        self.slab(u-1.5, u+1.5, z-5, z+5, d+.6, d+2.7, "brass", .1)
        c = p(*self.xy(u, d+3.1), z)
        spa.turned(self.m, c, [(-10,1.61),(10,1.61)], "shade", 16)
        for h in (-10.6, 9.8):
            spa.turned(self.m, c, [(h,1.68),(h+.8,1.68)], "brass", 16)


def pendant(m, x, y, z, r):
    c = p(x,y,z)
    spa.turned(m, c, [(111-z,3.5),(112-z,3.5)], "bronze", 20)
    spa.turned(m, c, [(10,.23),(111-z,.23)], "bronze", 8)
    spa.turned(m, c, [(8.8,2.6),(10,2.6),(11,1.36),(15,1.36)], "brass", 20)
    spa.turned(m, c, [(0,r-.5),(.6,r),(2,r),(4,r*.9),(8,r*.59),(9,r*.38)], "shade")
    for h, rad in ((.15,r),(8.6,r*.51)):
        spa.turned(m, c, [(h,rad+.05),(h+.48,rad+.05)], "brass")
    spa.turned(m, c, [(-.08,r*.81),(.1,r*.81)], "vr_led_soft")


def export(name, m):
    # All finishes are local and shared with the original hotel, including the print atlas.
    for mat in m.polygons:
        folder = "" if mat.startswith("vr_") else (
            "spa-windows-v2/" if mat in {"ceramic","shade","leaf","bronze","linen"} else "backbar-v2/")
        path = m.material_overrides.get(mat, f"materials/veridant/{folder}{mat}.vmat")
        assert (ROOT/path).exists(), path
        m.material_overrides[mat] = path
        m.tile_overrides[mat] = {"shade":32,"ceramic":32,"vr_stone_light":96,
                                 "vr_stone":192,"vr_stone_dark":192}.get(mat,56)
    m.grain_paints.add("walnut_dark")
    count = kit.write_obj(OUT/(name+".obj"),m,name)
    kit.write_vmdl(OUT/(name+".vmdl"),RES,name,m)
    print(f"{name}: {count} triangles, {len(m.polygons)} materials, {len(m.boxes)} solids")

def cafe():
    m = kit.Model()
    Wall(m,"y",600,-1).kick_plate(-69.9,69.9)
    box(m,-63,63,610,620,110.7,112,"bronze",.28)
    for x in (-46,0,46):
        pendant(m,x,615,80,9.8)
    tray(m,-9,611,42)
    planter(m,-56,611,42,5.1,422)
    placard(Wall(m,"y",606,-1))
    side = Wall(m,"x",184,-1)
    for y, name in ((432.5,"art_2"),(549.5,"art_1")):
        side.frame(y,67,name,36,48)
    planter(m,155,561,29.5,2.75,12)
    export("cafe",m)


def reception():
    m = kit.Model()
    Wall(m,"x",420,-1).kick_plate(-117.95,21.95)
    # Suspended linear task light, with separate side rails and a recessed lens.
    for y in (-103,5):
        spa.turned(m,p(435,y),[(110.85,2.35),(112,2.35)],"bronze",16)
        spa.turned(m,p(435,y),[(85,.28),(111,.28)],"brass",8)
    box(m,431,439,-113,15,83,86,"bronze",.36)
    box(m,431.06,438.94,-112.92,14.92,82.33,83.22,"brass",.13)
    box(m,432,438,-112,14,82,82.38,"vr_led",.1)
    planter(m,434,7,42,6.5,70)
    Wall(m,"y",-200,1).frame(441,63,"garden",86,43)
    export("reception",m)


def lounge():
    m = kit.Model()
    Wall(m,"x",-229,-1).kick_plate(537.1,681.9)
    bar = Wall(m,"x",-196,-1)
    for z in (58,78,98):
        bar.slab(535,684,z-1.65,z,-.04,12,"bronze",.16)
        bar.slab(535,684,z-1.35,z-.71,11.98,12.12,"brass")
        bar.slab(537,682,z-1.87,z-1.61,9.6,11,"vr_led")
    for y in (538,580,639,681):
        bar.slab(y-.55,y+.55,42,98,-.04,11,"brass",.13)
    for y,z,size in ((552,58,1),(565,58,.8),(656,78,.93),(668,78,.76),(665,58,.86)):
        c = p(-203,y,z)
        spa.turned(m,c,[(a*size,b*size) for a,b in
                        ((0,2.7),(1,3.6),(5,4),(8,3.2),(10,1.6),(14,1.6))],"ceramic",16)
        spa.turned(m,c,[(13.6*size,1.68*size),(14.1*size,1.68*size)],"brass",16)
    for y,z in ((558,78),(647,58),(613,78)):
        planter(m,-203,y,z,3.5,int(y))
    bar.slab(584,635,60,76,-.04,1,"bronze",.22)
    vp.letters(m,"lounge",p(-197.05,609.5,68),bar.right,9,"light",off=.04)
    tray(m,-218,568,42)
    planter(m,-215,666,42,4.35,546)
    # Hang the artwork directly on the shell, outside the swing of the doors.
    Wall(m,"y",216,1).frame(-377,66,"art_3",84,42)
    bar.frame(321,66,"art_4",45,45)
    side = Wall(m,"x",-544,1)
    side.frame(608,67,"art_6",86,43)
    planter(m,-387,304,16,2.95,319)
    export("lounge",m)


def reading():
    m = kit.Model()
    wall = Wall(m,"x",-684,1)
    wall.frame(48,66,"art_5",36,48)
    wall.frame(134,66,"poster",32,48)
    for y in (20,105):
        pendant(m,-600,y,78,12)
    end = Wall(m,"y",184,-1)
    end.frame(-644,66,"olive",36,48)
    end.frame(-590,66,"sea",36,48)
    end.slab(-417,-357,53,79,-.04,1.1,"bronze",.23)
    vp.letters(m,"lounge",p(-387,182.85,66),end.right,11,"light",off=.04)
    planter(m,-604,109,29.5,3.1,220)
    export("reading",m)


def terrace():
    m = kit.Model()
    wall = Wall(m,"x",-320,1)
    # Only the four existing courtyard light positions need fixtures here.
    for y in (-228,-162,35,163):
        wall.sconce(y,70)
    # Intermediate tread at both approaches to the raised colonnade, clear of the pool.
    for a,b in ((-558,-167),(101,199)):
        box(m,-193,-176,a,b,0,6.5,"vr_stone")
        box(m,-193,-175.5,a,b,6.5,8,"vr_lime",.15)
        box(m,-176.04,-175.82,a+.6,b-.6,5.6,6.45,"vr_led")
        m.collision_box(p(-193,b),p(-175.5,a,8),"default")
    # Fit inside the courtyard door jambs. The raised deck stops at y=200.
    box(m,-303.5,-196.5,200,216,0,6.5,"vr_stone")
    box(m,-303.5,-196.5,200,216.5,6.5,8,"vr_lime",.15)
    box(m,-303,-197,215.98,216.18,5.6,6.45,"vr_led")
    m.collision_box(p(-303.5,216.5),p(-196.5,200,8),"default")
    export("terrace",m)



def curtains(wall, a, b, ceiling, width=17, bottom=129.5):
    """Draw the existing pleated linen to the jambs, retaining the view through the centre."""
    wall.slab(a-4,b+4,ceiling-5.3,ceiling,-.02,6.6,"vr_stone",.14)
    wall.slab(a-4,b+4,ceiling-5.41,ceiling-5.25,5.7,6.57,"brass")
    wall.slab(a-3,b+3,ceiling-5.49,ceiling-5.26,4.5,5.56,"vr_led_soft")
    local = kit.Model()
    spa.drape(local,a-1,a+width,bottom,ceiling-5,round(abs(a)))
    spa.drape(local,b-width,b+1,bottom,ceiling-5,round(abs(b)))
    origin = p(*wall.xy(0,0))
    across = p(*wall.xy(1,0))-origin
    face = p(*wall.xy(0,1))-origin
    axes = np.array([across,face,p(0,0,1)])
    for paint,rows in local.polygons.items():
        for i,(points,n) in enumerate(rows):
            # drape() also emits a reverse face. Keep one pair with smooth normals.
            key = (paint,i)
            if key not in local.polygon_normals:
                continue
            coords = [origin+q@axes+face*20.2 for q in points]
            normals = [normal@axes for normal in local.polygon_normals[key]]
            parts.card(wall.m,"linen",coords,n@axes,uv=local.polygon_uvs[key],
                       normals=normals,both=True)


def ring_light(m, x, y, z, radius, top, rotate=0):
    """A thin brass profile with a separate diffuser, suspension wires and ceiling roses."""
    c = p(x,y,z)
    up = p(0,0,1)
    seg = max(36,round(radius*1.8))
    for i in range(seg):
        a,b = [math.tau*k/seg for k in (i,i+1)]
        u,v = [p(math.cos(t),math.sin(t)) for t in (a,b)]
        for rad,sign in ((radius+1,1),(radius-1,-1)):
            parts.card(m,"brass",[c+axis*rad+up*h for axis,h in
                       ((u,0),(v,0),(v,2.25),(u,2.25))],(u+v)*sign,
                       normals=[axis*sign for axis in (u,v,v,u)])
        for h,mat,sign in ((.01,"vr_led",-1),(2.25,"brass",1)):
            parts.card(m,mat,[c+axis*r+up*h for axis,r in
                       ((u,radius-1),(u,radius+1),(v,radius+1),(v,radius-1))],sign*up)
    for i in range(3):
        angle = rotate+math.tau*i/3
        d = p(math.cos(angle),math.sin(angle))*radius
        spa.turned(m,c+d,[(2.2,.115),(top-z,.115)],"bronze",6)
        spa.turned(m,c+d,[(top-z-.8,1.45),(top-z,1.45)],"brass",12)


def pelmet(wall,a,b,z):
    wall.slab(a,b,z-3.3,z,-.01,4.3,"vr_stone")
    wall.slab(a,b,z-3.55,z-3.29,3,4.1,"vr_led_soft")
    wall.slab(a,b,z-4.15,z-3.25,4.08,4.55,"brass")


def picture_light(wall, u, z, w):
    for v in (u-w*.29,u+w*.29):
        wall.slab(v-.33,v+.33,z-1,z+1,0,4.1,"brass")
    wall.slab(u-w/2,u+w/2,z-.64,z+.84,3.8,5.85,"brass",.23)
    wall.slab(u-w/2+.24,u+w/2-.24,z-.72,z-.61,4,5.51,"vr_led_soft")


def gallery():
    m = kit.Model()
    sea = Wall(m,"y",704,-1)
    west = Wall(m,"x",-544,1)
    east = Wall(m,"x",-196,-1)
    curtains(sea,-530,-410,255.9,15)
    curtains(sea,-330,-210,255.9,15)
    curtains(west,260,400,255.9,14)
    curtains(west,530,670,255.9,14)
    curtains(east,350,570,255.9,22)
    picture_light(sea,-370,223,31)
    for u in (433,497):
        picture_light(west,u,227.5,29)
    picture_light(Wall(m,"y",216,1),-460,224,57)
    # Floating rings hang clear of the circulation space and do not cover the downlights.
    ring_light(m,-378,467,225,43,256,.32)
    ring_light(m,-378,454,214,23,256,.64)
    ring_light(m,-378,508,233,17,256,1.2)
    export("gallery",m)


def task_lamp(m,x,y,z):
    c = p(x,y,z)
    spa.turned(m,c,[(0,4.6),(.65,4.6),(1.1,4.1),(1.9,1.55)],"brass")
    spa.turned(m,c,[(1.8,.47),(16.2,.47)],"brass",12)
    spa.turned(m,c,[(11.5,6.5),(18.65,4.65)],"shade")
    for h,rad in ((11.42,6.55),(18.5,4.75)):
        spa.turned(m,c,[(h,rad),(h+.27,rad)],"brass")


def herb_bed(m, y, seed):
    # Stagger low agaves along the existing coping. Each blade has a folded centre rib.
    rng = np.random.default_rng(seed)
    up = p(0,0,1)
    for i in range(9):
        origin = p(-307+(-1)**i*3.1,y-31+i*7.8,147)
        scale = rng.uniform(.6,1.0)
        for j in range(14):
            a = (i+j)*2.4
            direction = p(math.cos(a),math.sin(a))
            side = np.cross(direction,up)
            t = j/14
            span = (10-8*t)*scale
            height = (9+12*t)*scale
            prev = [origin]*3
            tone = "vr_olive_mass" if j%3 else "vr_leaf_far"
            for k in range(1,4):
                f = k/3
                centre = origin+direction*span*f+up*(height*f+3.5*math.sin(math.pi*f)*(1-t))
                width = 1.48*scale*math.sin(f*math.pi)
                edge = centre+up*width*.55
                nxt = [edge-side*width,centre,edge+side*width]
                for half in (0,1):
                    pts = [prev[half],prev[half+1],nxt[half+1],nxt[half]]
                    if k==1:
                        pts.pop(0)
                    if k==3:
                        pts.pop()
                    parts.card(m,tone,pts,up-direction,both=True)
                prev = nxt
    for dy in (-25,-15,13,21,27):
        vp.leaves(m,"ivy",p(-319.45,y+dy,145),p(0,1),p(.08,.08,1),
                  rng.uniform(14,19),w=11,flip=dy<0)
    box(m,-318.32,-318.04,y-37,y+37,130.8,131.56,"vr_led_soft")


def olive_panel(wall,u,seed):
    # Embossed olive branches on linen, based on the trees in the garden outside.
    wall.slab(u-25,u+25,154,223,1.09,1.45,"linen")
    rng = np.random.default_rng(seed)
    def point(y,z,depth):
        return p(*wall.xy(u+y,depth),z)
    direction = -1 if seed%2 else 1
    stem = [point(7*math.sin(k*.7)*direction,157+k*7,2.15) for k in range(9)]
    parts.tube(wall.m,stem,.40,"brass",sides=7)
    for i in range(1,8):
        sign = (-1)**i
        end = point(sign*rng.uniform(12,17),160+i*7+rng.uniform(2,6),2.37)
        branch = end-stem[i]
        parts.rod(wall.m,stem[i],end,.21,"brass",7)
        for k in range(1,6):
            base = stem[i]+branch*k/5
            tip = base+p(0,sign*rng.uniform(3.2,6.1),(-1)**k*rng.uniform(2.2,5.6))
            mid = (base+tip)*.5-p(.52,0,0)
            width = parts.unit(np.cross(tip-base,p(1,0,0)))*rng.uniform(.76,1.31)
            for edge in (mid+width,mid-width):
                parts.card(wall.m,"brass" if k%3==0 else "vr_leaf_far",
                           [base,edge,tip],p(1,0,0))
    picture_light(wall,u,230,33)


def winter_garden(m, west, east):
    # Pair a botanical wall with three illuminated paintings. Nothing occupies the aisle.
    ring_light(m,-560,49,215,32,240,.35)
    for wall in (west,east):
        pelmet(wall,-38,177,240)
        wall.slab(-38,177,128,132,0,.73,"vr_stone")
        wall.slab(-38,177,132,132.6,.05,.68,"brass")
    for i,art in enumerate(("art_2","art_1","art_5")):
        u = 6+64*i
        east.frame(u,189,art,36,48)
        picture_light(east,u,220,32)
    west.slab(-13,151,151,226,0,1.1,"walnut_dark")
    for lo,hi in ((151,153.25),(223.75,226)):
        west.slab(-13,151,lo,hi,1,4.5,"brass",.09)
    for u in (-12,42,96,150):
        west.slab(u-1,u+1,153.25,223.75,1,4.5,"brass")
    for i in range(3):
        olive_panel(west,15+i*54,i+339)
    for y in (100,-150):
        herb_bed(m,y,y+820)


def concierge():
    m = kit.Model()
    # Wrap the kick plate around all four sides of the freestanding desk.
    for x,sign in ((-530,1),(-560,-1)):
        Wall(m,"x",x,sign).kick_plate(-403,-304,128)
    for y,sign in ((-403,-1),(-304,1)):
        Wall(m,"y",y,sign).kick_plate(-560,-530,128)
    planter(m,-545,-318,170,5.25,916)
    task_lamp(m,-545,-390,170)
    # A leather blotter with a linen folio and a brass pen.
    box(m,-554,-536,-376,-343,170,170.26,"walnut_dark",.08)
    box(m,-552,-540,-369,-351,170.26,170.8,"bronze",.15)
    for y in (-368.6,-359.77):
        box(m,-551.6,-540.4,y,y+8.36,170.8,170.99,"linen",.08)
    parts.rod(m,p(-548,-373,170.48),p(-542,-372,170.48),.22,"brass",10,caps=True)
    for y in (-378,-329):
        ring_light(m,-545,y,211,17,240)
    west = Wall(m,"x",-684,1)
    east = Wall(m,"x",-436,-1)
    south = Wall(m,"y",-744,1)
    curtains(south,-630,-490,240,18)
    curtains(east,-720,-600,240,13)
    curtains(east,-300,-160,240,16)
    curtains(west,-590,-450,240,15)
    curtains(west,-190,-50,240,15)
    west.frame(-322,191,"art_3",88,44)
    vp.letters(m,"logo",p(-436.07,-367,199),east.right,16,"dark",off=.06)
    vp.letters(m,"veridant",p(-436.07,-367,180),east.right,9,"dark",off=.06)
    # The original still life has a two-inch stand-off from the bare wall.
    north = Wall(m,"y",183.875,-1)
    north.slab(-582,-538,164,208,-.01,2.03,"vr_black")
    picture_light(north,-560,216,28)
    winter_garden(m,west,east)
    export("concierge",m)

def hall():
    m = kit.Model()
    foyer = Wall(m,"x",-336,-1)
    # Use only the artwork lights above the existing canvases.
    picture_light(foyer,-470,104,29)
    picture_light(foyer,-200,102,48)
    # The two sofas stay on either side of a completely clear entrance bay.
    for y in (-470,-200):
        ring_light(m,-403,y,88,21,112)
    garden = Wall(m,"x",-684,1)
    curtains(garden,-390,-270,112,14,2)
    garden.slab(-242,-180,47,84,-.04,1.25,"bronze",.21)
    vp.letters(m,"logo",p(-682.7,-211,73),garden.right,12,"light",off=.08)
    vp.letters(m,"veridant",p(-682.7,-211,58),garden.right,6.8,"light",off=.08)
    # The east exit keeps its full two-leaf opening between the stair and this bay.
    end = Wall(m,"y",-744,1)
    end.frame(-439,65,"art_3",80,40)
    picture_light(end,-439,94,43)
    # Keep the planter inside the table edge, clear of the magazines.
    planter(m,-411,-460,16,2.7,111)
    export("hall",m)


if __name__ == "__main__":
    building()
    cafe()
    reception()
    lounge()
    reading()
    terrace()
    gallery()
    concierge()
    hall()
