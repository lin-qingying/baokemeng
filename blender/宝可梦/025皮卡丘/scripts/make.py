# Blender 4.3 -- Pikachu #0025. All points and surfaces are constructed here.
import bpy, math, os, json, sys, struct, mathutils, bmesh
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import Image
from mathutils import Vector, Matrix
from math import sin,cos,pi,exp,sqrt
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O=os.path.join(D,'renders'); W=os.path.join(D,'work'); os.makedirs(os.path.join(D,'exports'),exist_ok=True); os.makedirs(O,exist_ok=True);os.makedirs(W,exist_ok=True)
FAST='--final' not in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='METERS'; sc.unit_settings.scale_length=1
P=bpy.data.collections.new('0025 · Pikachu');sc.collection.children.link(P)
G=bpy.data.collections.new('Presentation · not exported');sc.collection.children.link(G)
def colmove(o,c):
 for cc in list(o.users_collection): cc.objects.unlink(o)
 c.objects.link(o)
def lin(h):
 x=int(h,16)/255.;return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
def mat(name,he,rough=.88):
 m=bpy.data.materials.new(name);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF'); color=tuple(lin(he[i:i+2]) for i in [0,2,4])+(1.,)
 b.inputs['Base Color'].default_value=color;b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.13
 m.diffuse_color=color;return m
SUN='FFDA60'; CHAR='252323'; BROWN='996039'
yellow=mat('Coat | warm yellow',SUN); dark=mat('Ear | charcoal',CHAR); brown=mat('Tail | ochre brown',BROWN); black=mat('Nose | soft black','292523')
mouth=mat('Smile | umber','754B30')
# Body map: smooth flat pigmentation, not image-projected artwork. Pixel origin bottom-left (UV).
def bodypaint():
 w,h=3072,2048
 t=(np.arange(w)+.5)/w*(2*pi)-pi
 z=(np.arange(h)+.5)/h*.31+.018
 T,Z=np.meshgrid(t.astype('f'),z.astype('f')); ar=np.zeros((h,w,3),dtype='f')+list(bytes.fromhex(SUN))
 def fill(coverage,co):
  nonlocal ar
  f=np.asarray(coverage).clip(0,1)[...,None]
  ar += (np.array(list(bytes.fromhex(co)))-ar)*f
 def ellipse(x,y,wx,wy,col,ang=0):
  X=x*cos(ang)+y*sin(ang); Y=-x*sin(ang)+y*cos(ang)
  fill(np.clip((1-np.sqrt((X/wx)**2+(Y/wy)**2))*90+.5,0,1),col)
 # two arcing, tapered dorsal markings, crossing UV seam; very slight asymmetry seen in markings
 a=np.pi-np.abs(T)
 for center,span,hh in [(0.162,1.39,.0103),(.122,1.46,.0116)]:
  u=a/span
  cz=center-.0120*(u**1.5)+.0018*np.sin(2*T)
  thick=hh*np.maximum(0,1-u**2.15)**.70
  coverage=np.minimum((span-a)/.003+.5,(thick-np.abs(Z-cz))/.00022+.5);fill(coverage,'98663D')
 # cheek circles following the cheek's tangent; no embossing, fur or outline
 for s in (-1,1):
  x=(T-s*1.061)*.089;y=Z-.2226
  ellipse(x,y,.0247,.0238,'EF5145',s*.098)
 # eyes flat black, warm fine iris crescent and a single stock white catchlight
 for s in (-1,1):
  x=(T-s*.584)*.085; y=Z-.2598
  ang=-s*.09;X=x*cos(ang)+y*sin(ang);Y=-x*sin(ang)+y*cos(ang)
  rx,rz=.01785,.0182
  rr=np.sqrt((X/rx)**2+(Y/rz)**2)
  coverage=np.clip((1-rr)*87+.5,0,1)
  fill(coverage,'201E1B')
  # Deep graphite brown low-contrast gradient in the lower iris; no thick ring/border.
  lower=np.clip((-.0006-Y)/.013,0,1)
  inner=np.clip((.966-rr)*87+.5,0,1)
  crescent=np.clip((np.sqrt((X/(rx*.91))**2+((Y-.0031)/(rz*.84))**2)-1)*13+.5,0,1)
  fill(lower*inner*crescent,'5C4D36')
  ellipse(x+.0058,y-.0071,.00525,.0053,'FFFDF8',-.25)
 im=Image.fromarray(np.uint8(np.clip(ar[::-1],0,255)+.0),'RGB')
 path=os.path.join(W,'coat.png');im.save(path);return path
