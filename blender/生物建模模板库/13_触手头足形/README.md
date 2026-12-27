# 13 · 触手头足形 — 翠须章 EMERALD CEPHALOPOD

![preview](preview.png)

![rig pose](rig_pose.png)

> 触手/头足形基础模板 · 8 条 4 节触手 IK + 外套膜/侧鳍 FK，IK/FK 切换

## 适用方向

- **可直接对应的宝可梦方向**：玛瑙水母、毒刺水母、大舌贝（改双壳）、章鱼桶、轻飘飘（加裙边）等。
- **常见变体做法**：减触手到 6 条 + 加壳 → 水母；短触手圆身 → 章鱼桶；换红/紫材质 → 毒刺水母。

## 文件

| 文件 | 说明 |
|---|---|
| `cephalopod.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `cephalopod_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 74 |
| 骨骼总数 | 54（形变骨 38 / 控制骨 16） |
| IK 链 | 8 条：`IK.Tentacle01`, `IK.Tentacle02`, `IK.Tentacle03`, `IK.Tentacle04`, `IK.Tentacle05`, `IK.Tentacle06`, `IK.Tentacle07`, `IK.Tentacle08` |
| 模型尺寸 (X×Y×Z) | 1.249 × 1.417 × 1.343 m（Z 为高度方向） |
| 形变 GLB | 91,168 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Body.01`, `Body.02`, `Body.03`, `Fin.L`, `Fin.R`, `T01.01`, `T01.02`, `T01.03`, `T01.04`, `T02.01`, `T02.02`, `T02.03`, `T02.04`, `T03.01`, `T03.02`, `T03.03`, `T03.04`, `T04.01`, `T04.02`, `T04.03`, `T04.04`, `T05.01`, `T05.02`, `T05.03`, `T05.04`, `T06.01`, `T06.02`, `T06.03`, `T06.04`, `T07.01`, `T07.02`, `T07.03`, `T07.04`, `T08.01`, `T08.02`, `T08.03`, `T08.04`

控制骨：`IK.Tentacle01`, `Target.Tentacle01`, `IK.Tentacle02`, `Target.Tentacle02`, `IK.Tentacle03`, `Target.Tentacle03`, `IK.Tentacle04`, `Target.Tentacle04`, `IK.Tentacle05`, `Target.Tentacle05`, `IK.Tentacle06`, `Target.Tentacle06`, `IK.Tentacle07`, `Target.Tentacle07`, `IK.Tentacle08`, `Target.Tentacle08`

## 使用

1. 复制 `cephalopod.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `cephalopod_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`cephalopod_deform.glb` 是保留细分后的高面数起点网格。
