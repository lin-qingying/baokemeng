# Blender 4.3+: blender -b -t 2 -P scripts/build.py
import bpy,bmesh,sys,math,os,json,struct
from pathlib import Path
from mathutils import Vector, Quaternion, Euler, Matrix
from math import sin,cos,pi,sqrt,radians
P=Path(__file__).resolve().parents[1]; S=P/'scripts'; V=Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.render.fps=24
sc.render.threads_mode='FIXED';sc.render.threads=2; bpy.context.preferences.filepaths.save_version=0
def coll(n,parent):
 c=bpy.data.collections.new(n);parent.children.link(c);return c
top=coll('模型 · Creature',sc.collection)
G=[coll(n,top) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']]
R=coll('骨架 · Rig',sc.collection); sceneRig=coll('审查 · Cameras and lights',sc.collection)
COL=['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向']
M={}
def lin(a):
 a=a/255;return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
def mat(n,hex,em=0):
 rgb=tuple(lin(int(hex[i:i+2],16)) for i in (0,2,4)); m=bpy.data.materials.new(n);m.diffuse_color=(*rgb,1);m.use_nodes=True; bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=.78;bs.inputs['Specular IOR Level'].default_value=.17
 if em:bs.inputs['Emission Color'].default_value=(*rgb,1);bs.inputs['Emission Strength'].default_value=em
 M[n]=m
for k,c,e in [('Skin','E88E49',0),('Cream','F5DB9F',0),('Wing','327E8E',0),('WingFold','286E81',0),('Claw','F7F1DE',0),('Lip','6F3C3B',0),('Tongue','CF7F87',0),('Eye','F7F5E8',0),('Iris','2D879B',0),('Pupil','1F3640',0),('Naris','633D30',0),('Fire','F55A2F',.35),('Amber','FFAD39',.45),('Sun','FFF083',.5)]:mat(k,c,e)
bones={};chains={}
def bone(n,h,t,p=None,g=3,d=True):
 bones[n]=(V(h),V(t),p,g,d);return n
def side(p,s):return V((p[0]*s,p[1],p[2]))
def weights(n):
 if isinstance(n,str):return {n:1}
 return n
def mix(a,b,f):
 a,b=weights(a),weights(b);z={k:(1-f)*a.get(k,0)+f*b.get(k,0) for k in set(a)|set(b)};return {k:v for k,v in z.items() if v>1e-7}
class Cage:
 def __init__(self,name,g):
  self.n=name;self.g=g;self.v=[];self.w=[];self.f=[];self.m=[];self.uv=[]
 def vert(self,p,w):
  self.v.append(V(p));self.w.append(weights(w));return len(self.v)-1
 def face(self,ids,m='Skin',uv=None):
  self.f.append(tuple(ids));self.m.append(m);self.uv.append(uv)
 def ring(self,pts,w):
  return [self.vert(p,w if not callable(w) else w(i,p)) for i,p in enumerate(pts)]
 def join(self,a,b,m='Skin'):
  for j in range(len(a)):
   k=(j+1)%len(a);self.face((a[j],a[k],b[k],b[j]),m(j) if callable(m) else m)
 def cap(self,r,m='Skin'):self.face(r,m)
 def object(self,sub=1):
  me=bpy.data.meshes.new(self.n+'.Cage');me.from_pydata(self.v,[],self.f);me.update();o=bpy.data.objects.new(self.n,me);G[self.g].objects.link(o)
  names=list(dict.fromkeys(self.m));[me.materials.append(M[m]) for m in names]
  for f,m in zip(me.polygons,self.m):f.material_index=names.index(m);f.use_smooth=True
  if any(u is not None for u in self.uv):
   uv=me.uv_layers.new(name='Body paint'); 
   for fa,co in zip(me.polygons,self.uv):
    for li,pos in zip(fa.loop_indices,(co or [(0,0)]*len(fa.loop_indices))):uv.data[li].uv=pos
  vg={}
  for i,w in enumerate(self.w):
   for k,val in w.items():
    if k not in vg:vg[k]=o.vertex_groups.new(name=k)
    vg[k].add([i],val,'REPLACE')
  bm=bmesh.new();bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();me.update()
  if sub:mod=o.modifiers.new('Editable limit surface','SUBSURF');mod.levels=sub;mod.render_levels=sub
  objects.append(o);return o
def stable_frame(t,hint):
 t=V(t).normalized();u=V(hint)-t*t.dot(V(hint));u.normalize();v=t.cross(u).normalized();return u,v
def tube(n,pts,radii,ws,material='Skin',g=2,seg=10,hint=(1,0,0),sub=1):
 c=Cage(n,g);prev=None
 for i,p in enumerate(pts):
  p=V(p);u,v=stable_frame(V(pts[min(i+1,len(pts)-1)])-V(pts[max(0,i-1)]),hint);ra=radii[i];rx,ry=ra if isinstance(ra,(list,tuple)) else (ra,ra)
  ring=c.ring([p+u*rx*cos(2*pi*j/seg)+v*ry*sin(2*pi*j/seg) for j in range(seg)],ws[i] if isinstance(ws,list) else ws)
  if prev is not None:c.join(prev,ring,material if isinstance(material,str) else lambda j:material(i,j))
  else:c.cap(ring,material if isinstance(material,str) else material(i,0))
  prev=ring
 c.cap(prev,material if isinstance(material,str) else material(len(pts)-1,0));return c.object(sub)
def oval(n,p,U,Z,dx,dz,dy,m,w,g=4,seg=16):
 u=V(U).normalized();z=V(Z).normalized();v=u.cross(z).normalized();p=V(p);c=Cage(n,g);rings=[]
 for a in [-1.545,-1.20,-.66,0,.66,1.20,1.545]:
  rr=c.ring([p+z*dz*sin(a)+(u*dx*cos(2*pi*j/seg)+v*dy*sin(2*pi*j/seg))*cos(a) for j in range(seg)],w)
  if rings:c.join(rings[-1],rr,m)
  rings.append(rr)
 c.cap(rings[0],m);c.cap(rings[-1],m);return c.object()
objects=[]
def execfile(n):exec(compile((S/n).read_text(),str(S/n),'exec'),globals())
execfile('anatomy.py');execfile('surface.py');execfile('facewing.py');execfile('rig.py');execfile('widgets.py');execfile('motion.py');execfile('output.py')
