# 木箱（Wooden Crate）

08_街道设施标准资产，`landmark_type = crate`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[crate] → asset_id` 加载本资产。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 整体尺寸 (m) | 0.86 × 0.87 × 0.88 |
| 碰撞体 | `COL_Crate` 盒 0.80 × 0.80 × 0.80 m（offset [0.0, 0.0, 0.4]，Blender Z-up） |
| 交互状态节点 | `LidPivot`（opened） |

## 资产要点

- 木箱箱体（底板/箱身/角铁条/前沿横档）+ 黄铜锁扣；盖板为独立层级 `LidPivot`（空节点，位于箱背铰链）→ `Lid` 网格
- 开盖：运行时绕 X 旋转 LidPivot -72°；碰撞盒 0.8×0.8×0.8；挂点 ATT_Lid_Hinge / ATT_Container_Open

## LOD

| LOD | GLB | 三角面 | 建议切换距离 |
|---|---|---|---|
| LOD0 | `crate_lod0.glb` | 132 | 0 m |
| LOD1 | `crate_lod1.glb` | 108 | ≈35 m |
| LOD2 | `crate_lod2.glb` | 36 | ≈90 m |

每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `COL_Crate` + 全部 `ATT_*`。

## 节点结构

- `SM_Structure_LOD<n>`：主体件
- `LidPivot`（空节点，箱背铰链）→ `Lid`（盖板网格）；开盖时绕 X 旋转 `LidPivot` -72°
- `COL_Crate`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）
- `ATT_*`：交互挂点

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Lid_Hinge` | lid_hinge | (0.00, 0.42, 0.76) |
| `ATT_Container_Open` | container_open | (0.00, -0.58, 0.45) |

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --only=crate
```
