"""All six source clips, every integer sample: nonadjacent self-overlaps and forbidden distal contacts.
Fixed mesh-index subsets are classified in rest position; joints intentionally seated in the shell are not rejected.
This is a finite sampled test, not a continuous collision proof."""
from pathlib import Path
import sys,json,math,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];rigreset(r);s.frame_set(0)
dg=bpy.context.evaluated_depsgraph_get();parts={o.name:o for o in s.objects if o.parent==r and o.type=='MESH'}
def ev(o):
 e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3);t=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);e.to_mesh_clear();return v,t
shell=next(n for n in parts if n.startswith('Shell'));tail=next(n for n in parts if n.startswith('Tail'));head=next(n for n in parts if n.startswith('Head'));eyes=[n for n in parts if n.startswith('Eye.')];ears=[n for n in parts if n.startswith('Ear.')];hands=[n for n in parts if n.startswith('Flipper')];feet=[n for n in parts if n.startswith('Foot.')];claws=[n for n in parts if n.startswith('Claw.')];solids=[head,shell,tail]+ears+hands+feet+claws
sub={};tris={};refs={};edges={};windows={};ovmax={}
for n,o in parts.items():
 if n not in solids:continue
 v,t=ev(o);tris[n]=t;ctr=v[t].mean(1);keep=np.ones(len(t),dtype=bool)
 if n==tail:keep=(ctr[:,1]>.285)|(ctr[:,2]>.32)
 if n in hands:keep=abs(ctr[:,0])>.277
 if n in feet:keep=ctr[:,2]<.125
 sub[n]=t[keep];e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1);_,idx=np.unique(e,axis=0,return_index=True);edges[n]=e[idx];e=edges[n];refs[n]=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
pairs=[(shell,n) for n in feet+hands+ears+claws+[tail]]+[(tail,n) for n in feet+hands+claws+ears]+[(head,n) for n in claws+hands]+[(ears[0],ears[1]),(feet[0],feet[1]),(hands[0],hands[1])]+[(e,h) for e in ears for h in hands];results={}
for nm,N in SPECS.items():
 rigreset(r);r.animation_data.action=bpy.data.actions[nm];bad={};strain={};floor=[];prior={}
 for fr in range(1,N+1):
  s.frame_set(fr);dg.update();trees={};verts={}
  for n in solids:
   v,t=ev(parts[n]);verts[n]=v;trees[n]=BVHTree.FromPolygons(v.tolist(),sub[n].tolist(),all_triangles=True)
   e=edges[n];dist=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1);rat=dist/np.maximum(refs[n],1e-12);samples=rat[refs[n]>.0006];a=strain.setdefault(n,[1.,1.]);a[0]=min(a[0],float(samples.min()));a[1]=max(a[1],float(samples.max()))
   if n in [tail]+ears+hands+feet:
    tb=BVHTree.FromPolygons(v.tolist(),tris[n].tolist(),all_triangles=True);ti=tris[n];badj=next(((i,j) for i,j in tb.overlap(tb) if i<j and not set(ti[i]).intersection(ti[j])),None)
    if badj:bad.setdefault('self '+n,[]).append(fr)
  for n,k in pairs:
   if trees[n].overlap(trees[k]):bad.setdefault(n+' ↔ '+k,[]).append(fr)
  floor.append(min(float(verts[n][:,2].min()) for n in feet))
 results[nm]=dict(frames=N,violations=bad,sole_min_over_clip_m=min(floor),sole_max_over_clip_m=max(floor),edge_length_ratio_range=strain);print(nm,'bad',bad,'floor',min(floor),flush=True)
rigreset(r);res={'method':'source evaluated triangle BVH forbidden distal surface intersections, plus within-mesh nonadjacent faces for tail/ears/limbs; per-vertex edge strain, integer frames; proximal anatomical contacts excluded','source_frames':sum(SPECS.values()),'pairs':pairs,'results':results,'passed':not any(v['violations'] for v in results.values())};(D/'reports'/'motion_clearance.json').write_text(json.dumps(res,indent=2,ensure_ascii=False));assert res['passed']