co=mat('Coat | registered face and dorsal pigmentation',SUN)
im=bpy.data.images.load(bodypaint());im.name='Pikachu · coat, eyes and dorsal markings';im.pack()
tex=co.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;co.node_tree.links.new(tex.outputs['Color'],co.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
# Coordinate units for modeling functions: millimetres; stored Blender coordinates are metres.
def mm(v):return tuple(c*.001 for c in v)
objs=[];weightfx={}
def mesh(name,vs,fs,mats=(yellow,),mi=None,uv=None,weight=None):
 me=bpy.data.meshes.new(name);me.from_pydata([mm(p) for p in vs],[],fs);me.update();o=bpy.data.objects.new(name,me);P.objects.link(o)
 for m in mats:me.materials.append(m)
 if uv:
  layer=me.uv_layers.new(name='PigmentUV')
  for face,c in zip(me.polygons,uv):
   for ii,v in zip(face.loop_indices,c):layer.data[ii].uv=v
 for p in me.polygons:
  p.use_smooth=True
  if mi is not None:p.material_index=mi[p.index]
 # consistent outward normals without rebuilding mesh or stored UV.
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 objs.append(o);weightfx[o.name]=weight;return o
def sat(x):return min(1.,max(0.,x))
def ease(a,b,x):
 q=sat((x-a)/(b-a));return q*q*(3-2*q)
def mix(dic):return {k:float(v) for k,v in dic.items() if v>.00001}
def one(k):return lambda p:{k:1.}
def profile(rows):
 rows=np.array(rows);return [PchipInterpolator(rows[:,0],rows[:,i],extrapolate=False) for i in range(1,rows.shape[1])]
def interp(fs,t):return [float(f(t)) for f in fs]
# Circumferential cranio-thoracic rings. Front muzzle/chin, nape, haunches are independently shaped.
prof=profile([
 (23,1,11,13),(25,37,-4,33),(29,64,-18,50),(35,84,-30,65),(44,95,-37,76),(57,100.5,-44,85),(71,99.8,-48,89),(88,96,-50,90),(111,88.8,-52.2,88.2),(130,84.0,-54.4,83.1),(148,80.8,-58.5,77.4),(158,79.6,-63.0,73.4),(166,80.1,-67.3,70.8),(174,82.5,-72.1,68.1),(183,85.7,-77.8,66.2),(193,89,-84.0,66.0),(208,92.0,-89.0,67.8),(226,92.0,-91.2,69.0),(247,89.4,-87.8,68.2),(267,83.5,-79.3,64.2),(284,73.6,-67.3,58.1),(298,59.2,-53.8,48.5),(309,41,-38.4,35.0),(316,22,-23.4,21.0),(319,1,-2,1)
])
def body_xyz(t,z,values=None):
 rx,y0,y1=interp(prof,z) if values is None else values
 x=rx*sin(t);c=cos(t);cy=(y0+y1)*.5;ry=(y1-y0)*.5;y=cy-ry*c
 # Sculpt low front cheeks and forward muzzle into the same surface
 y-=max(0,c)**1.8*(4.2*exp(-((abs(x)-14)/17)**2-((z-235)/12.5)**2)+2.4*exp(-((abs(x)-35)/24)**2-((z-218)/22)**2))
 # Gentle, broad ocular curvature, not protruding globes. Pigments follow that surface.
 y-=max(0,c)**2*1.9*exp(-((abs(t)-.58)/.30)**2-((z-260)/22)**2)
 # A local lip incision with a smooth falloff (no deep smile canyon).
 smilez=223.0-4.8*sin(pi*abs(x)/28.0)**1.15 if abs(x)<28 else 223.
 y+=.68*max(0,c)**4*exp(-((z-smilez)/2.4)**2)*exp(-(x/26)**8)
 # Hindquarters: broaden low haunches and leave a shallow arch between them; integrated soft throat.
 a=exp(-((z-28)/26)**2)
 zz=z+a*(-3.6-11.8*(exp(-((x-53)/30)**2)+exp(-((x+53)/30)**2)))
 zz+=exp(-((z-183)/34)**2)*(-6.2*max(0,c)**1.7+6.7*sin(t)**2)
 x*=1+.030*exp(-((abs(t)-1.20)/.46)**2-((z-220)/23)**2)
 return (x,y,zz)
def body_weight(p):
 x,y,z=p
 h=ease(162,187,z);s=ease(82,155,z)*(1-h)
 # Lower flank weights go to the corresponding thigh; center stays at pelvis.
 leg=.84*(1-ease(31,85,z))*ease(23,54,abs(x))
 return mix({'Head':h,'Chest':s*(1-leg),'Pelvis':max(0,(1-h-s))*(1-leg),'Hip.'+('L' if x>0 else 'R'):leg})
vs=[];fs=[];uvs=[]
N=96;zs=sorted(set([*np.linspace(23,319,118),*list([23,25,29,35,44,57,71,88,111,130,148,158,166,174,183,193,208,226,247,267,284,298,309,316,319])]))
for z in zs:
 vals=interp(prof,z);vs.extend(body_xyz((j/N-.5)*2*pi,z,vals) for j in range(N))
for i in range(len(zs)-1):
 for j in range(N):
  k=(j+1)%N;fs.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j));v0=(zs[i]-18)/310;v1=(zs[i+1]-18)/310
  uvs.append([(j/N,v0),((j+1)/N,v0),((j+1)/N,v1),(j/N,v1)])
