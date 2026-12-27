# 010 绿毛虫 · Caterpie

标准非异色。日站图鉴高 **0.300 m**，Blender 正面 −Y、上方 +Z；GLB 转为 +Z 正面、Y-up。抬胸姿态的实际支撑点是腹面，不把悬空的前胸吸盘误当地面。对象尺度全部烘入网格，根位于腹面接触中心；未写入 `game/`。

| 文件 | 用途 |
|---|---|
| `model.blend` | 完整可编辑笼子、纹理/UV、独立眼与可动喷丝口、骨架、六个原始动作、相机/灯、可隐藏的参考资料 |
| `exports/caterpie.glb` | 运行时形变骨、权重、内嵌图像、左右眨眼形态及六动作，不含控制器、参考图、灯或相机 |
| `renders/010-绿毛虫-官方多角度对照.png` | 官方立绘 / HOME / 自建模型及正、斜前、侧、背正交四视 |
| `renders/010-绿毛虫-多视角实机叠图.webp` | **7 个视角真实叠图**，含实机近正、两侧、斜前与近背；实际 IoU 分项见 `reports/registration.json` |
| `renders/movement.webp` | 六动作各两帧；并非仅以抽帧替代验证 |
| `reports/验收.md`、`reports/verification.json` | 比例、肤色、参考边界、全帧源/回读验证与漏检边界 |

## 动画操作

在 `Creature.Rig` 的 Action Editor 选择 **Idle**（触角探索及眨眼）、**Walk / Run**（慢爬及急爬，节段依次收伸，胸足交替）、**Jump**（卷起后离地）、**Attack**（前冲带动喷丝口）、**Hit**（缩颈回弹）。不添加弹道、丝线或游戏战斗系统。原始工程以无活动作中立姿态打开；各动作均保留。控制器或骨架不可见时：先打开视口叠加，再隐藏成像用 Reference / Review 集合。

- 躯干使用双向分支的五节 FK，从腹部支撑节往头和尾传递；连续外皮按中心线**实际弧长**过渡，不按笼环序号混权。
- 四个吸盘各有独立 `IK.1/2.L/R`，即模板方向 `ik_fk=1` 启用 IK，`0` 以 `Foot.*` 做 FK。一个软足只有一段，不虚构膝盖或极向。隐藏的 `Helper.Socket.*` 让把手随其胸节移动；子 `Target.*` 把外置把手还原至实际软足末端。
- `Fork.Base / Fork.L / Fork.R` 共同控制一件连续的红色 Y 叉；`Mouth` 驱动末端喷丝口，`Tail.Neck / Tail.Club` 控制梢颈和钝棒。左右 `Eye.*` 与 `blink_L / blink_R` 独立；眨眼只闭合黑眼，不挤扁金黄色眼圈。
- 原点是中立腹面接触区中心。跳跃的离地段以及抬起的两对胸足不强贴地。

## 重建（Blender 4.3.2，Python 3 + Pillow/NumPy/SciPy）

从本目录运行。Python 负责纹理和图板；Blender 使用自己的 NumPy 及 SciPy（回读几何最近点）。字体为 Noto Sans CJK。渲染中间帧目录可自行清理，交付不重复保存。

```sh
python scripts/paint.py
python scripts/reference_masks.py
blender -b -t 2 --python-exit-code 1 -P scripts/build.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/export.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/verify.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/measure.py
export DEST="$PWD/.cache-render"; mkdir -p "$DEST"
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/camera_cloud.py
OPENBLAS_NUM_THREADS=1 python scripts/camera_fit.py
blender -b model.blend -t 2 --python-exit-code 1 -P scripts/render.py
python scripts/boards.py
python scripts/report.py
```
