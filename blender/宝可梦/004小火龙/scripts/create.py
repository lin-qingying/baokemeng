import bpy,bmesh, math,os,sys
from math import sin,cos,pi,exp,sqrt,radians,atan2
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent
OUT=Path(os.environ.get('OUT',str(ROOT/'renders')));OUT.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
def collect(n,parent=None):
 c=bpy.data.collections.new(n);(parent or sc.collection).children.link(c);return c
master=collect('模型 · Creature'); cols=[collect(n,master) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']]
stage=collect('检视 · 相机与光');rigcol=collect('骨架 · Rig')
def linear(c):
 x=int(c,16)/255.;return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
def rgb(h):return [linear(h[i:i+2]) for i in (0,2,4)]+[1]
def mat(name,h,texture='',rough=.7,em=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=rgb(h);b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.19
 if em:b.inputs['Emission Color'].default_value=m.diffuse_color;b.inputs['Emission Strength'].default_value=em
 if texture:
  img=bpy.data.images.load(str(ROOT/'textures'/texture));img.pack()
  i=m.node_tree.nodes.new('ShaderNodeTexImage');i.image=img;m.node_tree.links.new(i.outputs['Color'],b.inputs['Base Color'])
 return m
mats=[mat('体色 · 橙','f5892b'),mat('喉腹 · 连续腹侧底色','f5892b','胸腹底色.png'),mat('口腔 · 暗莓红','63283e'),mat('舌面 · 暖粉','f399a6',rough=.49,em=.16),mat('角质 · 温白','fff6e2'),mat('眼缘 · 炭灰','20252b'),mat('眼彩 · 原绘','182831','眼彩.png',.48),mat('鼻腔 · 深棕','634029'),mat('额褶 · 橙褐','aa612d'),mat('尾腹 · 奶油','fce299'),mat('焰尖 · 朱红','fa512c',em=.14),mat('焰中 · 橙','ff922a',em=.2),mat('焰芯 · 黄','ffdb48',em=.24),mat('口底 · 湿润暗粉','ad6679',rough=.53)]
class Model:
 def __init__(self):self.v=[];self.f=[];self.m=[];self.uv=[]
 def vert(self,p):i=len(self.v);self.v.append(tuple(p));return i
 def face(self,f,mi=0,uv=None):
  self.f.append(f);self.m.append(mi);self.uv.append(uv)
 def link(self,a,b,mi=0):
  assert len(a)==len(b)
  for i in range(len(a)):
   j=(i+1)%len(a);self.face([a[i],a[j],b[j],b[i]],mi(i) if callable(mi) else mi)
 def obj(self,name,collection,sub=2):
  me=bpy.data.meshes.new(name);me.from_pydata([[v*.006 for v in p] for p in self.v],[],self.f);me.update()
  for m in mats:me.materials.append(m)
  uv=me.uv_layers.new(name='原绘 UV')
  for p,mi,uvco in zip(me.polygons,self.m,self.uv):
   p.material_index=mi;p.use_smooth=True
   if uvco:
    for idx,co in zip(p.loop_indices,uvco):uv.data[idx].uv=co
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[vv for vv in bm.verts if not vv.link_faces],context="VERTS");bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
  o=bpy.data.objects.new(name,me);collection.objects.link(o)
  if sub:
   md=o.modifiers.new('可编辑 · 曲面细分','SUBSURF');md.levels=sub;md.render_levels=sub;md.uv_smooth='PRESERVE_BOUNDARIES'
  return o
def inter(z,arr):return np.array([float(PC(np.array(arr)[:,0],np.array(arr)[:,i])(z)) for i in range(1,len(arr[0]))])
# z, half-width, front/back extremum. First strip hips→shoulder, last upper mouth→vertex.
BODY=[[10.5,6.8,-4.5,9],[11.8,11.45,-7.3,12],[14,14.2,-10.3,15],[17,15.9,-11.7,16],[22,17,-13.6,16.2],[27,16.7,-14.2,15.9],[32,15.3,-14,15.3],[37,14.1,-13.3,14.3],[41,13.4,-12.7,13.7],[45,12.8,-12,13],[49,12.4,-10.9,12.4],[53,12.2,-10.1,11.9],[55.5,11.4,-9.7,11.1],[58,10.7,-9.4,10.8],[61,10.6,-10.6,11.8]]
HEAD=[[65.5,17.75,-26,13.1],[68,18.9,-26.5,14.4],[71.4,19.1,-25.5,15.1],[74,18.45,-23.8,15.3],[76,17.95,-21.5,15.85],[79,17.4,-19.9,15.95],[82,16.95,-20.1,15.35],[85,16.45,-19.6,14.95],[88,15.7,-19,14.3],[91,14.65,-17.9,13.45],[94,12.85,-16.2,11.85],[96.5,10.5,-13.8,9.85],[98.4,7.38,-10.35,7.1],[99.4,4.75,-7.65,4.6],[99.88,2.35,-5.2,2.2],[100,.4,-3.6,-2.5]]
def mkip(table):ar=np.array(table);return PC(ar[:,0],ar[:,1:],axis=0)
bi=mkip(BODY);hi=mkip(HEAD)
def cross(t,r,f,b,z,power=1):
 c,s=cos(t),sin(t)
 x=r*np.sign(s)*abs(s)**power
 mid=(f+b)/2;y=mid-(b-f)/2*np.sign(c)*abs(c)**power
 return np.array([x,y,z])
# Cranial scaffold from the same game's front/side silhouette. Each cross section describes
# the smooth central cranium only. The anterior muzzle and paired cheeks are compact 3D fields;
# neither propagates around the occiput. All inner mouth, outer lip and cheek loops share this surface.
from scipy.interpolate import UnivariateSpline
SK=np.array([
[54,10.7,-12,13.0],[56,11.2,-12.5,12.85],[57.4,11.72,-13.7,12.9],[58.4,12.3,-15.4,12.95],
[59.4,12.9,-17.0,13.0],[60.7,13.65,-18.0,13.07],[62.5,14.9,-18.45,13.22],
[65,16.65,-18.75,13.54],[67.5,17.9,-19.05,13.9],[70,18.35,-19.3,14.34],
[73,18.15,-19.55,14.8],[76,17.65,-19.82,15.20],[80,17.00,-19.96,15.39],
[84,16.45,-19.73,15.10],[88,15.65,-19.04,14.37],[91,14.68,-17.91,13.43],
[94,12.94,-16.23,11.88],[96.5,10.5,-13.8,9.85],[98.4,7.38,-10.35,7.1],
[99.4,4.75,-7.65,4.6],[99.88,2.35,-5.2,2.2],[100,.42,-3.6,-2.5]])
cranial=[UnivariateSpline(SK[:,0],SK[:,i],s=.039 if i==1 else .048) for i in range(1,4)]
# Separately traced side contour of lower jaw and rounded muzzle. No broad toroidal bands.
MZ=np.array([[54,.0],[56,0.1],[57.4,.4],[58.15,2.98],[59.25,4.35],[60.6,5.42],[61.75,5.40],
 [63.0,5.85],[65.0,6.50],[66.5,6.68],[67.8,6.79],[69.5,6.78],[71.8,6.28],
 [74.,4.88],[76.4,3.10],[79,1.25],[82,.37],[86,0],[100,0]])
muzz=UnivariateSpline(MZ[:,0],MZ[:,1],s=.10)
def head(t,z):
 rr,ff,bb=[float(q(z)) for q in cranial];p=cross(t,max(.2,rr),ff,bb,z,.965)
 a=abs(t)
 # Flattening goes only across the short nasal planum, not through the temples.
 strength=float(muzz(z)); nasal=exp(-(a/1.03)**3.25)
 p[1]-=strength*nasal
 # Modest left/right rounded malar pads. The furthest lateral wall toward the nape remains smooth.
 pad=exp(-((a-.95)/.51)**2-((z-68.9)/5.8)**2)
 p[0]+=np.sign(t)*.82*pad;p[1]-=.54*pad
 return p
def body(t,z):
 r,f,b=bi(z);p=cross(t,r*(1+.23*exp(-((z-35)/21)**2)+.08*exp(-((z-46)/13)**2)),f-2.05*exp(-((z-31)/16)**2),b,z,.97)
 # The anterior throat transitions up into the chin. No inverted submental notch in strict profile.
 k=max(0,cos(t))**1.8*np.clip((z-50)/11,0,1)**2
 p[2]-=4.65*k;p[1]-=3.4*k
 # Rounded basal apron: the crotch is lower centrally, markedly higher laterally.
 # This changes the outer skin, not the pale marking.
 p[2]+=(-.91+3.58*(abs(p[0])/13.25)**2)*exp(-((z-12.20)/4.95)**2)
 p[1]-=max(0,cos(t))**1.7*(3.68*exp(-((z-26)/11.8)**2)+1.8*exp(-((z-39)/18.0)**2))
 p[1]+=max(0,-cos(t))**1.8*1.7*exp(-((z-27)/13.7)**2)
 if z>53.5 and p[2]>54:
  w=np.clip((z-53.5)/7.5,0,1);w=w*w*(3-2*w)
  pp=head(t,p[2]);p[:2]=p[:2]*(1-w)+pp[:2]*w
 return p
N=60; A=lambda j:(j%N if j%N<=N/2 else j%N-N)*2*pi/N
bodyzs=[x[0] for x in BODY]; upperzs=[x[0] for x in HEAD]
# Variable lower head profile. Side/rear bands compress toward back neck without a seam.
def arch(t,lo,corner,back):
 a=abs(t);k=min(1,a/radians(64)); h=sin(k*pi/2)**2
 if a<=radians(64):return lo+(corner-lo)*h
 return corner+(back-corner)*sin(min(1,(a-radians(64))/(pi-radians(64)))*pi/2)**1.5
def jawpoint(t,k):
 a=abs(t);k=int(k)
 e=np.clip(a/radians(54),0,1);eq=e**1.25;ease=eq*eq*(3-2*eq)
 zmid=63.52+6.48*ease
 openness=3.53*max(0,1-e**1.99)**1.62
 lower=zmid-openness
 # Monotone local topology right through both oral commissures, no reversed cheek rings.
 aperture=max(.005,2*openness)
 zf=[lower-3.1,lower-2.10,lower-1.40,lower-.76,lower,
     lower+aperture*.14,lower+aperture*.32,lower+aperture*.68,lower+aperture*.91,
     lower+aperture,lower+aperture+.47][k]
 # Strictly increasing rings at the nape, evaluated on the exact same cranial field as the upper skull.
 zb=61.26+(67.47-61.26)*k/10
 l=np.clip((a-radians(55))/radians(44),0,1);l=l*l*(3-2*l)
 z=zf*(1-l)+zb*l
 p=head(t,z)
 # Keep the rounded side silhouette, but cup the palate well behind the actual tongue
 # in the frontal central sector. A single uniformly shallow inner wall would occlude the tongue.
 middle=exp(-(a/.48)**2)
 depths=[0,0,0,.02,.09,.70,3.10+3.72*middle,3.02+3.94*middle,.79,.0,.0]
 dep=depths[k]*(openness/3.53)**1.46
 # Recess into the local surface. Interpolate the recess to zero before the cheeks.
 n=np.array([sin(t)*.78,-cos(t),0]);p-=n*dep
 # Lower jaw volume and rolled lip project in front of the tongue. The outer orange ridge
 # continues to the same joined skin vertex at each rising commissure.
 roll=[0,.62,1.53,1.79,1.38,.30,0,0,.08,.43,.25][k]*(openness/3.53)**.68
 p+=n*roll
 return p
def upperp(t,z):return head(t,z)
# Shared topology from entire snout and open mouth to the shoulders & pelvis.
M=Model(); rings=[]; types=[]; us=[]
def make(bodyfn,data,label):
 for val in data:
  rings.append([M.vert(bodyfn(A(j),val)) for j in range(N)]);types.append((label,val))
make(body,bodyzs,'b');make(jawpoint,range(11),'j');make(upperp,[70.96]+upperzs[2:],'h')
def at(l,v):return types.index((l,v))
# θ(z) aperture specification: ventral and pectoral branches and eye sockets in core cage.
holes=[]
for s in (-1,1):
 def add(name,j0,j1,typ,low,high):
  x0,x1=(j0,j1) if s==1 else (-j1,-j0); holes.append(dict(name=name,s=s,x0=x0,x1=x1,i0=at(typ,low),i1=at(typ,high)))
 add('eye',3,14,'h',71.4,94)
 na,nb=(1,4) if s==1 else (-4,-1);holes.append(dict(name='nar',s=s,x0=na,x1=nb,i0=at('j',10),i1=at('h',71.4)))
 add('arm',8,22,'b',41,58)
 add('leg',7,24,'b',14,37)
# Intrinsic tongue patch: the whole rim emerges from the real lower oral floor.
# Its deformable dorsal surface is part of the closed mouth/skin complex, not a plate laid over it.
holes.append(dict(name='oral_floor',s=1,x0=-8,x1=8,i0=at('j',5),i1=at('j',7)))
# Rear-facing pelvis→tail ring centered at +Y, spanning across angle 180.
holes.append(dict(name='tail',s=1,x0=25,x1=35,i0=at('b',14),i1=at('b',32)))
def inside(i,j,h):return h['i0']<=i<h['i1'] and (j-h['x0'])%N<h['x1']-h['x0']
def edgepoints(h):
 a,b,m,n=[h[k] for k in ('x0','x1','i0','i1')]
 return [(j,m) for j in range(a,b)]+[(b,i) for i in range(m,n)]+[(j,n) for j in range(b,a,-1)]+[(a,i) for i in range(n,m,-1)]
for i in range(len(rings)-1):
 for j in range(N):
  if any(inside(i,j,h) for h in holes):continue
  j1=(j+1)%N;t=abs(A(j+.5));lab,v=types[i]
  f=[rings[i][j],rings[i][j1],rings[i+1][j1],rings[i+1][j]]
  mi=0;uv=None
  if lab=='b' and i<len(bodyzs)-1:
   mi=1;u=.5+A(j)/(2*pi);u1=u+1/N
   if u> .999:u-=1;u1-=1
   uv=[(u,M.v[f[0]][2]/100),(u1,M.v[f[1]][2]/100),(u1,M.v[f[2]][2]/100),(u,M.v[f[3]][2]/100)]
  if lab=='j' and v in range(5,9) and t<radians(54):mi=13 if v in [5] and t<radians(48) else 2
  M.face(f,mi,uv)
M.face(rings[0][::-1],9);M.face(rings[-1])
def pos(i):return np.array(M.v[i])
def patchring(ep):return [rings[i][j%N] for j,i in ep]
# True inset nostrils: skin turns inward into a shaded shallow concavity in the snout.
# There are no detached rods protruding past the outline in a profile shot.
for hh in [v for v in holes if v['name']=='nar']:
 s=hh['s'];ep=edgepoints(hh);edge=patchring(ep);phis=[]
 for j,i in ep:
  x=(abs(j)-2.5)/1.5
  z=M.v[rings[i][j%N]][2];low=M.v[rings[hh['i0']][j%N]][2];high=71.4
  phis.append(atan2((z-low)/(high-low)*2-1,x))
 def narp(q,sf,d):
  co=cos(q);si=sin(q);t=s*radians(13.25+3.35*sf*co)
  z=69.71+sf*(.38*co+.228*si)
  pp=head(t,z);dt=head(t+.001,z)-head(t-.001,z);dz=head(t,z+.01)-head(t,z-.01)
  normal=np.cross(dt,dz);normal/=np.linalg.norm(normal);return pp+normal*d
 prev=edge
 for sf,dep,index in [(1.7,.01,0),(1.13,.015,0),(.95,-.018,7),(.71,-.153,7),(.3,-.31,7)]:
  nr=[M.vert(narp(q,sf,dep)) for q in phis];M.link(prev,nr,index);prev=nr
 M.face(prev,7)
# map rectangular aperture edge through successive concentric rings to shaped oval eyelid, with bulging eye surface.
# Counter-clockwise outline beginning nasal bottom rounded corner; cubic interpolant stops, handmade.
from scipy.interpolate import CubicSpline
eye_nodes_OLD=np.array([[.12,.035],[.40,.016],[.70,.025],[.90,.065],[.955,.13],[.936,.35],[.845,.59],[.71,.82],[.566,.954],[.40,.996],[.267,.97],[.164,.897],[.10,.76],[.058,.52],[.047,.28],[.057,.115]])
eye_nodes=np.array([[.16,.080],[.32,.041],[.53,.026],[.72,.043],[.84,.09],[.902,.18],[.91,.34],[.875,.51],[.815,.69],[.73,.84],[.615,.944],[.48,.982],[.35,.964],[.238,.902],[.155,.80],[.104,.655],[.084,.47],[.085,.28],[.103,.14]])
def smoothloop(nodes,u):
 arr=np.vstack([nodes,nodes[0]]);dt=np.linalg.norm(np.diff(arr,axis=0),axis=1);tt=np.r_[0,np.cumsum(dt)];tt/=tt[-1];return CubicSpline(tt,arr,axis=0,bc_type='periodic')(np.mod(u,1))
def geteye_uv(j,i,h):
 s=h['s'];xmin=min(abs(h['x0']),abs(h['x1']));xmax=max(abs(h['x0']),abs(h['x1']));x=(abs(j)-xmin)/(xmax-xmin);y=(types[i][1]-71.4)/(94-71.4)
 return np.array([x,y])
def eyep(s,uv,depth):
 u,v=uv;t=s*radians(28.9+32.0*u+2.3*max(0,1-u)**1.7*(1-v)**2);z=73.13+14.8*v
 p=upperp(t,z)
 # Outward from local true surface normal, not a camera-facing plate.
 dt=upperp(t+.001,z)-upperp(t-.001,z);dz=upperp(t,z+.01)-upperp(t,z-.01);normal=np.cross(dt,dz);normal/=np.linalg.norm(normal);return p+depth*normal
def shape_point(rect):
 # find eye outline along ray from .5,.5 to rectangle edge; samples permit true asymmetrical contour.
 d=rect-.5;ang=atan2(d[1],d[0]);idx=np.argmin(abs(np.angle(np.exp(1j*(eye_angles-ang)))));return eye_poly[idx]
eye_poly=smoothloop(eye_nodes,np.linspace(0,1,2001,endpoint=False));eye_angles=np.arctan2(eye_poly[:,1]-.5,eye_poly[:,0]-.5)
eye_groups={}
for h in [h for h in holes if h['name']=='eye']:
 s=h['s'];ep=edgepoints(h);base=patchring(ep);rect=[geteye_uv(j,i,h) for j,i in ep];out=np.array([shape_point(v) for v in rect]);mid=np.array([.5,.5])
 # Socket bearing, rolled lid and black lashline; zero seam, continuous topology.
 prev=base
 # Three regular anatomical interpolation strips support the forehead and zygomatic region;
 # distortion of a single long quad must not leave a visible stripe on the forehead.
 for portion in [.28,.58,.81]:
  row=[]
  for q,((j,i),pt) in enumerate(zip(ep,out)):
   uv=.5+(pt-.5)*1.21
   th0=A(j);z0=types[i][1];th1=s*radians(28.9+32.0*uv[0]+2.3*max(0,1-uv[0])**1.7*(1-uv[1])**2);z1=73.13+14.8*uv[1]
   row.append(M.vert(upperp(th0+(th1-th0)*portion,z0+(z1-z0)*portion)))
  M.link(prev,row);prev=row
 ds=[(1.21,.04,0),(1.09,.10,0),(1.02,.08,0),(1.,.10,5),(.978,.13,5),(.82,.28,6),(.6,.41,6),(.35,.49,6),(.13,.52,6)]; prevuv=None;eye_idxs=[]
 for sf,d,mi in ds:
  suv=mid+(out-mid)*sf; nxt=[M.vert(eyep(s,uv,d)) for uv in suv]
  if mi==6:
   for k in range(len(nxt)):
    k1=(k+1)%len(nxt);M.face([prev[k],prev[k1],nxt[k1],nxt[k]],6,[prevuv[k],prevuv[k1],suv[k1],suv[k]])
  else:M.link(prev,nxt,mi)
  if sf<1.10:eye_idxs+=nxt
  prev=nxt;prevuv=suv
 center=M.vert(eyep(s,mid,.53))
 for k in range(len(prev)):
  k1=(k+1)%len(prev);M.face([prev[k],prev[k1],center],6,[prevuv[k],prevuv[k1],mid])
 eye_groups[s]=eye_idxs+[center]
def loop_phi(ep,h):
 out=[]
 for j,i in ep:
  posj=(j-h['x0'])/(h['x1']-h['x0'])*2-1
  if h['s']==-1:posj=-posj
  low=types[h['i0']][1];high=types[h['i1']][1];zhi=2*(types[i][1]-low)/(high-low)-1
  out.append(atan2(zhi,posj))
 return np.array(out)
def tube(m,name,pts,rad,material,col,sub=2,n=12):
 model=m or Model();rr=[]
 for i,(p,r) in enumerate(zip(pts,rad)):
  v=np.array(pts[min(i+1,len(pts)-1)])-np.array(pts[max(0,i-1)]);v=v/np.linalg.norm(v)
  ref=np.array([1,0,0]) if abs(v[0])<.82 else np.array([0,1,0]);u=np.cross(v,ref);u=u/np.linalg.norm(u);w=np.cross(v,u)
  r0,r1=r if hasattr(r,'__len__') else (r,r)
  rr.append([model.vert(np.array(p)+r0*cos(k*2*pi/n)*u+r1*sin(k*2*pi/n)*w) for k in range(n)])
 for a,b in zip(rr,rr[1:]):model.link(a,b,material)
 model.face(rr[0][::-1],material);model.face(rr[-1],material)
 return model.obj(name,col,sub) if not m else rr
# The seated tongue is a volumetric, tangent-continuous pad inside the oral floor.
# The connected root & lateral gingiva remain stationary during jaw/tongue movement.
hh=next(v for v in holes if v['name']=='oral_floor')
ep=edgepoints(hh); edge=patchring(ep); phis=[]
for j,i in ep:
 x=j/8;v=(i-hh['i0'])/2
 phis.append(atan2(v*2-1,x))
def oral(t,v):
 tv=np.clip(v,0,1)*2;ii=min(1,int(tv));s=tv-ii
 return jawpoint(t,5+ii)*(1-s)+jawpoint(t,6+ii)*s
def dorsum(ph,r):
 # Broad tongue end rounded in plan view, laterally tapering into the root.
 u=cos(ph);w=sin(ph)
 rr=r
 t=radians(43.2)*rr*u*(.974+.057*w)
 v=.504+rr*w*(.453 if w>0 else .411)
 v=np.clip(v,0,1)
 pos=oral(t,v)
 t0=1-min(1.,r);d=t0*t0*(3-2*t0)
 # Retain an actual raised dorsum, not a dark indentation from intersecting parts.
 norm=np.array([sin(t)*.22,-cos(t)*.84,.48])
 central=exp(-((t/.105)**2))
 return pos+norm*(.02+1.17*d-.09*central*d)
prev=edge
for ii,(r,mi) in enumerate([(1.03,13),(.966,13),(.900,3),(.80,3),(.64,3),(.47,3),(.28,3),(.115,3)]):
 nr=[M.vert(dorsum(ph,r)) for ph in phis];M.link(prev,nr,mi);prev=nr
M.face(prev,3)
for s in (-1,1):
 # anchoring paths sampled at real upper and lower lip, one upper and one lower fang.
 for label,theta,k,steps in [('上犬齿',36,8,[-2.12]),('下犬齿',28,5,[1.52])]:
  t=s*radians(theta);b=jawpoint(t,k);p=b+np.array([-.26*s,.31,0]);p[2]+=.38 if k==8 else -.45
  d=steps[0]; q=p+np.array([-.4*s,-.04,d]);pts=[p,(.8*p+.2*q),(.28*p+.72*q),q]
  tube(None,label+('.左' if s==1 else '.右'),pts,[(1.13,.72),(1.02,.66),(.6,.45),(.06,.06)],4,cols[4],2,12)
 pts=[]
 for u in np.linspace(0,1,7):
  uv=(.24+.16*u,.98+.065*(1-(u-1)**2)+.02*u)
  pp=eyep(s,uv,.125);pts.append(pp)
 tube(None,'眼上褶线 · '+str(s),pts,[.05,.14,.22,.25,.20,.12,.025],8,cols[4],2,8)
branchUV={}
for h in [h for h in holes if h['name'] in ['arm','leg','tail']]:
 ep=edgepoints(h);s=h['s'];ph=loop_phi(ep,h);prev=patchring(ep);outgroups=[]
 def append(ps,mi=0):
  global prev
  nex=[M.vert(p) for p in ps];M.link(prev,nex,mi);prev=nex;outgroups.append(nex)
 if h['name']=='arm':
  # shoulder, elbow, forearm, tapering wrist, flattened palm; angle down and toward us.
  for x,y,z,wy,hz,tilt in [(15.9,-1.1,49.9,7.85,6.85,.52),(18.25,-2.02,48.5,7.45,6.3,.60),(20.7,-3.85,46.6,6.8,5.7,.65),(23.4,-6.50,43.3,6.03,5.13,.69),(25.85,-9.7,41.0,5.60,4.45,.70),(28.1,-13.35,39.5,4.96,4.01,.56),(30.85,-16.8,38.4,4.05,3.02,.43)]:
   append([[s*(x+tilt*hz*sin(p)+.29*wy*cos(p)),y+wy*cos(p),z+hz*sin(p)+.14*wy*cos(p)] for p in ph])
  # A palm with three genuinely separated digit tubes. Two shared bridges form the interdigital web.
  # Distal palm rolled from the shoulder plane; the fan is visible in both a front and a top view.
  # Build a real hand coordinate frame from wrist to metacarpals. Unlike the previous skewed frame
  # this produces a rounded palm which doesn't collapse on a three-quarter camera.
  W=np.array([s*30.85,-16.8,38.4]);C=np.array([s*34.05,-20.75,36.95]);D=C-W;D/=np.linalg.norm(D)
  Y0=np.array([s*.18,.87,.46]);Y=Y0-D*np.dot(Y0,D);Y/=np.linalg.norm(Y)
  Z=np.cross(D,Y)*s
  if Z[2]<0:Z=-Z
  original=[pos(i) for i in prev]
  for frac,wy,hz in [(.19,3.34,2.59),(.43,4.15,3.13),(.71,4.91,3.43),(1.,4.88,2.98)]:
   P=W+(C-W)*frac+Z*.28*sin(pi*frac)
   arr=[]
   for base,p in zip(original,ph):
    wide=cos(p);high=sin(p);ridge=.22*(1-wide*wide)*max(0,high)
    dst=P+Y*(wy*wide)+Z*(hz*high+ridge)+D*(.39*(1-wide*wide)*frac)
    blend=min(1,frac*3.8);arr.append((1-blend)*base+blend*dst)
   append(arr)
  order=np.argsort(ph);pd=ph[order];end=[prev[i] for i in order];K=len(end)
  def nearest(q):return int(np.argmin(np.abs(pd-q)))
  bl,br,tr,tl=[nearest(q) for q in [-1.93,-1.21,1.21,1.93]]
  w1=M.vert((pos(end[bl])+pos(end[tl]))/2+[s*.68,0,0]);w2=M.vert((pos(end[br])+pos(end[tr]))/2+[s*.69,0,0])
  chunks=[end[tl:]+end[:bl+1]+[w1],end[bl:br+1]+[w2]+end[tr:tl+1]+[w1],end[br:tr+1]+[w2]]
  for k,ring in enumerate(chunks):
   start=np.mean([pos(i) for i in ring],axis=0)
   aims=[D*2.40-Y*1.67+Z*.15,D*3.40+Z*.08,D*2.38+Y*1.41-Z*.04]
   aim=aims[k];dirs=[pos(i)-start for i in ring];T=aim/np.linalg.norm(aim)
   Y1=Y-T*np.dot(Y,T);Y1/=np.linalg.norm(Y1);Z1=np.cross(T,Y1)
   RY=1.48 if k==1 else 1.49;RZ=1.61
   for w,rad in [(.12,1.00),(.31,1.04),(.54,.92),(.72,.76),(.86,.56),(.96,.32),(.995,.16)]:
    cen=start+aim*w+Z*(.23*sin(w*pi))-.10*Z*w*w;vals=[]
    for dv in dirs:
     a=atan2(np.dot(dv,Z1)/RZ,np.dot(dv,Y1)/RY);blend=1-exp(-w*4.4)
     dd=dv*(1-blend)+(Y1*(cos(a)*RY)+Z1*(sin(a)*RZ))*blend
     vals.append(M.vert(cen+dd*rad))
    nex=vals;M.link(ring,nex);ring=nex
   M.face(ring)
 if h['name']=='leg':
  # Upward/lateral split beneath the belly: the innermost ring always descends from the groin.
  # Knees track forwards; heel sits behind knee rather than directly below it.
  for xc,y,z,ry,rx,tilt in [(16.0,-2.2,22.8,11.98,9.55,1.38),(17.30,-3.7,21.0,11.88,9.17,1.09),(18.26,-4.7,18.8,11.2,8.60,.79),(18.0,-5.0,16.25,10.15,7.64,.49),(17.22,-4.2,13.1,8.5,6.75,.28),(15.85,-1.85,9.6,6.65,5.39,.08),(15.40,.35,7.15,5.68,4.72,0)]:
   den=sqrt(1+tilt**2);append([[s*(xc+rx*sin(p)/den),y+ry*cos(p),z+rx*sin(p)*tilt/den] for p in ph])
  # The shin turns into a swept heel, arch and broad forefoot. Then split real toebeds with shared webbing,
  # and taper the same mesh into each ivory claw. No floating nail overlays or flat-cut blocks.
  fw=np.array([s*.61,-.7924,0]);side=np.array([s*.7924,.61,0]);origin=np.array([s*15.40,.35,0]);Z=np.array([0,0,1])
  local=[]
  for angle in ph:
   v=np.array([s*sin(angle),cos(angle),0]);local.append((np.dot(v,side),np.dot(v,fw)))
  for fc,zc,tilt,reach,wide in [(0,5.58,.49,6.42,5.12),(.9,4.0,.67,6.80,5.48),(2.65,2.82,.81,6.12,5.86),(4.85,2.48,.96,4.64,6.35),(7.32,2.56,.995,3.48,6.83),(9.74,2.54,1,2.6,6.50)]:
   ps=[]
   for lateral,dorsal in local:
    zz=max(.11,zc+tilt*reach*dorsal)+.08*(1-lateral*lateral)*max(0,-dorsal+.05)
    ps.append(origin+fw*(fc+sqrt(max(0,1-tilt**2))*reach*dorsal)+side*(wide*lateral)+[0,0,zz])
   append(ps)
  angles=np.array([atan2(z,y) for y,z in local]);order=np.argsort(angles);pd=angles[order];end=[prev[i] for i in order]
  near=lambda q:int(np.argmin(abs(pd-q)));bl,br,tr,tl=[near(q) for q in [-1.91,-1.23,1.23,1.91]]
  w1=M.vert((pos(end[bl])+pos(end[tl]))/2+fw*.6);w2=M.vert((pos(end[br])+pos(end[tr]))/2+fw*.6)
  chunks=[end[tl:]+end[:bl+1]+[w1],end[bl:br+1]+[w2]+end[tr:tl+1]+[w1],end[br:tr+1]+[w2]]
  for kk,ring in enumerate(chunks):
   k=kk-1;start=np.mean([pos(i) for i in ring],axis=0)
   aim=fw*(6.25-.83*abs(k))+side*(k*1.88)
   dirs=[pos(i)-start for i in ring]
   for w,rad,claw in [(.23,.96,0),(.39,.86,0),(.51,.78,0),(.54,.75,0),(.62,.67,0),(.68,.60,4),(.80,.46,4),(.91,.29,4),(.978,.13,4),(.998,.055,4)]:
    cen=start+aim*w;cen[2]=start[2]*(1-w)+.36*w+.35*sin(w*pi)
    arr=[]
    for dv in dirs:
     R1=1.67 if k==0 else 1.59;R2=1.36
     a=atan2(dv[2]/R2,np.dot(dv,side)/R1);blend=1-exp(-w*4.8)
     target=side*cos(a)*R1+Z*sin(a)*R2
     pp=cen+(dv*(1-blend)+target*blend)*rad;pp[2]=max(.085,pp[2]);arr.append(M.vert(pp))
    M.link(ring,arr,claw);ring=arr
   M.face(ring,4)
 if h['name']=='tail':
  # centerline in sagittal plane, gentle lateral bend near tip; the local ventral half stays light.
  vals=[(0,15.2,21.3,7.8,7.5),(0,18.9,20,7.2,6.8),(.25,23.2,19.2,6.2,5.9),(.58,28.8,19.1,5.45,5.3),(1.05,34.5,20.1,4.73,4.7),(1.32,40,22.25,4.17,4.2),(1.45,45,25.9,3.64,3.6),(1.2,49.1,30.35,3.08,3.15),(.85,51.8,35.15,2.44,2.6),(.4,53.4,40.2,1.8,2.),(0,54.15,45,1.25,1.45),(-.05,54.3,48.,.7,.82)]
  tail_loops=[]
  for n,(x,y,z,rx,rz) in enumerate(vals):
   if n+1<len(vals):dy=vals[n+1][1]-y;dz=vals[n+1][2]-z
   else:dy=.15;dz=3
   thicker=1+.31*exp(-((y-32)/15)**2);rx*=thicker;rz*=thicker
   yz=sqrt(dy*dy+dz*dz)
   x += 14.0*max(0,(y-18)/36)**1.35
   ps=[[x-rx*cos(p),y-rz*sin(p)*dz/yz,z+rz*sin(p)*dy/yz] for p in ph]
   append(ps,lambda i:9 if sin((ph[i]+ph[(i+1)%len(ph)])/2)<-.68 else 0)
   tail_loops.append((prev.copy(),ph.copy(),n))
  M.face(prev)
# Project the ventral paint on the actual deformed xyz surface, incl. 3D branch patches.
# The smooth signed transverse coordinate includes front-to-back curvature, not a 2D rectangular island.
for fi,face in enumerate(M.f):
 co=np.array([M.v[j] for j in face]); center=co.mean(axis=0)
 if M.m[fi] in [0,1,9] and center[2]<58.8 and center[1]<16.9:
  arr=[]
  side_sign=1 if center[0]>=0 else -1
  for x,y,z in co:
   eff=abs(x)+.067*max(0,y+3.2)**2
   eff+=np.clip((13-z)/4,0,1)*max(0,abs(x)-5)*.75
   arr.append((.5+side_sign*min(eff,35)/80,z/100))
  M.m[fi]=1;M.uv[fi]=arr
# Paint the underside as one continuous curved ribbon at the pelvis/caudal junction.
# Tail core and rear pelvis share numerical pigment coordinates at attachment.
def vent_sdf(pt):
 x,y,z=pt
 if y<19:
  width=3.05-.09*max(0,15-y)
  low=10.72+.10*(y-14)
  return (np.sqrt(((x/max(1.5,width))**2)+((max(0,z-10)/max(2,low-10))**2))-1)*5.1
 # caudal ellipses relative to centerline and its local ventral direction
 seg=np.array([[q[0]+14*max(0,(q[1]-18)/36)**1.35,q[1],q[2]] for q in vals])
 pt=np.array(pt);delta=seg[1:]-seg[:-1];fr=np.clip(np.sum((pt-seg[:-1])*delta,axis=1)/np.sum(delta**2,axis=1),0,1);nn=np.argmin(np.sum((pt-seg[:-1]-delta*fr[:,None])**2,axis=1))
 center=seg[nn]+fr[nn]*delta[nn];d=delta[nn]/np.linalg.norm(delta[nn]);normal=np.array([0,-d[2],d[1]]);normal/=np.linalg.norm(normal)
 radius=vals[nn][4]*(1-fr[nn])+vals[nn+1][4]*fr[nn]
 return np.dot(pt-center,normal)+radius*(1+.31*exp(-((y-32)/15)**2))*(.83+.10*exp(-((y-22)/9)**2))
for fi,face in enumerate(M.f):
 if M.m[fi] not in [0,1,9]:continue
 co=np.array([M.v[j] for j in face]);cen=co.mean(axis=0)
 if (cen[1]>=7.5 and cen[2]<31) or cen[1]>=20:
  uv=[]
  for pnt in co:
   sd=vent_sdf(pnt)
   # Encode along the same atlas row with known boundary (z=35 -> halfwidth ~14.7).
   v=.35
   uv.append((.5+(14.72+np.clip(sd,-8,9))/80,v))
  M.m[fi]=1;M.uv[fi]=uv
for sign in [-1,1]:
 j=(sign*9)%N
 ids={rings[at('j',ii)][j] for ii in range(4,10)}
 keep=rings[at('j',5)][j]
 pt=jawpoint(sign*radians(54),5);M.v[keep]=tuple(pt)
 nf=[];nm=[];nu=[]
 for face,mi,uv in zip(M.f,M.m,M.uv):
  arr=[];uc=[]
  for ix,iv in enumerate(face):
   vv=keep if iv in ids else iv
   if vv not in arr:
    arr.append(vv)
    if uv is not None:uc.append(uv[ix])
  if len(arr)>=3:nf.append(arr);nm.append(mi);nu.append(uc if uv is not None else None)
 M.f,M.m,M.uv=nf,nm,nu
skin=M.obj('皮肤 · 颅面口腔胸腹四肢尾一体',cols[0],2)
# flame: irregular sculpted outer red, gold and orange flow with staggered ridges following length.
# Not disconnected nested pointed spheres; a primary flame and three wisps intersect inside common plume.
def fire():
 data=np.load(ROOT/'textures/尾焰几何场.npz');raw=data['p'];faces=data['faces'];mm=Model()
 for x,y,z in raw:mm.vert([14.2+x*1.38,54+y*1.25,41+(z-41)*1.16])
 for fa in faces:mm.face(fa.tolist(),10)
 o=mm.obj('尾端火焰 · 连续实体与明暗色舌',cols[3],0)
 ma=mat('尾焰 · 连续体积原绘','ffc131',rough=.88)
 att=o.data.color_attributes.new(name='焰彩',type='FLOAT_COLOR',domain='POINT')
 g=lambda cc:np.array(rgb(cc)[:3])
 h0,h1,h2,h3=[g(k) for k in ('ffe443','ffcd29','ff9624','fa532d')]
 for i,(x,y,z) in enumerate(raw):
  th=atan2(y-.8,x+.3)
  wave=2.1*sin(3*th+.12*z)+2.7*sin(2*th-.17*z)+1.1*sin(th*5+.11*z)
  k=z-wave
  def blend(a,b,start,finish):return a+(b-a)*np.clip((k-start)/(finish-start),0,1)
  co=blend(h0,h1,43,49.0);co=blend(co,h2,49.0,51.0);co=blend(co,h3,51.8,55.8)
  att.data[i].color=(*co,1.)
 n=ma.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name=att.name;bs=ma.node_tree.nodes['Principled BSDF'];ma.node_tree.links.new(n.outputs['Color'],bs.inputs['Base Color']);ma.node_tree.links.new(n.outputs['Color'],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.57;bs.inputs['Base Color'].default_value=(.42,.3,.16,1);bs.inputs['Specular IOR Level'].default_value=.05
 for pp in o.data.polygons:pp.material_index=0
 o.data.materials.clear();o.data.materials.append(ma)
 return o
fire()
# Surface fairing of the shoulder/armpit and concentric crotch–thigh junctions only.
# Ring construction can double back locally; relaxation opens the fold without generating separate body parts.
from scipy.sparse import coo_matrix,diags
me=skin.data; xyz=np.array([list(v.co) for v in me.vertices])/.006;inds=np.array([list(e.vertices) for e in me.edges]);edges=np.vstack([inds,inds[:,::-1]])
cc=coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(len(xyz),len(xyz))).tocsr()
adj=diags(1/np.maximum(1,np.array(cc.sum(axis=1)).ravel()))@cc
xx,yy,zz=xyz.T.copy();r=np.abs(xx)
hips=np.exp(-((r-12.9)/7.8)**4-((zz-17.7)/11.7)**4-((yy-.5)/15.8)**6)
arms=np.exp(-((r-15.8)/8.1)**4-((zz-48)/8.95)**4-((yy+.5)/12.2)**6)
tailneck=np.exp(-(xx/8.2)**4-((yy-15.6)/6.1)**4-((zz-14.4)/5.4)**4)*.80
fingerweb=np.exp(-((r-33.3)/4.7)**4-((yy+21.)/5.7)**4-((zz-38.5)/5.65)**4)*.61
weight=np.maximum.reduce([hips,arms,tailneck,fingerweb])*.70
for step in range(int(os.environ.get('FAIR','13'))):xyz+=(adj@xyz-xyz)*weight[:,None]
for v,pt in zip(me.vertices,xyz):v.co=pt*.006
# Single continuous anatomical paint field: front apron and rear tail underside blend numerically.
# No rectangular face island may determine where pigment changes at the near hip.
paintZ=np.array([0,7.8,9.45,11,13.5,16,18,20,24,30,36,40,46,49.3,51.6,53.2,54.4,55.1,100])
paintW=np.array([0,0,3.5,7.35,10.2,12.5,13.9,14.85,15.8,15.7,14.51,13.65,11.95,10.33,8.45,6.0,3.35,0,0])
PW=PC(paintZ,paintW);uvlayer=me.uv_layers.active;memo={}
def ribbon(idx):
 if idx in memo:return memo[idx]
 x,y,z=xyz[idx];width=float(PW(np.clip(z,0,100)))
 ef=abs(x)+.080*max(0,y+3.2)**2+np.clip((13-z)/4,0,1)*max(0,abs(x)-5)*.75
 front=ef-width
 # no apron around the exposed rear of the thighs and rump
 if y>4:front+=np.clip((y-4)/6,0,1)*1.4
 tail=max(vent_sdf((x,y,z)),(9.4-y)*1.4) if y>4.5 else 200.
 k=1.15;h=max(k-abs(front-tail),0.)/k;sd=min(front,tail)-h*h*k*.25
 rear=np.clip((y-17)/10,0,1);rear=rear*rear*(3-2*rear)
 vv=z*(1-rear)+35*rear;uu=float(PW(np.clip(vv,0,100)))+sd
 memo[idx]=(min(37,max(-.25,uu)),vv/100);return memo[idx]
for poly in me.polygons:
 if poly.material_index not in (0,1,9):continue
 pts=xyz[np.array(poly.vertices)];center=pts.mean(axis=0)
 if center[2]>58.8 and center[1]<22:continue
 sign=1 if center[0]>=0 else -1
 for ix,lp in zip(poly.vertices,poly.loop_indices):
  uu,vv=ribbon(ix);uvlayer.data[lp].uv=(.5+sign*uu/80,vv)
 poly.material_index=1
assert np.isfinite(xyz).all(), 'nonfinite skin cage'
me.update()
# Anatomical sagittal sweep: use a wide muzzle/forehead, anterior head carriage on the trunk, and a compact torso.
# Same spatial transform on every corresponding facial feature/pad avoids registration drift.
for ob in [ob for ob in bpy.data.objects if ob.type=='MESH']:
 for ve in ob.data.vertices:
  xx,yy,zz=np.array(ve.co)/.006
  def smooth(x):x=np.clip(x,0.,1.);return x*x*(3-2*x)
  # Tail and hind leg must not be dragged along with the cranium.
  if yy>16:
   # Hindquarters into the longer 3DS tail. Do not stretch the flame itself: translate its whole volume.
   isfire=ob.name.startswith('尾端火焰')
   vy=54 if isfire else yy
   vz=float(np.clip((vy-16)/38,0,1))
   extra_y=11.8*vz**1.25;extra_z=4.8*vz**2.7
   ve.co.y+=extra_y*.006;ve.co.z+=extra_z*.006
   if yy>23:continue
   yy+=extra_y;zz+=extra_z
  # Posterior pelvic mass fans back from the lumbar spine. A sagittal diagonal, not a vertical pole.
  yy+=2.85*np.clip((yy+7)/16,0,1)*np.clip((25-yy)/8,0,1)*exp(-((zz-25)/14.7)**2)

  # The occiput continues directly down into the nape and upper back; the side profile is not an egg balanced on a stalk.
  yy+=5.32*exp(-((zz-58.5)/11.4)**2)*smooth((yy-.5)/10.3)
  # Anatomical shallow scapula and thoracic lift under the front half of the shoulder blade.
  zz+=2.5*exp(-((abs(xx)-12.4)/6.4)**2-((yy-1.8)/8.)**2-((zz-54.7)/6.5)**2)
  headw=smooth((zz-55.0)/12)
  width=1+.073*headw
  width+=.005*exp(-((zz-71.4)/4.6)**2-((yy+7)/15)**2)
  xx*=width
  yy-=6.8*smooth((zz-22)/47)
  yy=(yy+7)*(1+.07*headw)-7
  # Broaden rear lower mandibular volume into the throat; remove the cutout under the chin.
  if zz>54 and zz<64 and yy<1:
   yy-=.80*exp(-((zz-57.8)/4.)**2-((yy+17)/9)**2)
  # 3DS standing profile: head is lower and broader than the first egg-shaped pass.
  zo=zz-1.3*smooth((zz-54)/12)-2.1*smooth((zz-74)/26)
  ve.co=Vector((xx*.006,yy*.006,zo*.006))
 assert np.isfinite(np.array([list(v.co) for v in ob.data.vertices])).all(), 'nonfinite: '+ob.name
 ob.data.update()
# A sagittal dorsal-guide trace from the unmodified 3DS side image: align crown/foot and
# measure the posterior boundary on rows above the tail. The occiput does not flare out
# and then contract into a second collar; the upper back carries forward into the cranium.
dorsal=PC([0,13,19,25,32,35,38,41,44,47,50,52,54,56,58,60,62,64,66,68,70,72,76,80,84,88,92,96,100],
 [0,0,1.45,4.0,7.1,7.75,7.92,8.0,7.2,6.85,6.20,5.18,3.72,2.63,1.76,-.20,-1.72,-2.70,-3.32,-3.29,-2.77,-2.50,-2.2,-1.9,-1.65,-2.50,-2.65,-2.05,0])
for ob in [ob for ob in bpy.data.objects if ob.type=='MESH']:
 for v in ob.data.vertices:
  x,y,z=np.array(v.co)/.006;h=z/.966
  w=np.clip((y+4.2)/11.7,0,1);w=w*w*(3-2*w)
  t=np.clip((y-17)/18,0,1);t=t*t*(3-2*t)
  v.co.y+=float(dorsal(np.clip(h,0,100)))*w*(1-t)*.006
 ob.data.update()
for o in list(bpy.data.objects):
 if o.type=='MESH':o['用途']='从零造型；美术闸门候选，尚未绑定'
# Look-dev studio: clean white backdrop, no floor baked into model. Diffuse neutral fill, subtle direction.
sc.render.engine='CYCLES';sc.cycles.samples=int(os.environ.get("SAMPLES","45"));sc.cycles.use_denoising=False;sc.world=bpy.data.worlds.new('无色环境光');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.7,.72,.74,1);bg.inputs[1].default_value=.77
sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0
def light(n,pos,power,size):
 data=bpy.data.lights.new(n,'AREA');data.energy=power;data.shape='DISK';data.size=size;o=bpy.data.objects.new(n,data);stage.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.34))-o.location).to_track_quat('-Z','Y').to_euler()
