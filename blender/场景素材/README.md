# blender/场景素材 — 统一场景资产库

用 Blender 制作/维护的三维场景物件源资产库：树木、花草灌木、岩石、住宅与公共建筑、桥梁道路、街道设施、室内家具、自然装饰、交互物件。
每套资产统一管理 **Blender 源文件（.blend）+ 游戏用 GLB（含 LOD）+ PBR 材质贴图 + 碰撞体 + 交互挂点 + 预览图 + meta.json + README**。

> 本目录只在 `blender/场景素材/` 内维护；未得到明确指示前不往 `game/` 写文件、不做游戏接入。

## 一、目录结构

```text
blender/场景素材/
  README.md                    本文件
  00_通用规范/
    01_建模与坐标规范.md        单位/坐标/朝向/原点/命名/集合/导出设置
    02_LOD与碰撞体规范.md        LOD 命名与预算、切换距离、COL_* 碰撞代理
    03_材质与季节风动规范.md     材质命名、贴图规格、alphaMode、四季材质、风动顶点色 Col
    04_交互挂点与元数据规范.md   ATT_* 挂点 role/extras、meta.json 结构
    05_资产清单与验收.md         当前清单、验收清单、一键校验
  _共享/scripts/
    gen_textures.py            程序化生成 PBR 贴图（系统 Python + Pillow/numpy）
    sa_core.py                 场景资产核心：材质/户外棚拍/Cycles 渲染/GLB 导出与 alphaMode 修补/meta
    sa_geo.py                  几何构建器：锥形管、叶片卡片、盒体、合并（MeshBuilder）
    build_trees.py             构建 01_树木（4 种树）
    build_buildings.py         构建 04_住宅建筑（15 模块 + 3 套组合住宅 + 模块总览）
    gen_textures_public.py     生成 05_公共建筑共享贴图（V1.0 明亮自然风格化皮肤；复用 gen_textures 保存函数）
    gen_textures_residential.py 生成 04_住宅建筑共享贴图（V1.0 明亮自然风格化）
    gen_textures_trees.py      生成 01_树木叶片图集与树皮贴图（V1.0 明亮自然风格化）
    pb_geo.py / pb_arch.py / pb_props.py  公共建筑几何、立面开洞/门窗/门扇、通用构件（含 3D 文字、馆徽、立牌）
    pb_official.py             05_公共建筑 按 FRLG 官方外观复刻的构建器（宝可梦中心/友好商店/大木研究所/八大道馆）
    build_public_buildings.py  构建 05_公共建筑（11 套 FRLG 官方建筑复刻）
    build_street.py            构建 08_街道设施（街灯 / 路牌 / 木围栏 / 木箱 / 花坛 / 长椅）
    finalize_street.py / verify_street.py  08_街道设施 预览合成与校验
    finalize_previews.py       加标题/字幕，合成四季对比、LOD 对比与总览图
    finalize_public.py         05_公共建筑 预览 / LOD 对比 / 总览合成
    verify_assets.py           校验 GLB 结构 / 三角面 / alphaMode / 挂点 / meta 一致性
    verify_public.py           校验 05_公共建筑 GLB / 门扇原点 / 碰撞盒 / 挂点 / 贴图 / meta 一致性
  01_树木/                      ✅ 4 种树（阔叶 / 针叶 / 花树 / 果树），见该目录 README 与 00_总览.png
  02_花草灌木/                  📋 待建设
  03_岩石山体/                  📋 待建设
  04_住宅建筑/                  ✅ 15 个标准模块 + 3 套组合住宅，见该目录 README 与 00_总览.png
  05_公共建筑/                  ✅ 11 套 FRLG 官方建筑复刻（宝可梦中心 / 友好商店 / 大木研究所 / 关都八大道馆），见该目录 README 与 00_总览.png
  06_特殊地标/                  📋 待建设
  07_桥梁道路/                  📋 待建设
  08_街道设施/                  ✅ 首批 6 套（街灯 / 路牌 / 木围栏 / 木箱 / 花坛 / 长椅），V1.0 风格化皮肤，见该目录 README 与 00_总览.png
  09_室内家具/                  📋 待建设
  10_自然装饰/                  📋 待建设
  11_交互物件/                  📋 待建设
```

## 二、当前状态（2026-12-27）

