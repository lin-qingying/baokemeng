# P0 现有工程审计 + PPWorld 技术原型 V2 验收记录

> 只读审计现有工程；原 KMAP、world3d.gd、GLB 与 PBR 资产均未删除、未改写（仅将 4 张叶片 RGBA 贴图的导入压缩模式从 VRAM 压缩改为无损，以保留 alpha）。
> 实际地图内容与场景美术风格将在后续阶段重新实现，本阶段只验证地图引擎底层。
> 2026-12-27 目录整理：遗留场景/脚本/数据/资产/工具迁入 `game/legacy/`；`pp_prototype.gd` 更名 `scripts/pp_engine.gd`，`pp_prototype.tscn` 更名 `scenes/pp_baseline.tscn`；本文中的路径已同步为整理后的位置。

## 1. 现有数据现状

| 数据 | 位置 | 结论 |
|---|---|---|
| KMAP v2 | `legacy/data/kanto/kanto.kmap`（110,956 B，magic `KMAP`，version 2） | 328×331 格、1 格≈1m；只有 2D 地形编号层 + 29 栋建筑对象 + 区域/路牌/出生点；**无高度场、无材质权重、无连续道路/河流矢量** |
| 全球地理蓝图 | `legacy/data/world_v0.2.json`（205 KB） | 10 地区 / 19 海岸 / 17 山脉 / 9 河流 / 10 枢纽；等距圆柱投影（20 px/deg，7200×3600 画布），星球半径 3200 km；仅 2D 矢量与文本，无高程栅格 |
| 旧 2D 世界 | `legacy/data/world_scene_meta.json`、`legacy/map_v0.2/` | 450×225 图块总览与旧 2D 脚本，属遗留资产，不参与新引擎 |

## 2. 现有脚本现状

| 脚本 | 行数 | 职责与问题 |
|---|---|---|
| `legacy/scripts/world3d.gd` | 930 | 读 KMAP → 贪心合并生成平面地形/水面/建筑/植被/角色/相机/碰撞/UI 全部耦合在单脚本；**无 Chunk、无流式加载、无 LOD、无缓存预算、无异步、无遮挡淡化、无导航**；地形为 y=0 平面 |
| `legacy/scripts/world_scene.gd` / `legacy/scripts/map_scene.gd` / `scripts/ui_demo.gd` | 305 / 618 / 476 | 旧 2D 总览与 UI 演示，与地图引擎无关 |

## 3. 现有资产现状

- 总计 289 个文件、约 326.8 MB。
- 10 个 GLB：4 种乔木 + 4 种小植被 + 2 种岩石；角色 `char/Player.glb`。
- 10 套 2K PBR 材质、1 张 2K HDRI、水面法线贴图。
- 性能风险：乔木与草簇为摄影测量高面数资产（例如 jacaranda 约 31 万三角形/棵、island_a 约 7 万、fir 约 4.1 万、grass_clump 约 2.1 万），且树木网格只有顶点+UV、无顶点法线；单叶为厘米级几何，斜俯视下几乎不可见。
- 原型处理：运行时合并网格并补算法线；树木只保留主干/枝条，树冠用低面数代理网格（约 200 三角形）表现，后续由正式风格化资产替换；降低草簇密度。4 张 `*_rgba1k.png` 叶片贴图改为无损导入以保留 alpha。

## 4. 性能现状

- 现有 `world3d.gd` 没有任何性能采集入口，无法给出可信基线；原型新增 `--metrics=<json>` 采集平均 FPS、1% Low、帧时间、Draw Calls、图元数、RAM/VRAM、Chunk 构建耗时、LOD 切换次数。
- 原型的 Chunk 尺寸、采样间距、LOD 阈值、加载半径、并发数、缓存上限全部是**初始测试值**，需在真实地图与正式资产确定后再冻结。

## 5. PPWorld 地图引擎 V2（引擎能力与旧原型回归基线）

### 数据规范与离线构建（format_version=2）

源数据与构建产物：`data/ppworld/`（32/128m 变体在 `data/ppworld_variants/chunk_32|128/`）

