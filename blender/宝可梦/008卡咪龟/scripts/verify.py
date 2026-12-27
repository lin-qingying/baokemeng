"""Fresh Blender process: source probes -> delete scene -> GLB import and matching animation evaluations."""
import struct,json,sys,itertools,math
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
from geometry import *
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
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];parts=scene_mesh(r);reset(r);s.frame_set(0)
target=cloud(parts);srcbound=bound(target);defnames=[b.name for b in r.data.bones if b.use_deform];parents={b.name:b.parent.name if b.parent else None for b in r.data.bones if b.use_deform}
face={o.name:faceInfo(o) for o in parts};report=dict(blender=bpy.app.version_string,source_bounds_m=srcbound,source_topology_by_mesh=face,source_skin=skin_check(parts,r),source_bones=len(r.data.bones),deform_bones=defnames,parent_map=parents,ik_handle_count=4,target_mechanisms=4,pole_helpers=4,blink_targets=2,source_materials=sorted({m.name for o in parts for m in o.data.materials}),source_images=sorted({n.image.name for o in parts for m in o.data.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE'}),root_location=list(r.location),root_rotation=list(r.rotation_euler),root_scale=list(r.scale))
checks={}
def verify(flag,yes):checks[flag]=bool(yes)
verify('metric',s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1)
verify('identity_root',np.allclose(np.array(r.matrix_world),np.eye(4)))
verify('source_height_ground',abs(srcbound[1][2]-1.)<1e-5 and abs(srcbound[0][2])<1e-5)
def skin_ok(k,source=True):return not k['errors'] and (not source or not k['unused_mesh_vertex_groups']) and k['max_influences']<=4 and k['max_weight_sum_error']<1e-4
verify('source_skin',skin_ok(report['source_skin']))
# Compare leg rest & explicit IK/FK behavior in every chain: move controller with IK on and off.
probe={}
for li,sd in itertools.product(['Arm','Leg'],'LR'):
 n=li+'.'+sd;b=r.pose.bones['IK.'+n];foot=r.pose.bones['End.'+n];vals=[]
 for ik in (1.,0.):
  reset(r);r['ik_fk']=ik;r.update_tag();bpy.context.view_layer.update();q=foot.head.copy();wanted=Vector((0,0,.010)) if li=='Arm' else Vector((0,0,.010));b.location=b.bone.matrix_local.to_3x3().inverted()@wanted;bpy.context.view_layer.update();d=(foot.head-q);vals.append([float(d.length),float((d-wanted).length)])
 reset(r);r['ik_fk']=0.;r.update_tag();bpy.context.view_layer.update();q=foot.head.copy();from motion import rot;rot(r,'Upper.'+n,x=12);bpy.context.view_layer.update();fk=(foot.head-q).length
 probe[n]={'IK_delta_target_error_m':vals[0],'FK_ignores_IK_delta_m':vals[1][0],'FK_upper_rotation_moves_ankle_m':fk};verify('IK_FK_'+n,abs(vals[0][0]-.010)<.001 and vals[0][1]<.001 and vals[1][0]<.0001 and fk>.005)
report['source_ik_fk']=probe;reset(r);s.frame_set(0)
# Quantify single-eye blink and each eye independently (plus jaw/ear/leaf motion via clips).
blinkcheck={}
for sd in 'LR':
 r['blink_'+sd]=1.;r.update_tag();bpy.context.view_layer.update();cl=cloud([x for x in parts if x.name.startswith('Eye.Pigment')]);a=cl['Eye.Pigment.'+sd];b=cl['Eye.Pigment.'+('R' if sd=='L' else 'L')];rest=target['Eye.Pigment.'+sd];blinkcheck[sd]=[float(np.ptp(rest[:,2])),float(np.ptp(a[:,2])),float(np.max(np.abs(b-target['Eye.Pigment.'+('R' if sd=='L' else 'L')])))]
 verify('independent_blink_'+sd,blinkcheck[sd][1]<.35*blinkcheck[sd][0] and blinkcheck[sd][2]<1e-5);r['blink_'+sd]=0.;r.update_tag()
# Independent eyes and local jaw / tail / flame controls, tested on evaluated geometry.
from motion import loc,rot
ind={}
for side in 'LR':
 reset(r);q='Eye.Pigment.'+side;other='Eye.Pigment.'+('R' if side=='L' else 'L');loc(r,'Eye.'+side,(0,-.001,0));bpy.context.view_layer.update();cc=cloud([o for o in parts if o.name in (q,other)]);dd=float(np.linalg.norm(cc[q]-target[q],axis=1).max());od=float(np.abs(cc[other]-target[other]).max());ind['Eye.'+side]=[dd,od];verify('independent_eye_motion_'+side,dd>.0009 and od<1e-6)
for bn,sign,x,threshold in [('Jaw',1,5,.006),('Tail.03',1,8,.006)]:
 reset(r);rot(r,bn,x=x);bpy.context.view_layer.update();q='Head · sculpted mouth pocket' if bn=='Jaw' else 'Tail · twin cloud plume';cc=cloud([o for o in parts if o.name==q]);dd=float(np.linalg.norm(cc[q]-target[q],axis=1).max());ind[bn]=dd;verify('dedicated_control_'+bn,dd>threshold)
reset(r);report['independent_controls_m']=ind
report['source_blink_height_open_closed_other_delta_m']=blinkcheck
source_frames={};bonesets={};source_profiles={};frames={n:[i/2 for i in range(2,2*end+1)] for n,end in SPECS.items()}
for nm,fs in frames.items():
 reset(r);r.animation_data.action=bpy.data.actions[nm]
 for fr in fs:
  s.frame_set(int(fr),subframe=fr-int(fr));p=cloud(parts);source_frames[nm,fr]=p;source_profiles[nm,fr]=bound(p)
  bonesets[nm,fr]={pb.name:list(pb.head) for pb in r.pose.bones if pb.bone.use_deform}
reset(r);s.frame_set(0);matcount=len(report['source_materials']);glb=D/'exports'/'wartortle.glb';bs=glb.read_bytes();sz=struct.unpack_from('<I',bs,12)[0];g=json.loads(bs[20:20+sz]);joints=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']];report['GLB']={'bytes':len(bs),'triangles':sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']),'meshes':len(g['meshes']),'materials':len(g['materials']),'joints':joints,'images':[{k:v for k,v in im.items() if k in ('name','mimeType','bufferView','uri')} for im in g['images']],'animations':{a['name']:len(a['channels']) for a in g['animations']}}
verify('glb_deform_only',len(g['skins'])==1 and set(joints)==set(defnames) and not set(x for x in joints if x.startswith(('IK.','Target.','Pole.'))));verify('no_studio_or_control_nodes',not any('Studio' in n.get('name','') or n.get('name','').startswith(('Inspection','Key','Soft fill','Rim','IK.','Target.','Pole.')) for n in g['nodes']) and not g.get('cameras') and not g.get('extensions',{}).get('KHR_lights_punctual'));verify('embedded_maps',len(g['images'])==len(report['source_images']) and all('bufferView' in im and not im.get('uri') for im in g['images']));verify('six_clips',set(report['GLB']['animations'])==set(SPECS))
mm={m['name']:m for m in g['materials']};verify('eye_alpha_shell_tail_maps',mm['eye'].get('alphaMode') in ['BLEND','MASK'] and all('baseColorTexture' in mm[n]['pbrMetallicRoughness'] for n in ['eye','plastron','carapace','tail']))
# The Blender importer creates *every* shared-skin joint as an empty vertex group on each mesh;
# inspect actual runtime JOINTS/WEIGHTS accessors rather than mistaking those empty editor groups for skin assignments.
binview=memoryview(bs)[20+sz+8:];types={5121:np.uint8,5123:"<u2",5125:"<u4",5126:"<f4"}
def accessor(i):
 a=g['accessors'][i];bv=g['bufferViews'][a['bufferView']];dd=np.dtype(types[a['componentType']]);dim={'VEC4':4,'SCALAR':1,'VEC3':3}[a['type']];off=bv.get('byteOffset',0)+a.get('byteOffset',0);stride=bv.get('byteStride',dd.itemsize*dim)
 out=np.ndarray((a['count'],dim),dtype=dd,buffer=binview,offset=off,strides=(stride,dd.itemsize))
 if a.get('normalized',False) and dd.kind=='u':out=out.astype('f')/np.iinfo(dd).max
 return out
