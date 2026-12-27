"""Inspect a fresh .blend, then actually import the shipped GLB. Every integer animation frame is
compared by rest-point correspondence and checked for unintended surface intersections."""
import sys,struct,json,collections,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig']
def meshes(r):
 return {o.name:o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent==r}
def cloud(pp):
 return {n:points(o) for n,o in pp.items()}
def bounds(cl):
 a=np.vstack(list(cl.values()));return np.stack((a.min(0),a.max(0))).tolist()
def evaltri(pp):
 out={}
 for n,o in pp.items():
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();out[n]=np.array([list(t.vertices) for t in m.loop_triangles]);e.to_mesh_clear()
 return out
def skin(pp,r):
 used=set();maxi=0;mx=0.;invalid=0;skinned=True;blended=0
 for o in pp.values():
  skinned &= any(m.type=='ARMATURE' and m.object==r for m in o.modifiers)
  vg={v.index:v.name for v in o.vertex_groups}
  for v in o.data.vertices:
   active=[g for g in v.groups if g.weight>1e-7];maxi=max(maxi,len(active));blended+=len(active)>1;mx=max(mx,abs(1-sum(g.weight for g in active)))
   for g in active:
    nm=vg[g.group];used.add(nm);invalid+=nm not in r.data.bones or not r.data.bones[nm].use_deform
 return {'max_influences':maxi,'max_sum_error':mx,'actually_weighted':sorted(used),'bad_joints':invalid,'armature_modifiers':bool(skinned),'blended_vertices':blended}
def shapes(r,pp):return [x for x in [r]+[o.data.shape_keys for o in pp.values() if o.data.shape_keys] if x.animation_data]
_cached={}
def unexpected_self_pairs(n,vs,ts,tree):
 # glTF may split UV/material seam vertices; weld position keys for adjacency only (not geometry).
 import builtins;code=(n,builtins.id(ts));adj=_cached.get(code)
 if adj is None:
  _,indices=np.unique(np.rint(vs*1e6).astype(np.int64),axis=0,return_inverse=True)
  faces=[set(indices[f]) for f in ts];adj=faces;_cached[code]=adj
 return sum(1 for i,j in tree.overlap(tree) if i<j and adj[i].isdisjoint(adj[j]))
def surface_info(cl,tri):
 bvh={n:BVHTree.FromPolygons(a.tolist(),tri[n].tolist(),all_triangles=True) for n,a in cl.items()};sn=next(n for n in cl if n.startswith('Shell'));sb=bvh[sn]
 hit=0;mins=[];maxs=[];minarea=1e3
 for n,a in cl.items():
  f=tri[n];ar=np.linalg.norm(np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]),axis=1)*.5;minarea=min(minarea,float(ar.min()))
  if n==sn:continue
  hit+=len(sb.overlap(bvh[n]))
  # The meshed eye is a fitted patch: sample every source/imported patch vertex plus the
  # centroid of every triangle (its non-trivial inner surface is not guessed from bound boxes).
  allp=np.vstack([a,a[f].mean(axis=1)]);ds=[sb.find_nearest(p)[3] for p in allp];mins.append(min(ds));maxs.append(max(ds))
 hit+=len(bvh['Eye.Pigment.L'].overlap(bvh['Eye.Pigment.R']))
 return [int(hit),float(min(mins)),float(max(maxs)),minarea,sum(unexpected_self_pairs(n,cl[n],tri[n],bvh[n]) for n in cl)]