- `manifest.json`、`coordinate_system.json`（V2）
- `terrain/height/*.hgt`：PPHT v2，16-bit 全局统一量化高度瓦片（65×65 采样，1m 间距）
- `terrain/material_weights/*.wgt`：PPWT v2，RGBA8 四层权重（草/土/岩石/沙）
- `terrain/surface_type/*.srf`：**PPST v2**，u8 地表类型（0 自然 / 1 土路 / 2 岩石 / 3 沙地 / 4 石板路 / 5 石桥 / 6 木桥 / 7 泥地 / 8 隧道 / 9 水面）
- `geography/surface_masks/*.msk`：**PPGM v2**，u8 位掩码（bit0 land / bit1 water / bit2 wetland）
- `geography/rivers/rivers.json`、`geography/lakes/lakes.json`：河流折线；**2 个湖泊/池塘矢量多边形**（镜湖、西林塘，含水位/深度/面积/Chunk 引用）与**西侧海洋**（海平面 0.0，海岸公式与海洋 Chunk 列表）；地形构建时已刻蚀湖床、海岸与隧道通道
- `infrastructure/roads/roads.json`：连续矢量源 + **surface 段**（石板路 76.9..124.0m、石桥 306.5..330.3m、隧道 337.3..361.1m）+ 石桥参数 + 隧道底板轮廓 + **8 个连接节点**（endpoint / village_gate / village_center / village_east / bridge_start / bridge_end / tunnel_start / tunnel_end）+ **装饰物放置规则**（7 条，展开为路灯/围栏/路牌）
- `terrain/special_geometry/special_geometry.json`：**3 个 Special Geometry**（村庄入口石拱门、山脚洞穴口、山崖瀑布），含 AABB、关联 Chunk、独立 Box 碰撞、nav_blocks
- `objects/landmarks/landmarks.json`：**36 个地标**（路牌 4 / 路灯 10 / 围栏 20 / 箱子 2），稳定唯一 ID（`lm_<road_id>_<rule_id>_<序号>` / `lm_<名称>`）、初始交互状态、重要标记、碰撞与导航障碍
- `objects/vegetation/*.veg` + `vegetation.json`：1449 个实例（24 字节二进制记录）+ **简化碰撞规格**（tree=capsule、rock=box、small=none）
- `settlements/buildings.json`：6 栋建筑实例
- `build/navigation/*.nav`：PPNV v2，65×65 可行走标记 + 导航高度；已排除坡度、水域（河/湖/海）、建筑、地标、Special Geometry、树木/岩石简化碰撞，并保留桥面高度与隧道底板
- `build/index.json`（资源引用 + SHA-256 哈希 + 逐块对象引用 + 统计）、`build/terrain/fallback_coarse.hgt`（4m 粗网格回退）

工具：
- `tools/ppworld_build.py`：确定性增量构建（内容哈希相同跳过写盘），支持 `--chunk-size=32|64|128`
- `tools/ppworld_verify.py`：**28 项**源数据/边界/哈希/跨块/贴合/扩展层校验，输出 `build/validation_report.json`
- `tools/ppworld_migrate.py`：**版本迁移工具**——检测旧版本/旧格式/缺失图层，旧版本先备份 `manifest/index/coordinate_system` 到 `build/migration_backup_v{n}/` 再调用构建器迁移重建并校验，输出 `build/migration_report.json`；`--self-test` 5 项检测逻辑自检

### 运行时地图引擎（Godot 4.8，`scripts/pp/`）

| 模块 | 职责 |
|---|---|
| `pp_coords.gd` | 经纬度 → 全球等距圆柱 → 本地切平面投影（米，double 中间量）互转与自检 |
| `pp_world_data.gd` | 线程安全读取二进制瓦片/矢量/实例；解析高度/权重/Surface/Mask/植被/导航；湖泊/地标/Special Geometry 表；Surface/Mask/导航/湖泊查询；版本检测 |
| `pp_terrain_chunk.gd` | Heightfield → ArrayMesh（65/33/17 三级规则网格 + 跨块中心差分法线 + 边界裙边）；低精度回退网格 |
| `pp_road_river.gd` | 连续折线 0.5m 采样；道路 surface 段裁切（土路/石板路/石桥石护栏/木桥/隧道石壁+拱顶+洞口框）；河流片段；湖泊多边形按 Chunk 裁切+三角化；海洋海平面水面片 |
| `pp_chunk_manager.gd` | 观察点（可多个）视锥+距离优先级队列；WorkerThreadPool 后台读取；**SSE LOD**；卸载与引用计数；道路/河流/湖泊/海洋片段；Special Geometry 与地标节点；MultiMesh 植被与**树木/岩石简化碰撞**；树冠/地标遮挡策略与可见性锁定；画质档位配置；地标交互状态 API；桥面/水域/地表查询；统计 |
| `pp_special_geometry.gd` | 石拱门（立柱+半圆拱环+拱顶石）、洞穴口（黑暗洞口+石框）、瀑布（水幕+水雾）程序化网格与 Box 碰撞 |
| `pp_landmarks.gd` | 路牌/路灯/围栏/箱子程序化网格、独立碰撞、交互状态应用（read/lit/opened）、AABB 与淡化 |
| `pp_building.gd` | 建筑实例程序化生成（PBR 模块化：石基/墙体/木构/屋顶/门窗/烟囱） |
| `scripts/pp_engine.gd` + `scenes/pp_baseline.tscn` | 原型主场景：环境、建筑、角色移动（地表速度系数）、Enter 地标交互、两种摄像机配置、遮挡策略、UI、画质档位、截图/性能采集/自动自检 CLI |
| `shaders/pp_terrain_blend.gdshader` | 四层地表混合 |
| `shaders/pp_canopy.gdshader` | 树冠代理着色 + INSTANCE_CUSTOM 逐实例遮挡淡化 |

### V2 扩展功能要点

