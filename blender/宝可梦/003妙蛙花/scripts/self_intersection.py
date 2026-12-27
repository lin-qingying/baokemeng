"""Independent non-adjacent triangle crossing checks on rebuilt skin and plate surfaces.

Closed mesh adjacency is excluded by shared index, and GLB UV/material split vertices
that are the same physical point (within 0.01 mm) are excluded by actual coordinates.
Every integer pose of all six real actions checks the continuous head, continuous
body and tongue. All individual ear, leaf and petal surfaces are checked at rest,
and at the six action peaks; their full integer/half-frame mutual intersections with
the anatomy and upper flower tier are independently verified by clearance.py.
"""
import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parents[1];BLEND=D/'model.blend';GLB=D/'exports'/'venusaur_deform.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
core=['Head · broad maxilla','Body · continuous shoulder hip and feet','Mouth · tongue']
append=['Ear · pinna.L','Ear · pinna.R']+['Bloom · Leaf.%02d'%i for i in range(1,7)]+['Bloom · Petal.%02d'%i for i in range(1,7)]
jobs={'Idle':(49,13),'Walk':(33,9),'Run':(25,7),'Jump':(33,17),'Attack':(27,14),'Hit':(23,9)}
def selfcount(n):
 o=bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get());me=o.to_mesh();me.calc_loop_triangles()
 v=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',v.reshape(-1))
 tr=np.empty((len(me.loop_triangles),3),dtype=np.int32);me.loop_triangles.foreach_get('vertices',tr.reshape(-1))
 w=np.asarray(o.matrix_world,dtype=np.float32);v=v@w[:3,:3].T+w[:3,3]
 o.to_mesh_clear()
 t=BVHTree.FromPolygons(v.tolist(),tr.tolist(),all_triangles=True,epsilon=0)
 p=np.asarray(t.overlap(t),dtype=np.int32).reshape(-1,2);p=p[p[:,0]<p[:,1]]
 aa=tr[p[:,0]];bb=tr[p[:,1]];adj=np.any(aa[:,:,None]==bb[:,None,:],axis=(1,2));u=aa[~adj];q=bb[~adj]
 # Only on the residual list, remove physical adjacency across UV/material seam splits.
 if len(u):
  diff=v[u][:,:,None,:]-v[q][:,None,:,:];same=np.any(np.sum(diff*diff,axis=-1)<1e-10,axis=(1,2));return int((~same).sum())
 return 0
def reset(r):
 r.animation_data.action=None
 for t in r.animation_data.nla_tracks:t.mute=True
 for pb in r.pose.bones:pb.matrix_basis=Matrix.Identity(4)
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
def run(r,runtime):
 reset(r);sc=bpy.context.scene;rest={k:selfcount(k) for k in core+append};bad=[];actions={}
 if any(rest.values()):bad.append({'rest':rest})
 for act,(end,peak) in jobs.items():
  r.animation_data.action=bpy.data.actions[act+('_Creature.Rig' if runtime else '')];worst={k:0 for k in core};pa={}
  for frame in range(1,end+1):
   sc.frame_set(frame);bpy.context.view_layer.update();v={k:selfcount(k) for k in core}
   for k,x in v.items():worst[k]=max(worst[k],x)
   if any(v.values()):bad.append({'action':act,'frame':frame,'self_crossings':v})
   if frame==peak:
    pa={k:selfcount(k) for k in append}
    if any(pa.values()):bad.append({'action':act,'frame':peak,'appendage_self_crossings':pa})
  actions[act]={'core_frames':end,'max_nonadjacent_triangle_crossings_core':worst,'appendage_peak_frame':peak,'appendage_self_crossings':pa};print('GLB' if runtime else 'BLEND', act, worst,'appendage max',max(pa.values()),flush=True)
 return {'rest':rest,'actions':actions,'failures':bad,'passed':not bad}
bpy.ops.wm.open_mainfile(filepath=str(BLEND));src=run(bpy.data.objects['Creature.Rig'],False)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(GLB));out=run(bpy.data.objects['Creature.Rig'],True)
rep={'source_blend_sha256':sha(BLEND),'glb_sha256':sha(GLB),'checker_sha256':sha(Path(__file__)),'method':'BVHTree actual triangulated evaluated world mesh self-overlap; reject pairs of distinct triangles without shared physical vertex (distance <=0.01 mm). Core head, torso and tongue all 190 integer frames per environment; ears, leaf and petal plates at rest and six action peaks. Pairwise different-surface full integer+midpoint gate separate.','blend':src,'glb':out,'passed':bool(src['passed'] and out['passed'])}
(D/'reports'/'self_intersection.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2));print('SELF_CHECK',rep['passed'],flush=True);assert rep['passed']
