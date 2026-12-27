from pathlib import Path
import sys,struct,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset();src_bounds=np.vstack([allpts().min(0),allpts().max(0)]);names=list(defs);parents0={b.name:b.parent.name if b.parent else None for b in rig.data.bones if b.use_deform};clips=json.loads((T/'reference-bones.json').read_text())
file=P/'exports'/'charizard.glb'
with file.open('rb') as f:f.seek(12);n,_=struct.unpack('<II',f.read(8));j=json.loads(f.read(n))
joints={j['nodes'][i]['name'] for skin in j['skins'] for i in skin['joints']};assert joints==set(names);rootnames=[j['nodes'][idx]['name'] for idx in j['scenes'][0]['nodes']];assert not j.get('cameras') and not j.get('lights')
runtime_roots=[nd for nd in j['nodes'] if nd.get('name') in rootnames];assert all(not any(k in nd for k in ['matrix','translation','rotation','scale']) or np.allclose(nd.get('scale',[1,1,1]),[1,1,1]) for nd in runtime_roots)
assert all('bufferView' in im for im in j.get('images',[]));assert len(j['images'])==2
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=24;bpy.ops.import_scene.gltf(filepath=str(file),bone_heuristic='BLENDER')
rig=next(o for o in sc.objects if o.type=='ARMATURE');mesh_names={nd['name'] for nd in j['nodes'] if 'mesh' in nd};newobjs=[o for o in sc.objects if o.type=='MESH' and o.name in mesh_names];assert len(newobjs)==len(mesh_names);ad=rig.animation_data
acts={a.name:a for a in bpy.data.actions};actmap={}
if ad:
 for t in ad.nla_tracks:
  if t.strips:actmap[t.name]=t.strips[0].action
  t.mute=True
 ad.action=None
for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update()
def actual(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.data;ar=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get('co',ar);m=np.asarray(ev.matrix_world);return ar.reshape(-1,3)@m[:3,:3].T+m[:3,3]
a=np.vstack([actual(o) for o in newobjs]);b=np.vstack([a.min(0),a.max(0)])
wmin=9;wmax=0;werr=0
for o in newobjs:
 for v in o.data.vertices:
  ws=[g.weight for g in v.groups if g.weight>1e-8];wmin=min(wmin,len(ws));wmax=max(wmax,len(ws));werr=max(werr,abs(sum(ws)-1))
nrender=[o.name for o in newobjs if o.name.startswith('Nostril')];snout=float(np.vstack([actual(o) for o in newobjs if o.name in nrender])[:,1].mean());fl=float(np.vstack([actual(o) for o in newobjs if o.name.startswith('Flame.')])[:,1].mean())
pnew={p.name:p.parent.name if p.parent else None for p in rig.data.bones}; errors={};counts={}
for n,times in clips.items():
 ac=actmap.get(n) or next((a for k,a in acts.items() if k==n or k.startswith(n+'_') or k.startswith(n+'.')),None);assert ac,n
 ad.action=ac;em=0;counts[n]=list(ac.frame_range)
 for fs,vals in times.items():
  fr=round(ac.frame_range.x)+int(fs)-1;sc.frame_set(fr);bpy.context.view_layer.update()
  for k,v in vals.items():em=max(em,(rig.matrix_world@rig.pose.bones[k].head-V(v)).length)
 errors[n]=em
# +Z glTF forward: validate raw accessor centers of facial snout and flame, with re-imported -Y facing.
def rawdepth(key):
 acc=[j['accessors'][x['attributes']['POSITION']] for m in j['meshes'] if key in m['name'] for x in m['primitives']];return sum((q['min'][2]+q['max'][2])/2 for q in acc)/len(acc)
r={'glb_bytes':file.stat().st_size,'importer_only_widgets_not_in_glb':[o.name for o in sc.objects if o.type=='MESH' and o.name not in mesh_names],'roots':rootnames,'root_world_matrix':list(map(list,rig.matrix_world)),'joint_count':len(joints),'hierarchy_exact':pnew==parents0,'joints':sorted(joints),'helper_leaks':sorted(joints-set(names)),'rest_bounds_m':b.tolist(),'rest_size_m':(b[1]-b[0]).tolist(),'bbox_discrepancy_m':float(abs(b-src_bounds).max()),'blender_front_nose_y':snout,'blender_back_flame_y':fl,'gltf_snout_z':rawdepth('Nostril'),'gltf_flame_z':rawdepth('Flame.Corona'),'embedded_images':[im['name'] for im in j['images']],'materials':[m['name'] for m in j['materials']],'forbidden_scene_objects':[o.name for o in sc.objects if o.type not in ('MESH','ARMATURE','EMPTY')],'animations_source_vs_import_head_error_m':errors,'imported_frame_range':counts,'skin_weights_range':[wmin,wmax],'max_weight_sum_error':werr}
dump('roundtrip.json',r);print(json.dumps(r,indent=1));assert np.allclose(b,src_bounds,atol=1e-4) and max(errors.values())<1e-4;assert abs(b[0,2])<.0001 and abs(b[1,2]-1.7)<.0001 and snout<fl and rawdepth('Nostril')>rawdepth('Flame.Corona') and pnew==parents0 and wmin>=1 and wmax<=4 and werr<1e-5
