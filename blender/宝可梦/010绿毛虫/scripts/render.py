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
 a=np.vstack(points);h=a@np.asarray(right,dtype='f');v=a@np.asarray(up,dtype='f');cam.location=off*2+right*(h.max()+h.min())*.5+up*(v.max()+v.min())*.5;cam.data.ortho_scale=max(np.ptp(h),np.ptp(v))*1.13
 if lock:cam.location=off*2+V((0,-.030,.165));cam.data.ortho_scale=.44
 Path(os.getenv('DEST',D/'.cache-render')).mkdir(exist_ok=True,parents=True);s.render.resolution_x=s.render.resolution_y=dim;s.render.filepath=str(Path(os.getenv('DEST',D/'.cache-render'))/(n+'.png'));bpy.ops.render.render(write_still=True)
rigreset(r);s.frame_set(0);s.render.use_persistent_data=True;s.cycles.use_denoising=False

if os.getenv('DRAFT'):
 s.cycles.samples=32
 for n,a,e in [('draft',42,8),('draft-side',90,0),('draft-front',0,0)]:render(n,a,e,430)
else:
 s.cycles.samples=44
 for n,a,e in [('front',0,0),('side',90,0),('rear',180,0),('quarter',45,0),*[(n,v['azimuth_deg'],v['elevation_deg']) for n,v in json.loads((D/'reports/camera-fit.json').read_text()).items()]]:render(n,a,e,450)
 s.cycles.samples=22
 for n,fr in {'Idle':[9,22],'Walk':[8,22],'Run':[7,17],'Jump':[9,15],'Attack':[8,15],'Hit':[6,12]}.items():
  rigreset(r);r.animation_data.action=bpy.data.actions[n]
  for f in fr:s.frame_set(f);render(n+'-'+str(f),52,6,250,True)
