# 生物建模模板库（Creature Modeling Template Library）

面向「宝可梦星球」的**卡通写实风**生物基础模板库：统一参考项目内阿尔宙斯模型（`blender/宝可梦/493阿尔宙斯/`）的成品感——珍珠白主体、翡翠/玉青宝石与甲片、太阳金饰边、深蓝棚拍光影——同时取《绿宝石》时期鲜明、好认、有灵气的生物造型语言，全部做成完整、可编辑、可绑定的 3D 模板。

![14 种体型总览](00_总览.png)

- **14 种身体结构**一次做全：四足、两足、鸟形、翼兽/龙、蛇形、鱼形、鳍足水兽、甲壳龟、虫形/节肢、人形、植物、软体不定形、触手/头足、岩石/构装。
- 每套模板都包含：**低模四边面基础网格（保留细分/实体化等修改器）+ 游戏用形变骨架 + Blender IK/FK 控制绑定 + 原创材质配色 + 棚拍场景与预览图 + 形变专用 GLB**。
- **双骨架都做**：`*_deform.glb` 只导出形变骨骼（可直接进游戏蒙皮/做动画）；`.blend` 里保留 `IK.* / Target.* / Pole.*` 控制骨、极向目标、IK 约束、脚/手/蹄的 Copy Rotation 和 `ik_fk` 一键切换属性。
- 造型阶段只按**身体结构**分类，不按游戏用途/姿态分类；站立、四足、战斗、野生行为等都由骨架与后续动作设计决定。

> 本目录只在 `blender/生物建模模板库/` 内维护；未得到明确指示前不写入 `game/`，不做游戏接入。

---

## 一、目录结构

```
blender/生物建模模板库/
  README.md                     本文件
  00_总览.png                   14 套模板主视觉总览
  00_姿态测试总览.png           14 套模板 IK/FK 姿态测试总览
  00_通用规范/
    01_建模规范.md              坐标/朝向/尺度、面数、拓扑、修改器、部件命名、权重规则
    02_骨骼与IKFK规范.md        形变骨架命名、IK/FK 控制绑定、约束、ik_fk 开关、导出规则
    03_材质与配色规范.md        卡通写实材质库、色板、灯光/镜头/字幕规范
    04_模板清单与验收.md        14 套模板数据表、适用方向、变体建议、验收清单
  01_四足兽形/ … 14_岩石构装形/
    <slug>.blend                源工程：模型 + 骨架 + 棚拍场景（可直接打开编辑/重渲染）
    <slug>_deform.glb           形变专用 GLB：只含形变骨骼，动作/控制骨/棚拍均不导出
    preview.png                 主视觉（1024×1024，带标题字幕）
    rig_pose.png                IK/FK 姿态测试图（展示四肢 IK 与脊柱/FK 形变）
    renders/raw_preview.png     无字幕原始渲染（供重新加字幕）
    renders/raw_rig.png
    meta.json                   机读元数据（部件数、骨骼数、IK 链、尺寸等）
    README.md                   单个模板说明
  _共享/scripts/
    tb_core.py                  材质库、部件创建、权重、IK/FK 绑定、棚拍、渲染、GLB 导出
    tb_shapes.py                参数化几何部件库（四边球、管、叶片、羽、宝石、环、膜片…）
    build_templates.py          批量构建入口
    finalize_previews.py        加标题字幕 + 生成总览图
    archetypes/                 14 个体型模板的构建脚本
```

## 二、14 套模板

| # | 目录 | 模板角色 | 形变骨 | 控制骨 | IK 链 | 源文件 |
|---|---|---|---|---|---|---|
| 01 | `01_四足兽形` | 翠岚鹿 EMERALD STAG | 26 | 12 | 4（四肢） | `quadruped.blend` |
| 02 | `02_两足兽形` | 碧鳞蜥 JADE RAPTOR | 23 | 12 | 4（双腿 + 双臂） | `biped.blend` |
| 03 | `03_鸟形` | 翡翠隼 EMERALD FALCON | 22 | 12 | 4（双腿 + 双翼） | `avian.blend` |
| 04 | `04_翼兽形` | 碧霄龙 EMERALD DRAKE | 33 | 18 | 6（四肢 + 双翼） | `wyvern.blend` |
| 05 | `05_蛇形` | 翠环蛇 EMERALD COIL | 17 | 4 | 2（头部 5 节链 + 尾端 5 节链） | `serpent.blend` |
| 06 | `06_鱼形` | 翠鳍鲤 EMERALD KOI | 16 | 8 | 3（尾鳍 + 双胸鳍） | `fish.blend` |
| 07 | `07_鳍足水兽形` | 碧波水兽 TIDE PLESIO | 20 | 14 | 5（四鳍 + 长颈头部） | `marine.blend` |
| 08 | `08_甲壳龟形` | 翡翠玄龟 JADE TORTOISE | 21 | 12 | 4（四肢） | `shelled.blend` |
| 09 | `09_虫形` | 翠甲螳 EMERALD MANTIS | 28 | 18 | 6（四步足 + 两捕捉足） | `arthropod.blend` |
| 10 | `10_人形` | 翡翠守卫 EMERALD WARDEN | 43 | 12 | 4（双臂 + 双腿，含十指每指 2 节） | `humanoid.blend` |
| 11 | `11_植物形` | 翠苞灵 EMERALD BLOOM | 19 | 12 | 4（双叶臂 + 双根足） | `plant.blend` |
| 12 | `12_软体不定形` | 碧露灵 EMERALD SLIME | 9 | 6 | 2（双凝胶臂） | `amorphous.blend` |
| 13 | `13_触手头足形` | 翠须章 EMERALD CEPHALOPOD | 38 | 16 | 8（每条触手 4 节链） | `cephalopod.blend` |
| 14 | `14_岩石构装形` | 翠玉守卫 JADE SENTINEL | 18 | 12 | 4（双臂 + 双腿） | `construct.blend` |

