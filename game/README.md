# 宝可梦星球 · Godot 4 项目

PPWorld 地图引擎 V2 + 探索 UI 框架的 Godot 4.8 工程。

## 正式入口

- **主场景**：`scenes/pp_world.tscn`（`project.godot` 的 `run/main_scene`）
- **入口脚本**：`scripts/pp_world.gd`（仅负责选择数据根目录），继承 `scripts/pp_engine.gd`（引擎主逻辑：环境、建筑、角色、摄像机、遮挡、交互、画质、自检 CLI）
- **默认区域**：`res://data/ppworld_regions/pallet_town/`（真新镇）

```powershell
# 启动正式地图
.tools/Godot_v4.8-stable_win64_console.exe --path "d:\code\精灵宝可梦\game" res://scenes/pp_world.tscn

# 切换区域 / 画质
... res://scenes/pp_world.tscn -- --data=res://data/ppworld_regions/route_1/ --quality=high

# 无头自检（路径用 res://）
... res://scenes/pp_world.tscn -- --data=res://data/ppworld_regions/pallet_town/ --selftest=res://data/ppworld_regions/pallet_town/build/selftest_runtime.json
```

也可以用 Godot 4.8 编辑器打开本目录的 `project.godot`，按 F5。

## 目录结构

```
scenes/
  pp_world.tscn            正式主场景（主入口）
  pp_baseline.tscn         引擎回归基线场景（默认加载 data/ppworld/，可用 --chunk-size=32|128）
  ui_demo.tscn             UI 框架独立演示/自测场景（不依赖 3D 世界）
scripts/
  pp_world.gd              正式入口脚本（区域选择）
  pp_engine.gd             引擎主场景脚本（原 pp_prototype.gd）
  pp/                      引擎底层：数据、资产目录（pp_asset_catalog.gd）、Chunk 管理、地形 Chunk、建筑、道路河流、特殊几何、地标、坐标
  ui_demo.gd               UI 演示场景脚本
ui/                        GameUI 框架（core / components / hud / menus / demo）
shaders/                   地形混合、树冠、水面/UI 裁剪等着色器
addons/ppworld_editor/     地图编辑器插件（Chunk 检查 / 增量构建 / 校验 / 3D 边界叠加）
data/
  assets/catalog.json      资产目录（blender/场景素材 meta.json → asset_id / LOD / COL / ATT / 门扇 / 皮肤），见 docs/资产目录与地图接入约定.md
  styles/                  表现层风格预设（bright_natural_stylized_v1.json；区域 style 只引用 preset 名）
  ppworld_regions/         正式区域（pallet_town、route_1；源数据 + build/ 输出 + 自检/校验报告）
  ppworld/                 引擎回归基线数据（对应 pp_baseline.tscn）
  ppworld_variants/        32m / 128m Chunk 尺寸测试变体
  ui/                      menu_config.json、localization/strings.json
assets/                    pbr / hdri / models_gl / tex3d / ui / library（按 catalog 同步的场景资产 GLB，由 ppworld_asset_sync.py 写入）
tools/                     构建与资产工具（见下）：ppworld_build / ppworld_verify / ppworld_migrate / ppworld_asset_catalog（生成 catalog）/ ppworld_asset_sync（同步 GLB 到 assets/library）/ …
docs/P0_audit.md           引擎设计与验收记录
legacy/                    历史遗留场景、脚本、数据、资产、工具（见下）
```

## 区域数据与工具

区域规格、设计数据格式、命令与测试结果见 `docs/P0_audit.md` 第 7、8 节。

```powershell
# Python 用真实解释器（系统 python 是商店占位符）
C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe game/tools/ppworld_build.py --region=pallet_town
... game/tools/ppworld_verify.py --region=pallet_town
... game/tools/ppworld_migrate.py --region=pallet_town
```

