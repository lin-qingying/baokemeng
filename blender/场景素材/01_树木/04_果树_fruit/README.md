# 果树（Fruit Tree）

矮冠果树：圆冠叶簇 + 14 个可采摘果实挂点（ATT_Fruit_01..14），独立果实网格 SM_Fruit。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 01_树木 / small |
| 尺寸（X×Y×Z，米） | 5.85 × 6.44 × 5.97 |
| 树高 | 5.95 m |
| 树冠半径 | 2.61 m |
| 碰撞体 | `COL_Trunk` 圆柱 r=0.32 m，h=2.10 m |
| 默认材质季节 | summer（夏 · 浓绿结果） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `fruit_lod0.glb` | 3491 | 0 m（默认） | 树干+全部枝干+完整叶簇（弯卡片）+果实 |
| LOD1 | `fruit_lod1.glb` | 1027 | ≈45 m | 简化枝干+大卡片叶簇 |
| LOD2 | `fruit_lod2.glb` | 169 | ≈120 m | 极简树干+大卡片远景剪影 |

每个 LOD GLB 都同时包含 `COL_Trunk` 碰撞代理与全部 `ATT_*` 挂点（空节点，带 glTF extras）；引擎按 LOD0 实例化一次碰撞体即可。

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Chop` | chop | (0.00, 0.00, 1.20) | 砍伐交互点：角色面向树干时触发；树倒后保留 `stump_height_m` 树桩 |
| `ATT_Shake` | shake | (0.00, 0.00, 3.95) | 摇晃交互点：触发落叶/落果粒子与果实掉落 |
| `ATT_CanopyCenter` | occlusion | (0.00, 0.00, 3.95) | 树冠中心与半径：用于相机遮挡淡化射线检测 |
| `ATT_Fruit_01` | fruit_slot | (2.25, 0.17, 3.44) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_02` | fruit_slot | (-2.06, 1.13, 3.52) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_03` | fruit_slot | (0.30, -2.32, 3.60) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_04` | fruit_slot | (1.37, 1.91, 3.70) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_05` | fruit_slot | (-2.30, -0.38, 3.84) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_06` | fruit_slot | (1.89, -1.27, 3.90) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_07` | fruit_slot | (-1.06, 2.02, 4.07) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_08` | fruit_slot | (-1.51, -1.95, 4.16) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_09` | fruit_slot | (2.31, 0.33, 4.26) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_10` | fruit_slot | (-2.19, 0.53, 4.33) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_11` | fruit_slot | (1.06, -2.03, 4.48) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_12` | fruit_slot | (0.43, 1.96, 4.49) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_13` | fruit_slot | (-1.62, -1.39, 4.73) | 果实挂点：果实生长/成熟/采摘位置 |
| `ATT_Fruit_14` | fruit_slot | (1.80, -0.49, 4.74) | 果实挂点：果实生长/成熟/采摘位置 |

## 材质与贴图

| 材质 | 用途 | 贴图（`textures/`） |
|---|---|---|
| `M_Fruit_Bark` | 树干与枝干 | `bark_albedo.png` / `bark_normal.png` / `bark_rough.png`（512² 可平铺） |
| `M_Fruit_Leaf` | 树叶（默认季节） | `leaf_fruit_albedo.png`（1024² RGBA 2×2 图集，alpha 裁切 MASK，双面） |
| `M_Fruit_Fruit` | 果实 | 纯 PBR 色（无贴图） |

### 四季材质

![seasons](seasons.png)

| 季节 | 说明 | 图集 | 色相偏移 | 饱和度 | 明度 | 混色 |
|---|---|---|---|---|---|---|
| spring | 春 · 新叶 | `leaf_fruit_albedo.png` | 0.520 | 0.92 | 1.14 | — |
| summer | 夏 · 浓绿结果 | `leaf_fruit_albedo.png` | 0.500 | 1.00 | 1.00 | — |
| autumn | 秋 · 熟果黄叶 | `leaf_fruit_albedo.png` | 0.430 | 1.02 | 1.02 | [0.82, 0.48, 0.12] × 0.26 |
| winter | 冬 · 落叶后（果实隐藏） | `leaf_fruit_albedo.png` | 0.510 | 0.30 | 0.84 | [0.72, 0.76, 0.82] × 0.16 |

`.blend` 内保留了 `M_Fruit_Leaf_<Season>` 季节材质变体（直接替换叶片材质槽即可）；GLB 内导出的是默认季节材质 `M_Fruit_Leaf`。

## 风动顶点色（`Col`）

- `R` = 风动权重 0–1（根部 0 → 树干顶部约 0.30 → 树冠外缘约 1.0）
- `G` = 树叶遮罩（叶片 1，木质 0）
- `B` = 每张叶片卡片的随机相位 0–1（错开摆动）
- 导出为 glTF `COLOR_0`，着色器可按 `R * sin(TIME * speed + B * TAU)` 做风摆。

## LOD 对比

![lod](lod_sheet.png)

## 文件

```text
04_果树_fruit/
  fruit.blend              源工程（集合 ASSET / COL / ATT / STUDIO）
  fruit_lod0.glb / _lod1.glb / _lod2.glb
  textures/             贴图源文件
  renders/              原始渲染（raw_preview / raw_season_* / raw_lod_*）
  preview.png           主预览（带标题）
  seasons.png           四季材质对比
  lod_sheet.png         LOD0-2 对比
  meta.json             机读元数据
```

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_trees.py" -- --only=fruit
```
