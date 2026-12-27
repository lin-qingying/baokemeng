# 004 小火龙 · Charmander | V3 二次返工候选

依据用户反馈，在独立 V3 工程重建，V1 与被拒收的 V2 C7 已冻结。标准普通色形态，**0.600 m**。未接入游戏，不把工程全检通过当作美术批准。

- `model.blend`：Blender 4.3.2，连续可编辑四边面主体（颅、颈、躯干、臂腿、尾与手掌三个真实分叉手指），保留细分、权重限制、蒙皮、双眼独立眨眼形态和六段动作。参考集合默认关闭；作者绘制的 3 张材质图内嵌。
- `exports/charmander.glb`：仅导出运行网格、形变骨、内嵌材质/纹理及六段动作；无灯、相机、参考、控制骨或场景摆件。尾焰用闭合不等火舌、黄芯橙红外缘的体积着色表面；不冒称还原 3DS 动态粒子。
- `renders/004-小火龙-V3-返工前后对照.png`：C7 与 V3 同尺度、同相机、同灯光、同中立姿态的真实渲染。 `004-小火龙-V3-官方多角度对照.png`：同一 3DS 视频正、侧、背、斜图与 C7、V3 两版重建；正、侧、斜真实叠图与体轮廓差。 `004-小火龙-V3-局部细节复核.png`：官方立绘/HOME 与眼、嘴、掌、足、尾火实际近景。 `004-小火龙-V3-历代普通色参照.png`：普通色跨代来源。 `004-小火龙-V3-六动作检查.png`：六组关键帧。另有 004-小火龙-V3-局部返工前后对照.png，证明眼鼻口、掌指、尖爪、火焰与 C7 的同相机形体差异。
- `references/README.md`、`reports/validation.md`、`reports/iterations.md` 分别为来源、规格与回读、实际返工迭代记录。官方高度外，其余尺寸都是重建估计。

## 控制

`Creature.Rig` 的 `ik_fk=1`：移动 `IK.Arm/Leg.L/R`（可旋转末端），`Pole.*` 调肘/膝面；`ik_fk=0`：转动 `Upper.* → Lower.* → End.*`。与两足模板约定一致。Root → Hips → Spine → Chest → Neck → Head → Jaw；左右 Eye 及 `blink_L`、`blink_R` 独立。尾为六节 FK，Tail.06 接 Flame.Base / Flame.Tip。动作编辑器：Idle、Walk、Run、Jump、Attack、Hit，24 fps。静止工程默认不播放。打开视口 Overlays 和 Rig 集合即可编辑骨架。

## 重建

需要 Blender 4.3.2；系统 Python Pillow、NumPy。构建不下载任何官方素材，不依赖物种目录外模型。请在副本重建，命令会覆盖生成物。两线程示例：

```sh
export OPENBLAS_NUM_THREADS=1
python scripts/paint.py
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
for job in export verify topology clearance measure; do
  blender -b model.blend -t 2 --python-exit-code 1 -P "scripts/$job.py" || exit 1
done
DEX_CHECK_GLB=1 blender -b -t 2 --python-exit-code 1 -P scripts/clearance.py
DEST="$PWD/.production" blender -b model.blend -t 2 -P scripts/render.py
DEST="$PWD/.v3" blender -b model.blend -t 2 -P scripts/render_equal.py
# 将冻结的 C7 model.blend 作为输入重渲；不要覆写 V3。
DEST="$PWD/.c7" blender -b /path/to/frozen-c7/model.blend -t 2 -P scripts/render_equal.py
DEST="$PWD/.c7details" blender -b /path/to/frozen-c7/model.blend -t 2 -P scripts/render_details_equal.py
DEST="$PWD/.v3details" blender -b model.blend -t 2 -P scripts/render_details_equal.py
C7_DIR="$PWD/.c7" V3_DIR="$PWD/.v3" PROD_DIR="$PWD/.production" C7_DETAILS="$PWD/.c7details" V3_DETAILS="$PWD/.v3details" python scripts/boards_v3.py
python scripts/make_reports.py
```

原始相机渲染用于比较，未随发行包重复保存。最终的成品板保留。覆盖前请确认冻结 C7 工程的来源；V3 源可完全独立重建，不需要 C7 资产。参考图片版权归其权利人；本资产不代表官方授权。
