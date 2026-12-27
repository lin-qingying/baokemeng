# 025 · 皮卡丘 PIKACHU

> 状态：**已按现行规范重做完成（2026-12-27）**。基于 `生物建模模板库/02_两足兽形` 的结构与骨架约定，按官方数据建模；v3 留档（体素融合 + `Pikachu_Rig` + 卡通写实棚拍 + 原创绒毛贴图）已整体移除。
> 本轮只做建模验收；Idle / Walk / Run 与游戏接入未做（按约定等建模验收通过后再问）。

## 一、官方数据

| 项 | 值 | 来源 |
|---|---|---|
| 全国图鉴 | 025 皮卡丘 / PIKACHU | pokemon.com |
| 官方身高（标准模型总高） | **0.4 m**（1'04"） | pokemon.com/us/pokedex/pikachu |
| 体重 / 分类 | 6.0 kg（13.2 lbs）/ Mouse | 同上 |
| 统一尺寸 | 1 BU = 1 m，总高 = 0.400 m，脚底 z = 0，原点在脚底中心 | `docs/项目要求与美术基线.md` §3.4 |

造型、比例、五官、耳、尾、背纹与配色以官方 2D 立绘与官方 3D 模型（Pokémon HOME 模型 + HOME 512 渲染）为准；没有原创风格、原创贴图、棚拍台座或饰件。默认姿态为**站立正姿**（双脚落地、手臂自然下垂略外张、嘴微张），不是官方 HOME 渲染里的抬臂动态姿势。

## 二、交付文件

| 文件 | 说明 |
|---|---|
| `pikachu.blend` | 源工程：模型 + `Creature.Rig` + 材质 + `Widgets`（无棚拍/台座/灯光/相机） |
| `pikachu_deform.glb` | 形变专用 GLB（`export_def_bones`，只含 25 根形变骨，无 IK/Target/Pole、无棚拍、无动画/形态键） |
| `renders/pikachu_front.png` | 正交正视图 |
| `renders/pikachu_side.png` | 正交侧视图（画面朝右，与官方侧面参考同向） |
| `renders/pikachu_back.png` | 正交背视图 |
| `renders/pikachu_hero.png` | 3/4 主视觉（85 mm 透视，朝向左前，与官方 HOME 512 渲染同向） |
| `renders/overlay_front.png` / `overlay_side.png` / `overlay_back.png` | 与官方 HOME 模型正交渲染的叠图对比（左：官方 / 中：本模型 / 右：50% 叠图，红=官方边、蓝=本模型边，标 IoU） |
| `renders/overlay_hero.png` | 与官方 HOME 512 渲染（3/4）的叠图对比 |
| `README.md` / `meta.json` | 本文件与机读元数据（含实测数据、骨骼/权重/材质、参考与比例表） |
| `scripts/build_pikachu.py` | 建模构建（笼子几何、骨架、权重、材质、归一化、保存 .blend、导出 GLB、打印验收） |
| `scripts/render_pikachu.py` | 打开 `pikachu.blend`，临时加中性灯光/相机渲染 4 张图（不写回 .blend） |
| `scripts/make_overlays.py` | 用 Pillow 生成叠图对比（读取临时目录里的官方参考） |