light('主光',(-1.05,-1.8,2.2),50,1.7);light('反光',(1.7,-.55,1.2),10,1.9);light('背光',(-.4,1.4,1.7),35,1.15)
camd=bpy.data.cameras.new('检视');cam=bpy.data.objects.new('检视',camd);stage.objects.link(cam);sc.camera=cam;camd.type='ORTHO';camd.ortho_scale=.72
sc.render.resolution_x=int(os.environ.get('SIZE','760'));sc.render.resolution_y=sc.render.resolution_x;sc.render.resolution_percentage=100;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
def camset(a,e,look=(0,.055,.30),scale=.72):
 camd.ortho_scale=scale;t=radians(a);v=radians(e);pos=Vector((sin(t)*cos(v),-cos(t)*cos(v),sin(v)));cam.location=Vector(look)+pos*2.45;cam.rotation_euler=(-pos).to_track_quat('-Z','Y').to_euler()
def saveview(label,a,e,look,scale):
 camset(a,e,look,scale);sc.render.filepath=str(OUT/('004-小火龙-'+label+'.png'));bpy.ops.render.render(write_still=True)
camset(29,5)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'004小火龙-全新造型.blend'),compress=True)
if os.environ.get('ONLYBUILD'):sys.exit()
items=[('斜前裸渲',29,8,(0,.018,.29),.672),('正面裸渲',0,1,(0,.0,.30),.686),('侧面裸渲',90,0,(0,.092,.291),.71),('背面裸渲',180,2,(0,.06,.30),.686),('面部特写',19,5,(0,-.060,.453),.324)]
for x in items:
 if not os.environ.get("VIEW") or x[0] in os.environ["VIEW"]:saveview(*x)
clay=mat('临时 · 中性灰泥','aeb1b2')
for o in bpy.data.objects:
 if o.type=='MESH':
  for slot in o.material_slots:slot.material=clay
for x in [items[0],items[1],items[2],items[3],items[4]]:
 if not os.environ.get('VIEW') or '灰模' in os.environ['VIEW']:saveview('灰模'+x[0],*x[1:])
