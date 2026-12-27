"""Read rest-skeleton and evaluated meshes; fore/hind dimensions include source-weight ownership definitions."""
import bpy, json,math,hashlib,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));sc=bpy.context.scene
r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get()
def points(o):
 ev=o.evaluated_get(dg);m=ev.to_mesh();v=np.empty(len(m.vertices)*3,'float32');m.vertices.foreach_get('co',v);ev.to_mesh_clear();return v.reshape(-1,3)
def ext(v):return [float(x) for x in np.ptp(v,axis=0)]
def group(names):return ext(np.concatenate([points(bpy.data.objects[n]) for n in names]))
body=bpy.data.objects['Body · continuous shoulder hip and feet'];ev=body.evaluated_get(dg);me=ev.to_mesh()
lim={}
for f in ['Fore','Hind']:
 for s in ['L','R']:
  n=f+'.'+s;opts={'Upper.'+n,'Lower.'+n,'End.'+n};ar=[]
  for v in me.vertices:
   w=sum(g.weight for g in v.groups if body.vertex_groups[g.group].name in opts)
   if w>=.5:ar.append(tuple(v.co))
  lim[n]={'three_bone_chain_length_m':sum(r.data.bones[i].length for i in opts),'majority_owned_mesh_bbox_xyz_m':ext(np.array(ar))}
ev.to_mesh_clear()
ear=r.data.bones['Ear.L'];d=(ear.tail_local-ear.head_local).normalized();m={'source_blend_sha256':hashlib.sha256((D/'model.blend').read_bytes()).hexdigest(),'total_crown_width_depth_height':group([o.name for o in sc.objects if o.name.startswith('Bloom · Petal')]),'total_foliage_width_depth_height':group([o.name for o in sc.objects if o.name.startswith('Bloom · Leaf')]),'combined_head_jaw_width_depth_height':group(['Head · broad maxilla','Jaw · lower mandible']),'neck_bone_length_m':r.data.bones['Neck'].length,'ear_rest_axis_length_m':ear.length,'ear_angle_away_from_vertical_deg':math.degrees(math.acos(abs(d.z))),'limbs':lim,'tail':'Absent'}
(D/'reports'/'proportions.json').write_text(json.dumps(m,indent=2,ensure_ascii=False))
def v(a):return ' × '.join(f'{x:.3f}' for x in a)
rows=['# 几何比例补测','', '均为本模型实际中立姿态，单位米。图鉴未公开各部位几何尺寸，不当作官方数值。','',
'| 范围 | 宽 × 深 × 高 |','|---|---:|', '| 六花瓣的总体外框 | '+v(m['total_crown_width_depth_height'])+' |','| 六片背叶的总体外框 | '+v(m['total_foliage_width_depth_height'])+' |','| 上颌+下颌合计外框 | '+v(m['combined_head_jaw_width_depth_height'])+' |']
for n,z in lim.items():rows.append('| '+n+' 肢体主权重区域 | '+v(z['majority_owned_mesh_bbox_xyz_m'])+' |')
rows+=['',f'颈骨长 {m["neck_bone_length_m"]:.3f}；左耳根至耳尖骨长 {m["ear_rest_axis_length_m"]:.3f}，静止轴与竖直约 {m["ear_angle_away_from_vertical_deg"]:.1f}°。表中肢体是躯干连通网格中由该肢三骨拥有权重合计 ≥50% 的顶点，不靠手工切分/隐藏。','', '无尾。完整蒙皮链长度与左右详细值见 proportions.json，整体、眼部与肩臀的其余测量见 validation.md。']
(D/'reports'/'proportions.md').write_text('\n'.join(rows)+'\n')
