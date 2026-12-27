"""Local cage relaxation around intersections in the rendered subdivision surface.
It repairs branch/ankle support rings; the unaffected face, toes, sole and flame do not get globally smoothed."""
from common import *
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
def untangle(o,weights=True):
 dg=bpy.context.evaluated_depsgraph_get();me=o.data;neighbors=[set() for _ in me.vertices]
 for e in me.edges:i,j=e.vertices[:];neighbors[i].add(j);neighbors[j].add(i)
 hist=[];ever=set();post=0
 for it in range(72):
  bpy.context.view_layer.update();ev=o.evaluated_get(dg);em=ev.to_mesh();em.calc_loop_triangles();ts=[tuple(t.vertices) for t in em.loop_triangles];vx=[v.co.copy() for v in em.vertices];tree=BVHTree.FromPolygons(vx,ts,all_triangles=True);hits=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j])];ev.to_mesh_clear();hist.append(len(hits))
  if not hits and post>=6:break
  pos=[v.co.copy() for v in me.vertices];kd=KDTree(len(pos))
  for i,p in enumerate(pos):kd.insert(p,i)
  kd.balance();bad=set()
  for i,j in hits:
   for t in [i,j]:
    center=sum((vx[q] for q in ts[t]),V((0,0,0)))/3
    bad.update(k for _,k,_ in kd.find_n(center,5))
  if not hits:bad=ever;post+=1
  else:ever.update(bad)
  nbr=set(j for i in bad for j in neighbors[i])-bad;nbr2=set(j for i in nbr for j in neighbors[i])-nbr-bad
  for layer,blend in [(bad,.46 if hits else .35),(nbr,.26 if hits else .20),(nbr2,.10)]:
   for i in layer:
    if pos[i].z<.013:continue
    mean=sum((pos[j] for j in neighbors[i]),V((0,0,0)))/len(neighbors[i])
    me.vertices[i].co=pos[i].lerp(mean,blend)
  me.update()
 print('LOCAL CAGE FAIRING',hist)
 if hist[-1]:raise ValueError('Cannot clear branch crossings')
 if not weights:return hist
 # Repaint the branch and ankle gradients across actual topology (baked normalised groups ≤4).
 # Geodesic diffusion follows connected rings: no nearest-body weighting onto unrelated parts.
 weights=[{g.group:g.weight for g in v.groups} for v in me.vertices]
 for step in range(3):
  nxt=[]
  for i,w in enumerate(weights):
   pt=me.vertices[i].co;eligible=pt.z<.62 and .106<abs(pt.x)<.31 and pt.z>.072
   if not eligible:nxt.append(w);continue
   avg={}
   for j in neighbors[i]:
    for bn,v in weights[j].items():avg[bn]=avg.get(bn,0)+v/len(neighbors[i])
   nw={bn:.40*w.get(bn,0)+.60*avg.get(bn,0) for bn in w.keys()|avg.keys()}
   top=sorted(nw.items(),key=lambda x:-x[1])[:2];ss=sum(v for n,v in top);nxt.append({n:v/ss for n,v in top if v/ss>1e-7})
  weights=nxt
 for i,w in enumerate(weights):
  old=[g.group for g in me.vertices[i].groups]
  for bn in old:o.vertex_groups[bn].remove([i])
  for bn,v in w.items():o.vertex_groups[bn].add([i],v,'REPLACE')
 return hist