pp=meshes(r);rigreset(r);s.frame_set(0);neutral=cloud(pp);st=evaltri(pp);bo=bounds(neutral);dn={b.name:(b.parent.name if b.parent else None) for b in r.data.bones if b.use_deform};co=[b.name for b in r.data.bones if not b.use_deform];sd=skin(pp,r);sn=next(n for n in pp if n.startswith('Shell'))
gc=neutral[sn];contact=gc[gc[:,2]<gc[:,2].min()+.000004];cc=((contact.max(0)+contact.min(0))/2).tolist()
report={'official_height_m':.7,'source_bounds_m':bo,'contact_center_m':cc,'source_metric':[s.unit_settings.system,s.unit_settings.scale_length],'source_root_matrix':np.asarray(r.matrix_world).tolist(),'source_topology':{n:{'vertices':len(o.data.vertices),'polygons':len(o.data.polygons),'quads':sum(len(p.vertices)==4 for p in o.data.polygons),'tris_equivalent':sum(len(p.vertices)-2 for p in o.data.polygons),'modifiers':[m.type for m in o.modifiers]} for n,o in pp.items()},'source_skin':sd,'deform_parent_map':dn,'control_bones':co,'mechanism_bones':0,'helper_bones':0,'shape_keys':[k.name for o in pp.values() if o.data.shape_keys for k in list(o.data.shape_keys.key_blocks)[1:]],'source_mats':sorted({m.name for o in pp.values() for m in o.data.materials}),'source_bound_images':sorted({node.image.name for o in pp.values() for m in o.data.materials for node in m.node_tree.nodes if node.type=='TEX_IMAGE'})}
# Skin & edit-mode topology. Continuous shell is a closed connected manifold; eye patches intentionally open at their underlying contact surface.
e=collections.Counter(tuple(sorted(x.edge_keys[i])) for x in pp[sn].data.polygons for i in range(len(x.edge_keys)));report['shell_open_or_multi_face_edges']=sum(v!=2 for v in e.values())
checks={}
def check(k,v):checks[k]=bool(v)
check('source_height_and_contact',abs(bo[1][2]-.7)<1e-5 and abs(bo[0][2])<1e-5 and np.max(abs(np.array(cc)[:2]))<.00005);check('source_metric',report['source_metric']==['METRIC',1.]);check('source_unit_rig',np.allclose(np.array(r.matrix_world),np.eye(4)));check('continuous_closed_shell',report['shell_open_or_multi_face_edges']==0)
def skinok(d):return d['max_influences']<=4 and d['max_sum_error']<1e-4 and set(d['actually_weighted'])==set(dn) and not d['bad_joints'] and d['armature_modifiers']
check('source_skin',skinok(sd))
report['blink_independence']={}
for side in 'LR':
 rigreset(r);r['blink_'+side]=1.;r.update_tag();bpy.context.view_layer.update();c=cloud(pp);n='Eye.Pigment.'+side;k='Eye.Pigment.'+('R' if side=='L' else 'L')
 # Column 16 has the longest aperture: measure sclera's centre chord, not the height of the surrounding lid.
 openW=float((neutral[n][16*7+3]-neutral[n][16*7+1])[2]);closeW=float((c[n][16*7+3]-c[n][16*7+1])[2]);delta=float(np.max(abs(c[k]-neutral[k])))
 snap=surface_info(c,st);check('full_close_no_intersections_'+side,snap[0]==snap[4]==0);report['blink_independence'][side]=[openW,closeW,delta];check('independent_blink_'+side,openW>.033 and closeW<.001 and delta<1e-6)
rigreset(r);pr=r.pose.bones['Target.Rock'];pr.rotation_mode='XYZ';pr.rotation_euler.x=.09;bpy.context.view_layer.update();moved=float(np.max(np.linalg.norm(cloud(pp)[sn]-neutral[sn],axis=1)));report['rock_control_delta_m']=moved;check('control_function',moved>.03)
source={};source_geo={};clip_delta={}
for name,length in SPECS.items():
 rigreset(r);r.animation_data.action=bpy.data.actions[name]
 maxmove=0.;q=[]
 for f in range(1,length+1):
  s.frame_set(f);c=cloud(pp);source[name,f]=c;q.append(surface_info(c,st));maxmove=max(maxmove,max(float(np.linalg.norm(a-neutral[n],axis=1).max()) for n,a in c.items()))
 source_geo[name]=q;clip_delta[name]=maxmove
