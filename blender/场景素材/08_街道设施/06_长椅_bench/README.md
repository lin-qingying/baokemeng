# 木长椅（Park Bench）

08_街道设施标准资产，`landmark_type = bench`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[bench] → asset_id` 加载本资产。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 整体尺寸 (m) | 1.72 × 0.55 × 1.00 |
| 碰撞体 | `COL_Bench` 盒 1.90 × 0.95 × 0.62 m（offset [0.0, 0.0, 0.475]，Blender Z-up） |

## 资产要点

- 铁艺侧架 + 3 条木座板 + 2 条靠背 + 扶手 + 黄铜靠柱帽
- 碰撞盒 1.9×0.95×0.62；挂点 ATT_Bench_Seat

## LOD

| LOD | GLB | 三角面 | 建议切换距离 |
|---|---|---|---|
| LOD0 | `bench_lod0.glb` | 240 | 0 m |
| LOD1 | `bench_lod1.glb` | 156 | ≈35 m |
| LOD2 | `bench_lod2.glb` | 48 | ≈90 m |

每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `COL_Bench` + 全部 `ATT_*`。

## 节点结构

- `SM_Structure_LOD<n>`：主体件
- `COL_Bench`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）
- `ATT_*`：交互挂点

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Bench_Seat` | seat | (0.00, -0.04, 0.46) |

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --only=bench
```
