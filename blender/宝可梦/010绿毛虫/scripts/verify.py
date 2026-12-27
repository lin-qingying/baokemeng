"""Fresh Blender process: source probes -> delete scene -> GLB import and matching animation evaluations."""
import struct,json,sys,itertools,math
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
from common import *
from common import SPECS,rigreset as reset
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
def scene_mesh(r):return sorted([o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent==r],key=lambda x:x.name)
def cloud(parts):
 dg=bpy.context.evaluated_depsgraph_get();dg.update();pts={}
 for o in parts:
  ev=o.evaluated_get(dg);me=ev.to_mesh();arr=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',arr);arr=arr.reshape(-1,3);T=np.array(ev.matrix_world);pts[o.name.removeprefix('Readback.')]=(arr@T[:3,:3].T+T[:3,3]).astype('f');ev.to_mesh_clear()
 return pts
def bound(p):
 a=np.concatenate(list(p.values()));return [a.min(0).tolist(),a.max(0).tolist()]
def skin_check(oo,r):
 errors=[];maxinf=0;sm=0;blended=0;unused=[];unreferenced=[];vs=0
 for o in oo:
  if not any(m.type=='ARMATURE' and m.object==r for m in o.modifiers):errors.append(o.name+' skin')
  groups={g.index:g.name for g in o.vertex_groups};used=set()
  for v in o.data.vertices:
   w=[g for g in v.groups if g.weight>1e-7];sm=max(sm,abs(sum(g.weight for g in w)-1));maxinf=max(maxinf,len(w));vs+=1;blended+=len(w)>1
   for g in w:
    used.add(g.group)
    if groups[g.group] not in r.data.bones or not r.data.bones[groups[g.group]].use_deform:errors.append(o.name+':'+groups[g.group])
  unused+= [(o.name,groups[g]) for g in groups.keys()-used]
 return dict(meshes=len(oo),vertices=vs,max_influences=maxinf,max_weight_sum_error=sm,blended_vertices=blended,unused_mesh_vertex_groups=unused,errors=errors)
def profile(pts):
 return {k:[p.min(0),p.max(0)] for k,p in pts.items()}
def Hausdorff(a,b):
 # bidirectional nearest vertex over evaluated meshes; UV/material/normal splits may duplicate exported vertices.
 out=0.;sub=[]
 for n,ap in a.items():
  bp=b[n];k=KDTree(len(bp))
  for i,pt in enumerate(bp):k.insert(pt,i)
  k.balance();m=max(k.find(pt)[2] for pt in ap)
  l=KDTree(len(ap))
  for i,pt in enumerate(ap):l.insert(pt,i)
  l.balance();m=max(m,max(l.find(pt)[2] for pt in bp));out=max(out,m);sub.append((round(m,7),n))
 return out,sorted(sub,reverse=True)[:3]
def faceInfo(o):
 p=o.data.polygons;return {'vertices':len(o.data.vertices),'faces':len(p),'quads':sum(len(f.vertices)==4 for f in p),'tris_equiv':sum(len(f.vertices)-2 for f in p),'modifiers':[(m.type,m.levels if m.type=='SUBSURF' else None) for m in o.modifiers]}
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from itertools import combinations
import collections,struct
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];parts=scene_mesh(r);reset(r);s.frame_set(0);rest=cloud(parts)
defnames={b.name for b in r.data.bones if b.use_deform};parents={b.name:(b.parent.name if b.parent else None) for b in r.data.bones if b.use_deform}
out={'source_bounds':bound(rest),'source_skin':skin_check(parts,r),'source_topology':{o.name:faceInfo(o) for o in parts},'parent_map':parents,'source_rig':{'deform':len(defnames),'control':4,'mechanism':4,'helper':4,'total':len(r.data.bones)},'source_materials':sorted({m.name for o in parts for m in o.data.materials}),'checks':{}}
def ck(n,b):out['checks'][n]=bool(b)
def height(pts):
 lo,hi=bound(pts);v=np.vstack(list(pts.values()));sole=v[v[:,2]<v[:,2].min()+.000053];center=(sole.max(0)+sole.min(0))/2
 return np.allclose([lo[2],hi[2]],[0,.30],atol=2e-6),center.tolist(),list(np.array(hi)-lo)
