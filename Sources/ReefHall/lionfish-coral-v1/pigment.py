"""Procedural markings painted in the parameterisation of each lionfish surface."""
from shoal import *
from PIL import Image
from numpy import sin, cos, abs, sqrt, clip, exp, pi
rng=np.random.default_rng(427)
def C(h):
    return np.array(tuple(bytes.fromhex(h)),np.float32)
def col(a):
    return C(a) if isinstance(a,str) else a
def fade(a,b,x):
    t=clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def blend(a,b,mask):
    return col(a)+(col(b)-col(a))*np.asarray(mask)[...,None]
def dist(t):return abs((t+.5)%1-.5)
def scale(rgb,m):return col(rgb)*np.asarray(m)[...,None]
def disc(r,radius):return fade(radius+.03,radius-.035,r)
def noise(u,v):
    return (.47*sin(27*u+sin(v*19)*2.2)*sin(31*v+cos(u*13))
        +.25*sin(62*u+2*sin(43*v)+.5)*sin(91*v+sin(56*u))
        +.16*sin(188*u+sin(v*112))*sin(v*161+sin(u*145))
        +.07*sin(u*401+v*293)*sin(v*517))
def natural(c,u,v,grain=3.5):
    return np.clip(c*(1+.053*noise(u*1.4,v*1.8))[...,None]+rng.normal(0,grain,u.shape)[...,None],4,249)
# Cream over russet with thin pinstripes running through the pale bars.
def bands(phase,v,speckle=0):
    d=dist(phase)
    w=.213+.046*sin(phase*3+v*4.6)+.037*cos(8*v+phase)+.015*speckle
    cream=blend('ffeacc','e7ba96',fade(.23,.05,v))
    wine=blend('902426','e0572b',.53+.33*cos(phase*2.18)+.14*sin(v*13))
    wine=blend(wine,'5a1820',.68*fade(.081,.005,abs(d-w+.023)))
    c=blend(cream,wine,fade(w+.018,w-.011,d))
    c=blend(c,'a03727',.84*fade(.06,.023,.5-d))
    return blend(c,'ffbd82',.32*fade(.023,.002,abs(d-w-.039)))
def scales(u,v):
    # Offset rows of rounded scales. One broad highlight and a small shaded edge.
    a=abs((u+.5*(np.floor(v)%2))%1-.5)
    b=(v%1)-.5
    k=(a*a*2.9+(b+.3)**2)
    return 1+.058*exp(-((k-.39)*7)**2)-.114*exp(-((k-.62)*12)**2)+.028*cos(a*pi)
def flank(u,v):
    x=-3.85+8.76*u
    h=-cos(pi*v)
    n=noise(u*1.45,v)
    q=.86*x+.36*h+.27*cos(1.86*x+3*h)+.09*sin(3.7*x-4*h)+.063*n
    c=bands(q,v,n)
    # Broken, radiating stripes wrapping around the eye and cheek.
    a=np.arctan2((h-.43)*1.5,x-3.58)
    d=np.hypot(h-.43,x-3.58)
    face=bands(a*1.78+d*.56+.2*cos(3*a)+.064*n,v,n)
    mask=fade(2.55,2.92,x+.13*h)
    c=blend(c,face,mask)
    c=blend(c,'662323',.44*fade(.71,.99,v))
    c=blend(c,'fff1d9',.38*fade(.29,.015,v))
    c=blend(c,'441622',.87*fade(.46,.23,d))
    c=blend(c,'731b17',.54*fade(4.25,4.84,x))
    c=scale(c,1+(scales(54*u,29*v+.12*sin(16*u))-1)*fade(4.77,2.46,x))
    c=blend(c,'f6bf88',.44*fade(.028,.004,abs(h-.17-.08*sin(x*1.13))))
    return natural(c,u,v)
def gill(u,v):
    n=noise(u,v)
    p=2.4*u+.67*cos(v*3.6)+.25*sin(4*v+4*u)+.057*n
    c=bands(p,v,n)
    c=blend(c,'54201b',.63*fade(.8,.97,u))
    c=blend(c,'ffddb0',.96*fade(.96,.984,u))
    c=scale(c,scales(13*u,17*v))
    return natural(c,u,v)
def iris(u,v):
    r=sin(pi*u)
    a=v*2*pi
    rays=.5+.23*sin(55*a+10*r)+.17*sin(113*a+4*r)+.1*cos(28*a)
    c=blend('682919','ffb34c',rays)
    c=blend(c,'f6d78b',.8*fade(.058,.012,abs(r-.722)))
    c=blend(c,'211620',fade(.84,.94,r))
    c=blend(c,'ffbd55',fade(.013,.004,abs(r-.854)))
    pupil=blend('06111c','283648',fade(-.8,1,sin(a)*r)*.7)
    c=blend(c,pupil,fade(.687,.64,r))
    return blend(c,'20131a',fade(.51,.38,u))
