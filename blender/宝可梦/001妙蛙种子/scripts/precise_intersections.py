import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from triangle_contact import intersection
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=Path(args[0]) if args else D/'model.blend';out=Path(args[1]) if len(args)>1 else D/'reports'/'precise_intersection.json'
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];o=next(o for o in s.objects if o.name.startswith('Body |'))
def mesh_data():
 dg=bpy.context.evaluated_depsgraph_get();eo=o.evaluated_get(dg);m=eo.to_mesh();m.calc_loop_triangles();vs=[v.co.copy() for v in m.vertices];ts=[tuple(f.vertices) for f in m.loop_triangles];eo.to_mesh_clear();return vs,ts
rv,restt=mesh_data();kd=KDTree(len(o.data.vertices))
for v in o.data.vertices:kd.insert(v.co.copy(),v.index)
kd.balance()
result={};regions={}
tests=[('Rest',1)]+[(n,f) for n,end in {'Idle':33,'Walk':25,'Run':17,'Jump':25,'Attack':25,'Hit':17}.items() for f in range(1,end+1)]
if len(args)>2 and args[2]=='prior':
 prior=json.load(open(D/'reports'/'precise_intersection_before.json'));tests=[('Rest',1)]+[(k.split(':')[0],int(k.split(':')[1])) for k,h in prior.items() if h]
if len(args)>2 and args[2].startswith('frames:'):
 tests=[('Rest',1)]+[(k.split(':')[0],int(k.split(':')[1])) for k in args[2][len('frames:'):].split(',') if k]
for name,fr in tests:
 if name!='Rest':r.animation_data.action=bpy.data.actions[name]
 s.frame_set(fr);vs,ts=mesh_data();assert len(vs)==len(rv);tree=BVHTree.FromPolygons(vs,ts,all_triangles=True,epsilon=0.);hits=[]
 for a,b in tree.overlap(tree):
  if a>=b or set(ts[a])&set(ts[b]):continue
  A=[vs[k] for k in ts[a]];B=[vs[k] for k in ts[b]];cls=intersection(A,B);RA=[rv[k] for k in ts[a]];RB=[rv[k] for k in ts[b]]
  pa=sum(RA,Vector())/3;pb=sum(RB,Vector())/3
  baseA=[kd.find(p)[1] for p in RA];baseB=[kd.find(p)[1] for p in RB]
  hits.append(dict(tris=[a,b],type=cls['type'],extent=cls['extent'],segment=cls.get('segment'),rest_centers=[list(pa),list(pb)],posed_centers=[list(sum(A,Vector())/3),list(sum(B,Vector())/3)],cage_nearest=[baseA,baseB],posed_triangles=[[list(v) for v in A],[list(v) for v in B]],rest_triangles=[[list(v) for v in RA],[list(v) for v in RB]]))
 result[f'{name}:{fr}']=hits
 if hits:
  print(name,fr,len(hits),sum(h['type']=='interior_crossing' for h in hits),max(h['extent'] for h in hits),flush=True)
out.write_text(json.dumps(result,indent=1))
