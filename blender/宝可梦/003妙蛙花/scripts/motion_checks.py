"""Independent pose/leg stretch and ground tests on editable source. These are binding probes, not a gait motion-capture claim."""
import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils import Matrix
D=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));r=bpy.data.objects['Creature.Rig'];sc=bpy.context.scene
r.animation_data.action=None
for pb in r.pose.bones:pb.matrix_basis=Matrix.Identity(4)
sc.frame_set(1);bpy.context.view_layer.update();body=bpy.data.objects['Body · continuous shoulder hip and feet'];dg=bpy.context.evaluated_depsgraph_get()
def pts(ob):
 ev=ob.evaluated_get(dg);me=ev.to_mesh();ar=np.empty(len(me.vertices)*3,'float32');me.vertices.foreach_get('co',ar);ev.to_mesh_clear();return ar.reshape(-1,3)
p=pts(body);ev=body.evaluated_get(dg);me=ev.to_mesh();e=np.empty(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',e);e=e.reshape(-1,2);ev.to_mesh_clear();dist=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1);e=e[dist>.007];dist=dist[dist>.007]
foot={k:(p[:,2]<.028)&((p[:,0]>0)==(s=='L'))&((p[:,1]<0)==(f=='Fore')) for f in ['Fore','Hind'] for s in ['L','R'] for k in [f+'.'+s]}
neutral_floors={k:float(p[v,2].min()) for k,v in foot.items()};assert all(abs(v)<.0003 for v in neutral_floors.values()),neutral_floors
metrics={}
def obbox(n):
 x=pts(bpy.data.objects[n]);return {'size_xyz_m':np.ptp(x,axis=0).tolist(),'center_xyz_m':((x.max(axis=0)+x.min(axis=0))*.5).tolist()}
for n in ['Head · broad maxilla','Jaw · lower mandible','Eye · iris and sclera.L','Eye · iris and sclera.R','Ear · pinna.L','Bloom · tapered barrel trunk','Bloom · golden staminal cup','Body · continuous shoulder hip and feet']:
 metrics[n]=obbox(n)
states={}
for act in ['Idle','Walk','Run','Jump','Attack','Hit']:
 a=bpy.data.actions[act];r.animation_data.action=a;res=[]
 for f in range(1,int(a.frame_range[1])+1):
  sc.frame_set(f);bpy.context.view_layer.update();v=pts(body);ratios=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)/dist;fmin={k:float(v[mask,2].min()) for k,mask in foot.items()}
  res.append([float(ratios.min()),float(np.percentile(ratios,1)),float(np.percentile(ratios,99)),float(ratios.max()),min(fmin.values()),max(fmin.values())])
 ar=np.asarray(res);states[act]={'frame_count':len(res),'min_edge_ratio':float(ar[:,0].min()),'worst_p01_edge_ratio':float(ar[:,1].min()),'worst_p99_edge_ratio':float(ar[:,2].max()),'max_edge_ratio':float(ar[:,3].max()),'lowest_sole_z':float(ar[:,4].min()),'peak_lowest_sole_z':float(ar[:,4].max()),'max_individual_lift':float(ar[:,5].max())}
assert all(x['min_edge_ratio']>.03 and x['max_edge_ratio']<5 and x['lowest_sole_z']>-.025 for x in states.values()),states
(D/'reports'/'motion.json').write_text(json.dumps({'source_blend_sha256':hashlib.sha256((D/'model.blend').read_bytes()).hexdigest(),'checker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'sole_neutral_z':neutral_floors,'frame_by_frame_body_edge_stretch_and_foot_contacts':states,'measured_neutral_parts':metrics,'method':'Body evaluated after subdivision and skin. All edges >7 mm, all frames, percentiles by frame. Sole rings selected in neutral (<28 mm), each of four limbs separately. These do not prove absence of every self-intersection.'},ensure_ascii=False,indent=2))
print('MOTION',states)
