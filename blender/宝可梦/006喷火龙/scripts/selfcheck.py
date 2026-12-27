"""Evaluated same-surface contacts, excluding triangles sharing a vertex. No spatial exemption."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
from mathutils.bvhtree import BVHTree
reset();regions=['Skin.Continuous','Patagium.L','Patagium.R'];stats={};idx={}
for nm in regions:
 o=bpy.data.objects[nm];me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;me.calc_loop_triangles();ids=[tuple(t.vertices) for t in me.loop_triangles];idx[nm]=(o,ids,list(map(set,ids)))
for n,end in {'Neutral':1,**SPECS}.items():
 if n!='Neutral':start(n)
 hits={k:[] for k in regions};floors={k:[] for k in ('L','R')}
 for f in range(1,end+1):
  sc.frame_set(f)
  for nm,(o,ids,masks) in idx.items():
   ar=points(o);tree=BVHTree.FromPolygons(ar,ids,all_triangles=True);pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and not masks[i]&masks[j]]
   if pairs:hits[nm].append([f,len(pairs)])
  core=points(idx['Skin.Continuous'][0])
  for si,sg in [('L',1),('R',-1)]:
   minz=[float(core[(core[:,0]*sg>.18)&(core[:,1]<.6),2].min())]+[float(points(o)[:,2].min()) for o in objs if o.name.endswith('.'+si) and o.name.startswith(('Toe.','Claw.Toe.'))];floors[si].append(min(minz))
 stats[n]={'frames':end,'nonadjacent_triangle_contacts':{k:v for k,v in hits.items() if v},'foot_z_range_m':{k:[min(v),max(v)]for k,v in floors.items()}}
 print(n,stats[n],flush=True)
dump('self-contact.json',stats)
