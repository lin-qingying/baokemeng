"""Summarize actual machine reports, not predicted/export parameter values."""
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1];rep=D/'reports'
def read(f):return json.loads((rep/f).read_text())
s,r,m,ov=map(read,['source.json','validation.json','measurements.json','overlay_metrics.json']);ms=s['mesh'];frames=sum(len(v) for v in r['animation_vertex_comparison'].values())
C=sum(x['cage_vertices'] for x in ms);F=sum(x['faces'] for x in ms);Q=sum(x['quads'] for x in ms);deg=sum(1 for b in s['source_bones'].values() if b['class']=='deform');ctrl=sum(1 for b in s['source_bones'].values() if b['class']=='control');mech=len(s['source_bones'])-deg-ctrl
report=f"""# 001 妙蛙种子 · 验收记录
## 制作边界
普通标准形态单模型，未向游戏工程写入。物种高度 **0.7 m**、体重 **6.9 kg** 来自日本官方图鉴。其余几何数据均为重建值；制作用图、配色与官方游戏外观核对，不等于获得模型授权或逐点还原原厂网格。
## 造型与技术结构
- 首选普通色 HOME 3D 渲染，核对宽而平的额面、短外展耳、赤红眼/浅色巩膜/竖向高光、三块不等斑、细鼻孔、露齿的薄上唇、下颌和青蓝四足。背种是闭合多瓣鳞茎，顶部向后偏，四个小尖来自同一张连续网格。没有原创装饰；不套用鹿形模板材质。
- 实看并修订了头顶和颊面高度、眼形/高光斜率、足宽、趾尖轮廓、嘴角收口、齿尖长度、肩窝权重和背种折纹。口腔暗部收在嘴角，上下唇向嘴角渐合，保留活动下颌；修正背种色对 HOME 偏亮的问题。皮肤、斑点、口腔渐色、眼睛及叶瓣色带均是独立绘制的 UV 图层。未将参考截图作为游戏皮肤。
- 躯干、四个腿根、指掌足底为一张连续四肢笼；耳朵从头顶开孔原位长出。上下颌环线形成真实后缩口腔，内侧舌面和两枚上颚牙可随头颌运动。前脚和后脚各三枚独立浅色小爪，后方无尾。
## 来源级别和真实差异
- 公开立绘和 HOME 都是前斜角，不是正交三视图。front 为自建模型水平正面；与 Pokémon GO 实机闭口正面相配时另用俯视正交相机。HOME 的开口表情与 GO/授权手办闭口不同。
- XY 动画的后斜轮廓可见背斑及腿位，但原始只有约 50 像素；Bandai 补充了左右侧、后与前斜的实体转台摄影。授权手办的种更宽厚、躯干更紧凑，和 HOME 的五官比例有差异。因此不为追同一个实体视图而破坏主要游戏渲染的头脸关系。
- 配准仅等比缩放、按不透明框居中，无非等比拉伸、透视扭曲或镜像。下表 IoU 是叠图交集/并集的**描述指标**，不是吻合或官方认证阈值。纯 90° / 180° 的同一游戏中立、精确相机正交稿未取得。不能宣称四张同源正交稿已经验收通过。

|实际参照方向 | 使用的参照文件 | 自建渲染 | 剪影 IoU |
|---|---|---|---:|
"""
for name,v in ov.items():report+=f"|{name}|{v['reference']}|{v['own']}|{v['silhouette_iou']:.3f}|\n"
report+=f"""
## 笼子、尺寸、蒙皮与回读
- 源模型 {len(ms)} 个网格，{C:,} 笼点、{F:,} 面，其中 {Q:,} 四边面（{100*Q/F:.1f}%）。头、躯干/四肢、种、牙和爪保留 Catmull–Clark 细分；眼部是顺脸面的薄片及闭睑线，因此只有眼部有预期的开边，其余身体片全部是闭合表面。细分在骨架前，不破坏笼子。
- 源 {len(s['source_bones'])} 骨＝{deg} 形变/层级 + {ctrl} 动画控制（四足 IK 与四个 Pole）+ {mech} 机制 Target。未另加无用途的辅助纯骨，Pole 与机制目标归在辅助/极向集合。Root 传递整体运动，不伪造 Root 的顶点权。肩窝环线使用连续权重。
- GLB 回读：{r['glb_node_counts']['skinned_meshes']} 蒙皮网格、{r['glb_skin_joints']} 关节、一枚骨架容器；{r['exported_triangles']:,} 三角面，回读含 UV / 法线断点的顶点 {r['exported_vertices']:,}。运行时最多 {r['reimport_influences_max']} 骨/顶点，权重和最大偏离 {r['reimport_weight_max_error']:.2e}。{len(r['gltf_materials'])} 种材质、{len(r['embedded_images'])} 张内嵌 PNG。没有灯光、镜头、参考或 IK/极向/机制控制。Blender 导入器会为有 morph 的眼板自行生成导入容器，不是文件夹带的模型/控制器。
- 源根矩阵和 GLB 骨架为单位；脚底四个承重平面中心平均为原点，均落在零平面浮点容差内。回读 X×Y×Z = {' × '.join(f'{n:.6f}' for n in r['dimensions_xyz_m'])} m；从地面到最高尖的实测为 {r['dimensions_xyz_m'][2]:.8f} m，最低 z={r['reimport_bbox_m'][0][2]:.2e} m。GLB 原始坐标：眼部轴向在种前，冠尖 Y≈0.7、足底 Y≈0；回读 Blender 为 −Y 前、+Z 上。
- GLB 六个动作实测遍历总计 **{frames} 帧**；每帧对每个重新导入的已形变网格顶点寻找源工程同部件最近顶点，另检查中立帧、骨层级与蒙皮。所有帧最大顶点集合偏差 **{r['max_skin_geometry_delta_m']*1e6:.2f} µm**。这里比较的是曲面顶点集合，不是假设导出后顶点编号保持不变。眼睑 morph 也计入对比。六个动作各有 3 张固定镜头实渲。
- 四条 IK 各将脚端实际移动约 0.049 m；切回 FK 后同一目标位移失效（误差见 source.json），直接转近端骨使脚端移动约 0.066 m。动作测试包含交替足、腾空、前冲和后仰，不等同游戏内碰撞/步频和根运动调校。
## 成品测量（m，XYZ＝宽、深、高）
按顶点组权重 ≥0.5 划分身体区，环线过渡边界不是生理骨骼端点；左眼板含透明外缘，不代表可见眼球直径。原始设计尺寸与成品差异以本表为准。
|部位|宽 × 深 × 高|
|---|---|
"""
for name,label in [('core_skin_at_least_half_trunk_weight','主躯干'),('skull_at_least_half_head_or_jaw_weight','头/颌'),('left_ear_at_least_half_ear_weight','左耳'),('seed','背种'),('fore_limb_L_weighted','左前足及腿根'),('hind_limb_L_weighted','左后足及腿根')]:report+=f"|{label}|{' × '.join(f'{x:.3f}' for x in m[name]['size_xyz_m'])}|\n"
if (rep/'image_roundtrip.json').exists():
 imr=read('image_roundtrip.json');report+=f"\n## 材质实渲回读\n同灯、同机位、同采样种子分别渲染冷启动源文件及导入的 GLB。轮廓 IoU={imr['alpha_mask_iou']:.4f}，共有不透明区域 {imr['opaque_common_pixels']:,} 像素，各 sRGB 通道平均绝对差 {imr['mean_absolute_srgb_8bit_channels']:.2f}/255。原始图见 renders/roundtrip_source.png、roundtrip_glb.png。\n"
