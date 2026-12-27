"""Game-mesh surface test; samples both deformation extremes and neutral, not just bone heads."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
from scipy.spatial import cKDTree
reset();parts=['Skin.Continuous','Mandible','Tongue','Patagium.L','Patagium.R','Pupil.L','Pupil.R','Sclera.L','Sclera.R','LidLine.Upper.L','LidLine.Upper.R','Flame.Corona','Claw.Toe.2.L','Claw.Finger.2.R']
frs={'Idle':[13,26,38],'Walk':[7,13,19],'Run':[5,9,13],'Jump':[5,16,27],'Attack':[7,14,19],'Hit':[6,11,16],'WingFold':[1,13,17,25,33]}
ref={}
for n,frames in frs.items():
 start(n)
 for f in frames:
  sc.frame_set(f)
  for key in parts:ref[n,f,key]=points(bpy.data.objects[key])
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=24;bpy.ops.import_scene.gltf(filepath=str(P/'exports'/'charizard.glb'),bone_heuristic='BLENDER');r=next(o for o in sc.objects if o.type=='ARMATURE');ad=r.animation_data;acts={}
for track in ad.nla_tracks:
 if track.strips:acts[track.name]=track.strips[0].action
 track.mute=True
result={}
for n,frames in frs.items():
 a=acts.get(n) or bpy.data.actions[n];ad.action=a;errs={k:0. for k in parts}
 for f in frames:
  sc.frame_set(round(a.frame_range.x)+f-1)
  for k in parts:
   source=ref[n,f,k];obj=bpy.data.objects[k].evaluated_get(bpy.context.evaluated_depsgraph_get());m=np.asarray(obj.matrix_world);target=points(bpy.data.objects[k])@m[:3,:3].T+m[:3,3];treeA=cKDTree(source);treeB=cKDTree(target);errs[k]=max(errs[k],float(treeA.query(target)[0].max()),float(treeB.query(source)[0].max()))
 result[n]={'frames_source':frames,'max_vertex_nearest_distance_m':errs}
dump('deform-roundtrip.json',result);worst=max(x for e in result.values() for x in e['max_vertex_nearest_distance_m'].values());print('MAX two-way vertex-set error (m)',worst);assert worst<.003