for idx in [0,len(zs)-1]:
 z=zs[idx];q=len(vs);vs.append((0,12 if idx==0 else -.5,.0+z+(-4.62 if idx==0 else .03)))
 for j in range(N):
  k=(j+1)%N;fs.append((idx*N+j,idx*N+k,q));v=(z-18)/310;uvs.append([(j/N,v),((j+1)/N,v),((j+.5)/N,v)])
body=mesh('01 • Body',vs,fs,(co,),uv=uvs,weight=body_weight)
# Parametric swept ellipses with true pointed ends, useful for organic tapering.
def tube(name,profrows,sideAxis,weight,matlist=(yellow,),endcap=lambda t,p:0,segments=48,rings=42,details=None):
 # dataset (t, cx,cy,cz,width radius,depth radius); interpolate centerline and section and recalc basis per ring
 f=profile(profrows);V=[];F=[];M=[]
 ts=sorted(set([*np.linspace(0,1,rings+1)[1:-1],*[r[0] for r in profrows[1:-1]]]))
 def basis(t):
  cx,cy,cz,wr,dr=interp(f,t); tangent=Vector([float(v.derivative()(t)) for v in f[:3]]).normalized()
  axis=Vector(sideAxis);axis=(axis-tangent*axis.dot(tangent)).normalized()
  ad=tangent.cross(axis).normalized()
  return Vector((cx,cy,cz)),axis,ad,wr,dr,tangent
 V.append(tuple(basis(0)[0]))
 for t in ts:
  c,ax,de,wr,dr,tan=basis(t)
  for j in range(segments):
   a=2*pi*j/segments
   pt=c+ax*(wr*cos(a))+de*(dr*sin(a))
   if details: pt=details(t,a,pt,ax,de,tan)
   V.append(tuple(pt))
 q=len(V);V.append(tuple(basis(1)[0]))
 for j in range(segments):
  F.append((0,1+j,1+(j+1)%segments));M.append(endcap(ts[0]/2,(j+.5)*2*pi/segments))
 for i in range(len(ts)-1):
  for j in range(segments):
   k=(j+1)%segments;p=1+i*segments
   F.append((p+j,p+k,p+segments+k,p+segments+j));M.append(endcap((ts[i]+ts[i+1])*.5,(j+.5)*2*pi/segments))
 for j in range(segments):
  p=1+(len(ts)-1)*segments;F.append((p+j,p+(j+1)%segments,q));M.append(endcap(1,(j+.5)*2*pi/segments))
 return mesh(name,V,F,matlist,mi=M,weight=weight)
def face_y(x,z):
 z0=z;rx,*_=interp(prof,z0);t=math.asin(max(-.999,min(.999,x/rx)))
 for _ in range(8):
  rx,*_=interp(prof,z0);xx,yy,zz=body_xyz(t,z0);t+=(x-xx)/max(1,rx*cos(t));z0+=z-zz
 return body_xyz(t,z0)[1]
# Nose triangular rounded pebble, very shallow. Nostril-less as stock portrait.
V=[];F=[];n=36
for iz,(z,rx,yoff,ry) in enumerate([(228,.3,.25,.25),(228.3,1.9,.65,.55),(229.1,3.5,1.15,.75),(230.0,4.35,1.55,.83),(230.7,4.22,1.45,.83),(231.5,3.35,.9,.8),(231.9,1.65,.5,.45),(232.0,.15,.12,.18)]):
 z+=11.2;rx*=1.01;yoff*=.62;ry*=.56
 for j in range(n):
  a=j*2*pi/n;x=rx*cos(a);V.append((x,face_y(x,z)-yoff-ry*sin(a),z))
 if iz:
  for j in range(n):
   k=(j+1)%n;F.append(((iz-1)*n+j,(iz-1)*n+k,iz*n+k,iz*n+j))
F.extend([tuple(range(n)),tuple(7*n+j for j in range(n))]);mesh('02 • Nose',V,F,(black,),weight=one('Head'))
# Smiling closed muzzle crease follows surface, tapered ends. x,z spline gives restrained double curve.
smile=profile([(-27,213.2,.04),(-25,210.7,.33),(-21,208.8,.52),(-16,208.5,.60),(-11,209.6,.64),(-5,212.0,.71),(0,214.6,.78),(5,212.0,.71),(11,209.6,.64),(16,208.5,.60),(21,208.8,.52),(25,210.7,.33),(27,213.2,.04)])
V=[];F=[];n=10
for i,x in enumerate(np.linspace(-27,27,91)):
 z,r=interp(smile,x);z+=10.0
 for j in range(n):
  a=2*pi*j/n;zz=z+r*cos(a);V.append((x,face_y(x,zz)-.17-r*.53*sin(a),zz))
 if i:
  for j in range(n):k=(j+1)%n;F.append(((i-1)*n+j,(i-1)*n+k,i*n+k,i*n+j))
