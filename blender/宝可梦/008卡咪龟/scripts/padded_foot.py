"""Closed editable quad paw. Forefoot/grid heel and three soft digits share one manifold with the shin."""
import numpy as np
from math import sin,cos,pi,sqrt,exp,atan2
def build_paw(sg,e,mesh,skin):
 nx,ny=20,12
 xmin,xmax=2,18;ymin,ymax=1,9
 vs=[];fs=[];top={};bot={};local={};ang=.27
 def vtx(p):
  x,y,z=p
  vs.append((sg*(.200+x*cos(ang)-y*sin(ang)),.001+x*sin(ang)+y*cos(ang),z));return len(vs)-1
 def ga(x,c,w):return exp(-((x-c)/w)**2)
 def g(i,j):
  u=(2*i/nx-1);v=j/ny
  # Three low, rounded forward lobes, with a shallow concave web between adjacent digits. Outer corners round back.
  pads=ga(u,-.65,.222)+ga(u,0,.22)+ga(u,.65,.222)
  groove=ga(abs(u),.34,.115)
  rx=.056+.031*sin(pi*min(.98,v)*.73);x=rx*u
  back=.068-.022*abs(u)**2.5
  front=-.092-.030*pads+.016*groove+.031*abs(u)**5
  y=back+(-.093-back)*v+(front+.093)*max(0,(v-.51)/.49)**2
  # Dorsal surface separates the ankle/heel, instep and the three padded toes.
  dome=max(0,1-abs(u)**2.7)**.62
  z=.016+.036*dome*(.74+.26*sin(pi*v))+.015*dome*ga(v,.43,.31)
  z+=.016*ga(v,.885,.10)*pads-.014*ga(v,.90,.095)*groove
  # toe crowns slope down into rounded tips; heel stays padded rather than ending in a planar cap
  z-=.018*dome*ga(v,1,.105)+.009*dome*ga(v,0,.13)
  sole=.001+.004*abs(u)**3+.003*ga(v,0,.12)+.002*ga(v,1,.13)
  return x,y,z,sole
 for j in range(ny+1):
  for i in range(nx+1):
   x,y,z,sole=g(i,j);local[(i,j)]=(x,y,z)
   bot[i,j]=vtx((x*.98,y*.978,sole))
   if not (xmin<i<xmax and ymin<j<ymax):top[i,j]=vtx((x,y,z))
 for j in range(ny):
  for i in range(nx):
   fs.append((bot[i,j],bot[i,j+1],bot[i+1,j+1],bot[i+1,j]))
   if not (xmin<=i<xmax and ymin<=j<ymax):
    fs.append((top[i,j],top[i+1,j],top[i+1,j+1],top[i,j+1]))
 def perimeter(x0,x1,y0,y1):
  return [(i,y0) for i in range(x0,x1)]+[(x1,j) for j in range(y0,y1)]+[(i,y1) for i in range(x1,x0,-1)]+[(x0,j) for j in range(y1,y0,-1)]
 outer=perimeter(0,nx,0,ny);a=[bot[k] for k in outer]
 # Sole bevel and upper rim create rounded toepads and heel even against a neutral background. Not flared-cut cylinders.
 for h,ex in [(.19,1.019),(.54,1.029),(.84,1.017),(1,1)]:
  b=[]
  for k in outer:
   x,y,z,sl=g(*k);b.append(top[k] if h==1 else vtx((x*ex,y*(ex*.99),sl+h*(z-sl))))
  fs +=[(a[t],a[(t+1)%len(a)],b[(t+1)%len(b)],b[t]) for t in range(len(a))];a=b
 inner=perimeter(xmin,xmax,ymin,ymax);a=[top[k] for k in inner];P=np.array([local[k] for k in inner]);yc=(P[:,1].max()+P[:,1].min())/2
 theta=np.array([atan2((ymin+ymax-2*j)/(ymax-ymin)*.054,(2*i-xmin-xmax)/(xmax-xmin)*.063) for i,j in inner])
 # rounded Achilles, narrowing ankle then pear-like outward thigh. Connected by the actual instep opening.
 rings=[(.064,.069,.062,.000,.003),(.078,.069,.061,-.003,.006),(.096,.069,.063,-.008,.008),(.117,.073,.067,-.014,.009),(.143,.079,.076,-.023,.011),(.173,.079,.078,-.038,.016),(.200,.073,.072,-.053,.018),(.229,.060,.062,-.065,.020),(.250,.040,.045,-.071,.018),(.263,.014,.019,-.073,.017)]
 for zz,rx,ry,xx,yy in rings:
  b=[vtx((xx+rx*cos(t),yy+ry*sin(t),zz)) for t in theta];fs +=[(a[t],a[(t+1)%len(a)],b[(t+1)%len(b)],b[t]) for t in range(len(a))];a=b
 ix=vtx((-.073,.017,.265));fs +=[(a[t],a[(t+1)%len(a)],ix) for t in range(len(a))]
 return mesh('Leg.'+e+' · 连续髋踝与三趾掌垫',vs,fs,skin,2,1)
