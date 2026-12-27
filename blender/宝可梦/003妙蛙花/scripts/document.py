"""Generate delivery report from real receipts."""
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1]
def read(n):return json.loads((D/'reports'/(n+'.json')).read_text())
s,r,m,o=map(read,['source','roundtrip','motion','overlay']);assert r['passed']
def vec(a):return ' × '.join(f'{x:.4f}' for x in a)
top=read('evaluated_topology');assert top['passed'];clear=read('clearance');assert clear['passed']
dims=[y-x for x,y in zip(*r['rest_extent_blender_m'])];S=m['frame_by_frame_body_edge_stretch_and_foot_contacts']
lines=['# 妙蛙花 · 独立资产验收记录','','## 标准形态及尺寸','',
'普通雄性、非异色，无雌性中央种子、Mega 附肢、超极巨造型或衍生衣装。只有总高 2.0 m、体重 100 kg 是图鉴公开物理数据；其余均为重建实测。基础估算、颈/腿/耳的数据口径见 references/sources.md。','',
'| 中立几何 | X 宽 × Y 深 × Z 高，米 |','|---|---:|','| 整体 | '+vec(dims)+' |']
for n,v in m['measured_neutral_parts'].items():lines.append('| '+n+' | '+vec(v['size_xyz_m'])+' |')
eye=m['measured_neutral_parts'];e=eye['Eye · iris and sclera.L']['center_xyz_m'][0]-eye['Eye · iris and sclera.R']['center_xyz_m'][0]
lines+=['',f'两眼几何中心间距 {e:.4f} m；上颌与下颌是分别可动的，不应把两行物件高度直接相加。短颈隐藏在头肩交接处，身体和腿用一套连通笼；无可见尾巴。','',
'## 编辑结构和绑定','',f'- 源笼 {s["mesh_count"]} 网格、{s["base_vertices"]:,} 顶点、{s["base_quads"]:,} 四边形、{s["base_triangles"]} 三角、{s["base_ngons"]} 端盖等多边形。主体和四肢连通；头颌、叶瓣和独立组织按真实结构分别建模。',
f'- 修改器统计 {s["modifier_counts"]}。两眼的开放眼片在 Solidify 后闭壳，其余源笼检查闭合边。细分后顶点权重仍经实时 Geometry Nodes 限四并归一，源工程与出口一致。',
f'- Creature.Rig 共 {s["source_bone_count"]} 骨：{s["deform_count"]} 运行时骨（含根运动 Root），4 IK 脚控制、4 Target 机制、4 Pole 极向辅助。眼/睑左右独立，Jaw、Ear、花干、冠心、6瓣6叶各两段运动；面部无须 Shape Keys。',
'- 四脚分别移动 IK 控制器，验证 IK=1 会改变对应踝骨、FK=0 不受控制器移动影响；误差、闭眼高度及权重记录见 source.json。默认 ik_fk=1。','',
f'另以实际评估后的 {len(top["evaluated_meshes"])} 个网格检查每边恰有两相邻面、无面积 ≤1e-14 m² 的面、封闭体有正体积（含两只 Solidify 后的眼球面片）。详见 evaluated_topology.json。','','## 动作与变形','', '| 动作 | 帧数 | 最低脚掌Z（m） | 单脚最高Z（m） | 边长1%–99%分位最坏范围 |','|---|---:|---:|---:|---:|']
for n,v in S.items():lines.append(f'| {n} | {v["frame_count"]} | {v["lowest_sole_z"]:.6f} | {v["max_individual_lift"]:.3f} | {v["worst_p01_edge_ratio"]:.2f}–{v["worst_p99_edge_ratio"]:.2f} |')
lines+=['',f'共 {sum(a["frame_count"] for a in S.values())} 帧。检查每帧评估后的连续躯干和四足：边原长 >7 mm；将四足中立近地圈分开跟踪。该统计不等于数学证明任意动画都绝无穿插。真实着色抽帧见 renders/actions.png 及六个原始图。','',
'## 背叶/耳及皮肤穿插专项复验','',
'上一轮评审在 Run / Attack 中发现青色顶点穿出前背叶，实测旧静止姿势也有叶与头、耳、躯干交叉。此轮将整圈背叶改为粗干基部的独立叶座，适度抬起静止叶冠并前移完整耳窝，三片前向叶随头仰/侧转协调让开。花冠、耳、前腿和后腿均保留实质几何、蒙皮及动作。','',
f'重新导入与原始源工程各执行 {sum(x["integer_frames"] for x in clear["blend"]["actions"].values())} 个整数动作帧、{sum(x["midpoint_frames"] for x in clear["blend"]["actions"].values())} 个半帧和中立帧；每个采样时刻检测 6 片闭合叶与头、身体、两耳、两眼及眼睑、眼线、6 片花瓣的三角面相交。两套环境均为 0 交叉。同时排除上花/下叶交叉，每片叶始终与花干保持交线、两耳根始终与头保持交线；未隐藏耳或叶，也没有分离悬浮。检查是采样时间的表面交叉门禁，不宣称任意姿态/任意连续时刻都无穿插。逐动作指标见 clearance.json。','',
'## 独立 GLB 回读','',f'- 新空场景中回读 {r["runtime_meshes"]} 网格、{r["runtime_bones"]} 骨、{r["triangles"]:,} 三角、{r["runtime_vertices_including_UV_splits"]:,} 含 UV 分裂的顶点；逐骨核对名称及层级。{len(r["materials"])} 材质、{len(r["packed_images"])} 内嵌自绘图。没有摄影机、灯、参考图、控制骨或额外场景。',
f'- Blender 回读高度 {r["total_height_m"]:.8f} m、地面 Z={r["floor_z_m"]:.8f} m；根为单位矩阵。原始 glTF 冠底 Y={r["raw_gltf_axis_measurement"]["crown_min_Y"]:.3f} 高于足爪，鼻孔 Z 大于臀面 Z，验证向上 +Y，面向 +Z；源工程 -Y/+Z。',
f'- {r["imported_skin_vertices_checked"]:,} 个回读蒙皮顶点均检查；最多 {r["max_influences"]} 骨，归一/绑定错误 {r["weight_error_count"]}。按对象在中立空间对应顶点，处理 UV 分裂；六动作 {sum(len(x) for x in r["pose_distance_per_frame"].values())} 个时刻逐点比较，最坏差 {r["worst_pose_distance_m"]:.8f} m，门限 {r["tolerance_m"]} m。',
'','## 美术对照与边界','',
'用图鉴立绘、HOME 与 UNITE 游戏形象核对宽吻、红眼、小三角耳、白爪、金色尖杯、白斑花冠与深裂背叶；辅以授权实体造型的斜前/侧/后照片核对后躯、脚宽、花干后倾及叶冠横跨四足的关系。第六世代游戏后斜帧另列。UNITE 动作藤鞭不作为永久饰物。','',
'comparison.png 显示真实参考和渲染外框的等比同高/底线中心配准，青与珊瑚是差区，不镜像、不扭曲。交并比不是“官方还原百分比”。因没有公开的标定游戏正交四视，侧和正后用同组品牌授权商品照片作补充，不能替代官方模型精度验收。参考与中立模型之间仍存在开口、远腿站位、臀腿内缘和花瓣角度的可见差别。未做游戏接入、引擎性能/碰撞、LOD 或发行许可判断。','']
(D/'reports'/'validation.md').write_text('\n'.join(lines))
meta={'dex_number':3,'name':'妙蛙花','species':'Venusaur','form':'standard_male','official_height_m':2.0,'official_weight_kg':100,'source':'model.blend','export':'exports/venusaur_deform.glb','preview':'renders/turnaround.png','official_reference_comparison':'renders/comparison.png','validation':'reports/validation.md','technical_validation_passed':True,'foliage_collision_checks_passed':True,'calibrated_official_game_four_view_available':False,'production_acceptance_complete':False,'production_acceptance_note':'作者已完成独立多角度比对，技术门禁通过。无官方标定四视，美术最终签收由项目负责人决定；未宣称官方像素级复刻。','game_integration':False}
(D/'meta.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