F.extend([tuple(range(n)),tuple(90*n+j for j in range(n))]);mesh('03 • Mouth crease',V,F,(mouth,),weight=one('Head'))
for side in (1,-1):
 s='L' if side==1 else 'R'
 # Ear pigment border occupies an exact oblique ring, not a stair-stepped material boundary.
 # Tip remains the unique top vertex in meter-space; nearby finished vertices remain below it.
 er=[(0,44,0,286,0,0),(.09,49,1,296,12.8,10.0),(.25,58,3,310,16.2,10.9),(.47,72,6,335,17.8,11.1),(.62,80,8,352,16.4,9.7),(.74,87,10,367,13.9,8.4),(.87,94,12,385,9.4,6.1),(.96,100,13,396,4.2,3.0),(1,101.8,13,400,0,0)]
 er=[(t,side*(x+(4.6 if side==1 else 2.3)*t*t),y+(2.8 if side==1 else -2.1)*t*t,z-(0 if side==1 else 2.1)*t*t,w*(1+.055*sin(t*pi)),d) for t,x,y,z,w,d in er]
 f=profile(er);V=[];F=[];M=[];N=56
 def eweight(p,s=s):
  h=ease(280,306,p[2]);r=ease(335,371,p[2]);return mix({'Head':1-h,'Ear.'+s:h*(1-r),'EarTip.'+s:h*r})
 V.append(tuple(interp(f,0)[:3]));T=np.linspace(0,1,55)[1:-1]
 for u in T:
  for j in range(N):
   a=2*pi*j/N
   boundary=.692+.122*max(0.,-sin(a))**1.3-.049*cos(a)*side # black extends deeper on rear/outer edge
   t=boundary*(u*1.5) if u<=2/3 else boundary+(1-boundary)*(u-2/3)*3
   x,y,z,w,d=interp(f,t);tangent=Vector([float(q.derivative()(t)) for q in f[:3]]).normalized()
   a1=Vector((1,0,0));a1=(a1-tangent*tangent.dot(a1)).normalized();a2=tangent.cross(a1)
   V.append(tuple(Vector((x,y,z))+a1*cos(a)*w+a2*sin(a)*d))
 q=len(V);V.append(tuple(interp(f,1)[:3]))
 for j in range(N):F.append((0,1+j,1+(j+1)%N));M.append(0)
 for i in range(len(T)-1):
  for j in range(N):
   k=(j+1)%N;p=1+i*N;F.append((p+j,p+k,p+N+k,p+N+j));M.append(int((T[i]+T[i+1])*.5>2/3))
 for j in range(N):
  p=1+(len(T)-1)*N;F.append((p+j,p+(j+1)%N,q));M.append(1)
 mesh('04 • Ear.'+s,V,F,(yellow,dark),mi=M,weight=eweight)
 # Arm: planted shoulder tapers into oval forepaw with tiny digits around its oblique rim.
 armrows=[(0,60,-10,179,0,0),(.10,65,-24,174,15,12),(.24,69,-35,162,18.8,14.8),(.42,65,-45,145,19.4,15.2),(.62,57,-53,127,17.9,14),(.79,47,-57,109,16.2,11.1),(.89,41,-58.5,101,14.8,8.6),(.94,38,-59.2,96.4,12.1,6.2),(.98,36.5,-59.7,94.0,7.1,3.7),(1,35,-59.6,91.8,0,0)]
 ar=[(t,side*(x-3.8*ease(.30,1,t)),y+6*(1-ease(.12,.36,t))-15.8*ease(.22,.76,t),z-5.7*ease(.3,.75,t),w*(1.16+.05*ease(.79,.92,t)),d*1.12) for t,x,y,z,w,d in armrows]
 def aweight(p,s=s):
  a=ease(184,160,p[2]);f=ease(151,121,p[2]);return mix({'Chest':1-a,'Arm.'+s:a*(1-f),'Forepaw.'+s:a*f})
 def digits(t,a,p,ax,de,tan):
  q=exp(-((t-.95)/.045)**2)*(1-ease(.980,1,t)); tips=(.5+.5*cos((cos(a)+.06)*3.65*pi))**1.1;p+=tan*q*(tips*2.55+.20*cos(a)*side);return p
 tube('05 • Forelimb.'+s,ar,(1,0,0),aweight,details=digits,segments=60,rings=51)
 # Feet: actual low flat sole, three articulated-looking toe lobes converging into one native mesh.
 # y = travel, tip points outward; indent shallow inter-toe channels on top at front.
 fp=[(0,52,26,18,0,0),(.12,53,22,15,12,9),(.25,54,16,12,15,10.7),(.46,58,3,9.0,14.9,9.0),(.66,64,-10,7.0,13.7,7.0),(.81,69,-20,4.9,12.2,4.9),(.91,72.0,-25.3,3.8,10.5,3.8),(.97,73.7,-28.2,2.8,6.2,2.6),(1,73.7,-30.5,2.3,0,0)]
 # Explicit horizontal foot stations to guarantee analytic foot plane. Shape front with toe grooves and scalloped tip.
 ff=profile(fp);V=[];F=[];N=64;ts=sorted(set([*np.linspace(0,1,47)[1:-1],*[r[0] for r in fp[1:-1]]]))
 V.append((side*52,26,18))
 for t in ts:
  x,y,z,w,h=interp(ff,t);y-=5.5*ease(.48,1,t);x+=1.5*ease(.48,1,t);w*=.93
  for j in range(N):
   a=2*pi*j/N;c=cos(a);sn=sin(a)
   xx=side*(x+c*w*.935);yy=y+c*w*.36 # toe spread diagonal, nearly level underside
   zz=z+h*sn
   if sn>0:
    zz-=min(1.,ease(.67,.9,t))*sn**.75*(1.4*exp(-((c-.31)/.13)**2)+1.4*exp(-((c+.34)/.13)**2))
   toe=ease(.78,.95,t)*(1-ease(.975,1.,t))
   yy-=toe*(.45+.75*cos(c*pi*2.65))
   V.append((xx,yy,max(0,zz)))
 q=len(V);V.append((side*75.2,-36.,2.3))
 for j in range(N):F.append((0,j+1,1+(j+1)%N))
 for i in range(len(ts)-1):
  for j in range(N):
   k=(j+1)%N;p=1+i*N;F.append((p+j,p+k,p+N+k,p+N+j))
 for j in range(N):
  p=1+(len(ts)-1)*N;F.append((p+j,p+(j+1)%N,q))
 mesh('06 • Hindpaw.'+s,V,F,weight=one('Foot.'+s))
