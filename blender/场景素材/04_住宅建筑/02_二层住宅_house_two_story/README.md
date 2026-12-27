# 二层住宅（Two-storey Town House）

4×4 两层住宅：两层墙板与角柱叠放，二层带外挑阳台与阳台门，8 扇窗、2 扇门、2 个花箱，共 41 个模块实例。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 墙中线占地 | 4.0 × 4.0 m，2 层，檐口高 6.45 m |
| 整体尺寸（含屋顶/台阶，米） | 4.80 × 5.63 × 9.21 |
| 模块实例数 | 41（`foundation_4x4`×1、`wall_window_2m`×8、`wall_door_2m`×2、`wall_plain_2m`×6、`corner_post`×8、`roof_gable_4x4`×1、`chimney`×1、`balcony_2m`×1、`step_2m`×1、`flower_box`×2、`door_front`×2、`window_2m`×8） |
| 碰撞体 | `COL_House` 盒 4.24 × 4.24 × 6.45 m |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `house_two_story_lod0.glb` | 4636 | 0 m（默认） | 完整模块（墙板木构架、封檐板、窗棂百叶、花箱花朵、栏杆条、门芯板/合页） |
| LOD1 | `house_two_story_lod1.glb` | 3152 | ≈55 m | 简化模块（保留体块、屋面板、窗框玻璃、门板，去掉小装饰与细条） |
| LOD2 | `house_two_story_lod2.glb` | 276 | ≈140 m | 极简体块（墙板/地基/屋顶/烟囱/门/窗），无小构件 |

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
| `ATT_Entry` | entry | (0.99, -3.15, 0.00) |
| `ATT_Door_Hinge` | door_hinge | (0.45, -2.00, 0.45) |
| `ATT_Door_Handle` | door_handle | (1.39, -2.10, 1.50) |
| `ATT_Door_Interact` | door_interact | (0.99, -2.55, 1.55) |
| `ATT_Chimney_Smoke` | smoke_emitter | (-1.00, 0.50, 9.30) |
| `ATT_Balcony_Stand` | balcony_stand | (1.00, -2.57, 3.45) |
| `ATT_Window_01` | window_interact | (-1.00, -2.35, 2.05) |
| `ATT_Window_02` | window_interact | (1.00, 2.35, 2.05) |
| `ATT_Window_03` | window_interact | (-2.35, -1.00, 2.05) |
| `ATT_Window_04` | window_interact | (2.35, 1.00, 2.05) |
| `ATT_Window_05` | window_interact | (-1.00, -2.35, 5.05) |
| `ATT_Window_06` | window_interact | (1.00, 2.35, 5.05) |
| `ATT_Window_07` | window_interact | (-2.35, -1.00, 5.05) |
| `ATT_Window_08` | window_interact | (2.35, 1.00, 5.05) |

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
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --only=house_two_story
```
