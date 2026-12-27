from pathlib import Path
import json
D=Path(__file__).resolve().parents[1];R=D/'reports'
def rd(n):return json.loads((R/n).read_text())
v=rd('verification.json');m=rd('dimensions.json');o=rd('registration.json');g=v['GLB'];a=v['native_motion'];b=v['runtime_motion'];meshes=v['source_topology'];q=sum(x['quads'] for x in meshes.values());pol=sum(x['faces'] for x in meshes.values());verts=sum(x['vertices'] for x in meshes.values())
def dims(vals):return ' × '.join('%.4f'%x for x in vals)
parts={'头壳':'Head.Crown','胸腹连续皮层（两胸三腹）':'Body.Mantle','前伸喷丝吻部':'Face.Spinneret','额前分叉全体':'Osmeterium.Y fork','金色眼圈 / 单侧':'Eye.GoldRim.L','黑眼 / 单侧':'Eye.Iris.L','上胸足 / 单侧':'Foot.1.L','下胸足 / 单侧':'Foot.2.L','尾端细颈':'Tail.Neck','钝棒尾端':'Tail.Club'}
names={'art':'日站官方立绘，斜前','home':'HOME 标准色展示图，斜前','pro1':'3DS 25% 静帧，近侧面','pro2':'3DS 50% 静帧，另一侧','pro3':'3DS 75% 静帧，近正面','proQ':'3DS 第 21 秒，斜前','proback':'3DS 第 9 秒，近背面'}
status='通过' if v['passed'] else '不通过'
s=f'''# 010 绿毛虫 / 资产验收

**技术：{status}。** 标准非异色。当前来源限定下已进行人工造型复核、分层姿态和逐帧导出回读；不是官方模型提取，也不是像素级或多视标定复原。

## 坐标与实测比例

唯一官方长度指标为总高 0.30 m。其余是本次独立重建的中立三维包围盒，不是官方肢体测量。用公开立绘、HOME 与实机不同方位建立起始比例，再以配准和中立网格回量。
- 总宽 × 纵深 × 高：**{dims(v['dimensions_m'])} m**；总高技术读数 {v['dimensions_m'][2]:.9f} m。重导最低 Z={v['reimport']['bounds'][0][2]:.9f} m、最高 Z={v['reimport']['bounds'][1][2]:.9f} m。
- 腹面接触中心 XY=({v['contact_center_m'][0]:.9f}, {v['contact_center_m'][1]:.9f}) m。根对象单位变换。坐标通过 GLB 原始节点世界位置、实际重导身体方向双重校核。
- 左右黑眼中心距离约 {m['BilateralEyeCenterDistance_m']:.4f} m。无独立脖颈、无手臂或耳朵，直立轮廓由头与抬起的两胸节组成。

| 部位 | X × Y × Z（m） | 垂直尺寸 / 图鉴高 |
|---|---|---:|
'''
for lab,code in parts.items():
 val=m[code]['dimensions_XYZ_m'];s+=f'| {lab} | {dims(val)} | {100*val[2]/.3:.1f}% |\n'
s+='''\n- 立绘及 HOME：上胸的黄侧环最大，下胸略小，随后腹部三个变细，故左右各五个。尾不是叶片或绒毛，而是奶黄色窄颈与上翘钝棒。额突在额前，侧面看几乎重合，不能按头顶两支直角制作。形态、材料与纹理没有随机化。
- 精修：第一稿上腹缺少明显分界，前短足在斜视悬空；改为按真实体表射线确定插入处，重新塑出腹侧柔褶。快爬测试曾在上胸前缘及胸腹急弯处发现自穿，改为按中心线弧长连续混合权重，重分布环线，并平滑相邻环的法向方向。中立鼻端使用一件带折线的可弯膜面，不拼两个彼此相切的圆球。最后依据渲染对比修正了侧颊下缘、眼位、额角色以及尾端过曝。

## 真实叠图

场景采用正交镜头，近似拟合外部原图视角；并非宣称官方图为正交。先按轮廓搜索有限范围的方位、仰角，再对最终渲染只做**平移与统一尺度**配准；未采用拉伸、图像形变或局部贴合。透明源直接取 alpha；游戏画面手动描外缘后保留真实 RGB。下表是最终图像轮廓交并比，与颜色相似度、几何精度或官方认可无等价关系。

| 参考 | 最终 IoU | 原生裁切宽 × 高 |
|---|---:|---|
'''
for n in ['art','home','pro3','proQ','pro1','pro2','proback']:
 val=o[n];s+=f"| {names[n]} | {val['silhouette_iou']:.3f} | {val['source_native_dimensions_px'][0]} × {val['source_native_dimensions_px'][1]} 像素 |\n"