# Lightning tail. Shared near/far cross-sections, limited bevel with weighted normals. Based on reverse-traced silhouette ratios not an official mesh.
# For a continuous brown to yellow edge, split polygon along one internal diagonal across the narrow step.
origin=np.array((0.,72.,0.));along=np.array((.585,.811034,0.));normal=np.array((.811034,-.585,0.))
poly=[(0,45),(36,45),(32,60),(76,65),(55,92),(117,129),(74,159),(212,190),(200,277),(14,179),(67,124),(29,102),(54,77),(16,72),(19,58),(0,58)]
# break after index 4 and 11, add three tooth-shaped strokes on otherwise flat brown root rim
inner=[(48,92.5),(46.8,95.0),(45.3,93.8),(38,97.7)]
outer=[];markers={};A=np.array(poly,dtype=float)
# Quadratic corner rounding in the blade's actual silhouette, independent of thickness bevel.
for i,p in enumerate(A):
 prev=A[(i-1)%len(A)];nxt=A[(i+1)%len(A)];av=prev-p;bv=nxt-p
 rr=min(2.5 if i in (5,6,7,8,9,10) else 1.8,np.linalg.norm(av)*.20,np.linalg.norm(bv)*.20)
 start=p+av/np.linalg.norm(av)*rr;end=p+bv/np.linalg.norm(bv)*rr;markers[i]=len(outer)+3
 for t in np.linspace(0,1,7):
  outer.append(tuple((1-t)**2*start+2*t*(1-t)*p+t*t*end))
# Parametric rounded rim, generated explicitly instead of beveling short concave polygon edges.
# All cap vertices coplanar; color boundary is internal to each cap, not part of blade silhouette.
O2=np.array(outer);N=len(outer);b0=markers[4];b1=markers[11]
cross=np.sum(O2[:,0]*np.roll(O2[:,1],-1)-np.roll(O2[:,0],-1)*O2[:,1]);orient=1 if cross>0 else -1
invec=[]
for i,p in enumerate(O2):
 av=p-O2[i-1];bv=O2[(i+1)%N]-p;av/=np.linalg.norm(av);bv/=np.linalg.norm(bv)
 na=orient*np.array([-av[1],av[0]]);nb=orient*np.array([-bv[1],bv[0]])
 ni=na+nb;ni/=np.linalg.norm(ni);invec.append(ni/max(.20,np.dot(ni,na)))
