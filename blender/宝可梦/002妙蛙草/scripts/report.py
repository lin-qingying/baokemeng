"""Build reports from the measured result, never from specification values."""
import json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parents[1];G=D/'reports'
read=lambda n:json.loads((G/n).read_text());v=read('verification.json');top=read('source_geometry.json');over=read('overlay_metrics.json');gate=read('full_motion_self_intersection.json')
s=top['source_objects'];gl=v['GLB'];rb=v['import'];round3=lambda x:' × '.join(f'{z:.3f}' for z in x)
def b(n):return round3(s[n]['bounds']['xyz'])
f=sum(x['faces'] for x in v['source_topology_by_mesh'].values());q=sum(x['quads'] for x in v['source_topology_by_mesh'].values());verts=sum(x['vertices'] for x in v['source_topology_by_mesh'].values())
fr=sum(z['frames'] for z in gate['clips'].values())
proof=all(not z['nonadjacent_triangle_hits'] for z in gate['clips'].values());assert proof and v['passed']
worst=max(x['max_bidirectional_geometry_error_m'] for x in v['animation_reimport_comparison'].values());h=rb['bounds'][1][2]-rb['bounds'][0][2];highest=top['tallest_object']
root=(D/'model.blend').read_bytes();runtime=(D/'exports'/'ivysaur.glb').read_bytes()
meta={'national_dex':2,'revision':'V2.1','name_zh':'妙蛙草','name_en':'Ivysaur','form':'standard','asset_scope':'standalone Blender + GLB; not integrated with game','template':'01_四足兽形 (structure/rig conventions only)','source':'model.blend','runtime':'exports/ivysaur.glb','height_m_official':1,'weight_kg_official':13,'metric_scale':1,'source_forward':'-Y','source_up':'+Z','gltf_forward':'+Z','gltf_up':'+Y','height_reimport_m':h,'floor_reimport_m':rb['bounds'][0][2],'foot_contact_origin_xy_m':rb['sole_contact_xy_center_m'],'root_scale':[1,1,1],'rig':'Creature.Rig','source_objects':v['source_skin']['meshes'],'cage_vertices':verts,'cage_faces':f,'cage_quads':q,'runtime_triangles':gl['triangles'],'runtime_image_count':len(gl['images']),'runtime_material_count':gl['materials'],'source_bones':v['source_bones'],'runtime_joints':len(gl['joints']),'animations':list(gl['animations']),'reimport_check':v['passed'],'tested_source_frames_including_rest':fr,'non_adjacent_structural_triangle_self_collision_at_sampled_frames':False,'art_status':'V2.1 anatomical refinement independently reviewable against actual HOME, Pokédex 3D Pro same-video near views, and other sources; user/root art approval pending; documented residuals, not a claim of calibrated official geometry','sha256':{'model.blend':hashlib.sha256(root).hexdigest(),'exports/ivysaur.glb':hashlib.sha256(runtime).hexdigest()}}
meta['script_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((D/'scripts').glob('*.py'))}
(D/'meta.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
text=f"""# 妙蛙草 · 0002 · V2.1 精修

标准常态、正常色。基于官方角色重建的单只资产；不是官方游戏网格或贴图。**工程、绑定、尺寸、GLB 回读及六段变形测试均已通过；另取同一《Pokédex 3D Pro》转台录制的前、侧、背和斜前实际分镜，记录局部返工及同机位前后变化；它们并非标定正交。美术复审核准仍由使用方决定。没有写入或接入游戏。**

![官方参考与本模型视图、叠图](renders/002-妙蛙草-官方多角度对照.png)

## 打开与使用
- 源：`model.blend`（Blender {v['blender']}）。根 `Creature.Rig` 位于足底中心；米制，-Y 正面，+Z 向上。独立标准形态，不依赖外置模型、贴图、插件或游戏项目才能打开。
- 运行时：`exports/ivysaur.glb`，实测 {h:.8f} m；Y 向上、+Z 为正面。仅模型、形变骨、材质、内嵌自制贴图及六条动作。
- 绑定与摆姿：选择 `Creature.Rig`，打开骨架叠加显示。默认 `ik_fk=1`：平移 `IK.Fore/Hind.L/R`，调 `Pole.*` 改屈曲方向；`ik_fk=0` 转为直接 FK。脚踝跟随目标朝向，`Target.*` 仅传递目标，不导出。唇、耳、花苞、每片叶的两节链可独立控制。自定义属性 `blink_L` / `blink_R` 控制曲面眼睑；源与 GLB 均保留左右眨眼形态键。
- 在 Action Editor 选择 Idle、Walk、Run、Jump、Attack 或 Hit。源工程保存为中立位，无活动片段。姿势与渲染见 [六动作接触表](renders/002-妙蛙草-六动作检查.png)。
- [五官实测](renders/002-妙蛙草-五官精修实测.png) · [R10→V2.1 同机位对照](renders/002-妙蛙草-返工前后对照.png) · [V2.1 美术逐项实测与残差](reports/visual-review.md) · [详细工艺和检查](reports/acceptance.md) · [官方参考来源与类别](references/sources.md) · [开工比例基准](reports/proportions.md) · [实机和出版立绘细查图](renders/002-妙蛙草-局部细节复核.png) · [机器可读指标](meta.json)。

## 重建
在本目录运行（Blender 4.3.x，Blender 的 Python 需能导入 Pillow 与 NumPy；板式脚本使用普通 Python、Pillow、NumPy 和可用的中文字体）。`OPENBLAS_NUM_THREADS=1` 可减少并行资源竞争。源码资源由确定性脚本从头制作，参考图像均不参与输出几何/材质构建，嵌入的引导图片只在隐藏参考集合中。
```sh
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/export.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/verify.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/source_details.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/full_motion_gate.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render.py
REVIEW_MEASURE="$PWD/reports/revision_current_geometry.json" blender -b model.blend -t 2 --python-exit-code 1 -P scripts/measure_revision.py
REVIEW_DEST="$PWD/renders/review_after" blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render_inspection.py
# review_before/ 已保存上一 R10 .blend 的真实同相机证据；见 visual-review.md
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/check_leaf_pose.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/attachment_gate.py
python scripts/review_boards.py
python scripts/visual_report.py
python scripts/report.py
```
`references/` 为对照资料，权利属于相应权利人；未授予任何官方角色使用或素材再发布许可。
"""
(D/'README.md').write_text(text)
per=lambda x: f"{100*x:.1f}%"
rows='\n'.join(f'| {k} | {x["frames"]} | {sum(x["nonadjacent_triangle_hits"].values())} |' for k,x in gate['clips'].items())
notes=f"""# 0002 制作与验收记录

## 已验证；不由截图推断
- 造型从零重建。四足模板只继承统一坐标、Collection、骨架命名与开关方向；没有导入、描取或重拓官方网格，也没有复用官方角色贴图。
- 编辑笼：{verts:,} 顶点、{f:,} 面，其中 {q:,} 为四边面（{q/f:.1%}）。四腿从躯干局部开孔的同一组肩/髋环线延续至足底；头与下颌是连续可变形的唇颊拓扑，而非两颗球拼接。核心结构保留细分修改器。真实评估环及色域修正见 visual-review.md。四片独立宽裂叶采用单调横轨和共站轴线，以连续闭合薄壳制作；花苞闭合折瓣与八枚独立尖萼具有真实几何。皮肤斑纹与眼叶纹理由本项目程序独立绘制。
- 网格与材质：{gl['meshes']} 个运行时网格，{gl['triangles']:,} 三角面、{gl['materials']} 种材质、{len(gl['images'])} 张内嵌图；未做引擎内 LOD/帧率承诺。每个有意封闭的实体均检查笼边；贴在脸上的眼、眉纹、鼻孔是有意开放的表面。细节见 `source_geometry.json`。
- 骨架 {v['source_bones']} 骨：{len(gl['joints'])} 运行时骨（含真正传递位移/层级的 Root），4 个脚部 IK、4 个目标机制骨、4 个极向控制/辅助骨。未添加无用途的尾、翼或四足鹿角。所有中间控制仅在 .blend 存在。源笼上每顶点最多 {v['source_skin']['max_influences']} 个有非零权重的骨；GLB JOINTS / WEIGHTS 原始缓冲区索引及权重和另外核对，最大和误差 {gl['weights']['max_sum_error']:.2e}。
- 实际重导入 GLB：总高 {h:.9f} m，地面 Z={rb['bounds'][0][2]:.2e} m；根对象单位矩阵、足底支撑矩形中心 XY≈({rb['sole_contact_xy_center_m'][0]:.2e}, {rb['sole_contact_xy_center_m'][1]:.2e}) m。最高物件为 {highest}。除真实坐标回读外，还从原始 glTF 节点矩阵检查了头、臀、根和花苞高度关系。
- 每段动画选 2 个不同时间点，在源和重新导入模型间逐网格双向查询最近顶点，包含实际约束、肤权、眨眼形态与 UV 分割后的重复点。中立最大误差 {rb['neutral_bidirectional_surface_max_m']*1000:.4f} mm；12 个姿态中最大误差 {worst*1000:.4f} mm。GLB 每段片名均核对，附导入后的实际轨道/帧映射（`verification.json`）。不把两个采样点说成全帧导出逐点比对。
- 四条链分别测试 IK 模式足端上移 36 mm、FK 模式移动 IK 对足端无影响、FK 直接旋转上肢驱动踝；左右眨眼分别测试，另一眼位移为零。另验证头—连续躯干、双耳根、双犬齿有意接触界面在全187帧保持正BVH接触计数（attachment_contact_gate.json；非宣称任意实体间无接触）。另验证包内没有摄影机、灯光、引导图、IK、Target、Pole；重新导入后所有运行时网格均有有效 Armature。

## 中立比例实测（X 宽 × Y 深 × Z 高，米）
这些不是官方分部尺寸；官方只给出总体身高 **1.0 m** 与体重 **13.0 kg**。
|对象/定义|实测|
|---|---|
|全体含叶展|{round3(top['whole']['xyz'])}|
|头骨＋连续下颌，不含耳|{b('Head.Cranium')}|
|躯干（躯干骨权重和 ≥0.5 的范围）|{round3(top['weighted_body_regions']['trunk']['xyz'])}|
|短颈|颈骨段长 {top['bone_length_m']['Neck']:.3f} m；可见宽度因头肩遮蔽无法单独实测，开工估计 0.34–0.40 m。|
|左耳外轮廓|{b('Ear.Shell.L')}；耳骨轴与 +Z 夹角 {top['ear_tilt_deg_from_Z']:.1f}°|
|左前肢 / 左后肢（对应肢体骨权重和 ≥0.5）|{round3(top['weighted_body_regions']['fore_left']['xyz'])} / {round3(top['weighted_body_regions']['hind_left']['xyz'])}|
|左眼贴面（含独立闭眼线）|{b('Eye.Paint.L')}；双眼贴面中心直距 {top['eye_centres_distance_m']:.3f} m|
|花苞，不含叶瓣|{b('Bud.Overlap')}|
|尾巴|官方标准形态无尾，不创建。|

## 全片段结构形变
对躯干连四肢、连续头颌、四片叶、花苞、花托和八枚尖萼共 16 个闭合结构，在中立位和六片段每一整帧进行非相邻三角面 BVH 自相交检查。主门固定中立三角划分，可发现因动画形变引起的原四边面翻折风险。不同部件相互嵌入（如爪嵌足、牙齿嵌唇）以及每两帧之间的连续时间不是此检测范围，不宣称任意极端手动摆姿都不会穿模。
|片段|检查帧数|检测到的结构自交对|
|---|---:|---:|
{rows}

## 实际对照与局限
[主检视板](../renders/002-妙蛙草-官方多角度对照.png)：图鉴立绘、HOME 游戏渲染和本模型；严格 0°/90°/180°、斜前的本模型图；另列同一真实3DS转台四角；四组“参考 / 同方向近似机位 / 实际彩色混合 / 差异轮廓”。每组按真实边界等高、水平轮廓中心与底边对齐，没有横纵独立缩放或编辑模型外形来强制轮廓重合。近似参考的轮廓交并比：{', '.join(k+' '+per(x) for k,x in over['pairs'].items())}。这是姿势与机位均会影响的诊断，不能当作形象还原百分比。
- HOME 为主要游戏体量与颜色依据：宽头、蓝绿皮肤与蓝色角斑、眼形、双犬齿、闭合粉苞、有裂的大叶。官方立绘手绘轮廓与游戏材质不完全相同。
- 另查任天堂第一方实际游戏截图的眼、口腔、齿和植株结构；截图为动态透视，不假装正交中立位。
- 授权实体照片的侧/背支持臀部、足距、后斑与叶根判断，但手办展开叶片更平，不能用来覆盖 HOME 的游戏叶姿。GO 近正面机位有偏角、不是绝对正前。同一《Pokédex 3D Pro》真实录制已有正/侧/背/斜前近角度，原公开分镜160×90、暗景、脚部局部裁切且角度未标定。中立叶展按同一游戏较平展的实际结构制作；HOME 公布图的抬扬叶片另用同网格叶骨做补充摆姿。没有捏造缺失像素或承诺像素级完全复刻；详见 visual-review.md。
- 该角色和官方影像的权利归原权利人；项目为重新制作的资产，不代表获得官方商业授权，也未接入任何游戏。
"""
(G/'acceptance.md').write_text(notes)