durations={}
for anim in g['animations']:
 alltimes=np.concatenate([accessor(sp['input']).ravel() for sp in anim['samplers']]);duration=float(alltimes.max()-alltimes.min());durations[anim['name']]=duration
 verify('duration_'+anim['name'],abs(duration-(SPECS[anim['name']]-1)/24.)<2e-5)
report['GLB']['clip_durations_sec']=durations
report['sampling']={'authoring_fps':24,'runtime_bake_fps':48,'source_integer_and_half_frames':len([f for n,fs in frames.items() for f in fs])}
bad=0;rowcount=0;maxErr=0;used=set()
for m in g['meshes']:
 for pr in m['primitives']:
  j=accessor(pr['attributes']['JOINTS_0']);w=accessor(pr['attributes']['WEIGHTS_0']);rowcount+=len(w);maxErr=max(maxErr,float(np.max(abs(w.sum(1)-1))));bad+=int(np.count_nonzero(j[w>0]>=len(joints)));used.update(int(x) for x in j[w>0]);assert np.all(w>=0)
report['GLB']['weights']={'rows':rowcount,'out_of_range_indices':bad,'max_sum_error':maxErr,'joint_names_actually_weighted':sorted(joints[i] for i in used)};verify('GLB_raw_skin_indices_and_norms',bad==0 and maxErr<1e-4)
# Direct glTF reference coordinates: first root child matrices built from TRS in Y-up space.
def node_xyz(name):
 from mathutils import Quaternion
 ix=next(i for i,n in enumerate(g['nodes']) if n.get('name')==name);pa={c:k for k,n in enumerate(g['nodes']) for c in n.get('children',[])}
 def world(i):
  n=g['nodes'][i];q=n.get('rotation',[0,0,0,1]);m=Matrix.LocRotScale(V(n.get('translation',[0,0,0])),Quaternion((q[3],*q[:3])),V(n.get('scale',[1,1,1])))
  if 'matrix'in n:m=Matrix(np.array(n['matrix']).reshape(4,4).T.tolist())
  return world(pa[i])@m if i in pa else m
 return list(world(ix).translation)
