import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from math import sin,cos
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];cam=s.camera;dg=bpy.context.evaluated_depsgraph_get()
def render(n,ang,el,dim=420,fixed=False,roll=0):
 off=V((sin(math.radians(ang))*cos(math.radians(el)),-cos(math.radians(ang))*cos(math.radians(el)),sin(math.radians(el))));cam.rotation_euler=((-off).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(math.radians(roll),3,'Z')).to_euler();rot=cam.rotation_euler.to_matrix();right=rot@V((1,0,0));up=rot@V((0,1,0));dg.update()
 points=[]
 for ob in s.objects:
  if ob.type=='MESH' and ob.parent==r:
   ev=ob.evaluated_get(dg);me=ev.to_mesh();x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);ev.to_mesh_clear();points.append(x.reshape(-1,3))
 a=np.vstack(points);h=a@np.asarray(right,dtype='f');v=a@np.asarray(up,dtype='f');cam.location=off*2+right*(h.max()+h.min())*.5+up*(v.max()+v.min())*.5;cam.data.ortho_scale=max(np.ptp(h),np.ptp(v))*1.13
 if fixed:
  cam.location=off*3+V((0,-.075,.36));cam.data.ortho_scale=.94
 s.render.resolution_x=s.render.resolution_y=dim;s.render.filepath=str(Path(os.getenv('DEST',D/'.render-cache'))/(n+'.png'));bpy.ops.render.render(write_still=True)
Path(os.getenv('DEST',D/'.render-cache')).mkdir(parents=True,exist_ok=True)
rigreset(r);s.frame_set(0);s.render.use_persistent_data=True;s.cycles.use_denoising=False
if os.getenv('DRAFT'):
 s.cycles.samples=9
 for n,a,e in [('side',90,0),('front',0,0),('back',180,0),('44',44,6),('hero',62,8)]:render(n,a,e,400)
else:
 s.cycles.samples=32
 for n,a,e in [('front',0,0),('side',90,0),('back',180,0),('three-quarter',45,0),('hero',62,8)]:render(n,a,e,520)
 for n,(a,e,roll) in json.loads((D/'reports'/'matched-cameras.json').read_text()).items():render(n,a,e,540,roll=roll)
 s.cycles.samples=22
 for n,f in [('Idle',31),('Walk',6),('Run',7),('Jump',14),('Attack',15),('Hit',7)]:
  rigreset(r);r.animation_data.action=bpy.data.actions[n];s.frame_set(f);render(n,59,6,360,True)
