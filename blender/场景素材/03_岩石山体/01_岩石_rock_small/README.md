# 小岩石（Small Rock）

约 0.6m 高的路边小岩石，20/80/320 面三级 LOD，可采掘（ATT_Mine），带圆柱碰撞体。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 03_岩石山体 |
| 尺寸（X×Y×Z，米） | 0.97 × 0.85 × 0.59 |
| 高度 | 0.59 m |
| 碰撞体 | `COL_Rock` 圆柱 r=0.42 m，h=0.55 m |
| 贴图 | `../_共享/textures/rock_albedo/normal/rough.png`（512² 可平铺，盒投影 UV） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `rock_small_lod0.glb` | 320 | 0 m（默认） | 细分 2 级岩石（平直着色） |
| LOD1 | `rock_small_lod1.glb` | 80 | ≈40 m | 细分 1 级岩石 |
| LOD2 | `rock_small_lod2.glb` | 20 | ≈110 m | 20 面八面体级远景剪影 |

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Mine` | mine | (0.00, 0.00, 0.25) |

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_rocks.py" -- --only=rock_small
```
