from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parents[1];RD=P/'reports';get=lambda n:json.loads((RD/(n+'.json')).read_text());S=get('source');V=get('verification');M=get('measurements');C=get('clearance');T=get('topology');O=get('overlay')
runtime=get('clearance-glb');assert V['passed'] and T['passed'] and C['passed'] and runtime['passed']
b=V['import']['bounds'];h=b[1][2]-b[0][2];poses=V['animation_reimport_comparison'];mx=max(q['max_rest_correspondence_error_m'] for q in poses.values());fc=sum(q['frames'] for q in C['per_clip'].values());fmt=lambda a:' × '.join('%.3f'%x for x in a)
msg=f'''# 004 小火龙：规格、绑定与回读结果

唯一官方线性寸：身高 **0.600 m**；重 8.5 kg。模型原点为双足承重点中心；Blender -Y 朝前、+Z 向上，真实重新导入 glTF 后，最高 Z={b[1][2]:.9f}，最低 Z={b[0][2]:.9f}，总高 {h:.9f} m。并检查原始 glTF 中头/髋的 +Z 深度、双眼/根的 +Y 高度、重导入后矩阵与脚底中心，而非只读取导出选项。

|结构|最终空间测量（m）|定义|
|---|---|---|
|整体 X/Y/Z|{fmt(M['overall_XYZ_m'])}|所有可见导出网格|
|头 X/Y/Z|{fmt(M['head_XYZ_m'])}|主影响骨为 Head/Jaw 的连续表皮|
|躯干 X/Y/Z|{fmt(M['trunk_XYZ_m'])}|髋、脊柱与胸骨主权重区|
|颈|{M['neck_bone_m']:.3f} 长；{fmt(M['neck_region_XYZ_m'])}|中轴与颈主权重区|
|手臂、足腿|骨链 {M['arm_joint_chain_m']:.3f} / {M['leg_joint_chain_m']:.3f}；左臂包围盒 {fmt(M['arm_region_XYZ_m'])}；左腿包围盒 {fmt(M['leg_region_XYZ_m'])}|从肩或髋到掌，含各自末端骨|
|尾|中轴 {M['tail_joints_length_m']:.3f}；近根宽 {M['tail_root_region_width_m']:.3f}|不含尾焰；六节可弯|
|尾焰 X/Y/Z|{fmt(M['flame_XYZ_m'])}|标准静姿，动画期间可变|
|眼|双眼中心距 {M['eye_center_spacing_m']:.3f}；单眼承片 {fmt(M['eye_panel_XYZ_m'])}|承片含透明边，不等于虹膜的大小|
|耳|不适用|没有外耳，不增加角、背鳍或耳控|

**蒙皮/拓扑。** {S['mesh_count']} 个蒙皮网格，{S['cage_vertices']} 个笼顶点，{S['cage_faces']} 个笼面，{S['cage_quads']} 个四边面（{100*S['cage_quads']/S['cage_faces']:.1f}%）。头、躯干、臂、腿、尾根为一个连续闭合体；口隙是回折内壁，不是一条贴上去的黑带。鼻、眉和眼为带透明边缘或表面贴合的开放片。火焰是闭合多分叉着色体，不用视角依赖的纸片。主要封闭体中立姿态的非邻接三角面相交数为 0，未发现多于两面的边、游离边或零面积笼面。源和回读均验证权重和、有效组、每顶点最多四个影响。

**动作。** 全六类、合计 {fc} 帧逐帧评估了脚底接地及整个连续身体和尾火各自的非邻接三角面自交；另做 {C['tested_region_pairs_times_frames']} 次非相邻身体区域配对（前臂、核心/头、双腿、尾火、近端尾）。同一检查也在全新导入的 GLB 三角网格上按真实导入动作完整跑过同样 {fc} 帧（UV/材质拆点按静止重合位置视作相邻）。源 / GLB 结果均为：零身体/尾火自交、零指定区域交叉、零站立动作浮空/明显入地帧。Jump 双足确实抬离地面，最高的较低足底为 {C['per_clip']['Jump']['highest_lower_sole_m']:.3f} m。局部有意交界如眼片/皮肤、爪/趾、火根/尾尖不被错误计为穿插。不是对任意手工极限姿态的保证。

**导出。** 运行 GLB 含 {V['GLB']['triangles']:,} 个三角面、{V['GLB']['materials']} 个材质、{len(V['GLB']['images'])} 张内嵌纹理、{len(V['deform_bones'])} 根骨，源有 {V['source_bones']} 根；4 个 IK 操作骨、4 个内部目标和 4 个辅助极向不导出。四组 IK/FK 真切换验证，左右眼独立眨眼，2 个 Blink morph 与六段骨骼/形态键动画回读。中立源/导出双向最近顶点偏差上界 {V['import']['neutral_bidirectional_surface_max_m']:.8f} m；{len(poses)} 个动作抽帧的逐物体全顶点重导入最大偏差 {mx:.8f} m。Blender {V['blender']}，非实机渲染或游戏接入。

**差异与边界。** 采用 HOME 的基础比例、X/Y 和 Let's Go 的眼鼻口、尾根和造型参照，辅以授权实物多视角，但不声称等同官方原始游戏网格。HOME 较张臂，Bandai 收臂、闭嘴、火焰较厚；本作中立微笑，尾端火的形状随动作改变。真实截图为透视投影；精确相机标定、同一官方游戏标准中立姿势四向正交转台均未获得。参看比较图的真实差值与轮廓 IoU，不把它当官方认证阈值。未修改或接入 game/。
'''
(RD/'validation.md').write_text(msg)
meta={'national_dex':4,'name_zh':'小火龙','name_en':'Charmander','form':'standard non-shiny','official_height_m':.6,'official_weight_kg':8.5,'front':'-Y','up':'+Z','root':'Creature.Rig','single_standard_form':True,'source_meshes':S['mesh_count'],'source_bones':V['source_bones'],'deform_bones':len(V['deform_bones']),'triangles_runtime':V['GLB']['triangles'],'six_actions':list(C['per_clip']),'sampled_reimport_frames':len(poses),'clearance_frames':fc,'imported_glb_clearance_frames':fc,'game_integrated':False,'editor':'Blender '+V['blender'],'source':'model.blend','runtime':'exports/charmander.glb','review_image':'renders/comparison.png','author_review':'model, rig, export and documented reference comparison checked; no official source-mesh equivalence claim'}
(P/'meta.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
(RD/'sha256.json').write_text(json.dumps({str(p.relative_to(P)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [P/'model.blend',P/'exports'/'charmander.glb',P/'renders'/'comparison.png',RD/'verification.json',RD/'clearance.json',RD/'clearance-glb.json',RD/'topology.json']},indent=2,ensure_ascii=False))
