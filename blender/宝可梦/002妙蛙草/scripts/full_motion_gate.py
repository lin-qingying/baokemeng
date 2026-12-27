"""Narrow high-value collision gate over all integer frames of the six authored actions.
Counts BVH intersections between non-neighbouring triangles of each closed structural mesh;
does not claim inter-object contacts such as a claw inset into its foot are collisions.
"""
import sys,bpy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from geometry import *;from motion import reset,SPECS
from mathutils.bvhtree import BVHTree
rig=bpy.data.objects['Creature.Rig'];s=bpy.context.scene
selected=[o for o in s.objects if o.type=='MESH' and o.parent==rig and (o.name in ('Body.Continuous','Head.Cranium','Bud.Overlap') or o.name.startswith(('Leaf.','Bud.Sepal.')) or o.name=='Bud.Calyx')]
prep={}
def count(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data
 if o.name not in prep:m.calc_loop_triangles();tt=[tuple(f.vertices) for f in m.loop_triangles];prep[o.name]=(tt,[frozenset(x) for x in tt])
 tt,sets=prep[o.name];tree=BVHTree.FromPolygons([v.co for v in m.vertices],tt,all_triangles=True);return sum(1 for i,j in tree.overlap(tree) if i<j and sets[i].isdisjoint(sets[j]))
res={}
for nm,end in [('Neutral',0),*SPECS.items()]:
 reset(rig)
 if end:rig.animation_data.action=bpy.data.actions[nm]
 bad={};fs=range(1,end+1) if end else [0]
 for f in fs:
  s.frame_set(f)
  for o in selected:
   n=count(o)
   if n:bad[str(f)+':'+o.name]=n
 res[nm]={'frames':len(fs),'nonadjacent_triangle_hits':bad};print(nm,len(fs),bad,flush=True)
p=D/'reports'/'full_motion_self_intersection.json';p.write_text(json.dumps({'method':'evaluated closed mesh nonadjacent triangle BVH self-overlap at every integer frame; cross-object contacts and inter-frame continuous motion not tested','objects':[o.name for o in selected],'clips':res},indent=2))
if any(v['nonadjacent_triangle_hits'] for v in res.values()):raise RuntimeError('Non-neighbouring structural triangles intersect; read the report.')
