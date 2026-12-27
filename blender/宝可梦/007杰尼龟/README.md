# 007 杰尼龟 / Squirtle

普通形态，一套标准体。官方图鉴身高 **0.5 m**、体重 **9 kg**。模型脚底中心位于原点；Blender -Y 向前、+Z 向上，导出 +Z 向前、+Y 向上。未修改或接入游戏。

- [官方参考、模型与真实轮廓叠图](renders/comparison.png) · [中立四视图](renders/turnaround.webp) · [动作抽查](renders/actions.webp) · [GLB 回读五官](renders/face-roundtrip.webp)
- [美术依据](references/README.md) · [建模前目标](reports/proportion-plan.md) · [制作/验收说明](reports/validation.md)
- **model.blend**：Blender 4.3.2。打开是中立姿态；模型集合下保留分件编辑笼、细分、权重；观察灯、摄影机、隐藏图像与控件不进 GLB。可直接在 Action Editor 选 Idle、Walk、Run、Jump、Attack 或 Hit（24 fps）。
- **exports/squirtle.glb**：一个标准形变骨架、六段动作、双眼眨眼 morph，以及内嵌的眼、前腹甲、背甲、卷尾图案。
- **控制**：Creature.Rig 自定义属性 ik_fk=1 为 IK、0 为 FK。IK.Arm/Leg.L/R 调腕、踝，Pole 调肘膝方向；Target 承接端部位置与旋向。blink_L、blink_R 独立控制左右眼睑，Eye.L/R 可分别调整眼片；Jaw 带动颌与内口袋，Shell 为刚性腹背甲，Tail.01–05 控制卷尾弯摆。
- **结构**：身体不使用游戏网格或贴图。硬壳、活动肢体、眼片的分件为有意设计；肢体近端埋在甲壳内而非外露处硬拼。Shell 网格将腹甲、绕身白缘及背甲连成单个实体；吻部上、下唇和内部口腔使用同一连续编辑笼。短指、短趾与肢端共用网格；卷尾是鼓起的实心体，侧面有绷紧的回卷线，不是穿孔弹簧。
- **模板技术依据**：02_两足兽形的两足两臂控制约定＋08_甲壳龟形的腹/背甲分工。仅复用命名、控制方向和工程手法，没有模板珠宝、台座、示例配色等。
- **局限**：官方未给出内外结构、镜头标定或各部位厘米数。3DS 附属静帧较小、不同代游戏/立绘姿态不同。叠图是近似角度的真实观察，不宣称官方原模或严格复刻。小型面部薄片是开放表面；未做目标引擎驱动、移动端帧率或 LOD 验收。

## 可重建
在本目录执行（Blender 4.3.x；系统 Python 需要 Pillow、NumPy、SciPy；图版生成需中文字体或通过 CJK_FONT、CJK_BOLD_FONT 指定）。不联网、不写 game/，不依赖共享模板或其他编号。示例均在当前目录自包含：
```sh
python scripts/paint.py
blender -b -t 2 --python-exit-code 2 --python scripts/build.py
blender -b model.blend -t 2 --python-exit-code 2 --python scripts/export.py
for name in verify topology clearance sockets pose_solid measure; do
  blender -b model.blend -t 2 --python-exit-code 2 --python scripts/$name.py
done
CHECK_GLB=1 blender -b -t 2 --python-exit-code 2 --python scripts/clearance.py
CHECK_GLB=1 blender -b -t 2 --python-exit-code 2 --python scripts/sockets.py
blender -b model.blend -t 2 --python-exit-code 2 --python scripts/render.py
blender -b -t 2 --python-exit-code 2 --python scripts/face_roundtrip.py
python scripts/appearance.py
python scripts/boards.py
python scripts/report.py
```
构建脚本保留六段未经破坏的动画作者数据。导出脚本只在临时内存场景中逐帧烘焙、剔除控件并落实修改器，不修改源工程；读取的真实 GLB 与源中立、动作都作量化比较。动画验证只是此物种的基础覆盖，并非完整游戏战斗动画库。
