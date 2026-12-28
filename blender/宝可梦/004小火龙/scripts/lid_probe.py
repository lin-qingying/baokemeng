"""Evaluate real upper and lower lid mesh intersections and actual covering of the undeformed iris, not eye texture compression."""
import bpy,numpy as np,json,math,os,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get();skin=next(o for o in sc.objects if o.name.startswith('皮肤'));obs=[o for o in sc.objects if '眼睑' in o.name];sc.frame_set(0);r['blink_L']=0.;r['blink_R']=0.;r.update_tag();bpy.context.view_layer.update()
def get(o):
 m=o.evaluated_get(dg).data;m.calc_loop_triangles();v=np.array([list(v.co) for v in m.vertices]);t=np.array([a.vertices[:] for a in m.loop_triangles]);bt=BVHTree.FromPolygons(v,t,all_triangles=True);mat=np.array([a.material_index for a in m.loop_triangles]);return v,t,bt,mat
sv,sf,sb,ma=get(skin);tri=sv[sf].mean(1);xx=tri[(ma==6)&(tri[:,0]>0)];res=[]
for k in np.linspace(0,1,int(os.getenv("LID_STEPS","17"))):
 r['blink_L']=r['blink_R']=float(k);r.update_tag();bpy.context.view_layer.update();dg.update();ge={o.name:get(o) for o in obs};row={'k':k,'self':{},'lid_lid':{},'brow_lid':{},'skin':{},'coverage':{}}
 for n,(x,t,b,mm) in ge.items():
  hits=np.array(b.overlap(b),dtype='i').reshape(-1,2);h=hits[hits[:,0]<hits[:,1]];hh=h[~(t[h[:,0],:,None]==t[h[:,1],None,:]).any((1,2))];row['self'][n]=len(hh)
  row['skin'][n]=len(b.overlap(sb))
  if len(hh) and k in (0.,.5,1.):print('lid_self',k,n,hh[:4].tolist(),x[t[hh[0,0]]].mean(0).tolist())
 for st in 'LR':
  aa=ge['上眼睑 · '+st];bb=ge['下眼睑 · '+st];row['lid_lid'][st]=len(aa[2].overlap(bb[2]));brow=get(bpy.data.objects['眼上褶线 · '+('1' if st=='L' else '-1')]);row['brow_lid'][st]=len(aa[2].overlap(brow[2]))+len(bb[2].overlap(brow[2]))
 for az in ([5,28,54,82] if (len(res)%max(1,int(os.getenv("LID_STEPS","17"))//16)==0 or k>=.999) else []):
  dr=np.array([math.sin(math.radians(az)),-math.cos(math.radians(az)),.035]);dr/=np.linalg.norm(dr);eligible=covered=0
  for pt in xx:
   # From far side of ray, only already-visible original iris centroids count.
   q=pt+dr*.33;hit,no,fi,d=sb.ray_cast(q,-dr,.50)
   if hit is None or np.linalg.norm(np.array(hit)-pt)>.00022:continue
   eligible+=1
   for n,(x,t,b,mm) in ge.items():
    if n.endswith('L') and b.ray_cast(q,-dr,max(.0,d-.000001))[0] is not None:covered+=1;break
  row['coverage'][az]=[covered,eligible]
 res.append(row)
print('SUMMARY',[(round(row['k'],2),sum(row['self'].values()),sum(row['lid_lid'].values()),row['coverage'].get(28)) for row in res]);(R/'technical'/'眼睑空间数据.json').write_text(json.dumps(res,ensure_ascii=False,indent=1))