| 脚本 | 用途 |
|---|---|
| `tools/ppworld_build.py` | 区域离线构建（增量构建、Chunk / 导航 / 索引输出） |
| `tools/ppworld_verify.py` | 离线校验（数据完整性、连通性、LOD、导航等） |
| `tools/ppworld_migrate.py` | 版本迁移与备份 |
| `tools/make_ui_assets.py` | 生成原创 UI SVG 资源（`assets/ui/`） |
| `tools/make_minimap_art.py` / `make_3d_textures.py` | 小地图与 3D 贴图生成 |

资产重建（`legacy/asset_prep/`，一次性脚本，路径为绝对路径）：`rebuild_trees.py`（从 Poly Haven 源重建轻量树 GLB）、`glb_compress.py`、`simplify_trees*.py`、`tools_asset_prep.py`。

改贴图或 GLB 后重新导入：

```powershell
.tools/Godot_v4.8-stable_win64_console.exe --headless --import --path game
```

## UI 系统

UI 是独立于 3D 世界的模块：`ui/` 下的 GameUI 框架按 CanvasLayer 分层，由 UIManager + UIRouter 管理生命周期、导航栈、焦点恢复与输入锁定，数据通过信号与数据门面接入。已实现探索 HUD、主菜单、背包、队伍、图鉴、任务日志、世界地图、系统菜单、角色信息、设置、通知 Toast，支持中英切换与键鼠/手柄导航。

**当前状态**：UI 框架只接在 `scenes/ui_demo.tscn`（数据门面 `ui/demo/mock_game_data.gd`）上，尚未接入 `pp_world.tscn` 主场景；主场景目前使用 `pp_engine.gd` 内置的调试 Label。

```powershell
# 独立 UI 演示
.tools/Godot_v4.8-stable_win64_console.exe --path game res://scenes/ui_demo.tscn
# 指定界面 / 语言截图
... res://scenes/ui_demo.tscn -- --screen=inventory --lang=en --shot=out.png
# 无头自测（82 项检查）
... --headless --path game res://scenes/ui_demo.tscn -- --selftest
```

接入 3D 场景时：在场景里创建 GameUI，安装 `ui/ui_registry.gd`，并把 `mock_game_data.gd` 换成正式游戏系统门面（保持相同信号、方法与词条 key）。

## 遗留归档（legacy/）

旧版地图场景与工具已迁入 `legacy/`，保留可运行，不再参与正式流程：

| 路径 | 说明 |
|---|---|
| `legacy/scenes/kanto.tscn` + `legacy/scripts/map_scene.gd` | 早期 2D 图块关都地图（数据 `legacy/data/kanto/`） |
| `legacy/scenes/world3d.tscn` + `legacy/scripts/world3d.gd` | 上一代写实 kmap 地图（同一份 `kanto.kmap`，共享 `assets/pbr` 等资产） |
| `legacy/scenes/world_scene.tscn` + `legacy/scripts/world_scene.gd` | 最早的世界总览（数据 `legacy/data/world_scene*.txt/json`） |
| `legacy/tools/` | 对应生成器：`build_kanto.py`、`make_tiles.py`、`make_world_scene.py`、`make_world_art.py` |
| `legacy/assets/` | 遗留 2D 图块集与预览图 |

```powershell
... --path game res://legacy/scenes/world3d.tscn
```

## 仓库根目录（game/ 之外）

```
.tools/          Godot 4.8 引擎与本地 Python 依赖（不入库）
.screenshots/    正式区域运行截图（docs 引用）
art/             美术风格文档 STYLE.md（V1.0 明亮自然风格化 3D）；旧写实渲染/日志已清理
docs/            项目要求与美术基线.md（项目要求唯一入口）
blender/         Blender 源资产（宝可梦 / 生物建模模板库 / 场景素材）
game/            本 Godot 工程
legacy/          只读参考：roms/（ROM 与存档）、ref/（参考图）；旧试验与旧截图已清理
```

## 当前待办

1. 把 `ui/` 的 GameUI 接入 `pp_world.tscn`（替换 `pp_engine.gd` 的调试 Label，数据门面接正式系统）。
2. 继续制作正式区域（关都其余城镇/道路）与正式风格化美术资产（按 `art/STYLE.md` V1.0），替换占位资产。
3. 地图编辑器交互画笔。
4. 正式资产下的长时性能基线。
