import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];cam=s.camera;dg=bpy.context.evaluated_depsgraph_get()
def render(n,ang,el,dim=420,lock=False):
 off=V((sin(math.radians(ang))*cos(math.radians(el)),-cos(math.radians(ang))*cos(math.radians(el)),sin(math.radians(el))));cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler();rot=cam.rotation_euler.to_matrix();right=rot@V((1,0,0));up=rot@V((0,1,0));dg.update()
 points=[]
 for ob in s.objects:
  if ob.type=='MESH' and ob.parent==r:
   ev=ob.evaluated_get(dg);me=ev.to_mesh();x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);ev.to_mesh_clear();points.append(x.reshape(-1,3))
 a=np.vstack(points);h=a@np.asarray(right,dtype='f');v=a@np.asarray(up,dtype='f');cam.location=off*3+right*(h.max()+h.min())*.5+up*(v.max()+v.min())*.5;cam.data.ortho_scale=max(np.ptp(h),np.ptp(v))*1.13
 if lock:cam.location=off*3+V((0,.048,.53));cam.data.ortho_scale=1.32
 Path(os.getenv('DEST',D/'.cache-render')).mkdir(exist_ok=True,parents=True);s.render.resolution_x=s.render.resolution_y=dim;s.render.filepath=str(Path(os.getenv('DEST',D/'.cache-render'))/(n+'.png'));bpy.ops.render.render(write_still=True)
rigreset(r);s.frame_set(0);s.render.use_persistent_data=True;s.cycles.use_denoising=False
if os.getenv('DRAFT'):
 s.cycles.samples=42;render('draft',44,8,440);render('draft-front',0,0,380);render('draft-side',90,0,380)
else:
 s.cycles.samples=68
 if not os.getenv('MATCH_ONLY') and not os.getenv('MOTION_ONLY'):
  for n,a,e in [('front',0,0),('side',90,0),('back',180,0),('three-quarter',45,0)]:render(n,a,e,520)
 from reference_pose import matched,SHOTS,fine_pose,blend_toward_rest
 if not os.getenv('STANDARD_ONLY') and not os.getenv('MOTION_ONLY'):
  poses=json.loads((D/'reports'/'comparison_poses.json').read_text())
  for n in SHOTS:
   az,el=poses[n]['camera'];rigreset(r);s.frame_set(0);matched(r,n);fine_pose(r,n,poses[n]['control_adjustments']);blend_toward_rest(r,poses[n].get('collision_safe_relative_strength',1.));bpy.context.view_layer.update();render('match-'+n,az,el,460)
 if os.getenv('MATCH_ONLY'):sys.exit(0)
 s.cycles.samples=32
 for n,fr in {'Idle':[12,31],'Walk':[9,25],'Run':[7,18],'Jump':[7,18],'Attack':[8,17],'Hit':[10,19]}.items():
  rigreset(r);r.animation_data.action=bpy.data.actions[n]
  for f in fr:s.frame_set(f);render(n+'-'+str(f),36,5,300,True)
