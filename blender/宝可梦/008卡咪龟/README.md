# 008 卡咪龟 · Wartortle（V2 实体重建）

**标准体型，1.000 m。** 独立重建：灰蓝色龟身、双侧羽形绒耳、棕色背甲及翻起的浅色壳缘、两枚上颌牙、三个圆实有槽的脚趾，以及**一个基部、同一条骨链的双卷云尾**。无原创饰件、毛皮噪声、游戏模型或官方 UV/纹理。角色/IP 及校对参考不因模型重建而转移授权。

![官方图鉴和实机对照](renders/官方形象多角度叠图.png)

- **看造型：** [标准四视图](renders/标准四视图.webp)、[官方立绘＋多来源逐角叠图](renders/官方形象多角度叠图.png)、[眼睑 / 颌 / 云尾近景](renders/眼睑口腔卷尾局部.webp)、[蹼掌与三趾近景](renders/蹼掌三趾局部对照.webp)、[旧版与新版同机位](renders/旧版新版同机位对照.webp)、[历代普通色](renders/普通色历代形象对照.webp)、[比例和偏差](reports/proportions.md)。
- **看动作：** [六组双帧](renders/六类动作逐帧检查.webp)。源文件在姿势模式下可通过动作编辑器选择 Idle / Walk / Run / Jump / Attack / Hit。左右眨眼用 `blink_L/R`，左右眼骨独立；Head / Jaw 分别负责颅体与嘴，双耳各三段、尾五段。四肢 `ik_fk=1` 以 IK 控制，`0` 时直接 FK 操作形变骨。
- **用文件：** [model.blend](model.blend) 为完整可编辑源；[exports/wartortle.glb](exports/wartortle.glb) 仅标准运行时模型。相机/灯光/参考只在源工程；运行时图像全部嵌入。**未修改 game/，未接入游戏。**

## 技术规格

| 项目 | 实测 |
|--|--|
| 根 / 单位 | Creature.Rig 单位变换，脚底中心原点，METRIC 1:1，Blender −Y/+Z；glTF +Z/+Y |
| 中立包围盒 | 0.785 × 0.866 × 1.000 m；最低 Z -0.00000020 m；最高 Z 1.00000024 m（GLB 独立重新导入） |
| 编辑笼 | 24 网格；13,972 顶点；13,236 面，其中 13,088 四边面（98.9%）；主要体块保留一级非破坏细分 |
| 骨架 | 源 45 骨，33 个运行时层级关节；4 IK 操作控制、4 Target 机制、4 Pole 辅助，均不导出；Root/Spine 等必要躯干父骨保留 |
| 蒙皮和材质 | 每顶点最多 2 个有效权重；12 材质；5 张自产内嵌色图；2 个独立闭眼形态键 |
| 导出 | 105,104 三角；24 fps 原动作，48 fps 实际烘焙，同一时长；六动作 196 个整数帧与 190 个半帧；重导入与源模型逐网格顶点匹配最大误差 0.000000739 m |
| 结构审查 | 源逐时刻 BVH 对 153 个闭合组件配对检查固定解剖附着区域、禁入交错与 19 个必须保持的接点；所有变形实体非相邻面自交、边长伸缩、五官表面距离、脚底均核验。全部 386 时刻通过；GLB 实测对应顶点逐时刻核对。不是连续时间数学证明。 |

## 重建与复核

环境：Blender 4.3.2，Python 3、Pillow、NumPy、SciPy；在本目录运行。技术组织参照公共 **02 两足兽形**（骨集合、默认 IK/FK 方向等）和 **08 甲壳龟形**（双甲及壳缘组织）；不引入模板的外形或示例装饰。照片仅用于观察，没有用作模型表面材质。

```sh
python3 scripts/paint.py
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
for task in topology export verify survey contacts compare_clearance; do
  blender -b model.blend -t 2 --python-exit-code 1 -P scripts/$task.py || exit 1
done
mkdir -p .cache-render .cache-v2-raw
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/details.py
DEST=.cache-v2-raw blender -b model.blend -t 2 --python-exit-code 1 -P scripts/quick_raw.py
# V1 使用仓库此前冻结的 V1 model.blend；按 quick_raw.py 同机位实渲到 V1_RAW。
V1_RAW=/path/to/frozen-v1-renders V2_RAW=.cache-v2-raw python3 scripts/boards.py
python3 scripts/package_reports.py
```

用 `reports/comparison_poses.json` 中的固定记录重建参考机位和姿势，不用重新寻找相机；可选 `scripts/posefit.py` 根据来源剪影在限定范围内重新估计。标准四视图为无调姿的 0/90/180/45° 正交；实机校对角度是估计，不是任天堂官方四视蓝图。受限于旧3DS样图透视、站姿与尾部遮挡，羽形末端、掌趾与云尾外缘仍可见小范围差异；未经官方权利方确认，不宣称精确复制。没有在目标游戏或目标硬件上测性能，未制作减面 LOD。报告 [源和重导入](reports/verification.json)、[拓扑](reports/topology.json)、[动画检查](reports/contact_validation.json)、[展示姿势](reports/presentation_clearance.json)、[参考来源](references/README.md)。
