# 004 小火龙 · Charmander

标准非异色小火龙，**0.600 m**。只含一套资产；未向游戏目录写入或接入游戏。

- `model.blend`：在 Blender 4.3.2 中制作。头、颈、躯干、肢体和尾根均为作者独立重建的连续四边面编辑笼，保留细分、细分后四权重限制、蒙皮、双眼独立眨眼形态与六段动作。动画师改动源笼时，运行表面与游戏蒙皮实时更新。外部参考板集合默认关闭；三张模型材质图已内嵌。
- `exports/charmander.glb`：仅运行网格、形变骨、内嵌纹理及六段动作；没有灯、相机、参考、控制骨或场景摆件。火焰为可弯、近根黄向端部橙红的彩色体积表面，不使用透明排序特效或粒子。橙色皮肤无额外鳞片/毛发/饰件。
- `renders/comparison.png`：真实参考、模型、彩色半透明叠图和轮廓差值。`turnaround.webp`：中立正、侧、背、45°。`game-study.webp`：官网实机与吻部细节；`motion.webp`：六组动作各两帧。
- `references/README.md` 与 `reports/validation.md`：数据来源、设计/实测比例、已查事项和参考限制。官方名义高度以外的内部尺寸均为重建估计，不是原作品定位数据。

## 控制和测试

`Creature.Rig` 的 `ik_fk=1`：移动 `IK.Arm/Leg.L/R`（可旋转末端），`Pole.*` 调肘/膝面；`ik_fk=0`：转动 `Upper.* → Lower.* → End.*`。两者均与两足模板约定一致。Root → Hips → Spine → Chest → Neck → Head → Jaw；左右 Eye 以及 `blink_L`、`blink_R` 分开。尾为六节 FK，Tail.06 接 Flame.Base / Flame.Tip。不要把极限随意拉伸当作已校验动作。动作编辑器可打开 Idle、Walk、Run、Jump、Attack、Hit，24 fps；静止工程默认不播放。要编辑骨架可启用视口 Overlays 与 Rig 集合。

## 重建（此资产目录内）

需要 Blender 4.3.2；系统 Python 需要 Pillow、NumPy。构建不下载官方资料，不依赖物种目录以外的模型或脚本。软件会覆盖本目录生成物；请在副本重建。图像参考应保留。为控制运行资源示例使用两线程。

```sh
export OPENBLAS_NUM_THREADS=1
python scripts/paint.py
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
for job in export verify topology clearance measure render; do
  blender -b model.blend -t 2 --python-exit-code 1 -P "scripts/$job.py" || exit 1
done
DEX_CHECK_GLB=1 blender -b -t 2 --python-exit-code 1 -P scripts/clearance.py
python scripts/boards.py
python scripts/make_reports.py
```

原始相机渲染默认生成于 `.cache-render/`（未随发行包重复保存）；面板脚本从此生成紧凑交付图。检验报告同时记录局部自交、非相邻区域碰撞、脚底接触、IK/FK、贴图、骨架层级、真实 GLB 重导入与动作顶点测量，不能仅以静姿包围盒代替。参考图片权利归原权利人；本资产不代表官方授权。
