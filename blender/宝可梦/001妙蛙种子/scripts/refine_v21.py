"""V2.1 + compact revision, from own V2 independently-authored body.
Default: load V2 model.blend reconstructed by build.py, use current eye texture painted by paint.py,
apply recorded measured contact-region patches, then compact refinement and regenerate source + GLB.
Resume: -- resume <trial.blend> finalizes the already fully reconstructed geometry.
"""
import bpy,bmesh,math,json,sys
from math import *
from pathlib import Path
from mathutils import Vector as V, Matrix,Euler
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'))
from art_refinement import apply_art,polish_ear_seed
from skin_field import spatial_skin
from local_weight_repair import equalize_weights,equalize_topology
from micro_cage_repair import micro_repair
from compact_refinement import refine_compact,dissolve_valence_two
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
resume=len(args)>=2 and args[0]=='resume'
bpy.ops.wm.open_mainfile(filepath=args[1] if resume else str(D/'model.blend'))
sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];ad=rig.data
parts=[x for x in sc.objects if x.parent==rig and x.type=='MESH'];body=next(o for o in parts if o.name.startswith('Body |'));arms={n.removeprefix('End.'):None for n in ad.bones.keys() if n.startswith('End.')}
def reset_pose():
 if rig.animation_data:rig.animation_data.action=None
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 rig['blink_L']=0.;rig['blink_R']=0.;rig.update_tag();bpy.context.view_layer.update()
reset_pose()
if not resume:
 stats={};stats['art']=apply_art(body,parts,rig,D/'textures');stats['axis_field']=spatial_skin(body,rig)
 stats['first']=equalize_weights(body,D/'reports'/'patch_v21_first.json')
 polish_ear_seed(body,parts,rig)
 stats['second']=equalize_weights(body,D/'reports'/'patch_v21_second.json',inner=.012,outer=.034)
 stats['compact']=refine_compact(body,parts,rig)
 stats['valence_cleanup']=dissolve_valence_two(body)
 # Target only the actual last compact-stage triangle stencils; the broader
 # preliminary local weight patch was rejected because it reintroduced crossing.
 stats['micro_cage']=micro_repair(body,D/'reports'/'patch_compact_01.json')
 stats['micro_skin']=equalize_topology(body,D/'reports'/'patch_micro_skin.json',plateau=1,falloff=1)
 (D/'reports'/'refinement_steps.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
reset_pose()
def bounds(parts):
 dg=bpy.context.evaluated_depsgraph_get();a=V((9,9,9));b=V((-9,-9,-9))
 for ob in parts:
  eo=ob.evaluated_get(dg);me=eo.to_mesh()
  for vv in me.vertices:
   p=eo.matrix_world@vv.co
   for k in range(3):a[k]=min(a[k],p[k]);b[k]=max(b[k],p[k])
  eo.to_mesh_clear()
 return a,b
def sole_centres():
 e=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();out={}
 for n in arms:
  idx=body.vertex_groups['End.'+n].index;pts=[v.co.copy() for v in me.vertices if any(g.group==idx and g.weight>.98 for g in v.groups)];zmin=min(v.z for v in pts);pad=[p for p in pts if p.z<zmin+.00001];out[n]=V(tuple((min(v[k] for v in pad)+max(v[k] for v in pad))*.5 for k in range(3)))
 e.to_mesh_clear();return out
# Microscopic final pad leveling. Preserve all shape and motion design, physical 0.7 m height.
for it in range(3):
 pads=sole_centres()
 for ob in [body]+[o for o in parts if o.name.startswith('Claw.')]:
  ids={g.index:g.name.removeprefix('End.') for g in ob.vertex_groups if g.name.startswith('End.')}
  for v in ob.data.vertices:
   dz=sum(g.weight*pads[ids[g.group]].z for g in v.groups if g.group in ids)
   t=max(0.,min(1.,(v.co.z-.025)/.060));v.co.z-=dz*(1-t*t*(3-2*t))
  ob.data.update()
 bpy.context.view_layer.update()
low,hi=bounds(parts);centre=sum(sole_centres().values(),V((0,0,0)))/4;f=.7/(hi.z-low.z);M=Matrix.Diagonal((f,f,f,1))@Matrix.Translation((-centre.x,-centre.y,-low.z));ad.transform(M)
for ob in parts:ob.data.transform(M,shape_keys=True)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
root=ad.edit_bones['Root'];h0=root.head.copy();root.head=V();root.tail-=h0
for key in arms:ad.edit_bones['Target.'+key].roll=ad.edit_bones['End.'+key].roll
bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
# Remove only obsolete unused image datablocks; editable source still has all necessary packed images.
for im in list(bpy.data.images):
 if im.users==0:bpy.data.images.remove(im)
# Regenerate same intended six author actions in updated rest axes; no reduction in motion amplitude.
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
finish=(D/'scripts'/'finish.py').read_text()
exec(compile(finish.split('def simplemeshinfo')[0],'author_actions','exec'))
old=json.loads((D/'reports'/'source.json').read_text());bone_classes=old['source_bones'];bones={}
for b in ad.bones:
 k=bone_classes[b.name];kind={'deform':0,'control':1,'mechanism':2}[k['class']];bones[b.name]=(b.head_local,b.tail_local,k['parent'],kind,None)
# Reuse original complete measured topology, IK/FK test and physical dimensions logic.
i=finish.index('def simplemeshinfo');j=finish.index('# Store in-file reference inspection aids')
exec(compile(finish[i:j],'source_validation','exec'))
# Keep original inspection reference collection and controller widgets, no duplication.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
def collection(name):
 c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
# Export independent 27-bone runtime rig and per-frame baked clips with original script.
exec(compile(finish[finish.index('# Views, game/physical-reference'):],'runtime_export','exec'))
