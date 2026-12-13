"""Veridant forecourt and seafront. Run after veridant_resort_interiors.py.

All distances are world inches. Detail sits on existing masonry, above the open
door leaves or flush to the paving. These models don't change the collision mesh.
"""
import math
import numpy as np
from veridant_resort_interiors import ROOT, Wall, box, export, kit, p, parts, vp

UP = p(0,0,1)


def face(wall):
    return np.cross(wall.right, UP)


def point(wall,u,z,d):
    return p(*wall.xy(u,d),z)


def planting(wall,centre,width,top,drop,seed,depth=6):
    """Thick growth at the coping, with intermittent longer trailing stems."""
    rng = np.random.default_rng(seed)
    across, outward = wall.right,face(wall)
    at = point(wall,centre,top,depth)
    count = max(5,round(width/6))
    for i in range(count):
        u = (i+.5)/count-.5
        c = at+across*(u*width+rng.uniform(-2,2))
        density = .46+.48*math.cos(u*math.tau+rng.random())**2
        h = rng.uniform(12,27)
        for j in range(2):
            tilt = outward*rng.uniform(-.42,.42)
            vp.leaves(wall.m,"olive",c+UP*rng.uniform(0,5),across+tilt,
                      UP+outward*(j-.3),h,w=h*.92,flip=(i+j)%2)
        length = drop*density*rng.uniform(.34,1.)
        v = UP-outward*.09+across*rng.uniform(-.19,.19)
        vp.leaves(wall.m,"ivy" if i%3 else "ivy_2",c-v*length*.46+outward*1.4,
                  across+outward*rng.uniform(-.11,.11),v,length,w=min(23,length*.62),flip=i%2)
        if i%3==1:
            length *= 1.15
            vp.leaves(wall.m,"ivy_2",c-v*length*.44+outward*3,
                      across+outward*.19,v,length,w=length*.4)


def lantern(wall,u,z,offset):
    """A bronze wall lamp with folded cap and protected recessed diffuser."""
    wall.slab(u-2.6,u+2.6,z-8,z+8,offset-.1,offset+.57,"bronze")
    wall.slab(u-1,u+1,z-4,z+4,offset+.5,offset+3.1,"brass")
    for dz in (-7.4,6.5):
        wall.slab(u-4,u+4,z+dz,z+dz+.92,offset+1,offset+8.4,"bronze",.12)
    wall.slab(u-2.9,u+2.9,z-6.5,z+6.5,offset+1.75,offset+7.52,"vr_led_soft")
    for dx in (-3,3):
        wall.slab(u+dx-.29,u+dx+.29,z-6.5,z+6.5,offset+7.28,offset+7.95,"bronze")
    wall.slab(u-3.26,u+3.26,z+4.1,z+4.62,offset+7.42,offset+7.91,"bronze")


def arch(wall,u,r,spring,seed):
    """A shallow, blind garden arch. The existing wall stays continuous behind it."""
    m = wall.m
    count=19
    for k in range(count):
        a,b = (math.pi*(k+.009)/count, math.pi*(k+.991)/count)
        def q(t,rad,d):
            return point(wall,u+math.cos(t)*rad,spring+math.sin(t)*rad,d)
        depth=3.05 if k!=count//2 else 3.56
        outer=r+6 if k!=count//2 else r+8
        for rad,sign in ((r,-1),(outer,1)):
            tangent = point(wall,u+math.cos((a+b)/2),spring+math.sin((a+b)/2),0)-point(wall,u,spring,0)
            parts.card(m,"vr_stone_light",[q(a,rad,0),q(b,rad,0),q(b,rad,depth),q(a,rad,depth)],tangent*sign)
        parts.card(m,"vr_stone_light",[q(a,r,depth),q(a,outer,depth),
                   q(b,outer,depth),q(b,r,depth)],face(wall))
    for x in (u-r-3,u+r+3):
        wall.slab(x-3,x+3,6,spring,0,3.05,"vr_stone_light",.14)
        wall.slab(x-4.1,x+4.1,spring-2.7,spring,.11,4.05,"vr_stone_light",.13)
    # Thin bronze espalier wires give the planting a physical support.
    for i in range(-3,4):
        offset=i*r*.24
        end=spring+math.sqrt(r*r-offset*offset)
        wall.slab(u+offset-.24,u+offset+.24,6,end,.2,.72,"bronze")
    for z in range(13,int(spring+r),12):
        span=math.sqrt(r*r-max(z-spring,0)**2)
        wall.slab(u-span,u+span,z,z+.42,.74,1.14,"bronze")
    # Trace two climbing shoots from a shallow planting pocket. The long one
    # follows the inside of the arch. Leave some of the masonry exposed.
    rng = np.random.default_rng(seed)
    wall.slab(u-r+.25,u+r-.25,4,12,0,3.32,"vr_stone_light",.12)
    wall.slab(u-r+.65,u+r-.65,12,12.2,.2,2.9,"vr_stone_dark")
    for side in (-1,1):
        span = rng.uniform(1.35,1.98) if (seed%2==0)==(side==1) else rng.uniform(.25,.96)
        stem = []
        for t in np.linspace(0,1,15):
            angle = max(0,(t-.5)*2*span)
            y = u+side*((r-7)*math.cos(angle)+2*math.sin(t*15+seed))
            z = 12+min(1,t*2)*(spring-12)+(r-7)*math.sin(angle)
            pos = point(wall,y,z,2.14)
            stem.append(pos)
            if t==0:
                continue
            for j in range(2):
                across = wall.right+face(wall)*rng.uniform(-.18,.18)
                vp.leaves(m,"olive",pos+wall.right*rng.uniform(-4,4),across,
                          UP+wall.right*rng.uniform(-.44,.44),rng.uniform(13,21),w=18,flip=j)
            if t>.4 and rng.random()<.45:
                length = rng.uniform(9,32)
                vp.leaves(m,"ivy",pos+face(wall)*2-UP*length*.5,wall.right,UP,length,w=length*.56)
        parts.tube(m,stem,.31,"bronze",sides=5,bend_radius=0)


