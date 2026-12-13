"""Build Veridant's stair finishes in a staging directory. Run with a staging path,
then import the generated asset tree. Keep the original OBJs intact for other
variants. The courtyard rail and its scene clip both sit at world X = -322.
"""
import argparse
from collections import Counter
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

import map_kit as kit
import veridant_materials as vm
import veridant_garden_seating as garden
from riverdale_parts import UP, card, rod, tube, unit, v

ROOT = Path(__file__).resolve().parents[1] / "Assets"
MODEL = Path("models/maps/veridant")
OUT = MODEL / "stonework-v1"
PAINT = Path("materials/veridant/stonework-v1")
STONE = "vr_honed_stair"
METAL = "vr_satin_bronze"
HOTEL = "resort-interiors-v1/hotel.vmdl"
DRESSING = "route-clearance-snd-v1/model-8b781038b595.vmdl"
BALCONY = "route-clearance-snd-v1/balcony_extension.vmdl"

# Plan coordinates from the installed meshes, including the reception setback.
# Foot, head, width, lower and upper floor levels, exposed ends of the lip.
FLIGHTS = {
    "resort-interiors-v1/shell": [
        ((420,-654), (607,-654), 60, 0,128, False),
        ((650,-370), (760,-370),100,128,192, False),
        ((660,-286), (473,-286), 60, 0,128, False),
        ((284,680), (380,680),120,128,192, False),
        ((1486,460), (1200,460),160,0,192, False),
    ],
    "reception-stair-setback/additions": [
        ((-134,308), (-134,495),100,0,128, True),
    ],
    "route-clearance-snd-v1/mesh-a31c92232696": [
        ((300,280), (300,467),160,0,128, False),
        ((-780,340), (-780,527),120,0,128, False),
    ],
}


def noise_field(rng, shape):
    """Anisotropic bands of the limestone and the drawn metal."""
    def noise(w, h):
        small = rng.standard_normal((max(2,round(shape[0]/h)),max(2,round(shape[1]/w))),
                                    dtype=np.float32)
        return ndimage.zoom(small, np.divide(shape,small.shape), order=1)
    return noise


def maps(dest, name, rgb, height, roughness, ppi, emission=None):
    def save(suffix, pixels):
        file = dest / PAINT / (name + suffix)
        Image.fromarray(np.clip(pixels+.5,0,255).astype("uint8")).save(file,quality=96,subsampling=0)
        return (PAINT / file.name).as_posix()
    color = save("_color.jpg",rgb)
    normal = save("_normal.jpg",(vm.RM.normal_map(height,ppi)+1)*127.5)
    rough = save("_rough.png",roughness*255)
    if emission is None:
        shader = vm.vmat(color,normal,rough,metalness=.78)
    else:
        mask = save("_bounce.png",emission*255)
        shader = vm.vmat(color,normal,rough,illum=mask,illum_brightness=.72,
                         illum_tint=(1,.63,.31))
    (dest/PAINT/(name+".vmat")).write_text(shader.replace("veridant_materials","veridant_stair_finish"))


