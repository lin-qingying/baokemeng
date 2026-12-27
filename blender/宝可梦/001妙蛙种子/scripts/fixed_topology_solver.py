"""Solve a single safe triangulation of the editable subdivided quad surface.
All possible two-diagonal triangulations are tested at every actual source frame,
and a boolean constraint forbids each non-adjacent overlap. We choose one invariant
assignment, never pick topology per frame. This is on our own mesh, not GLB patching.
"""
import bpy,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from collections import defaultdict,Counter
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from triangle_contact import intersection
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=args[0] if args else str(D/'model.blend'));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];o=next(o for o in s.objects if o.name.startswith('Body |'))
# Read only the evaluated quad surface, preserving actual cage and all source actions.
def verts_polys():
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=eo.to_mesh();vs=[v.co.copy() for v in m.vertices];q=[tuple(f.vertices) for f in m.polygons];eo.to_mesh_clear();return vs,q
v,q=verts_polys();assert all(len(f)==4 for f in q),Counter(map(len,q))
T=[];owners=[]
for i,(a,b,c,d) in enumerate(q):
 for choice,triangles in [(0,((a,b,c),(a,c,d))),(1,((a,b,d),(b,c,d)))]:
  for t in triangles:T.append(t);owners.append((i,choice))
ts=[set(t) for t in T]
dur={'Idle':33,'Walk':25,'Run':17,'Jump':25,'Attack':25,'Hit':17}
constraints={};stats={}
for n,f in [('Rest',1)]+[(n,f) for n,end in dur.items() for f in range(1,end+1)]:
 if n!='Rest':r.animation_data.action=bpy.data.actions[n]
 s.frame_set(f);V,Q=verts_polys();assert Q==q
 tree=BVHTree.FromPolygons(V,T,all_triangles=True,epsilon=0.);hits=0
 for a,b in tree.overlap(tree):
  if a>=b or owners[a][0]==owners[b][0] or ts[a]&ts[b]:continue
  i,ci=owners[a];j,cj=owners[b]
  k=(i,ci,j,cj) if i<j else (j,cj,i,ci)
  typ=intersection([V[h] for h in T[a]],[V[h] for h in T[b]])
  # For a zero-candidate goal even a candidate classified as contact/numerical
  # is excluded from the invariant topology if a safe alternative exists.
  hits+=1
  if k not in constraints:constraints[k]={'first_frame':f'{n}:{f}','type':typ['type'],'extent_m':typ['extent'],'occurrences':0}
  constraints[k]['occurrences']+=1
 stats[f'{n}:{f}']=hits
 if hits:print(n,f,'potential_diagonal_pairs',hits,'constraints',len(constraints),flush=True)
# Solve forbidden choice pairs by branch and implication propagation. Most faces
# appear in no constraint, so keep fixed diagonal 0 everywhere else.
graph=defaultdict(list);variables=set()
for i,ci,j,cj in constraints:
 graph[(i,ci)].append((j,1-cj));graph[(j,cj)].append((i,1-ci));variables.update((i,j))
order=sorted(variables,key=lambda i:-(len(graph[i,0])+len(graph[i,1])))
def propagate(A,key,val):
 B=A.copy();stack=[(key,val)]
 while stack:
  k,c=stack.pop()
  if k in B:
   if B[k]!=c:return None
   continue
  B[k]=c;stack.extend(graph[k,c])
 return B
def solve(A):
 k=next((i for i in order if i not in A),None)
 if k is None:return A
 for c in (0,1):
  B=propagate(A,k,c)
  if B is not None:
   C=solve(B)
   if C is not None:return C
 return None
assign=solve({})
print('SOLVER',len(q),'faces',len(constraints),'forbidden combos',len(variables),'affected faces','satisfiable',assign is not None,flush=True)
if assign is None:
 out={'satisfiable':False,'constraints':[{'faces':[i,j],'choices':[ci,cj],**v} for (i,ci,j,cj),v in constraints.items()],'scan':stats}
else:
 assert all(not(assign[i]==ci and assign[j]==cj) for i,ci,j,cj in constraints)
 alt=sorted(i for i,c in assign.items() if c==1)
 print('ALTERNATE',alt,flush=True)
 out={'satisfiable':True,'evaluated_quad_count':len(q),'tested_frames':len(stats),'forbidden_combinations':len(constraints),'affected_faces':len(variables),'fixed_diagonal':'q0-q2','alternate_diagonal':'q1-q3','alternate_faces':alt,'constraint_details':[{'faces':[i,j],'choices':[ci,cj],**v} for (i,ci,j,cj),v in constraints.items()],'scan_potential_pairs':stats}
(D/'reports'/'fixed_triangulation.json').write_text(json.dumps(out,indent=2))
assert out['satisfiable'],'No consistent diagonal assignment -- local cage must be repaired'
