"""Pose-informed grooming of a neutral cage. Detect foldbacks on sampled constraint poses,
locate them on the posed editing cage, fair ONLY the implicated patches and ease local weight gradients."""
from common import *
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
def groom(o,r):
 dg=bpy.context.evaluated_depsgraph_get();s=bpy.context.scene;me=o.data;sub=next(m for m in o.modifiers if m.type=='SUBSURF')
 nb=[set() for _ in me.vertices]
 for e in me.edges:i,j=e.vertices[:];nb[i].add(j);nb[j].add(i)
 poses={'Idle':[13,30],'Walk':[5,9,12,20,25,28],'Run':[4,7,10,16,19,22],'Attack':[10,16,18,21],'Jump':[7,17,29],'Hit':[7,10,14]};history=[];original=np.array([list(v.co) for v in me.vertices]);t0=None;allframes=False
 for step in range(35):
  rigreset(r);s.frame_set(0);dg.update();ev=o.evaluated_get(dg);em=ev.to_mesh();em.calc_loop_triangles();t0=[tuple(t.vertices) for t in em.loop_triangles];ss=[set(t) for t in t0];ev.to_mesh_clear()
  bad=set();count=0
  for nm,fs in poses.items():
   rigreset(r);r.animation_data.action=bpy.data.actions[nm]
   for fr in fs:
    s.frame_set(fr);dg.update();ev=o.evaluated_get(dg);em=ev.to_mesh()
    if t0 is None:em.calc_loop_triangles();t0=[tuple(t.vertices) for t in em.loop_triangles];ss=[set(t) for t in t0]
    xx=[v.co.copy() for v in em.vertices];bv=BVHTree.FromPolygons(xx,t0,all_triangles=True);hits=[(i,j) for i,j in bv.overlap(bv) if i<j and ss[i].isdisjoint(ss[j])];ev.to_mesh_clear()
    if not hits:continue
    count+=len(hits);sub.show_viewport=False;dg.update();ev=o.evaluated_get(dg);em=ev.to_mesh();kd=KDTree(len(em.vertices))
    for k,v in enumerate(em.vertices):kd.insert(v.co,k)
    kd.balance();ev.to_mesh_clear();sub.show_viewport=True;dg.update()
    for i,j in hits:
     for t in [i,j]:
      p=sum((xx[k] for k in t0[t]),V((0,0,0)))/3
      bad.update(k for _,k,_ in kd.find_n(p,8))
  history.append(count);rigreset(r);s.frame_set(0)
  if not count:
   if allframes:break
   allframes=True;poses={n:range(1,N+1) for n,N in SPECS.items()};continue
  nbr=set(j for i in bad for j in nb[i])-bad;nbr2=set(j for i in nbr for j in nb[i])-nbr-bad
  for rm in range(2):
   cur=[v.co.copy() for v in me.vertices];weights=[{g.group:g.weight for g in v.groups} for v in me.vertices]
   for layer,b in [(bad,.41),(nbr,.24),(nbr2,.10)]:
    for i in layer:
     if cur[i].z<.028:continue
     mid=sum((cur[j] for j in nb[i]),V((0,0,0)))/len(nb[i]);me.vertices[i].co=cur[i].lerp(mid,b)
     ww=weights[i];avg={}
     for j in nb[i]:
      for k,v in weights[j].items():avg[k]=avg.get(k,0)+v/len(nb[i])
     w={k:ww.get(k,0)*(1-b)+avg.get(k,0)*b for k in avg.keys()|ww.keys()};ws=sorted(w.items(),key=lambda q:-q[1])[:2];tot=sum(v for k,v in ws)
     for k in ww:o.vertex_groups[k].remove([i])
     for k,v in ws:
      if v/tot>1e-7:o.vertex_groups[k].add([i],v/tot,'REPLACE')
   me.update()
 if history[-1]:raise ValueError('Pose-informed cage repair did not converge: '+str(history))
 print('POSE-INFORMED FAIRING',history);return history
