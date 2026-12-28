"""Fresh stills from the actual rig; no mesh substitutes. Includes true 0/90/180/45° orthographic views."""
import bpy,math,json,os,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
R=Path(__file__).resolve().parents[1];stage=os.getenv('PART','static');O=Path(os.getenv('EVIDENCE_DIR',str(R/'renders')));O.mkdir(exist_ok=True,parents=True);motion=O/'动作原帧';motion.mkdir(exist_ok=True)
sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get();cam=sc.camera
meta=json.load(open(R/'technical'/'骨架元数据.json'));S=meta['S'];base=np.array(meta['base'])
rig.animation_data.action=None;rig['ik_fk']=1.;rig['mouth_seal']=0.;rig['blink_L']=0.;rig['blink_R']=0.
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);rig.update_tag();bpy.context.view_layer.update()
def camset(pt,scale,a,e):
 a,e=map(math.radians,(a,e));d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)));cam.location=Vector(pt)+d*2.45;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
def shot(path):
 if path.exists():return
 sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
sc.render.film_transparent=True;sc.cycles.use_denoising=False;sc.render.resolution_percentage=100
if stage=='static':
 sc.render.resolution_x=sc.render.resolution_y=int(os.getenv('SIZE',680));sc.cycles.samples=int(os.getenv('SAMPLES',29))
 items=[('斜前裸渲',29,8,(0,.018,.29),.672),('正面裸渲',0,0,(0,0,.30),.686),('侧面裸渲',90,0,(0,.092,.291),.71),('背面裸渲',180,0,(0,.06,.30),.686),('四十五度裸渲',45,0,(0,.073,.29),.770),('面部特写',19,5,(0,-.060,.453),.324)]
 for clay in (False,True):
  if clay:
   m=bpy.data.materials.new('灰模');m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.45,.46,.48,1);bs.inputs['Roughness'].default_value=.80
   for o in sc.objects:
    if o.parent==rig and o.type=='MESH':
     for sl in o.material_slots:sl.material=m
  for name,a,e,pt,sz in items:
   if os.getenv('FOCUS_STATIC') and os.environ['FOCUS_STATIC']!=name:continue
   camset((np.array(pt)-base)*S,sz*S,a,e);shot(O/('004-小火龙-'+('灰模' if clay else '')+name+'.png'))
if stage=='motion':
 labels={'Idle':'待机','Walk':'步行','Run':'奔跑','Jump':'跳跃','Attack':'攻击','Hit':'受击','Face':'表情'}
 sc.render.resolution_x=sc.render.resolution_y=int(os.getenv("MOTION_SIZE","480"));sc.cycles.samples=int(os.getenv("MOTION_SAMPLES","20"))
 acts={'Idle':[1,13,22],'Walk':[1,9,25],'Run':[3,11,19],'Jump':[7,17,29],'Attack':[6,15,23],'Hit':[1,7,15],'Face':[1,7,15,29,41]};J={};lines={}
 for a,ff in acts.items():
  if os.getenv("FOCUS") and a not in os.environ["FOCUS"].split(","):continue
  rig.animation_data.action=bpy.data.actions[a]
  for fr in ff:
   sc.frame_set(fr);bpy.context.view_layer.update();er=rig.evaluated_get(dg)
   if a=='Face':p=er.pose.bones['Head'].head+Vector((0,-.057,.060));camset(p,.331,24,4)
   else:
    # Fixed world inspection cameras, not following the root; keep take-off / translation visible.
    if a=='Run':p=Vector((0,-.012,.29));camset(p,1.120,65,4)
    elif a=='Walk':p=Vector((0,.035,.29));camset(p,.985,65,4)
    elif a=='Jump':p=Vector((0,.045,.367));camset(p,.849,42,3.5)
    else:p=Vector((0,.070,.30));camset(p,.845,37,5.0)
   file=motion/(f'{labels[a]}-{fr:02d}.png');shot(file)
   if a!='Face':
    ct=er.pose.bones['Root'].head;ground=Vector((ct.x,ct.y,0.));pos=world_to_camera_view(sc,cam,ground);lines[file.name]=[float(pos.x),1-float(pos.y)]
   if a in ('Idle','Walk','Jump') and fr in (1,9,17):
    out={}
    for b in er.pose.bones:
     if b.name.startswith(('MCH.','Target.')):continue
     t=[world_to_camera_view(sc,cam,er.matrix_world@v) for v in (b.head,b.tail)];out[b.name]=[[float(e[0]),1-float(e[1])] for e in t]
    J[file.name]=out
 (motion/'真实姿态骨架投影.json').write_text(json.dumps(J));(motion/'世界地面投影.json').write_text(json.dumps(lines))
