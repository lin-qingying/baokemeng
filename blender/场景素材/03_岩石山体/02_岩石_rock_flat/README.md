# 扁平岩石（Flat Rock）

约 1.6m 宽的扁平岩石，可采掘也可坐下休息（ATT_Sit），带圆柱碰撞体。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 03_岩石山体 |
| 尺寸（X×Y×Z，米） | 1.79 × 1.36 × 0.42 |
| 高度 | 0.42 m |
| 碰撞体 | `COL_Rock` 圆柱 r=0.72 m，h=0.46 m |
| 贴图 | `../_共享/textures/rock_albedo/normal/rough.png`（512² 可平铺，盒投影 UV） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `rock_flat_lod0.glb` | 320 | 0 m（默认） | 细分 2 级岩石（平直着色） |
| LOD1 | `rock_flat_lod1.glb` | 80 | ≈40 m | 细分 1 级岩石 |
| LOD2 | `rock_flat_lod2.glb` | 20 | ≈110 m | 20 面八面体级远景剪影 |

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Mine` | mine | (0.00, 0.00, 0.22) |
| `ATT_Sit` | sit | (0.00, 0.00, 0.46) |

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_rocks.py" -- --only=rock_flat
```
