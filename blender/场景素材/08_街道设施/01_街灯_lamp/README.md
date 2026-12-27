# 街灯（Street Lamp）

08_街道设施标准资产，`landmark_type = lamp`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[lamp] → asset_id` 加载本资产。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 整体尺寸 (m) | 0.75 × 0.36 × 2.72 |
| 碰撞体 | `COL_Lamp` 盒 0.24 × 2.80 × 0.24 m（offset [0.0, 0.0, 1.4]，Blender Z-up） |
| 交互状态节点 | `Lantern`（lit） |

## 资产要点

- 石座 + 深青铁灯柱（黄铜收口）+ 悬臂 + 黄铜灯帽 + 笼架
- 发光灯罩为独立节点 `Lantern`（亮/灭由运行时切换材质：M_LampGlow / M_IronDark）
- 碰撞盒 0.24×2.8×0.24；挂点 ATT_Lamp_Light / ATT_Lamp_Interact

## LOD

| LOD | GLB | 三角面 | 建议切换距离 |
|---|---|---|---|
| LOD0 | `lamp_lod0.glb` | 368 | 0 m |
| LOD1 | `lamp_lod1.glb` | 304 | ≈35 m |
| LOD2 | `lamp_lod2.glb` | 176 | ≈90 m |

每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `COL_Lamp` + 全部 `ATT_*`。

## 节点结构

- `SM_Structure_LOD<n>`：主体件
- `Lantern`：发光灯罩网格（亮/灭由运行时 `apply_state` 覆盖材质）
- `COL_Lamp`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）
- `ATT_*`：交互挂点

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Lamp_Light` | lamp_light | (0.38, 0.00, 2.35) |
| `ATT_Lamp_Interact` | lamp_switch | (0.00, -0.42, 1.20) |

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --only=lamp
```