1. **Special Geometry**：石拱门横跨村庄入口道路；洞穴口位于山脚；瀑布位于山崖（高约 21.6m）；三者按 AABB 关联 Chunk、运行时按 Chunk 引用计数创建/释放，碰撞为独立 BoxShape，离线导航已排除。
2. **Surface Type + Geographic Mask**：每块 PPST/PPGM 瓦片；查询 API `surface_type_world` / `mask_at_world`；泥地/湿地移动速度系数 0.55、石板路 1.05、土路 0.95；水面不可走；湿地可走但减速。
3. **水体扩展**：镜湖与西林塘为矢量多边形（刻蚀湖床、沙/泥岸、按 Chunk 裁切三角化水面）；西侧海洋/海岸（海平面 0、海岸线地形过渡、海面 Chunk 水面片、沙岸/湿地掩码）；瀑布由 Special Geometry 表现；导航/水查询统一识别 river / lake / sea。
4. **道路扩展**：石板路（村庄段）、石桥（桥面+石护栏）、隧道（刻蚀通道 + 石壁/拱顶/洞口框）、surface_segments、8 个连接节点、7 条装饰物放置规则并展开为稳定 ID 的地标。
5. **地标/静态物体**：36 个地标，路牌/路灯/围栏/箱子；`nearest_interactive` / `interact` / `interact_nearest` / `get_landmark_state` / `set_landmark_state`；状态跨 Chunk 卸载重载持久化；重要对象标记 `important`。
6. **碰撞与导航**：树木 CapsuleShape3D、岩石 BoxShape3D 简化碰撞按 Chunk 挂载（共 2653 个形状）；导航源离线排除树干/岩石/地标/Special Geometry/建筑/水域；玩家 `_can_walk` 与导航单元 4 角点一致，支持全部障碍。
7. **LOD/可见性/画质**：LOD 由屏幕空间误差（SSE）阈值选择并带细化滞回；`set_observers([...])` 多观察点可见性接口；重要对象遮挡不淡化 + `set_visibility_lock`；`set_occlusion_policy` 可配置 trees/buildings/landmarks/important 策略；`--quality=low|medium|high` 只改运行时阴影/SSAO/植被小物体密度/SSE 阈值/加载预算，不改源数据。
8. **版本迁移**：`ppworld_migrate.py` 支持未初始化/旧格式/旧版本/缺图层检测，旧版本备份后重建并校验；本次实测 64m 与 32/128m 三套 v1 数据均迁移到 v2 且校验 28/28 通过。

### 验证结果（全部通过）

| 测试 | 结果 | 说明 |
|---|---|---|
| 离线校验 `ppworld_verify.py` | **28/28**（64m，及 32/128m 变体均 28/28） | 新增：surface/mask 瓦片结构与跨块一致、地表分类（湖/海/河/石板路/石桥/隧道/土路/湿地）、湖泊与海洋、道路扩展/节点/隧道刻蚀/装饰规则、Special Geometry、地标与装饰规则放置/导航阻挡/状态、植被碰撞规格/水域排除/树岩导航排除、水域湿地隧道导航、图层完整性 |
| 运行时自检 `--selftest` | **28/28**（64m 与 32m 变体均通过） | 新增 9 项：Special Geometry 节点与碰撞射线、Surface/Mask 查询与泥地减速、湖泊/海洋/道路 surface 渲染片段、地标交互与状态持久化、树木/岩石简化碰撞与导航排除、SSE LOD 阈值响应、多观察点可见性、遮挡策略与可见性锁定、版本迁移状态 |
| 质量/可靠性测试 `--qualitytest` | **9/9** | 解析器容错覆盖 PPHT/PPWT/PPNV/PPST/PPGM（拒绝截断/version=3/坏 magic/坏坐标）；版本=2；损坏回退；LOD 无裂缝；LRU 缓存；加载取消；快速往返内存稳定；资源释放；画质档位（low 阴影/SSAO 关、小植被实例 325 vs high 799） |
| 压力/稳定性 `--stresstest` | **7/7 项检查通过** | 快速传送/往返、队列清空、加载上限、无回退、卸载与重载、LOD 切换；本次采集期间同机存在其它 Godot 编辑器/演示渲染进程，FPS 数值仅作参考，以 `build/stress_report.json` 为准 |
| 版本迁移 `ppworld_migrate.py` | 自检 **5/5**；实测迁移 64/32/128 三套数据成功 | 模拟 v1 + 删除 `c_2_2.srf`：检测 `needs_migration` → 备份 v1 → 重建 → 校验 28/28 → `up_to_date`，见 `build/migration_report.json` |
| 关键离线统计 | 36 Chunk / 36 地标 / 3 Special Geometry / 2 湖泊 / 6 海洋 Chunk / 水域格 13629 / 湿地格 3591 / 植被 1449 / 导航可走格 126666 | 边界高度差 0、surface/mask 跨块差 0、量化误差 0.000549m |

视觉抽查截图：`.screenshots/pp_v2_village.png`（石拱门/石板路/路灯/路牌/箱子）、`.screenshots/pp_v2_lake.png`（镜湖/沙泥岸）、`.screenshots/pp_v2_tunnel.png`（石桥与隧道口）、`.screenshots/pp_v2_waterfall.png`（山崖瀑布）。

