"""Consolidate observed measurements, not official anatomical claims; fail on missing QA."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parents[1];R=D/'reports'
def load(n):return json.loads((R/(n+'.json')).read_text())
v=load('verification');s=load('source');t=load('topology');cl=load('clearance-native');gl=load('clearance-runtime');sl=load('solid-animation');con=load('sockets-native');cg=load('sockets-runtime');m=load('measurements');ovs=load('overlays')
assert all(x['passed'] for x in [v,t,cl,gl,sl,con,cg,load('appearance')])
def xyz(a):return ' × '.join(f'{g:.4f}' for g in a)
b=m['neutral_bbox_xyz_m'];hm=max(ww['max_rest_correspondence_error_m'] for ww in v['animation_reimport_comparison'].values())
meta=dict(dex=7,name_zh='杰尼龟',name_en='Squirtle',form='standard',type=['Water'],official_height_m=.5,official_weight_kg=9.0,source='model.blend',runtime='exports/squirtle.glb',rig='Creature.Rig',unit='m',authoring_forward='-Y',authoring_up='+Z',gltf_forward='+Z',gltf_up='+Y',authoring_objects=s['mesh_count'],cage_quads=s['cage_quads'],runtime_triangles=v['GLB']['triangles'],source_bones=v['source_bones'],runtime_joints=len(v['deform_bones']),actions=list(v['GLB']['animations']),embedded_images=[i['name'] for i in v['GLB']['images']],runtime_validation_passed=True,engine_integration=False)
(D/'meta.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
a=f"""# 数值验收与造型调整
## 尺寸与部位比例
唯一官方物理标量基准：0.5 m（身高）、9 kg（体重）；以下尺寸来自实际中立网格或骨链，不是官方测量。AABB 顺序为 **X 宽 × Y 深 × Z 高**（m）。

|区域|重建所得|
|---|---|
|全身|{xyz(m['overall_xyz_m'])}|
|头（含闭合颌）|{xyz(b['Head · sculpted mouth pocket']['xyz_m'])}|
|躯干腹背甲含白缘|{xyz(b['Shell · carapace rim and plastron']['xyz_m'])}|
|颈部（含甲内/头内结合部分）|{xyz(b['Neck · collar']['xyz_m'])}|
|左臂含三枚短指|{xyz(b['Flipper.Arm.L']['xyz_m'])}；骨链 {m['arm_chain_m']:.4f}|
|左腿含三枚短趾|{xyz(b['Foot.Leg.L']['xyz_m'])}；骨链 {m['leg_chain_m']:.4f}|
|卷尾（含壳内基部）|{xyz(b['Tail · rolled water curl']['xyz_m'])}；骨链 {m['tail_chain_m']:.4f}|
|左眼贴合曲面 UV 片|{xyz(b['Eye.Pigment.L']['xyz_m'])}；双眼片中心 X 间距 {m['eye_center_spacing_m']:.4f}|
|外耳、尖角、翼|该物种无此构造。|

## 导出与变形
- {s['mesh_count']} 个蒙皮网格；编辑笼 {s['cage_vertices']} 顶点、{s['cage_faces']} 面，其中 {s['cage_quads']} 个四边面（{s['cage_quads']/s['cage_faces']*100:.1f}%）。实体带非破坏性一级细分，眼与眉鼻为刻意开放的贴合薄片。导出后 {v['GLB']['triangles']:,} 三角面、{len(v['source_materials'])} 材质、{len(v['GLB']['images'])} 个内嵌 PNG，不含摄影机、灯、控件、参考图。
- 源 {v['source_bones']} 骨（{len(v['deform_bones'])} 形变/连接骨 + 4 IK 控制 + 4 Target 机制 + 4 Pole 辅助）；GLB 仅 {len(v['deform_bones'])} 形变层级。源最大单点骨影响数 {v['source_skin']['max_influences']}。根节点单位变换，独立验证四条 IK/FK 切换、独立眼与颌/尾，睑形态键 2 个。
- 实际 GLB 重新导入脚底 z={v['import']['bounds'][0][2]:.9f}、头顶 z={v['import']['bounds'][1][2]:.9f} m。用骨架标志验证 glTF +Y 向上、+Z 向前。检查单一蒙皮、每项权重、轴向、骨名、父子层级、材质、贴图、动作名和变形。
- 六类动作共 {cl['frames']} 个整数帧。每帧测试 {cl['checks_per_frame']} 组指定的末端/非相邻部件相交，源与回读均无交叉；同时核查七个连接部位：左右肩、左右髋、颈到壳、颈到头、尾到壳，两端全部帧保持接合。内部合法的结合/包覆并未冒充零接触。
- 源动画的头/四肢/卷尾六个可变实体在每帧检测非邻接三角面自交，零命中。壳、颈为单骨刚体，中立单独测拓扑。GLB {len(v['animation_reimport_comparison'])} 个抽样姿态依据实际中立顶点最近点对应，最大动作差 {hm:.9f} m。跳跃最高时两脚离地约 {gl['foot_contact']['Jump']['sole_peak_m']:.3f} m。
- GLB 四个贴图逐个解出、解码为 RGBA；与作者 PNG 的像素逐项完全相同，眼片 alpha 与闭眼暗线的不透明模式分别验证。独立回读渲染见 renders/face-roundtrip.webp。
- 技术检查通过不代表官方几何误差为零或全引擎验证。透明眼片在中间混合与不同渲染器的抗锯齿可能不同。没有给出游戏预算，面数为实报，不宣称已达特定平台帧率。
## 真实迭代
1. 第一轮三视发现肩臂呈圆珠而指端不清、脚底像鞋缘，且初版亮部偏青白。重做连续掌端截面及趾尖轮廓，收小外露颈，把四肢从亮青校回偏蓝，按 HOME 对照扩展实心尾腹，并重调腕/肘方向。
2. 用近正游戏画面和实体背视校正头宽、壳的宽高、四肢展开量及后缘白边；眼的红色下缘和颞侧眼白改为连续色块。3DS 横展手臂及轻微屈膝与 HOME 自动站立姿态不同，叠图渲染可改变 IK 姿势但不改变网格。
3. 初版跨部件检查全绿仍在跑步和出掌时发现肘内侧自折；增加基于当前肩点的腕部过近保护，保持肩到腕的最小自然距离并回写可编辑 IK 曲线。完善闭眼暗线：闭眼时彩色眼片沉入头表面，另一条暗线升到表面，避免高光压成白缝。重新验证全部 {cl['frames']} 帧，自交与外露穿插均清零。
## 轮廓对照
图见 renders/comparison.png。橙线来自相应的实际参考图 alpha；游戏附图保留未抠图的原画面。按全身轮廓等高与水平中心对齐，不拉伸个别部位。下列是参考与近角度重建剪影的 IoU，不是官方准确率。背向低清实机脚被尾遮住；产品姿态、焦距及世代形象也并非完全相同。

|参考|剪影 IoU|
|---|---:|
""";a+=''.join(f'|{k}|{q["silhouette_IoU"]:.3f}|\n' for k,q in ovs.items())
(R/'validation.md').write_text(a)
