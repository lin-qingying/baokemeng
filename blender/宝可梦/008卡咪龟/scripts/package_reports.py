"""Assemble human-readable summaries from latest audited source, GLB, actual renders, and comparisons."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parents[1];R=D/'reports'
get=lambda n:json.loads((R/(n+'.json')).read_text())
s,v,m,c,t,p,o,pc=get('source'),get('verification'),get('measurements'),get('motion_clearance'),get('topology'),get('comparison_poses'),get('overlay'),get('presentation_clearance')
assert all((v['passed'],c['passed'],t['passed'],all(z['passes'] for z in pc.values()),len(o)==8,len(v['animation_reimport_comparison'])==196))
L=m['_bone_lengths_m'];fmt=lambda vs:' × '.join(f'{x:.3f}' for x in vs)
def item(prefix):return m[next(n for n in m if n.startswith(prefix))]
def chain(kw):return sum(v for k,v in L.items() if kw(k))
meta={'dex':8,'slug':'wartortle','name_zh':'卡咪龟','form':'standard','height_official_m':1.0,'weight_official_kg':22.5,'source':'model.blend','runtime':'exports/wartortle.glb','units':'METRIC / 1 BU = 1 m','forward_source':'-Y','up_source':'+Z','forward_gltf':'+Z','up_gltf':'+Y','root':'Creature.Rig','root_origin':'sole center','type':'water','cage_vertices':s['cage_vertices'],'cage_faces':s['cage_faces'],'cage_quads':s['cage_quads'],'mesh_objects':s['mesh_count'],'GLB_triangles':v['GLB']['triangles'],'source_bones':v['source_bones'],'deform_joints':len(v['deform_bones']),'controls':4,'target_mechanisms':4,'pole_helpers':4,'independent_blink_targets':v['import']['shape_targets'],'clips':list(v['GLB']['animations']),'runtime_maps':len(v['GLB']['images']),'runtime_materials':len(v['source_materials']),'source_bbox_m':v['source_bounds_m'],'readback_bbox_m':v['import']['bounds'],'max_frame_surface_error_m':max(x['max_rest_correspondence_error_m'] for x in v['animation_reimport_comparison'].values()),'pose_samples_checked':len(v['animation_reimport_comparison']),'art_review':'multi-reference silhouette/appearance study, uncalibrated; reference pose and source differences documented','game_integration':False}
meta['sha256']={str(z.relative_to(D)):hashlib.sha256(z.read_bytes()).hexdigest() for z in [D/'model.blend',D/'exports'/'wartortle.glb']}
(D/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
bs=m['_overall']['span'];head=item('Head ·');torso=item('Shell ·');ear=item('Ear.Pinna.L');arm=item('Flipper.Arm.L');leg=item('Foot.Leg.L');tail=item('Tail ·');neck=item('Neck ·')
rep=f"""# #008 卡咪龟：参考比例与实测

官方数据仅为身高 **1.0 m**、体重 **22.5 kg**；下列表格是本工程对标准形体的重建与中立姿势实测，并非官方骨长或关节规范。各部份 X×Y×Z 为物理包围盒。实图先观察 HOME 与官方立绘的头宽/大腿/耳尖，再通过 3DS 前侧背斜与授权实物侧照核对深度。示例：图鉴立绘总高约 431 px，蓝色头部投影宽约 171 px（≈0.40 H），耳尖到根弯曲路径约 139–151 px（≈0.32–0.35 H）。这些是带透视的二维估计，不能直接作为三维尺寸。

| 部位 | 中立模型实测（m，X×Y×Z） | 结构 / 比例含义 |
|--|--|--|
| 整体 | {fmt(bs)} | 包括双耳尖与单条尾，左右手爪定义总宽 |
| 头部 | {fmt(head['span'])} | 下颌与颊部一体环线；前方低吻、眉下倾与短牙 |
| 躯干 / 完整龟壳 | {fmt(torso['span'])} | 暖黄腹甲、米白缘、棕红背甲同一闭合体；甲运动保持刚性 |
| 颈 | {fmt(neck['span'])} | 颈骨长 {L['Neck']:.3f}，颈体与壳领口、下颌之间套接 |
| 单侧耳鳍 | {fmt(ear['span'])} | 基→中→尖骨链长 {chain(lambda n:n.startswith('Ear.') and n.endswith('.L')):.3f}；根至尖向外约 26°（正投影相对铅垂），并向后扫 |
| 单侧前肢 | {fmt(arm['span'])} | 关节链长 {chain(lambda n:'.Arm.L' in n):.3f}；另有三枚短尖爪 |
| 单侧后肢 | {fmt(leg['span'])} | 关节链长 {chain(lambda n:'.Leg.L' in n):.3f}，脚趾从同一闭合网格长出 |
| 单条尾 | {fmt(tail['span'])} | 5 段骨，总长 {chain(lambda n:n.startswith('Tail.')):.3f}；卷纹区有凹槽、卷心有体积，不是绳管/两条尾 |
| 单眼贴合片 | {fmt(item('Eye.Pigment.L')['span'])} | 矩形为 UV 工作区（含透明边距）；瞳纹在内。眼片中心左右距离约 {item('Eye.Pigment.L')['min'][0]+item('Eye.Pigment.L')['max'][0]:.3f}；颊痕、鼻孔与牙为独立细节 |

## 对照审视：看差异，不以拟合值冒充绝对精度

