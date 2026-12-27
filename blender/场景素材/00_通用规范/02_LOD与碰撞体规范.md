# 02 · LOD 与碰撞体规范

## 一、LOD 约定

| 项 | 约定 |
|---|---|
| 命名 | `SM_<Part>_LOD<n>`，`n = 0 / 1 / 2` |
| 文件 | 每个 LOD 一个独立 GLB：`<asset>_lod0.glb`、`<asset>_lod1.glb`、`<asset>_lod2.glb` |
| 内容 | 每个 LOD GLB 都自带 `COL_*` 碰撞代理与全部 `ATT_*` 挂点（自包含，可单独加载）；引擎只实例化一次碰撞体（建议取 LOD0） |
| 切换距离 | 写在 `meta.json` → `lods[].suggested_switch_m`（参考值：树 0 / 45 / 120 m，住宅 0 / 55 / 140 m，公共建筑 0 / 70 / 160 m，街道设施 0 / 35 / 90 m，需按项目实测调整） |
| 默认可见 | `.blend` 中 LOD0 可见，LOD1/LOD2/COL 隐藏（`hide_viewport` + `hide_render`），打开即可看到成品 |

### 面数预算（当前实际值）

| 资产 | LOD0 | LOD1 | LOD2 |
|---|---|---|---|
| 阔叶树 oak | 5,460 | 1,249 | 184 |
| 针叶树 fir | 3,834 | 1,421 | 771 |
| 花树 blossom | 3,972 | 995 | 169 |
| 果树 fruit | 3,491 | 1,027 | 169 |
| 一层小屋 house_small | 2,308 | 1,608 | 180 |
| 二层住宅 house_two_story | 4,636 | 3,152 | 276 |
| 门廊住宅 house_cottage | 3,300 | 1,944 | 204 |
| 宝可梦中心 pokemon_center | 3,685 | 2,701 | 380 |
| 友好商店 poke_mart | 2,993 | 2,225 | 436 |
| 大木研究所 oak_lab | 3,356 | 2,864 | 404 |
| 尼比道馆 pewter_gym | 6,658 | 5,230 | 336 |
| 华蓝道馆 cerulean_gym | 7,191 | 5,491 | 336 |
| 枯叶道馆 vermilion_gym | 6,842 | 5,342 | 336 |
| 玉虹道馆 celadon_gym | 8,994 | 5,506 | 336 |
| 浅红道馆 fuchsia_gym | 6,999 | 5,563 | 336 |
| 金黄道馆 saffron_gym | 6,850 | 5,422 | 336 |
| 红莲道馆 cinnabar_gym | 6,872 | 5,444 | 336 |
| 常磐道馆 viridian_gym | 6,806 | 5,258 | 336 |
| 街灯 lamp | 368 | 304 | 176 |
| 路牌 signpost | 184 | 148 | 60 |
| 木围栏 fence | 156 | 96 | 72 |
| 木箱 crate | 132 | 108 | 36 |
| 花坛 flower_bed | 682 | 582 | 242 |
| 长椅 bench | 240 | 156 | 48 |

### 简化策略

- **树**：LOD0 = 完整树干 + 全部枝干（6/4/3 边管）+ 弯卡片叶簇 + 果实；LOD1 = 抽稀树干（7 边）+ 一/二级枝干 + 大卡片（约 1.4× 尺寸，直卡片）；LOD2 = 5 边树干 + 主枝 + 每簇 2 张交叉大卡片（约 2.2× 尺寸）做远景剪影。
- **住宅**：LOD0 = 完整模块（木构架、封檐板、窗棂百叶、花箱花朵、栏杆条、门芯板/合页）；LOD1 = 简化模块（保留体块、屋面板、窗框玻璃、门板，去掉小装饰与细条）；LOD2 = 极简体块（墙板 / 地基 / 屋顶 / 烟囱 / 门 / 窗合并进结构体，无小构件）。
- **公共建筑**：LOD0 = 完整建筑（真开洞立面 + 窗框/窗台 + 3D 立体字招牌（P.C / SHOP / GYM）+ 徽记/馆徽 + 门廊/天窗/屋顶构件 + 主题装饰 + 独立门扇）；LOD1 = 简化建筑（保留洞口、窗框玻璃、窗台、角板、腰线檐口、门廊/招牌底板/徽记/天窗与主要装饰，去掉细条与小物件）；LOD2 = 极简体块（墙体盒 + 屋面坡板 + 门窗色块 + 徽记/门廊/天窗等主要体量）。
- 独立可交互对象在 LOD0/LOD1 保留独立节点（`SM_Door_LOD*`、`SM_Windows_LOD*`；公共建筑为 `SM_Door_L_LOD*` / `SM_Door_R_LOD*`），LOD2 合并进 `SM_Structure_LOD2`。

## 二、碰撞体约定

| 项 | 约定 |
|---|---|
| 命名 | `COL_<Name>`，放在 `COL` 集合，导出到 GLB 但不参与渲染（引擎按名称前缀过滤） |
| 材质 | 统一 `M_CollisionProxy`（绿色半透明占位，仅用于 .blend 中识别） |
| 树干 | `COL_Trunk`：与树干同轴、略外扩的圆柱（8 边），高度到主干分叉处；`meta.collision` 记录 `radius_m / height_m / offset_m`，引擎可转胶囊体 |
| 住宅 | `COL_House`：外墙轮廓盒（墙中线 + 0.24 m），高度到檐口；`meta.collision` 记录 `shape/size_m/offset_m` |
| 公共建筑 | `COL_PokemonCenter` / `COL_PokeMart` / `COL_OakLab` / `COL_Gym`：外墙轮廓盒（墙中线 + 0.24 m），高度到檐口；节点原点在盒中心（glTF translation = `offset_m`） |
| 街道设施（08） | `COL_Lamp` / `COL_Signpost` / `COL_Fence` / `COL_Crate` / `COL_FlowerBed` / `COL_Bench`：与运行时 `LANDMARK_TYPE_INFO` 同尺寸的盒碰撞；运行时剔除 `COL_*` 渲染，碰撞以 `landmarks.json` 为准 |
| 不参与碰撞的部分 | 树冠（仅用于相机遮挡淡化，见 `ATT_CanopyCenter`）、屋顶出挑、阳台、台阶（由地形/行走逻辑按 `ATT_Entry` 衔接）；公共建筑的雨棚、门廊柱、花池、立牌、屋顶标志同理 |

## 三、遮挡与显隐挂点

- 树：`ATT_CanopyCenter`（`role=occlusion`，`radius_m` 为树冠半径）用于相机与角色之间的遮挡淡化射线检测。
- 住宅：`SM_Door_LOD0` 独立对象、原点在 `ATT_Door_Hinge`，绕 Z 轴旋转 `open_angle_deg`（95°）即可开门；`ATT_Window_##` 为各窗交互点。
- 公共建筑：双开门 `SM_Door_L_LOD*` / `SM_Door_R_LOD*` 原点在 `ATT_Door_Hinge` / `ATT_Door_Hinge_R`，绕 Z 轴按 `open_angle_signed_deg`（左 -95°、右 +95°）旋转开门；自动移门 `SM_Door_L_LOD*` / `SM_Door_R_LOD*` 原点在门扇中心，沿 X 轴按 `slide_direction × slide_distance_m` 平移；`ATT_Window_##` 为各窗交互点。
