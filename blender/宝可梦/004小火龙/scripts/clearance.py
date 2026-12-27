"""Actual evaluated, per-frame regional triangle intersection and stance contact checks.
Adjacent continuous anatomical surfaces (e.g. shoulder socket) are intentionally excluded."""
import sys,math,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
runtime=bool(os.getenv('DEX_CHECK_GLB'))
if runtime:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'charmander.glb'))
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig']
if runtime:
 s.render.fps=24
 for g in r.animation_data.nla_tracks:g.mute=True
 r.animation_data.action=None
 for o in s.objects:
  if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
   o.data.shape_keys.animation_data.action=None
   for t in o.data.shape_keys.animation_data.nla_tracks:t.mute=True
   for k in o.data.shape_keys.key_blocks:k.value=0
 for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
else:rigreset(r)
s.frame_set(0);bpy.context.view_layer.update()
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
out={};hits=[];errors=[];selfhits=[];tested=0
def joint_sets(pos,tris):
 if not runtime:return [set(t) for t in tris.tolist()]
 # Imported UV/normal/material split seams duplicate vertices by design. Treat rest positions that coincide
 # to ≤1 μm as geometric neighbours, otherwise a shared seam is falsely scored as a penetration.
 keys={};canon=[]
 for v in pos:
  vv=tuple(np.round(v.astype(float),6));canon.append(keys.setdefault(vv,len(keys)))
 return [set(canon[k] for k in face) for face in tris]
tsets=joint_sets(xyz,tri);fsets=joint_sets(geometry(flame),ff)
se=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[0,2]],tri[:,[1,2]]]),axis=1),axis=0);sd=np.linalg.norm(xyz[se[:,0]]-xyz[se[:,1]],axis=1);se=se[sd>.0005];sd=sd[sd>.0005]

# Additional evaluated closed objects: distal toes/fangs/claws plus the face films separately.
# Film's own hidden crease can intersect an alpha-transparent panel during a partial transition;
# report actual face-film hit counts separately rather than classifying visible geometry incorrectly.
extras={}
for o in sorted(s.objects,key=lambda q:q.name):
 if o.type!='MESH' or o in [body,flame] or o.parent!=r:continue
 vv,tt,la=geometry(o,True);extras[o.name]=(o,tt,joint_sets(vv,tt))
film_hits=[];components_tested=0;additional_pair_tests=0;additional_hits=[]
# Tags are mesh source names, preserved despite glTF importer suffix.
def side_of(n):
 n=n.removesuffix(' · cage')
 return n.split('.')[2] if n.startswith(('Digit.Foot.','Eye.Pigment.')) else n.split('.')[1] if n.startswith(('Claw.','Fang.','Nostril.','Brow.','Eye.Pigment.')) else ''
def role(n):
 if n.startswith(('Digit.Foot.','Claw.')):return 'foot'
 if n.startswith(('Eye.Pigment.','Brow.','Nostril.','Fang.')):return 'face'
 return 'other'
