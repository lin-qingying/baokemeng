"""BVH self-overlap across all six authored clips in final evaluated mesh.
Skip only triangles sharing a vertex. Distinct facial overlays are intentionally not treated as skin folds.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get()
out={};bad=[]
for ob in [o for o in s.objects if o.name.startswith(('Skin ·','Tail flame'))]:
 ev=ob.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();tri=[tuple(t.vertices) for t in me.loop_triangles];ss=[set(t) for t in tri];ev.to_mesh_clear();summary={}
 for n,N in SPECS.items():
  rigreset(r);r.animation_data.action=bpy.data.actions[n];rows=[]
  for fr in range(1,N+1):
   s.frame_set(fr);dg.update();ev=ob.evaluated_get(dg);me=ev.to_mesh();vv=[v.co.copy() for v in me.vertices];ev.to_mesh_clear();bv=BVHTree.FromPolygons(vv,tri,all_triangles=True)
   overlap=[(i,j) for i,j in bv.overlap(bv) if i<j and ss[i].isdisjoint(ss[j])];rows.append(len(overlap))
   if overlap:bad.append((n,fr,ob.name,len(overlap),[tuple((sum([vv[a] for a in tri[i]],V((0,0,0)))/3)) for i,j in overlap[:3]]))
  summary[n]={'frames':N,'max_crossings':max(rows),'affected_frames':sum(z>0 for z in rows)}
 out[ob.name]=summary
rep={'passed':not bad,'sampling':'all keyed frames, actual subdivided and skinned triangle intersection, exclude shared vertices only, skin + flame checked independently','results':out,'failures':bad}
(D/'reports'/'motion_folds.json').write_text(json.dumps(rep,indent=2));print('FOLDS',len(bad),bad[:3]);assert not bad
