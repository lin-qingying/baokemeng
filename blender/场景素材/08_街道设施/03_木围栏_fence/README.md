# 木围栏（Wooden Fence）

08_街道设施标准资产，`landmark_type = fence`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[fence] → asset_id` 加载本资产。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 整体尺寸 (m) | 2.06 × 0.22 × 1.00 |
| 碰撞体 | `COL_Fence` 盒 2.20 × 1.00 × 0.14 m（offset [0.0, 0.0, 0.5]，Blender Z-up） |

## 资产要点

- 长 2.05m 沿 X 拼接（与运行时 2.2m 间距围栏段一致）：石墩 + 深色木柱 + 两道横栏 + 中间木条
- 碰撞盒 2.2×1.0×0.14；无交互挂点

## LOD

| LOD | GLB | 三角面 | 建议切换距离 |
|---|---|---|---|
| LOD0 | `fence_lod0.glb` | 156 | 0 m |
| LOD1 | `fence_lod1.glb` | 96 | ≈35 m |
| LOD2 | `fence_lod2.glb` | 72 | ≈90 m |

每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `COL_Fence` + 全部 `ATT_*`。

## 节点结构

- `SM_Structure_LOD<n>`：主体件
- `COL_Fence`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）
- `ATT_*`：交互挂点

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --only=fence
```
