# 10 · 人形 — 翡翠守卫 EMERALD WARDEN

![preview](preview.png)

![rig pose](rig_pose.png)

> 人形基础模板 · 双足双手 IK + 极向，脊柱/头/五指（每指 2 节）/披风 FK

## 适用方向

- **可直接对应的宝可梦方向**：怪力、豪力、路卡利欧、沙奈朵、艾路雷朵、烈焰猴、魔墙人偶等。
- **常见变体做法**：加四臂 → 怪力；加爪/尾 → 路卡利欧；长裙/披风 → 沙奈朵；换机械材质 → 人造人形。

## 文件

| 文件 | 说明 |
|---|---|
| `humanoid.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `humanoid_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 103 |
| 骨骼总数 | 55（形变骨 43 / 控制骨 12） |
| IK 链 | 4 条：`IK.Arm.L`, `IK.Leg.L`, `IK.Arm.R`, `IK.Leg.R` |
| 模型尺寸 (X×Y×Z) | 0.869 × 0.562 × 1.821 m（Z 为高度方向） |
| 形变 GLB | 91,014 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Hips`, `Spine`, `Chest`, `Neck`, `Head`, `Jaw`, `Shoulder.L`, `Upper.Arm.L`, `Lower.Arm.L`, `Hand.L`, `Thumb.01.L`, `Thumb.02.L`, `Index.01.L`, `Index.02.L`, `Middle.01.L`, `Middle.02.L`, `Ring.01.L`, `Ring.02.L`, `Pinky.01.L`, `Pinky.02.L`, `Cape.L`, `Shoulder.R`, `Upper.Arm.R`, `Lower.Arm.R`, `Hand.R`, `Thumb.01.R`, `Thumb.02.R`, `Index.01.R`, `Index.02.R`, `Middle.01.R`, `Middle.02.R`, `Ring.01.R`, `Ring.02.R`, `Pinky.01.R`, `Pinky.02.R`, `Cape.R`, `Thigh.L`, `Shin.L`, `Foot.L`, `Thigh.R`, `Shin.R`, `Foot.R`

控制骨：`IK.Arm.L`, `Target.Arm.L`, `Pole.Arm.L`, `IK.Leg.L`, `Target.Leg.L`, `Pole.Leg.L`, `IK.Arm.R`, `Target.Arm.R`, `Pole.Arm.R`, `IK.Leg.R`, `Target.Leg.R`, `Pole.Leg.R`

## 使用

1. 复制 `humanoid.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `humanoid_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`humanoid_deform.glb` 是保留细分后的高面数起点网格。
