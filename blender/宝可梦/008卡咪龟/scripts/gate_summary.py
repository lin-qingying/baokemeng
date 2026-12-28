from pathlib import Path
import json,hashlib,collections,numpy as np
D=Path(__file__).resolve().parents[1];R=D/'reports';RD=R/'全动态';T=D/'technical';j=lambda p:json.loads(p.read_text());spec=j(T/'动作长度.json');goals=j(T/'实际足底目标.json');ex=j(T/'导出权重与动作.json');raw=j(R/'独立原始GLB字节坐标与蒙皮.json');fn=j(R/'控制器与真实表情功能实测.json');ci=j(R/'冷GLB结构检查.json');support=j(R/'实际支撑摆动双卷容积汇总.json');assert all(fn['controls_passed'].values())
ch=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();mhash=ch(D/'model.blend');ghash=ch(D/'exports'/'model.glb');assert ex['model_sha256']==mhash and ex['glb_sha256']==ghash
assert raw['raw_root_names']==['Creature.Rig'] and ci['raw_meshes']==21 and ci['joints']==44 and ci['all_images_embedded'] and len(ci['image_names'])==4 and set(ci['clips'])==set(spec)
gate={}
for mode in ('source','cold'):
 f=j(RD/(mode+'-全帧-摘要.json'));rows=j(RD/(mode+'-全帧-逐帧.json'));errs=j(RD/(mode+'-全帧-发现.json'));assert not errs and f['version']==mhash and f['samples']==340 and f['meshes']==21 and f['pairs_checked_every_sample']==210 and f['required_connections']==20
 for clip,last in list(spec.items())+[('Rest',1)]:
  rr=[r for r in rows if r['action']==clip];assert [r['frame'] for r in rr]==([0.] if clip=='Rest' else [1+k*.5 for k in range(2*(last-1)+1)])
  assert all(z['self']==0 and z['forbidden']==0 and z['required']==20 and z['dental']=={'L':True,'R':True} for z in rr)
 assert f['max_cold_deviation_mm']<.15 and f['max_sole_z_vs_goal_mm']<.28 and f['max_planar_plant_vs_goal_mm']<.30
 gate[mode]=f
 po=support[mode]
 assert po['Jump']['true_peak_clearance_mm']>125 and po['Walk']['true_peak_clearance_mm']<1 and po['Run']['true_peak_clearance_mm']>1.
 for act in ('Walk','Run','Jump','Attack','Hit'):
  assert all(iv['actual_world_plant_drift_mm']<.4 for s in 'LR' for iv in po[act]['stance'][s])
ret=j(T/'云尾重拓扑双向表面偏差.json');std=fn['standard'];weight=std['weight_stats'];res={'audit_scope':'一中立+339真动作：每条源帧整数和半帧。独立冷导入的48Hz采样，与动画师24fps源动作及源ID拆点对照。范围不外推至所有未来极姿。','source_sha256':mhash,'glb_sha256':ghash,'dimensions_xyz_m':std['dimensions_xyz_m'],'neutral_sole_area_center_xy_m':std['sole_area_centroid_xy_m'],'root_identity':raw['root_identity'],'source_meshes':len(weight),'cage_vertices':sum(v['vertices'] for v in weight.values()),'cage_faces':sum(v['faces'] for v in weight.values()),'cage_quads':sum(v['quads'] for v in weight.values()),'source_bones_runtime_bones':[std['bones'],ci['joints']],'runtime_triangles':ci['fixed_triangle_count'],'raw_images':ci['image_names'],'seven_clips':spec,'timing':'源24fps，导出实际采样48Hz；动态通道连续插值。','source_cold':gate,'cloud_tail_bidirectional_error':ret,'source_control_tests':fn['controls_passed'],'status':'工程实测通过；美术与最终是否允推由独立审查员/统筹判定。'}
(R/'技术总验收.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print('GATE',json.dumps(res,ensure_ascii=False))
