# #003 妙蛙花 / Venusaur

标准非异色雄性。身高 **2.000 m**，脚底为零、根单位变换；源模型面向 Blender −Y。花、叶、皮肤和五官均独立重建，不含官方游戏网格或纹理。未接入游戏。

![四视图](renders/turnaround.png)

- **制作工程**：[model.blend](model.blend)，Blender 4.3.2。“模型 · Creature”下分主体、头、四肢、外观结构、五官。检查用的相机和灯不导出；参考图打包在源工程的图像数据中。
- **交换文件**：[venusaur_deform.glb](exports/venusaur_deform.glb)，仅含运行时骨架、蒙皮、六动作、材质与自绘内嵌纹理。
- **比较**：[实际轮廓叠图](renders/comparison.png)、[立绘和游戏原图对照](renders/official-study.png)、[参考来源及起稿比例](references/sources.md)。授权商品照片与游戏画面分开标注；不冒称官方标定四视。
- **动作**：[六组动作实测](renders/actions.png)、[背叶专项实渲与局部](renders/clearance-check.png) [碰撞检查记录](reports/clearance.json)。在 Blender 的 Dope Sheet → Action Editor 选择 Idle / Walk / Run / Jump / Attack / Hit；文件默认打开为中立站姿。选中 Creature.Rig，开 Overlays 可见控制骨。对象属性 ik_fk=1 使用 IK、0 直接 FK。
- **验收记录**：[尺寸、关节、导出回读与美术边界](reports/validation.md)、[迭代记录](reports/iterations.md)、[部位比例实测](reports/proportions.md)。

## 独立重建

需要 Blender 4.3.2、Python 3、Pillow、NumPy。拼版默认用 Noto Sans CJK，可用 CJK_FONT 和 CJK_FONT_BOLD 指定字体。从此目录运行：

    python scripts/paint.py
    blender -b -t 2 --python-exit-code 2 -P scripts/build.py
    blender -b -t 2 --python-exit-code 2 -P scripts/motion_checks.py
    blender -b -t 2 --python-exit-code 2 -P scripts/verify.py
    blender -b -t 2 --python-exit-code 2 -P scripts/proportions.py
    blender -b -t 2 --python-exit-code 2 -P scripts/topology.py
    blender -b -t 2 --python-exit-code 2 -P scripts/clearance.py
    python scripts/plates.py
    python scripts/clearance_plate.py
    python scripts/document.py
    python scripts/optimize_png.py
    python scripts/seal.py

向 build.py 末尾传入 -- --quick 只跳过渲染，仍重建源文件、骨架与 GLB。skin_limit.py、actions.py 由构建脚本载入。模型单位为米，动作 24 fps。构建及核验不需要联网，不写模板库或游戏目录。
