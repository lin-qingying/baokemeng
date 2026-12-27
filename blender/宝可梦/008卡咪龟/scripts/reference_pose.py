"""Repose for non-neutral reference captures. Scope: comparison images only, never saved to source or export.
Poses limited to actual rig controls: no local mesh changes, no image mirroring or non-uniform resizing."""
from common import *
from motion import loc,rot
SHOTS={'art':(34,8),'home':(31,10),'pro-front':(21,-2),'pro-side':(-88,6),'pro-back':(-167,17),'pro-quarter':(-40,-6),'scale2':(76,5),'xyrear':(-142,11)}
def matched(r,n):
 if n=='art' or n=='home':
  # Illustration has outstretched, lowered wrists, diagonally staggered feet; HOME keeps a gentler version.
  g=1.0 if n=='art' else .6
  for sd,sg in [('L',1),('R',-1)]:
   loc(r,'IK.Leg.'+sd,(sg*.031*g,-sg*.035*g,0));loc(r,'IK.Arm.'+sd,(sg*.012*g,.044*g,-.016*g))
  rot(r,'Head',z=-8*g,x=4);rot(r,'Spine',x=3*g)
 if n=='pro-side':
  loc(r,'Hips',(0,-.038,-.012));rot(r,'Hips',x=16);rot(r,'Spine',x=8);rot(r,'Head',x=-11,z=3)
  for sd,sg in [('L',1),('R',-1)]:loc(r,'IK.Arm.'+sd,(-sg*.024,-.098,.014));loc(r,'IK.Leg.'+sd,(0,sg*.017,0))
  rot(r,'Tail.01',x=-29,z=27);rot(r,'Tail.02',x=2,z=10);rot(r,'Tail.03',x=14,z=8)
 if n=='pro-back':
  loc(r,'IK.Arm.L',(-.044,-.072,.072));loc(r,'IK.Arm.R',(.044,-.061,.018));rot(r,'Hips',x=8);rot(r,'Tail.01',x=-15,z=7);rot(r,'Spine',z=-5)
 if n=='pro-quarter':
  rot(r,'Hips',y=4);rot(r,'Spine',x=-4,z=5);rot(r,'Head',x=-4,z=-7)
  loc(r,'IK.Arm.R',(.050,-.040,.019));loc(r,'IK.Leg.R',(0,-.043,.030));rot(r,'Tail.01',z=32)
 if n=='pro-front':
  loc(r,'IK.Arm.L',(-.046,-.040,.019));loc(r,'IK.Arm.R',(.019,-.039,-.013));rot(r,'Hips',y=-3);rot(r,'Tail.01',z=20)
 if n=='xyrear':
  rot(r,'Tail.01',z=-13);loc(r,'IK.Arm.R',(.015,.023,-.017))

def fine_pose(r,n,params):
 """Seven bounded controls fine-tuned against source silhouettes. See reports/comparison_poses.json."""
 h,tz,tx,ear,aY,aZ,sp=params
 def add(k,x=0,y=0,z=0):
  p=r.pose.bones[k];q=p.rotation_quaternion.copy();rot(r,k,x,y,z);p.rotation_quaternion=q@p.rotation_quaternion
 add('Head',z=h);add('Spine',x=sp)
 for j,w in enumerate([.60,.27,.13]):add('Tail.%02d'%(j+1),x=tx*w,z=tz*w)
 for sd,sg in [('L',1),('R',-1)]:
  add('Ear.Base.'+sd,y=sg*ear);q=r.pose.bones['IK.Arm.'+sd].location.copy();loc(r,'IK.Arm.'+sd,(0,aY,aZ));r.pose.bones['IK.Arm.'+sd].location+=q

def blend_toward_rest(r,amount):
 if amount>=1:return
 from mathutils import Quaternion
 for pb in r.pose.bones:
  pb.location*=amount;pb.rotation_quaternion=Quaternion().slerp(pb.rotation_quaternion,amount)
