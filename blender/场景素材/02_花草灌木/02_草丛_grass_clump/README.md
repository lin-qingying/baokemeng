# 草丛（Grass Clump）

约 0.6m 高的野草丛：放射状竖直草叶卡片，风动权重自下而上递增，可随风摆动/踩踏窸窣，无行走碰撞。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 02_花草灌木 |
| 尺寸（X×Y×Z，米） | 0.60 × 0.67 × 0.69 |
| 高度 | 0.66 m |
| 碰撞体 | 无（可穿行，仅交互挂点） |
| 默认材质季节 | summer（夏 · 青绿） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `grass_clump_lod0.glb` | 28 | 0 m（默认） | 完整叶簇/草叶卡片（弯卡片） |
| LOD1 | `grass_clump_lod1.glb` | 8 | ≈28 m | 简化大卡片 |
| LOD2 | `grass_clump_lod2.glb` | 4 | ≈75 m | 远景交叉大卡片 |

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Rustle` | rustle | (0.00, 0.00, 0.25) | 窸窣点：角色穿过草丛时触发摆动 |

## 材质与贴图

- 叶片材质 `M_Grass_Leaf`：`textures/leaf_grass_albedo.png`（1024² RGBA 2×2 图集，alphaMode MASK 0.5，双面）
- 季节材质变体 `M_*_Leaf_<Season>` 保存在 `.blend` 与 `meta.seasons`，GLB 导出默认季节

![seasons](seasons.png)

| 季节 | 说明 | 色相偏移 | 饱和度 | 明度 | 混色 |
|---|---|---|---|---|---|
| spring | 春 · 新绿 | 0.525 | 0.94 | 1.14 | — |
| summer | 夏 · 青绿 | 0.500 | 1.00 | 1.00 | — |
| autumn | 秋 · 枯黄 | 0.470 | 0.86 | 1.02 | [0.82, 0.66, 0.24] × 0.42 |
| winter | 冬 · 霜枯 | 0.500 | 0.34 | 0.86 | [0.8, 0.82, 0.8] × 0.24 |

## 风动顶点色（`Col`）

- `R` 风动权重（底部约 0.30 → 顶部 1.0），`G` = 1 树叶遮罩，`B` 随机相位，导出为 glTF `COLOR_0`

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_plants.py" -- --only=grass_clump
```
