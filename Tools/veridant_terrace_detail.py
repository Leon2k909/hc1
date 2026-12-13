"""Small-scale geometry for the terrace and café. Run veridant_terrace_print.py first.

World dimensions in inches. The finish, print and foliage sheets are shared by
the existing room models. Nothing in this module contributes a collision shape.
"""
import math
import numpy as np
import riverdale_parts as geo

UP=geo.UP
X=np.array([0.,1.,0.])
Y=np.array([-1.,0.,0.])
PREFIX="materials/veridant/terrace-v1/"


def bind(m,*names):
    for n in names:
        m.material_overrides[n]=PREFIX+n+".vmat"


def print_face(m,centre,right,width,height,page):
    bind(m,"stationery")
    s=right*width*.5
    t=UP*height*.5
    left=.5*page+.002
    uv=[(left,.002),(left+.496,.002),(left+.496,.998),(left,.998)]
    geo.card(m,"stationery",[centre-s-t,centre+s-t,centre+s+t,centre-s+t],np.cross(s,t),uv=uv)


def placard(wall):
    """Standing brass frame, a recessed print and the two slotted fixings."""
    wall.slab(-40,-24,42,42.16,-3,3,"bronze",.07)
    wall.slab(-39.88,-24.12,42.16,42.55,-2.92,2.92,"brass",.14)
    wall.slab(-39,-25,42.48,60.55,-.36,.32,"bronze",.18)
    wall.slab(-38.54,-25.46,42.94,60.12,.30,.42,"brass",.04)
    wall.slab(-38.42,-25.58,43.06,60,.415,.48,"bronze",.02)
    c=X*-32+Y*605.49+UP*51.59
    print_face(wall.m,c,wall.right,12.34,16.45,0)
    for x in (-38.56,-25.44):
        for y in (603.97,608.03):
            a=X*x+Y*y+UP*42.544
            geo.rod(wall.m,a,a+UP*.086,.192,"bronze",12,caps=True)
            geo.rod(wall.m,a-X*.132+UP*.083,a+X*.132+UP*.083,.025,"brass",5)


def lathe(m,c,profile,n):
    """Walk the outside, rolled lip and inside. Each finish names the next band."""
    circle=[X*math.cos(k*math.tau/n)+Y*math.sin(k*math.tau/n) for k in range(n)]
    rows=[[c+d*r+UP*z for d in circle] for z,r,_ in profile]
    normals=[]
    for (z0,r0,_),(z1,r1,_) in zip(profile,profile[1:]):
        normals.append(geo.unit(np.array([z1-z0,r0-r1])))
    for j,normal in enumerate(normals):
        def shade(i):
            if i<0 or i==len(normals) or np.dot(normal,normals[i])<.50:
                return normal
            return geo.unit(normal+normals[i])
        p,q=shade(j-1),shade(j+1)
        for k in range(n):
            a,b=k-1,k
            # K's positive radial tangent crosses the up vector to the outside.
            ns=[d*t[0]+UP*t[1] for d,t in ((circle[a],p),(circle[b],p),(circle[b],q),(circle[a],q))]
            geo.card(m,profile[j][2],[rows[j][a],rows[j][b],rows[j+1][b],rows[j+1][a]],
                     sum(ns),normals=ns)
    geo.card(m,profile[0][2],rows[0],-UP)
    geo.card(m,profile[-1][2],rows[-1],UP)


def saucer(m,c):
    lathe(m,c,[(0,1.52,"porcelain"),(.12,1.67,"porcelain"),(.43,2.62,"porcelain"),
               (.51,2.68,"celadon"),(.56,2.63,"porcelain"),(.55,2.50,"porcelain"),
               (.18,1.37,"porcelain"),(.16,1.21,"porcelain")],24)