def limestone(dest):
    """Six different cuts of vein-cut limestone. Each UV island has padding.
    Rows contain treads, risers and front edges respectively, in inches.
    A low warm wash below each recessed lens replaces a row of point lights.
    """
    shape = (1024,2048)
    rand = np.random.default_rng(8116)
    noise = noise_field(rand,shape)
    y,x = (np.indices(shape,dtype=np.float32)+.5)/16
    column = x*3/128
    edge = np.abs(column-np.round(column))*128/3-1.25
    dist = np.maximum(0,edge)
    # Fine sediment bands, mineral inclusions, saw marks and occasional open pores.
    broad = noise(258,91)
    strata = noise(131,16)
    grain = noise(23,3)
    fine = noise(1,1)
    bed = 3.3*y+1.45*noise(156,68)+.6*noise(57,23)+.22*noise(16,7)+.09*fine
    seam = np.exp(-8*np.square(np.sin(bed*.76)))*np.clip(grain*.4+strata*.45,0,1)
    void = np.clip((noise(4.0,2.2)+noise(11,3)*.64+fine*.23-1.78)*2,0,1)
    pit = np.clip((fine+.39*grain-2.06)*1.7,0,1)
    band = broad*6+strata*6+grain*4+fine*3+4*noise(7,5)-14*seam-55*void-25*pit
    height = (.004*broad+.005*grain+.002*fine-.012*seam-.026*void-.012*pit)
    # Cut joints, rubbed edges, darker dirt retained in the contact line.
    joint = np.clip((.087-edge+.017*fine+.045*void)/.085,0,1)
    grime = np.exp(-dist/.38)*np.clip(.85+grain*.22+.18*fine,.1,1.3)
    line = np.exp(-np.square((dist-.13)/.07))
    height -= .051*joint+.018*grime
    top = y<32
    upright = (y>=32)&(y<52)
    nose = y>=52
    ty = y%16-1.5                # tread, rear to front
    ry = (y-32)%10-2             # riser, top to bottom
    ny = (y-52)%6-2              # fascia, top to bottom
    back = np.exp(-np.maximum(ty,0)/.54)*top
    foot = np.exp(-np.maximum(6-ry,0)/.72)*upright
    shade = np.exp(-np.maximum(ry,0)/.5)*upright
    wear = np.clip(.52+noise(72,9)*.28+grain*.1,.04,1)
    burnish = (top*np.exp(-np.square((ty-11.75)/.5))+nose*np.exp(-np.square(ny/.32)))*wear
    fade = 1-.13*grime-.41*joint+.055*line-.48*back-.5*foot-.6*shade
    fade -= nose*.21*np.clip((ny-.6)/1,0,1)
    stone = np.array([177,169,156],np.float32) + band[:,:,None]
    stone += (burnish*19-41*upright+3*strata)[:,:,None]*np.array([1,.94,.79],np.float32)
    color = stone*fade[:,:,None]
    wet = np.clip((noise(101,48)+.44*broad+.16*grain-.75)*3.6,0,1)
    rough = .49+.054*fine+.035*grain+.12*void+.1*joint-.17*burnish
    rough -= top*(.06+.17*wet)
    # Narrow abrasive cuts parallel to the bronze key, with a broken pale lower arris.
    for centre in (9.05,9.42):
        rw = ty-centre+.012*fine
        cut = np.clip((.112-np.abs(rw))/.068,0,1)*top
        height -= .042*cut
        rough += .13*cut
        color *= (1-.47*cut+.11*top*np.exp(-np.square((rw-.13)/.054)))[:,:,None]
    glow = upright*(.95*np.exp(-np.maximum(0,ry-.81)/1.76)+.03)
    glow += top*.125*np.exp(-np.square((ty-1.07)/2.55))
    glow *= np.clip(1-.22*grime-.43*joint-.83*foot-.38*back-.18*void,0,1)
    maps(dest,STONE,color,height,np.clip(rough,.15,.91),16,glow)


def bronze(dest):
    shape = (256,1024)
    noise = noise_field(np.random.default_rng(778),shape)
    polish = noise(64,1)
    tarnish = noise(53,25)
    speck = noise(1,1)
    scratch = np.clip((noise(130,1)+speck*.16-1.45)*1.8,0,1)
    color = np.array([152,117,77])+(12*polish+8*tarnish+6*speck+34*scratch)[:,:,None]
    height = .0018*polish+.0009*speck-.002*scratch
    rough = .34+.045*tarnish-.06*polish-.09*scratch
    maps(dest,METAL,color,height,rough,32)


def bounds(mat, points):
    # OBJ coordinates (Y, Z, X). Match both triangles of the old quad.
    points = np.array(points)
    return (mat,*np.round(points.min(axis=0),3),*np.round(points.max(axis=0),3))


def finish(model, remove, foot, head, width, z0, z1, closed):
    a, b = v(*foot,0), v(*head,0)
    d = unit(b-a)
    side = np.cross(UP,d)
    # The forecourt retains its original stone, UVs and full-width LED strips.
    # Only the black railing hardware is added to the existing entrance flight.
    if foot!=(1486,460):
        finish_steps(model,remove,foot,a,b,d,side,width,z0,z1,closed)
    glass = {(420,-654):[32], (284,680):[-62,62], (1486,460):[-82,82], (-780,340):[61]}
    for offset in glass.get(foot,[]):
        rail_hardware(model,a+side*offset+UP*(z0+7),b+side*offset+UP*z1,d,side)


