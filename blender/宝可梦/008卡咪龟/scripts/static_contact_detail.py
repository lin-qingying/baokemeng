import bpy,json,numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path(__file__).resolve().parent.parent;g=bpy.context.evaluated_depsgraph_get();objects=bpy.data.collections['模型 · Creature'].all_objects
def get(o):
 m=o.evaluated_get(g).data;m.calc_loop_triangles();x=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',x);x=x.reshape(-1,3);f=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',f);f=f.reshape(-1,3);return m,x,f,BVHTree.FromPolygons(x,f,all_triangles=True)
h=next(o for o in objects if o.name.startswith('Head'));me,x,f,bt=get(h);mk=np.empty(len(x),'f');me.attributes['JawFlex'].data.foreach_get('value',mk);report={}
for o in objects:
 if not o.name.startswith('Fang.'):continue
 m,v,t,b=get(o);hit=np.array(bt.overlap(b),'i').reshape(-1,2)
 if not len(hit):report[o.name]={'attachment_pairs':0};continue
 rr=np.unique(hit[:,0]);tv=np.unique(t[hit[:,1]]);w=mk[f[rr]].mean(1)
 report[o.name]={'attachment_pairs':len(hit),'contact_head_faces':len(rr),'jaw_weight_minmax':np.array([w.min(),w.max()]).tolist(),'head_faces_with_lower_jaw_weight_above_0.26':int(np.count_nonzero(w>.26)),'contact_vertex_z_range':np.array([v[tv,2].min(),v[tv,2].max()]).tolist(),'physical_tooth_z_range':np.array([v[:,2].min(),v[:,2].max()]).tolist()}
ta=next(o for o in objects if o.name.startswith('Tail'));report['tail_guide_coverage']={'uncovered_interior_sweep_samples':int(ta.get('swept_continuity_interior_gap_samples',-1))}
(D/'reports'/'实体口腔牙槽与双卷尾检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('DETAIL',report)
