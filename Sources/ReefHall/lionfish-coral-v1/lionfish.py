"""Coral, an independent fan-finned red lionfish for Reef Hall. Regenerate with python -B lionfish.py."""
from shoal import *
# Head is broad above the mouth, with a scooped forehead and a heavy lower jaw.
sections=np.array([
 [-3.85,0,.14,.14,.01],[-3.58,.21,.34,.32,.01],[-3.17,.27,.39,.35,.02],
 [-2.55,.35,.55,.5,.02],[-1.85,.48,.83,.74,0],[-.92,.76,1.23,1,-.01],
 [.1,1.02,1.56,1.29,-.04],[1.2,1.22,1.85,1.54,-.04],[1.95,1.31,1.91,1.64,-.02],
 [2.62,1.30,1.84,1.6,.0],[3.11,1.19,1.59,1.47,-.015],[3.62,1.014,1.18,1.28,-.08],
 [4.04,.87,.88,1.03,-.15],[4.45,.704,.59,.76,-.215],[4.73,.485,.39,.52,-.22],
 [4.86,.27,.224,.33,-.21],[4.91,0,0,0,-.21]])
profile=PchipInterpolator(sections[:,0], sections[:,1:],axis=0)
def height(x):
    w,h,b,z=profile(x)
    return z+h
def skin(x,z):
    w,h,b,cz=profile(x)
    return float(w*max(.00001,1-abs((z-cz)/(h if z>cz else b))**2.15)**.475)
def body(m):
    def point(t,a):
        x=-3.85+t*8.76
        w,up,down,z=profile(x)
        def sp(q):return math.copysign(abs(q)**.94,q)
        return V(x,w*sp(sin(a)),z-sp(cos(a))*(up if cos(a)<0 else down))
    m.loft('flank',38,24,point,lambda t,v:uv('flank',t,1-abs(2*v-1)))
    for s in (-1,1):
        # Raised gill cover, with a curved free edge.
        def plate(u,v):
            x=3.58-.67*v-u*(1.08+.66*sin(pi*v))
            z=-1.24+2.65*v+.06*sin(pi*u)
            return V(x,s*(skin(x,z)-.055+.18*sin(pi*v)**.56*sin(pi*u*.77)**.5),z)
        m.sheet('operculum',plate,lambda t,v:uv('gill',t,v),6,11,.072,(0,s,0))
        # A recessed dark rim below the cheek and a fluted trailing spine.
        for j in range(2):
            line=[]
            for t in np.linspace(.0,1.,5):
                pos=plate(.77+.17*t,.39+.14*j+.1*t)
                pos+=V(-.58*t*t,s*(.015+.116*t),.13*t*t)
                r=.07*sin(pi*t)**.7
                line.append((*pos,r,r*.74))
            m.stem('opercular spur',line,'cheek',7,7)
        # Eyes with iris, deep pupil and wet glint.
        axis=unit(V(.42,s,.26))
        ctr=V(3.61,s*.877,.548)
        m.ball('orbit',ctr-axis*.045,(.279,.461,.439),'rim',axis,n=7,k=15)
        m.ball('eye',ctr+axis*.095,(.276,.383,.39),'iris',axis,n=13,k=22)
        for dx,dz,size in [(.081,.143,.047),(.155,.051,.019)]:
            dv=V(dx,-s*(.42*dx+.26*dz),dz)
            loc=ctr+axis*(.095+.276*sqrt(max(.01,1-(np.linalg.norm(dv)/.385)**2)))+dv
            m.ball('glint',loc,(size*.53,size,size),'ivory',axis,n=5,k=8)
        m.ball('nostril',V(4.41,s*skin(4.41,.109),.109),(.049,.102,.065),'dark',(.42,s,.4),n=6,k=10)
        # The brow flows into the soft, recurved supraocular tentacle.
        def stem(name,rows,box,ns=9,k=7):
            m.stem(name,[(x,s*y,z,w,h) for x,y,z,w,h in rows],box,ns,k)
        stem('brow',[(4.08,.69,.57,0,0),(3.88,.84,.86,.093,.099),(3.54,.92,1,.132,.137),
             (3.29,.92,1.1,.13,.14),(3.01,.91,1.27,.078,.096),(2.71,.85,1.41,0,0)],'cheek')
        stem('eyebrow cirrus',[(3.68,.773,.78,0,0),(3.55,.88,1.15,.131,.088),
             (3.53,.96,1.46,.096,.061),(3.45,1.03,1.76,.135,.041),
             (3.29,1.18,2.04,.102,.045),(3.17,1.26,2.36,.045,.032),
             (3.22,1.29,2.58,0,0)],'filament',13,7)
        stem('eyebrow fray',[(3.5,1,1.59,0,0),(3.40,1.04,1.73,.064,.044),(3.23,1.06,1.87,.045,.029),
             (3.07,1.06,2.08,0,0)],'filament',8,7)
        stem('nose flap',[(4.48,.44,.07,0,0),(4.42,.532,.27,.046,.038),(4.37,.62,.48,.055,.028),
             (4.42,.67,.59,0,0)],'cheek',7,7)
        stem('barbel',[(4.29,.46,-.64,0,0),(4.21,.6,-1,.068,.058),(4.13,.685,-1.28,.065,.042),
             (4.04,.75,-1.44,.036,.023),(3.87,.75,-1.59,0,0)],'filament',10,7)
        stem('cheek tassel',[(3.49,.8,-.56,0,0),(3.29,1.06,-.84,.08,.051),(3.13,1.22,-1.04,.11,.048),
             (3.01,1.31,-1.38,0,0)],'cheek',8,8)
    # Lips crossing the face and closing at both corners.
    for label,dz,dx,radius in [('lip',.066,0,.096),('lip',-.079,.082,.113),('mouth',.008,.105,.056)]:
        keys=[]
        for q in np.linspace(-1,1,13):
            u=abs(q);e=1-u**2
            x=4.805-1.066*u**2.2+dx*e
            z=-.172-.43*u**1.5+.038*sin(2.3*pi*u)+dz*e**.62
            y=q*(1.328-.586*u**2.6+.09*dz)
            r=radius*e**.46
            keys.append((x,y,z,r,r*.86))
        m.stem(label,keys,label,22,8,up=(0,0,1))

