"""Cold-open source or actual GLB; exhaustive 143-frame self-intersection scan of all closed skin meshes.
UV/normal split vertices on import are welded only logically by identical rest position (epsilon <= 0.2 µm).
No source mesh is substituted for runtime mesh. Separate attached objects are not treated as a
single welded volume: skin/claw and plant anchoring contact, facial transparent eyelid strips are intentional.
"""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from triangle_contact import intersection
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
kind=args[0] if args else 'source';override=args[1] if len(args)>1 else None;out=Path(args[2]) if len(args)>2 else D/'reports'/('full_intersections_'+kind+'.json')
dur={'Idle':33,'Walk':25,'Run':17,'Jump':25,'Attack':25,'Hit':17}
if kind=='glb':
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=override or str(D/'exports'/'bulbasaur_deform.glb'),disable_bone_shape=True)
 s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE')
 parts=[o for o in s.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==r for m in o.modifiers)]
 tracks={t.name:t.strips[0].action for t in r.animation_data.nla_tracks if len(t.strips)}
 for t in r.animation_data.nla_tracks:t.mute=True
 r.animation_data.action=None
 for o in parts:
  if not o.data.shape_keys:continue
  k=o.data.shape_keys
  if k.animation_data:
   for t in k.animation_data.nla_tracks:t.mute=True
   k.animation_data.action=None
  k.key_blocks[1].value=0.
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 s.frame_set(0);bpy.context.view_layer.update()
else:
 bpy.ops.wm.open_mainfile(filepath=override or str(D/'model.blend'));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig']
 parts=[o for o in s.objects if o.type=='MESH' and o.parent==r]
 r.animation_data.action=None
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 r['blink_L']=r['blink_R']=0.;r.update_tag()
 s.frame_set(1);bpy.context.view_layer.update()
closed=[o for o in parts if not o.data.shape_keys]
def mesh(o):
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();me.calc_loop_triangles();vs=[eo.matrix_world@v.co for v in me.vertices];t=[tuple(f.vertices) for f in me.loop_triangles];eo.to_mesh_clear();return vs,t
maps={};pre={};max_split=0.
for o in closed:
 v,t=mesh(o);ids=[];unique=[];weld={}
 if kind=='glb':
  # Distinct UV/normal indices have byte-identical or float-rounded same positions.
  kd=KDTree(len(v))
  for i,p in enumerate(v):kd.insert(p,i)
  kd.balance();owners={}
  for i,p in enumerate(v):
   near=[j for _,j,d in kd.find_range(p,2e-7)];rep=min(near) if near else i
   if rep not in weld:weld[rep]=len(unique);unique.append(i)
   ids.append(weld[rep])
 else:ids=list(range(len(v)));unique=ids
 maps[o]=(ids,unique);tri=[tuple(ids[k] for k in q) for q in t];edges={}
 for q in tri:
  for a,b in zip(q,(q[1],q[2],q[0])):
   k=tuple(sorted((a,b)));edges[k]=edges.get(k,0)+1
 pre[o.name]={'raw_vertices':len(v),'logical_vertices':len(unique),'triangles':len(tri),'non_two_face_edges':sum(x!=2 for x in edges.values())}
print('TOPOLOGY',pre,flush=True)
frames={}
for n,fr in [('Rest',1)]+[(n,f) for n,end in dur.items() for f in range(1,end+1)]:
 if n!='Rest':
  if kind=='glb':
   ac=tracks[n];r.animation_data.action=ac;s.frame_set(round(ac.frame_range[0]+fr-1))
  else:r.animation_data.action=bpy.data.actions[n];s.frame_set(fr)
 hits=[];broad=0
 for o in closed:
  v,t=mesh(o);ids,unique=maps[o];cv=[v[i] for i in unique]
  if kind=='glb':
   max_split=max(max_split,max((v[i]-cv[ids[i]]).length for i in range(len(v))))
  tt=[tuple(ids[k] for k in q) for q in t]
  tree=BVHTree.FromPolygons(cv,tt,all_triangles=True,epsilon=0.)
  for a,b in tree.overlap(tree):
   if a>=b or set(tt[a])&set(tt[b]):continue
   broad+=1;A=[cv[k] for k in tt[a]];B=[cv[k] for k in tt[b]];q=intersection(A,B)
   hits.append({'mesh':o.name,'triangle_ids':[a,b],'type':q['type'],'extent':q['extent'],'center_m':list(sum(A+B,Vector())/6),'segment':q.get('segment')})
 if hits:print(n,fr,len(hits),[(x['mesh'],x['type'],x['extent']) for x in hits[:4]],flush=True)
 frames[f'{n}:{fr}']={'candidates':broad,'hits':hits}
print('COMPLETE',len(frames),'candidates',sum(x['candidates'] for x in frames.values()),'max_split_m',max_split,flush=True)
out.write_text(json.dumps({'kind':kind,'closed_mesh_count':len(closed),'excluded_eye_morph_patches':[x.name for x in parts if x.data.shape_keys],'topology':pre,'frames':frames,'maximum_uv_split_pose_gap_m':max_split},ensure_ascii=False,indent=1))
