"""Determine rigid enamel root attachment from the actual neutral skin triangles in contact."""
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
def seat_enamel(skin,rig,objs):
 dg=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update();dg.update()
 def get(o):
  m=o.evaluated_get(dg).data;v=np.array([list(p.co) for p in m.vertices]);m.calc_loop_triangles();t=np.array([p.vertices[:] for p in m.loop_triangles]);return m,v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
 sm,sp,tr,tree=get(skin);gs=[v.name for v in skin.vertex_groups]
 for ob in objs:
  if '犬齿' not in ob.name:continue
  _,x,f,b=get(ob);coll=np.array(tree.overlap(b),dtype='i');assert len(coll),ob.name
  sk=np.unique(coll[:,0]);ii=np.unique(tr[sk]);ws=[]
  for v in ii:ws.append(sum(gg.weight for gg in sm.vertices[int(v)].groups if gs[gg.group] in ['Jaw','Tongue']))
  w=float(np.median(ws));avg=float(np.mean(ws))
  # Enamel stays an actual rigid-like piece: every point has exactly the same joint mix.
  for g in list(ob.vertex_groups):ob.vertex_groups.remove(g)
  for n,vw in [('Head',1-w),('Jaw',w)]:
   if vw>1e-8:ob.vertex_groups.new(name=n).add(list(range(len(ob.data.vertices))),vw,'REPLACE')
  print('enamel socket',ob.name,w,avg,min(ws),max(ws))
 # Small eyebrow rolls belong to the local orbital skin, not a stationary strip pasted over it.
 # Barycentric interpolation takes into account the nearby eyelid's actual movement during blinking.
 for ob in objs:
  if not ob.name.startswith('眼上褶线'):continue
  rows=[]
  for v in ob.data.vertices:
   co,no,fi,dist=tree.find_nearest(v.co);p0,p1,p2=sp[tr[fi]];A=np.column_stack((p1-p0,p2-p0));uv=np.linalg.lstsq(A,np.array(co)-p0,rcond=None)[0];bary=np.clip(np.array([1-uv.sum(),*uv]),0,1);bary/=bary.sum();row={}
   for idx,w0 in zip(tr[fi],bary):
    for g0 in sm.vertices[int(idx)].groups:
     n=gs[g0.group];row[n]=row.get(n,0.)+w0*g0.weight
   rows.append(row)
  for vg in list(ob.vertex_groups):ob.vertex_groups.remove(vg)
  for i,row in enumerate(rows):
   for n,w in row.items():
    if w>.000001:(ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([i],float(w),'REPLACE')
