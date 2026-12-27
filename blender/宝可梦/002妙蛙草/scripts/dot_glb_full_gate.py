"""Independent unmodified GLB reimport: fixed triangle nonadjacent intersections, 187 frames."""
import sys,bpy,json
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);out=Path(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
s=bpy.context.scene;s.render.fps=24
r=next(o for o in s.objects if o.type=='ARMATURE');pp=[o for o in s.objects if o.type=='MESH']
ids=[x for x in [r]+[o.data.shape_keys for o in pp if o.data.shape_keys] if x.animation_data]
def reset():
 for x in ids:
  x.animation_data.action=None
  for t in x.animation_data.nla_tracks:t.mute=True
 for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
 for o in pp:
  if o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks:k.value=0
 bpy.context.view_layer.update()
reset();s.frame_set(0)
sel=[o for o in pp if o.name in ('Body.Continuous','Head.Cranium','Bud.Overlap','Bud.Calyx') or o.name.startswith(('Leaf.','Bud.Sepal.'))]
assert len(sel)==16, [o.name for o in sel]
prep={}
for o in sel:
 m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;m.calc_loop_triangles()
 vs=[v.co.copy() for v in m.vertices];tt=[tuple(f.vertices) for f in m.loop_triangles]
 kd=KDTree(len(vs))
 for i,v in enumerate(vs):kd.insert(v,i)
 kd.balance(); canonical=[min(j for p,j,d in kd.find_range(v,2e-7)) for v in vs]
 prep[o.name]=(tt,[frozenset(canonical[i] for i in t) for t in tt],canonical)
res={};maxdup=0
for nm,end in [('Neutral',0),('Idle',49),('Walk',33),('Run',25),('Jump',33),('Attack',25),('Hit',21)]:
 reset()
 if end:
  for x in ids:
   tr=next(t for t in x.animation_data.nla_tracks if t.name==nm);x.animation_data.action=tr.strips[0].action
  off=r.animation_data.action.frame_range[0]-1.
 else:off=0
 fs=range(1,end+1) if end else [0];bad={}
 for i in fs:
  s.frame_set(round(i+off));dg=bpy.context.evaluated_depsgraph_get()
  for o in sel:
   m=o.evaluated_get(dg).data;vs=[v.co for v in m.vertices]
   tt,sets,canonical=prep[o.name]
   assert len(vs)==len(canonical)
   e=max((vs[k]-vs[j]).length for k,j in enumerate(canonical));maxdup=max(e,maxdup)
   tree=BVHTree.FromPolygons(vs,tt,all_triangles=True)
   hits=sum(1 for a,b in tree.overlap(tree) if a<b and sets[a].isdisjoint(sets[b]))
   if hits:bad[f'{i}:{o.name}']=hits
 res[nm]={'frames':len(fs),'nonadjacent_triangle_hits':bad};print(nm,len(fs),bad,flush=True)
out.write_text(json.dumps({'method':'independently cold imported fixed GLB triangle BVH every integer action frame; UV split vertices matched at rest tolerance 0.2um and evaluated position rechecked; tested per closed structural mesh only','objects':[o.name for o in sel],'clips':res,'max_duplicate_position_error_m':maxdup},indent=2))
print('COMPLETE',maxdup,flush=True)
