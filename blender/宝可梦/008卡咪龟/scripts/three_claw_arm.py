"""Shoulder-to-palm continuous cage with three true distal openings and triangular keratin tips."""
import numpy as np
from scipy.spatial import Delaunay
from mathutils import Vector
from math import sin,cos,pi,exp
def build_arm(sg,e,mesh,skin,white):
 fwd=Vector((sg*.937,-.349,-.012)).normalized();lat=Vector((sg*.348,.937,0)).normalized();up=Vector((0,0,1))
 A=[(.131,.039,.478,.039,.041),(.150,.030,.482,.055,.055),(.170,.015,.488,.064,.063),(.191,-.004,.495,.073,.068),(.218,-.020,.501,.079,.073),(.246,-.031,.507,.081,.073),(.274,-.045,.511,.079,.070),(.298,-.054,.513,.076,.066),(.317,-.063,.513,.071,.062),(.332,-.069,.512,.067,.058),(.345,-.074,.512,.063,.052),(.352,-.077,.512,.060,.048)]
 def step(v):
  v=max(0,min(1,v));return v*v*(3-2*v)
 # Arms reach forward at the elbow, then spread laterally into a broad distal palm.
 # This moves the fist itself closer to the viewer; the camera stays fixed.
 A=[(x+.024*step((x-.20)/.15),y-.086*step((x-.153)/.202),z-.031*step((x-.152)/.170),rx*(1+.19*exp(-((x-.311)/.084)**2)),rz*(1+.19*exp(-((x-.305)/.079)**2))) for x,y,z,rx,rz in A]
 N=32;vs=[];fs=[];mids=[]
 def add(p):vs.append(tuple(p));return len(vs)-1
 def face(p,mi=0):fs.append(tuple(p));mids.append(mi)
 def bridge(a,b,mi=0):
  for i in range(len(a)):face((a[i],a[(i+1)%len(a)],b[(i+1)%len(a)],b[i]),mi)
 for j,(x,y,z,rx,rz) in enumerate(A):
  cyc=[add(Vector((sg*x,y,z))+lat*float(rx*cos(t))+up*float(rz*sin(t))) for t in np.linspace(0,2*pi,N,endpoint=False)]
  if j:bridge(old,cyc)
  else:
   ix=add(Vector((sg*x,y,z))-fwd*.003)
   for i in range(N):face((ix,cyc[(i+1)%N],cyc[i]))
  old=cyc
 P=Vector((sg*A[-1][0],A[-1][1],A[-1][2]));wx,hz=A[-1][3:]
 uv=np.array([(wx*cos(t),hz*sin(t)) for t in np.linspace(0,2*pi,N,endpoint=False)]).tolist();idx=list(old)
 # centers, radius, and splay vectors in the palm's frontal plane
 digits=[(-.030,-.012,.0185,.0140,-.60,-.23),(.001,.024,.0192,.0145,-.05,.22),(.030,-.012,.0182,.0140,.65,-.24)]
 holes=[];nH=12
 def lift(u,v):return .014*max(0,1-(u/wx)**2-(v/hz)**2)
 def point(u,v):return P+lat*float(u)+up*float(v)+fwd*float(lift(u,v))
 for cu,cv,ru,rv,sl,uz in digits:
  loop=[]
  for t in np.linspace(0,2*pi,nH,endpoint=False):
   q=(cu+ru*cos(t),cv+rv*sin(t));loop.append(len(uv));uv.append(q);idx.append(add(point(*q)))
  holes.append(loop)
 for u in np.arange(-.049,.052,.009):
  for v in np.arange(-.037,.039,.008):
   if (u/wx)**2+(v/hz)**2>.75 or any(((u-a)/rx)**2+((v-b)/rz)**2<1.40 for a,b,rx,rz,_,_ in digits):continue
   uv.append((u,v));idx.append(add(point(u,v)))
 xy=np.array(uv);D=Delaunay(xy)
 for tri in D.simplices:
  u,v=xy[tri].mean(0)
  if any(((u-a)/rx)**2+((v-b)/rz)**2<.948 for a,b,rx,rz,_,_ in digits):continue
  face([idx[i] for i in tri])
 for j,((cu,cv,ru,rv,sl,uz),hh) in enumerate(zip(digits,holes)):
  prev=[idx[i] for i in hh];cen=point(cu,cv);direction=(fwd+lat*sl+up*uz).normalized()
  # nail follows the tip of a real, fleshy pad; the root line is a local change in curvature and material.
  for step,r,mi in [(.002,1.005,0),(.0045,1.00,0),(.006,.97,1),(.011,.91,1),(.019,.71,1),(.029,.40,1),(.037,.070,1)]:
   cc=cen+direction*step-up*float(.0018*(step/.043)**2)
   zz=[]
   for t in np.linspace(0,2*pi,nH,endpoint=False):
    vv=sin(t);q=cc+lat*float(ru*r*cos(t))+up*float(rv*r*vv*(.78 if mi and vv<0 else 1.))
    zz.append(add(q))
   bridge(prev,zz,mi);prev=zz
  ix=add(cen+direction*.0385-up*.0019)
  for i in range(nH):face((ix,prev[i],prev[(i+1)%nH]),1)
 ob=mesh('Arm.'+e+' · 肩前掌三爪共面环',vs,fs,skin,2,1);ob.data.materials.append(white)
 for po,m in zip(ob.data.polygons,mids):po.material_index=m
 return ob
