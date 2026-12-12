"""Repair exposed structural end faces, glazing corners and doorway floors."""
from pathlib import Path
import json
import numpy as np

import map_kit as K
import riverdale_parts as P

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = "models/props/shared/veridant_gap_closures_v1"
OUT = ROOT / "output/veridant/map-gaps-audit-v1"


def subtract(rect, cover):
    a,b,c,d = rect
    x0,x1,y0,y1 = cover
    l,r,u,v = max(a,x0),min(b,x1),max(c,y0),min(d,y1)
    if l >= r-.001 or u >= v-.001:
        return [rect]
    return [p for p in ((a,l,c,d),(r,b,c,d),(l,r,c,u),(l,r,v,d))
            if p[1]-p[0]>.001 and p[3]-p[2]>.001]


def collect():
    import veridant_map as V
    walls, windows, solids = [], [], []
    original = {name:getattr(V,name) for name in ("wall","glazing","solid","P")}

    class DecorativeCalls:
        def __getattr__(self, name):
            return lambda *args, **kwargs: None

    def wall(model, axis, run, across, z, outward, openings=(), outside="vr_stone",
             inside="vr_concrete", reveal="vr_stone_dark", end=None, surface="default"):
        w = K.Wall(axis,run,across,z,outward)
        for center,width,bottom,top in openings:
            w.add(center,width,bottom,top,"door" if bottom<=z[0]+.5 else "window")
        walls.append((w,outside,end))
        # Collision strips describe the solid wall around intentional openings.
        temp = K.Model()
        w.build(temp,outside,inside,reveal,end,surface)
        for center,axes,size,_ in temp.boxes:
            vertices = [np.asarray(center)+sum((np.asarray(axes[i])*size[i]*s[i]/2 for i in range(3)),np.zeros(3))
                        for s in ((-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1))]
            solids.append((np.min(vertices,axis=0),np.max(vertices,axis=0),None))
        return w

    def solid(model,e0,e1,n0,n1,z0,z1,paints="vr_stone",surface="default"):
        solids.append((np.array((e0,n0,z0),float),np.array((e1,n1,z1),float),paints))

    def glazing(model,glass,axis,at,r0,r1,z0,z1,out,**kwargs):
        windows.append((axis,at,r0,r1,z0,z1,out,kwargs.get("frame","vr_steel")))

    try:
        V.wall,V.glazing,V.solid,V.P = wall,glazing,solid,DecorativeCalls()
        m,g,f = K.Model(),K.Model(),K.Model()
        V.lounge(m,g)
        V.cafe(m,g)
        V.ops(m,g,f)
        V.north_block(m,g,f)
        V.east_terrace(m,g,f)
        V.roof_terrace(m,g,f)
        V.spa(m,g)
    finally:
        for name,value in original.items():
            setattr(V,name,value)
    return walls, windows, solids


