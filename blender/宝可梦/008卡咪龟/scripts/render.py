import bpy,math,sys,os
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent.parent;W=D/'work';R=Path(os.environ.get('VIEW_OUT',str(D/'renders')));R.mkdir(parents=True,exist_ok=True);s=bpy.context.scene;cam=s.camera;s.cycles.use_denoising=False;s.render.use_persistent_data=True;s.cycles.max_bounces=4
# direction toward camera, focal center, orthographic span
views={'四十五度':((1,-1,.14),(.025,.06,.49),1.15),'斜前':((.45,-1,.195),(.022,.045,.49),1.12),'正面':((0,-1,.04),(0,.03,.495),1.11),'侧面':((1,-.005,.035),(0,.11,.50),1.12),'背面':((-.14,1,.08),(.01,.08,.50),1.13),'颜面耳鳍':((.48,-1,.13),(.012,-.060,.743),.615),'卷尾与背壳':((1,.34,.12),(.06,.223,.464),.745),'前掌与蹼趾':((.66,-1,.23),(.08,-.046,.29),.68)}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for clay in [False,True]:
 key='灰模' if clay else '裸彩'
 if clay:
  mm=bpy.data.materials.new('诊断灰');mm.diffuse_color=(.50,.50,.50,1);mm.use_nodes=True;mm.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.5,.5,.5,1)
  for obj in bpy.data.collections['模型 · Creature'].all_objects:
   if obj.type=='MESH':
    for slot in obj.material_slots:slot.material=mm
 for n,(direction,center,span) in views.items():
  if args and (key+n not in args and key not in args):continue
  cam.location=Vector(center)+Vector(direction).normalized()*2.7;cam.rotation_euler=(Vector(center)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span
  s.render.resolution_percentage=int(os.environ.get('PCT','100'));s.cycles.samples=int(os.environ.get('SAM','16'));s.render.filepath=str(R/('008-卡咪龟-'+key+n+'.png'));bpy.ops.render.render(write_still=True)
