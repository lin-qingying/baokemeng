from common import *
from mathutils import Euler
def loc(r,n,v):p=r.pose.bones[n];p.location=p.bone.matrix_local.to_3x3().inverted()@V(v)
def rot(r,n,x=0,y=0,z=0):
 p=r.pose.bones[n];M=p.bone.matrix_local.to_quaternion();q=Euler(tuple(math.radians(v) for v in [x,y,z])).to_quaternion();p.rotation_quaternion=M.inverted()@q@M
def make_actions(r):
 r.animation_data_create()
 for name,N in SPECS.items():
  rigreset(r);act=bpy.data.actions.new(name);act.use_fake_user=True;r.animation_data.action=act
  for f in range(1,N+1):
   ph=(f-1)/(N-1);t=ph*2*pi;wave=sin(t);lift=1-cos(t);pulse=sin(pi*ph)**2;blink=0.
   offsets={};angles={};root=(0,0,0);hip=(0,0,0);head=(0,0,0);spine=(0,0,0);jaw=0;tailW=wave;fly=0.
   if name=='Idle':
    hip=(0,0,.0018*lift);head=(1.3*wave,0,1.5*wave);blink=max(0,1-abs(f-31)/3);jaw=.8*lift
   if name in ['Walk','Run']:
    run=name=='Run';amp=.031 if run else .018;zamp=.023 if run else .011
    hip=(.004*wave,-.002*lift,.0035*sin(t)**2);spine=(4*lift if run else 1.2*lift,.8*wave,2*wave);head=(-2.1*lift,0,-2*wave)
    for s,side in [(1,'L'),(-1,'R')]:
     offsets['IK.Leg.'+side]=(s*.0015*lift,-s*amp*wave,zamp*max(0,s*wave)**1.3)
     offsets['IK.Arm.'+side]=(0,s*amp*.68*wave,.003*lift+.007*max(0,-s*wave))
   if name=='Jump':
    fly=max(0,sin(pi*max(0,min(1,(ph-.20)/.61))));squash=(math.exp(-((ph-.17)/.10)**2)+.8*math.exp(-((ph-.85)/.08)**2))*pulse
    root=(0,0,.072*fly);hip=(0,0,-.022*squash);spine=(6*squash-4*fly,0,0);head=(-2*squash-2*fly,0,0)
    for s,side in [(1,'L'),(-1,'R')]:
     offsets['IK.Leg.'+side]=(s*.003*fly,.008*fly,.014*fly);offsets['IK.Arm.'+side]=(s*.006*fly,-.015*fly,.017*fly-.006*squash)
   if name=='Attack':
    wind=sin(pi*min(1,ph/.36))**2 if ph<.36 else 0;strike=sin(pi*min(1,max(0,(ph-.30)/.66)))**2;spine=(-5*wind+9*strike,0,-4*wind+7*strike);head=(-2*wind+3*strike,0,3*strike);jaw=8*strike;hip=(0,.006*wind-.008*strike,-.008*pulse)
    offsets['IK.Arm.L']=(0,.008*wind-.029*strike,.022*strike);offsets['IK.Arm.R']=(0,-.008*wind+.009*strike,.010*pulse);tailW=sin(t-.25)*pulse
   if name=='Hit':
    a=sin(pi*min(1,ph/.73))**2;spine=(-9*a,3*a,-5*a);head=(-5*a,4*a,7*a);hip=(0,.010*a,-.010*a);blink=.94*a;jaw=4*a
    for s,side in [(1,'L'),(-1,'R')]:offsets['IK.Arm.'+side]=(-s*.004*a,-.015*a,.024*a)
   locs={'Root':root,'Hips':hip,**{'IK.'+li+'.'+si:offsets.get('IK.'+li+'.'+si,(0,0,0)) for li in ['Leg','Arm'] for si in ['L','R']}}
   angs={'Head':head,'Spine':spine,'Jaw':(jaw,0,0)}
   for j in range(5):angs['Tail.%02d'%(j+1)]=(1.1*tailW,0,(2.6 if name in ['Walk','Run','Attack'] else 1.4)*sin(t-.27*j))
   for n,v in locs.items():loc(r,n,v);r.pose.bones[n].keyframe_insert('location',frame=f,group=n)
   for n,v in angs.items():rot(r,n,*v);r.pose.bones[n].keyframe_insert('rotation_quaternion',frame=f,group=n)
   for si in ['L','R']:
    r['blink_'+si]=blink;r.keyframe_insert(data_path='["blink_'+si+'"]',frame=f,group='Eyelids')
  for fc in act.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 rigreset(r)

def protect_elbows(r):
 # Preserve the designed elbow bend while swinging the chubby, short forelimb.
 # Project only an over-retracted wrist out to its rest shoulder distance in armature space.
 # This is not a post-export mesh edit; the resulting IK translations remain editable.
 sc=bpy.context.scene;obs={}
 for nm,end in SPECS.items():
  rigreset(r);r.animation_data.action=bpy.data.actions[nm];obs[nm]=0
  for fr in range(1,end+1):
   sc.frame_set(fr)
   for sd in ['L','R']:
    n='Arm.'+sd;pb=r.pose.bones;orig=pb['Upper.'+n].head.copy();t=pb['Target.'+n].head.copy();axis=t-orig
    need=(pb['Upper.'+n].bone.head_local-pb['Target.'+n].bone.head_local).length
    if axis.length<need-.000001:
     delta=axis.normalized()*(need-axis.length);ctrl=pb['IK.'+n]
     parent=ctrl.parent.matrix@ctrl.parent.bone.matrix_local.inverted() if ctrl.parent else Matrix.Identity(4)
     ctrl.location+= (parent@ctrl.bone.matrix_local).to_3x3().inverted()@delta
     ctrl.keyframe_insert('location',frame=fr,group=ctrl.name);obs[nm]+=1;bpy.context.view_layer.update()
 rigreset(r);sc.frame_set(0)
 return obs
