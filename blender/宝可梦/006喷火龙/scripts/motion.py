SPECS={'Idle':49,'Walk':25,'Run':17,'Jump':31,'Attack':25,'Hit':21,'WingFold':33}
def rr(n,axis,deg):
 pb=rig.pose.bones[n];basis=pb.bone.matrix_local.to_quaternion();q=Quaternion(V(axis).normalized(),radians(deg));pb.rotation_quaternion=basis.inverted()@q@basis
def ll(n,v):
 pb=rig.pose.bones[n];pb.location=pb.bone.matrix_local.to_quaternion().inverted()@(V(v)*scale)
def clearpose():
 if rig.animation_data:rig.animation_data.action=None
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 rig['ik_fk']=1.;rig.update_tag();bpy.context.view_layer.update()
def pose(n,t):
 a=2*pi*t;wave=sin(a); c=cos(a); up=sin(pi*t)**2
 spine=neck=jaw=bend=0;dz=0;dy=0;rotW=0
 if n=='Idle':spine=1.5*wave;neck=-2*wave;bend=4*wave;dz=.006*(1-c)
 if n in ('Walk','Run'):
  f=1 if n=='Walk' else 1.9;dz=(.014 if n=='Walk' else .042)*(1-cos(2*a));spine=(-3 if n=='Walk' else -9)+2*cos(2*a);neck=-.68*spine;bend=f*3.5*wave;rotW=(1-cos(2*a))*1.8*f
 if n=='Jump':
  if t<.22:h=-.105*sin(pi*t/.22)
  elif t<.78:h=.30*sin(pi*(t-.22)/.56)
  else:h=-.074*sin(pi*(t-.78)/.22)
  dz=h;spine=-8*up;neck=6*up;bend=10*up;rotW=13*up
 if n=='Attack':
  wind=max(0,1-abs(t-.23)/.23);strike=max(0,1-abs(t-.52)/.24);spine=8*wind-13*strike;neck=10*wind-14*strike;jaw=33*strike;bend=-4*wind+7*strike;dy=.04*wind-.08*strike;rotW=10*strike
 if n=='Hit':spine=11*up;neck=7*up;jaw=10*up;bend=-4.5*up;dy=.06*up;dz=-.045*up
 if n=='WingFold':rotW=-50*up;bend=4*wave;neck=3*wave
 ll('Hips',(0,dy,dz));rr('Chest',(1,0,0),-spine);rr('Neck',(1,0,0),-neck);rr('Jaw',(1,0,0),jaw)
 for i in range(1,9):rr('Tail.%02d'%i,(.11,0,1),bend*(.40+.23*sin(a-i*.25)))
 if n=='WingFold':
  for i in (5,6,7):rr('Tail.%02d'%i,(1,0,0),-17*up)
 rr('Flame',(0,1,0),3.5*wave)
 for si,sg in [('L',1),('R',-1)]:
  v=wave*sg;h=0;stride=0;ax=ay=az=0
  if n in ('Walk','Run'):
   f=1 if n=='Walk' else 1.45;stride=-.125*f*v;h=.072*f*max(0,sg*c)**1.64;ay=.086*f*v;az=.023*f*max(0,-v)
  if n=='Jump':
   air=max(0,dz);h=air*1.35;stride=-.055*up;ax=.073*up;ay=-.082*up;az=dz+.083*up
  if n=='Hit':ay=.055*up;az=-.04*up;ax=.043*up
  if n=='Attack':ay=-.109*up;az=.028*up;ax=.035*up
  ll('IK.Leg.'+si,(0,stride,h));rr('IK.Leg.'+si,(1,0,0),-9*v if n in ('Walk','Run') else 0)
  ll('IK.Arm.'+si,(sg*ax,ay,az)); 
  # wrist targets move the two connected leading segments, distal wing folds behind body rather than passing through rib cage
  fold=up if n=='WingFold' else 0
  ll('IK.Wing.'+si,(-sg*.259*fold+sg*.024*(rotW/15 if not fold else 0),.425*fold+dy,dz+.05*(rotW/15 if not fold else -.55)))
  rr('IK.Wing.'+si,(0,0,1),sg*(57*fold+rotW*.25));rr('Wing.Ray.'+si,(0,0,1),sg*(-12*fold+rotW*.12))
  if n=='WingFold':
   origin=rig.data.bones['Upper.Wing.'+si].head_local;qu=Quaternion(V((0,0,1)),radians(sg*57*fold))
   for ctrl in ('IK.Wing.','Pole.Wing.'):
    orig=rig.data.bones[ctrl+si].head_local;ll(ctrl+si,(origin+qu@(orig-origin)-orig)/scale)
   rr('IK.Wing.'+si,(0,0,1),sg*57*fold);rr('Wing.Ray.'+si,(0,0,1),-sg*4*fold)
  blink=max(0,1-abs(t-.52)/.075) if n=='Idle' else (.67*up if n=='Hit' else 0)
  ll('Lid.'+si,(-sg*.0322*blink,0,-.04239*blink));ll('Eye.'+si,(-sg*.0168*blink,.00462*wave*sg if n=='Idle' else 0,0))
