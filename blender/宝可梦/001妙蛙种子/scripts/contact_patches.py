"""Extract the same actual evaluated triangle IDs before/after for local evidence.
The final whole-frame check is independent and does not rely on these illustrations.
"""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from triangle_contact import intersection
args=sys.argv[sys.argv.index('--')+1:]
before=Path(args[0]);after=Path(args[1]);prior=json.load(open(D/'reports'/'precise_before_detail.json'))
best=[]
for name in ('Walk','Run','Jump','Attack','Hit'):
 q=[(int(k.split(':')[1]),h) for k,hs in prior.items() if k.startswith(name+':') for h in hs if h['type']=='interior_crossing']
 if q:
  fr,h=max(q,key=lambda q:q[1]['extent']);best.append({'action':name,'frame':fr,'original':h,'region':{'Walk':'后腿内缘','Run':'后腿沟','Jump':'前肩内侧','Attack':'侧颊前肩','Hit':'侧颊与腰胯'}[name]})
  if name=='Walk':
   chest=[q0 for q0 in q if abs(q0[1]['rest_centers'][0][0])<.1 and q0[1]['rest_centers'][0][1]<0 and q0[1]['rest_centers'][0][2]>.15]
   if chest:
    fr,h=max(chest,key=lambda q:q[1]['extent']);best.append({'action':name,'frame':fr,'original':h,'region':'胸前颈过渡'})
def open_src(p):
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];o=next(o for o in s.objects if o.name.startswith('Body |'));return s,r,o
def mesh(o):
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=eo.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(t.vertices) for t in m.loop_triangles];eo.to_mesh_clear();return vs,ts
def capture(o,s,r,record,key):
 r.animation_data.action=bpy.data.actions[record['action']];s.frame_set(record['frame']);vs,ts=mesh(o)
 a,b=[[vs[k] for k in ids] for ids in record['vertex_ids']]
 # Use the exact same two vertex triples, even if Blender flips diagonal in adjacent quad triangulation.
 ctr=sum(a+b,Vector())/6;delta=intersection(a,b);ctx=[]
 for tri in ts:
  p=[vs[k] for k in tri];c=sum(p,Vector())/3
  if (c-ctr).length<.026:ctx.append([list(v) for v in p])
 record[key]={'triangles':[[list(v) for v in a],[list(v) for v in b]],'intersection':delta,'context_triangles':ctx,'center_m':list(ctr)}
s,r,o=open_src(before);rv,ts=mesh(o);kd=KDTree(len(rv))
for i,v in enumerate(rv):kd.insert(v,i)
kd.balance()
for q in best:
 q['vertex_ids']=[[kd.find(Vector(x))[1] for x in t] for t in q['original']['rest_triangles']]
 assert all((kd.find(Vector(x))[2]<1e-6) for t in q['original']['rest_triangles'] for x in t)
 capture(o,s,r,q,'before')
s,r,o=open_src(after)
for q in best:capture(o,s,r,q,'after')
(D/'reports'/'contact_patch_geometry.json').write_text(json.dumps(best,ensure_ascii=False,indent=1))
