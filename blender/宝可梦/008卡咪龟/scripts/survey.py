"""Neutral physical component measurements; optionally materialize points for camera estimation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
r=bpy.data.objects['Creature.Rig'];rigreset(r);bpy.context.scene.frame_set(0);dg=bpy.context.evaluated_depsgraph_get();cloud={};meta={}
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.parent!=r:continue
 e=o.evaluated_get(dg);m=e.to_mesh();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3);cloud[o.name]=v.copy()
 meta[o.name]={'min':v.min(axis=0).astype(float).tolist(),'max':v.max(axis=0).astype(float).tolist(),'span':np.ptp(v,axis=0).astype(float).tolist()};e.to_mesh_clear()
q=np.vstack(list(cloud.values()));meta['_overall']={'min':q.min(0).tolist(),'max':q.max(0).tolist(),'span':np.ptp(q,axis=0).tolist()};meta['_bone_lengths_m']={b.name:round(b.length,6) for b in r.data.bones if b.use_deform};(D/'reports'/'measurements.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
if os.getenv('POINTS'):np.savez(os.environ['POINTS'],**cloud)
