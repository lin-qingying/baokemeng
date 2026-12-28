import bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'008_new';bpy.ops.wm.open_mainfile(filepath=str(P/'work'/'送审R23'/'model.blend'))
s=bpy.context.scene;d=bpy.context.evaluated_depsgraph_get();data={}
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 tag=o.name.split(' · ')[0];m=o.evaluated_get(d).data;m.calc_loop_triangles();x=np.array([list(o.evaluated_get(d).matrix_world@v.co) for v in m.vertices]);f=np.array([t.vertices[:] for t in m.loop_triangles],np.int32);data[tag]=(x,f)
new={}
for f in A.glob('neutral_*.npz'):
 tag=f.stem[len('neutral_'):];z=np.load(f);new[tag]=(z['x'],z['f'])
assert set(data)==set(new),(set(data),set(new))
# use all untouched ground and bounding extents, not per-mesh arbitrary alignment
a=np.concatenate([x for x,f in data.values()]);b=np.concatenate([x for x,f in new.values()]);sc=np.ptp(b[:,2])/np.ptp(a[:,2]);shift=(b.min(0)+b.max(0))/2-sc*(a.min(0)+a.max(0))/2
out={'static_bounds':[a.min(0).tolist(),a.max(0).tolist()],'final_bounds':[b.min(0).tolist(),b.max(0).tolist()],'global_scale':float(sc),'global_shift':shift.tolist(),'parts':{}}
def summary(v):return {'max_mm':float(v.max()*1000),'mean_mm':float(v.mean()*1000),'p99_mm':float(np.quantile(v,.99)*1000)}
for n,(x,f) in data.items():
 x=x*sc+shift;y,g=new[n];bt0=BVHTree.FromPolygons(x,f,all_triangles=True);bt1=BVHTree.FromPolygons(y,g,all_triangles=True)
 x2=np.array([bt1.find_nearest(Vector(p))[3] for p in x]);y2=np.array([bt0.find_nearest(Vector(p))[3] for p in y]);out['parts'][n]={'frozen_vertices':len(x),'current_vertices':len(y),'frozen_to_source':summary(x2),'source_to_frozen':summary(y2)}
 print(n,out['parts'][n],flush=True)
json.dump(out,open(A/'static_comparison.json','w'),ensure_ascii=False,indent=1)
