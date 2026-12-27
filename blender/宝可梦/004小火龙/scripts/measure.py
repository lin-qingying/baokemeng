from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];rigreset(r);s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get()
body=next(o for o in s.objects if o.name.startswith('Skin ·'));ev=body.evaluated_get(dg);me=ev.to_mesh();pts=np.array([v.co[:] for v in me.vertices]);labs=np.array([max((g.weight,body.vertex_groups[g.group].name) for g in v.groups)[1] for v in me.vertices]);ev.to_mesh_clear()
def extent(arr):return np.ptp(arr,axis=0).tolist()
def region(choose):return extent(pts[choose])
def bdist(n):b=r.data.bones[n];return (b.head_local-b.tail_local).length
def vertices(o):e=o.evaluated_get(dg);m=e.to_mesh();a=np.array([v.co[:] for v in m.vertices]);e.to_mesh_clear();return a
rep={'overall_XYZ_m':extent(np.vstack([vertices(o) for o in s.objects if o.type=='MESH' and o.parent==r])),
 'head_XYZ_m':region(np.isin(labs,['Head','Jaw'])), 'trunk_XYZ_m':region(np.isin(labs,['Hips','Spine','Chest'])), 'neck_region_XYZ_m':region(labs=='Neck'),
 'neck_bone_m':bdist('Neck'),'arm_joint_chain_m':sum(bdist(n+'.Arm.L') for n in ['Upper','Lower','End']),'leg_joint_chain_m':sum(bdist(n+'.Leg.L') for n in ['Upper','Lower','End']),
 'arm_region_XYZ_m':region(np.char.endswith(labs,'Arm.L')),'leg_region_XYZ_m':region(np.char.endswith(labs,'Leg.L')),
 'tail_joints_length_m':sum(bdist('Tail.%02d'%n) for n in range(1,7)), 'tail_root_region_width_m':region(labs=='Tail.01')[0],
 'flame_XYZ_m':extent(vertices(next(o for o in s.objects if o.name.startswith('Tail flame')))),
 'eye_panel_XYZ_m':extent(vertices(bpy.data.objects['Eye.Pigment.L'])),'eye_center_spacing_m':float(abs(vertices(bpy.data.objects['Eye.Pigment.L'])[:,0].mean()-vertices(bpy.data.objects['Eye.Pigment.R'])[:,0].mean())),
 'definition':'Overall is evaluated mesh AABB. Internal anatomy uses dominant deformation groups; limb circumference and anatomical overlaps are not defined by official numerical data. Eyes include the transparent conformal UV-panel edge. Length is the skeleton centreline.'}
(D/'reports'/'measurements.json').write_text(json.dumps(rep,indent=2,ensure_ascii=False));print('MEASURE',rep)
refs=[o for o in s.objects if o.name.startswith('REF ')];paths={}
for o in refs:paths[o.name]=o.data.filepath;assert Path(bpy.path.abspath(o.data.filepath)).is_file(),(o.name,o.data.filepath,bpy.path.abspath(o.data.filepath))
print('REF PATHS',paths)