`renders/` 中的 `overlay_*.png` 内嵌了官方参考画面用于比例核对；原始下载的参考文件只在临时目录 `%TEMP%\pikachu_ref\`（不进资产目录）。

## 三、验收实测（构建脚本自动打印）

```text
=== ACCEPTANCE ===
total height : 0.400000 m (target 0.400000)
sole min z   : 0.000000 m (target 0.000000)
bbox min     : [-0.135291, -0.091069, 0.0]
bbox max     : [0.135291,  0.245396, 0.4]
root loc/rot/scale: location [0,0,0]  rotation [0,0,0]  scale [1,1,1]  (identity)
GLB joints   : 25 deform bones, GLB controls: []
OK
```

| 项 | 实测值 |
|---|---|
| 包围盒 (X × Y × Z) | 0.2706 × 0.3365 × 0.4000 m（X 含双臂；Y 含尾巴） |
| 总高（耳尖最高点 → 脚底最低点） | **0.400000 m**（官方 0.4 m；归一化缩放 0.9982） |
| 脚底最低点 z | **0.000000 m** |
| 根节点 `Creature.Rig` | 位置 (0,0,0)、旋转 0、缩放 (1,1,1)，单位矩阵；`Root` 骨在原点；原点为脚底中心（双足中心 x=0, y≈0） |
| 朝向 | Blender 正面 -Y、+Z 向上；glTF +Z 正面、Y 向上 |
| 部件数 | 39（中文五集合 + Widgets + Rig） |
| 笼子 | 2,887 顶点 / 2,860 面（四边面为主，仅端盖为三角扇） |
| 细分后（导出/渲染） | 25,914 四边面 ≈ 51,828 三角面等价 |
| 修改器 | 主体/耳/四肢/手/脚：Subdivision（Catmull-Clark，保持活动）；五官与背纹贴合面片：Subdivision（SIMPLE，保持形状）；尾：Bevel（宽 1.2 mm，2 段）；Armature 始终在末尾 |
| 材质 | 7 个纯色 Principled 材质，0 张贴图、0 张图像（无绒毛/法线/原创贴图） |
| 骨骼 | 共 37 根：形变骨 25 + 控制骨 12（`IK.*` 4、`Target.*` 4、`Pole.*` 4） |
| GLB | 25 joints（仅形变骨），无 IK/Target/Pole、无 Studio、无相机、0 动画、无 morph |
| 权重 | 全部顶点显式写入形变骨顶点组（检查 2,887 顶点全部有权重，无自动权重） |
| 姿态/IK | `Creature.Rig["ik_fk"] = 1.0`；4 条 IK 链（双腿 + 双臂）已建立并经极向自动校准；FK/IK 摆姿检查无撕裂/塌陷 |

### 实测关键尺寸（归一化后 0.400 m）

| 部件 | 实测 |
|---|---|
| 躯干+头（`Body.Torso`，单段连续体） | 187.5 × 186.2 × 330.4 mm；头顶 z = 0.3419（官方 0.342）；最宽 187.5 mm @ z≈0.07；头部脸颊在 z≈0.25–0.27 外鼓（宽≈0.162 m）、肩部略收（≈0.146 m），让头在轮廓上读成圆头 |
| 头（含脸） | 眼高度宽 ≈0.143 m（官方 0.1439）；脸颊最宽 ≈0.162 m（比官方原始网格的 0.157 略饱满 5 mm，为了接近官方立绘的圆脸观感）；头顶 z 0.3419 |
| 耳（`Head.Ear.L/R`） | 91.7 × 39.2 × 105.0 mm，耳尖 z = 0.400；长≈0.122 m，黑尖占上≈34% |
| 眼（`Eye.L/R`） | 40.6 × 46.5 mm；中心 x ≈ ±0.039，z ≈ 0.301（官方 0.0398 / 0.2999）；纯黑哑光 + 左上白色高光 9.5 × 8.4 mm |
| 颊（`Cheek.L/R`） | 41.5 × 49.1 mm，位于脸颊外侧（中心 x ≈ ±0.059，z ≈ 0.255） |
| 鼻 / 嘴 | 鼻 7.8 × 5.7 mm；张口笑嘴（口腔）65.5 × 38.5 mm，舌 28.7 × 14.5 mm（上缘带微笑弧） |
| 臂（`Arm.L/R`） | 短粗锥形：75.3 × 80.2 × 85.5 mm，肩在 z≈0.21，向前外自然下垂；手掌 38.9 × 40.7 × 34.5 mm + 五指 |
| 尾（`Tail.Bolt`） | 厚 8.0 mm，后伸 179.2 mm，高 290.4 mm（z 0.0715–0.3618）；矢状面（侧向角 0°）；下部棕、上部黄 |
| 背纹（`Body.BackStripe.01/02`） | 上：z 中心 0.199，113.5 × 19.8 mm；下：z 中心 0.146，117.5 × 20.0 mm |
| 脚（`Foot.L/R` + 3 趾） | 29.2 × 63.7 × 16.1 mm，x 0.0418–0.0710（中心 ±0.0565），三趾朝前，脚底贴 z=0 |

## 四、骨架、集合与命名

**模型集合** `模型 · Creature`：

| 集合 | 内容 |
|---|---|
| `01 · 主体` | `Body.Torso`（躯干+头一体连续放样，皮卡丘无颈）、`Tail.Bolt` |
| `02 · 头部` | `Head.Ear.L`、`Head.Ear.R`（黑尖为同一笼子的第二材质槽） |
| `03 · 四肢与翼` | `Arm.L/R`、`Hand.L/R.Paw`、`Hand.L/R.Finger0..4`、`Leg.L/R`、`Foot.L/R`、`Foot.L/R.Toe0..2` |
| `04 · 饰件` | `Body.BackStripe.01/02`（官方棕色背纹，贴合躯干表面） |
| `05 · 五官` | `Eye.L/R`、`Eye.L/R.Glint`、`Cheek.L/R`、`Nose`、`Mouth.Interior`、`Mouth.Tongue` |

其他集合：`骨架 · Rig`（对象 `Creature.Rig`）、`Widgets`（控制骨自定义形状）。**无 Studio / 台座 / 灯光 / 相机**。

> 说明：皮卡丘头与躯干之间没有脖子，若拆成 `Body.Torso` + `Head.Skull` 两个相交壳体，会在侧面/背面出现接缝线；因此 `Body.Torso` 用 16 边水平环笼子从 z=0.012 连续放样到头顶 z≈0.342，统一沿 `Hips→Spine→Chest→Neck→Head` 混合权重，造型连续、无接缝。耳朵与五官分别放在 `02 · 头部` 与 `05 · 五官`。

**骨架对象** `Creature.Rig`（37 根骨）：

- 形变骨 25：`Root, Hips, Spine, Chest, Neck, Head, Jaw, Ear.L, Ear.R, Upper.Arm.L/R, Lower.Arm.L/R, Hand.L/R, Tail.01..04, Upper.Leg.L/R, Lower.Leg.L/R, Foot.Leg.L/R`（沿用模板 23 根 + `Ear.L/R`）。
- 控制骨 12：`IK.Leg.L/R, Target.Leg.L/R, Pole.Leg.L/R, IK.Arm.L/R, Target.Arm.L/R, Pole.Arm.L/R`。
- 骨集合：`0 · 总控`(1)、`1 · 躯干与颈`(4)、`2 · 头部`(4)、`3 · 四肢与附肢`(12)、`4 · 尾 / 翼 / 饰`(4)、`5 · IK 控制`(4)、`6 · 辅助与极向`(8)。
- `Creature.Rig["ik_fk"]` 默认 1.0（IK 模式）；IK/Follow Rotation 由 `ik_fk` 驱动；`Lower.Leg.*` / `Lower.Arm.*` 的 IK 极向角在构建时自动校准。FK 模式（`ik_fk=0.0`）直接旋转形变骨。
- 权重：躯干+头 `Hips→Spine→Chest→Neck→Head`（blend 0.30）；尾 `Tail.01..04`（blend 0.34）；臂/腿 `Upper→Lower→End`（blend 0.30）；手掌/手指、脚/趾、耳、眼/颊/鼻/嘴刚性；舌 `Jaw`；背纹 `Chest/Spine/Hips`。全部为显式顶点组，无自动权重。

## 五、材质与官方取色

取样自官方 HOME 512 渲染（sRGB）；纯色 Principled，`Metallic 0`，无贴图、无自发光、无描边：

| 材质 | sRGB 十六进制 | 用于 | 粗糙度 |
|---|---|---|---|
| `Pikachu · Yellow` | `#FDD200` | 身体、头、耳基、四肢、尾上部 | 0.72 |
| `Pikachu · Black` | `#050505` | 耳尖、眼、鼻 | 0.68 |
| `Pikachu · CheekRed` | `#EE001C` | 脸颊 | 0.72 |
| `Pikachu · Brown` | `#773516` | 尾基、背纹 | 0.72 |
| `Pikachu · Mouth` | `#822C2F` | 口腔内侧 | 0.65 |
| `Pikachu · Tongue` | `#F0807A` | 舌头 | 0.50 |
| `Pikachu · Glint` | `#FFFFFF` | 眼高光 | 0.25 |