report['source_clip_max_displacement_m']=clip_delta;check('six_nonempty_source_anims',all(v>.004 for v in clip_delta.values()));rigreset(r);s.frame_set(0)
srcPath=D/'exports'/'metapod.glb';data=srcPath.read_bytes();sz=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+sz]);vl=memoryview(data)[20+sz+8:]
nodes=g['nodes'];jn=[nodes[i]['name'] for i in g['skins'][0]['joints']];names={n['name'] for n in nodes};an={a['name']:len(a['channels']) for a in g['animations']}
def A(i):
 a=g['accessors'][i];b=g['bufferViews'][a['bufferView']];dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);d={'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']];stride=b.get('byteStride',dt.itemsize*d);v=np.ndarray((a['count'],d),dtype=dt,buffer=vl,offset=b.get('byteOffset',0)+a.get('byteOffset',0),strides=(stride,dt.itemsize));return v.astype('f')/np.iinfo(dt).max if a.get('normalized') and dt.kind=='u' else v
maxSum=0;bad=0;used=set();triGL=0
for m in g['meshes']:
 for v in m['primitives']:
  w=A(v['attributes']['WEIGHTS_0']);j=A(v['attributes']['JOINTS_0']);maxSum=max(maxSum,float(np.max(abs(w.sum(1)-1))));bad+=int((j[w>0]>=len(jn)).sum());used|=set(j[w>0].tolist());triGL+=g['accessors'][v['indices']]['count']//3
coords={m['name']:np.vstack([A(p['attributes']['POSITION']) for p in m['primitives']]) for m in g['meshes']}
sg=coords[sn];top=sg[sg[:,1]>sg[:,1].max()-.06,2].mean();tip=sg[sg[:,2]<sg[:,2].min()+.014,2].mean()
report['glb']={'file':'exports/metapod.glb','bytes':len(data),'triangles':triGL,'mesh_count':len(g['meshes']),'joints':jn,'animations':an,'images':g['images'],'forward_crownZ_rearTipZ':[float(top),float(tip)],'Y_range':[float(sg[:,1].min()),float(sg[:,1].max())],'skin_sums_max_error':maxSum}
check('raw_glb_skin',len(g['skins'])==1 and set(jn)==set(dn) and bad==0 and set(jn[j] for j in used)==set(dn) and maxSum<1e-4);check('raw_glb_allowlist',names==set(dn)|set(pp)|{'Creature.Rig'} and not g.get('cameras') and not g.get('extensions',{}).get('KHR_lights_punctual'));check('raw_axes',top>tip+.25 and abs(sg[:,1].max()-.7)<.00001 and abs(sg[:,1].min())<.00001);check('six_exported_clips',set(an)==set(SPECS));check('runtime_images_embedded',len(g['images'])==2 and all('bufferView' in i and 'uri' not in i for i in g['images']));check('morph_animation_channels',all(any(c['target']['path']=='weights' for c in a['channels']) for a in g['animations']))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(srcPath));s=bpy.context.scene;s.render.fps=24;r=next(o for o in s.objects if o.type=='ARMATURE');ip=meshes(r)
# Blender may suffix morph mesh object names when instantiating its internal holder.
ip={next((nm for nm in neutral if k==nm or k.startswith(nm+'.')),k):v for k,v in ip.items()}
ids=shapes(r,ip)
def clear():
 for id in ids:
  id.animation_data.action=None
  for t in id.animation_data.nla_tracks:t.mute=True
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 for ob in ip.values():
  if ob.data.shape_keys:
   for k in ob.data.shape_keys.key_blocks:k.value=0.
 bpy.context.view_layer.update()
