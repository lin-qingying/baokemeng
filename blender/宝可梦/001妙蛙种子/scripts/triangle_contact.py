"""Independent narrow-phase triangle/triangle geometric classifier after BVH broad+primitive candidates."""
import math
import numpy as np

def intersection(a,b,eps=1e-8):
    av,bv=[np.asarray(v,dtype=np.float64) for v in a],[np.asarray(v,dtype=np.float64) for v in b]
    na=np.cross(av[1]-av[0],av[2]-av[0]);nb=np.cross(bv[1]-bv[0],bv[2]-bv[0])
    aa,bb=np.linalg.norm(na),np.linalg.norm(nb)
    if aa<1e-14 or bb<1e-14:return {'type':'degenerate','extent':0.0}
    na/=aa;nb/=bb
    dab=[na.dot(v-av[0]) for v in bv];dba=[nb.dot(v-bv[0]) for v in av]
    if min(dab)>eps or max(dab)<-eps or min(dba)>eps or max(dba)<-eps:return {'type':'separated','extent':0.0}
    line=np.cross(na,nb);ln=np.linalg.norm(line)
    if ln<1e-6:
        if max(max(abs(q) for q in dab),max(abs(q) for q in dba))>eps:return {'type':'separated','extent':0.0}
        # Convex intersection in dominant-axis projection; area reported in square metres.
        drop=max(range(3),key=lambda i:abs(na[i]));axes=[i for i in range(3) if i!=drop]
        def xy(v):return (float(v[axes[0]]),float(v[axes[1]]))
        def cross2(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        p=[xy(v) for v in av];q=[xy(v) for v in bv]
        if cross2(*q)<0:q.reverse()
        for i in range(3):
            edge=(q[i],q[(i+1)%3]);new=[]
            for j in range(len(p)):
                v,w=p[j],p[(j+1)%len(p)];dv=cross2(*edge,v);dw=cross2(*edge,w)
                if dv>=-eps*eps:new.append(v)
                if (dv<0)!=(dw<0):
                    t=dv/(dv-dw);new.append(tuple(v[k]+t*(w[k]-v[k]) for k in (0,1)))
            p=new
            if not p:break
        area=abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))))/2/max(abs(na[drop]),1e-9) if p else 0.
        return {'type':'coplanar_area' if area>eps*eps else 'touch_or_numerical','extent':area}
    line/=ln
    def cuts(v,dist):
        pts=[]
        for i in range(3):
            j=(i+1)%3;d,e=dist[i],dist[j]
            if abs(d)<=eps:pts.append(v[i])
            if d*e<0 and abs(d-e)>eps:pts.append(v[i]+(v[j]-v[i])*(d/(d-e)))
        return pts
    apts,bpts=cuts(av,dba),cuts(bv,dab)
    if not apts or not bpts:return {'type':'touch_or_numerical','extent':0.0}
    xa,xb=[line.dot(v) for v in apts],[line.dot(v) for v in bpts]
    lo,hi=max(min(xa),min(xb)),min(max(xa),max(xb))
    if hi<lo-eps:return {'type':'separated','extent':0.0}
    extent=max(0.,hi-lo)
    # Plane crosses both triangle interiors iff strict vertices on opposing sides.
    crossA=min(dba)<-eps and max(dba)>eps;crossB=min(dab)<-eps and max(dab)>eps
    p0=apts[0]+line*(lo-line.dot(apts[0]));p1=apts[0]+line*(hi-line.dot(apts[0]))
    typ='interior_crossing' if crossA and crossB and extent>eps else ('edge_contact' if extent>eps else 'touch_or_numerical')
    return {'type':typ,'extent':float(extent),'segment':[p0.tolist(),p1.tolist()]}
