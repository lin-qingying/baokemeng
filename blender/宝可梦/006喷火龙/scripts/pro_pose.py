from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset();loc('Hips',(0,0,-.020));rot('Chest',(1,0,0),8);rot('Neck',(1,0,0),24);rot('Head',(1,0,0),-10)
for si,s in [('L',1),('R',-1)]:
 loc('IK.Leg.'+si,(-s*.047,.018,0));loc('IK.Arm.'+si,(-s*.150,.070,-.245));rot('IK.Arm.'+si,(1,0,0),-15)
 loc('IK.Wing.'+si,(-s*.079,.025,.067));rot('IK.Wing.'+si,(0,0,1),s*20)
dirs=[(-.10,1,-.50),(-.03,1,-.42),(.12,1,-.30),(.25,1,-.12),(.31,1,.16),(.37,1,.32),(.37,1,.55),(.26,.8,.73)]
for i,vec in enumerate(dirs,1):
 pb=rig.pose.bones['Tail.%02d'%i];bpy.context.view_layer.update();q=pb.matrix.to_quaternion();cur=(pb.tail-pb.head).normalized();qr=cur.rotation_difference(V(vec).normalized())@q;rest=pb.parent.bone.matrix_local.to_quaternion().inverted()@pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=(pb.parent.matrix.to_quaternion()@rest).inverted()@qr
pb=rig.pose.bones['Flame'];bpy.context.view_layer.update();q=pb.matrix.to_quaternion();cur=(pb.tail-pb.head).normalized();qr=cur.rotation_difference(V((0,.17,1)).normalized())@q;rest=pb.parent.bone.matrix_local.to_quaternion().inverted()@pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=(pb.parent.matrix.to_quaternion()@rest).inverted()@qr
for nm,az,el in [('front',0,3),('side',80,4),('back',173,4),('three',42,4)]:render('pro-'+nm,az,el,480,56)
