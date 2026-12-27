# 02 · 两足兽形 — 碧鳞蜥 JADE RAPTOR

![preview](preview.png)

![rig pose](rig_pose.png)

> 两足兽形基础模板 · 2 足 + 2 臂 IK，脊柱/颈/头/颌/长尾 FK

## 适用方向

- **可直接对应的宝可梦方向**：小火龙、杰尼龟（换壳）、皮卡丘、呱呱泡蛙、利欧路（偏人形时改用 10 人形）等。
- **常见变体做法**：换圆耳/长尾 → 鼠/蜥；背甲片换龟壳 → 水系；缩小尾与爪 → 幼年体；加背鳍 → 水系两足。

## 文件

| 文件 | 说明 |
|---|---|
| `biped.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `biped_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 102 |
| 骨骼总数 | 35（形变骨 23 / 控制骨 12） |
| IK 链 | 4 条：`IK.Leg.L`, `IK.Arm.L`, `IK.Leg.R`, `IK.Arm.R` |
| 模型尺寸 (X×Y×Z) | 0.785 × 1.438 × 1.646 m（Z 为高度方向） |
| 形变 GLB | 88,618 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Hips`, `Spine`, `Chest`, `Neck`, `Head`, `Jaw`, `Upper.Arm.L`, `Lower.Arm.L`, `Hand.L`, `Upper.Arm.R`, `Lower.Arm.R`, `Hand.R`, `Tail.01`, `Tail.02`, `Tail.03`, `Tail.04`, `Upper.Leg.L`, `Lower.Leg.L`, `Foot.Leg.L`, `Upper.Leg.R`, `Lower.Leg.R`, `Foot.Leg.R`

控制骨：`IK.Leg.L`, `Target.Leg.L`, `Pole.Leg.L`, `IK.Arm.L`, `Target.Arm.L`, `Pole.Arm.L`, `IK.Leg.R`, `Target.Leg.R`, `Pole.Leg.R`, `IK.Arm.R`, `Target.Arm.R`, `Pole.Arm.R`

## 使用

1. 复制 `biped.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `biped_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`biped_deform.glb` 是保留细分后的高面数起点网格。
