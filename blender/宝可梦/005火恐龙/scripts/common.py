from pathlib import Path
import bpy,math,sys,os,json
import numpy as np
from mathutils import Vector as V,Matrix
from math import sin,cos,pi,sqrt
D=Path(__file__).resolve().parents[1]
SPECS={'Idle':49,'Walk':33,'Run':25,'Jump':35,'Attack':29,'Hit':25}
def rigreset(r):
 if r.animation_data:r.animation_data.action=None
 r['ik_fk']=1.;r['blink_L']=0.;r['blink_R']=0.
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update()
def mixw(xs):
 out={};total=sum(z[1] for z in xs)
 for n,v in xs:
  if v>0:out[n]=out.get(n,0)+v/total
 return out
def interpweight(v,knots):
 for (x,a),(y,b) in zip(knots,knots[1:]):
  if x<=v<=y:return mixw([(a,1-(v-x)/(y-x)),(b,(v-x)/(y-x))])
 return {knots[0 if v<knots[0][0] else -1][1]:1.}
def linear(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def colrgb(h):return tuple(linear(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
def material(n,h,tex=None,emit=0):
 m=bpy.data.materials.new(n);m.diffuse_color=colrgb(h);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=.78;bs.inputs['Specular IOR Level'].default_value=.15
 if tex:
  im=bpy.data.images.load(str(D/'textures'/tex),check_existing=True);im.pack();im.filepath='//textures/'+tex
  it=m.node_tree.nodes.new('ShaderNodeTexImage');it.image=im;m.node_tree.links.new(it.outputs['Color'],bs.inputs['Base Color'])
  if tex=='eye.png':m.node_tree.links.new(it.outputs['Alpha'],bs.inputs['Alpha']);m.surface_render_method='DITHERED'
 if emit:
  bs.inputs['Emission Color'].default_value=colrgb(h);bs.inputs['Emission Strength'].default_value=emit
 return m
def armshape(p):
 x,y,z=p;f=min(1,max(0,(.558-z)/.176));return (x+.030*f,y+.075*f-.012*math.exp(-((z-.55)/.034)**2),z)
def limb(side,kind):
 s=1 if side=='L' else -1
 pts=[(.107,-.014,.621),(.268,-.003,.535),(.320,-.131,.412),(.331,-.151,.371)] if kind=='Arm' else [(.117,.019,.288),(.186,-.071,.172),(.201,.009,.078),(.205,-.126,.036)]
 return [V((s*x,y,z)) for x,y,z in ([armshape(p) for p in pts] if kind=='Arm' else pts)]
tail=[(0,.110,.225),(.008,.244,.173),(.017,.379,.150),(.019,.516,.166),(.020,.655,.225),(.020,.731,.334),(.015,.750,.449)]