def finish_steps(model,remove,foot,a,b,d,side,width,z0,z1,closed):
    half = width*.5
    steps = round((z1-z0)/7.4)
    rise, go = (z1-z0)/steps, np.linalg.norm(b-a)/steps
    panels = max(1,round(width/42))
    rng = np.random.default_rng(round(2500+foot[0]+foot[1]))
    for i in range(steps):
        p = a+d*(i*go)+UP*(z0+(i+1)*rise)

        def point(x, depth, h):
            # The court has a four inch gap between the old ramp and the wall.
            # Bring the cut stones to the wall without moving the outside rail.
            if foot==(660,-286):
                x = (x+half)*64/60-half
            return p+side*x+d*depth+UP*h

        def replace(mat, u, w):
            corners = [p+side*x+d*y+UP*z for x,y,z in (u,w)]
            remove[bounds(mat,[(-q[0],q[2],q[1]) for q in corners])] += 2

        # The last promenade tread flares under the glass shoe at the landing.
        flare = 2.6 if foot==(-780,340) and i==steps-1 else 0
        replace("vr_stone_light",(-half,-1,0),(half+flare,go,0))
        if flare:
            card(model,"vr_stone_light",[point(half,-1,0),point(half,go,0),
                                        point(half+flare,go,0)],UP)
        replace("vr_stone_light",(-half,-1,-1.5),(half,-1,0))
        replace("vr_stone_light",(-half,-1,-1.5),(half,0,-1.5))
        replace("vr_stone",(-half,0,-rise),(half,0,-1.5))

        def band(mat, lo, hi, start, stop, uv=None):
            # The profile goes from bottom to top along the visible face.
            delta = np.subtract(stop,start)
            normal = UP*delta[0]-d*delta[1]
            card(model,mat,[point(lo,*start),point(hi,*start),
                            point(hi,*stop),point(lo,*stop)],normal,uv=uv)

        tiles = rng.permutation(6)
        for j in range(panels):
            lo = width*j/panels-half
            hi = width*(j+1)/panels-half
            row, col = divmod(int(tiles[j]),3)
            u = col/3+1.25/128
            w = (col+1)/3-1.25/128
            if rng.random()<.5:
                u,w = w,u

            def slab(start,stop,y0,y1):
                y0, y1 = 1-y0/64, 1-y1/64
                band(STONE,lo,hi,start,stop,[(u,y0),(w,y0),(w,y1),(u,y1)])

            # Overhang and eased top and bottom edges. Slab joints turn
            # over the nosing and align with the cuts in the riser.
            f = 54+row*6
            t = 1.5+row*16
            slab((0,-rise),(0,-1.5),40+row*10,34+row*10)
            slab((0,-1.5),(-.89,-1.5),f+1.75,f+1.5)
            slab((-.89,-1.5),(-1,-1.39),f+1.5,f+1.39)
            slab((-1,-1.39),(-1,-.205),f+1.39,f+.205)
            slab((-1,-.205),(-.94,-.067),f+.205,f+.065)
            slab((-.94,-.067),(-.79,0),f+.065,f)
            slab((-.79,0),(.16,0),t+11.79,t+10.84)
            slab((.79,0),(go,0),t+10.21,t)

        # Only reception had the lip ends in the installed mesh. Close the
        # visible slit on the courtyard run while rebuilding the profile.
        if closed or foot==(660,-286):
            for edge in ((-half,half) if closed else (-half,)):
                if closed:
                    replace("vr_stone_light",(edge,-1,-1.5),(edge,0,0))
                profile = [(0,-1.5),(-.89,-1.5),(-1,-1.39),(-1,-.205),
                           (-.94,-.067),(-.79,0),(0,0)]
                card(model,"vr_stone_light",[point(edge,*s) for s in profile],side*edge)

        # One flush brushed inset, with a very fine rolled edge on each side.
        for r,s in [((.16,0),(.22,.036)),((.22,.036),(.73,.036)),((.73,.036),(.79,0))]:
            y = .23*i
            band(METAL,-half,half,r,s,[(0,y+r[0]/8),(width/32,y+r[0]/8),
                                      (width/32,y+s[0]/8),(0,y+s[0]/8)])
        replace("vr_led",(-half*.98,-.05,-2.6),(half*.98,-.05,-1.6))
        # Point the opal diffuser down. The night light is deliberately set
        # back from the nosing so little of the source shows from above.
        end = half-min(8,width*.085)
        lip, sill = (-.81,-1.5),(-.12,-2.17)
        top, base = (-.72,-1.59),(-.21,-2.08)
        band("vr_steel",-end,end,top,lip)
        band("vr_led_soft",-end+.42,end-.42,base,top)
        band("vr_steel",-end,end,sill,base)
        band("vr_steel",-end,end,(0,-2.13),sill)
        for sign in (-1,1):
            lo,hi = sorted((sign*(end-.42),sign*end))
            band(METAL,lo,hi,base,top)
            card(model,METAL,[point(sign*end,*s) for s in
                              [lip,sill,(0,-2.13),(0,-1.5)]],sign*side)
    if foot==(300,280):
        grand_rail(model,a,d,side,half,go,rise,steps)