invec=np.array(invec);V=[];F=[];M=[];rr=.80;hh=3.3
rims=[]
for sg in [-1,1]:
 angles=np.linspace(0,pi/2,7);angles=angles if sg==-1 else angles[::-1]
 for ang in angles:
  ins=rr*(1-sin(ang));dist=sg*(hh-rr+rr*cos(ang));layer=[]
  for u,z in O2+ins*invec:
   layer.append(len(V));V.append(tuple(origin+along*u+np.array((0.,0.,z))+normal*dist))
  rims.append(layer)
for k in range(len(rims)-1):
 for i in range(N):
  j=(i+1)%N;F.append((rims[k][i],rims[k][j],rims[k+1][j],rims[k+1][i]));M.append(int(i<b0 or i>=b1))
for layer,sg in [(rims[0],-1),(rims[-1],1)]:
 insids=[]
 for u,z in [(47.2,93.8),(40.6,97.4)]:
  insids.append(len(V));V.append(tuple(origin+along*u+np.array((0.,0.,z))+normal*sg*hh))
 sel1=[layer[i] for i in range(b0,b1+1)]+list(reversed(insids))
 sel2=[layer[i] for i in (list(range(b1,N))+list(range(b0+1)))]+insids
 for sel,kind in [(sel1,0),(sel2,1)]:
  vv=[Vector(V[i]) for i in sel]
  for ii in mathutils.geometry.tessellate_polygon([vv]):
   F.append(tuple(sel[i] for i in ii));M.append(kind)
def tailweight(p):
 x,y,z=p;b=ease(70,110,z);c=ease(131,163,z);return mix({'Tail.Base':1-b,'Tail.Mid':b*(1-c),'Tail.Blade':b*c})
tail=mesh('07 • Lightning tail',V,F,(yellow,brown),mi=M,weight=tailweight)
for f in tail.data.polygons:
 f.use_smooth=abs(f.normal.dot(Vector(normal)))<.999
# Join shoulders and ankles to the trunk as actual closed geometry. Preserve original quad sections/UVs.
# Exact unions, then a narrowly weighted fairing only around the four former intersections.
from mathutils.bvhtree import BVHTree
import mathutils.kdtree
limbs=[o for o in objs if 'Forelimb' in o.name or 'Hindpaw' in o.name or 'Ear.' in o.name]
skin_sources=[body]+limbs; originals=[];orig_funcs=[]
def bvt(o):
 return BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons])
for so in skin_sources:
 originals.append((so.name,bvt(so)));orig_funcs.append(weightfx[so.name])
for so in limbs:
 mod=body.modifiers.new('Anatomical junction','BOOLEAN');mod.operation='UNION';mod.solver='EXACT';mod.object=so
 if hasattr(mod,'material_mode'):mod.material_mode='TRANSFER'
 bpy.context.view_layer.objects.active=body
 bpy.ops.object.modifier_apply(modifier=mod.name);objs.remove(so);bpy.data.objects.remove(so,do_unlink=True)
# Boolean surfaces touching can create very short edges. Weld exact numerical twins and discard coplanar remnants.
bm=bmesh.new();bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000002)
bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0000005)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(body.data);bm.free();body.data.update()
junction=body.vertex_groups.new(name='_junction');jidx=junction.index
for v in body.data.vertices:
 co0=v.co
 if .197<co0.z<.274 or co0.z>.324 or (.03<co0.z<.135) or (.03<co0.z<.197 and co0.y>.01):continue
 dv=sorted([src.find_nearest(co0)[3] for _,src in originals])
 # Large blending radius at shoulders, narrower at ankles keeps foot and toe shape.
 radius=.011 if co0.z>.274 else .016 if co0.z>.050 else .010
 if dv[1] is not None and dv[1]<radius and co0.z>.006:
  fac=(1-ease(.002,radius,dv[1]))*ease(.006,.013,co0.z)
  if fac>0:junction.add([v.index],fac,'REPLACE')
for i,(fac,it) in enumerate([(.61,16),(-.35,6),(.65,20)]):
 sm=body.modifiers.new('Local surface fairing','SMOOTH');sm.vertex_group='_junction';sm.factor=fac;sm.iterations=it
 bpy.context.view_layer.objects.active=body;bpy.ops.object.modifier_apply(modifier=sm.name)
body.vertex_groups.remove(body.vertex_groups['_junction'])
for f0 in body.data.polygons:f0.use_smooth=True
# Keep weight transitions continuous through the same junction; distant zones retain the exact source weights.
def skin_weight(p):
 pc=Vector(mm(p));dist=[tree.find_nearest(pc)[3] for _,tree in originals];order=np.argsort(dist);a,b=order[:2]
 z=p[2]
 # Smoothly broaden weights over the actual shoulder junction; far-separated skin islands remain distinct.
 sigma=.0022+.0094*ease(112,152,z)*(1-ease(183,215,z))+.0027*ease(255,282,z)+.0020*(1-ease(27,58,z))
 ww=np.exp(-((np.array(dist)-dist[a])/sigma)**2)
 ww[ww<.0001]=0;ww/=ww.sum()
 out={}
 for i,c in enumerate(ww):
  if c<=0:continue
  for k,v in orig_funcs[i](p).items():out[k]=out.get(k,0)+v*c
 return mix(out)
