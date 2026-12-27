"""Generate Chinese V2 reports exclusively from bound validation receipts and real comparison measurements."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parents[1]
def read(n):return json.loads((D/'reports'/(n+'.json')).read_text())
s,r,m,t,c,ss,p,v=map(read,['source','roundtrip','motion','evaluated_topology','clearance','self_intersection','proportions','v2_projection_comparison'])
assert all(x['passed'] for x in [r,t,c,ss])
assert sum(map(len,r['pose_distance_per_frame'].values()))==190
cmp=read('leaf-root-comparison');assert cmp['current']['leaf_leaf_pairs_outside_radius']==0
dims=[b-a for a,b in zip(*r['rest_extent_blender_m'])]
M=m['frame_by_frame_body_edge_stretch_and_foot_contacts'];C=v['comparisons']['home-front.png'];quad=s['base_quads']
def vs(a):return ' × '.join(f'{x:.4f}' for x in a)
def pct(x):return f'{x*100:.2f}%'
lines=['# #003 妙蛙花 V2 · 独立验收报告','',
'本资产重建的是普通雄性、非异色标准妙蛙花；图鉴公开身高 2.0 m、体重 100 kg。没有 Mega、超极巨和衍生衣装，未迁入游戏。V1 由原作者冻结在外部独立包；V2 是一套完整独立模型，非在原工程叠加另一套形态。','',
'## 1. 形体重新校准（非官方网格）','',
'参考来源见 references/v2-study.md、references/sources.md。首要现代形象参考官方图鉴立绘、Pokemon HOME 普通雄性公开图；PokémonDB 保存的 GO、XY、Bank 实际图像辅助核对；BDSP/SV 绘制式图标和像素精灵不作为3D模型截图。©图像归相应权利人。','',
'本轮取得真实 Pokémon 3D Pro 玩家录制的公开 storyboard，MoRHOJNB_N4 的 3s 正前、17s 侧视、24s 后视、31s 左斜前、38s 顶视、57s 张口帧，以及 Draven gR5vP-RHGCQ 的多角帧。保留原视频截图（160×90，可辨识不等于精细纹理），不下载、复用游戏网格/贴图/动画。商品授权照片只补充局部，不能冒称官方实机。','',
'| HOME 正前公开投影可见量 | HOME 参考 | V1 冻结 | V2 新版 |','|---|---:|---:|---:|']
for key,label in [('aspect','轮廓宽高比'),('leaf_width_over_model','可见叶宽/总宽'),('cyan_width_over_model','可见青色身体宽/总宽'),('petal_width_over_model','粉色花瓣宽/总宽'),('leaf_tip_y_over_height','叶底从模型顶向下/总高')]:
 vals=[C[k][key] for k in ['reference','V1','V2']];lines.append('| '+label+' | '+ ' | '.join(f'{z:.3f}' for z in vals)+' |')
lines+=['',f'在等比同高的实际 alpha 叠图中，HOME 轮廓 IoU V1={C["V1_iou"]:.4f}、V2={C["V2_iou"]:.4f}。这一投影指标不是官方还原度百分比。V1/V2 的原始相机完全相同，HOME 方位估计为21°俯角、正前。另以公开3D Pro 的可辨识像素地标约束四视体积。','',
f'旧未获美术签收 R10 的 HOME 同法 IoU 为 {v.get("previous_review_R10_home_iou",0):.4f}；当前虽有新的冠层真实几何连续性、舌体和后腹等改良，但此单一二维掩膜分数略低于 R10，绝不把局部造型优化等同每个投影指标都上升。','',
'| 实际掩膜参考 | V1 IoU | V2 IoU |','|---|---:|---:|',
*[f'| {n} | {v["comparisons"][k]["V1_iou"]:.4f} | {v["comparisons"][k]["V2_iou"]:.4f} |' for n,k in [('公开 HOME','home-front.png'),('公式立绘','art.png'),('授权商品斜前','scale-1.png'),('授权商品侧向','scale-2.png'),('授权商品后向','scale-3.png')]],
'',
'重建改动：','',
'- 从独立头颌封闭帽改为一套连续四边面头面，真实内凹开口和内壁、下颌连续权重、贴实际口腔内侧的舌；连续面逐帧独立查非相邻三角自交，外颊保持与躯干连接而内口腔不被前腿遮蔽。',
'- 重新构建吻部宽圆轮廓、眼窝浅凹、红眼楔形白巩膜及眼周实际轮廓线；眼和上眼睑仍独立控制，非凸出小球或贴纸。三角耳重新缩短/摆位，实测耳根连接头。',
'- 第二轮根据授权侧背照片与实机截面重塑躯体：收细前腿踝部、圆肩向躯体过渡、球状后髋及更短的后掌和胫部。重建厚重连续躯干、近地宽腹和臀腿；从自制椭球隐式体积场及平滑融合体生成 Surface Nets 四边面笼，并以实际各部位体积所属的连续权重绑定；唇角收进，舌体由细带变为内部填充较完整的圆舌，红虹膜扩大并微调眼上皮面。不是在 V1 增细分或把四肢球浮贴在身体上。逐腿掌面真实对齐，爪尖从实际外部掌面起根。',
'- 六片背叶改成有中脉、单体几何、侧缘深切成明确不规则角段的宽叶，前向叶从基部明显向额头下垂，叶冠和花干及六瓣相互关系依据真实近顶视重建。六花瓣共享自绘图集，但每片有各自不同数量/位置的白斑，无游戏纹理投影。花瓣外侧扇面加宽，深缺口改为两边错位、不等距切口；六叶内段连贯轮廓并使用统一实际半径的穹状曲面及上下交错层。叶与花、叶与耳/身及口腔穿插、同冠层叶叶/瓣瓣根区外相交均有独立测试。','',
'剩余差异：公开 HOME 的眼白轮廓、两眼转角、口开合和色调更接近公式游戏形象，V2 仍是原创重建；具体耳尖、眼周面、后臀的饱满程度、花瓣尖端剖面和每片叶缘的切口仍存在可见差异。新叶层比前次更连贯，正斜前仍可见窄缝，HOME 前叶下垂幅度与冠下遮掩仍更大；侧后图的圆臀和后腹已增厚，参考的后躯拱顶仍较饱满，V2后面轮廓偏宽矮。模型前胫相对授权侧图仍略长，实际参考的眼白更圆、嘴角与上唇边界不同，花干与花瓣可见比例仍有差异。不能宣称逐像素一致。3D Pro 实机低位帧多为合/半闭口姿态；标准源站姿保留 HOME 可见的口部张开，比较特意标注表情差异，不以相机角度遮掩缺陷。','',
'## 2. 拓扑、骨架、比例','',
f'- 实际中立范围：X宽×Y深×Z高 {vs(dims)} m；身高 {r["total_height_m"]:.8f} m，最低Z {r["floor_z_m"]:.8f} m，根单位变换，脚底中心为原点。Blender -Y正面/+Z上，glTF +Z正面/+Y上经原坐标和重导入实测。', 
f'- 源 {s["mesh_count"]} 网格/ {s["base_vertices"]:,} 笼点 / {quad:,} 四边面 / {s["base_triangles"]} 三角 / {s["base_ngons"]} 封端多边形；实际 {len(t["evaluated_meshes"])} 评估闭合网格非流形边、零面积面均为0、正体积。', 
f'- 躯干体积场格距 {s["implicit_body_surface_net"]["grid_m"]:.3f} m。二义网格面中进行 {s["implicit_body_surface_net"]["ambiguous_grid_corner_adjustments"]} 个最近零面标量的对称调整（最大 {s["implicit_body_surface_net"]["maximum_scalar_adjustment_m"]:.6f}m），检查无四面共享边；源保留可编辑笼和非破坏修改器。', 
f'- 源 {s["source_bone_count"]} 骨/运行时 {r["runtime_bones"]} 骨；四 IK 脚掌控制、四 Target、四 Pole，ik_fk=1 使用 IK，0 直接 FK；双眼、眼睑、耳、Jaw、两节叶和花瓣保留独立控制；四足模式切换实测见 source.json。所有运行时顶点最大 {r["max_influences"]} 个归一形变影响，错误 {r["weight_error_count"]}。', 
'- 根目录保留模型、骨架、真实形态曲面、所有自绘参数和资源；源部件名 Head · broad maxilla 保持既定可追溯命名，实际已含上下颌及口腔内壁，非仅上颌。其他比例见 proportions.md。','',
'## 3. 六套动作的全帧门禁','',
'| 动作 | 整帧 | 半帧 | 冠层叶/瓣对、与邻体/内口腔交叉（源/GLB） | 连续头体舌自交（源/GLB） |','|---|---:|---:|---:|---:|']
for n in ['Idle','Walk','Run','Jump','Attack','Hit']:
 ca=c['blend']['actions'][n];cb=c['glb']['actions'][n];sa=ss['blend']['actions'][n];sb=ss['glb']['actions'][n]
 lines.append(f'| {n} | {ca["integer_frames"]} | {ca["midpoint_frames"]} | {ca["worst_leaf_anatomy_and_petal_triangle_pair_intersections"]}/{cb["worst_leaf_anatomy_and_petal_triangle_pair_intersections"]} | {max(sa["max_nonadjacent_triangle_crossings_core"].values())}/{max(sb["max_nonadjacent_triangle_crossings_core"].values())} |')
lines+=['',f'源和新空场景 GLB 各190整帧+184半帧+中立帧（375姿态/套）。clearance.py 逐帧校验前叶与下方头/身/耳/眼/眼周实际网格、上花瓣、以及内口腔暗材质面不穿入青色躯体、舌只接触口腔内部材质不穿外皮或躯干；所有叶根始终与粗干接触、耳根始终与头接触。新增门禁按移动骨局部横截面检查每一对叶和每一对花瓣；两三角形的中心均位于相应的0.33 m / 0.255 m植入根连接半径之外才计为冠层外部相交，避免把主干上的有意嵌合误判为破面。', 
f'同一新增检测器实际重新加载冻结 R12 与当前源的中立帧：叶根连接区外 R12={cmp["previous_R12"]["leaf_leaf_pairs_outside_radius"]} 对三角、当前={cmp["current"]["leaf_leaf_pairs_outside_radius"]} 对；证据 leaf-root-comparison.json，非旧报告替代。',
'另 self_intersection.py 逐个来源的190个整帧检查连续头/身/舌非相邻三角交叉；耳、每片叶/花瓣在中立及六个实际峰帧另查评估表面自交。相邻物理顶点（GLB UV分裂）排除。零交叉是实际采样门禁，不是对任意生成姿势/任意连续时刻的数学保证。', 
f'四足实际逐帧脚掌最低值与边长见 motion.json；Jump 峰值腾空 {M["Jump"]["peak_lowest_sole_z"]:.3f} m，四足原地轴向/根运动保留。', '',
'## 4. GLB 逐整帧回读','',f'- 空场景真实新导入 {r["runtime_meshes"]} 个运行网格、{r["triangles"]:,} 三角、{r["runtime_vertices_including_UV_splits"]:,} 个含UV裂点的顶点、{r["runtime_bones"]} 根运行时骨；逐骨层级匹配，仅必要骨，无相机/灯/参考图/IK 控制。{len(r["materials"])} 材质、{len(r["packed_images"])} 张内嵌自绘纹理。', 
f'- 对应完整六动作 {sum(map(len,r["pose_distance_per_frame"].values()))} 个整数帧，按照中立坐标最近点映射逐网格、逐点比较实际评估变形位置；最坏 {r["worst_pose_distance_m"]:.8f} m，门限 {r["tolerance_m"]} m。每个文件和检测报告的 SHA-256 见 reports/sha256.json。','']
(D/'reports'/'validation.md').write_text('\n'.join(lines))
meta={'dex_number':3,'name':'妙蛙花','species':'Venusaur','form':'standard_male','revision':'V2_independent_anatomical_rebuild_C17','official_height_m':2.0,'official_weight_kg':100,'source':'model.blend','export':'exports/venusaur_deform.glb','preview':'renders/妙蛙花_V2四视图.png','official_reference_comparison':'renders/妙蛙花_HOME与立绘及授权参考_轮廓叠图.png','game_capture_comparison':'renders/妙蛙花_真实3D图鉴实机_多角对照.png','validation':'reports/validation.md','technical_validation_passed':True,'all_animation_integer_frames_roundtrip':190,'collision_and_self_checks_passed':True,'production_acceptance_complete':False,'production_acceptance_note':'V2 独立形体与全动作技术门禁通过；最终美术签收由项目负责人决定，显式保留仍可见差异。','game_integration':False}
(D/'meta.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