if (rep/'palette.json').exists():
 pal=read('palette.json');report+='\n## 参考配色实采\n按同一筛选规则分别量取透明背景图中的可见青绿色皮肤与绿色背种，统计 RGB 中位数。数字会受光照影响，不是官方公布材质值。\n';report+='\n'.join(f"- {n}：皮肤 {v['skin_median_rgb']}，背种 {v['seed_median_rgb']}。" for n,v in pal.items())+'\n'
report+="\n## 状态\n模型、可编辑绑定、六动作与 GLB 回读已交付。公开参考已实际对照，多角度剩余公差见图；未获官方同源精确正交资料，不标为全项外观认证，也未游戏接入。\n"
(rep/'review.md').write_text(report)
meta={'national_dex':1,'name_zh':'妙蛙种子','name_en':'Bulbasaur','standard_form':True,'pokedex_height_m':.7,'pokedex_mass_kg':6.9,'template':'01_四足兽形 (technical conventions only)','source':'model.blend','runtime':'exports/bulbasaur_deform.glb','software':'Blender 4.3.2','forward_blender':'-Y','up_blender':'+Z','runtime_forward':'+Z','runtime_up':'+Y','mesh_count':len(ms),'cage_vertices':C,'cage_faces':F,'quad_faces':Q,'runtime_triangles':r['exported_triangles'],'deform_bones':deg,'control_bones':ctrl,'mechanism_bones':mech,'clips':list(r['clip_seconds']),'compared_frames':frames,'max_skin_geometry_delta_m':r['max_skin_geometry_delta_m'],'reimport_pass':r['pass'],'game_integration':False,'reference_limit':'No same-title calibrated orthographic front/side/rear/45 sheets; GO/HOME/XY and licensed Bandai photos are distinguished.'}
(D/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
