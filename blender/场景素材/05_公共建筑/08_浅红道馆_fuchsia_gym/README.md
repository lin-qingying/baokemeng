# 浅红道馆（Fuchsia Gym）

毒 / 忍者主题：深色木构门廊与角柱 + 门口两盏红色纸灯笼 + 门面两侧黄铜手里剑（浅红道馆 · 阿桔 · 毒 · 粉红徽章）

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 占地 | 12.0 × 7.5 m，檐口高 5.05 m |
| 整体尺寸（含屋顶/门廊/台阶，米） | 15.20 × 12.26 × 6.42 |
| 屋顶 | 四坡顶（脊高 6.30 m） |
| 道馆 | 浅红市 · 馆主 阿桔 · 属性 毒 / 忍者 · 馆徽 粉红徽章 |
| 入口 | 双开木门，洞口 2.0 × 2.5 m |
| 碰撞体 | `COL_Gym` 盒 12.24 × 7.74 × 5.05 m |

## 建筑要点

- FRLG 官方道馆基底：金黄色横纹四坡大屋顶（檐口 5.05 m，脊高 6.30 m，出挑 0.85 m）+ 浅蓝白横向板材墙 + 白色勒脚/角板/檐口线脚
- 凸出入口门廊：金色门头板 + 奶白边框 + 两侧金色饰带 + 白色门框 + 红色斜纹装饰 + 蓝色玻璃双开门（独立节点，带视窗与黄铜拉手）
- 门头正中大号圆形馆徽：粉红徽章；左侧白底红字 “GYM” 牌；左前方白色立牌（红精灵球 + GYM 字）
- 正面 6 扇 + 侧面各 2 扇 + 背面 3 扇白框蓝玻璃窗（带微光），窗下一排小高窗；灰色铺装前广场 + 两级石台阶
- 毒 / 忍者主题：深色木构门廊与角柱 + 门口两盏红色纸灯笼 + 门面两侧黄铜手里剑（浅红道馆 · 阿桔 · 毒 · 粉红徽章）

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `fuchsia_lod0.glb` | 6999 | 0 m（默认） | 完整建筑：真开洞立面 + 窗框/窗台/过梁/窗台花箱 + 3D 文字招牌 + 全部装饰构件 + 独立门扇 |
| LOD1 | `fuchsia_lod1.glb` | 5563 | ≈70 m | 简化建筑：保留洞口、窗框玻璃、窗台、角板、腰线檐口、门廊/门套/招牌底板/徽记与主要装饰，去掉细条与小物件 |
| LOD2 | `fuchsia_lod2.glb` | 336 | ≈160 m | 极简体块：墙体盒 + 屋面坡板 + 门/窗色块 + 徽记/门廊/天窗等主要体量，无独立门扇 |

每个 LOD GLB 都包含 `COL_Gym` 与全部 `ATT_*` 挂点；LOD2 不含独立门扇节点，门以平面色块并入结构体。

## 节点结构

- `SM_Structure_LOD0/1/2`：墙体（真开洞）、窗、门框/门廊、台基与台阶、前广场、屋面与屋顶构件、文字招牌与徽记等
- 门扇（LOD0/1 独立节点）：`SM_Door_L`（对象原点在 `ATT_Door_Hinge`，左侧 铰链，绕 Z 旋转 -95° 开门）；`SM_Door_R`（对象原点在 `ATT_Door_Hinge_R`，右侧 铰链，绕 Z 旋转 +95° 开门）
- `COL_Gym`：碰撞代理盒（节点原点在盒中心）
- `ATT_*`：交互挂点（见下表）

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Entry` | entry | (0.00, -5.60, 0.00) |  |
| `ATT_Door_Hinge` | door_hinge | (-0.95, -4.15, 0.45) | 铰链，left，-95° |
| `ATT_Door_Hinge_R` | door_hinge | (0.95, -4.15, 0.45) | 铰链，right，+95° |
| `ATT_Door_Handle` | door_handle | (0.00, -4.25, 1.55) |  |
| `ATT_Door_Interact` | door_interact | (0.00, -4.90, 1.60) |  |
| `ATT_Gym_Emblem` | gym_emblem | (0.00, -4.55, 3.50) | 道馆徽记 · 粉红徽章 |
| `ATT_Gym_Challenge` | gym_challenge | (0.00, -5.30, 0.30) |  |
| `ATT_Sign_Read` | sign | (-5.35, -5.55, 1.35) | standing_board |
| `ATT_Window_01` | window_interact | (-5.00, -4.22, 3.02) | 窗 1 |
| `ATT_Window_02` | window_interact | (-3.62, -4.22, 3.02) | 窗 2 |
| `ATT_Window_03` | window_interact | (-2.35, -4.22, 3.02) | 窗 3 |
| `ATT_Window_04` | window_interact | (2.35, -4.22, 3.02) | 窗 4 |
| `ATT_Window_05` | window_interact | (3.62, -4.22, 3.02) | 窗 5 |
| `ATT_Window_06` | window_interact | (5.00, -4.22, 3.02) | 窗 6 |
| `ATT_Window_07` | window_interact | (2.70, 4.22, 3.02) | 窗 7 |
| `ATT_Window_08` | window_interact | (0.00, 4.22, 3.02) | 窗 8 |
| `ATT_Window_09` | window_interact | (-2.70, 4.22, 3.02) | 窗 9 |
| `ATT_Window_10` | window_interact | (6.47, -1.90, 3.02) | 窗 10 |
| `ATT_Window_11` | window_interact | (6.47, 1.90, 3.02) | 窗 11 |
| `ATT_Window_12` | window_interact | (-6.47, 1.90, 3.02) | 窗 12 |
| `ATT_Window_13` | window_interact | (-6.47, -1.90, 3.02) | 窗 13 |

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
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_public_buildings.py" -- --only=fuchsia
```