### P9 编辑器与构建器

- 构建器：`tools/ppworld_build.py` 支持全量/增量构建、内容哈希跳过、哈希写入索引、校验报告；`tools/ppworld_verify.py` 输出 `build/validation_report.json`；`tools/ppworld_migrate.py` 负责版本迁移。
- 编辑器：`addons/ppworld_editor/`（EditorPlugin，已在 `project.godot` 启用）：
  - 右侧停靠面板：Chunk 列表（Spatial Inspector）、高度范围、LOD 列表、植被数量、导航可行走比例、碰撞配置、跨块对象引用。
  - Build Manager：一键「构建」（增量）/「校验」按钮与菜单项，输出日志到面板。
  - 3D 视口叠加：显示所有 Chunk 边界（选中块高亮并标注 ID）。
  - 说明：Terrain/Material/Water/Road/Vegetation 画笔与撤销重做不在本次实现范围（按要求仅排除地图编辑器）。

### 尚未实现 / 后续

- P9 编辑器的交互式地形/材质/水体/道路/植被画笔、撤销重做、实时源数据写回（当前提供 Chunk 检查、构建、校验与 3D 边界叠加）。
- 长时间运行（小时级）与正式美术资产下的性能基线；Chunk 尺寸、采样间距、LOD 阈值、缓存预算在真实地图与正式资产确定后冻结。
- 真实世界投影冻结、Floating Origin 评估、正式地图内容与场景美术风格（按要求后续重新实现）。

## 6. 运行命令

```powershell
# 1) 离线构建（增量）+ 数据校验 + 版本迁移检测
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_build.py
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_verify.py
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_migrate.py
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_migrate.py --self-test

# 2) 原型运行（默认 2.5D 跟随镜头；Enter 交互；C 切换总览；F3 调试信息；--quality=low|medium|high）
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn -- --quality=low --spawn=-104,-56

# 3) 运行时自动自检（报告路径用 res:// 相对项目目录）
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn -- --selftest=res://data/ppworld/build/selftest_runtime.json

# 4) 性能采集（示例：森林）
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn -- --spawn=95,-95 --dist=30 --metrics=res://data/ppworld/build/perf_forest.json --metrics-time=5 --warmup=3

# 5) 压力/稳定性测试
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn -- --stresstest=res://data/ppworld/build/stress_report.json

# 6) 质量/可靠性测试
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn -- --qualitytest=res://data/ppworld/build/quality_report.json

# 7) 多尺寸 Chunk 变体（构建/校验/运行）
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_build.py --chunk-size=32
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_verify.py --chunk-size=32
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/pp_baseline.tscn -- --chunk-size=32

# 8) 编辑器：Godot 4.8 打开 game/project.godot，右侧 PPWorld 面板（Chunk 检查 / 构建 / 校验 / 3D 边界叠加）
```

## 7. 关都地区第一块正式区域：真新镇（Pallet Town）

> 区域数据根：`game/data/ppworld_regions/pallet_town/`；设计源在 `design/`；旧原型 `game/data/ppworld/` 完整保留作为回归测试，未改写源数据。
> 产物仍遵循 PPWorld V2 契约（`format_version=2`，未升级格式）；区域元数据以**追加字段**写入 `build/index.json` 的 `region` 与 `manifest.json` 的 `region`，旧原型无该字段时运行时走兼容回退。

### 7.1 区域规格（默认设计）

| 项 | 值 |
|---|---|
| 世界范围 | 512×512 m，原点居中（-256..256），+X 东 / +Z 南 / +Y 上 |
| Chunk | 8×8 = 64 块，每块 64m，1m 采样，65×65 采样点 |
| 高度量化 | -8..64 m，16-bit 统一量化（1 LSB≈0.001099m，实测最大量化误差 0.000549m） |
| 海平面 | 0.0 m；南侧海洋/沙滩，沙滩宽约 14m，海岸过渡带宽 26m |
| 地形骨架 | 镇中心整平台地 4.6m（椭圆 54×50m）、北侧缓坡通往 1 号道路（+0.010m/m）、东西/北侧低模山丘（9~11m）、真新池塘盆地、道路走廊横断面整平 |
| 水系 | 南侧海洋（16 个海洋 Chunk）、真新小溪（399.1m，西侧缓坡→北口木桥→池塘）、真新池塘（多边形湖泊 531㎡，水位 3.826m，跨 2 Chunk） |
| 道路 | `road_main` 403.9m（土路 + 石板广场段 240.5..298.5m + 跨溪木桥 127.3..133.2m）；`road_lab_path` 30.0m 土路；`road_pier` 33.0m 木栈桥（整段木桥面，高出海面 0.9m） |
| 建筑 | 3 栋：大木研究所（style 1，带院子围栏/院门/花坛）、主角家（style 0）、劲敌家（style 2）；旋转建筑已按朝向参与碰撞/遮挡 AABB 与导航阻挡 |
| 地标 | 68 个：路牌 5（重要 5，含“真新镇路牌/大木研究所/海边栈桥/1号道路”）、路灯 10、木栅栏 45（研究所院子 + 北口乡道）、木箱 2、花坛 6 |
| Special Geometry | 1 个：`sg_wood_arch_north` 真新镇北口木牌坊（程序化立柱/横梁/牌匾/小坡顶 + 独立 Box 碰撞 + 导航障碍） |
| 植被 | 4644 实例：tree_island_a 314 / tree_island_b 275 / tree_fir 60 / tree_jacaranda 218 / fern 374 / shrub_a 524 / grass_clump_a 1963 / flower_clump 607 / boulder 156 / rock_moss 153；树木/岩石 1176 个参与简化碰撞与导航排除 |
| 导航 | 204501 / 263169 采样可走（77.7%）；包含主路跨溪木桥与海边木栈桥桥面；水域/建筑/地标/特殊几何/树岩已排除 |
| 地表/掩码 | 水域 56805 格、湿地 4388 格；surface 类型覆盖 natural/dirt/rock/sand/stone_paved/wood_bridge/mud/water（隧道层未使用，合法空数据） |
| 风格表现层 | `style.preset=handdrawn_ghibli`：程序化天空（暖地平线/冷天顶）、暖阳 + 冷天光环境色、柔和阴影、雾、地表/水体/建筑/植被色调；仅运行时表现参数，不改地形数据 |

