from pathlib import Path
import bpy,math,sys,os,json
import numpy as np
from mathutils import Vector as V,Matrix
from math import sin,cos,pi,sqrt
D=Path(__file__).resolve().parents[1]
SPECS={'Idle':33,'Walk':29,'Run':23,'Jump':29,'Attack':23,'Hit':19}
def rigreset(r):
 if r.animation_data:r.animation_data.action=None
 r['ik_fk']=1.;r['blink_L']=0.;r['blink_R']=0.
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 r.update_tag();bpy.context.view_layer.update()
def colrgb(h):
 sr=[int(h[i:i+2],16)/255 for i in (0,2,4)]
 return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in sr)+(1.,)
def material(n,h,tex=None):
 m=bpy.data.materials.new(n);m.diffuse_color=colrgb(h);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=.78;b.inputs['Specular IOR Level'].default_value=.16
 if tex:
  im=bpy.data.images.load(str(D/'textures'/tex));im.pack();im.filepath='//textures/'+tex;node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;m.node_tree.links.new(node.outputs['Color'],b.inputs['Base Color'])
 return m
def meshpts(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);ev.to_mesh_clear();return a.reshape(-1,3)
# (Y,Z,width,depth): descending neck to rising tail, with shoulders and valleys.
PROFILE=[(-.190,.688,.101,.107),(-.193,.651,.172,.157),(-.189,.602,.227,.199),(-.182,.525,.240,.218),(-.172,.444,.240,.213),(-.165,.370,.210,.179),(-.159,.353,.178,.149),(-.155,.330,.174,.146),(-.151,.302,.183,.151),(-.135,.270,.186,.153),(-.116,.218,.182,.150),(-.090,.174,.162,.130),(-.060,.148,.148,.120),(-.052,.145,.140,.114),(-.022,.131,.147,.121),(.041,.116,.139,.116),(.110,.108,.132,.111),(.142,.106,.122,.099),(.152,.107,.118,.096),(.177,.108,.120,.101),(.234,.111,.111,.104),(.297,.119,.101,.096),(.322,.127,.091,.087),(.333,.132,.086,.080),(.358,.142,.090,.082),(.397,.164,.077,.074),(.439,.202,.059,.060),(.466,.237,.043,.046),(.478,.257,.025,.030)]
def face_xyz(a,t): # longitudinal theta a, latitude t; lower crown has two lobes flanking recessed muzzle
 c=cos(t);side=sin(a);front=cos(a);x=.305*side*c; y=-.254-.268*front*c
 z=.765+.255*sin(t)-.025*c*abs(side)**1.4-.012*c*front
 if t<0:
  z+=(.155*max(front,0)**2*c*c-.215*side*side*c*c)*(-sin(t))+.014*max(front,0)*c
 return V((x,y,z))
FOOT_Y=[0.,0.]
def foot(i,s):
 y,z,w,dep,rad=[(-.365,.431,.155,.059,.056),(-.236,.222,.135,.051,.050)][i]
 y+=FOOT_Y[i]
 return V((s*w*.91,y+.032,z+.005)),V((s*w,y-dep*.42,z-.002)),V((s*(w+.004),y-dep,z-.010)),rad
def endpoint(i,sd):return foot(i,1 if sd=='L' else -1)
BODY=['Thorax.01','Thorax.02','Abdomen.01','Abdomen.02','Abdomen.03']
def weights(i):
 centers=(3.5,9.5,15.7,20.8,26.2)
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(PROFILE)[:,:2],axis=0),axis=1))]
 centers=np.interp(centers,np.arange(len(PROFILE)),arc);i=arc[int(i)]
 if i<centers[0]:return {BODY[0]:1}
 for k in range(4):
  if i<=centers[k+1]:
   x=(i-centers[k])/(centers[k+1]-centers[k]);x=min(1,max(0,(x-.10)/.80));x=x*x*(3-2*x)
   return {n:v for n,v in [(BODY[k],1-x),(BODY[k+1],x)] if v>1e-8}
 return {BODY[-1]:1}