weightfx[body.name]=skin_weight

# Center contact origin in world space: bounding centers of grounded sole vertices, identical across both hindpaws.
vsfeet=[np.array(v.co) for o in [body] for v in o.data.vertices if abs(v.co.z)<1e-8]
vsfeet=np.array(vsfeet);center=(vsfeet.min(0)+vsfeet.max(0))/2
# force highest point to exact float representation of .400m by uniform world-space author scale, applied to meshes and bones (never object scale).
mx=max(v.co.z for o in objs for v in o.data.vertices);scale=.4/mx
for o in objs:
 for v in o.data.vertices:
  v.co.x=(v.co.x-center[0])*scale;v.co.y=(v.co.y-center[1])*scale;v.co.z=v.co.z*scale
arm=bpy.data.armatures.new('Creature.Skeleton');rig=bpy.data.objects.new('Creature.Rig',arm);P.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,par=None,deform=True):
 b=arm.edit_bones.new(n)
 def bpos(v):return (np.array(mm(v))-center)*scale
 b.head=bpos(h);b.tail=bpos(t);b.use_deform=deform
 if par:b.parent=arm.edit_bones[par]
 return b
rb=bone('Root',(0,0,0),(0,0,28),None,False);rb.head=(0,0,0);rb.tail=(0,0,.028);bone('Pelvis',(0,17,42),(0,13,103),'Root');bone('Chest',(0,13,103),(0,3,173),'Pelvis');bone('Head',(0,3,173),(0,0,294),'Chest')
for side in [1,-1]:
 suff='L' if side==1 else 'R'
 for nm,h,t,par in [('Ear',(46,0,291),(75,7,345),'Head'),('EarTip',(75,7,345),(102,13,400),'Ear.'+suff),('Arm',(61,-17,172),(65,-52,143),'Chest'),('Forepaw',(65,-52,143),(35,-75,92),'Arm.'+suff),('Hip',(58,24,65),(53,19,19),'Pelvis'),('Foot',(53,19,19),(75,-29,4),'Hip.'+suff)]:
  bone(nm+'.'+suff,(side*h[0],*h[1:]),(side*t[0],*t[1:]),par)
def bp(u,z):return tuple(origin+along*u+np.array((0,0,z)))
bone('Tail.Base',bp(0,53),bp(49,91),'Pelvis');bone('Tail.Mid',bp(49,91),bp(59,153),'Tail.Base');bone('Tail.Blade',bp(59,153),bp(184,243),'Tail.Mid')
bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=False;arm.display_type='STICK';arm.pose_position='POSE'
for o in objs:
 o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4)
 fn=weightfx[o.name];vg={}
 coords0=np.array([np.array(v.co)/scale+center for v in o.data.vertices])*1000
 boneNames=[b.name for b in arm.bones if b.use_deform]; idxmap={n:i for i,n in enumerate(boneNames)}
 WGT=np.zeros((len(coords0),len(boneNames)),float)
 for i,p in enumerate(coords0):
  weights=fn(p);total=sum(weights.values())
  for k,w in weights.items():WGT[i,idxmap[k]]=w/total
 if o==body:
  ee=np.array([tuple(e.vertices) for e in o.data.edges],int);aa=np.concatenate([ee[:,0],ee[:,1]]);bb=np.concatenate([ee[:,1],ee[:,0]])
  lens=np.linalg.norm(coords0[aa]-coords0[bb],axis=1)
  we=1/np.maximum(lens,.065)**1.5;norm=np.zeros(len(coords0));np.add.at(norm,aa,we)
  z0=coords0[:,2]; x0=abs(coords0[:,0])
  S=np.zeros(len(coords0))
  for i,(x,y,z) in enumerate(coords0):
   S[i]=max(.86*ease(108,126,z)*(1-ease(178,205,z))*ease(12,35,abs(x)),.55*ease(267,285,z)*(1-ease(326,345,z))*ease(23,40,abs(x)),.40*(1-ease(35,49,z))*ease(20,35,abs(x)))
  for _ in range(48):
   acc=np.zeros_like(WGT);np.add.at(acc,aa,WGT[bb]*we[:,None]);acc/=np.maximum(norm[:,None],1e-12);WGT=(1-S[:,None])*WGT+S[:,None]*acc
  # Limit excessively steep gradients on numerical short edges from Boolean junctions, while preserving face anchors.
  a1=ee[:,0];b1=ee[:,1];edl=np.linalg.norm(coords0[a1]-coords0[b1],axis=1);mask=(S[a1]+S[b1])>.08
  for _ in range(65):
   delta=WGT[b1]-WGT[a1];dn=np.linalg.norm(delta,axis=1)
   overs=np.maximum(0,1-(.033*edl)/np.maximum(dn,1e-9))*mask
   if not np.any(overs>.001):break
   correction=delta*(overs*.40)[:,None];count=np.zeros(len(WGT));change=np.zeros_like(WGT)
   np.add.at(change,a1,correction);np.add.at(change,b1,-correction);bad=(overs>0).astype('f');np.add.at(count,a1,bad);np.add.at(count,b1,bad)
   WGT+=change/np.maximum(count[:,None],1)
 # Define the game mesh weights with the glTF core maximum four influences up front;
 # export and Blender therefore use identical weights.
 rridx=np.argsort(WGT,axis=1)[:,:-4];np.put_along_axis(WGT,rridx,0.,axis=1)
 WGT[WGT<1e-5]=0;WGT/=WGT.sum(axis=1,keepdims=True)
 for i,weights in enumerate(WGT):
  for j in np.flatnonzero(weights):
   k=boneNames[j]
   if k not in vg:vg[k]=o.vertex_groups.new(name=k)
   vg[k].add([i],float(weights[j]),'REPLACE')
 mod=o.modifiers.new('Creature skin','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
rig['species']='Pikachu / 皮卡丘 / #0025';rig['form']='Standard male, neutral stance';rig['height_m']=.4;rig['blender_front']='-Y';rig['blender_up']='+Z';rig['gltf_front']='+Z';rig['gltf_up']='+Y'
rig['note']='Independent geometry reconstruction using published Pokédex, art & game render references. No stock game mesh.'
for o in [rig,*objs]:o.select_set(False)
rig.select_set(True);bpy.context.view_layer.objects.active=rig
# Presentation cameras and lights, no platform, stage meshes or outline renderer.
def aim(o,pt):o.rotation_euler=(Vector(pt)-o.location).to_track_quat('-Z','Y').to_euler()
def cam(n,loc,target,ortho):
 d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);G.objects.link(o);o.location=loc;aim(o,target);d.type='ORTHO';d.ortho_scale=ortho;d.clip_start=.012;return o
