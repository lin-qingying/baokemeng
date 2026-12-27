# #005 火恐龙 / Charmeleon

标准形态，普通色。官方图鉴 **1.1 m / 19.0 kg**。独立建模，不含官方游戏网格/贴图，不向 game/ 写入或接入引擎。[造型比例](reports/proportions.md) · [图源和实际取帧](references/README.md)。

| 文件 | 用途 |
|---|---|
| [model.blend](model.blend) | Blender 4.3.2、米制，可编辑源工程，保存于中立姿态。 |
| [exports/charmeleon.glb](exports/charmeleon.glb) | 运行骨架、网格、材质、内嵌新作色图和六动作；不含相机、参考图、控制器及编辑辅助件。 |
| [多角度实图＋叠图](renders/comparison.png) | 原图、模型、50% 叠合、轮廓差；包含同一 3DS 游戏转台四个角度。 |
| [模型四视](renders/turnaround.webp) · [实机面部](renders/game-detail.webp) · [六动作](renders/motion.webp) | 中立正交、游戏内图鉴近照、实际约束动作双帧检查。 |

## 编辑

- 模型有五个标准子集合；骨架 Creature.Rig 中立零位置/零旋转/单位缩放。脚底中心为原点；Blender 正面 −Y、上 +Z，glTF 正面 +Z、上 +Y。
- 取 02_两足兽形的四肢分链、模板 IK/FK 与骨集合约定；重建身体、吻部、后颅角、四肢、尾部的连续低模环线，保留非破坏细分。爪鞘、眼色、鼻孔等有独立接口；没有模板饰片、宝石、鳞片和绒毛。
- 骨架自定义属性 ik_fk = 1 使用 IK 圆环；0 改为 FK。四个 IK.* 控制掌和足；六号辅助集合默认隐藏，打开后移动 Pole.* 调节肘膝弯曲面，Target.* 是机制目标。头、颌、6 节尾、焰基/焰尖可独立 FK；眼骨用于小幅朝向，blink_L、blink_R 控制各自闭眼形变。开颌时露出内口折面和齿。
- 动作编辑器可选 Idle、Walk、Run、Jump、Attack、Hit；24 fps。编辑动作保留 IK 和面部参数；导出在临时副本中逐帧烘焙实际形变骨姿态和眨眼，源工程不会被导出用精简骨架覆盖。

## 复现

从本目录执行。系统 Python 需 Pillow、NumPy（仅重提取 3DS 参考才需 SciPy）；Blender 自带 Python 和 NumPy。公开图片已保存；构建无需联网。

    python3 scripts/paint.py
    blender -b -t 2 --python-exit-code 1 -P scripts/build.py
    blender -b model.blend -t 2 --python-exit-code 1 -P scripts/export.py
    for p in verify measure topology clearance motion_folds runtime_motion_check; do
      blender -b model.blend -t 2 --python-exit-code 1 -P scripts/$p.py || exit 1
    done
    blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render.py
    blender -b model.blend -t 2 --python-exit-code 1 -P scripts/match_views.py
    blender -b model.blend -t 2 --python-exit-code 1 -P scripts/facial_review.py
    python3 scripts/boards.py
    python3 scripts/meta_report.py

## 已检与边界

- 4,778 / 4,894 个编辑笼面为四边面（97.6%）；最终 37,036 三角面，36 个运行网格，41 制作骨 / 29 运行骨。身体和尾焰分别为连续、闭合外皮。全部导出关节/权重合法，不超过 4 个有效影响。源文件保留四个 IK 控制器、四个机制目标、四个极向辅助；它们均不在 GLB。
- [真实导出与重导入](reports/verification.json)：脚底在零，回读总高约 1.0999998 m。59 项检查通过；31 个动作验证时刻的最大对应顶点差约 **0.0057 mm**；独立单眼闭合时另一眼不动。根、坐标轴、蒙皮、贴图、材质、骨层级及六动作均回读。
- [动态交叉验证](reports/runtime_motion.json)：六动作共 196 整帧，加相邻帧中点，共 386 个姿态；源和 GLB 回读各测一遍。两条完整皮面（身体、火）自交为零；跨区检验手/爪与躯干、腿和近端尾、尾焰与躯干、腿、前臂、手指和爪。源全部整帧另检验支撑脚和跳跃。初稿走/跑时胯内侧曾折返，已按姿态修整笼和权重。牙与闭合口内、指爪接缝、焰基尾尖是有意连接，不作为穿模。
- [比例](reports/proportions.md) 和 [轮廓覆盖](reports/overlay.json) 保留不同年代游戏相机、动作、火焰的差异；同作四向实图不是精确标定的正交蓝图。六动作是绑定验收动作，不是最终玩法动画库。未验证引擎接入、任意极端姿态、移动端性能或多档 LOD。
