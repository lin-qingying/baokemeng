# 011 铁甲蛹 · Metapod

普通、非异色虫蛹。**0.700 m**；一套标准中立资产，未写入游戏。按官方图鉴、HOME 正常色、图鉴立绘及第三方录制的真实《Pokédex 3D Pro》转面独立重建。没有使用官方网格、骨骼或游戏纹理。

- [模型四视图](renders/turnaround.webp) · [逐视角对照与轮廓叠图](renders/011-铁甲蛹-官方多角度对照.png) · [六动作验证](renders/actions.webp)
- [参考来源与遮挡说明](references/SOURCES.md) · [比例与结构](reports/比例与结构.md) · [实际回读与逐帧检查](reports/verification.json)
- `model.blend`：Blender 4.3.2，`METRIC`、1 BU = 1 m。腹壳最低点居于世界原点；Blender 前 -Y、上 +Z。源保留四边面为主的连续壳笼、未应用 Catmull–Clark 和可编辑的两眼睑面。
- 骨架 `Creature.Rig`：`Target.Rock` 驱动全身摇摆／平移，`Root` 绑定基部接触区，`Shell.Crown` 和 `Abdomen.Tip` 驱动前壳与腹尖小范围运动。两侧眼睑用 `blink_L`、`blink_R` 各自控制，不需要假造上肢、脚、口、IK 或多余机制骨。按 09 虫形、05 无足形和 14 构装形模板的分组、局部绑定、平滑修改器和层次组织重新制作，未套用模板外形。
- 六个动作在源 Action Editor 中选择。Idle 为微摇＋闭眼；Walk 与 Run 是较慢／较快的无足微蹭，不代表正式行走、奔跑动作；Jump 为检验根部弹动；Attack 以硬化收紧表现，不做咬击；Hit 为受击偏转。默认静止。
- `exports/metapod.glb`：仅角色、3 根实际加权骨、蒙皮、两眼睑目标、六动作和内嵌色图。光源、摄像机、参考、摇摆控制骨均不导出。已在空场景重新导入；未做游戏端引擎、真机性能或第三方美术签收。

## 重建

以本目录为当前工作目录，使用 Blender 4.3.2 和带 NumPy、Pillow 的 Python。打包资产不依赖网络、项目模板、其他宝可梦或外部引用。所有相机角度存为数值，可重复渲染。已保存的 `model.blend` 与 `exports/metapod.glb` 可直接打开。

```sh
python scripts/paint.py
blender -b -t 2 -P scripts/build.py
blender -b model.blend -t 2 -P scripts/export.py
blender -b model.blend -t 2 -P scripts/verify.py
blender -b model.blend -t 2 -P scripts/measure.py
blender -b model.blend -t 2 -P scripts/render.py
python scripts/plates.py
```