### 7.2 设计数据格式（design/）

- `design/region.json`：区域元数据与运行时/自检配置
  - `world`（范围/Chunk/采样/高度范围/海平面）、`spawn`（出生点）、`poi`（POI 列表）
  - `zones`：分区规则（`circle`/`rect` + `priority` + `require: {water/surface/mask_bit/height_min/height_max}`），运行时 `_zone_name` 直接读取
  - `style`：表现层配置（`sky`/`sun`/`ambient`/`tonemap`/`glow`/`ssao`/`fog`/`terrain`/`water`/`material_tints`/`vegetation_tints`/`far_plane_color`）
  - `selftest`：碰撞测试点、导航路线（含跨桥要求）、导航一致点、海面采样点、箱/灯/牌交互 ID、期望 Special Geometry/地标/地表/节点类型、渲染期望与观察点
- `design/layout.json`：地形与放置设计源
  - `terrain`：`base_height`、`north_rise`、`low_freq`（sin + 两级 fbm）、`hills`（高斯山丘/盆地）、`plateaus`（椭圆台地整平）、`coast`（海岸线公式/岸高/过渡带/海深）、`rivers`（折线 + 半宽/水位剖面 + 河床/河岸参数）、`lakes`（中心/半径/深度/扰动种子 + 湖岸参数）、`weights`（岩石坡度/高度阈值与湿地带宽）
  - `navigation.max_slope`、`plazas`（圆形石板广场）
  - `roads`：折线、宽度、默认 surface、`flatten`（道路走廊整平）、`surface_segments`（按锚点/弧长）、`bridge`（`auto_over_river` 或 `whole_road`/显式弧长，支持 `wood_bridge`/`stone_bridge`）、`tunnel`（可选，区域未用）、`nodes`、`decoration_rules`（按 `s_range_points`/`at_s_points` 解析为弧长并展开为地标）
  - `buildings`、`fence_runs`（沿线段自动切分 2.2m 木栅栏）、`flower_beds`、`landmarks`（静态路牌/路灯/木箱/花坛）
  - `special_geometry`（可按道路锚点放置 `wood_arch`/`stone_arch` 等）
  - `keepout_areas` 与 `vegetation.rules`（区域/步长/密度/资产权重与缩放/高度坡度/海岸范围约束/避让道路/河流/湖泊/海岸/建筑/地标/SG/keepout）
- 可选扩展：`design/` 可继续扩展高度图/高度补丁/mask 覆盖文件（当前构建器已支持高度补丁式 hills/plateaus/coast/rivers/lakes 参数与权重阈值，未使用独立外部高度图文件）。

### 7.3 改造内容

1. **构建器 `tools/ppworld_build.py`**
   - 新增区域设计驱动构建：`--region=<id>` / `--design=<dir>` / `--out=<dir>` / `--chunk-size=32|64|128` / `--force`；无区域参数时保持原原型构建逻辑与产物不变。
   - 区域构建读取 `design/region.json` + `design/layout.json`，生成：高度（低频起伏+山丘+台地整平+海岸/河湖刻蚀+道路走廊整平+可选隧道刻蚀）、权重/Surface/Mask、道路/桥/节点/装饰规则、建筑、地标（含围栏段/花坛/道路规则展开）、Special Geometry（`wood_arch`）、植被、导航、`build/index.json`、`manifest.json`、`coordinate_system.json`、`build/terrain/fallback_coarse.hgt`；支持内容哈希增量跳过写盘。
   - 区域元数据（含构建时解析的 `resolved_samples` 与 `render_expect`）写入 `index.region` / `manifest.region`。