a,c,d=height(rest);ck('source_exact_height',a);ck('source_sole_center',max(abs(i) for i in c[:2])<.0006)
out['contact_center_m']=c;out['dimensions_m']=d;out['native_identity']=np.array(r.matrix_world).tolist();ck('source_identity_metric',s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1 and np.allclose(r.matrix_world,np.eye(4)))
ck('native_skin',not out['source_skin']['errors'] and not out['source_skin']['unused_mesh_vertex_groups'] and out['source_skin']['max_weight_sum_error']<.0001 and out['source_skin']['max_influences']<=4)
# User-facing IK/FK sign and independent face on real pose, not only property inspection.
ikcheck={}
for side in 'LR':
 for idx in (1,2):
  sf=f'{idx}.{side}';p=r.pose.bones['IK.'+sf];foot=r.pose.bones['Foot.'+sf];vals=[]
  for mode in (0,1):
   reset(r);r['ik_fk']=float(mode);r.update_tag();bpy.context.view_layer.update();q=foot.tail.copy();p.location=p.bone.matrix_local.to_3x3().inverted()@V((0,0,.007));bpy.context.view_layer.update();vals.append((foot.tail-q).length)
  reset(r);r['ik_fk']=0.;r.update_tag();bpy.context.view_layer.update();q=foot.tail.copy();from motion import rot;rot(foot,(1,0,0),20);bpy.context.view_layer.update();vals.append((foot.tail-q).length)
  ikcheck[sf]=vals;ck('IK_FK_'+sf,vals[0]<1e-6 and vals[1]>.004 and vals[2]>.003)
out['ik_fk_FK_ignores_handle_IK_motion_FK_rotation_m']=ikcheck
eye={}
for sd,other in [('L','R'),('R','L')]:
 reset(r);r['blink_'+sd]=1.;r.update_tag();bpy.context.view_layer.update();p=cloud(parts);key='Eye.Iris.'+sd;o='Eye.Iris.'+other
 eye[sd]={'open_z_span':float(np.ptp(rest[key][:,2])),'closed_z_span':float(np.ptp(p[key][:,2])),'opposite_max_change':float(np.max(np.abs(p[o]-rest[o])))}
 ck('blink_'+sd,eye[sd]['closed_z_span']<.11*eye[sd]['open_z_span'] and eye[sd]['opposite_max_change']<1e-7)
out['independent_eyes']=eye
reset(r);s.frame_set(0)
def topology(pp,p):
 # Shared-skin GLB splits UV/material seams; adjacency must weld coincident points before testing.
 g={};dg=bpy.context.evaluated_depsgraph_get()
 for o in pp:
  ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();name=o.name;tt=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',tt);ev.to_mesh_clear()
  pts=p[name];uniq,rev=np.unique(np.round(pts,7),axis=0,return_inverse=True);tt=tt.reshape(-1,3);tri=rev[tt];sets=[set(x) for x in tri];edges=collections.Counter(tuple(sorted(e)) for x in tri for e in [(x[0],x[1]),(x[1],x[2]),(x[2],x[0])] if e[0]!=e[1])
  g[name]=(tt,sets,sum(n!=2 for n in edges.values()))
 return g
def prepare(p):
 # Compare all disjoint solids; exclude intended attachments and adjacent skin intersections explicitly.
 feet=[n for n in p if n.startswith('Foot.')];pairs=list(combinations(feet,2));tail='Tail.Club';fork='Osmeterium.Y fork'
 pairs+= [(a,b) for a in feet for b in [tail,fork,'Face.Spinneret']]+[(tail,'Head.Crown'),(tail,'Face.Spinneret'),(tail,fork),(fork,'Face.Spinneret')]+[(fork,'Eye.GoldRim.'+x) for x in 'LR']
 return feet,pairs
