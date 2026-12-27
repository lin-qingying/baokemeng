# #006 喷火龙 · Charizard

普通喷火龙，火／飞行。**V2 头颈、冠角与前臂定向形态修订。****标准高度 1.700 m，正面 −Y，脚底为 Z=0，根对象单位变换。** 不含超进化、超极巨化或额外配色；未写入或接入游戏。

[官方立绘与三维参考对照](renders/official-comparison.png) · [同一 3DS 实机转台四向叠图](renders/game-turntable.png) · [中立形态与眨眼](renders/anatomy.webp) · [七套动作](renders/motion.webp) · [V1/V2 头颈胸比例定向修订](renders/head-neck-review.webp)

## 打开和摆姿

- Blender 4.3 打开 **model.blend**：米制、一个 Creature.Rig、五个制作分组，独立审查相机、灯光和隐藏参考图。编辑器保留低模笼、细分、蒙皮以及形变骨、控制骨、机制目标和极向辅助。材质预览可见两张随工程打包、自行绘制的腹斑／尾焰贴图。
- 躯干、后脑与吻、四肢根和尾在同一闭合笼上；上下颌独立。翼膜是有厚度的闭合四边面皮，前蓝绿、后橙；前缘和翼指折线属于翼膜本体。尾部八节与尾焰可分开控制。
- `Creature.Rig["ik_fk"]=1` 为默认 IK：双臂、双腿、双翼腕各有一套 IK / Target / Pole。平移圆环控制末端，转动圆环设定末端朝向，菱形极向控制肘、膝或翼肘。设为 0 后直接转动形变骨即为 FK。躯干、颈头、颌、尾、翼指均可独立摆姿；后角随头。Eye.L/R 操作视线；Lid.L/R 沿眼睑收拢并略向内压住眼白，见 Idle F26；Jaw 转动下颌和舌头。控制环只在制作版里。
- Action Editor 可选 Idle、Walk、Run、Jump、Attack、Hit、WingFold（含收翼后重新张翼）。都是形变测试动作，不是游戏控制器。
- **exports/charizard.glb** 是从临时副本导出的运行版：只留模型、形变骨、嵌入式材质／图片、烘焙后的动作。没有相机、灯光、参考图、控制器、极向或机制骨。

## 验证材料

[历次造型修正及对照差异](reports/visual-review.md)。

- [制作前比例目标](reports/proportion-plan.md) 与 [最终几何、骨长测量](reports/proportions.json)。除官方身高／体重外，分部比例均为对图像的独立重建，不是公开官方网格坐标。
- [拓扑、蒙皮、骨架和 IK/FK 实测](reports/source.json)；[逐帧身体与附肢穿插](reports/animation-clearance.json)；[连续主体和双翼逐帧自穿插、双脚地面记录](reports/self-contact.json)。
- [GLB 完全重新导入](reports/roundtrip.json) 检查总高、坐标、材质贴图、形变骨层级与权重，并对各动作的骨位置取样；[游戏网格形变复查](reports/deform-roundtrip.json) 对躯体、双翼、眼睑相关几何、瞳孔、颌舌、尾焰、爪尖等比较源工程和回读 GLB 的实际顶点位置（双向最近点），而非只查动作名。
- [真实图源](references/sources.md) 和 [叠图参数](reports/silhouette-registration.json)。比较摆姿只运用模型的骨架；每对图允许等比缩放和平移，不拉伸、镜像或透视扭曲。有意把官方提供的画面与第三方录制／镜像、授权商品实物分开标识。
- 全部碰撞检查仅保证报告所列部位／动作的整数帧，自作的尾焰是三维分层色域，不会逐像素等同实机的动态火焰效果。官方未公开镜头内参、三维网格及逐部位尺寸，叠图指标不是“官方还原率”。未承诺对任意极端姿态零穿插。

## 从脚本重建

使用 Blender 4.3.x、NumPy、SciPy；叠图脚本另需 Pillow 以及 CJK 字体。先进入本目录。以下操作只需随资产提供的原始参考，不需要下载游戏模型或音视频。

```bash
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
for stage in export verify shapes_roundtrip audit selfcheck proportions neutral previews pro_pose; do
  blender -b -t 2 model.blend --python-exit-code 1 -P scripts/$stage.py || exit 1
done
python3 scripts/pro_refs.py
python3 scripts/plates.py
python3 scripts/head_neck_evidence.py
python3 scripts/seal.py
```

临时渲染和数值取样放在资产目录旁边的 tmp/，不随成品入库。skin_limit.py 使用同工程中通用的细分后四权重截取技术节点；网格、材料、尾焰与全部姿态针对普通喷火龙独立重建。[机器可读清单与校验和](meta.json)。