for n,length in SPECS.items():
 clearpose();act=bpy.data.actions.new(n);act.use_fake_user=True;rig.animation_data_create().action=act
 times=sorted(set([1,length]+[round(1+(length-1)*t/8) for t in range(9)]+([23,26,29] if n=='Idle' else [])))
 for fr in times:
  pose(n,(fr-1)/(length-1))
  for p in rig.pose.bones:
   if (p.name.startswith('Pole.') and not (n=='WingFold' and p.name.startswith('Pole.Wing.'))) or p.name.startswith(('Target.','Upper.','Lower.','Toe.','Finger.')) or p.name in ('Root','Head','Spine','Neck.02'):continue
   p.keyframe_insert(data_path='location',frame=fr,group=p.name);p.keyframe_insert(data_path='rotation_quaternion',frame=fr,group=p.name)
 for fc in act.fcurves:
  for k in fc.keyframe_points:k.interpolation='BEZIER';k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
clearpose();sc.frame_set(0)

# Exact floor-contact pass on the evaluated meshes. Time-sample first, then modify the
# control curves; never adjust the mesh or move the rig object as an animation hack.
import numpy as np
for n in ('Walk','Run','Jump'):
 end=SPECS[n]
 for iteration in range(3):
  clearpose();rig.animation_data.action=bpy.data.actions[n];corrections={}
  for fr in range(1,end+1):
   t=(fr-1)/(end-1);a=t*2*pi;sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get()
   footgeo=[]
   for ob in objects:
    if ob.name=='Skin.Continuous' or ob.name.startswith(('Toe.','Claw.Toe.')):
     me=ob.evaluated_get(dg).data;ar=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',ar);footgeo.append(ar.reshape(-1,3))
   ar=np.vstack(footgeo)
   for si,sg in [('L',1),('R',-1)]:
    pp=rig.pose.bones['IK.Leg.'+si];loc0=pp.location.copy();z=float(ar[(ar[:,0]*sg>.18)&(ar[:,1]<.60),2].min())
    if n=='Jump' and .22<t<.78:goal=max(z,0.)
    elif n=='Jump':goal=0.
    else:goal=.072*(1 if n=='Walk' else 1.45)*max(0,sg*cos(a))**1.64*scale
    delta=goal-z;corrections[(fr,si)]=loc0+pp.bone.matrix_local.to_quaternion().inverted()@V((0,0,delta))
  for (fr,si),value in corrections.items():
   pp=rig.pose.bones['IK.Leg.'+si];pp.location=value;pp.keyframe_insert(data_path='location',frame=fr,group=pp.name)
clearpose();sc.frame_set(0)
