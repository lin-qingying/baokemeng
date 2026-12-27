from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset();sc.render.use_persistent_data=True
mode=os.getenv('REVIEW','all')
if mode in ('all','refs'):
 # Match low-angle frontal character plate: turn and raise the head towards viewer's left; briefly lower elbow.
 rot('Head',(0,0,1),-42);rot('Neck.02',(1,0,0),-13);loc('Hips',(0,-.012,-.047))
 for si,s in [('L',1),('R',-1)]:
  loc('IK.Leg.'+si,(s*.035,.012,0));loc('IK.Arm.'+si,(s*.052,-.054,-.075))
 render('home-match',5,-8,500,58);render('art-match',3,-10,500,58);reset()
 # Mid-flight pose for actual game sprite and licensed side-photo comparisons, explicitly separate from neutral.
 rot('Hips',(1,0,0),29);rot('Chest',(1,0,0),10);rot('Neck',(1,0,0),4);rot('Head',(1,0,0),13);rot('Jaw',(1,0,0),20)
 for si,sg in [('L',1),('R',-1)]:
  loc('IK.Leg.'+si,(-sg*.07,.16,.006));rot('IK.Leg.'+si,(1,0,0),39)
  loc('IK.Arm.'+si,(-sg*.023,-.205,-.028));loc('IK.Wing.'+si,(-sg*.04,-.082,.095));rot('IK.Wing.'+si,(0,1,0),sg*-76)
  if sg==-1:
   pb=rig.pose.bones['IK.Wing.'+si];base=pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=base.inverted()@Quaternion(V((1,0,0)),math.radians(32))@base@pb.rotation_quaternion
 # FK aim from each evaluated parent; no mesh warping, changing proportions or camera-dependent scaling.
 dirs=[(.07,1,-.48),(.14,1,-.52),(.26,1,-.49),(.31,1,-.42),(.33,1,-.30),(.27,1,-.12),(.15,1,.08),(.12,.77,.44)]
 for i,vec in enumerate(dirs,1):
  pb=rig.pose.bones['Tail.%02d'%i];bpy.context.view_layer.update();q=pb.matrix.to_quaternion();cur=(pb.tail-pb.head).normalized();tar=V(vec).normalized();qr=cur.rotation_difference(tar)@q;pm=pb.parent.matrix.to_quaternion();rest=pb.parent.bone.matrix_local.to_quaternion().inverted()@pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=(pm@rest).inverted()@qr
 # Keep fire uplifted in world space after the tail has extended.
 pb=rig.pose.bones['Flame'];bpy.context.view_layer.update();q=pb.matrix.to_quaternion();cur=(pb.tail-pb.head).normalized();qr=cur.rotation_difference(V((0,.12,1)).normalized())@q;rest=pb.parent.bone.matrix_local.to_quaternion().inverted()@pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=(pb.parent.matrix.to_quaternion()@rest).inverted()@qr
 render('game-quarter',35,8,440,40);render('game-rear',-144,12,440,40);render('figure-side',72,8,440,40);reset()
 # Unposed head detail and genuine blink extremum; maintain unchanged camera framing.
 pa=allpts();q=pa[(pa[:,2]>1.30)&(pa[:,1]<.14)&(abs(pa[:,0])<.35)]
 render('face-open',57,8,320,64,q);start('Idle');sc.frame_set(26);render('face-blink',57,8,320,64,q);reset()
if mode in ('all','moves'):
 evidence={}
 for n,frames in {'Idle':[12,26],'Walk':[7,19],'Run':[5,13],'Jump':[6,16],'Attack':[7,14],'Hit':[6,11],'WingFold':[1,17]}.items():
  start(n);shared=[]
  for fr in frames:sc.frame_set(fr);shared.append(allpts())
  crop=np.vstack(shared);aa,el=(66,4) if n in ('Walk','Run') else ((0,0) if n=='WingFold' else (33,6))
  for fr in frames:
   sc.frame_set(fr);render(f'{n}-{fr}',aa,el,270,28,crop);cam=sc.camera;up=cam.rotation_euler.to_matrix()@V((0,1,0));ref_y=135+cam.location.dot(up)/cam.data.ortho_scale*270
   lower=points(bpy.data.objects['Skin.Continuous']);feet=[float(lower[(abs(lower[:,0])>.18)&(lower[:,1]<.60),2].min())]+[float(points(o)[:,2].min()) for o in objs if o.name.startswith(('Toe.','Claw.Toe.'))]
   evidence[f'{n}-{fr}']={'locked_camera_azimuth_deg':aa,'locked_camera_elevation_deg':el,'projected_floor_center_pixel_y':round(ref_y,2),'lowest_foot_m':round(min(feet),6)}
 dump('pose-evidence.json',evidence)
