# 05 · 蛇形 — 翠环蛇 EMERALD COIL

![preview](preview.png)

![rig pose](rig_pose.png)

> 蛇形/无足基础模板 · 15 节脊柱链 FK + 头部 IK + 尾端 IK

## 适用方向

- **可直接对应的宝可梦方向**：阿柏蛇、阿柏怪、迷你龙、哈克龙、大钢蛇（换石质材质）、烈空坐（改长条 + 鳍）等。
- **常见变体做法**：加兜帽/眼镜 → 眼镜蛇；加鳍/须 → 海蛇/龙；加石环 → 大钢蛇；缩短并增粗 → 虫蛹。

## 文件

| 文件 | 说明 |
|---|---|
| `serpent.blend` | 源工程：模型 + 骨架 + 棚拍场景（静止姿态保存，可直接编辑/重渲染） |
| `serpent_deform.glb` | 形变专用 GLB：只含形变骨骼，不含 IK 控制 / 棚拍 / 动画 |
| `preview.png` / `rig_pose.png` | 1024×1024 正式渲染：主视觉 / IK·FK 姿态测试 |
| `renders/raw_preview.png` / `renders/raw_rig.png` | 无字幕原始渲染 |
| `meta.json` | 机读元数据 |

## 规格

| 项 | 值 |
|---|---|
| 部件数 | 75 |
| 骨骼总数 | 21（形变骨 17 / 控制骨 4） |
| IK 链 | 2 条：`IK.Head`, `IK.Tail` |
| 模型尺寸 (X×Y×Z) | 1.043 × 1.368 × 1.462 m（Z 为高度方向） |
| 形变 GLB | 65,206 三角面（细分后） |
| 默认姿态 | 静止站姿，`Creature.Rig["ik_fk"] = 1.0` |

## 骨架与集合

- `模型 · Creature` → `01 · 主体` / `02 · 头部` / `03 · 四肢与翼` / `04 · 饰件` / `05 · 五官`
- `骨架 · Rig`：对象 `Creature.Rig`（一个 Armature 同时包含形变骨与 IK 控制骨）
- `Studio`：深蓝棚拍背景、台座、五盏面光、相机
- `Widgets`：控制骨自定义形状（`Widget.master / body / foot / pole`）

形变骨：`Root`, `Body.01`, `Body.02`, `Body.03`, `Body.04`, `Body.05`, `Body.06`, `Body.07`, `Body.08`, `Body.09`, `Body.10`, `Body.11`, `Body.12`, `Body.13`, `Body.14`, `Head`, `Jaw`

控制骨：`IK.Head`, `Target.Head`, `IK.Tail`, `Target.Tail`

## 使用

1. 复制 `serpent.blend` 到 `blender/宝可梦/<编号><名字>/` 并改名，按「适用方向 / 变体做法」调整比例与部件。
2. 摆姿：默认 **IK 模式**（`ik_fk = 1.0`）——移动 `IK.*` 控制环，旋转它可带动脚/蹄/手转向，`Pole.*` 调肘膝方向；把 `Creature.Rig["ik_fk"]` 调为 `0.0` 即切回 **FK**，直接旋转形变骨。
3. 新部件沿用现有命名/顶点组；大幅改肢体比例或极向后请在 Pose 模式复核 `Pole Angle`（或重跑构建脚本自动校准）。
4. 导出游戏资产时只选模型部件 + 骨架，`export_def_bones=True`，或直接使用 `serpent_deform.glb` 作为起点；正式接入前再做减面/LOD 与动作。

> 说明：本目录是模板而不是成品宝可梦；模板不含动画，材质为 Principled 参数（无贴图），`serpent_deform.glb` 是保留细分后的高面数起点网格。