gfront=node_xyz('Head');grear=node_xyz('Hips');gup=node_xyz('Eye.L');groot=node_xyz('Root');report['GLB']['Yup_+Z_forward_landmarks']={'Head':gfront,'Hips':grear,'Eye.L':gup,'Root':groot};verify('glTF_forward_up',gfront[2]>grear[2]+.02 and gup[1]>groot[1]+.4)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=48;bpy.ops.import_scene.gltf(filepath=str(glb));s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE');pp=scene_mesh(r)
# Blender importer creates hidden internal eye empties then suffixes the mesh object (mesh datablock keeps glTF name).
for o in pp:
 if o.name.endswith(' · cage') and o.name.removesuffix(' · cage') in target:o.name='Readback.'+o.name.removesuffix(' · cage')
 if o.name not in target and o.name.rsplit('.',1)[0] in target:o.name='Readback.'+o.name.rsplit('.',1)[0]
def tracks():
 return [x for x in [r]+[o.data.shape_keys for o in pp if o.data.shape_keys] if x.animation_data]
ids=tracks()
def neutral():
 for x in ids:
  x.animation_data.action=None
  for t in x.animation_data.nla_tracks:t.mute=True
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 for o in pp:
  if o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks:k.value=0
 bpy.context.view_layer.update()
