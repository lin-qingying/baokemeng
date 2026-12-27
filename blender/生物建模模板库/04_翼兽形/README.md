# 04 · 翼兽形 — 碧霄龙 EMERALD DRAKE

![preview](preview.png)

![rig pose](rig_pose.png)

> 翼兽/龙形基础模板 · 4 足 + 2 翼 IK，三节颈/颌/五节尾 FK

## 适用方向

- **可直接对应的宝可梦方向**：喷火龙、快龙、暴飞龙、七夕青鸟（四足翼）、洛奇亚（改鳍翼）等。
- **常见变体做法**：去后足 → 双足飞龙；翼膜换羽片 → 鸟龙；加多翼/多首 → 合体兽；缩小翼 → 地行龙。

## 文件

| 文件 | 说明 |
|---|---|
| `wyvern.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `wyvern_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 117 |
| 骨骼总数 | 51（形变骨 33 / 控制骨 18） |
| IK 链 | 6 条：`IK.Fore.L`, `IK.Hind.L`, `IK.Wing.L`, `IK.Fore.R`, `IK.Hind.R`, `IK.Wing.R` |
| 模型尺寸 (X×Y×Z) | 2.336 × 2.577 × 1.833 m（Z 为高度方向） |
| 形变 GLB | 112,142 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Body`, `Chest`, `Neck.01`, `Neck.02`, `Neck.03`, `Head`, `Jaw`, `Upper.Fore.L`, `Lower.Fore.L`, `Foot.Fore.L`, `Upper.Wing.L`, `Lower.Wing.L`, `Hand.Wing.L`, `Upper.Fore.R`, `Lower.Fore.R`, `Foot.Fore.R`, `Upper.Wing.R`, `Lower.Wing.R`, `Hand.Wing.R`, `Tail.01`, `Tail.02`, `Tail.03`, `Tail.04`, `Tail.05`, `Tail.06`, `Tail.007`, `Upper.Hind.L`, `Lower.Hind.L`, `Foot.Hind.L`, `Upper.Hind.R`, `Lower.Hind.R`, `Foot.Hind.R`

控制骨：`IK.Fore.L`, `Target.Fore.L`, `Pole.Fore.L`, `IK.Hind.L`, `Target.Hind.L`, `Pole.Hind.L`, `IK.Wing.L`, `Target.Wing.L`, `Pole.Wing.L`, `IK.Fore.R`, `Target.Fore.R`, `Pole.Fore.R`, `IK.Hind.R`, `Target.Hind.R`, `Pole.Hind.R`, `IK.Wing.R`, `Target.Wing.R`, `Pole.Wing.R`

## 使用

1. 复制 `wyvern.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `wyvern_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`wyvern_deform.glb` 是保留细分后的高面数起点网格。