def garden_wall(wall,a,b,height,centres,piers,seed):
    wall.slab(a,b,0,6,0,2.8,"vr_stone_dark")
    wall.slab(a,b,height-3,height+.18,-.04,4.6,"vr_stone_light")
    wall.slab(a,b,height-4.13,height-3,.6,3.22,"bronze")
    for i,u in enumerate(centres):
        arch(wall,u,41,height-62,seed+7*i)
        planting(wall,u-23 if i%2 else u+23,63,height+1,37,seed+19*i+2,3.4)
    for u in piers:
        wall.slab(u-8,u+8,0,height+3,-.02,3.31,"vr_stone_light",.15)
        wall.slab(u-10,u+10,height+2.9,height+6,-1,5.21,"vr_stone_light",.24)
        lantern(wall,u,76,3.25)


def forecourt():
    m = kit.Model()
    # The fountain and its wet basin stay untouched. A flush inlaid band follows the coping.
    c = p(140,-1350,.074)
    for i in range(96):
        a,b=math.tau*i/96,math.tau*(i+1)/96
        for lo,hi,paint in ((94,94.75,"brass"),(94.75,103.25,"vr_stone_dark"),(103.25,104,"brass")):
            pts=[c+p(math.cos(t)*r,math.sin(t)*r) for t,r in ((a,lo),(a,hi),(b,hi),(b,lo))]
            parts.card(m,paint,pts,UP)
    front=Wall(m,"y",-1200,-1)
    # Leave the existing wall washer centred at x=100 exposed beneath the medallion.
    front.slab(-128,363,169,176,-.05,5.5,"vr_stone_light",.35)
    front.slab(-126,361,168.22,169.05,2.7,4.3,"vr_led_soft")
    for i,(a,b) in enumerate(((-124,35),(247,361))):
        front.slab(a,b,153,166,-.02,10,"vr_stone",.26)
        front.slab(a,b,165,167.5,.1,11.5,"vr_stone_light",.22)
        planting(front,(a+b)/2,b-a-2,167,81,i+611,11.5)
    # Three courses of the resort wave in stone with a fine brass leading edge.
    for row in range(3):
        path=[point(front,140+u,105+row*14+5*math.sin(math.pi*u/28),3.2)
              for u in np.linspace(-58,58,38)]
        parts.tube(m,path,2.85,"vr_stone_light",sides=10,bend_radius=0)
        parts.tube(m,[q+face(front)*2.73 for q in path],.47,"brass",sides=5,bend_radius=0)
    for x in (46,234):
        front.slab(x-2.1,x+2.1,84,151,0,2.6,"vr_stone_light",.23)
        lantern(front,x,117,2.55)
    # Plant a strip above the entrance sign without reducing the width of the passage.
    sign=Wall(m,"y",-1232.5,-1)
    sign.slab(-389,-287,165,170,-.1,3.75,"vr_stone_light",.23)
    planting(sign,-340,94,171,37,993,4.5)
    export("arrival",m)
    entrance_gates()


