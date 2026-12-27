# 灌木（Shrub）

约 1.1m 高的圆冠灌木：叶簇卡片堆叠成球冠，四季变色，可摇晃/躲藏，带圆柱碰撞体。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 02_花草灌木 |
| 尺寸（X×Y×Z，米） | 1.89 × 1.90 × 1.45 |
| 高度 | 1.22 m |
| 碰撞体 | `COL_Shrub` 圆柱 r=0.58 m，h=1.00 m |
| 默认材质季节 | summer（夏 · 浓绿） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `shrub_lod0.glb` | 364 | 0 m（默认） | 完整叶簇/草叶卡片（弯卡片） |
| LOD1 | `shrub_lod1.glb` | 78 | ≈28 m | 简化大卡片 |
| LOD2 | `shrub_lod2.glb` | 28 | ≈75 m | 远景交叉大卡片 |

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Shake` | shake | (0.00, 0.00, 0.55) | 摇晃：触发叶片抖动/落叶粒子 |
| `ATT_Hide` | hide | (0.00, 0.00, 0.50) | 躲藏点：草丛/灌木隐匿判定 |

## 材质与贴图

- 叶片材质 `M_Shrub_Leaf`：`textures/leaf_shrub_albedo.png`（1024² RGBA 2×2 图集，alphaMode MASK 0.5，双面）
- 季节材质变体 `M_*_Leaf_<Season>` 保存在 `.blend` 与 `meta.seasons`，GLB 导出默认季节

![seasons](seasons.png)

| 季节 | 说明 | 色相偏移 | 饱和度 | 明度 | 混色 |
|---|---|---|---|---|---|
| spring | 春 · 嫩绿 | 0.525 | 0.90 | 1.16 | — |
| summer | 夏 · 浓绿 | 0.500 | 1.00 | 1.00 | — |
| autumn | 秋 · 橙黄 | 0.430 | 1.06 | 1.04 | [0.84, 0.46, 0.12] × 0.32 |
| winter | 冬 · 灰绿 | 0.510 | 0.32 | 0.84 | [0.72, 0.76, 0.82] × 0.16 |

## 风动顶点色（`Col`）

- `R` 风动权重（底部约 0.30 → 顶部 1.0），`G` = 1 树叶遮罩，`B` 随机相位，导出为 glTF `COLOR_0`

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_plants.py" -- --only=shrub
```
