# 02 · 骨骼与 IK/FK 规范

## 1. 两套骨架，一份 Armature

每个模板只有一个骨架对象 `Creature.Rig`，里面同时包含：

| 类型 | `use_deform` | 用途 | 是否进 GLB |
|---|---|---|---|
| **形变骨（Deform）** | True | 蒙皮、游戏内骨骼动画、导出 GLB | ✅（`*_deform.glb`） |
| **IK 控制骨** `IK.*` | False | 在 Blender 里拖拽摆放手脚/翼/触手末端；带彩色控制环 | ❌ |
| **辅助目标** `Target.*` | False | `IK.*` 的子骨；IK 约束的目标；也作为末端 Copy Rotation 的朝向源 | ❌ |
| **极向控制** `Pole.*` | False | 控制肘/膝/踝/翼肘弯折方向；父级 `Root` | ❌ |

- 控制骨都带自定义形状（`Widgets` 集合里的 `Widget.master / Widget.body / Widget.foot / Widget.pole`），在视口中一眼可区分：金色环 = 根/身体，青色环 = IK，青色小环 = 极向。
- 骨集合（Bone Collections）统一编号：
  - `0 · 总控`（Root）
  - `1 · 躯干与颈`（Hips/Body/Spine/Chest/Neck.*）
  - `2 · 头部`（Head/Jaw 等）
  - `3 · 四肢与附肢`（Upper/Lower/End 形变链、手指）
  - `4 · 尾 / 翼 / 饰`（尾、翼骨、触角、披风、浮游碎片等）
  - `5 · IK 控制`（`IK.*`）
  - `6 · 辅助与极向`（`Target.*`、`Pole.*`）

## 2. 命名约定

- 左右后缀：`.L` = 角色左侧（+X），`.R` = 角色右侧（-X）。
- 躯干链：`Root → Hips/Body → Spine → Chest → Neck(.01…) → Head → Jaw`。
- 四肢链：`Upper.<Limb>.<Side> → Lower.<Limb>.<Side> → <End>.<Limb>.<Side>`。
  - `<Limb>`：`Fore` / `Hind`（四足）、`Arm` / `Leg`（两足/人形）、`Leg`（鸟）、`Wing`（翼）、`Fin`（鳍）、`Leaf`（叶臂）等。
  - `<End>`：`Hoof`（蹄）、`Foot`（足/爪）、`Hand`（手/掌）、`Claw`（镰爪）等。
- 尾巴/触手/触角/藤蔓：`Tail.01..N`、`T01.01..T01.04`（触手 1 的 4 节）、`Vine.01..03.<Side>`、`Antenna.<Side>`。
- 人形五指：`Thumb.01/02.L`、`Index.01/02.L`、`Middle.*`、`Ring.*`、`Pinky.*`（每指 2 节）。
- IK 相关：`IK.<Limb>.<Side>`（可见控制）、`Target.<Limb>.<Side>`、`Pole.<Limb>.<Side>`；长链（蛇头/尾、尾鳍、触手、长颈）用 `IK.Head / IK.Tail / IK.Tentacle01..08` 等语义名。

## 3. IK 约束的建立方式（`tb_core.TemplateBuilder.ik_limb`）

1. **IK 控制骨** `IK.*`：放在末端关节下方/外侧（四足与两足在脚底地面，翼/手/触手在末端附近），父级通常为 `Root`。
   - ⚠️ 若 IK 链的根骨本身就是 `Root` 的直接子骨（蛇形头部/尾部 IK），控制骨**不设父级**（`parent_ctrl=None`），避免 Blender 依赖环（depsgraph cycle）。
2. **Target** `Target.*`：父级 = `IK.*`；骨头位于被求解的末端关节（如脚踝/手腕）。开启 `copy_rot` 时，Target 的静止方向与 End 骨完全一致，保证「IK 控制零旋转 = 静止姿态」，脚掌/蹄/手不会在默认状态下被拧歪。
3. **Pole** `Pole.*`：父级 = `Root`，放在希望肘/膝朝向的一侧。
4. **约束**（挂在 `Lower.*` 或长链最后一节上）：
   - `IK`：target = `Target.*`，pole_target = `Pole.*`，`chain_count` = 2（短肢）或 4–5（长链）；`use_stretch = False`。
   - `COPY_ROTATION`（当 `copy_rot=True`）：挂在 End 骨上，target = 同一条链的 `Target.*`，`mix_mode = REPLACE`，`owner_space / target_space = POSE`；转动 `IK.*` 时脚/蹄/手同步转向。
   - 两条约束的 `influence` 都被 `ik_fk` 属性驱动（见下）。