def gate_ivy(wall, centre, width, seed):
    """Trailing ivy growing over the two flat coping stones by the entrance."""
    import veridant_ivy as ivy

    m, along, out = wall.m, wall.right, face(wall)
    rng = np.random.default_rng(seed)
    rand = rng.uniform
    m.material_overrides.update(ivy.MATERIALS)
    top = point(wall,centre,120.2,0)
    # Keep the tips and notches of the existing ivy texture. A folded fan is
    # enough for these small leaves, with separate faces visible from below.
    outline = [2,6,10,11,14,16,22,25,27,28,32,33,35]
    uv = ivy.leaf_template()[0]
    ring = uv[outline] - uv[36]  # first point on the central vein
    assert all(ivy.cross(a,b)>0 for a,b in zip(ring,np.roll(ring,-1,axis=0)))
    tex = ivy.texture_coordinates()[outline]
    mid = ivy.texture_coordinates()[36]
    x, y = ring.T
    curl = -.38*x*x - .11*y*y
    sides = [(i,(i+1)%len(x)) for i in range(len(x))]

    def leaf(node, direction, size, tilt, fresh=False):
        normal = parts.unit(out + along*rand(-1.22,1.22) + UP*tilt)
        axis = parts.unit(direction - normal*np.dot(direction,normal))
        cross = np.cross(axis,normal)
        base = node + axis*rand(.72,1.55) + out*rand(.28,1.15)
        w = size*rand(.78,1.17)
        fold = rand(.7,1.66)
        root = base + axis*(size*.12)
        rim = root + np.outer(x*w,cross) + np.outer(y*size,axis) + np.outer(curl*size*fold,normal)
        # Turn the petiole to keep the entire blade clear of the wall and
        # the projecting stone lip. Use the closest face at either corner.
        offset = rim-top
        depth = (offset @ out).min()
        height = offset[:,2]
        gap = np.array([4.35-depth, -height.min(), height.max()+4.2])
        shift = out*max(0,.12-depth)
        if gap.min()>-.12:
            shift += (out,UP,-UP)[gap.argmin()]*(gap.min()+.12)
        root += shift
        rim += shift
        parts.rod(m,node,base+shift,.063,"vr_ivy_stem",3)
        normals = normal + np.outer(x*.76*fold,cross) + np.outer(y*.22*fold,axis)
        paint = "vr_ivy_fresh" if fresh else "vr_ivy_leaf"
        for i,j in sides:
            m.polygon(paint,[root,rim[i],rim[j]],normal,
                      normals=[normal,normals[i],normals[j]],uv=[mid,tex[i],tex[j]])
            m.polygon("vr_ivy_back",[root,rim[j],rim[i]],-normal,
                      normals=[-normal,-normals[j],-normals[i]],uv=[mid,tex[j],tex[i]])

    # Stems crest the coping in irregular groups. Depth decreases as they
    # descend, so the longest tendrils rest close to the face of the wall.
    start = -width/2
    while start < width/2:
        spread = rand(26,49)
        length = rand(29,59)
        shoots = round(spread/7.3)
        for k in range(shoots):
            u = start + (k+.5)*spread/shoots + rand(-1.8,1.8)
            if u>width/2:
                break
            at = top + along*u
            phase = rand(0,math.tau)
            sweep = rand(-12,12)
            drop = length*rand(.54,1.12)*(.40+.60*math.sin(math.pi*(k+.5)/shoots))
            reach = rand(6,8.7)
            crest = at + UP*rand(.8,3.2) + out*rand(2.8,4.2)
            lip = at + out*reach + UP*rand(.2,1.4)
            path = [at+out*.6-UP*.15,crest,lip]
            for t in np.linspace(.12,1,max(4,round(drop/5))):
                sway = sweep*t + math.sin(t*5.5+phase)*t*4
                depth = reach*(1-t)+t*3.15+math.sin(t*8+phase)*1.1
                path.append(at+along*sway+out*max(depth,6 if t*drop<6 else 3)-UP*t*drop)
            parts.tube(m,path,.106,"vr_ivy_stem",sides=3,bend_radius=0,caps=False)
            side = 1 if math.sin(phase)>0 else -1
            leaf(crest,along*side+UP*rand(.05,1.25),rand(4.1,6.4),rand(.3,1.8),rng.random()<.25)
            leaf((crest+lip)*.5,-along*side-UP*rand(-.6,.85),rand(5,7.1),rand(.1,1.45),rng.random()<.15)
            leaf(lip,-UP+along*rand(-1,1),rand(5,7.6),rand(.1,1.2))
            # Uneven internodes, tapering leaf size and an occasional side shoot.
            t = .4
            sign = rng.choice([-1,1])
            while t<drop:
                f = t/drop
                node = parts._along(path[2:],f)[0]
                direction = along*sign*rand(.35,1.2)-UP*rand(.2,1.3)
                leaf(node,direction,rand(4.6,7.5)*(1-.39*f*f),rand(-.7,.92),f>.75)
                if f<.74 and rng.random()<.22:
                    tip = node + along*sign*rand(4.4,8.2) - UP*rand(3.1,7.3) + out*rand(.2,2)
                    parts.rod(m,node,tip,.078,"vr_ivy_stem",4)
                    leaf((node+tip)*.5,along*sign-UP*.08,rand(4.2,5.9),rand(.05,.74))
                    leaf(tip,-UP+along*sign*.38,rand(3.6,5.3),rand(-.25,.57),True)
                sign *= -1
                t += rand(2.9,4.7)
            leaf(path[-1],-UP+along*rand(-.5,.5),rand(3,4.4),rand(-.36,.6),True)
        start += spread+rand(1.5,7.8)