clear();s.frame_set(0);cl=cloud(ip);it=evaltri(ip);ib=bounds(cl)
report['reimport']={'bounds_m':ib,'root_matrix':np.array(r.matrix_world).tolist(),'bones':{b.name:(b.parent.name if b.parent else None) for b in r.data.bones},'skin':skin(ip,r),'materials':sorted({m.name for o in ip.values() for m in o.data.materials}),'blink_keys':[k.name for o in ip.values() if o.data.shape_keys for k in list(o.data.shape_keys.key_blocks)[1:]],'tracks':{id.name:[t.name for t in id.animation_data.nla_tracks] for id in ids}}
check('reimport_height',abs(ib[0][2])<1e-5 and abs(ib[1][2]-.7)<1e-5);check('reimport_unit_rig',np.allclose(np.array(r.matrix_world),np.eye(4),atol=1e-6));check('reimport_shape_materials',report['reimport']['materials']==report['source_mats'] and set(report['reimport']['blink_keys'])==set(report['shape_keys']));check('reimport_source_joints',report['reimport']['bones']==dn);check('reimport_skin',skinok(report['reimport']['skin']))
check('reimport_direction',r.pose.bones['Shell.Crown'].tail.y<r.pose.bones['Abdomen.Tip'].tail.y-.3)
mapping={};maxrest=0.
for n,aa in neutral.items():
 aa=np.asarray(aa);bb=cl[n];tree=KDTree(len(aa));tt=KDTree(len(bb))
 for i,v in enumerate(aa):tree.insert(v,i)
 for i,v in enumerate(bb):tt.insert(v,i)
 tree.balance();tt.balance();pair=[tree.find(p) for p in bb];mapping[n]=np.array([v[1] for v in pair]);maxrest=max(maxrest,max(v[2] for v in pair),max(tt.find(v)[2] for v in aa))
report['import_independent_full_blink_m']={}
for sdtest in 'LR':
 clear();name_eye='Eye.Pigment.'+sdtest;other='Eye.Pigment.'+('R' if sdtest=='L' else 'L');k=ip[name_eye].data.shape_keys.key_blocks[1];k.value=1.;bpy.context.view_layer.update();cv=cloud(ip)
 moving=float(np.max(np.linalg.norm(cv[name_eye]-cl[name_eye],axis=1)));still=float(np.max(np.linalg.norm(cv[other]-cl[other],axis=1)));ss=surface_info(cv,it)
 report['import_independent_full_blink_m'][sdtest]=[moving,still];check('import_full_blink_independent_'+sdtest,moving>.04 and still<.00001 and ss[0]==ss[4]==0)
clear();report['neutral_bidirectional_error_m']=maxrest;check('rest_geometry_roundtrip',maxrest<.00002)
frameReports={}
for name,length in SPECS.items():
 clear()
 for id in ids:
  stp=next(t for t in id.animation_data.nla_tracks if t.name==name).strips[0];id.animation_data.action=stp.action
 offset=int(round(r.animation_data.action.frame_range[0]))-1;maxErr=0.;iz=0.;q=[]
 for f in range(1,length+1):
  s.frame_set(f+offset);v=cloud(ip);maxErr=max(maxErr,max(float(np.linalg.norm(v[n]-source[name,f][n][mapping[n]],axis=1).max()) for n in ip));q.append(surface_info(v,it));iz=min(iz,float(v[sn][:,2].min()))
 a=np.array(source_geo[name]);b=np.array(q);frameReports[name]={'tested_every_integer_frame':length,'source_nonadjacent_self_intersections':int(sum(a[:,4])),'import_nonadjacent_self_intersections':int(sum(b[:,4])),'source_contacts_unintended':int(sum(a[:,0])),'import_contacts_unintended':int(sum(b[:,0])),'source_eye_surface_gap_minmax_m':[float(a[:,1].min()),float(a[:,2].max())],'import_eye_surface_gap_minmax_m':[float(b[:,1].min()),float(b[:,2].max())],'import_min_triangle_area':float(b[:,3].min()),'min_z_over_all_import_frames':iz,'max_correspondence_error_m':maxErr}
 check(name+'_metrics',maxErr<.0002 and a[:,0].max()==b[:,0].max()==a[:,4].max()==b[:,4].max()==0 and iz>-.00015 and min(a[:,1].min(),b[:,1].min())>.00004)
report['all_frame_results']=frameReports;report['frames_per_source_or_runtime']=sum(SPECS.values());report['checks']=checks;report['passed']=all(checks.values());(D/'reports'/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('FINAL',report['passed'],{k:v for k,v in checks.items() if not v},frameReports,flush=True)
if not report['passed']:raise RuntimeError('verification gate failed')