def audit(p,geo,stats):
 feet,pairs=prepare(p);bounds={n:(v.min(0),v.max(0)) for n,v in p.items()};trees={}
 def tree(n):
  if n not in trees:trees[n]=BVHTree.FromPolygons(p[n],geo[n][0],all_triangles=True)
  return trees[n]
 for n,m in pairs:
  a,b=bounds[n],bounds[m]
  if (a[1]<b[0]).any() or (b[1]<a[0]).any():continue
  if tree(n).overlap(tree(m)):stats['unexpected_pairs'][n+'|'+m]+=1
 for n in feet:
  if not tree(n).overlap(tree('Body.Mantle')):stats['lost_pad_insertions'][n]+=1
  # At least 20% of pad vertices demonstrably exposed (nearest oriented mantle triangle).
  samples=p[n][::9];fraction=np.mean([1. if (V(v)-hit).dot(no)>.0003 else 0. for v in samples for hit,no,_,_ in [tree('Body.Mantle').find_nearest(v)]])
  stats['min_exposed_pad_fraction']=min(stats['min_exposed_pad_fraction'],fraction)
 for n in ('Body.Mantle','Face.Spinneret','Osmeterium.Y fork',*feet):
  neighbors=geo[n][1];hit=tree(n).overlap(tree(n));ct=sum(a<b and neighbors[a].isdisjoint(neighbors[b]) for a,b in hit)
  if ct:stats['self_overlap'][n]+=1
def stats():return {'unexpected_pairs':collections.Counter(),'lost_pad_insertions':collections.Counter(),'self_overlap':collections.Counter(),'min_exposed_pad_fraction':1.,'ground':{},'frames':0}
def stage(r,pp,p0,geo,tracks=None,source=None,mapping=None):
 ss=bpy.context.scene;rec={};st=stats();diff={};peaks={};sdata={}
 for nm,end in SPECS.items():
  if tracks:
   for x in tracks:
    track=next(t for t in x.animation_data.nla_tracks if t.name==nm);x.animation_data.action=track.strips[0].action
   off=round(r.animation_data.action.frame_range[0])-1
  else:reset(r);r.animation_data.action=bpy.data.actions[nm];off=0
  depths=[];peak=0.;err=0.;rec[nm]=[]
  for fr in range(1,end+1):
   ss.frame_set(fr+off);cloudp=cloud(pp);audit(cloudp,geo,st);st['frames']+=1;depths.append(float(min(v[:,2].min() for v in cloudp.values())));peak=max(peak,max(float(np.linalg.norm(v-p0[n],axis=1).max()) for n,v in cloudp.items()))
   if source:
    err=max(err,max(float(np.linalg.norm(v-source[nm][fr-1][n][mapping[n]],axis=1).max()) for n,v in cloudp.items()))
   else:rec[nm].append(cloudp)
  peaks[nm]=peak;diff[nm]=err;st['ground'][nm]=[min(depths),max(depths)]
 st['peak_displacement_m']=peaks
 return rec,st,diff
geo=topology(parts,rest);out['nonmanifold_edges']={n:v[2] for n,v in geo.items()};ck('all_closed_editable_solids',not any(out['nonmanifold_edges'].values()))
src,out['native_motion'],_=stage(r,parts,rest,geo)
glb=D/'exports/caterpie.glb';raw=glb.read_bytes();sz=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+sz]);joints={g['nodes'][j]['name'] for j in g['skins'][0]['joints']};im=g['images'];ga={a['name']:len(a['channels']) for a in g['animations']}
out['GLB']={'bytes':len(raw),'triangle_count':sum(g['accessors'][pr['indices']]['count']//3 for m in g['meshes'] for pr in m['primitives']),'meshes':len(g['meshes']),'materials':sorted(m['name'] for m in g['materials']),'animation_channels':ga,'joints':len(joints),'embedded_images':im}
ck('GLB_deform_only',joints==defnames and len(g['skins'])==1);ck('GLB_six_actions',set(ga)==set(SPECS));ck('GLB_no_studio',not g.get('cameras') and not g.get('extensions',{}).get('KHR_lights_punctual') and all(n.get('name') in defnames|set(rest)|{'Creature.Rig'} for n in g['nodes']));ck('images_embedded',all('bufferView'in i and not i.get('uri') for i in im) and len(im)>=2);ck('GLB_materials',out['GLB']['materials']==out['source_materials'])
def node_xyz(nm):
 from mathutils import Quaternion
 ix=next(i for i,n in enumerate(g['nodes']) if n.get('name')==nm);par={c:i for i,n in enumerate(g['nodes']) for c in n.get('children',[])}
 def world(i):
  n=g['nodes'][i];q=n.get('rotation',[0,0,0,1]);m=Matrix.LocRotScale(V(n.get('translation',[0,0,0])),Quaternion((q[3],*q[:3])),V(n.get('scale',[1,1,1])))
  if 'matrix' in n:m=Matrix(np.array(n['matrix']).reshape(4,4).T.tolist())
  return world(par[i])@m if i in par else m
 return list(world(ix).translation)
out['GLB']['landmarks_yup_zfront']={n:node_xyz(n) for n in ['Mouth','Root','Tail.Club','Fork.Base']};ck('GLB_forward_up',node_xyz('Mouth')[2]>node_xyz('Tail.Club')[2] and node_xyz('Fork.Base')[1]>.20 and np.allclose(node_xyz('Root'),0,atol=1e-7))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb));s=bpy.context.scene;s.render.fps=24;r=next(o for o in s.objects if o.type=='ARMATURE');pp=scene_mesh(r)
for o in pp:
 if o.name not in rest and o.name.rsplit('.',1)[0] in rest:
  target=o.name.rsplit('.',1)[0];old=bpy.data.objects.get(target)
  if old and old!=o:old.name='SplitEmpty.'+target
  o.name=target