2. **校验器 `tools/ppworld_verify.py`**
   - 新增 `--region=<id>` / `--data=<dir>` 区域模式（31 项校验：设计一致性、瓦片/哈希/边界、道路/河流/桥、建筑/植被、导航连通（含跨溪桥与木栈桥路线）、地表分类、湖泊/海洋、道路扩展与走廊整平、Special Geometry、地标规则/状态、植被碰撞/水域排除、水域/湿地/桥面导航、图层完整性、回退资源等）；无区域参数保持原型 28 项校验不变。
3. **迁移工具 `tools/ppworld_migrate.py`**
   - 支持 `--region=<id>` / `--data=<dir>`；区域缺文件/旧版本可增量修复重建并自动校验；保留原型 `--chunk-size` 与 `--self-test`。
4. **运行时去硬编码**
   - `pp_world_data.gd`：读取 `index.region`，新增 `has_region()/region_name()/region_title()/spawn_point()/style_config()/selftest_config()/zone_name_at()`；旧原型无 region 时返回兼容默认。
   - `pp_engine.gd`：区域名/标题/出生点/分区名从区域数据读取；区域风格在 `_build_materials`（材质/地表/水体色调）与 `_build_environment`（程序化天空/暖阳/冷天光/雾/曝光/SSAO）中应用；旋转建筑 AABB 修正；自检全部关键点/期望/路线/观察点从 `selftest` 配置读取；保留 `--data=` 加载与原型回退分支。
   - `pp_landmarks.gd`：新增 `flower_bed` 花坛程序化网格（木框+土+花茎花朵）。
   - `pp_special_geometry.gd`：新增 `wood_arch` 木牌坊程序化网格（立柱/横梁/牌匾/坡顶）。
   - `pp_chunk_manager.gd`：支持多道路片段（`road_nodes` 列表、跨道路 surface 合并与卸载释放），木桥/木栈桥 `wood_bridge` surface 渲染与护栏沿用既有管线。

### 7.4 区域命令

```powershell
# 构建（增量）/ 强制重建
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_build.py --region=pallet_town
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_build.py --region=pallet_town --force

# 校验 / 迁移检测与修复
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_verify.py --region=pallet_town
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_migrate.py --region=pallet_town
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_verify.py --data=game/data/ppworld_regions/pallet_town

# 运行真新镇样板区域
.tools\Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_baseline.tscn -- --data=res://data/ppworld_regions/pallet_town/

# 运行时自检（报告路径用 res://）
.tools\Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_baseline.tscn -- --data=res://data/ppworld_regions/pallet_town/ --selftest=res://data/ppworld_regions/pallet_town/build/selftest_runtime.json

# 截图示例（出生点/镇中心/海岸/北出口）
.tools\Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_baseline.tscn -- --data=res://data/ppworld_regions/pallet_town/ --spawn=2,146 --yaw=180 --dist=42 --pitch=46 --shot="D:/code/精灵宝可梦/.screenshots/pallet_town_coast.png" --warmup=4
```

### 7.5 验证结果

| 测试 | 结果 | 说明 |
|---|---|---|
| 真新镇离线校验 `ppworld_verify.py --region=pallet_town` | **31/31 全过** | 64 Chunk / 3 道路 / 1 河流 / 1 湖泊 / 16 海洋 Chunk / 3 建筑 / 68 地标 / 1 Special Geometry / 4644 植被；边界高度差 0、surface/mask 跨块差 0、道路走廊横断面最大高差 0.035m；BFS 出生点→北口（经主路木桥）与出生点→栈桥末端（经木栈桥）均可达 |
| 真新镇运行时自检 `--selftest` | **29/29 全过** | 含区域元数据/风格、跨块道路/河流/桥、建筑/植被、SSE LOD、遮挡、资源缺失回退、异步加载、碰撞一致性、双导航路线（含木栈桥）、导航可走一致性、木牌坊碰撞、地表/掩码/水体类型、水体与道路渲染、地标交互持久化、树岩碰撞、多观察点、可见性锁定、版本状态；报告 `build/selftest_runtime.json` |
| 真新镇迁移工具 | **通过** | `--region=pallet_town` 检测 `up_to_date`；删除 `c_0_0.srf` 后检测 `incomplete` → 增量重建 → 校验 31/31 → `up_to_date`，报告 `build/migration_report.json` |
| 旧原型离线校验 | **28/28 全过** | 64m 及 32/128m 变体均 28/28；旧数据源未被改写 |
| 旧原型运行时自检 | **28/28 全过** | 保留原测试点/期望/路线/桥检查行为 |
| 旧原型质量/可靠性测试 | **9/9 全过** | 解析容错、损坏回退、LOD 无裂缝、LRU、取消、往返稳定、释放、画质档位 |
| 旧原型压力/稳定性测试 | **7/7 全过** | 快速传送/往返、队列清空、加载上限、无回退、卸载重载、LOD 切换 |
| 版本迁移自检 | **5/5 全过** | 未初始化/旧版本/旧格式/缺图层/完整状态检测 |

### 7.6 正式地图截图（`.screenshots/`）