def demitasse(m,c,angle,covered=False):
    profile=[(0,.91,"porcelain"),(.15,.94,"porcelain"),(.29,1.14,"porcelain"),
             (.65,1.44,"porcelain"),(1.22,1.65,"porcelain"),(1.94,1.73,"celadon"),
             (2.02,1.74,"porcelain"),(2.10,1.74,"celadon"),(2.14,1.74,"porcelain"),
             (2.34,1.75,"porcelain"),(2.40,1.70,"porcelain"),(2.37,1.61,"porcelain"),
             (2.27,1.58,"porcelain")]
    if not covered:
        profile.extend([(.90,1.39,"porcelain"),(.46,1.02,"porcelain"),(.37,.71,"porcelain")])
    else:
        profile.append((1.50,1.51,"porcelain"))
    lathe(m,c,profile,28)
    side=X*math.cos(angle)+Y*math.sin(angle)
    curve=[c+side*(1.51+1.10*math.sin(t)-.12*math.cos(t))+UP*(1.34-.69*math.cos(t))
           for t in np.linspace(0,math.pi,13)]
    geo.tube(m,curve,.161,"porcelain",sides=7,bend_radius=0,caps=False)


def teaspoon(m,c,handle_slope=.128):
    side=geo.unit(X*.96+Y*.28)
    across=np.cross(UP,side)
    # On a saucer the handle slopes up over the rim. On a table it rests flat.
    def bowl(f,t):
        return c+side*(f*.86*math.cos(t))+across*(f*.53*math.sin(t)) + UP*(.2*f*f)
    for i in range(16):
        a,b=i*math.tau/16,(i+1)*math.tau/16
        geo.card(m,"steel",[c,bowl(.62,a),bowl(.62,b)],UP,both=True)
        geo.card(m,"steel",[bowl(.62,a),bowl(1,a),bowl(1,b),bowl(.62,b)],UP,both=True)
    for a,b in ((.76,1.4),(1.4,3.65),(3.65,4.03)):
        def point(u,sign):
            return c+side*u+UP*(.17+(u-.76)*handle_slope)+across*sign*(.095+.09*(u/4)**3)
        geo.card(m,"steel",[point(a,-1),point(b,-1),point(b,1),point(a,1)],UP,both=True)


def tray(m,x,y,z):
    bind(m,"porcelain","celadon")
    c=X*x+Y*y+UP*z
    lathe(m,c,[(0,6.99,"bronze"),(.16,7.26,"brass"),(.55,7.47,"brass"),
               (.68,7.43,"brass"),(.68,7.28,"brass"),(.24,7.07,"celadon"),
               (.22,6.74,"celadon")],48)
    a=c-X*2.95-Y*1.12+UP*.222
    b=c+X*2.6-Y*1.28+UP*.222
    saucer(m,a)
    demitasse(m,a+UP*.16,math.pi+.27,True)
    demitasse(m,a+UP*1.62,math.pi-.58)
    saucer(m,b)
    demitasse(m,b+UP*.16,.16)
    stack=c+Y*3.47+UP*.222
    for i in range(3):
        saucer(m,stack+UP*i*.285)
    teaspoon(m,stack-X*1.11+UP*.745)