tracks=[x for x in [r]+[o.data.shape_keys for o in pp if o.data.shape_keys] if x.animation_data]
for x in tracks:
 x.animation_data.action=None
 for t in x.animation_data.nla_tracks:t.mute=True
for pb in r.pose.bones:pb.matrix_basis=Matrix.Identity(4)
for o in pp:
 if o.data.shape_keys:
  for k in o.data.shape_keys.key_blocks:k.value=0.
s.frame_set(0);imp=cloud(pp);skin=skin_check(pp,r);skin.pop('unused_mesh_vertex_groups');out['reimport']={'bounds':bound(imp),'skin':skin,'bones':len(r.data.bones),'morphs':len(tracks)-1,'root_object_matrix':np.array(r.matrix_world).tolist()};ck('readback_names',set(imp)==set(rest));ck('readback_skin',not skin['errors'] and skin['max_weight_sum_error']<.0001 and skin['max_influences']<=4);ck('readback_hierarchy',parents=={b.name:(b.parent.name if b.parent else None) for b in r.data.bones});ck('readback_eyes',len(tracks)==3);ck('readback_identity',np.allclose(r.matrix_world,np.eye(4),atol=1e-6));a,c,d=height(imp);ck('readback_exact_height',a);ck('readback_support',max(abs(i) for i in c[:2])<.0006)
mapping={n:cKDTree(v).query(imp[n])[1] for n,v in rest.items()};hd=max(max(cKDTree(v).query(imp[n])[0].max(),cKDTree(imp[n]).query(v)[0].max()) for n,v in rest.items());out['reimport']['neutral_correspondence_m']=hd;ck('static_shape',hd<.00001)
geo=topology(pp,imp);_,out['runtime_motion'],err=stage(r,pp,imp,geo,tracks,src,mapping);out['reimport']['all_frame_max_vertex_error_m']=err;ck('animated_shapes_and_skin_match',max(err.values())<.00008)
for k in ['native_motion','runtime_motion']:
 o=out[k];ck(k+'_clear',not any(o[q] for q in ['unexpected_pairs','self_overlap','lost_pad_insertions']) and o['min_exposed_pad_fraction']>.20);ck(k+'_motion_active',min(o['peak_displacement_m'].values())>.001);ck(k+'_ground',all(v[0]>-.00025 and (v[1]<.0007 if n!='Jump' else v[1]>.040) for n,v in o['ground'].items()))
out['passed']=all(out['checks'].values());(D/'reports/verification.json').write_text(json.dumps(out,indent=2,ensure_ascii=False));print('RESULT',out['passed'],{k:v for k,v in out['checks'].items() if not v},out['native_motion'],err,flush=True)
if not out['passed']:raise RuntimeError('Gate failed; consult reports/verification.json')