def rail_hardware(m,start,end,d,side):
    """Ferrules, cover plates and fixings on the existing steel channel.
    Leave the separate breakable glass panels entirely free of hardware.
    """
    axis = unit(end-start)
    for centre,normal in ((start,-axis),(end,axis)):
        cap = centre+UP*41.4
        rod(m,cap-normal*2.1,cap+normal*.12,1.075,"vr_steel",12,True)
        rod(m,cap+normal*.1,cap+normal*.2,.84,"vr_steel",12,True)
        rod(m,cap+normal*.18,cap+normal*.23,.55,"vr_steel",12,True)
    # The plate sits flush on the vertical cut of the dark shoe.
    p = start+UP*2
    for r,h,t in [(1.57,1.94,.055),(1.27,1.64,.09)]:
        card(m,"vr_steel",[p+side*x+UP*z-d*t for x,z in [(-r,-h),(r,-h),(r,h),(-r,h)]],-d)
    def inset(centre,normal,r):
        # Flush screw heads need only their exposed face.
        u = np.cross(UP,normal)
        card(m,"vr_steel",[centre+r*(u*np.cos(t)+UP*np.sin(t))
                    for t in np.arange(6)*np.pi/3],normal)

    for h in (-1.03,1.03):
        inset(p+UP*h-d*.135,-d,.225)
    length = np.linalg.norm(end-start)
    for sign in (-1,1):
        out = side*sign
        # Narrow folded lip along the top edge of the steel channel.
        a,b = [c+UP*4.065+out*1.285 for c in (start,end)]
        card(m,"vr_steel",[a-out*.37,b-out*.37,b+out*.37,a+out*.37],UP)
        card(m,"vr_steel",[a+out*.39-UP*.27,b+out*.39-UP*.27,b+out*.37,a+out*.37],out)
        for k in np.linspace(5,length-5,round(length/36)+1):
            pt = p+axis*k+out*1.645
            inset(pt,out,.45)
            inset(pt+out*.04,out,.21)


def grand_rail(m,a,d,side,half,go,rise,steps):
    """Returned black steel handrails with level feet on the two outer margins."""
    for sign in (-1,1):
        start = a+side*sign*(half-3.05)+UP*rise+d*4
        end = start+(d*go+UP*rise)*(steps-1)
        tube(m,[start,start+UP*35,end+UP*35,end],.93,"vr_steel",12,bend_radius=3.1,caps=False)
        for k in (0,5,11,steps-1):
            foot = start+(d*go+UP*rise)*k
            for z,hi,r in [(0,.28,2.27),(.28,.53,2.14),(.53,1.12,1.32),(1.12,1.24,1.16)]:
                rod(m,foot+UP*z,foot+UP*hi,r,"vr_steel",12,caps=True)
            if 0<k<steps-1:
                rod(m,foot+UP,foot+UP*35,.66,"vr_steel",10)
                rod(m,foot+UP*32.5,foot+UP*33.65,.83,"vr_steel",10,True)