def light(n,loc,power,size):
 d=bpy.data.lights.new(n,'AREA');o=bpy.data.objects.new(n,d);G.objects.link(o);o.location=loc;aim(o,(0,0,.18));d.energy=power;d.shape='DISK';d.size=size
light('Key',( -.60,-.80,1.06),10.2,.84);light('Fill',( .65,-.60,.62),2.6,.75);light('Soft back',(.22,.78,.79),5.6,.60)
world=bpy.data.worlds.new('Neutral ambient');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1);world.node_tree.nodes['Background'].inputs[1].default_value=.64;sc.world=world
cams={
'threequarter':cam('Three-quarter',(.49,-1.04,.34),(.047,.04,.200),.485),
'front':cam('Front',(0,-1.0,.201),(0,0,.201),.477),
'side':cam('Side',(1.10,.045,.201),(0,.045,.201),.487),
'back':cam('Back',(0,1.15,.201),(0,0,.201),.477),
'rearquarter':cam('Rear three-quarter',(-.62,.96,.39),(.024,.064,.198),.50),
}
sc.camera=cams['threequarter'];sc.render.engine='CYCLES';sc.cycles.samples=40 if FAST else 144;sc.cycles.use_denoising=False;sc.cycles.adaptive_threshold=.012 if not FAST else .03;sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=10
sc.render.film_transparent=True;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=-.14;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
sc.render.resolution_x=sc.render.resolution_y=(544 if FAST else 960);sc.render.resolution_percentage=100
# Comfortable opening viewport at character scale; keep presentation gizmos, lights and bones out of default edit preview.
for o in G.objects:o.hide_set(True)
rig.hide_set(False)
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':
   sp=a.spaces.active;sp.clip_start=.001;sp.clip_end=50;sp.region_3d.view_distance=.72;sp.region_3d.view_location=(.026,.025,.20);sp.region_3d.view_rotation=cams['threequarter'].rotation_euler.to_quaternion();sp.region_3d.view_perspective='ORTHO';sp.overlay.show_overlays=False
   sp.shading.type='MATERIAL'
# Save the actual Blender source; never append unofficial models/textures.
sc.render.filepath='//Pikachu-Render.png';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D,'model.blend'),compress=True)
if not FAST:
 for o in [rig,*objs]:o.hide_set(False);o.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.ops.export_scene.gltf(filepath=os.path.join(D,'exports','pikachu_deform.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_skins=True,export_apply=False,export_morph=False,export_extras=True)
# Restore only camera/lights if hidden (hide_set is viewport-only; no render visibility changes).
for n,c in cams.items():
 sc.camera=c;sc.render.filepath=os.path.join(W if FAST else O,('test-' if FAST else '')+n+'.png');bpy.ops.render.render(write_still=True)
