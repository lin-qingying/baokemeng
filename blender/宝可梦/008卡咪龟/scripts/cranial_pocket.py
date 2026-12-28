"""One watertight continuous head, with a real twin lip edge, roof, floor, and terminal commissures.
The mouth is not a black tube painted across the outside of a closed ball."""
import numpy as np,math
from math import sin,cos,pi,exp
from mathutils import Vector
def create_head(phi,zgrid,HP,mesh,skin,palate,tongue,lip):
 phi=np.array(sorted(set(np.round(np.r_[phi,-1.15,1.15],7))));zs=np.array(sorted(set(np.round(np.r_[zgrid,.5395,.544,.5485],7))));nm=len(phi);nk=len(zs);seam=int(np.argmin(abs(zs-.544)));corner=np.flatnonzero(abs(phi)<=1.150001);lo,hi=corner[0],corner[-1]
 vs=[];fs=[];mi=[];jaw=[];I={};L={}
 def add(q,w):vs.append(tuple(q));jaw.append(float(max(0,min(1,w))));return len(vs)-1
 def face(v,m=0):fs.append(tuple(v));mi.append(m)
 def ml(a):return .537+.005*exp(-(a/.15)**2)+.025*(min(a,1.27)/1.27)**2
 def wg(a):return max(0,cos(min(a/1.15,1)*pi/2))**.48
 for i,z in enumerate(zs):
  for j,t in enumerate(phi):
   a=abs(t);w=wg(a);delta=min(1,max(0,(z-.495)/.025))*(ml(a)-.544)*exp(-((z-.544)/.035)**2)*min(1,max(0,(1.45-a)/.28));zz=z+delta
   p=HP(t,zz);nm3=Vector((sin(t),-cos(t),0));baseweight=w*min(1,max(0,(.548-zz)/.025))
   if i!=seam or j<=lo or j>=hi:
    # An anatomically local lip rim; other parts of the face do not get this edge.
    p+=nm3*float(.00115*w*exp(-((zz-ml(a)-.0024)/.0032)**2))
    I[i,j]=add(p,baseweight);continue
   # A natural thin closed-mouth slit (widest in the fang bays); commissures merge back into the cheeks.
   gap=(.00043+.00073*exp(-((a-.82)/.20)**2))*w
   I[i,j]=add(HP(t,zz+gap)+nm3*(.0013*w),0)
   L[j]=add(HP(t,zz-gap)-nm3*(.0004*w),w)
 def lower(j):return L.get(j,I[seam,j])
 for i in range(nk-1):
  for j in range(nm):
   b=(j+1)%nm
   face((I[i,j],I[i,b], lower(b) if i+1==seam else I[i+1,b],lower(j) if i+1==seam else I[i+1,j]))
 for i in [0,nk-1]:
  cen=add(np.mean([vs[I[i,j]] for j in range(nm)],axis=0),.50 if i==0 else 0)
  for j in range(nm):face((cen,I[i,j],I[i,(j+1)%nm]))
 U=[I[seam,j] for j in corner];B=[lower(j) for j in corner]
 for sf in [.045,.12,.28,.50,.73,.90,.973]:
  up=[];dn=[]
  for j in corner:
   t=phi[j];a=abs(t);w=wg(a);z=ml(a);nm3=Vector((sin(t),-cos(t),0))
   p=HP(t,z);p-=nm3*float(sf*(.018+.063*w))
   space=w*math.sin(pi*sf)**.77
   offset=sf*(.023+.072*w)
   # Re-evaluate the actual surface at the roof/floor elevation, THEN go inwards.
   # A merely vertical extrusion from the upper beak would pierce its sloping lower lip.
   pu=HP(t,z+.0009*w*(1-sf)+.012*space)-nm3*float(offset)
   pd=HP(t,z-.0009*w*(1-sf)-.010*space)-nm3*float(offset)
   if j==lo or j==hi:
    ix=add(p,.42*w if sf==1 else 0);up.append(ix);dn.append(ix)
   else:up.append(add(pu,0));dn.append(add(pd,w))
  for h in range(len(corner)-1):
   t=(phi[corner[h]]+phi[corner[h+1]])/2
   face((U[h],U[h+1],up[h+1],up[h]),3 if sf==.045 else 1)
   face((B[h],B[h+1],dn[h+1],dn[h]),3 if sf==.045 else 2 if abs(t)<.65 and .28<=sf<=.91 else 1)
  U,B=up,dn
 for h in range(len(U)-1):
  contour=list(dict.fromkeys([U[h],U[h+1],B[h+1],B[h]]));face(contour,1)
 o=mesh('Head · 颅颊短吻口腔连续曲面',vs,fs,skin,1,1);o.data.materials.append(palate);o.data.materials.append(tongue);o.data.materials.append(lip)
 for po,k in zip(o.data.polygons,mi):po.material_index=k
 att=o.data.attributes.new('JawFlex','FLOAT','POINT');att.data.foreach_set('value',np.asarray(jaw,'f'))
 return o