def build():
    import veridant_map as V
    walls, windows, solids = collect()
    model = K.Model()
    model.uv_source_name = "veridant_buildings"
    caps, corners, thresholds = [], [], []
    candidates = []
    for w,paint,end in walls:
        if end is not None:
            continue
        axis = 0 if w.axis=="e" else 1
        for r,sign in ((w.run[0],-1),(w.run[1],1)):
            spans = [(w.z[0],w.z[1])]
            for o in w.openings:
                if o.r0-.001<=r<=o.r1+.001:
                    spans = [(a,b) for lo,hi in spans for a,b in ((lo,min(hi,o.z0)),(max(lo,o.z1),hi)) if b>a+.001]
            for z0,z1 in spans:
                candidates.append((axis,r,sign,(*w.across,z0,z1),paint))
    for lo,hi,paints in solids:
        if not isinstance(paints,dict):
            continue
        for axis,low_name,high_name in ((0,"-e","+e"),(1,"-n","+n")):
            other = 1-axis
            for name,plane,sign in ((low_name,lo[axis],-1),(high_name,hi[axis],1)):
                if paints.get(name,paints.get("default")) is None:
                    candidates.append((axis,plane,sign,(lo[other],hi[other],lo[2],hi[2]),"vr_stone"))
    seen = set()
    for axis,plane,sign,rect,paint in candidates:
        other = 1-axis
        pieces = [rect]
        for lo,hi,_ in solids:
            beyond = lo[axis]<plane-.001 if sign<0 else hi[axis]>plane+.001
            if beyond and lo[axis]-.001<=plane<=hi[axis]+.001:
                pieces = [part for piece in pieces for part in subtract(piece,(lo[other],hi[other],lo[2],hi[2]))]
        for a,b,z0,z1 in pieces:
            key = tuple(round(float(v),3) for v in (axis,plane,a,b,z0,z1))
            if key in seen:
                continue
            seen.add(key)
            pts = [np.array((plane,r,z) if axis==0 else (r,plane,z)) for r,z in ((a,z0),(b,z0),(b,z1),(a,z1))]
            normal = np.zeros(3);normal[axis]=sign
            P.card(model,paint,pts,normal)
            caps.append({"axis":axis,"plane":float(plane),"rect":[float(v) for v in (a,b,z0,z1)]})
    for axis,at,r0,r1,z0,z1,out,paint in windows:
        # Skip the already repaired reception-side window's lower corners.
        for r,a,b in ((r0,r0-1,r0),(r1,r1,r1+1)):
            for z,c,d in ((z0,z0-1,z0),(z1,z1,z1+1)):
                if axis=="e" and abs(at+319.6)<.01 and r0==0 and r1==120 and z==z0:
                    continue
                lo,hi = ((a,at-1.5,c),(b,at+1.5,d)) if axis=="e" else ((at-1.5,a,c),(at+1.5,b,d))
                P.box(model,lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],paint)
                corners.append([axis,at,r,z])
    # The last colonnade pier stops one inch short of the lounge wall.
    P.box(model,-260,-200,-180,-179,0,112,"vr_stone")
    model.collision_box((-260,-180,0),(-200,-179,112),"default")
    doors = json.loads((ROOT/"Sources/Veridant/map-gap-repairs-v1/doorways.json").read_text())
    for pair in doors:
        center=np.asarray(pair["center"],float)
        span=pair["width"]
        x,y,z=center
        e,n=-y,x
        if pair["axis"]=="y":
            lo,hi=(e-span/2,n-8,z+.025),(e+span/2,n+8,z+.025)
        else:
            lo,hi=(e-8,n-span/2,z+.025),(e+8,n+span/2,z+.025)
        # The reception already has its own flush stone threshold asset.
        if pair["name"]=="Reception glazed door":
            continue
        P.card(model,"vr_floor",[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),
                                 (hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2])],(0,0,1))
        model.collision_box((lo[0],lo[1],z-.5),(hi[0],hi[1],z),"default")
        thresholds.append(pair)
    V.configure(model)
    assert all(np.isfinite(pts).all() for rows in model.polygons.values() for pts,_ in rows)
    triangles=K.write_model(OUT/"stage"/RESOURCE,RESOURCE,"closures",model)
    report={"wall_specs":len(walls),"window_specs":len(windows),"caps":caps,
            "window_corners":corners,"thresholds":thresholds,"triangles":triangles}
    (OUT/"geometry-audit.json").write_text(json.dumps(report,indent=2))
    print({key:len(value) if isinstance(value,list) else value for key,value in report.items()})


def scene_objects(ids):
    key="veridant/structural-gap-closures"
    model=RESOURCE+"/closures.vmdl"
    return [K.game_object(ids,"Veridant wall ends, frame corners and flush thresholds",key,
        components=[K.component(ids,"Sandbox.ModelRenderer",key+"/renderer",Model=model),
                    K.component(ids,"Sandbox.ModelCollider",key+"/collider",Model=model,Static=True)])]


if __name__=="__main__":
    build()