> 「形变骨」随 `*_deform.glb` 导出；「控制骨」（IK / Target / Pole）只在 `.blend` 中，用于 Blender 内摆姿与动画，不进游戏。

## 三、怎么选、怎么用

1. **先看 `00_总览.png` 选体型**：按生物结构最接近的一类入手（如喷火龙类 → 04 翼兽形；路卡利欧/怪力类 → 10 人形；妙蛙种子/伊布类 → 01 四足兽形；宝石海星/多面体类 → 14 岩石构装形）。
2. **复制模板**：把对应 `<slug>.blend` 复制到 `blender/宝可梦/<编号><名字>/` 并改名，作为新宝可梦的源工程；不要直接在模板目录里改，保持模板库干净。
3. **改造比例与部件**：利用按部位分好的集合（`01 · 主体`、`02 · 头部`、`03 · 四肢与翼`、`04 · 饰件`、`05 · 五官`）修改或替换部件；基础网格是低模笼子，Subdivision 等修改器保持活动，方便推拉造型。
4. **保留骨架约定**：增删骨骼时沿用命名规范（`.L/.R`、`Upper/Lower/End`、`IK./Target./Pole.`），新部件沿用对应顶点组；肢体末端/角/尾尖做刚性权重，关节处做平滑过渡。
5. **摆姿**：默认 `骨架 · Rig` 的 `ik_fk = 1.0`，移动 `IK.*` 控制骨摆姿（黄/青控制环），用 `Pole.*` 调膝/肘朝向；把 `ik_fk` 调成 `0.0` 即切回 FK，直接旋转形变骨；手/脚/蹄会自动跟随 `Target.*` 的方向。
6. **导出**：只选模型部件和骨架导出 GLB 时使用 `export_def_bones=True`，或直接使用随库提供的 `*_deform.glb` 作为起点。

> **注意**：模板库的「卡通写实 / 珍珠白 + 翡翠玉青 + 太阳金 / 深蓝棚拍」是模板库自身的美术风格。做单只宝可梦成品时只沿用模板的**结构与骨架约定**，造型、配色与细节一律按官方数据与官方形象建模，不套用模板库的配色、饰件与风格（见 `docs/项目要求与美术基线.md` §3.4、`blender/宝可梦/README.md`）。

## 四、重新构建

构建在 Blender 5.3 后台完成（每个模板独立 factory-startup 场景）：

```powershell
# 构建单个模板（--draft 为 640px/28 采样快速草稿；去掉 --draft 为 1024px/64 采样正式图）
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "D:\code\精灵宝可梦\blender\生物建模模板库\_共享\scripts\build_templates.py" -- --only=04 --draft

# 全部 14 套（按批次跑更稳）
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "D:\code\精灵宝可梦\blender\生物建模模板库\_共享\scripts\build_templates.py" -- --only=01,02,03,04,05
```

然后加字幕并重排总览图（需要 Pillow，用本机真实 Python）：

```powershell
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "D:\code\精灵宝可梦\blender\生物建模模板库\_共享\scripts\finalize_previews.py"
```

输出说明：每个 `<编号_中文名>/` 下会生成 `<slug>.blend`、`<slug>_deform.glb`、`renders/raw_preview.png`、`renders/raw_rig.png`、`meta.json`；`finalize_previews.py` 再生成 `preview.png`、`rig_pose.png` 和根目录的两张总览图。

## 五、质量基准与验收

- 全部 14 套模板：`preview.png` 与 `rig_pose.png` 均为 Cycles 正式渲染；`*_deform.glb` 全部通过 GLB 解析检查（只含形变骨、无 `IK/Target/Pole`、无动画、材质完整）。
- 每套模板的 `rig_pose.png` 都由实际移动 `IK.*` 控制骨 + 旋转脊柱/头/尾/翼等 FK 骨渲染，用来验证 IK 解算、极向方向、权重与 `Copy Rotation` 脚部跟随正常。
- `renders/raw_*.png` 为无字幕原始图，`finalize_previews.py` 只在其上叠加标题，不改动模型画面。
- 详细规范见 `00_通用规范/`。
