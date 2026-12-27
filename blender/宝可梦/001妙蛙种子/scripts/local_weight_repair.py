"""Local equivalence ramp for real V2.1 triangle crossings; no animation shortening.
Every measured small cluster is moved to a common continuous bone blend inside the
crease, and tapered smoothly back to the anatomical field outside it.
"""
from pathlib import Path
from mathutils import Vector
import json

def smooth(a,b,x):
 t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
def equalize_weights(ob,report_path,inner=.020,outer=.060):
 data=json.loads(Path(report_path).read_text())
 seeds=set(k for hits in data.values() for q in hits if q['type']=='interior_crossing' for t in q['cage_nearest'] for k in t)
 V=ob.data.vertices;W=[{ob.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>1e-6} for v in V]
 # Cluster affected positions by local surface distance; opposite limbs are never mixed.
 clusters=[]
 for i in sorted(seeds):
  linked=[cl for cl in clusters if min((V[i].co-V[j].co).length for j in cl)<.043]
  if not linked:clusters.append({i})
  else:
   c={i}
   for cl in linked:c.update(cl);clusters.remove(cl)
   clusters.append(c)
 changed=set();fields=[]
 for c in clusters:
  p=sum((V[i].co for i in c),Vector())/len(c)
  agg={}
  for i in c:
   for n,w in W[i].items():agg[n]=agg.get(n,0)+w/len(c)
  avg=dict(sorted(agg.items(),key=lambda x:-x[1])[:3]);ss=sum(avg.values());avg={n:w/ss for n,w in avg.items()}
  fields.append({'centre_m':list(p),'seed_vertices':sorted(c),'target_weights':avg})
  for v in V:
   d=min((v.co-V[i].co).length for i in c);t=1-smooth(inner,outer,d)
   if t<=0:continue
   a={n:w*(1-t) for n,w in W[v.index].items()}
   for n,w in avg.items():a[n]=a.get(n,0)+w*t
   aa=dict(sorted(((n,w) for n,w in a.items() if w>1e-5),key=lambda x:-x[1])[:4]);su=sum(aa.values());W[v.index]={n:w/su for n,w in aa.items()};changed.add(v.index)
 # At most four influences over each subdividing neighbourhood, removing lowest local mass.
 hood=[{v.index} for v in V]
 for f in ob.data.polygons:
  for v in f.vertices:hood[v].update(f.vertices)
 removed=0
 for _ in range(30):
  again=False
  for h in hood:
   keys=set().union(*(W[k].keys() for k in h))
   while len(keys)>4:
    valid=[g for g in keys if all(len(W[k])>1 for k in h if g in W[k])]
    if not valid:raise RuntimeError(('unsupported local skin palette',keys))
    g=min(valid,key=lambda g:sum(W[k].get(g,0.) for k in h))
    for k in h:
     if g in W[k]:
      W[k].pop(g);su=sum(W[k].values());W[k]={n:w/su for n,w in W[k].items()};removed+=1
    keys=set().union(*(W[k].keys() for k in h));again=True
  if not again:break
 assert max(len(set().union(*(W[k].keys() for k in h))) for h in hood)<=4
 for g in list(ob.vertex_groups):ob.vertex_groups.remove(g)
 G={n:ob.vertex_groups.new(name=n) for n in sorted(set().union(*(w.keys() for w in W)))}
 for i,w in enumerate(W):
  for n,a in w.items():G[n].add([i],a,'REPLACE')
 return {'fields':fields,'affected_vertices':len(changed),'limited_support_weights':removed}

def equalize_topology(ob,report_path,plateau=2,falloff=3):
 """For a remaining geometric crossing, make all cage stencils of those triangles
 share one local blend. A non-singular affine skin transform cannot create a
 crossing inside a patch with identical weights. 2-ring plateau and 3-ring fade
 apply only to identified anatomical locations, not whole limbs.
 """
 data=json.loads(Path(report_path).read_text());V=ob.data.vertices
 seeds=set(k for hits in data.values() for q in hits if q['type']=='interior_crossing' for t in q['cage_nearest'] for k in t)
 W=[{ob.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>1e-6} for v in V]
 adj=[set() for _ in V]
 for f in ob.data.polygons:
  for v in f.vertices:adj[v].update(f.vertices)
 clusters=[]
 for i in sorted(seeds):
  linked=[cl for cl in clusters if min((V[i].co-V[j].co).length for j in cl)<.060]
  if not linked:clusters.append({i})
  else:
   c={i}
   for cl in linked:c.update(cl);clusters.remove(cl)
   clusters.append(c)
 protected={};fields=[];changed=set()
 for c in clusters:
  agg={}
  for i in c:
   for n,w in W[i].items():agg[n]=agg.get(n,0)+w/len(c)
  avg=dict(sorted(agg.items(),key=lambda x:-x[1])[:3]);ss=sum(avg.values());avg={n:w/ss for n,w in avg.items()}
  levels={k:0 for k in c};front=set(c)
  for i in range(1,plateau+falloff+1):
   near={j for k in front for j in adj[k] if j not in levels}
   for k in near:levels[k]=i
   front=near
  for k,L in levels.items():
   t=1. if L<=plateau else 1-smooth(plateau,plateau+falloff+1,L)
   a={n:w*(1-t) for n,w in W[k].items()}
   for n,w in avg.items():a[n]=a.get(n,0)+w*t
   aa=dict(sorted(((n,w) for n,w in a.items() if w>1e-5),key=lambda x:-x[1])[:4]);su=sum(aa.values());W[k]={n:w/su for n,w in aa.items()};changed.add(k)
   if L<=plateau:protected[k]=set(avg)
  fields.append({'cluster':sorted(c),'centre_m':list(sum((V[k].co for k in c),Vector())/len(c)),'target_weights':avg,'plateau_vertices':sum(L<=plateau for L in levels.values()),'affected_vertices':len(levels)})
 removed=0
 for _ in range(40):
  again=False
  for h in adj:
   keys=set().union(*(W[k].keys() for k in h))
   while len(keys)>4:
    valid=[g for g in keys if all(len(W[k])>1 and g not in protected.get(k,set()) for k in h if g in W[k])]
    if not valid:raise RuntimeError(('overlapping protected plateau',keys))
    g=min(valid,key=lambda g:sum(W[k].get(g,0.) for k in h))
    for k in h:
     if g in W[k]:
      W[k].pop(g);su=sum(W[k].values());W[k]={n:w/su for n,w in W[k].items()};removed+=1
    keys=set().union(*(W[k].keys() for k in h));again=True
  if not again:break
 assert max(len(set().union(*(W[k].keys() for k in h))) for h in adj)<=4
 for g in list(ob.vertex_groups):ob.vertex_groups.remove(g)
 G={n:ob.vertex_groups.new(name=n) for n in sorted(set().union(*(w.keys() for w in W)))}
 for i,w in enumerate(W):
  for n,a in w.items():G[n].add([i],a,'REPLACE')
 return {'fields':fields,'localized_vertices':len(changed),'limited_support_weights':removed,'protected_plateau_vertices':len(protected)}
