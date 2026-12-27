# 妙蛙草 · 0002 · V2.1 精修

标准常态、正常色。基于官方角色重建的单只资产；不是官方游戏网格或贴图。**工程、绑定、尺寸、GLB 回读及六段变形测试均已通过；另取同一《Pokédex 3D Pro》转台录制的前、侧、背和斜前实际分镜，记录局部返工及同机位前后变化；它们并非标定正交。美术复审核准仍由使用方决定。没有写入或接入游戏。**

![官方参考与本模型视图、叠图](renders/002-妙蛙草-官方多角度对照.png)

## 打开与使用
- 源：`model.blend`（Blender 4.3.2）。根 `Creature.Rig` 位于足底中心；米制，-Y 正面，+Z 向上。独立标准形态，不依赖外置模型、贴图、插件或游戏项目才能打开。
- 运行时：`exports/ivysaur.glb`，实测 1.00000032 m；Y 向上、+Z 为正面。仅模型、形变骨、材质、内嵌自制贴图及六条动作。
- 绑定与摆姿：选择 `Creature.Rig`，打开骨架叠加显示。默认 `ik_fk=1`：平移 `IK.Fore/Hind.L/R`，调 `Pole.*` 改屈曲方向；`ik_fk=0` 转为直接 FK。脚踝跟随目标朝向，`Target.*` 仅传递目标，不导出。唇、耳、花苞、每片叶的两节链可独立控制。自定义属性 `blink_L` / `blink_R` 控制曲面眼睑；源与 GLB 均保留左右眨眼形态键。
- 在 Action Editor 选择 Idle、Walk、Run、Jump、Attack 或 Hit。源工程保存为中立位，无活动片段。姿势与渲染见 [六动作接触表](renders/002-妙蛙草-六动作检查.png)。
- [五官实测](renders/002-妙蛙草-五官精修实测.png) · [R10→V2.1 同机位对照](renders/002-妙蛙草-返工前后对照.png) · [V2.1 美术逐项实测与残差](reports/visual-review.md) · [详细工艺和检查](reports/acceptance.md) · [官方参考来源与类别](references/sources.md) · [开工比例基准](reports/proportions.md) · [实机和出版立绘细查图](renders/002-妙蛙草-局部细节复核.png) · [机器可读指标](meta.json)。

## 重建
在本目录运行（Blender 4.3.x，Blender 的 Python 需能导入 Pillow 与 NumPy；板式脚本使用普通 Python、Pillow、NumPy 和可用的中文字体）。`OPENBLAS_NUM_THREADS=1` 可减少并行资源竞争。源码资源由确定性脚本从头制作，参考图像均不参与输出几何/材质构建，嵌入的引导图片只在隐藏参考集合中。
```sh
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/export.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/verify.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/source_details.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/full_motion_gate.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render.py
REVIEW_MEASURE="$PWD/reports/revision_current_geometry.json" blender -b model.blend -t 2 --python-exit-code 1 -P scripts/measure_revision.py
REVIEW_DEST="$PWD/renders/review_after" blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render_inspection.py
# review_before/ 已保存上一 R10 .blend 的真实同相机证据；见 visual-review.md
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/check_leaf_pose.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/attachment_gate.py
python scripts/review_boards.py
python scripts/visual_report.py
python scripts/report.py
```
`references/` 为对照资料，权利属于相应权利人；未授予任何官方角色使用或素材再发布许可。
