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

def limb(side,kind):
 s=1 if side=='L' else -1
 aa=[(.087,-.018,.289),(.128,-.042,.273),(.152,-.080,.252),(.154,-.124,.231)] if kind=='Arm' else [(.068,.020,.125),(.093,-.004,.081),(.099,.011,.035),(.109,-.038,.014)]
 return [V((s*x,y,z)) for x,y,z in aa]
tail=[(0,.046,.121),(0,.090,.088),(0,.128,.073),(0,.171,.076),(0,.204,.098),(0,.213,.135)]

def tailref(p):
 x,y,z=p;t=max(0,min(1,(y-.058)/.19));return (x+.036*t*t*(3-2*t),y+max(0,y-.060)*.26,.07+(z-.07)*(1+.08*t))
tail=[tailref(p) for p in tail]
