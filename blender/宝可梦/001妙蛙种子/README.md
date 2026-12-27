# 001 妙蛙种子 · Bulbasaur
普通标准形态；无游戏接入。按官方图鉴的 **0.700 m** 建立，以 Pokémon HOME 普通色渲染和图鉴立绘为主要造型参考。几何体、UV、纹理和蒙皮均独立制作，没有导入官方模型。
  
![站立四面](renders/model_sheet.png)

- **看模型**：[四视图](renders/model_sheet.png) · [立绘 / HOME / 本模型总览](renders/comparison.png) · [五组实际叠图](renders/reference_overlay.png) · [六动作 × 三帧](renders/motion_sheet.png)。
- **编辑**：打开 `model.blend`。模型朝 −Y、上为 +Z。视口可按 Z 选 Material Preview 检查透明眼板和全部贴图；F12 使用工程内的检查相机。若需操作骨骼，在 3D 视图打开 Overlays，选 `Creature.Rig` 后切 Pose Mode。四肢的 `IK.*` 与 `Pole.*` 操作脚底与肘膝方向。`ik_fk=1` 为 IK（默认），0 为 FK。`Target.*` 是计算脚端位置与方向的机制骨，不是额外要动画的控制器。源骨架的 `blink_L` / `blink_R` 驱动各自沿脸面合拢的眼睑；颌、耳和种子两节可以独立旋转。六个命名 Action 可在动作编辑器中选择；眨眼曲线随同动作本身。
- **运行时**：`exports/bulbasaur_deform.glb` 只含蒙皮网格、运行时骨、材质/内嵌图像、六个动作与眼睑形态键。面部用贴合头部曲面的薄片，身体和腿为同一连通笼，头耳、颌面也为同一笼。脚的浅色爪尖独立绑在同一只脚的 End 骨，背种以两节沿高渐变权重驱动。
- **复现**（Blender 4.3.2 / Python 3 + Pillow、NumPy）：
  ```bash
  python3 scripts/paint.py
  blender -b -t 2 --python-exit-code 2 -P scripts/build.py
  blender -b -t 2 --python-exit-code 2 -P scripts/verify.py
  blender -b -t 2 --python-exit-code 2 -P scripts/render.py
  blender -b -t 2 --python-exit-code 2 -P scripts/measure.py
  blender -b -t 2 --python-exit-code 2 -P scripts/rear_camera.py
  blender -b -t 2 --python-exit-code 2 -P scripts/material_roundtrip.py
  python3 scripts/image_validation.py
  python3 scripts/boards.py
  python3 scripts/document.py
  ```
- **核查**：[技术验证](reports/validation.json)、[骨骼/源笼和 IK/FK](reports/source.json)、[造型与限制](reports/review.md)、[建模前比例目标](reports/proportions.md)、[来源](references/sources.md)。公开资料不足以证明与同一官方游戏资产逐面、逐像素一致；授权手办照片仅作补充，不冒称官方游戏正交参考。