def rail_feet(m):
    # Recessed black steel sockets on the exposed tiles. Stay behind the inside
    # face of both rail clips. The end posts already share corner fittings.
    for x,ys in [(-290,np.linspace(-380,200,12)),(-322,np.linspace(-650,-473,5))]:
        for y in ys[1:-1]:
            p = v(-y,x,128)
            rod(m,p,p+UP*.22,1.57,"vr_steel",10,True)
            rod(m,p+UP*.2,p+UP*.48,1.46,"vr_steel",10,True)
            rod(m,p+UP*.45,p+UP*1.28,.91,"vr_steel",10,True)


def repack(dest, source, flights):
    src = ROOT / MODEL / (source+".obj")
    out = dest / OUT / src.name
    extra = kit.Model()
    extra.tile_overrides.update({STONE:128,METAL:32,"vr_led_soft":16,"vr_steel":48,"vr_stone_light":96})
    remove = Counter()
    for flight in flights:
        finish(extra,remove,*flight)
    if source=="resort-interiors-v1/shell":
        rail_feet(extra)
    elif source=="route-clearance-snd-v1/mesh-a31c92232696":
        garden.add_detail(extra)
    assert not extra.hulls and not extra.boxes
    vertices, faces, offsets = [], [], [0,0,0]
    xyz = [None]
    rail = set()
    west_feet,west_end = set(),set()
    fascia = set()
    removed = 0
    for line in src.read_text().splitlines():
        if not line:
            continue
        op, *args = line.split()
        if op in ("v","vt","vn"):
            offsets[("v","vt","vn").index(op)] += 1
            if op=="v":
                xyz.append(tuple(map(float,args)))
            vertices.append(line)
        elif op=="usemtl":
            material = args[0]
            faces.append(line)
        elif op=="f":
            # One corner of the slab fascia was inset behind the old extension,
            # leaving a slit between the soffit and the visible stairwell.
            if material=="vr_stone" and source=="resort-interiors-v1/shell":
                ids = [int(q.split("/")[0]) for q in args]
                if {xyz[n] for n in ids}=={(-760,112,-320),(200,112,-322.8),(200,128,-320)}:
                    fascia.update(n for n in ids if xyz[n][2]==-322.8)
            if source=="resort-interiors-v1/shell" and material=="vr_steel":
                # A previous balcony widening pulled only part of the sloping
                # handrail 32 inches outwards. Return those vertices with the
                # level rail to keep the two tubes round and on their posts.
                for item in args:
                    index = int(item.split("/")[0])
                    y,z,x = xyz[index]
                    if -652<y<-471 and -292<x<-287 and 127.9<=z<178:
                        rail.add(index)
                    # Three post bases beside the west planters were shifted
                    # twice. The terminal was compressed to 1/19 of its width.
                    if -259<x<-257 and z==128 and -171<y<96:
                        west_feet.add(index)
                    if -288.16<x<-288.05 and 199<=y<=201 and 128<=z<170:
                        west_end.add(index)
            if material in {"vr_stone_light","vr_stone","vr_led"}:
                key = bounds(material,[xyz[int(q.split("/")[0])] for q in args])
                if key in remove:
                    remove[key] -= 1
                    removed += 1
                    continue
            faces.append(line)
        else:
            assert op in ("o","mtllib","#"), line
            vertices.append(line)
    if source=="route-clearance-snd-v1/mesh-a31c92232696":
        garden.move_table(vertices)
    missing = [(k,n) for k,n in remove.items() if n]
    if missing:
        raise ValueError(f"{src}: unmatched stair faces: {len(missing)}. First: {missing[0]}")
    if source=="resort-interiors-v1/shell":
        assert rail and len(fascia)==1 and len(west_feet)==36 and west_end
        n = 0
        for i,line in enumerate(vertices):
            if line.startswith("v "):
                n += 1
                if n in rail or n in west_feet:
                    y,z,x = xyz[n]
                    vertices[i] = f"v {y:.6f} {z:.6f} {x-32:.6f}"
                if n in west_end:
                    y,z,x = xyz[n]
                    vertices[i] = f"v {y:.6f} {z:.6f} {(x+288)*19-288:.6f}"
                if n in fascia:
                    vertices[i] = "v 200.000000 112.000000 -320.000000"
        print(f"Realigned {len(rail)} steel rail vertices")
    with tempfile.TemporaryDirectory() as work:
        mesh = Path(work)/"new.obj"
        count = kit.write_obj(mesh,extra,"stonework")
        for line in mesh.read_text().splitlines():
            if line.startswith(("v ","vn ","vt ")):
                vertices.append(line)
            elif line.startswith("usemtl "):
                faces.append(line)
            elif line.startswith("f "):
                remapped = ["/".join(str(int(index)+offset) for index,offset
                                    in zip(q.split("/"),offsets)) for q in line.split()[1:]]
                faces.append("f "+" ".join(remapped))
    mtl = src.with_suffix(".mtl").read_text()
    for paint in sorted(extra.polygons):
        if "newmtl "+paint+"\n" not in mtl:
            mtl += f"\nnewmtl {paint}\nKd 1 1 1\nd 1\n"
    out.with_suffix(".mtl").write_text(mtl)
    out.write_text("\n".join(vertices+faces)+"\n")
    print(f"{src.name}: replaced {removed} triangles with {count}, {len(flights)} flights")