def crown(m):
    # Thirteen individually arched rays, their web cut away to different depths.
    heights=[3.38,4.19,4.53,4.4,4.11,3.86,3.43,3.06,2.68,2.31,1.92,1.58,1.23]
    def ray(k,t):
        b=2.93-.32*k
        h=np.interp(k,range(13),heights)
        z=height(b)-.21
        sweep=.63+.145*k
        return V(b-sweep*(.38*t+.62*t**1.72),.051*sin(k*1.6)*t**1.6,z+h*t)
    for j in range(13):
        keys=[]
        for t in [0,.09,.31,.56,.75,.92,1]:
            r=(1-t)**.73*(.096-.0016*j) if t else 0
            keys.append((*(ray(j,t)-V(0,0,.066*(1-t)**6)),r,r*.67))
        m.stem('dorsal ray',keys,'spine',9,6)
    def panel(t,v):
        k=12*v
        length=.42+.18*v+.205*abs(cos(pi*k))**4+.024*sin(k*3)
        p=ray(k,length*t)
        p[1]+=.041*sin(pi*k)*sin(pi*t)
        return p
    m.sheet('dorsal membrane',panel,lambda t,v:uv('web',t,v),4,48,.024,(0,1,0))

def trailing(m):
    # Fan rays join the oval caudal fin, the soft dorsal and anal fin.
    def tail(t,v):
        ang=(v-.5)*2.24
        scallop=.044*(.5-.5*cos(2*pi*v*14))
        x=-3.37-t*(2.927-.84*(abs(v-.5)*2)**2.35-scallop)
        z=(.31*(2*v-1))*(1-t)+t*(1.76*sin(ang)-.02*cos(pi*v*28))
        y=.025*sin(pi*t)*cos(pi*v*28)
        return V(x,y,z)
    def soft(t,v,side):
        x=-.917-2.13*v
        z=(height(x) if side>0 else profile(x)[2]-profile(x)[3])-.14
        d=1.88 if side==1 else 1.54
        bulge=sin(pi*v)**.64
        h=.34+(d-.09)*bulge-.064*sin(pi*v*14)**2
        return V(x-t*(.062+.57*sin(pi*v)+.62*v),.036*cos(28*pi*v)*sin(pi*t),side*(z+t*h))
    for key,fun in [('tail',tail),('soft dorsal',lambda t,v:soft(t,v,1)),('anal',lambda t,v:soft(t,v,-1))]:
        m.sheet(key,fun,lambda t,v:uv('soft',t,v),5,28,.048,(0,1,0))
    for s in (-1,1):
        def belly(t,v):
            return V(1.84-.74*v-t*(.77+1.16*v),s*(.45+t*(.88+.19*cos(pi*v))),
                     -1.21-t*(1.2+.66*sin(pi*v))+.05*sin(v*7*pi)*t)
        m.sheet('pelvic',belly,lambda t,v:uv('web',t,v),4,14,.042,(0,s,0))
def fans(m):
    for s in (-1,1):
        # V runs from the lower leading ray to the top trailing ray.
        def fan(t,v):
            ang=v*1.48
            z=-.78+.69*v
            x=1.94-.7*v
            back=4.5*sin(ang)-.69
            drop=3.26*cos(ang)-.78*v
            y=.86+.04*v+t*(2.18+1.66*sin(pi*v)**.66)+.36*sin(pi*t)
            return V(x-t*(back-.56*(1-t))-.3*t**3, s*(y-.32*t**3-.22*v**3*t),z-t*drop+.29*sin(pi*t)-.24*t*t)
        def screen(t,v):
            k=v*12
            span=.49+.32*v+.108*sin(pi*v)+.082*abs(cos(pi*k))**4
            p=fan(t*span,v)
            p[1]+=s*(.026*(1-cos(2*pi*k))*sin(pi*t)-.005)
            return p
        m.sheet('fan web',screen,lambda t,v:uv('fan',t*(.49+.32*v+.108*sin(pi*v)+.082*abs(cos(pi*v*12))**4),v),6,36,.016)
        for j in range(13):
            v=j/12
            keys=[]
            length=min(.998,.93+.069*sin(pi*v)+.022*sin(j*1.29))
            for t in (0,.1,.24,.43,.66,.83,.94,1):
                p=fan(t*length,v)
                r=(.111-.019*v)*(1-t)**.62 if t else 0
                keys.append((*p,r,r*.67))
            m.stem('fan ray',keys,'fanray',9,5,up=(0,1,0),
                   mapping=lambda t,w:uv('fanray',t*length,w))
        m.ball('gill socket',V(1.61,s*1.14,-.47),(.31,.232,.54),'rim',n=7,k=10)
if __name__=="__main__":
    m=Model()
    body(m);crown(m);trailing(m);fans(m)
    m.export()
