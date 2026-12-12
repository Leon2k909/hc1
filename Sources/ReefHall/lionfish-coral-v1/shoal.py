"""Closed lofts and double-sided fin membranes. Local coordinates are inches, X forward, Z up."""
from pathlib import Path
import json,math,sys
import numpy as np
from math import sin,cos,pi,sqrt
from scipy.interpolate import PchipInterpolator
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
SRC=Path(r"C:\sbox-projects\hc1\forked-shooter-main")
ASSET=Path("Assets/models/maps/reefhall/fauna")
OUT=BASE/ASSET
NAME="lionfish_coral"
OUT.mkdir(parents=True,exist_ok=True)
V=lambda *args:np.array(args,dtype=float)
def unit(p):
    return p/np.linalg.norm(p)
def curve(points):
    return PchipInterpolator(np.linspace(0,1,len(points)),points,axis=0)
# Each block is in atlas pixels, origin at lower left.
boxes={
    'flank':(18,18,1950,1040),'gill':(16,1080,790,2028),
    'iris':(830,1080,1430,1680),'filament':(1460,1080,1990,1660),
    'fan':(2051,18,2371,1504),'fanray':(2051,1544,2371,1998),
    'web':(2420,18,4078,834),'soft':(2420,866,4078,1730),
    'spine':(2420,1770,4078,2028)
}
for i,n in enumerate(['lip','mouth','rim','ochre','ivory','rust','cheek','dark']):
    boxes[n]=(830+149*i,1720,950+149*i,2028)
def uv(box,u,v):
    x,y,a,b=boxes[box]
    return ((x+u*(a-x))/4096,(y+v*(b-y))/2048)

