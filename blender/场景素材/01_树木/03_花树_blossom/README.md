# 花树（Blossom Tree）

伞形树冠的春花乔木，春季满树粉花（默认材质），夏秋转为绿叶。

![preview](preview.png)

## 规格

| 项 | 值 |
|---|---|
| 类别 | 01_树木 / medium |
| 尺寸（X×Y×Z，米） | 9.08 × 9.20 × 7.38 |
| 树高 | 7.36 m |
| 树冠半径 | 3.66 m |
| 碰撞体 | `COL_Trunk` 圆柱 r=0.40 m，h=2.50 m |
| 默认材质季节 | spring（春 · 粉花满树） |

## LOD

| LOD | GLB | 三角面 | 建议切换距离 | 构成 |
|---|---|---|---|---|
| LOD0 | `blossom_lod0.glb` | 3972 | 0 m（默认） | 树干+全部枝干+完整叶簇（弯卡片）+果实 |
| LOD1 | `blossom_lod1.glb` | 995 | ≈45 m | 简化枝干+大卡片叶簇 |
| LOD2 | `blossom_lod2.glb` | 169 | ≈120 m | 极简树干+大卡片远景剪影 |

每个 LOD GLB 都同时包含 `COL_Trunk` 碰撞代理与全部 `ATT_*` 挂点（空节点，带 glTF extras）；引擎按 LOD0 实例化一次碰撞体即可。

## 交互挂点

| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |
|---|---|---|---|
| `ATT_Chop` | chop | (0.00, 0.00, 1.20) | 砍伐交互点：角色面向树干时触发；树倒后保留 `stump_height_m` 树桩 |
| `ATT_Shake` | shake | (0.00, 0.00, 5.15) | 摇晃交互点：触发落叶/落果粒子与果实掉落 |
| `ATT_CanopyCenter` | occlusion | (0.00, 0.00, 5.15) | 树冠中心与半径：用于相机遮挡淡化射线检测 |

## 材质与贴图

| 材质 | 用途 | 贴图（`textures/`） |
|---|---|---|
| `M_Blossom_Bark` | 树干与枝干 | `bark_albedo.png` / `bark_normal.png` / `bark_rough.png`（512² 可平铺） |
| `M_Blossom_Leaf` | 树叶（默认季节） | `leaf_blossom_albedo.png`（1024² RGBA 2×2 图集，alpha 裁切 MASK，双面） |

### 四季材质

![seasons](seasons.png)

| 季节 | 说明 | 图集 | 色相偏移 | 饱和度 | 明度 | 混色 |
|---|---|---|---|---|---|---|
| spring | 春 · 粉花满树 | `leaf_blossom_albedo.png` | 0.500 | 1.00 | 1.02 | — |
| summer | 夏 · 绿叶 | `leaf_blossom_green_albedo.png` | 0.500 | 1.00 | 1.00 | — |
| autumn | 秋 · 金红 | `leaf_blossom_green_albedo.png` | 0.425 | 1.05 | 1.02 | [0.84, 0.46, 0.12] × 0.30 |
| winter | 冬 · 枯枝 | `leaf_blossom_green_albedo.png` | 0.510 | 0.32 | 0.84 | [0.72, 0.76, 0.82] × 0.18 |

`.blend` 内保留了 `M_Blossom_Leaf_<Season>` 季节材质变体（直接替换叶片材质槽即可）；GLB 内导出的是默认季节材质 `M_Blossom_Leaf`。

## 风动顶点色（`Col`）

- `R` = 风动权重 0–1（根部 0 → 树干顶部约 0.30 → 树冠外缘约 1.0）
- `G` = 树叶遮罩（叶片 1，木质 0）
- `B` = 每张叶片卡片的随机相位 0–1（错开摆动）
- 导出为 glTF `COLOR_0`，着色器可按 `R * sin(TIME * speed + B * TAU)` 做风摆。

## LOD 对比

![lod](lod_sheet.png)

## 文件

```text
03_花树_blossom/
  blossom.blend              源工程（集合 ASSET / COL / ATT / STUDIO）
  blossom_lod0.glb / _lod1.glb / _lod2.glb
  textures/             贴图源文件
  renders/              原始渲染（raw_preview / raw_season_* / raw_lod_*）
  preview.png           主预览（带标题）
  seasons.png           四季材质对比
  lod_sheet.png         LOD0-2 对比
  meta.json             机读元数据
```

## 重建

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_trees.py" -- --only=blossom
```
