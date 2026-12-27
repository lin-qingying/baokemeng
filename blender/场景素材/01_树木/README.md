# 01_树木

可复用的三维树木模型库：分层建模（树干 → 主枝 → 侧枝 → 细枝 → 叶簇卡片）、LOD0-2、树干碰撞体、交互挂点、四季材质与风动顶点色。

![总览](00_总览.png)

## 资产

| 目录 | 物种 | 树高 | 树冠半径 | LOD0/1/2 | 挂点 | 说明 |
|---|---|---|---|---|---|---|
| [`01_阔叶树_oak`](01_阔叶树_oak/README.md) | 阔叶树 Broadleaf Oak | 9.76 m | 4.08 m | 5,460 / 1,249 / 184 | `ATT_Chop` `ATT_Shake` `ATT_CanopyCenter` | 温带阔叶乔木，四季分明（春嫩绿 / 夏浓绿 / 秋橙黄 / 冬枯枝） |
| [`02_针叶树_fir`](02_针叶树_fir/README.md) | 针叶树 Fir Spruce | 12.81 m | 2.20 m | 3,834 / 1,421 / 771 | 同上 | 圆锥形针叶乔木，12 层轮生枝 + 针叶卡片，冬季挂雪 |
| [`03_花树_blossom`](03_花树_blossom/README.md) | 花树 Blossom Tree | 7.36 m | 3.66 m | 3,972 / 995 / 169 | 同上 | 伞形花冠，春季粉花（默认），夏秋绿叶 |
| [`04_果树_fruit`](04_果树_fruit/README.md) | 果树 Fruit Tree | 5.95 m | 2.61 m | 3,491 / 1,027 / 169 | 另含 `ATT_Fruit_01..14` | 矮冠果树，14 个果实挂点 + 独立果实网格 `SM_Fruit_LOD0/1` |

## 每个目录包含

```text
<编号_中文名>/
  <slug>.blend                源工程（集合 ASSET / COL / ATT / STUDIO，LOD0 可见）
  <slug>_lod0.glb / _lod1.glb / _lod2.glb
  textures/
    leaf_<slug>_albedo.png    1024² RGBA 2×2 叶片图集（花树另有 _green 版）
    bark_albedo/normal/rough.png  512² 可平铺树皮
  renders/                    raw_preview / raw_season_* / raw_lod_*
  preview.png                 主预览（带标题与规格）
  seasons.png                 四季材质对比
  lod_sheet.png               LOD0-2 对比
  meta.json                   机读元数据（尺寸 / LOD / 碰撞 / 挂点 / 材质 / 季节 / 风动）
  README.md                   单资产说明与重建命令
```

## 通用约定（摘要）

- 原点在树干根部中心，Z 向上，正面朝 -Y（glTF 为 +Z）；尺寸单位为米。
- 碰撞体 `COL_Trunk`：与树干同轴的圆柱，高度到主干分叉处；树冠不参与行走碰撞，只提供 `ATT_CanopyCenter` 做遮挡淡化。
- 叶片材质 `alphaMode=MASK (0.5)`、双面；风动顶点色 `Col`（R=风动权重，G=树叶遮罩，B=相位）。
- 完整规范见 [`../00_通用规范/`](../00_通用规范/)。

## 重建

```powershell
# 贴图（系统 Python + Pillow/numpy）
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\gen_textures.py" --trees

# 单棵树 / 全部（Blender 5.3 后台）
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_trees.py" -- --only=oak
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_trees.py" -- --all

# 合成预览 / 总览
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\finalize_previews.py" --only=trees
```