| 分类 | 内容 | 状态 |
|---|---|---|
| 01_树木 | 阔叶树 oak / 针叶树 fir / 花树 blossom / 果树 fruit；分层建模、LOD0-2、`COL_Trunk`、`ATT_*` 挂点、四季材质、风动顶点色 `Col`、1024² 叶片图集 + 512² 树皮 PBR；皮肤 `bright_natural_stylized_v1`（V1.0 明亮自然风格化，2026-12-27） | ✅ 完成，校验通过 |
| 04_住宅建筑 | 15 个标准模块（地基/墙板/角柱/屋顶/门/窗/烟囱/阳台/招牌/花箱/台阶）+ 3 套组合住宅（一层小屋 / 二层住宅 / 门廊住宅）；模块总览图；LOD0-2、`COL_House`、门窗/招牌/阳台/烟囱/入口挂点；皮肤 `bright_natural_stylized_v1`（V1.0 明亮自然风格化，2026-12-27） | ✅ 完成，校验通过 |
| 05_公共建筑 | 11 套 FRLG 官方建筑复刻：宝可梦中心（红橙方格瓦四坡顶 + P.C + 精灵球徽记 + 蓝玻璃移门）、友好商店（蓝瓦顶 + SHOP）、大木研究所（玻璃格天窗平屋顶 + 红设备箱 + 黄砖 + 4 舷窗 + 绿门）、关都八大道馆（金色横纹四坡顶 + 凸出门廊 + 馆徽 + GYM 牌 + 蓝玻璃双开门 + 立牌；8 馆按官方馆徽与属性主题差异化）；真开洞立面、LOD0-2、`COL_PokemonCenter`/`COL_PokeMart`/`COL_OakLab`/`COL_Gym`、`ATT_*` 挂点、3D 立体字招牌 | ✅ 完成，`verify_public.py` 校验通过（11 套 / 33 个 GLB）；皮肤 `bright_natural_stylized_v1`（V1.0 明亮自然风格化贴图/材质/棚拍） |
| 08_街道设施 | 首批 6 套标准资产：`lamp` 街灯、`signpost` 路牌、`fence` 木围栏、`crate` 木箱、`flower_bed` 花坛、`bench` 长椅；asset slug = 地图 landmarks type；交互节点 `Lantern` / `Board` / `LidPivot→Lid` 对齐运行时 `pp_landmarks.gd`；LOD0-2、`COL_*`、`ATT_*`、皮肤 `bright_natural_stylized_v1`（V1.0 明亮自然风格化） | ✅ 首批完成，`verify_street.py` 校验通过；余下设施待建 |
| 02 / 03 / 06 / 07 / 09–11 | 已建立目录与规划说明，待后续按优先级建设（02/03 有 WIP 资产） | 📋 待建设 |

- 树木总览：[`01_树木/00_总览.png`](01_树木/00_总览.png)
- 模块总览：[`04_住宅建筑/_模块/00_模块总览.png`](04_住宅建筑/_模块/00_模块总览.png)
- 住宅总览：[`04_住宅建筑/00_总览.png`](04_住宅建筑/00_总览.png)
- 公共建筑总览：[`05_公共建筑/00_总览.png`](05_公共建筑/00_总览.png)
- 详细清单与验收结果：[`00_通用规范/05_资产清单与验收.md`](00_通用规范/05_资产清单与验收.md)

## 三、快速使用

```powershell
# 1) 生成贴图（系统 Python，需要 Pillow + numpy）
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\gen_textures.py" --all

# 2) 构建资产（Blender 5.3 后台，Cycles GPU/CPU 渲染预览）
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_trees.py" -- --all
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_buildings.py" -- --all

# 2b) 公共建筑：先生成共享贴图，再构建资产（宝可梦中心 / 友好商店 / 大木研究所 / 八大道馆）
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\gen_textures_public.py"
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_public_buildings.py" -- --all

# 3) 合成预览图与总览
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\finalize_previews.py"
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\finalize_public.py"

# 4) 校验
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\verify_assets.py"
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\verify_public.py"
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\verify_street.py"
```

`build_trees.py` / `build_buildings.py` / `build_public_buildings.py` 支持 `--only=<slug,...>`、`--draft`、`--no-render`、`--no-glb`；`build_buildings.py` 额外支持 `--only=modules`、`--only=gallery`；`build_public_buildings.py` 的 slug 为 `pokemon_center` / `poke_mart` / `oak_lab` / `pewter_gym` / `cerulean_gym` / `vermilion_gym` / `celadon_gym` / `fuchsia_gym` / `saffron_gym` / `cinnabar_gym` / `viridian_gym`。

## 四、核心约定（摘要，完整见 00_通用规范）

- 单位米，Blender Z 向上、正面 -Y；导出 glTF Y 向上、正面 +Z；落地资产原点在底面中心。
- 节点前缀：`SM_`（渲染网格，带 `_LOD<n>`）、`COL_`（碰撞代理）、`ATT_`（交互挂点，带 glTF extras）。
- 每个 LOD 一个 GLB，GLB 自包含 `COL_*` + 全部 `ATT_*`；贴图内嵌。
- 叶片材质 `alphaMode=MASK (0.5)`、双面；树网格带顶点色 `Col`（R 风动权重 / G 树叶遮罩 / B 相位）。
- 四季材质保存在 `.blend`（`M_<Asset>_Leaf_<Season>`）并写入 `meta.seasons`，GLB 导出默认季节材质。
- 所有数值型规格（尺寸、LOD 面数、碰撞、挂点坐标、贴图、季节参数）都记录在各自 `meta.json`，与资产文件一一对应，并由 `verify_assets.py`（01/04）与 `verify_public.py`（05）校验。
- 公共建筑（05）：墙面为真实开洞，LOD0/1 保留独立门扇节点 `SM_Door_L_LOD*` / `SM_Door_R_LOD*`（铰链式原点在铰链、移门原点在门扇中心），LOD2 门以平面色块并入结构体；挂点新增 `door_slide` / `gym_emblem` / `gym_challenge`，详见 04 号规范。
- 美术方向统一遵循 `art/STYLE.md` V1.0（Bright Natural Stylized 3D / 明亮自然风格化 3D）；旧写实 PBR 方向已废弃。

## 五、说明

- `game/assets/models_gl/` 中现有的外部库运行时素材（tree_fir.glb、shrub_a.glb、rock_moss.glb、buildings/*.glb 等）保持原位，不复制到本目录。
- 本库资产尚未接入 `game/`；接入时按各资产 `meta.json` 的节点命名、碰撞与挂点字段编写加载逻辑即可。
