# 门廊住宅（Veranda Cottage）

6×4 一层住宅：10 块墙板 + 4 根角柱 + 6×4 人字屋顶 + 双前窗 + 招牌 + 花箱 + 烟囱，共 27 个模块实例。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 墙中线占地 | 6.0 × 4.0 m，1 层，檐口高 3.45 m |
| 整体尺寸（含屋顶/台阶，米） | 7.42 × 5.45 × 6.21 |
| 模块实例数 | 27（`foundation_6x4`×1、`wall_window_2m`×5、`wall_door_2m`×1、`wall_plain_2m`×4、`corner_post`×4、`roof_gable_6x4`×1、`chimney`×1、`step_2m`×1、`flower_box`×2、`sign_board`×1、`door_front`×1、`window_2m`×5） |
| 碰撞体 | `COL_House` 盒 6.24 × 4.24 × 3.45 m |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `house_cottage_lod0.glb` | 3300 | 0 m（默认） | 完整模块（墙板木构架、封檐板、窗棂百叶、花箱花朵、栏杆条、门芯板/合页） |
| LOD1 | `house_cottage_lod1.glb` | 1944 | ≈55 m | 简化模块（保留体块、屋面板、窗框玻璃、门板，去掉小装饰与细条） |
| LOD2 | `house_cottage_lod2.glb` | 204 | ≈140 m | 极简体块（墙板/地基/屋顶/烟囱/门/窗），无小构件 |

每个 LOD GLB 都包含 `COL_House` 与全部 `ATT_*` 挂点；LOD2 不含独立门窗对象，门与窗合并为结构体块。

## 节点结构（LOD0）

- `SM_Structure_LOD0`：地基、墙板、转角柱、屋顶、烟囱、台阶、花箱、阳台、招牌（按材质分 surface）
- `SM_Door_LOD0`：门（对象原点在 `ATT_Door_Hinge`，绕 Z 轴旋转即可开门）
- `SM_Windows_LOD0`：全部窗户（木框 + 玻璃 + 窗棂 + 百叶）
- `COL_House`：碰撞代理盒
- `ATT_*`：交互挂点（见下表）

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） |
|---|---|---|
| `ATT_Entry` | entry | (-0.01, -3.15, 0.00) |
| `ATT_Door_Hinge` | door_hinge | (-0.55, -2.00, 0.45) |
| `ATT_Door_Handle` | door_handle | (0.39, -2.10, 1.50) |
| `ATT_Door_Interact` | door_interact | (-0.01, -2.55, 1.55) |
| `ATT_Chimney_Smoke` | smoke_emitter | (-1.80, 0.60, 6.30) |
| `ATT_Sign_Read` | sign | (3.55, -3.20, 1.50) |
| `ATT_Window_01` | window_interact | (-2.00, -2.35, 2.05) |
| `ATT_Window_02` | window_interact | (2.00, -2.35, 2.05) |
| `ATT_Window_03` | window_interact | (-2.00, 2.35, 2.05) |
| `ATT_Window_04` | window_interact | (-3.35, 1.00, 2.05) |
| `ATT_Window_05` | window_interact | (3.35, 1.00, 2.05) |

## 材质

| 材质 | 说明 | 贴图（`../_共享/textures/`） |
|---|---|---|
| `M_Plaster` | 灰泥墙面 | `plaster_albedo/normal/rough.png` |
| `M_Stone` | 石砌台基/台阶/压顶 | `stone_albedo/normal/rough.png` |
| `M_Wood` | 木板（阳台/花箱/招牌/门框） | `wood_albedo/normal/rough.png` |
| `M_WoodDark` | 深色木梁/立柱/封檐板 | `wood_dark_albedo/normal/rough.png` |
| `M_RoofTile` | 红陶瓦屋面/脊瓦 | `roof_tile_albedo/normal/rough.png` |
| `M_Brick` | 烟囱砖砌 | `brick_albedo/normal/rough.png` |
| `M_DoorPaint / M_Trim / M_Glass / M_Brass / M_LeafGreen / M_Flower* / M_Soil` | 纯 PBR 色（无贴图） | — |

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --only=house_cottage
```
