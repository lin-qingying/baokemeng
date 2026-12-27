# 路牌（Signpost）

08_街道设施标准资产，`landmark_type = signpost`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[signpost] → asset_id` 加载本资产。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 整体尺寸 (m) | 1.29 × 0.36 × 2.08 |
| 碰撞体 | `COL_Signpost` 盒 0.32 × 2.20 × 0.28 m（offset [0.0, 0.0, 1.1]，Blender Z-up） |
| 交互状态节点 | `Board`（read） |

## 资产要点

- 石基 + 深色木柱 + 横梁 + 木框 + 独立牌面节点 `Board`（已读/未读由运行时切换材质）
- 牌面带三条刻线装饰；碰撞盒 0.32×2.2×0.28；挂点 ATT_Sign_Read

## LOD

| LOD | GLB | 三角面 | 建议切换距离 |
|---|---|---|---|
| LOD0 | `signpost_lod0.glb` | 184 | 0 m |
| LOD1 | `signpost_lod1.glb` | 148 | ≈35 m |
| LOD2 | `signpost_lod2.glb` | 60 | ≈90 m |

每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `COL_Signpost` + 全部 `ATT_*`。

## 节点结构

- `SM_Structure_LOD<n>`：主体件
- `Board`：牌面网格（已读/未读由运行时 `apply_state` 覆盖材质）
- `COL_Signpost`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）
- `ATT_*`：交互挂点

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Sign_Read` | sign | (0.00, -0.55, 1.55) |

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --only=signpost
```
