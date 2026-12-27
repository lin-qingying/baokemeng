"""Small editable control-cage primitives; all positions are metres in common armature space."""
import bpy,bmesh,math
from mathutils import Vector
from math import sin,cos,pi
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parents[1]
V=Vector
def lerp(a,b,t):return a*(1-t)+b*t
def clamp(x):return min(1,max(0,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def mixweight(a,b,t):
 t=clamp(t)
 return {k:v for k,v in ((a,1-t),(b,t)) if v>.000001}
def color(hex):
 a=[int(hex[i:i+2],16)/255 for i in (0,2,4)]
 return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in a]+[1]
def material(n,c,img=None,rough=.82):
 m=bpy.data.materials.new(n);m.use_nodes=True;m.diffuse_color=color(c);p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=color(c);p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=.23
 if img:
  im=bpy.data.images.load(str(img),check_existing=True);im.pack();node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;node.location=(-320,310);m.node_tree.links.new(node.outputs[0],p.inputs['Base Color'])
 return m
def mesh(n,verts,faces,weights,mat,col,sub=1,uv=None):
 m=bpy.data.meshes.new(n);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(n,m);col.objects.link(o);m.materials.append(mat)
 if uv:
  l=m.uv_layers.new(name='UVMap')
  for poly in m.polygons:
   for ii in poly.loop_indices:l.data[ii].uv=uv[m.loops[ii].vertex_index]
 bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free()
 for p in m.polygons:p.use_smooth=True
 for i,w in enumerate(weights):
  if isinstance(w,str):w={w:1}
  for b,z in w.items():(o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i],z,'REPLACE')
 if sub:
  sm=o.modifiers.new('Cage smoothing','SUBSURF');sm.levels=sub;sm.render_levels=sub
 return o
def loft(n,rows,weights,mat,col,sub=1):
 verts=[pt for row in rows for pt in row];m=len(rows[0]);faces=[tuple(range(m-1,-1,-1)),tuple(range(len(verts)-m,len(verts)))]
 for r in range(len(rows)-1):
  for j in range(m):a=r*m+j;b=r*m+(j+1)%m;faces.append((a,b,b+m,a+m))
 return mesh(n,verts,faces,[weights(p) if callable(weights) else weights for p in verts],mat,col,sub)
def zring(x,y,z,rx,ry,n=16,power=1):
 return [(x+rx*math.copysign(abs(sin(t))**power,sin(t)),y-ry*math.copysign(abs(cos(t))**power,cos(t)),z) for t in [j*2*pi/n for j in range(n)]]
def ell(n,c,r,w,mat,col,sub=1,seg=16):
 rows=[zring(c[0],c[1],c[2]+r[2]*sin(t),r[0]*cos(t),r[1]*cos(t),seg) for t in [-1.55,-1.28,-.88,-.45,0,.45,.88,1.28,1.55]]
 return loft(n,rows,w,mat,col,sub)
def spherepoly(name,poly,depths,center,weights,mat,c,sub=1):
 # outline in XZ; ring depths provide editable triangular lobe/ear silhouette
 rows=[]
 for y,s in depths:rows.append([(center[0]+(x-center[0])*s,y,center[1]+(z-center[1])*s) for x,z in poly])
 return loft(name,rows,weights,mat,c,sub)
def texture(name,w,h,draw):
 # 2x master, minify for clean painted contours
 im=Image.new('RGB',(w,h),'white');draw(ImageDraw.Draw(im),w,h);p=D/'textures'/name;im.save(p);return p
