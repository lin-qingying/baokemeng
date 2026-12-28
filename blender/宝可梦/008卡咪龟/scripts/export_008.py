"""Bake the actual evaluated DEF matrices and facial morphs from source at every half-frame.
Each fixed runtime vertex carries a stable source index; no helper, studio, alternate creature, controls or images of game references are exported."""
import bpy,numpy as np,json,os,sys,struct,math,hashlib
from pathlib import Path
from mathutils import Matrix
D=Path(__file__).resolve().parents[1];T=D/'technical';sys.path.insert(0,str(D/'scripts'));from rig_common import *
sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();src=bpy.data.objects['Creature.Rig'];sc.render.fps=24;obs=sorted(list(bpy.data.collections['模型 · Creature'].all_objects),key=lambda o:o.name);spec=json.loads((T/'动作长度.json').read_text());defs=[b.name for b in src.data.bones if b.use_deform];parents={b.name:(b.parent.name if b.parent else None) for b in src.data.bones if b.use_deform}
def reset():
 erase_pose(src,sc);src['blink_L']=src['blink_R']=0.;src['ik_fk']=1.;bpy.context.view_layer.update();dg.update()
def coords(o):
 me=o.evaluated_get(dg).data;x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);return x.reshape(-1,3)
skip={o.name:o.hide_viewport for o in obs}
for nm in skip:bpy.data.objects[nm].hide_viewport=True
frames={};mweight={};reset()
for clip,end in spec.items():
 src.animation_data.action=bpy.data.actions[clip];poses=[];ww=[]
 for j in range(2*(end-1)+1):
  fpsample(sc,1+j*.5);bpy.context.view_layer.update();e=src.evaluated_get(dg);ms={n:e.pose.bones[n].matrix.copy() for n in defs};r={}
  for n in defs:
   p=parents[n];A=src.data.bones[n].matrix_local.copy();B=ms[n]
   if p:A=src.data.bones[p].matrix_local.inverted()@A;B=ms[p].inverted()@B
   r[n]=A.inverted()@B
  poses.append(r);ww.append([float(src['blink_L']),float(src['blink_R'])])
 frames[clip]=poses;mweight[clip]=ww
for nm,val in skip.items():bpy.data.objects[nm].hide_viewport=val
reset();morphs={o.name:{} for o in obs}
for sd in 'LR':
 src['blink_'+sd]=1.;bpy.context.view_layer.update();dg.update();src.update_tag();bpy.context.view_layer.update();dg.update();label='合睑.'+sd
 for o in obs:
  if o.data.shape_keys and label in o.data.shape_keys.key_blocks:
   assert o.data.shape_keys.key_blocks[label].value>.999,(o.name,sd,o.data.shape_keys.key_blocks[label].value);morphs[o.name][label]=coords(o).copy()
 src['blink_'+sd]=0.;src.update_tag();bpy.context.view_layer.update();dg.update()
reset();rt=src.copy();rt.data=src.data.copy();rt.animation_data_clear();rt.name='Runtime.临时';sc.collection.objects.link(rt)
for b in rt.pose.bones:
 for c in list(b.constraints):b.constraints.remove(c)
 b.matrix_basis=Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT');rt.select_set(True);bpy.context.view_layer.objects.active=rt;bpy.ops.object.mode_set(mode='EDIT')
for b in list(rt.data.edit_bones)[::-1]:
 if b.name not in defs:rt.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
rr={};wt={};rtobjs=[]
for o in obs:
 orig=o.name;ev=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg);ob=bpy.data.objects.new('RUNTIME-'+orig,me);sc.collection.objects.link(ob);ob.parent=rt;ob.matrix_parent_inverse=Matrix.Identity(4)
 # Deform-vertex data stores group number; attach the names in exactly their source order.
 for vg in o.vertex_groups:ob.vertex_groups.new(name=vg.name)
 md=ob.modifiers.new('Runtime skin','ARMATURE');md.object=rt;att=me.attributes.new('_SOURCE_ID','FLOAT','POINT');att.data.foreach_set('value',np.arange(len(me.vertices),dtype='f'))
 mx=0.;ct=0;mt=0
 for v in me.vertices:
  vv=sorted([(g.weight,g.group) for g in v.groups if g.weight>1e-10],reverse=True);assert vv,(orig,v.index);mt=max(mt,len(vv));ks=vv[:4];sm=sum(w for w,k in ks);disc=sum(w for w,k in vv[4:]);mx=max(mx,disc);ct+=len(vv)>4
  for w,k in vv[4:]:ob.vertex_groups[k].remove([v.index])
  if abs(sm-1)>1e-8:
   for w,k in ks:ob.vertex_groups[k].add([v.index],w/sm,'REPLACE')
 wt[orig]=[mt,ct,mx];rtobjs.append((orig,ob))
 if morphs[orig]:
  ob.shape_key_add(name='Basis')
  for lab,arr in morphs[orig].items():key=ob.shape_key_add(name=lab);key.data.foreach_set('co',arr.ravel());key.value=0.
