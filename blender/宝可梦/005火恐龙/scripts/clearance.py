"""Actual evaluated, per-frame regional triangle intersection and stance contact checks.
Adjacent continuous anatomical surfaces (e.g. shoulder socket) are intentionally excluded."""
import sys,math,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];rigreset(r);s.frame_set(0)
body=next(o for o in s.objects if o.name.startswith('Skin ·'));flame=next(o for o in s.objects if o.name.startswith('Tail flame'));dg=bpy.context.evaluated_depsgraph_get()
def geometry(o,topology=False):
 ev=o.evaluated_get(dg);me=ev.to_mesh();xyz=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
 if topology:
  me.calc_loop_triangles();tri=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3)
  labels=[max([(g.weight,o.vertex_groups[g.group].name) for g in v.groups]+[(-1,'')])[1] for v in me.vertices];res=xyz,tri,np.array(labels)
 else:res=xyz
 ev.to_mesh_clear();return res
xyz,tri,labs=geometry(body,True);_,ff,_=geometry(flame,True)
parts={}
def tag(n,mask):
 trs=tri[mask[tri].all(1)];uu,ii=np.unique(trs,return_inverse=True);parts[n]=(uu,ii.reshape(-1,3))
tag('Head',np.isin(labs,['Head','Jaw']))
tag('Core',np.isin(labs,['Neck','Chest','Spine','Hips','Head','Jaw']))
for sd in 'LR':
 tag('Forearm.'+sd,np.isin(labs,['Lower.Arm.'+sd,'End.Arm.'+sd]));tag('Leg.'+sd,np.char.endswith(labs,'Leg.'+sd))
tag('ProxTail',np.isin(labs,['Tail.01','Tail.02','Tail.03','Tail.04']))
pairs=[('Forearm.'+si,k) for si in 'LR' for k in ['Head','Core','Leg.L','Leg.R']]+[('Leg.L','Leg.R'),('Flame','Core'),('Flame','Forearm.L'),('Flame','Forearm.R'),('Flame','Leg.L'),('Flame','Leg.R'),('Flame','ProxTail')]
def tree(xyz,faces):return BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)
soles={si:np.where((labs=='End.Leg.'+si) & (xyz[:,2]<.003))[0] for si in 'LR'}
out={};hits=[];errors=[];tested=0
for name,end in SPECS.items():
 rigreset(r);r.animation_data.action=bpy.data.actions[name];rows=[];peaks={pair:0 for pair in pairs}
 for fr in range(1,end+1):
  s.frame_set(fr);dg.update();xx=geometry(body);fx=geometry(flame);sp={}
  for n,(one,fc) in parts.items():vv=xx[one];sp[n]=[vv,fc,vv.min(0),vv.max(0),None]
  sp['Flame']=[fx,ff,fx.min(0),fx.max(0),None]
  for na,nb in pairs:
   tested+=1;a,b=sp[na],sp[nb]
   if np.any(a[3]<b[2]) or np.any(b[3]<a[2]):continue
   a[4]=a[4] or tree(a[0],a[1]);b[4]=b[4] or tree(b[0],b[1]);count=len(a[4].overlap(b[4]));peaks[na,nb]=max(peaks[na,nb],count)
   if count:hits.append([name,fr,na,nb,count])
  z=[float(xx[soles[si],2].min()) for si in 'LR'];rows.append(z)
  if min(z)<-.001:errors.append([name,fr,'below ground',min(z)])
  if name!='Jump' and min(z)>.0015:errors.append([name,fr,'no planted foot',min(z)])
 out[name]={'frames':end,'min_sole_LR_m':np.min(rows,0).tolist(),'max_sole_LR_m':np.max(rows,0).tolist(),'highest_lower_sole_m':float(np.max(np.min(rows,1))),'overlapping_triangle_pair_peaks':{'/'.join(k):v for k,v in peaks.items()}}
rep={'per_clip':out,'tested_region_pairs_times_frames':tested,'collision_hits':hits,'stance_errors':errors,'regions':{k:len(v[1]) for k,v in parts.items()},'method':'evaluated triangle overlap for non-adjacent anatomical regions. The contiguous branch junctions, eye films, planted digits, mouth interior and the flame junction are intentional local interfaces; this is not an all-pairs or arbitrary-pose guarantee.','passed':not hits and not errors}
(D/'reports'/'clearance.json').write_text(json.dumps(rep,indent=2));print('CLEARANCE',rep['passed'],hits[:15],errors[:20]);assert rep['passed']
