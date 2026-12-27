# 04_住宅建筑

模块化住宅建筑库：15 个标准模块自由拼装出不同住宅，每套住宅含 LOD0-2、外墙碰撞盒、门窗/招牌/阳台/烟囱/入口交互挂点。

![总览](00_总览.png)

## 一、标准模块库（`_模块/`）

![模块总览](_模块/00_模块总览.png)

15 个模块按 **2m 墙板网格 / 墙高 3.0m / 墙厚 0.24m / 地基顶面 z=0.45m** 对齐，每个模块有 `.blend`、`.glb`、规格与挂点记录在 [`_模块/modules_meta.json`](_模块/modules_meta.json) 与 [`_模块/README.md`](_模块/README.md)。

| 分组 | 模块 |
|---|---|
| 基础 | `foundation_4x4`、`foundation_6x4` |
| 墙体 | `wall_plain_2m`、`wall_window_2m`、`wall_door_2m`、`corner_post` |
| 屋顶 | `roof_gable_4x4`、`roof_gable_6x4`、`chimney` |
| 门窗（可交互） | `door_front`（铰链原点，绕 Z 开门）、`window_2m`（木框 + 玻璃 + 窗棂 + 百叶） |
| 构件 / 装饰 | `balcony_2m`、`sign_board`、`flower_box`、`step_2m` |

组合规则：墙中线矩形 W×D 上每 2m 放一块墙板，转角放 `corner_post`；`door_front` 铰链放在门洞左侧 (-0.55, 0, 0)，`window_2m` 放在窗洞 (0, 0, 0.95)；屋顶原点放在最上层墙顶；烟囱底部插入屋面约 0.5m；`step_2m` / `balcony_2m` 原点贴在墙外表面。

## 二、组合住宅

| 目录 | 占地（墙中线） | 层数 | 模块实例 | LOD0/1/2 三角面 | 特点 |
|---|---|---|---|---|---|
| [`01_一层小屋_house_small`](01_一层小屋_house_small/README.md) | 4×4 | 1 | 22 | 2,308 / 1,608 / 180 | 入门住宅：门 + 4 窗 + 烟囱 + 花箱 + 台阶 |
| [`02_二层住宅_house_two_story`](02_二层住宅_house_two_story/README.md) | 4×4 | 2 | 41 | 4,636 / 3,152 / 276 | 两层 + 外挑阳台 + 阳台门 + 8 窗 + 2 花箱 |
| [`03_门廊住宅_house_cottage`](03_门廊住宅_house_cottage/README.md) | 6×4 | 1 | 27 | 3,300 / 1,944 / 204 | 6×4 宽宅：双前窗 + 招牌 + 2 花箱 + 烟囱 |

每套住宅包含：`house_<slug>.blend`、`_lod0/1/2.glb`、`renders/`、`preview.png`、`lod_sheet.png`、`meta.json`、`README.md`。

节点结构（LOD0）：`SM_Structure_LOD0`（结构体）+ `SM_Door_LOD0`（原点在铰链）+ `SM_Windows_LOD0`（全部窗）+ `COL_House` + `ATT_*` 挂点。LOD2 不含独立门窗节点，全部合并进结构体。

## 三、共享贴图（`_共享/textures/`）

512² 可平铺 PBR 三件套（albedo / normal / rough）：`plaster`（灰泥）、`stone`（石砌）、`wood`（木板）、`wood_dark`（深色木梁）、`roof_tile`（红陶瓦）、`brick`（砖）。

## 四、重建

```powershell
# 贴图
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\gen_textures.py" --buildings

# 全部模块 + 3 套住宅 + 模块总览（Blender 5.3 后台）
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --all

# 只重建模块 / 只渲染总览 / 单套住宅
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --only=modules
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --only=gallery
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --only=house_small

# 合成预览 / 总览
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\finalize_previews.py" --only=buildings
```