def fins(u,v,kind):
    if kind in ('spine','fanray','filament'):
        p={'spine':4.3,'fanray':5.5,'filament':3.3}[kind]*u+.044*sin(v*2*pi)
        c=bands(p,u)
        c=blend(c,'f9d5ad',.78*fade(.82,1,u))
        c=scale(c,1+.1*cos(v*2*pi))
        return natural(c,u,v,1.4)
    # Pigment collects on ribs and at the root, the outer skirt stays pearly.
    n=noise(u,v)
    count=14 if kind=='soft' else 12
    t=count*v
    rid=dist(t)
    if kind=='fan':
        h=.49+.32*v+.108*sin(pi*v)+.082*abs(cos(pi*t))**4
        q=u/h
        p=3.86*u+.17*cos(6*v)+.075*n-.059*cos(2*pi*t)
        c=bands(p,v,n)
        c=blend(c,'f7cda1',.36*fade(.29,.85,q))
        c=blend(c,'652128',.39*fade(.16,.02,rid))
        c=blend(c,'ffdea8',.36*fade(.05,.004,rid))
        c=blend(c,'51121e',.55*fade(.87,1,q))
        c=blend(c,'ffddc7',.92*fade(.96,1,q))
        spots=np.hypot((rid-.46)*1.8,dist(q*4-.4+.09*sin(v*8)))
        c=blend(c,'351927',fade(.202,.11,spots)*fade(.24,.55,q))
    elif kind=='soft':
        q=u
        c=blend('c87553','f8dfbe',fade(.02,.5,u))
        c=blend(c,'ffeece',.81*fade(.125,.012,rid))
        c=blend(c,'8a3326',.48*fade(.045,.004,rid))
        c=blend(c,'b03d2c',.82*fade(.3,.12,dist(u*5-.14+.09*cos(v*13)))*fade(.5,.1,u))
        dx=dist(t+.46+.075*cos(61*u+v*30))
        dy=dist(6.55*u+.18*cos(v*16)+.08*sin(t*4.1))
        radius=.205+.042*cos(v*32+u*13)+.031*cos(v*51+31*u)
        c=blend(c,'421f25',fade(radius+.02,radius-.04,np.hypot(dx,dy))*fade(.13,.26,u))
        c=blend(c,'78262c',.82*fade(.90,.96,u))
        c=blend(c,'fff0d0',.97*fade(.96,.991,u))
    else:
        q=u
        p=2.42*u+.119*cos(pi*t*2)+.81*v+.069*n+.23*sin(v*9)
        c=bands(p,v,n)
        c=blend(c,'511625',.64*fade(.91,1,u))
        c=blend(c,'ffcea5',.75*fade(.965,1,u))
    c=scale(c,.94+.078*cos(2*pi*t)+.029*sin(10*pi*t))
    return natural(c,u,v,2.7)
def sample(box,u,v):
    if box=='flank':return flank(u,v)
    if box=='gill':return gill(u,v)
    if box=='iris':return iris(u,v)
    if box in ('soft','fan','fanray','filament','web','spine'):return fins(u,v,box)
    if box=='cheek':return natural(bands(2.27*u+.11*sin(2*pi*v),v),u,v)
    if box=='lip':
        return natural(blend('641f29','df8b68',.28+.39*sin(pi*u)**2+.22*cos(15*pi*u)+.07*sin(v*8)),u,v)
    if box=='rim':return natural(blend('431824','b84829',.49+.27*sin(v*pi*4)+.18*sin(u*19)),u,v)
    val={'mouth':'260e18','dark':'301823','ivory':'fff8e7','rust':'983529','ochre':'c27544'}[box]
    return np.broadcast_to(C(val),u.shape+(3,))
def paint():
    a=np.full((2048,4096,3),[122,42,37],np.uint8)
    for name,(l,b,r,t) in boxes.items():
        pad=min(12,l,b,4096-r,2048-t)
        for start in range(b-pad,t+pad,64):
            stop=min(t+pad,start+64)
            v,u=np.mgrid[start:stop,l-pad:r+pad].astype('f')
            u=clip((u-l+.5)/(r-l),0,1)
            v=clip((v-b+.5)/(t-b),0,1)
            a[start:stop,l-pad:r+pad]=clip(sample(name,u,v),0,255).astype('uint8')
    Image.fromarray(a[::-1]).save(OUT/(NAME+'_color.png'),compress_level=4)
    print("Wrote",NAME,"colour map")
if __name__=='__main__':paint()
