"""Blender after cold-open. Measurements from evaluated surface, identity and optional labelled weighted subsets."""
from pathlib import Path
import bpy,json,numpy as np
D=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get()
def landmarks(o,include=None):
 e=o.evaluated_get(dg);m=e.to_mesh();vs=[]
 for v in m.vertices:
  if include:
   ws=sum(g.weight for g in v.groups if any(o.vertex_groups[g.group].name.startswith(k) for k in include))
   if ws<.50:continue
  vs.append((e.matrix_world@v.co)[:])
 e.to_mesh_clear();va=np.array(vs);return {'min':va.min(0).tolist(),'max':va.max(0).tolist(),'size_xyz_m':np.ptp(va,axis=0).tolist()}
parts=[o for o in s.objects if o.type=='MESH' and o.parent==r];H=next(o for o in parts if o.name.startswith('Head |'));B=next(o for o in parts if o.name.startswith('Body |'));S=next(o for o in parts if o.name.startswith('Seed |'));E=next(o for o in parts if o.name.startswith('Eye.L'))
out={'evaluated_body_with_all_limbs':landmarks(B),'core_skin_at_least_half_trunk_weight':landmarks(B,['Hips','Spine','Chest','Neck']),'skull_at_least_half_head_or_jaw_weight':landmarks(H,['Head','Jaw']),'left_ear_at_least_half_ear_weight':landmarks(H,['Ear.Base.L','Ear.Tip.L']),'seed':landmarks(S),'left_eye_card_including_transparent_margin':landmarks(E),'fore_limb_L_weighted':landmarks(B,['Upper.Fore.L','Lower.Fore.L','End.Fore.L']),'hind_limb_L_weighted':landmarks(B,['Upper.Hind.L','Lower.Hind.L','End.Hind.L']),'reopened_rig_ID':r.name,'identity':r.matrix_world.is_identity}
# Independent blink sliders, independent of the six action clips.
def eyepts(side):
 ob=next(o for o in parts if o.name.startswith('Eye.'+side));e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();ar=np.array([v.co[:] for v in list(m.vertices)[:165]]);e.to_mesh_clear();return ar
base={si:eyepts(si) for si in ('L','R')};res={}
for side in ('L','R'):
 other='R' if side=='L' else 'L';r['blink_'+side]=1.;r.update_tag();bpy.context.view_layer.update();test=eyepts(side);stable=eyepts(other)
 res[side]={'open_patch_z_span':float(np.ptp(base[side][:,2])),'closed_patch_z_span':float(np.ptp(test[:,2])),'other_patch_max_delta':float(np.linalg.norm(stable-base[other],axis=1).max())}
 assert res[side]['closed_patch_z_span']<res[side]['open_patch_z_span']*.22 and res[side]['other_patch_max_delta']<1e-6
 r['blink_'+side]=0.;r.update_tag();bpy.context.view_layer.update()
out['independent_blink_test']=res
(D/'reports'/'measurements.json').write_text(json.dumps(out,indent=1))