def uv(tile,u,v):
    return ((tile%4+.018+.964*u)/4,(1-tile//4+.008+.984*v)/2)


def sprig(m,root,angle,span,rise,width,tile,bow,twist):
    """A curved strip with changing leaf pitch and a separate shaded underside."""
    axis=X*math.cos(angle)+Y*math.sin(angle)
    side=np.cross(UP,axis)
    segments=4 if tile in (4,5,6) else 2
    for i in range(segments+1):
        f=i/segments
        centre=root+axis*span*f+UP*(rise*f+bow*math.sin(math.pi*f))
        tilt=twist*(2*f-1)
        half=width*.5*(side*math.cos(tilt)+axis*math.sin(tilt))
        edge=[centre-half,centre+half]
        if i:
            pts=previous+edge[::-1]
            coords=[uv(tile,0,f-1/segments),uv(tile,1,f-1/segments),uv(tile,1,f),uv(tile,0,f)]
            # Blend the face normal toward the sky to avoid black card backs.
            n=geo.unit(np.cross(pts[1]-pts[0],pts[3]-pts[0]))
            for sign in (1,-1):
                base=n*sign
                shade=geo.unit(base*.53+UP*.84)
                geo.card(m,"sprigs",pts,base,uv=coords,normals=[shade]*4)
        previous=edge


def crown(m,centre,rng,radius,count,kind):
    offset=rng.uniform(0,math.tau)
    for i in range(count):
        a=i*2.39996+offset
        direction=X*math.cos(a)+Y*math.sin(a)
        f=(i+.35)/count
        base=centre+direction*radius*(.49-.39*f)
        if kind=="rosette":
            sprig(m,base,a,radius*(1.21-.81*f),radius*(.36+1.32*f)*rng.uniform(.84,1.15),
                  radius*rng.uniform(.34,.56),4+int(i%4==0),radius*.38*(1-f),rng.uniform(-.52,.52))
        else:
            scale=radius*rng.uniform(.78,1.17)
            tile={"lavender":i%2,"white":3 if i%3 else 2,"grass":7,"myrtle":2}[kind]
            sprig(m,base,a,scale*(1.12-.91*f),scale*(.58+1.44*f),
                  scale*(.52 if kind=="lavender" else .94),tile,scale*.18,rng.uniform(-.56,.56))


def planter(m,x,y,z,r,seed):
    bind(m,"porcelain","celadon","sprigs")
    c=X*x+Y*y+UP*z
    rng=np.random.default_rng(seed)
    dark=seed in (70,422,319,220,647)
    glaze="celadon" if dark else "porcelain"
    accent="porcelain" if dark else "celadon"
    profile=[(0,.62,"ceramic"),(.08,.65,"ceramic"),(.13,.68,glaze),(.24,.86,glaze),
             (.54,.99,glaze),(.84,1,glaze),(1.08,.91,glaze),(1.14,.87,accent),
             (1.18,.86,glaze),(1.26,.87,glaze),(1.30,.84,glaze),(1.29,.74,glaze),
             (1.16,.72,"vr_soil")]
    lathe(m,c,[(h*r,w*r,mat) for h,w,mat in profile],24)
    top=c+UP*r*1.15
    crown(m,top,rng,r*.95,13,"rosette")
    if seed in (70,422,916,12,220,111):
        crown(m,top,rng,r*1.10,7,"white" if seed in (70,916,12) else "lavender")


def olive_bed(m,x,y,seed):
    """A low drift of sage, white flowers and lavender below a mature olive."""
    bind(m,"sprigs")
    rng=np.random.default_rng(seed)
    c=X*x+Y*y+UP*26.08
    m.material_overrides["earth"]="materials/veridant/planter-shrub-v1/soil.vmat"
    geo.card(m,"earth",[c+X*dx+Y*dy for dx,dy in [(-33.95,-33.95),(33.95,-33.95),
              (33.95,33.95),(-33.95,33.95)]],UP,uv=[(0,0),(3.5,0),(3.5,3.5),(0,3.5)])
    # Most of the growth is well below the seated eye line. Keep the nose of
    # every leaf inside the rim and the adjacent bench cushions unobstructed.
    for row in range(5):
        for col in range(5):
            if row==2 and col==2:
                continue
            u=(row-2)*11.4+rng.uniform(-1.8,1.8)
            v=(col-2)*11.4+rng.uniform(-1.8,1.8)
            at=c+X*u+Y*v-UP*.18
            kind=rng.choice(["rosette","myrtle","grass"],p=[.32,.29,.39])
            r=rng.uniform(6.5,8.4)
            crown(m,at,rng,r,12 if kind=="rosette" else 7,kind)
            if (row==0 or col==4) and (row+col+seed)%3!=0:
                crown(m,at,rng,rng.uniform(8.3,10.0),7,"lavender")
            elif (row+2*col+seed)%5==1:
                crown(m,at,rng,rng.uniform(7,9.1),7,"white")
    # A few curled leaves caught against the tree and the sheltered stone rim.
    for i in range(58):
        angle=rng.uniform(0,math.tau)
        if i<45:
            foot=c+X*rng.uniform(-29,29)+Y*rng.uniform(-29,29)+UP*.075
        else:
            side=i%4
            dx,dy=((36.7,0),(-36.7,0),(0,36.7),(0,-36.7))[side]
            foot=c+X*(dx or rng.uniform(-36,36))+Y*(dy or rng.uniform(-36,36))+UP*6.47
        sprig(m,foot,angle,rng.uniform(1.75,3.1),.025,rng.uniform(.53,1.08),
              6 if i%3 else 5,rng.uniform(.045,.21),.19)


def beds(m):
    # The OBJ writer resolves tile scales before applying the explicit UVs.
    m.tile_overrides.update(earth=19.,sprigs=14.)
    for x,y,seed in [(-150,1100,193),(250,1100,484),(-1150,1300,722)]:
        olive_bed(m,x,y,seed)
