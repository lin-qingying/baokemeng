"""Tiny targeted vertex relaxation for final compact skin slit, preserving current weights.
The previous broad local weight plateau was rejected because it moved crossings to adjacent regions.
"""
from mathutils import Vector
from pathlib import Path
import json
def micro_repair(ob,report_path,iterations=3,factor=.20,max_step=.0018):
 d=json.loads(Path(report_path).read_text());seeds=set(k for h in d.values() for q in h if q['type']=='interior_crossing' for t in q['cage_nearest'] for k in t)
 adj=[set() for _ in ob.data.vertices]
 for e in ob.data.edges:
  a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 levels={k:0 for k in seeds}
 for k in seeds:
  for j in adj[k]:levels.setdefault(j,1)
 origin=[v.co.copy() for v in ob.data.vertices];p=[v.copy() for v in origin]
 for _ in range(iterations):
  new={}
  for i,l in levels.items():
   a=sum((p[j] for j in adj[i]),Vector())/len(adj[i]);q=p[i].lerp(a,factor*(1 if l==0 else .25))
   diff=q-origin[i]
   if diff.length>max_step:q=origin[i]+diff.normalized()*max_step
   new[i]=q
  for i,q in new.items():p[i]=q
 for i in levels:ob.data.vertices[i].co=p[i]
 ob.data.update()
 return {'seed_vertices':sorted(seeds),'affected_vertices':len(levels),'maximum_geometry_edit_m':max((p[i]-origin[i]).length for i in levels),'preserved_existing_skin_weights':True}