## 六、官方参考清单（临时目录 `%TEMP%\pikachu_ref\`）

| 参考 | 来源 | 用途 |
|---|---|---|
| `pokemondb_artwork_large.jpg` 900×842 | pokemondb 官方立绘（3/4） | 五官、耳黑尖、尾棕基、背纹 |
| `pokemon_com_full_025.png` 475×475 | pokemon.com 官方图鉴立绘（同一张） | 官方来源确认 |
| `pokemon_com_full_025_f2.png` 475×475 | pokemon.com 图鉴另一张官方插画 | 仅辅助参考 |
| `bulbagarden_HOME0025.png` 512×512 | Bulbagarden Archives `HOME025.png`（直连 403，经 Wayback 20251201204843 取得；与 PokeAPI `home/25.png` 相同） | 官方 3D 渲染取色、3/4 叠图 |
| `home_pm0025_00_00.glb` | Pokémon HOME 官方模型 `pm0025_00_00`（`github.com/Lilothestitch16/Pokemon-HOME-GLB-Models` 提取，无贴图）+ 本地渲染 `official_front / official_side_right / official_side_left / official_back / official_three_quarter.png` | 几何比例、尾巴 20 点轮廓、正交叠图基准 |
| `pokemon_com_pokedex.html` | pokemon.com 图鉴页：0.4 m / 13.2 lbs / Mouse | 官方图鉴数据 |

## 七、比例表（官方 HOME 模型归一化到总高 0.400 m）