5. **极向角自动校准**：构建时会把 IK 控制临时抬高一小段，枚举 `pole_angle`，选出让膝/肘弯向 `Pole.*` 的方向的角度，然后复位。后续若大幅改动肢体长度或极向位置，可重新运行构建脚本，或在 Pose 模式手动微调 `Lower.*` 的 IK 约束 `Pole Angle`。

## 4. IK / FK 切换

- 骨架对象上有自定义属性 **`Creature.Rig["ik_fk"]`**（0.0–1.0，默认 1.0）：
  - `1.0` = **IK 模式**：移动 `IK.*` 控制骨，旋转 `IK.*` 可让脚/蹄/手跟着转；`Pole.*` 调肘膝方向。
  - `0.0` = **FK 模式**：所有 IK / Copy Rotation 约束影响归零，直接旋转形变骨（`Upper.*`、`Lower.*`、`End`）摆姿；手指/尾/翼/触角/披风等本来就是 FK。
- 实现：`ik_fk` 属性通过简单脚本驱动（表达式 `v`）驱动每条 IK / Copy Rotation 约束的 `influence`。可在 3D 视图 `N` 面板 → 物体 → 自定义属性里拖动，或在 Python 里 `rig["ik_fk"] = 0.0`。
- 不会写关键帧；模板不内置动画，动作属于具体宝可梦项目。

## 5. 各模板 IK 链一览

| 模板 | IK 链（chain_count） | 说明 |
|---|---|---|
| 01 四足兽形 | 4 条：`IK.Fore.L/R`、`IK.Hind.L/R`（2） | 蹄 Copy Rotation，极向：前肢向后、后肢向前 |
| 02 两足兽形 | 4 条：`IK.Leg.L/R`、`IK.Arm.L/R`（2） | 脚爪/手掌 Copy Rotation |
| 03 鸟形 | 4 条：`IK.Leg.L/R`、`IK.Wing.L/R`（2） | 翼 IK 只控制臂链，飞羽随手骨 FK |
| 04 翼兽形 | 6 条：四肢 4 + `IK.Wing.L/R`（2） | 翼膜蒙皮到 Upper/Lower/Hand.Wing 链 |
| 05 蛇形 | 2 条：`IK.Head`（5，Head+B1–B4）、`IK.Tail`（5，B10–B14） | 控制骨无父级 |
| 06 鱼形 | 3 条：`IK.Tail`（4）、`IK.Fin.L/R`（2） | 胸鳍 IK，腹鳍/背鳍 FK |
| 07 鳍足水兽形 | 5 条：`IK.Fore/Hind.L/R`（2）、`IK.Head`（5） | 长颈 4 节 + 头部的头部 IK |
| 08 甲壳龟形 | 4 条：`IK.Fore/Hind.L/R`（2） | 短粗腿，脚爪 Copy Rotation |
| 09 虫形 | 6 条：`IK.Mid/Hind.L/R`（2）+ `IK.Fore.L/R`（2） | 前两对为捕捉足（不着地，悬空控制） |
| 10 人形 | 4 条：`IK.Arm.L/R`、`IK.Leg.L/R`（2） | 十指为 FK，每指 2 节 |
| 11 植物形 | 4 条：`IK.Leg.L/R`、`IK.Leaf.L/R`（2） | 根足 + 叶臂 IK；藤蔓 FK |
| 12 软体不定形 | 2 条：`IK.Arm.L/R`（2） | 胶体躯干 3 节 FK，芽 FK |
| 13 触手头足形 | 8 条：`IK.Tentacle01..08`（4） | 每条触手 4 节链，控制骨无父级 |
| 14 岩石构装形 | 4 条：`IK.Arm.L/R`、`IK.Leg.L/R`（2） | 悬浮石构体，拳/足 Copy Rotation，碎片 FK |

## 6. 游戏导出（形变专用）

- 每套模板附带 `<slug>_deform.glb`：导出时 `export_def_bones=True`、不含动画、不含棚拍、不含控制骨。已校验：GLB 的 skin joints 只包含形变骨，无 `IK/Target/Pole`。
- 形变骨即游戏骨架：命名、层级、`.L/.R` 约定可直接用于 Godot 的 `Skeleton3D` / 动画状态机；如需更精简，可删掉未使用的装饰骨（如披风、碎片）后再导出。
- 模板 `.blend` 以**静止姿态**保存（`ik_fk = 1.0`、所有骨归零）；预览图姿态只在渲染时临时设置，不写回源文件。