for o in obs:bpy.data.objects.remove(o,do_unlink=True)
bpy.data.objects.remove(src,do_unlink=True);rt.name='Creature.Rig';rt.data.name='Creature.Runtime'
for name,ob in rtobjs:ob.name=name;ob.data.name=name
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
ad=rt.animation_data_create();sc.render.fps=48
for clip,ls in frames.items():
 ac=bpy.data.actions.new(clip);ad.action=ac;prev={}
 for i,mm in enumerate(ls,1):
  for n,t in mm.items():
   b=rt.pose.bones[n];l,q,st=t.decompose()
   if n in prev:q.make_compatible(prev[n])
   prev[n]=q.copy();b.rotation_mode='QUATERNION';b.location=l;b.rotation_quaternion=q;b.scale=st
   for prop in ('location','rotation_quaternion','scale'):b.keyframe_insert(prop,frame=i,group=n)
 for fc in ac.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 ac.use_fake_user=True;ad.action=None;tr=ad.nla_tracks.new();tr.name=clip;st=tr.strips.new(clip,1,ac);st.extrapolation='NOTHING';tr.mute=True
for b in rt.pose.bones:b.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT');rt.select_set(True);bpy.context.view_layer.objects.active=rt
for n,ob in rtobjs:ob.select_set(True)
dst=D/'exports'/'model.glb';bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',use_selection=True,export_apply=False,export_attributes=True,export_texcoords=True,export_normals=True,export_yup=True,export_extras=False,export_animations=True,export_force_sampling=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_frame_step=1,export_def_bones=False,export_all_influences=False,export_cameras=False,export_lights=False,export_morph=True,export_morph_normal=True)
# glTF NLA export merges skeletal tracks; append the true source facial weights into the same named
# clips (not seven separate reusable morph actions). All timing is read from the exported accessors.
raw=dst.read_bytes();ln,kind=struct.unpack_from('<II',raw,12);gl=json.loads(raw[20:20+ln]);bb=bytearray(raw[28+ln:28+ln+struct.unpack_from('<I',raw,20+ln)[0]]);views=gl['bufferViews'];access=gl['accessors']
def append(ar):
 arr=np.asarray(ar,'<f4').ravel();bb.extend(b'\x00'*((-len(bb))%4));off=len(bb);bb.extend(arr.tobytes());vi=len(views);views.append({'buffer':0,'byteOffset':off,'byteLength':arr.nbytes});idx=len(access);access.append({'bufferView':vi,'componentType':5126,'count':len(arr),'type':'SCALAR','min':[float(arr.min())],'max':[float(arr.max())]});return idx
morphnodes={}
for ni,no in enumerate(gl['nodes']):
 if 'mesh' not in no:continue
 mesh=gl['meshes'][no['mesh']];names=mesh.get('extras',{}).get('targetNames',[])
 if names:morphnodes[ni]=names
assert len(morphnodes)==5,morphnodes
for act in gl['animations']:
 n=act['name'];ww=np.asarray(mweight[n]);old=[(access[s['input']]['min'][0],access[s['input']]['max'][0]) for s in act['samplers']];t0=min(z[0] for z in old);t1=max(z[1] for z in old);assert abs(t1-t0-(spec[n]-1)/24)<.0001,(n,t0,t1);tidx=append(np.linspace(t0,t1,len(ww)))
 act['channels']=[c for c in act['channels'] if c['target']['path']!='weights']
 for ni,labs in morphnodes.items():
  v=np.stack([ww[:,0 if lab.endswith('.L') else 1] for lab in labs],axis=1);oid=append(v);sid=len(act['samplers']);act['samplers'].append({'input':tidx,'output':oid,'interpolation':'LINEAR'});act['channels'].append({'sampler':sid,'target':{'node':ni,'path':'weights'}})
gl['buffers'][0]['byteLength']=len(bb);bb.extend(b'\x00'*((-len(bb))%4));j=json.dumps(gl,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);length=12+8+len(j)+8+len(bb);dst.write_bytes(struct.pack('<4sII',b'glTF',2,length)+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bb),b'BIN\x00')+bb)
(T/'导出权重与动作.json').write_text(json.dumps({'model_sha256':hashlib.sha256((D/'model.blend').read_bytes()).hexdigest(),'glb_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'weights':wt,'bone_count':len(defs),'runtime_hz':48,'morph_nodes':{str(ni):names for ni,names in morphnodes.items()},'clip_samples':{k:len(v) for k,v in frames.items()}},ensure_ascii=False,indent=2));print('EXPORTED',dst.stat().st_size,len(defs),max(v[-1] for v in wt.values()),flush=True)