| 项 | 官方值 | 本模型实测 |
|---|---|---|
| 总高 | 0.400 | 0.400000 |
| 头顶（不含耳） | 0.342 | 0.3419 |
| 头宽（眼高度） / 脸颊最宽 | 0.144 / 0.157 | ≈0.143 / ≈0.162（略饱满） |
| 头高（下巴→头顶） | 0.119 | ≈0.119 |
| 躯干/腹最宽 | 0.187（z≈0.068） | 0.1879（z≈0.07） |
| 躯干/腹最深 | 0.165（z≈0.127） | 0.166（z≈0.12） |
| 眼中心 (x,z) / 尺寸 | (±0.0398, 0.2999) / 0.041×0.042 | (±0.039, 0.301) / 0.041×0.047 |
| 颊中心 (x,z) / 直径 | (±0.060, 0.258) / 0.046 | (±0.059, 0.255) / 约 0.046 |
| 鼻 / 嘴 | 中心小三角 0.008×0.005；嘴宽约 0.050–0.056、开口高 0.026–0.040 | 0.0078×0.0057；0.066×0.039（含微笑弧与舌） |
| 耳长 / 最大宽 / 黑尖 | 0.122 / 0.037 / 上 32.5% | 0.122 / 0.037 / 上 32.5% |
| 尾平面角 / 厚 | 矢状面 0° / 0.008 | 0° / 0.008 |
| 尾范围 (y, z) / 棕基占比 | y 0.056–0.236，z 0.072–0.368 / ≈42% | y 0.056–0.245，z 0.0715–0.3618 / ≈42% |
| 脚尺寸 (L×W×H) / 中心 x | 0.066×0.029×0.013 / ±0.0565 | 0.064×0.029×0.016 / ±0.0565 |
| 背纹 z 中心 / 尺寸 | 0.200 / 0.146，约 0.114×0.020 | 0.199 / 0.146，0.114×0.020 |

尾巴 20 点归一化轮廓直接取自官方 HOME 网格（`TAIL_A` / `TAIL_B`，见 `scripts/build_pikachu.py`）；棕/黄分界在 z≈0.233（第一处大转折，对应官方立绘棕基占比）。

## 八、正交叠图核对

- `overlay_front.png`、`overlay_side.png`、`overlay_back.png`：官方 HOME 模型正交渲染（同一正交比例、按轮廓高/底/中心对齐） vs 本模型。
- `overlay_hero.png`：官方 HOME 512 渲染 vs 本模型 3/4。
- 轮廓 IoU：**front 0.827、side 0.797、back 0.873**（与官方 HOME 模型正交渲染对比）；hero 0.487（与官方 HOME 512 动态 3/4 渲染对比，姿态/透视不同）。
  - 正交三视图：身体、头、耳、尾、脚轮廓贴合（尾巴 20 点多边形直接取自官方模型）；差异主要在官方 HOME 模型是双臂前举的摆姿，而我们按确认方案为站立正姿（手臂自然前外下垂）。
  - hero：官方 512 是歪头、抬臂的动态 3/4 渲染，我们是直立标准模型，所以叠图 IoU 低属于姿态差异，主要看五官位置和整体比例。
- 造型上相对官方原始网格做的一处有意取舍：脸颊/口鼻区域比原始 HOME 网格外鼓约 4–6 mm、肩部略收，使头部在正面与 3/4 视角读成官方立绘里的圆脸大颊；其余耳长/耳宽/黑尖比例、眼/颊位置与大小、尾轮廓与方向、背纹、脚尺寸均按官方模型实测。

## 九、重建命令

```powershell
# 1) 构建：生成 pikachu.blend、pikachu_deform.glb、meta.json，并打印验收数据
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "D:\code\精灵宝可梦\blender\宝可梦\025皮卡丘\scripts\build_pikachu.py"

# 2) 渲染正交视图 + 3/4 主视觉（临时加灯光/相机，不改 .blend）
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "D:\code\精灵宝可梦\blender\宝可梦\025皮卡丘\scripts\render_pikachu.py"

# 3) 生成与官方参考的叠图（需要 Pillow；默认读取 %TEMP%\pikachu_ref）
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "D:\code\精灵宝可梦\blender\宝可梦\025皮卡丘\scripts\make_overlays.py"
```

## 十、备注与未做

- 官方 HOME 模型（GLB）不含贴图，背纹在官方模型里是贴图花纹；本模型按官方立绘位置把两条棕色背纹做成贴合背部的薄面片（`04 · 饰件`）。
- 本模型为统一标准模型（同种一套，无形态键）；个体大小由游戏运行时决定。
- 本轮不做 Idle / Walk / Run、LOD、碰撞或 `game/` 接入；未修改 `legacy/roms`、`legacy/ref`、模板库，也未向 `game/` 写文件。
