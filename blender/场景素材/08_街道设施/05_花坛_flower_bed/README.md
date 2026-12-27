# 花坛（Flower Bed）

08_街道设施标准资产，`landmark_type = flower_bed`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[flower_bed] → asset_id` 加载本资产。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 整体尺寸 (m) | 1.84 × 1.24 × 0.70 |
| 碰撞体 | `COL_FlowerBed` 盒 1.80 × 0.45 × 1.10 m（offset [0.0, 0.0, 0.225]，Blender Z-up） |

## 资产要点

- 1.82×1.12 白边矮石池 + 深色木压顶 + 泥土 + 5 个绿植球 + 红/黄/白花朵（detail0 额外顶层花）
- 碰撞盒 1.8×0.45×1.1；无交互挂点

## LOD

| LOD | GLB | 三角面 | 建议切换距离 |
|---|---|---|---|
| LOD0 | `flower_bed_lod0.glb` | 682 | 0 m |
| LOD1 | `flower_bed_lod1.glb` | 582 | ≈35 m |
| LOD2 | `flower_bed_lod2.glb` | 242 | ≈90 m |

每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `COL_FlowerBed` + 全部 `ATT_*`。

## 节点结构

- `SM_Structure_LOD<n>`：主体件
- `COL_FlowerBed`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）
- `ATT_*`：交互挂点

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --only=flower_bed
```