def entrance_gates():
    gates=kit.Model()
    gate=Wall(gates,"y",-1900,1)
    garden_wall(gate,-185,385,120,(-106,104,306),(-10,215),87)
    for a,b in ((-696,-415),(615,997)):
        gate.slab(a,b,116,120.2,0,4.35,"vr_stone_light")
        gate_ivy(gate,(a+b)/2,(b-a)*.8,abs(a))
    export("gates",gates)

def awning(m,centre,width,reach):
    """A retractable striped canvas with sloping seams and a curved bound hem."""
    stripe = width/15
    low,high=centre-width/2,centre+width/2
    y0=720
    lip=y0+reach
    box(m,low-1,high+1,y0-.12,y0+3.1,121,125.9,"bronze",.36)
    parts.rod(m,p(low-.65,lip,109),p(high+.65,lip,109),.88,"bronze",12,True)
    for x in (low+1,high-1):
        box(m,x-.88,x+.88,y0,y0+2.65,101.5,124,"bronze",.16)
        parts.rod(m,p(x,y0+2,102.8),p(x,lip,109),.64,"bronze",8,True)
        parts.rod(m,p(x,y0+2,123.1),p(x,lip,109),.67,"bronze",8,True)
    for i in range(15):
        mat="linen" if i%2==0 else "awning_sage"
        for j in range(4):
            a,b = (j/4,(j+1)/4)
            def cloth(u,v):
                return p(low+stripe*(i+u),y0+2+(reach-2)*v,
                         124.6-14.58*v-1.65*math.sin(v*math.pi)-.33*math.sin(u*math.pi))
            for k in range(3):
                v0,v1=k/3,(k+1)/3
                parts.card(m,mat,[cloth(a,v0),cloth(b,v0),cloth(b,v1),cloth(a,v1)],UP,both=True)
            def edge(t,d):
                return p(low+stripe*(i+t),lip+1.05,103.8-1.48*math.sin(t*math.pi)+d)
            parts.card(m,mat,[cloth(a,1),cloth(b,1),edge(b,0),edge(a,0)],p(0,1),both=True)
            parts.card(m,"linen",[edge(a,0),edge(b,0),edge(b,-.48),edge(a,-.48)],p(0,1),both=True)


def promenade():
    m = kit.Model()
    material = "materials/veridant/resort-interiors-v1/awning_sage.vmat"
    (ROOT/material).parent.mkdir(parents=True,exist_ok=True)
    linen = (ROOT/"materials/veridant/spa-windows-v2/linen.vmat").read_text()
    tint = 'g_vColorTint "[1 1 1 1]"'
    assert tint in linen
    kit.write_text(ROOT/material,linen.replace(tint,'g_vColorTint "[0.38 0.55 0.53 1]"')
                   .replace("veridant_spa_windows.py","veridant_waterfront.py"))
    m.material_overrides["awning_sage"]=material
    for centre in (-80,100):
        awning(m,centre,132,57)
    # New fittings stay on the solid piers and leave the door swings clear.
    front=Wall(m,"y",720,1)
    for x in (-474,-294,186):
        lantern(front,x,79,.1)
    for i,(a,b) in enumerate(((-534,-450),(-321,-184))):
        front.slab(a,b,111,119,0,8.2,"vr_stone_light",.2)
        front.slab(a,b,117.6,118.25,8.18,8.4,"brass")
        planting(front,(a+b)*.5,b-a-2,120,48,426+i,8.37)
    front.slab(-282,-195,60,87,-.06,1.93,"bronze",.4)
    vp.letters(m,"lounge",point(front,-238.5,73.5,2.02),front.right,14,"light",off=.05)
    # A small matching wayfinding plaque at the foot of the original stairs.
    front.slab(225,307,59,86,-.04,1.92,"bronze",.32)
    vp.letters(m,"terrace",point(front,266,72.5,2),front.right,14,"light",off=.05)
    export("seafront",m)

    for name,x,direction,height,seed in (("north",1000,-1,120,704),("south",-1350,1,110,803)):
        end = kit.Model()
        wall=Wall(end,"x",x,direction)
        garden_wall(wall,725,1747,height,(871,1127,1383,1639),(745,999,1255,1511,1731),seed)
        export("promenade_"+name,end)


if __name__ == "__main__":
    forecourt()
    promenade()
