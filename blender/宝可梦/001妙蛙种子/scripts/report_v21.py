"""Generate final honest V2.1 review from actual source/GLB scans and visual landmark observations."""
import json,collections
from pathlib import Path
D=Path(__file__).resolve().parents[1];P=D/'reports'
def j(n):return json.loads((P/n).read_text())
s,v,m,pre,a,b,pal,ov,im,land,compact,clean=[j(n) for n in ('source.json','validation.json','measurements.json','precise_before_detail.json','full_intersections_source.json','full_intersections_glb.json','palette.json','overlay_metrics.json','image_roundtrip.json','visual_landmarks.json','compact_refinement.json','valence_cleanup.json')]
old=sum(len(h) for h in pre.values());oldframes=sum(bool(h) for h in pre.values());oldtypes=collections.Counter(h['type'] for hs in pre.values() for h in hs);maximum=max(h['extent'] for hs in pre.values() for h in hs)
def counts(obj):
 h=[p for x in obj['frames'].values() for p in x['hits']]
 return len(obj['frames']),sum(x['candidates'] for x in obj['frames'].values()),collections.Counter(x['type'] for x in h)
S=counts(a);G=counts(b)
assert v['pass'] and v['reimport_influences_max']<=4
assert S[0]==143 and G[0]==143
assert S[1]==0 and G[1]==0, ('unresolved narrow phase hits',S,G)
assert not any(q['non_two_face_edges'] for q in a['topology'].values())
assert not any(q['non_two_face_edges'] for q in b['topology'].values())
fixed=j('fixed_triangulation.json');top=j('topology_roundtrip.json');assert fixed['source_modifier_check']['exact_invariant_triangle_sets'] and top['pass']
verts=sum(q['cage_vertices'] for q in s['mesh']);faces=sum(q['faces'] for q in s['mesh']);quads=sum(q['quads'] for q in s['mesh'])
report=f"""# 001 妙蛙种子 V2.1 · 二次美术返工及全量交叉复验
**技术门禁通过；官方外观需独立人工审核。** 保留 V1、V2 旧工程和提交历史。本次仍只制作普通标准形态，不修改模板、不接入游戏、不提取官方游戏网格、纹理、骨骼或动画。
## V2 问题与 V2.1 实际结构修正
1. HOME 大图逐项检查：官方实际虹膜为红色圆润部分、深色内缘与眼周线、白色细竖长高光；不添加参考不显示的纯黑中央圆瞳。V2.1重画较短眼白楔、圆虹膜与深色轮廓，重新将双眼可动片及Blink形态贴合新头颅。
2. 上下颌笼逐区实际形变：缩短过宽的矩形侧颊、笑口两侧上抬并收窄、压薄悬垂下颏，额顶保留圆弧，两耳尖先抬起又依真实近角回收过高的初稿。牙与眼片跟随新位置。
3. 前掌重新收窄接地周边、丰富上部圆实肉量及侧部肩根，而非换灯掩盖圆柱。按实际同高近角读数，V2.1紧凑阶段进一步降低吻面最多约19mm，肩体最多约8mm，先不动种最高点。身体纵向尺寸烘焙约0.975、横向约1.025，并重定位真实关节/极向；由于3DS近侧比例已相近，没有依据把身体大幅缩短。下方为实际最终帧读数而非单张参考臆测。
4. 背种由平底变为真实凸瓣和凹槽，侧后外缘收圆而中下瓣更饱满；保持普通官方形象的叶瓣大小关系，无原创饰件。同时删除自适应四边面配对后的二价退化顶点（共 {clean['valence_two_vertices_removed']+1}），避免细分/三角化出现四个面共用同一斜边。实际源笼和运行时所有闭合网格的边均两面，非仅检查Blender外观。
5. 源工程材质保留独立创作的皮肤颜色烘焙UV、种与眼图层，未复用官方游戏贴图。全部结构改变在可编辑笼中真实存在，不靠相机、透视、灯光或新增细分掩盖。
## 官方多角度来源边界
同一任天堂3DS《Pokédex 3D Pro》实际玩家旋转画面：近正5秒、近侧8秒、近背仰视11秒、75%公开预览前斜，另查31张真实逐秒静态分镜及三张较清晰视频缩略帧；HOME、官方图鉴立绘、Pokémon Database历代普通色图与Bandai授权实体摄影作为交叉资料。全部来源及原始裁边坐标记录在 references。3DS日落光、树背景与UI遮挡造成边缘/脚底不确定，背面仰拍并非官方正交工程图，近似相机只用于比较且不镜像、不拉伸。授权实体照片不当作官方游戏精确视角。
## V2.1 同高近角量测与残差
HOME 图归一高度450px，读数约±5px；V2旧候选和V2.1是相同参数冷打开渲染，HOME不是标定相机。3DS侧图以真实mask尺寸比值记录，不为满足结果改变画幅。
|地标|HOME/3DS实际参考|V2|V2.1 最终|说明|
|---|---:|---:|---:|---|
"""
for t in land['landmarks']:report+=f"|{t['name']}|{t['home']}|{t['v2']}|{t['final']}|{t['note']}|\n"
report+="\n残差：官方HOME肩颈外轮廓仍更软圆，近侧身形略有姿态/投影与造型区别；后侧种的可见下缘没有逐像素相同；精确中立正交同一游戏图仍未取得。不得以叠图重合率或技术通过替代人工造型审核。\n"
report+="\n## 原V2确切动态问题：不是数值误报\n"
report+=f"原V2的 {oldframes} 个动作帧共 {old} 对BVH非相邻面候选；独立双精度三角形平面交线窄相位逐对认定 {dict(oldtypes)}，最大真实内部交线 {maximum*1000:.4f} mm。没有把这些归为数值误报或可允许接触。明细记录在 precise_before_detail.json。\n"
for n in ('Walk','Run','Jump','Attack','Hit'):
 hs=[q for k,h in pre.items() if k.startswith(n+':') for q in h]
 if hs:report+=f"- {n}: {len(hs)} 对内部交线，最大 {max(q['extent'] for q in hs)*1000:.4f} mm。\n"
