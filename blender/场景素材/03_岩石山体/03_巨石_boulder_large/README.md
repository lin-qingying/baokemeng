# 巨石（Large Boulder）

约 2.7m 宽的巨石地标，可采掘（ATT_Mine）与绕后躲藏（ATT_Hide），带圆柱碰撞体。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 03_岩石山体 |
| 尺寸（X×Y×Z，米） | 2.99 × 2.66 × 2.03 |
| 高度 | 2.03 m |
| 碰撞体 | `COL_Rock` 圆柱 r=1.22 m，h=1.90 m |
| 贴图 | `../_共享/textures/rock_albedo/normal/rough.png`（512² 可平铺，盒投影 UV） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `boulder_large_lod0.glb` | 320 | 0 m（默认） | 细分 2 级岩石（平直着色） |
| LOD1 | `boulder_large_lod1.glb` | 80 | ≈40 m | 细分 1 级岩石 |
| LOD2 | `boulder_large_lod2.glb` | 20 | ≈110 m | 20 面八面体级远景剪影 |

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Mine` | mine | (0.00, 0.00, 0.90) |
| `ATT_Hide` | hide | (0.00, 0.00, 1.00) |

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_rocks.py" -- --only=boulder_large
```