neutral();s.frame_set(0);ip=cloud(pp);ib=bound(ip)
report['import']={'bounds':ib,'armature':r.name,'bones':len(r.data.bones),'shape_targets':sum(len(o.data.shape_keys.key_blocks)-1 for o in pp if o.data.shape_keys),'skin':skin_check(pp,r),'nla':{x.name:[(t.name,[(st.action.name,st.frame_start,st.frame_end) for st in t.strips]) for t in x.animation_data.nla_tracks] for x in ids}}
verify('import_morph',report['import']['shape_targets']==2);verify('import_height_ground',abs(ib[0][2])<1e-5 and abs(ib[1][2]-1.)<1e-5);verify('import_skin',skin_ok(report['import']['skin'],False));verify('hierarchy',parents=={b.name:b.parent.name if b.parent else None for b in r.data.bones});verify('mesh_names_preserved',set(ip)==set(target));verify('import_materials',len({m.name for o in pp for m in o.data.materials})==matcount)
# Validate the sole-contact rectangle's centre and positive-up/negative-Y face in the reimport.
cc=np.vstack([ip['Foot.Leg.L'],ip['Foot.Leg.R']]);fz=cc[:,2].min();contact=cc[cc[:,2]<fz+.0005];cent=(contact.max(0)+contact.min(0))*.5
report['import']['sole_contact_xy_center_m']=cent[:2].tolist();verify('sole_origin',max(abs(cent[:2]))<.0015)
verify('import_forward',r.pose.bones['Head'].head.y<r.pose.bones['Hips'].head.y-.02)
# Empty editor groups are created by the importer because a *single shared* skin is used.
from collections import Counter
us=report['import']['skin'].pop('unused_mesh_vertex_groups');report['import']['skin']['shared_skin_importer_empty_groups_per_mesh']=dict(Counter(k for k,_ in us))
hd,nms=Hausdorff(target,ip);report['import']['neutral_bidirectional_surface_max_m']=hd;report['import']['neutral_largest']=nms;verify('neutral_geometry_matches',hd<.0002)
results={};mapping={}
for n,ar in target.items():
 kd=KDTree(len(ar))
 for k,v in enumerate(ar):kd.insert(v,k)
 kd.balance();mapping[n]=np.array([kd.find(v)[1] for v in ip[n]])
def correspondence(old,cur):
 row={n:float(np.linalg.norm(cur[n]-old[n][mapping[n]],axis=1).max()) for n in cur}
 return max(row.values()), sorted([(v,n) for n,v in row.items()],reverse=True)[:3]

for nm,fs in frames.items():
 neutral()
 for x in ids:
  tr=next(t for t in x.animation_data.nla_tracks if t.name==nm);st=tr.strips[0];x.animation_data.action=st.action
 # imported clips may start at frame 0 or at frame 1; use true imported action frame range to align source.
 offs=r.animation_data.action.frame_range[0]
 for fr in fs:
  s.frame_set(int(round(2*(fr-1)+offs)));got=cloud(pp);key=(nm,fr);delta,top=correspondence(source_frames[key],got);moves=max(np.abs(np.array(bound(got))-np.array(bound(ip))).flat)
  results[nm+':'+str(fr)]={'import_frame':int(round(2*(fr-1)+offs)),'max_rest_correspondence_error_m':delta,'largest_objects':top,'bounds_m':bound(got),'extent_change_m':float(moves)}
  verify('anim_geometry_'+nm+str(fr),delta<.00025)
verify('hard_runtime_object_allowlist',all(n.get('name') in set(defnames)|set(target)|{'Creature.Rig'} for n in g['nodes']))
verify('import_rig_identity',np.allclose(np.array(r.matrix_world),np.eye(4),atol=1e-6))
verify('materials_exact_names',set(m.name for o in pp for m in o.data.materials)==set(report['source_materials']))
report['animation_reimport_comparison']=results;report['checks']=checks;report['passed']=all(checks.values())
(D/'reports'/'verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('CHECKS',report['passed'],{k:v for k,v in checks.items() if not v},'height',ib,'highest motion error',max(v['max_rest_correspondence_error_m'] for v in results.values()),flush=True)
if not report['passed']:raise RuntimeError('Source / roundtrip gate failed; inspect verification.json')