def redirect(dest, doc, sources):
    path = MODEL / doc
    data = (ROOT/path).read_bytes()
    old = data
    for source in sources:
        before = (MODEL/(source+".obj")).as_posix().encode()
        after = (OUT/(Path(source).name+".obj")).as_posix().encode()
        assert data.count(before)+data.count(after)==1, before
        data = data.replace(before,after)
    # The reception rail's anchor screws use the original pale metal.
    paints = [STONE,METAL,"vr_led_soft"]
    if doc==HOTEL:
        paints.append("vr_mast")
    for name in paints:
        key = f'from = "{name}.vmat"'.encode()
        if key not in data:
            match = re.search(rb'(?m)^\t+\{ from = "vr_led.vmat".+?,\r*\n',data)
            assert match
            extra = match[0]
            if name in (STONE,METAL):
                extra = extra.replace(b"materials/veridant/",PAINT.as_posix().encode()+b"/")
            data = data[:match.end()]+extra.replace(b"vr_led",name.encode())+data[match.end():]
        assert data.count(key)==1
    # Match the entire physics block and everything following it byte for byte.
    split = b'_class = "PhysicsShapeList"'
    assert split in data and data.split(split)[1:]==old.split(split)[1:]
    (dest/path).parent.mkdir(parents=True,exist_ok=True)
    (dest/path).write_bytes(data)


def balcony(dest):
    # The landing already covers -473 to -380. Keep the full added walkway
    # along the west rail, ending it flush with the landing. The old slab
    # crossed the steps and left an isolated ledge beyond the upper flight.
    m = kit.Model()
    m.uv_source_name = "veridant_buildings"
    m.tile_overrides.update({"vr_ceiling":64, "vr_paving":384, "vr_stone":192})
    m.box((-200,-320,112),(380,-288,128),
          {"default":"vr_stone","-z":"vr_ceiling","+z":"vr_paving"},skip=("+e","-n"))
    kit.write_obj(dest/OUT/"balcony_extension.obj",m,"balcony_extension")
    path = MODEL/BALCONY
    doc = (ROOT/path).read_bytes()
    for before,after in [
            ((MODEL/BALCONY).with_suffix(".obj").as_posix(),(OUT/"balcony_extension.obj").as_posix()),
            ("-304.0000, -280.0000, 120.0000","-304.0000, -90.0000, 120.0000"),
            ("960.0000, 32.0000, 16.0000","580.0000, 32.0000, 16.0000")]:
        assert doc.count(before.encode())+doc.count(after.encode())==1
        doc = doc.replace(before.encode(),after.encode())
    (dest/path).write_bytes(doc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",type=Path)
    parser.add_argument("--meshes-only",action="store_true")
    args = parser.parse_args()
    dest = args.stage.resolve()
    if dest==ROOT or ROOT in dest.parents:
        parser.error("Use a staging directory outside Assets.")
    (dest/OUT).mkdir(exist_ok=True,parents=True)
    if not args.meshes_only:
        (dest/PAINT).mkdir(exist_ok=True,parents=True)
        limestone(dest)
        bronze(dest)
    for source,flights in FLIGHTS.items():
        repack(dest,source,flights)
    redirect(dest,HOTEL,list(FLIGHTS)[:2])
    redirect(dest,DRESSING,list(FLIGHTS)[2:])
    balcony(dest)
    garden.stage(dest,DRESSING)


if __name__=="__main__":
    main()