class Model:
    def __init__(self):
        self.pos=[];self.faces=[];self.tc=[];self.parts=[]
    def add(self,label,pos,faces,tex):
        p=np.array(pos)
        f=np.array(faces)
        tex=np.array(tex)
        a,b,c=(p[f[:,i]] for i in range(3))
        vol=np.sum((a-p.mean(0))*np.cross(b-a,c-a))/6
        if vol<0:
            f=f[:,::-1]
            tex=tex[:,::-1]
        assert abs(vol)>1.e-9,(label,vol)
        self.parts.append((label,len(self.pos),len(pos),len(faces)))
        self.faces.extend(f+len(self.pos));self.pos.extend(p);self.tc.extend(tex)
    def loft(self,name,N,K,point,st):
        pts=[];fs=[];tex=[]
        rows=[]
        for i in range(N+1):
            row=[]
            for j in range(1 if i in (0,N) else K):
                row.append(len(pts));pts.append(point(i/N,2*pi*j/K))
            rows.append(row)
        for i in range(N):
            for j in range(K):
                path=[];uvlist=[]
                for h,k in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]:
                    row=rows[h]
                    vid=row[k%len(row)]
                    if vid not in path:
                        path.append(vid)
                        uvlist.append(st(h/N,(k if len(row)>1 else j+.5)/K))
                for q in range(1,len(path)-1):
                    fs.append((path[0],path[q],path[q+1]))
                    tex.append((uvlist[0],uvlist[q],uvlist[q+1]))
        self.add(name,pts,fs,tex)
    def stem(self,name,keys,box,steps=9,sides=8,up=(0,1,0),mapping=None):
        k=curve(keys)
        frames=[]
        for t in np.linspace(0,1,steps+1):
            r=k(t)
            d=unit(k(min(t+.012,1))[:3]-k(max(t-.012,0))[:3])
            a=np.cross(d,up)
            if np.linalg.norm(a)<.04:a=np.cross(d,(0,0,1))
            a=unit(a)
            if frames and a@frames[-1][1]<0:a=-a
            b=unit(np.cross(d,a))
            frames.append((r,a,b))
        def point(t,angle):
            r,a,b=frames[round(t*steps)]
            return r[:3]+a*(r[3]*cos(angle))+b*(r[-1]*sin(angle))
        self.loft(name,steps,sides,point,mapping or (lambda t,v:uv(box,t,v)))
    def ball(self,name,center,r,box,axis=(1,0,0),up=(0,0,1),n=9,k=14):
        d=unit(V(*axis));a=unit(np.cross(up,d));b=np.cross(d,a)
        def point(t,angle):
            return center-d*r[0]*cos(t*pi)+(a*r[1]*cos(angle)+b*r[2]*sin(angle))*sin(t*pi)
        self.loft(name,n,k,point,lambda t,v:uv(box,t,v))
    def sheet(self,name,path,st,ns,nc,thick,normal=None):
        # Two surfaces sharing a continuous, scalloped perimeter.
        pos=[];faces=[];tt=[];ids={}
        for side in (1,-1):
            for i in range(ns+1):
                for j in range(nc+1):
                    u=i/ns; v=j/nc
                    if side<0 and (i==0 or i==ns or j==0 or j==nc):
                        ids[side,i,j]=ids[1,i,j];continue
                    p=V(*path(u,v))
                    if 0<i<ns and 0<j<nc:
                        if normal is None:
                            a=path(u+.001,v)-path(u-.001,v)
                            b=path(u,v+.001)-path(u,v-.001)
                            no=unit(np.cross(a,b))
                        else:no=V(*normal)
                        p+=side*no*thick*(sin(pi*u)*sin(pi*v))**.54
                    ids[side,i,j]=len(pos); pos.append(p)
            for i in range(ns):
                for j in range(nc):
                    qu=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                    if (i==0 and j==nc-1) or (j==0 and i==ns-1):
                        qu=qu[1:]+qu[:1]
                    if side<0:qu=[qu[0],qu[3],qu[2],qu[1]]
                    for idx in ((0,1,2),(0,2,3)):
                        faces.append([ids[side,*qu[k]] for k in idx])
                        tt.append([st(qu[k][0]/ns,qu[k][1]/nc) for k in idx])
        self.add(name,pos,faces,tt)
    def export(self):
        p=np.array(self.pos).round(6);f=np.array(self.faces)
        uv=np.array(self.tc)
        a,b,c=(p[f[:,i]] for i in range(3))
        cross=np.cross(b-a,c-a);areas=np.linalg.norm(cross,axis=1)
        assert np.isfinite(p).all() and np.all(areas>1.e-10)
        n=np.zeros_like(p)
        for i in range(3):np.add.at(n,f[:,i],cross)
        n/=np.linalg.norm(n,axis=1)[:,None]
        assert np.isfinite(n).all()
        edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
        assert (np.unique(edges,axis=0,return_counts=True)[1]==2).all()
        assert uv.min()>0 and uv.max()<1
        tex=[];tu={};refs=[]
        for corners in uv.round(7):
            ids=[]
            for xy in corners:
                k=tuple(xy)
                if k not in tu:
                    tex.append(k);tu[k]=len(tex)
                ids.append(tu[k])
            refs.append(ids)
        # The vertex shader uses U as a movement weight only on the pectoral fans.
        weights=np.zeros(len(p));per=np.zeros(len(p),bool)
        for name,j,count,_ in self.parts:
            if name.startswith('fan'): per[j:j+count]=True
        for j in range(3):
            u=uv[:,j,0]
            mismatch=np.where(per[f[:,j]]!=((u>=.5)&(u<.58)))[0]
            assert not len(mismatch), (p[f[mismatch[:4],j]],u[mismatch[:4]])
            weights[f[:,j]]=u
        out=['# Reef Hall | Coral lionfish','mtllib '+NAME+'.mtl','o '+NAME]
        out+=['v %.6f %.6f %.6f'%(y,z,x) for x,y,z in p]
        out+=['vt %.7f %.7f'%pair for pair in tex]
        out+=['vn %.7f %.7f %.7f'%(y,z,x) for x,y,z in n]
        out+=['usemtl '+NAME]
        out+=['f '+' '.join(f'{idx+1}/{vt}/{idx+1}' for idx,vt in zip(tr,ref)) for tr,ref in zip(f,refs)]
        (OUT/(NAME+'.obj')).write_text('\n'.join(out)+'\n',encoding='ascii')
        (OUT/(NAME+'.mtl')).write_text(f'newmtl {NAME}\nKd 1 1 1\nmap_Kd {NAME}_color.png\n')
        sys.path.insert(0,str(SRC/'Tools'))
        import reefhall_fauna as fauna
        from types import SimpleNamespace
        model=SimpleNamespace(positions=p,roles=np.where(per,'pectoral','body'),uvs=[(v,.5) for v in weights])
        params=fauna.shader_params('lionfish',model)
        reach=fauna.reach('lionfish',model,params)
        original=json.loads((SRC/ASSET/'fauna_species.json').read_text())['lionfish']
        info=dict(length=float(np.ptp(p[:,0])),nose=float(p[:,0].max()),reach=reach[0],up=reach[1])
        print(len(f),'triangles',len(p),'vertices',len(self.parts),'components',flush=True)
        print("Original",original,"Variant",info,flush=True)
        print("Bounds",p.min(axis=0),p.max(axis=0),flush=True)
        fauna.write_vmat(OUT/(NAME+'.vmat'),NAME,params,.5)
        fauna.write_vmdl(OUT/(NAME+'.vmdl'),NAME)
        (BASE/'measurements.json').write_text(json.dumps(dict(vertices=len(p),triangles=len(f),components=self.parts,original=original,variant=info,swim=params),indent=2))
