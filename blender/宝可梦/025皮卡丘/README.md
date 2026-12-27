# 025 · 皮卡丘｜Blender 标准角色模型

这是依据公开官方图鉴、插图、游戏内画面和宣传渲染，从零重建的普通雄性皮卡丘。只有一套模型；无帽子、装饰、绒毛、描边、底座、替代体型或形态键。并非官方游戏文件，也未导入、描摹或裁贴官方游戏网格/纹理。其未公开的精确网格、材质数值或骨骼参数不属于可核实的“官方数据”。

## 交付
  model.blend    Blender 4.3.2 源文件。4 个可编辑网格、19 根骨骼，贴图已内嵌。
  exports/pikachu_deform.glb      单根、一套蒙皮、无外部资源、相机、灯光或动画；供引擎导入。
  renders/pikachu-views.png    四视图对照。另有五张 960×960 真实 Blender Cycles 透明渲染。
  reports/validation.json    重开原生文件、变形冒烟测试和 GLB 重新导入的实测记录。
  reports/pose_validation.json / reports/glb_pose_validation.json    两个组合姿势的网格边长变化、复位误差和 GLB 的逐顶点姿态比较。
  每个顶点最多四个非零归一化蒙皮权重；压缩 .blend 仍为可直接打开的 Blender 文件。

## 坐标和比例
  1 Blender unit = 1 m。-Y 向前，+Z 向上。Creature.Rig 根对象为(0,0,0)、零旋转、单位缩放；世界原点是双足接地集合的包围框中心，而不是包括尾巴在内的外接框中心。
  静置姿势，缩放为 (1,1,1)。原始网格最低点 z=0，耳尖 z=0.4（单精度浮点表示）；公差 0.0000001 m。蒙皮矩阵的浮点误差详见 JSON。
  glTF 坐标 +Z 向前、+Y 向上；GLB 只包含角色（皮卡丘），没有相机灯光。运行时要调整个体大小，请等比缩放 Creature.Rig 实例，不要改网格。

## 查看 / 编辑
  打开 .blend 即可查看。Outliner：0025 · Pikachu → Creature.Rig；网格保持原生可编辑，以共用骨架绑定。
  角色预览的默认视图关闭了叠加层。若需姿势编辑，请在 Outliner 选择 Creature.Rig，启用视口叠加层并进入 Pose Mode。骨架显示为 Stick，如需透视查看可打开 Armature 的 In Front。按住 Alt+R 可还原所选骨骼旋转。
  纹理文件已 Pack。材质里的内嵌色图定义眼睛、脸颊、两条背纹；眼睛和脸颊为体表色块，不是额外眼球或贴纸。鼻、嘴纹、折角尾部和包含双耳与四肢的身体均可编辑；耳根、前肢、脚和躯体实际融合为同一个闭合连通网格，不是多个互相穿插的壳体。
  此次没有制作动画片段、面部表情或实时游戏 LOD；检查包附两种骨骼静态姿势的实际渲染和对应量化验证，主模型本身仍处于唯一标准休息姿势。没有把官方美术参考图片嵌进交付物。

## 参考与约束
  中国官方图鉴（身高 0.4m、体重 6.0kg，普通/超极巨分列）
  https://www.pokemon.cn/play/pokedex/0025
  官方 Pokédex 立绘（配色、五官、耳尖、普通雄性尾型）
  https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/025.png
  Let's Go 官方图鉴（站立 3D 渲染、游戏正面截图）
  https://www.pokemon.co.jp/ex/pika_vee/pokemon/180713_01.html
  https://www.pokemon.co.jp/ex/pika_vee/pokemon/images/poke_180713_01.png
  晶灿钻石/明亮珍珠 官方图鉴（3D 轮廓、肩胯、爪趾、耳尖和尾部连接）
  https://www.pokemon.co.jp/ex/bdsp/ja/pokemon/210818_07/
  https://www.pokemon.co.jp/ex/bdsp/assets/img/pokemon/ill_pokemon_07.png
  Let's Go 官方雄雌差异资料（雌性尾端心形，本模型不采用）
  https://www.pokemon.co.jp/ex/pika_vee/story/180713_08.html

  官方只给出了全身高度，未公布各局部的工程尺寸；本模型的耳、脸、肩胯及四肢比例依据上述可见图像估算。立绘动作与站姿不同，不按立绘中抬起的四肢做出第二个体型。


## 仓库状态与验收边界

- 本次以用户选定的精修版独立重建模型替换旧资产，不修改模板库、游戏资产和代码。旧建模文件仅保留在 Git 历史。
- 已验收尺寸、坐标、流形拓扑、19 骨蒙皮和两套组合静态姿态、GLB 重导入。
- 该版本采用已融合的编辑网格及直接 FK 形变骨，尚未实现模板库完整 IK/FK 控制、控制/机制骨集合、面部独立控制、低模非破坏性四边面笼子与全套六类动作验证；官方完整正交叠图亦未完成。因此仅标记为基础建模及当前导出检查通过，不标记为完整制作验收通过，不接入游戏。
- `.blend` 中包含用于检查的中性相机与灯光 Collection；GLB 不包含它们。不含台座、装饰或外部纹理。

## 重建 / 验证

Blender 4.3.2，Blender Python 需可导入 numpy、scipy 和 Pillow。先在此目录执行：

```sh
blender -b -t 10 --python-exit-code 1 -P scripts/make.py -- --final
blender -b --python-exit-code 1 -P scripts/verify.py
blender -b --python-exit-code 1 -P scripts/posecheck.py
blender -b --python-exit-code 1 -P scripts/glb_pose_compare.py
blender -b --python-exit-code 1 -P scripts/detailcheck.py
```

脚本将源模型输出至 `model.blend`，导出至 `exports/`，渲染至 `renders/`，验收数据至 `reports/`。`scripts/sheet.py` 与 `scripts/inspect_sheet.py` 可使用 Pillow 和 Noto Sans CJK 字体（原脚本为 Linux 字体路径）重新生成展示拼图。中间文件放在 `work/`，不入库。

- [四视图](renders/pikachu-views.png)
- [局部细节](renders/pikachu-refined-details.png)
- [组合姿态](renders/pikachu-refined-poses.png)
- [实测数据](reports/validation.json) / [姿态数据](reports/pose_validation.json) / [GLB 姿态回读](reports/glb_pose_validation.json)
- [投影校核](references/notes.txt) / [投影标记数据](reports/projection_landmarks.json)