- `pallet_town_spawn.png`：出生点（主角家门前广场，镇中心分区、路牌/路灯/花坛/房屋/石板路）
- `pallet_town_center.png`：镇中心（广场、南北主路、主角家/劲敌家、研究所院子栅栏与土路、花坛、路灯）
- `pallet_town_coast.png`：南侧海岸（海洋、沙滩、礁石、木栈桥、海岸过渡与分区名称）
- `pallet_town_north_exit.png`：1 号道路北口（木牌坊、乡道木栅栏、北侧林坡、土路与路牌）

### 7.7 美术占位与后续待替换

- 当前建筑/地标/Special Geometry 为程序化占位几何；植被沿用现有 GLB（已按手绘风调整 tint），地表使用现有无缝贴图并通过 Shader 色调/程序化天空/暖阳冷天光/雾调整整体色调。
- 后续待替换：正式日系手绘风植被/岩石/建筑/路牌/花坛/牌坊模型与手绘无缝贴图；正式资产确定后再冻结 Chunk 尺寸、LOD 阈值、缓存预算与长时性能基线。
- 区域设计数据已与渲染代码解耦：高度/地表/掩码/矢量/放置全部来自 `design/` 与构建产物，风格只通过 `style` 配置影响表现层。

## 8. 正式地图入口与关都 1 号道路（Route 1）

### 8.1 正式地图入口与命名清理

- 新增正式入口场景 `scenes/pp_world.tscn` + 脚本 `scripts/pp_world.gd`（继承 `pp_engine.gd` 并覆盖默认数据根）：
  - 默认加载 `res://data/ppworld_regions/pallet_town/`（真新镇）；
  - `--data=res://data/ppworld_regions/<id>/` 切换正式区域；
  - `project.godot` 的 `run/main_scene` 已改为 `res://scenes/pp_world.tscn`；
  - 旧 `scenes/pp_baseline.tscn` 与 `data/ppworld/` 仅作为引擎底层回归基线保留，不再代表正式地图内容。
- 编辑器插件 `addons/ppworld_editor/plugin.gd` 默认指向真新镇正式区域，构建/校验按钮自动传入 `--region=pallet_town`。
- 文档口径：`docs/P0_audit.md` 第 5 节改为“地图引擎 V2（引擎能力与旧原型回归基线）”；正式地图区域见第 7、8 节。

### 8.2 1 号道路区域规格

| 项 | 值 |
|---|---|
| 区域数据根 | `game/data/ppworld_regions/route_1/`（设计源 `design/region.json` + `design/layout.json`） |
| 世界/采样 | 512×512m，8×8 Chunk，64m/块，1m 采样，65×65，高度 -8..64m，海平面 0.0（内陆无海岸） |
| 地形 | 中央南北乡道谷地，东西两侧林坡山丘（11~14m），南/北口与休息小屋整平台地；高度范围 6.79..21.56m；池塘盆地 |
| 水系/桥梁 | 无河流、无桥梁（合法空图层）；东侧「1号道路池塘」多边形湖泊（469㎡，跨 2 Chunk，水位 9.24m） |
| 道路 | `route1_road` 502.2m 土路（12 Chunk，6 节点，6 条装饰规则：南/北口路灯、南/北口路牌、南/北口乡道木栅栏）；`route1_rest_path` 15.2m 休息小屋门前土路；道路走廊横断面最大高差 0.008m |
| 建筑 | 1 栋：1 号道路休息小屋（style 0，带西侧木栅栏与花坛） |
| 地标 | 77 个：路牌 6（重要 6）、路灯 13、木栅栏 53、花坛 4、木箱 1 |
| Special Geometry | 2 个：`sg_route1_arch_south`（1号道路南口木牌坊）、`sg_route1_arch_north`（常磐市南口木牌坊） |
| 植被 | 9527 实例：tree_island_a 395 / tree_island_b 377 / tree_fir 86 / tree_jacaranda 215 / fern 421 / shrub_a 523 / grass_clump_a 4955 / flower_clump 1851 / boulder 384 / rock_moss 320；三片高草丛矩形区（南/东/北），树木/岩石 1777 个参与碰撞与导航排除 |
| 导航 | 260762 / 263169 采样可走（99.1%）；池塘、建筑、地标、木牌坊与树岩已排除；出生点→北口、出生点→休息小屋两条路线可达 |
| 地表/掩码 | 水域 466 格、湿地 399 格；surface 类型覆盖 natural/dirt/rock/sand/mud/water（无石板/桥/隧道层） |
| 分区/出生点 | 出生点 (0.7, 240.0) 南口；9 个分区：南口、北口、休息小屋、池塘、南/东/北侧草丛、东/西侧林坡；默认「1号道路 · 草丛」 |
| 风格 | 复用 `handdrawn_ghibli` 表现层预设（程序化天空/暖阳冷天光/雾/色调），与真新镇一致；仅表现层参数 |

### 8.3 1 号道路命令

