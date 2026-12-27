# 友好商店（Poké Mart）

FRLG 官方友好商店：蓝色方格瓦四坡顶 + 浅蓝白板材墙 + 门楣精灵球圆牌 + “SHOP” 红字 + 蓝色玻璃自动移门。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 占地 | 8.4 × 5.4 m，檐口高 3.95 m |
| 整体尺寸（含屋顶/门廊/台阶，米） | 11.00 × 9.41 × 6.57 |
| 屋顶 | 四坡顶（脊高 6.45 m） |
| 入口 | 自动玻璃移门，洞口 2.2 × 2.5 m |
| 碰撞体 | `COL_PokeMart` 盒 8.64 × 5.64 × 3.95 m |

## 建筑要点

- FRLG 官方友好商店外观：蓝色方格瓦四坡顶（脊高 6.45 m）+ 浅蓝白横向板材墙
- 门楣上方白底精灵球圆牌，左侧白底红字 “SHOP” 牌
- 蓝色玻璃自动感应双开移门 + 两侧白框蓝窗 + 灰色铺装前广场

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `poke_mart_lod0.glb` | 2993 | 0 m（默认） | 完整建筑：真开洞立面 + 窗框/窗台/过梁/窗台花箱 + 3D 文字招牌 + 全部装饰构件 + 独立门扇 |
| LOD1 | `poke_mart_lod1.glb` | 2225 | ≈70 m | 简化建筑：保留洞口、窗框玻璃、窗台、角板、腰线檐口、门廊/门套/招牌底板/徽记与主要装饰，去掉细条与小物件 |
| LOD2 | `poke_mart_lod2.glb` | 436 | ≈160 m | 极简体块：墙体盒 + 屋面坡板 + 门/窗色块 + 徽记/门廊/天窗等主要体量，无独立门扇 |

每个 LOD GLB 都包含 `COL_PokeMart` 与全部 `ATT_*` 挂点；LOD2 不含独立门扇节点，门以平面色块并入结构体。

## 节点结构

- `SM_Structure_LOD0/1/2`：墙体（真开洞）、窗、门框/门廊、台基与台阶、前广场、屋面与屋顶构件、文字招牌与徽记等
- 门扇（LOD0/1 独立节点）：`SM_Door_L`（对象原点在 `ATT_Door_Slide_L`，沿 X 轴向 左(-X) 滑动 0.95 m）；`SM_Door_R`（对象原点在 `ATT_Door_Slide_R`，沿 X 轴向 右(+X) 滑动 0.95 m）
- `COL_PokeMart`：碰撞代理盒（节点原点在盒中心）
- `ATT_*`：交互挂点（见下表）

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Entry` | entry | (0.00, -4.35, 0.00) |  |
| `ATT_Door_Slide_L` | door_slide | (-0.51, -2.70, 0.45) | 滑动方向 -1，行程 0.95 m，auto=True |
| `ATT_Door_Slide_R` | door_slide | (0.51, -2.70, 0.45) | 滑动方向 +1，行程 0.95 m，auto=True |
| `ATT_Door_Interact` | door_interact | (0.00, -3.50, 1.65) |  |
| `ATT_Sign_Read` | sign | (0.00, -3.55, 2.60) | mart_emblem |
| `ATT_Window_01` | window_interact | (-2.55, -3.17, 2.85) | 窗 1 |
| `ATT_Window_02` | window_interact | (2.55, -3.17, 2.85) | 窗 2 |
| `ATT_Window_03` | window_interact | (1.50, 3.17, 2.85) | 窗 3 |
| `ATT_Window_04` | window_interact | (-1.50, 3.17, 2.85) | 窗 4 |
| `ATT_Window_05` | window_interact | (4.67, -1.20, 2.85) | 窗 5 |
| `ATT_Window_06` | window_interact | (4.67, 1.20, 2.85) | 窗 6 |
| `ATT_Window_07` | window_interact | (-4.67, 1.20, 2.85) | 窗 7 |
| `ATT_Window_08` | window_interact | (-4.67, -1.20, 2.85) | 窗 8 |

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
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_public_buildings.py" -- --only=poke_mart
```
