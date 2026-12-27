from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];rigreset(r);s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get();parts={};bb={}
for o in s.objects:
 if o.type!='MESH' or o.parent!=r:continue
 e=o.evaluated_get(dg);m=e.to_mesh();x=np.array([v.co[:] for v in m.vertices]);e.to_mesh_clear();parts[o.name]=x;bb[o.name]={'xyz_m':np.ptp(x,axis=0).tolist(),'center_m':((x.max(0)+x.min(0))*.5).tolist()}
def chain(names):return sum(r.data.bones[n].length for n in names)
ext=np.vstack(list(parts.values()));report={'overall_xyz_m':np.ptp(ext,axis=0).tolist(),'neutral_bbox_xyz_m':bb,'arm_chain_m':chain([q+'.Arm.L' for q in ('Upper','Lower','End')]),'leg_chain_m':chain([q+'.Leg.L' for q in ('Upper','Lower','End')]),'tail_chain_m':chain(['Tail.%02d'%j for j in range(1,6)]),'eye_center_spacing_m':abs(bb['Eye.Pigment.L']['center_m'][0]-bb['Eye.Pigment.R']['center_m'][0]),'eye_aabb_note':'Includes the transparent margin of each conformal eye UV patch; projected iris is slightly smaller.','scale_source':'Official 0.5 m / 9.0 kg only. Anatomical values are measured on the authored approximation, not official measurements.'};(D/'reports'/'measurements.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
for o in s.objects:
 if o.name.startswith('REF '):assert Path(bpy.path.abspath(o.data.filepath)).is_file(),o.data.filepath