```powershell
# 正式入口运行（默认真新镇）
.tools\Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_world.tscn

# 运行 1 号道路
.tools\Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_world.tscn -- --data=res://data/ppworld_regions/route_1/

# 构建 / 校验 / 自检 / 迁移
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_build.py --region=route_1
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_verify.py --region=route_1
.tools\Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_world.tscn -- --data=res://data/ppworld_regions/route_1/ --selftest=res://data/ppworld_regions/route_1/build/selftest_runtime.json
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_migrate.py --region=route_1
```

### 8.4 验证结果与截图

| 测试 | 结果 | 说明 |
|---|---|---|
| 1 号道路离线校验 `--region=route_1` | **30/30 全过** | 64 Chunk / 2 道路 / 1 湖泊 / 1 建筑 / 77 地标 / 2 Special Geometry / 9527 植被；无河流/桥梁/海洋合法空图层通过；两条导航路线可达 |
| 1 号道路运行时自检 `--selftest` | **29/29 全过** | 含正式入口加载、无河无桥分支、双导航路线、木牌坊碰撞、地标交互持久化、池塘水域/湿地、多观察点等；报告 `build/selftest_runtime.json` |
| 1 号道路迁移检测 | **通过** | `--region=route_1` 检测 `up_to_date` |
| 正式入口默认真新镇自检 | **29/29 全过** | `scenes/pp_world.tscn` 不带 `--data` 默认加载真新镇并通过自检 |
| 旧原型回归 | **全部通过** | verify 28/28、selftest 28/28、quality 9/9、stress 7/7、32/128 变体 28/28、增量构建变更 0 |

1 号道路正式地图截图（`.screenshots/`）：
- `route1_south_gate.png`：南口木牌坊、乡道木栅栏、路灯、花坛与路牌
- `route1_tall_grass.png`：南侧高草丛区与乡道两侧草地
- `route1_rest_house.png`：休息小屋、院子木栅栏、花坛、路灯、路牌与门前土路
- `route1_north_gate.png`：常磐市南口木牌坊与北口乡道

> 待替换项同第 7.7 节：当前建筑/牌坊/地标为程序化占位，植被与贴图沿用现有资产；正式手绘风资产后续统一替换。关都下一块正式区域可继续按 `design/region.json + design/layout.json` 流程推进（如常磐市）。

## 9. 性能与地形加载修复（2026-12-27）

问题现象：真新镇高画质 1080p 实测仅 21 FPS（56M 图元 / 1214 DrawCall），首次 Chunk 构建卡顿 200~340ms（最大 1991ms）；背面 Chunk 因视锥剔除不加载，且 `max_loaded=24` 小于 190m 半径所需 Chunk 数，转向或总览时地形缺失。

根因与修复：
- 植被 GLB 变体集（草/花/蕨/岩石集）被整包合并：单实例渲染全部 17/8/4/6 个变体且几何偏离记录点。改为按节点拆分为变体，只保留少量低面数且空间分散的变体成组渲染，并将整组回正到记录点；草/花/蕨/岩石单实例面数由最高 16k 降至约 1k~2k。
- 树木高面数枝叶未过滤（jacaranda branches 392k 面/棵、island branches 62~73k 面/棵、fir bark 21.6k 面/棵）。改为树木仅保留低面数树干、枝叶由树冠代理替代，且过滤发生在解压顶点数组之前，消除首次进入 Chunk 的数百毫秒卡顿。
- 高面数单网格资产减面：`shrub_a.glb` 16k→3.4k 面、`boulder.glb` 16k→2.3k 面（脚本 `legacy/asset_prep/decimate_glb.py`，原文件备份于 `legacy/asset_prep/backup_models_gl/`）。
- 地标静态部件按材质合批并按类型共享网格缓存，减少节点数与 DrawCall。
- 地形加载：移除视锥剔除导致的背面 Chunk 跳过（视锥只影响加载优先级）；high/medium/low 的加载半径/卸载半径/`max_loaded` 调整为 190/206/40、170/186/30、140/156/22；每帧最多激活 1 个 Chunk；地形 3 级 LOD 顶点数组与 `NavigationMesh` 在工作线程预计算，主线程只创建渲染/物理资源；全部 LOD 网格在激活时预生成，LOD 切换直接换引用。
- 每帧 CPU：移除物理帧/渲染帧重复的相机与遮挡更新；树木遮挡只检测射线附近 Chunk；桥面查询预计算、河流水域查询按 16m 网格分桶；区域名 UI 刷新降频至 0.25s。

验证（RTX 3050 Laptop，1080p，真新镇）：
- high：21 FPS / 56M 图元 / 1214 DrawCall → 106.6 FPS（1% low 101）/ 4.6M 图元 / 830 DrawCall；常驻 26 Chunk（含背面）；`max_build_ms` 1991→31ms，`last_build_ms` 6.5ms。
- medium：121 FPS / 3.2M 图元；low：162 FPS / 0.74M 图元。
- 真新镇 selftest 29/29、1 号道路 selftest 29/29、旧原型 selftest 28/28、stress 7/7、quality 9/9 全部通过；overview 视角地形完整加载无缺块。