s+=f'''
**剩余观察差异：** 3DS 另一侧的胸部俯仰、尾端长度投影和脸部遮挡仍有轮廓差；后方角色在原分镜里只有几十像素高。立绘的笔触/透视、HOME 光照以及 3DS 夕照不共用一套机位。保留所有差异在叠图中，不将低分辨率参考上采样成高精度设定。无官方内侧剖面或正交标尺，无法验证隐藏面的官方精确尺寸。

## 拓扑、绑定与回读

- {len(meshes)} 个闭合蒙皮部件；编辑笼 {verts:,} 顶点 / {pol:,} 面，四边面 {q:,}（{q/pol*100:.1f}%）。其余主要是收极点，喷丝吻根与终端有封口；所有闭合边检测通过。几何平滑保留非破坏性 Subdivision，贴表眼膜为直接可编辑网格。GLB {g['triangle_count']:,} 三角，{len(g['materials'])} 材质，{len(g['embedded_images'])} 张内嵌自产纹理。
- 源 {v['source_rig']['total']} 骨：{v['source_rig']['deform']} 形变（含必要 Root）、4 个可视 IK 把手、4 个 Target 机制、4 个附着 Helper；导出仅 {g['joints']} 形变骨。单顶点最多 {v['source_skin']['max_influences']} 个有效影响。源模型及实际重导的左右独立眨眼、权重、父子关系及根矩阵均验证通过。
- 6 段动作，24 fps。两侧四个短足均做 IK 开关/直接 FK 驱动实测；跳跃最高离地 {a['ground']['Jump'][1]:.3f} m。源每帧及重导每帧均计算实际变形顶点，源↔重导最大对应点偏差 **{max(v['reimport']['all_frame_max_vertex_error_m'].values()):.8f} m**。
- 所有 {a['frames']} 帧源 + {b['frames']} 帧 GLB 采用同样几何检查：胸腹、短足、额叉与吻部的非相邻三角形自穿；四足互碰、足与尾/额叉/嘴、头与尾、眼圈与叉等非相关部位相交；四个插入处保持接触且至少 {min(a['min_exposed_pad_fraction'],b['min_exposed_pad_fraction'])*100:.1f}% 的采样足表面可见。两侧均为零意外相交、零自穿、零脱离。自然连接（头胸、吻根和额角根、眼膜贴合）不等同于要求全部独立体积绝对互斥；没有物理碰撞体或布料仿真。

**交付边界：** 源与 GLB 的基础资产和绑定动作检查止于 Blender，未宣称在实际游戏引擎、碰撞系统或低端硬件中验证；未提交任何游戏接入。详数见同目录 JSON。
'''
(R/'验收.md').write_text(s)
meta={'dex':10,'name_zh':'绿毛虫','name_en':'Caterpie','form':'standard, non-shiny','height_m':.3,'scale_unit':'meter','root':'Creature.Rig','blender_forward':'-Y','blender_up':'+Z','gltf_forward':'+Z','gltf_up':'+Y','source':'model.blend','runtime':'exports/caterpie.glb','script':'scripts/build.py','review':'renders/010-绿毛虫-官方多角度对照.png','checks_passed':v['passed'],'actions':list(g['animation_channels']),'game_integrated':False,'provenance':'references/SOURCES.md','known_limitations':['Public raster reference cameras are uncalibrated.','No physical engine or game integration.']}
(D/'meta.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
