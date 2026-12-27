# 09 · 虫形 — 翠甲螳 EMERALD MANTIS

![preview](preview.png)

![rig pose](rig_pose.png)

> 虫形/节肢基础模板 · 6 足 IK（4 步足 + 2 捕捉足），触角/螯牙/腹节/鞘翅 FK

## 适用方向

- **可直接对应的宝可梦方向**：飞天螳螂、巨钳螳螂、绿毛虫（去足加节）、巴大蝶（改翼）、赫拉克罗斯、凯罗斯等。
- **常见变体做法**：8 足复制 → 蛛形；加螯/角 → 锹形虫/独角仙；翅膜放大 → 蝶/蛾；缩短腹节 → 蜂/蚁。

## 文件

| 文件 | 说明 |
|---|---|
| `arthropod.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `arthropod_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 104 |
| 骨骼总数 | 46（形变骨 28 / 控制骨 18） |
| IK 链 | 6 条：`IK.Fore.L`, `IK.Mid.L`, `IK.Hind.L`, `IK.Fore.R`, `IK.Mid.R`, `IK.Hind.R` |
| 模型尺寸 (X×Y×Z) | 1.097 × 1.445 × 1.312 m（Z 为高度方向） |
| 形变 GLB | 101,704 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Thorax`, `Head`, `Antenna.L`, `Antenna.R`, `Abdomen.01`, `Abdomen.02`, `Abdomen.03`, `Elytra.L`, `Upper.Fore.L`, `Lower.Fore.L`, `Claw.Fore.L`, `Upper.Mid.L`, `Lower.Mid.L`, `Foot.Mid.L`, `Upper.Hind.L`, `Lower.Hind.L`, `Foot.Hind.L`, `Elytra.R`, `Upper.Fore.R`, `Lower.Fore.R`, `Claw.Fore.R`, `Upper.Mid.R`, `Lower.Mid.R`, `Foot.Mid.R`, `Upper.Hind.R`, `Lower.Hind.R`, `Foot.Hind.R`

控制骨：`IK.Fore.L`, `Target.Fore.L`, `Pole.Fore.L`, `IK.Mid.L`, `Target.Mid.L`, `Pole.Mid.L`, `IK.Hind.L`, `Target.Hind.L`, `Pole.Hind.L`, `IK.Fore.R`, `Target.Fore.R`, `Pole.Fore.R`, `IK.Mid.R`, `Target.Mid.R`, `Pole.Mid.R`, `IK.Hind.R`, `Target.Hind.R`, `Pole.Hind.R`

## 使用

1. 复制 `arthropod.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `arthropod_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`arthropod_deform.glb` 是保留细分后的高面数起点网格。