report+="\n根因实修：原V2轴向Neck权重泄漏至后腿内缘，颈/肩/腰的皮肤权重在相邻笼面突变。改为相邻轴骨2权分段连续场、相邻肢骨平缓过渡，并在真实交线三顶点邻域局部等化蒙皮。大范围权重平台和过宽局部修补曾导致交叉转移，均明确撤回；最终仅对紧凑改型后集中在Run3/4的最后两个部位移动实际笼面（最大1.8mm），前脚内部小部分12顶点统一局部支持、仅32点受限并平滑回原权重。各步数据见 patch_*、local_weight_*、micro_*。未缩短、删除或替换任何动作；仍是相同六类既定轨迹。\n"
report+="\n动态交叉修复局部证据板为原V2至V2.1未改变顶点编号的阶段，真实面片在同帧三顶点ID及同方向局部三维投影；紧凑比例和退化顶点移除发生在这之后，所以最终体表不冒称沿用旧三角编号。最终全源与GLB交叉扫描独立证明如下。\n"
report+=f"""
## 最终闭合源与独立GLB：实际全143帧双重交叉扫描
- 固定三角连接是实际必要修复：旧Blender四边面随姿态切对角线无交线，但旧GLB固定三角产生8对真实交线。对全部 {fixed['evaluated_quad_count']:,} 个细分后四边面和两条可能对角线，在143实际姿态枚举候选，建立 {fixed['forbidden_combinations']} 个禁止组合（涉及 {fixed['affected_faces']} 面）；2-SAT解存在，仅 {len(fixed['alternate_faces'])} 面采用另一条对角线。选择跨全轨迹固定，不按帧变化、无单独GLB修改。源保留Subsurf→固定三角Geometry Nodes→Armature非破坏栈，实际三角集合与求解结果完全一致；运行时按同栈烘焙。冷开源/真实GLB按休息顶点位置对应后，{top['source_triangles']:,} 个三角缺失 {top['triangles_missing']}、额外 {top['triangles_extra']}、绕序差 {top['orientation_missing']}。
|检查|Blender源|重新导入GLB|
|---|---:|---:|
|标准中立+实际每一动作帧|{S[0]}|{G[0]}|
|独立闭合皮肤/种/牙/十二足爪网格|{a['closed_mesh_count']}|{b['closed_mesh_count']}|
|BVH非相邻面候选总数|{S[1]}|{G[1]}|
|真实窄相位内部交线|0|0|
|闭合网格三角边非双面|0|0|
|GLB UV拆点实际最大对应位置差|不适用|{b['maximum_uv_split_pose_gap_m']*1e6:.4f} µm|

检查扫描全部143帧（中立+Idle33、Walk25、Run17、Jump25、Attack25、Hit17），不只抽最大动作姿态；每个闭合网格独立建立实际变形三角BVH、排除共享顶点的相邻面，再以双精度三角平面交线判定真正内部跨越、边缘接触、分离/数值候选，ε=1e-8m。最终二者均零候选。GLB实际导入后按同一休息位置≤0.2µm合并UV/法线拆点逻辑索引、验实际变形重复点差，未以源三角替代运行时。主体源三角 {a['topology']['Body | watertight head neck and limbs']['triangles']:,}；GLB同部件对应逻辑点数量、边闭合性实测一致。
边界：眼睑片是有意开放的透明贴合形态键；牙/爪插入皮肤、种与背着床是设计连接，因此并不把不同闭合对象间的着床接触或眼睑贴合判为主体自身穿插。报告不宣称引擎碰撞、极端未测试姿态或所有对象间体积完全不接触。

## 其它最终技术复验
- 单标准模型、源 {len(s['mesh'])} 蒙皮网格、{verts:,} 笼点、{faces:,} 面其中 {quads:,} 四边面（{quads/faces:.1%}），非破坏 Subsurf、完整 Creature.Rig 39骨（27形变/8控制/4机制），运行时只含27形变骨和 {v['exported_triangles']:,} 三角面。眼部独立Morph、双耳、颌和种控制；四足IK/FK真实位移、眨眼独立测试均见JSON。
- 根节点单位变换、脚底中心平均原点，正确 -Y/+Z 到 glTF +Z/+Y。实际宽深高 {' × '.join(f'{x:.6f}' for x in v['dimensions_xyz_m'])} m，0.700 m 官方高度、最低Z {v['reimport_bbox_m'][0][2]:.3e} m。
- 冷打开源与GLB真实142动作帧逐网格顶点集合比较：最大误差 {v['max_skin_geometry_delta_m']*1e6:.3f}µm、权重和误差 {v['reimport_weight_max_error']:.2e}、最多4权。材质冷打开同机位像素差 {im['mean_absolute_srgb_8bit_channels']:.5f}/255，alpha轮廓IoU {im['alpha_mask_iou']:.6f}，均不是美术得分。
- 图鉴物种普通形态身高0.700m、体重6.9kg；其它尺寸均为作者测量，不是官方公制原厂尺寸。
## 覆盖和结论
实际官方来源、前后图和局部交线证据齐全，V2.1已通过所列技术门禁，独立美术审核由根代理/用户作出。未自行推送或输入game/，也未添加原创风格。
"""
(P/'review.md').write_text(report)
meta=json.loads((D/'meta.json').read_text());meta.update({'revision':'V2.1-compact','status':'technical-gates-passed-awaiting-art-review','source_self_intersection_frames':143,'runtime_self_intersection_frames':143,'source_nonadjacent_triangle_candidates':0,'runtime_nonadjacent_triangle_candidates':0,'mesh_count':len(s['mesh']),'cage_vertices':verts,'cage_faces':faces,'quad_faces':quads,'runtime_triangles':v['exported_triangles'],'compared_frames':142,'max_skin_geometry_delta_m':v['max_skin_geometry_delta_m'],'reimport_pass':True,'rest_self_intersection_candidates':0,'worst_animated_overlap_candidates':0})
(D/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