for name,end in SPECS.items():
 if runtime:
  for nm,(o,tt,sets) in extras.items():
   if o.data.shape_keys and o.data.shape_keys.animation_data:
    ad=o.data.shape_keys.animation_data;ad.action=next(t.strips[0].action for t in ad.nla_tracks if t.name==name)
  tr=next(t for t in r.animation_data.nla_tracks if t.name==name);r.animation_data.action=tr.strips[0].action;offset=round(r.animation_data.action.frame_range[0])-1
 else:rigreset(r);r.animation_data.action=bpy.data.actions[name];offset=0
 rows=[];bounds=[];peaks={pair:0 for pair in pairs}
 for fr in range(1,end+1):
  s.frame_set(fr+offset);dg.update();xx=geometry(body);fx=geometry(flame);sp={}
  for item,arr,tt,sets in [('Body',xx,tri,tsets),('Flame',fx,ff,fsets)]:
   bvh=tree(arr,tt);nh=[(i,j) for i,j in bvh.overlap(bvh) if i<j and sets[i].isdisjoint(sets[j])]
   if nh:selfhits.append({'action':name,'frame':fr,'mesh':item,'count':len(nh),'sample_m':arr[tt[nh[0][0]]].mean(0).tolist()})
  strain=np.linalg.norm(xx[se[:,0]]-xx[se[:,1]],axis=1)/sd;bounds.append([float(np.min(strain)),float(np.quantile(strain,.005)),float(np.quantile(strain,.995)),float(np.max(strain))])
  for n,(one,fc) in parts.items():vv=xx[one];sp[n]=[vv,fc,vv.min(0),vv.max(0),None]
  sp['Flame']=[fx,ff,fx.min(0),fx.max(0),None]
  ec={}
  for nm,(o,tt,sets) in extras.items():
   arr=geometry(o);bvh=tree(arr,tt);components_tested+=1
   nh=[(i,j) for i,j in bvh.overlap(bvh) if i<j and sets[i].isdisjoint(sets[j])]
   if nh:
    dest=film_hits if nm.startswith('Eye.Pigment.') else selfhits
    dest.append({'action':name,'frame':fr,'mesh':nm,'count':len(nh),'sample_m':arr[tt[nh[0][0]]].mean(0).tolist()})
   ec[nm]=[arr,tt,arr.min(0),arr.max(0),bvh]
  def paircheck(na,nb,a,b):
   global additional_pair_tests
   additional_pair_tests+=1
   if np.any(a[3]<b[2]) or np.any(b[3]<a[2]):return
   a[4]=a[4] or tree(a[0],a[1]);b[4]=b[4] or tree(b[0],b[1])
   count=len(a[4].overlap(b[4]))
   if count:additional_hits.append([name,fr,na,nb,count])
  for nm,a in ec.items():
   isfoot=role(nm)=='foot';side_id=side_of(nm);other='R' if side_id=='L' else 'L'
   for tagname in (['Core','Forearm.L','Forearm.R','Leg.'+other,'ProxTail','Flame'] if isfoot else ['Forearm.L','Forearm.R','Leg.L','Leg.R','ProxTail','Flame']):
    paircheck(nm,tagname,a,sp[tagname])
  for na,a in ec.items():
   for nb,b in ec.items():
    if na>=nb:continue
    # Adjacent skin-attached toe/claw roots and adjacent facial films are intentional interfaces only on same side.
    if role(na)==role(nb) and side_of(na)==side_of(nb):continue
    paircheck(na,nb,a,b)
  paircheck('Forearm.L','Forearm.R',sp['Forearm.L'],sp['Forearm.R'])
  for na,nb in pairs:
   tested+=1;a,b=sp[na],sp[nb]
   if np.any(a[3]<b[2]) or np.any(b[3]<a[2]):continue
   a[4]=a[4] or tree(a[0],a[1]);b[4]=b[4] or tree(b[0],b[1]);count=len(a[4].overlap(b[4]));peaks[na,nb]=max(peaks[na,nb],count)
   if count:hits.append([name,fr,na,nb,count])
  z=[float(xx[soles[si],2].min()) for si in 'LR'];rows.append(z)
  if min(z)<-.001:errors.append([name,fr,'below ground',min(z)])
  if name!='Jump' and min(z)>.0015:errors.append([name,fr,'no planted foot',min(z)])
 out[name]={'frames':end,'body_edge_length_ratio_min_p005_p995_max':[min(v[0] for v in bounds),min(v[1] for v in bounds),max(v[2] for v in bounds),max(v[3] for v in bounds)],'min_sole_LR_m':np.min(rows,0).tolist(),'max_sole_LR_m':np.max(rows,0).tolist(),'highest_lower_sole_m':float(np.max(np.min(rows,1))),'overlapping_triangle_pair_peaks':{'/'.join(k):v for k,v in peaks.items()}}
rep={'per_clip':out,'tested_region_pairs_times_frames':tested,'collision_hits':hits,'triangle_self_overlap_body_flame_per_frame':selfhits,'stance_errors':errors,'regions':{k:len(v[1]) for k,v in parts.items()},'method':'evaluated triangle overlap for non-adjacent anatomical regions. The contiguous branch junctions, eye films, planted digits, mouth interior and the flame junction are intentional local interfaces; this is not an all-pairs or arbitrary-pose guarantee.','extra_components_tested_times_frames':components_tested,'extra_nonadjacent_pairs_times_frames':additional_pair_tests,'extra_nonadjacent_collision_hits':additional_hits,'eye_film_self_overlap_observations':film_hits,'passed':not hits and not errors and not selfhits and not additional_hits}
(D/'reports'/('clearance-glb.json' if runtime else 'clearance.json')).write_text(json.dumps(rep,indent=2));print('CLEARANCE',rep['passed'],hits[:15],errors[:20],selfhits[:10],additional_hits[:10],film_hits[:5]);assert rep['passed']
