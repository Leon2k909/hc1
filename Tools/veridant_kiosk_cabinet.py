"""Weatherproof double-door service cabinet replacing the terrace's plain block."""
from riverdale_parts import box,rod,v
def build_into(m,c=(0,0),z0=0,turned=False):
    e,n=c
    def b(a,b,c,d,z,w,paint='vr_steel'):
        if turned:
            box(m,e-d,e-c,n+a,n+b,z0+z,z0+w,paint)
        else:
            box(m,e+a,e+b,n+c,n+d,z0+z,z0+w,paint)
    def point(a,b,z):
        return v(e-b,n+a,z0+z) if turned else v(e+a,n+b,z0+z)
    b(-14.5,14,-29.5,29.5,1,4,'vr_dark')
    b(-15,13.7,-30,30,4,59)
    b(-15,15,-30,30,58.8,60)
    # Separate front leaves, framed by the shell with a continuous central seam.
    for lo,hi in [(-29,-.35),(.35,29)]:
        b(13.7,14.55,lo,hi,4.8,58.1)
        # Lower louvred ventilation bank recessed behind protective rain blades.
        b(14.55,14.58,lo+3,hi-3,9,22,'vr_dark')
        for z in (10,12,14,16,18,20):
            b(14.6,14.95,lo+3,hi-3,z,z+.65)
        for z in (14,48):
            nn=lo+.7 if hi<0 else hi-.7
            b(14.55,14.95,nn-.4,nn+.4,z,z+3)
    for nn in (-2.1,2.1):
        for z in (29,36):rod(m,point(14.6,nn,z),point(15,nn,z),.28,'vr_steel',12,caps=True)
        rod(m,point(15,nn,29),point(15,nn,36),.28,'vr_steel',16,caps=True)
