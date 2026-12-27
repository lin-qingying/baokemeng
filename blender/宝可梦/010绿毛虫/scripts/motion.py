from common import *
from mathutils import Quaternion
def rot(pb,axis,deg):pb.rotation_quaternion=Quaternion(pb.bone.matrix_local.to_3x3().inverted()@V(axis),math.radians(deg))
def loc(pb,p):pb.location=pb.bone.matrix_local.to_3x3().inverted()@V(p)
def actions(r,parts):
 s=bpy.context.scene
 for nm,N in SPECS.items():
  rigreset(r);a=bpy.data.actions.new(nm);a.use_fake_user=True;r.animation_data_create().action=a
  for f in range(1,N+1):
   t=(f-1)/(N-1);w=2*pi*t;v=sin(w);arch=sin(pi*t)**2;decel=sin(2*pi*t)*arch;phase=1-cos(w);wave=0;pitch=0;yaw=0;lift=0;drive=0;blink=0;mouth=0;curl=0;fork=0;rootY=0
   if nm=='Idle':pitch=2.5*v;yaw=2.4*v;fork=3.8*v;curl=4*v;blink=max(0,1-abs(t-.66)/.095)
   if nm in ('Walk','Run'):
    amp=1 if nm=='Walk' else 1.65;drive=amp;wave=amp;pitch=-4.5*amp*v;curl=7*amp*v;fork=4*amp*v;rootY=.003*amp*v
   if nm=='Jump':lift=.063*arch**2;pitch=-15*decel;curl=17*arch;wave=.45;fork=-10*decel;mouth=4*arch
   if nm=='Attack':pitch=16*decel-10*arch;rootY=-.026*arch;fork=12*arch;mouth=22*arch;curl=9*arch
   if nm=='Hit':pitch=-11*decel+7*arch;yaw=10*decel;rootY=.012*arch;fork=-14*arch;blink=min(1,2*arch);curl=-12*decel;mouth=6*arch
   d=r.pose.bones
   for n,ax,val in [('Abdomen.02',(1,0,0),1.6*wave*v),('Abdomen.01',(1,0,0),wave*(6.5*v-1.8*phase)),('Thorax.02',(1,0,0),wave*(-6*v+3.3*phase)+pitch*.36),('Thorax.01',(1,0,0),pitch*.64-wave*2.4*phase),('Abdomen.03',(1,0,0),-curl*.64),('Tail.Neck',(1,0,0),curl*.72),('Tail.Club',(1,0,0),curl*.55),('Head',(0,0,1),yaw),('Fork.Base',(1,0,0),fork),('Mouth',(1,0,0),mouth)]:
    pb=d[n];rot(pb,ax,val);pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=n)
   for sd,sg in [('L',1),('R',-1)]:
    pb=d['Fork.'+sd];rot(pb,(0,1,0),sg*(fork*.52));pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=pb.name)
    for i in (0,1):
     pb=d['IK.'+str(i+1)+'.'+sd];a1=sg*(-1)**i;loc(pb,(a1*drive*.002*v,-drive*.0025*phase,a1*drive*.0045*v));pb.keyframe_insert(data_path='location',frame=f,group=pb.name)
    r['blink_'+sd]=blink;r.keyframe_insert(data_path='["blink_'+sd+'"]',frame=f,group='Face')
   root=d['Root'];loc(root,(0,rootY,0));bpy.context.view_layer.update()
   gmin=min(np.min(meshpts(o)[:,2]) for o in parts if o.name.startswith(('Body.','Foot.','Tail.')))
   loc(root,(0,rootY,lift-float(gmin)));root.keyframe_insert(data_path='location',frame=f,group='Root')
  for c in a.fcurves:
   for p in c.keyframe_points:p.interpolation='LINEAR'
 rigreset(r)
