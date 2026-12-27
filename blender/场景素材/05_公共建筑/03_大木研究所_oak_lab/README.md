# 大木研究所（Oak's Lab (Pallet Town)）

FRLG 官方大木研究所：淡柠檬黄砖墙 + 平屋顶蓝灰玻璃格天窗 + 暗红屋顶设备箱 + 檐下 4 个圆舷窗 + 红棕框蓝窗 + 绿色木门。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 占地 | 13.0 × 7.0 m，檐口高 5.45 m |
| 整体尺寸（含屋顶/门廊/台阶，米） | 16.00 × 11.02 × 7.30 |
| 屋顶 | 平屋顶（女儿墙 6.27 m，玻璃格天窗 + 设备箱） |
| 入口 | 双开木门，洞口 1.4 × 2.5 m |
| 碰撞体 | `COL_OakLab` 盒 13.24 × 7.24 × 5.45 m |

## 建筑要点

- FRLG 官方大木研究所外观：淡柠檬黄砖墙 + 平屋顶；屋面为蓝灰玻璃格天窗（深色钢格框）+ 钢板女儿墙压顶
- 屋顶右后方暗红色方形设备箱（带黑色格栅与通风口）
- 檐下一排 4 个圆形舷窗（白环 + 黄铜圈 + 蓝玻璃），下方左右各一扇红棕框蓝玻璃大窗（带红棕过梁/窗台）
- 正中绿色木门（上带蓝玻璃视窗 + 白框 + 黄铜拉手）
- 门前灰色铺装前广场 + 三级石台阶

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `oak_lab_lod0.glb` | 3356 | 0 m（默认） | 完整建筑：真开洞立面 + 窗框/窗台/过梁/窗台花箱 + 3D 文字招牌 + 全部装饰构件 + 独立门扇 |
| LOD1 | `oak_lab_lod1.glb` | 2864 | ≈70 m | 简化建筑：保留洞口、窗框玻璃、窗台、角板、腰线檐口、门廊/门套/招牌底板/徽记与主要装饰，去掉细条与小物件 |
| LOD2 | `oak_lab_lod2.glb` | 404 | ≈160 m | 极简体块：墙体盒 + 屋面坡板 + 门/窗色块 + 徽记/门廊/天窗等主要体量，无独立门扇 |

每个 LOD GLB 都包含 `COL_OakLab` 与全部 `ATT_*` 挂点；LOD2 不含独立门扇节点，门以平面色块并入结构体。

## 节点结构

- `SM_Structure_LOD0/1/2`：墙体（真开洞）、窗、门框/门廊、台基与台阶、前广场、屋面与屋顶构件、文字招牌与徽记等
- 门扇（LOD0/1 独立节点）：`SM_Door_L`（对象原点在 `ATT_Door_Hinge`，左侧 铰链，绕 Z 旋转 -95° 开门）
- `COL_OakLab`：碰撞代理盒（节点原点在盒中心）
- `ATT_*`：交互挂点（见下表）

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Entry` | entry | (0.00, -4.95, 0.00) |  |
| `ATT_Door_Hinge` | door_hinge | (-0.60, -3.50, 0.45) | 铰链，left，-95° |
| `ATT_Door_Handle` | door_handle | (0.42, -3.64, 1.65) |  |
| `ATT_Door_Interact` | door_interact | (0.00, -4.20, 1.70) |  |
| `ATT_Window_01` | window_interact | (-3.50, -3.97, 2.65) | 窗 1 |
| `ATT_Window_02` | window_interact | (3.50, -3.97, 2.65) | 窗 2 |
| `ATT_Window_03` | window_interact | (3.60, 3.97, 2.75) | 窗 3 |
| `ATT_Window_04` | window_interact | (0.00, 3.97, 2.75) | 窗 4 |
| `ATT_Window_05` | window_interact | (-3.60, 3.97, 2.75) | 窗 5 |
| `ATT_Window_06` | window_interact | (6.97, -1.50, 2.75) | 窗 6 |
| `ATT_Window_07` | window_interact | (6.97, 1.50, 2.75) | 窗 7 |
| `ATT_Window_08` | window_interact | (-6.97, 1.50, 2.75) | 窗 8 |
| `ATT_Window_09` | window_interact | (-6.97, -1.50, 2.75) | 窗 9 |

## 材质与贴图

| 材质 | 说明 | 贴图（`../_共享/textures/`，512² 可平铺） |
|---|---|---|
| `M_RoofRedGrid` | 宝可梦中心红橙方格瓦屋顶 | `roof_red_grid_*` |
| `M_RoofBlueGrid` | 友好商店蓝色方格瓦屋顶 | `roof_blue_grid_*` |
| `M_RoofGoldRibbed` | 道馆金色横纹屋顶 | `roof_gold_ribbed_*` |
| `M_SidingWhite` | P.C / 道馆 / 商店浅蓝白横向板材墙 | `siding_white_*` |
| `M_BrickYellow` | 大木研究所淡柠檬黄砖墙 | `brick_yellow_*` |
| `M_Paving` | 前广场灰色铺装地砖 | `paving_*` |
| `M_Stone / M_StoneDark / M_WoodDark / M_Brick` | 台基、石灯笼、巨石、木构、砖饰（主题装饰） | `stone_*` / `stone_dark_*` / `wood_dark_*` / `brick_*` |
| `M_GlassGlow / M_GlassSky / M_DoorBlue / M_DoorGreen / M_Brass / M_TrimWhite / M_AccentRed / M_IronDark / M_LampGlow / M_Lava / M_NeonViolet / M_Water` | 玻璃/门窗/黄铜/线脚/红色字与饰条/铁件/自发光/熔岩/霓虹/水面 | — |

## LOD 对比

![lod](lod_sheet.png)

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_public_buildings.py" -- --only=oak_lab
```
