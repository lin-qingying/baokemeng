# 花丛（Flower Patch）

约 0.55m 高的野花丛：红/黄/白三色花枝卡片 + 叶丛卡片混合，可采摘交互，无行走碰撞。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 02_花草灌木 |
| 尺寸（X×Y×Z，米） | 0.71 × 0.64 × 0.66 |
| 高度 | 0.63 m |
| 碰撞体 | 无（可穿行，仅交互挂点） |
| 默认材质季节 | summer（夏 · 盛花） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `flower_patch_lod0.glb` | 36 | 0 m（默认） | 完整叶簇/草叶卡片（弯卡片） |
| LOD1 | `flower_patch_lod1.glb` | 10 | ≈28 m | 简化大卡片 |
| LOD2 | `flower_patch_lod2.glb` | 4 | ≈75 m | 远景交叉大卡片 |

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Pick` | pick | (0.00, 0.00, 0.28) | 采摘交互点：花朵/果实采摘 |

## 材质与贴图

- 叶片材质 `M_FlowerPatch_Leaf`：`textures/leaf_flower_albedo.png`（1024² RGBA 2×2 图集，alphaMode MASK 0.5，双面）
- 季节材质变体 `M_*_Leaf_<Season>` 保存在 `.blend` 与 `meta.seasons`，GLB 导出默认季节

![seasons](seasons.png)

| 季节 | 说明 | 色相偏移 | 饱和度 | 明度 | 混色 |
|---|---|---|---|---|---|
| spring | 春 · 初花 | 0.515 | 0.98 | 1.10 | — |
| summer | 夏 · 盛花 | 0.500 | 1.00 | 1.00 | — |
| autumn | 秋 · 花谢 | 0.470 | 0.86 | 0.98 | [0.8, 0.62, 0.26] × 0.30 |
| winter | 冬 · 霜枯 | 0.500 | 0.32 | 0.84 | [0.78, 0.8, 0.8] × 0.22 |

## 风动顶点色（`Col`）

- `R` 风动权重（底部约 0.30 → 顶部 1.0），`G` = 1 树叶遮罩，`B` 随机相位，导出为 glTF `COLOR_0`

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_plants.py" -- --only=flower_patch
```