在单一体型上以正常控制器匹配参考姿势，使用最终 Cycles 渲染和实际参考 RGB。各自剪影等比按高归一，底点与水平面积重心配准；不镜像、不剪短肢体、不按 X/Y 独立缩放。源自动态画面的支撑足有抬起情况，实物摄影亦带透视。交并比（IoU）只量轮廓重叠，不等于“相似度百分比”或面部精度。

| 来源 | 模型相机 方位 / 仰角 | 剪影 IoU |
|--|--:|--:|
"""
for n,z in o.items():rep+=f"| {n} | {p[n]['camera'][0]:.0f}° / {p[n]['camera'][1]:.0f}° | {z['alpha_silhouette_iou']:.3f} |\n"
rep+="""\n最大剩余差异集中在活动的耳尖及尾部外缘、双手和支撑足。参考来源有彩图、HOME 和旧 3DS 模型，脸部朝向及站姿并不相同；较低分辨率分镜上的单像素不该被当成精确几何。没有官方标定正交图，也没有得到权利方复核。\n"""
(R/'proportions.md').write_text(rep)
read=f"""# 008 卡咪龟 · Wartortle

**标准体型，1.000 m。** 独立重建：灰蓝色龟身、双侧羽形绒耳、棕色背甲及翻起的浅色壳缘、两枚上颌牙、三尖脚趾，以及**一个基部、同一条骨链的双卷云尾**。无原创饰件、毛皮噪声、游戏模型或官方 UV/纹理。角色/IP 及校对参考不因模型重建而转移授权。

![官方图鉴和实机对照](renders/comparison.png)

- **看造型：** [标准四视图](renders/turnaround.webp)、[官方立绘＋多来源逐角叠图](renders/comparison.png)、[眼睑 / 颌 / 云尾近景](renders/detail.webp)、[比例和偏差](reports/proportions.md)。
- **看动作：** [六组双帧](renders/motion.webp)。源文件在姿势模式下可通过动作编辑器选择 Idle / Walk / Run / Jump / Attack / Hit。左右眨眼用 `blink_L/R`，左右眼骨独立；Head / Jaw 分别负责颅体与嘴，双耳各三段、尾五段。四肢 `ik_fk=1` 以 IK 控制，`0` 时直接 FK 操作形变骨。
- **用文件：** [model.blend](model.blend) 为完整可编辑源；[exports/wartortle.glb](exports/wartortle.glb) 仅标准运行时模型。相机/灯光/参考只在源工程；运行时图像全部嵌入。**未修改 game/，未接入游戏。**

## 技术规格

| 项目 | 实测 |
|--|--|
| 根 / 单位 | Creature.Rig 单位变换，脚底中心原点，METRIC 1:1，Blender −Y/+Z；glTF +Z/+Y |
| 中立包围盒 | {fmt(bs)} m；最低 Z {v['import']['bounds'][0][2]:.8f} m；最高 Z {v['import']['bounds'][1][2]:.8f} m（GLB 独立重新导入） |
| 编辑笼 | {s['mesh_count']} 网格；{s['cage_vertices']:,} 顶点；{s['cage_faces']:,} 面，其中 {s['cage_quads']:,} 四边面（{s['cage_quads']/s['cage_faces']:.1%}）；主要体块保留一级非破坏细分 |
| 骨架 | 源 {v['source_bones']} 骨，{len(v['deform_bones'])} 个运行时层级关节；4 IK 操作控制、4 Target 机制、4 Pole 辅助，均不导出；Root/Spine 等必要躯干父骨保留 |
| 蒙皮和材质 | 每顶点最多 {v['source_skin']['max_influences']} 个有效权重；{len(v['source_materials'])} 材质；{len(v['GLB']['images'])} 张自产内嵌色图；2 个独立闭眼形态键 |
| 导出 | {v['GLB']['triangles']:,} 三角；24 fps；六动作 196 个整数帧；重导入与源模型逐网格顶点匹配最大误差 {meta['max_frame_surface_error_m']:.9f} m |
| 结构审查 | 逐帧源模型 BVH：对壳/耳/尾/头/肢体的非附着区进行表面相交检查；耳、肢体、尾部检查非相邻面自交；接缝处有意套接。所有 196 帧通过指定检查；并非任意姿势或连续时间碰撞保证。 |

## 重建与复核

环境：Blender 4.3.2，Python 3、Pillow、NumPy、SciPy；在本目录运行。技术组织参照公共 **02 两足兽形**（骨集合、默认 IK/FK 方向等）和 **08 甲壳龟形**（双甲及壳缘组织）；不引入模板的外形或示例装饰。照片仅用于观察，没有用作模型表面材质。

```sh
python3 scripts/paint.py
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
for task in topology export verify survey clearance compare_clearance; do
  blender -b model.blend -t 2 --python-exit-code 1 -P scripts/$task.py || exit 1
done
mkdir -p .cache-render
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/details.py
python3 scripts/boards.py
python3 scripts/package_reports.py
```

用 `reports/comparison_poses.json` 中的固定记录重建参考机位和姿势，不用重新寻找相机；可选 `scripts/posefit.py` 根据来源剪影在限定范围内重新估计。标准四视图为无调姿的 0/90/180/45° 正交；实机校对角度是估计，不是任天堂官方四视蓝图。没有在目标游戏或目标硬件上测性能，未制作减面 LOD。报告 [源和重导入](reports/verification.json)、[拓扑](reports/topology.json)、[动画检查](reports/motion_clearance.json)、[展示姿势](reports/presentation_clearance.json)、[参考来源](references/README.md)。
"""
(D/'README.md').write_text(read)
