# 14 · 岩石构装形 — 翠玉守卫 JADE SENTINEL

![preview](preview.png)

![rig pose](rig_pose.png)

> 岩石/构装形基础模板 · 悬浮石构体 + 4 肢 IK（极向），核心/头/浮游碎片 FK

## 适用方向

- **可直接对应的宝可梦方向**：小拳石、隆隆石、隆隆岩、三合一磁怪（去腿加磁铁）、巨金怪（改四足）、大岩蛇（改长链）等。
- **常见变体做法**：换石/金属材质，加磁铁或齿轮；多体组合 → 三合一磁怪/巨金怪；改熔炉 → 机械类。

## 文件

| 文件 | 说明 |
|---|---|
| `construct.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `construct_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 100 |
| 骨骼总数 | 30（形变骨 18 / 控制骨 12） |
| IK 链 | 4 条：`IK.Arm.L`, `IK.Leg.L`, `IK.Arm.R`, `IK.Leg.R` |
| 模型尺寸 (X×Y×Z) | 1.716 × 0.918 × 1.54 m（Z 为高度方向） |
| 形变 GLB | 54,498 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Core`, `Head`, `Upper.Arm.L`, `Lower.Arm.L`, `Hand.L`, `Upper.Leg.L`, `Lower.Leg.L`, `Foot.Leg.L`, `Upper.Arm.R`, `Lower.Arm.R`, `Hand.R`, `Upper.Leg.R`, `Lower.Leg.R`, `Foot.Leg.R`, `Shard.01`, `Shard.02`, `Shard.03`

控制骨：`IK.Arm.L`, `Target.Arm.L`, `Pole.Arm.L`, `IK.Leg.L`, `Target.Leg.L`, `Pole.Leg.L`, `IK.Arm.R`, `Target.Arm.R`, `Pole.Arm.R`, `IK.Leg.R`, `Target.Leg.R`, `Pole.Leg.R`

## 使用

1. 复制 `construct.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `construct_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`construct_deform.glb` 是保留细分后的高面数起点网格。
