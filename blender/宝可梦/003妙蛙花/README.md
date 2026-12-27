# #003 妙蛙花 / Venusaur · V2

**美术整体返工版**。独立重构普通雄性标准形态，官方身高 2.0m，统一根位置、旋转与尺度，无新游戏接入。此目录保存一套 V2 模型，不把 V1 模型作为另一形态附带。

![V2四视](renders/妙蛙花_V2四视图.png)

- Blender 编辑源：[model.blend](model.blend)
- GLB：[venusaur_deform.glb](exports/venusaur_deform.glb)
- [V1/V2 同机位四视重渲](renders/妙蛙花_V1与V2_同机位四视图.png)
- [官方 HOME/立绘、授权立体参考实际轮廓叠图](renders/妙蛙花_HOME与立绘及授权参考_轮廓叠图.png)
- [真实 Pokémon 3D Pro 正/侧/背/斜/顶分镜](renders/妙蛙花_真实3D图鉴实机_多角对照.png)
- [五官、叶缘、厚掌、臀腿精修局部](renders/妙蛙花_五官叶缘及四肢_精修细节.png)
- [二次实体返工前后同机位精修](renders/妙蛙花_二次实体返工前后_同机位精修.png)
- [六组真实动作抽帧](renders/妙蛙花_V2六动作验证.png)
- [全文验收报告、剩余外形差异及数据](reports/validation.md)
- [重建参考来源和实际视频帧时间](references/v2-study.md)、[原参考来源](references/sources.md) · [几何比例](reports/proportions.md)

### 实质改造

V2 不复用官方游戏网格、游戏纹理或官方动作。新定义实际连续头面、内凹口腔和下颌闭壳、眼窝和贴合眼周线、真实掌面爪，整套躯干的原创体积场（1 个连续四边面笼、按部位场连续过渡的蒙皮）及6片完全可编辑尖裂宽叶、6片各自斑纹的宽扇花瓣。二次实体返工加大口内舌、调整圆虹膜与嘴角，重塑圆髋和短后掌、收细前胫与踝；六叶在共享径向拱面上交错，增加冠层连贯覆盖并检查每对叶片/花瓣根连接区域之外的实际几何交叉。保留官方属性、63 源骨、四肢 IK/FK 与双耳、眼睑、颌、叶和花运动。源 Blender 修改器可编辑，GLB 剥离控制骨并实测完整运行时骨架及内嵌自绘纹理。

### 独立重建

Blender 4.3.2、Python 3、Pillow、NumPy。可配置 CJK_FONT 和 CJK_FONT_BOLD 指定中文字体。于本目录逐条执行：

    python scripts/paint.py
    blender -b -t 2 --python-exit-code 2 -P scripts/build.py -- --quick
    blender -b -t 2 --python-exit-code 2 -P scripts/verify.py
    blender -b -t 2 --python-exit-code 2 -P scripts/motion_checks.py
    blender -b -t 2 --python-exit-code 2 -P scripts/topology.py
    blender -b -t 2 --python-exit-code 2 -P scripts/proportions.py
    blender -b -t 2 --python-exit-code 2 -P scripts/clearance.py
    blender -b -t 2 --python-exit-code 2 -P scripts/self_intersection.py
    blender -b -t 2 --python-exit-code 2 -P scripts/render_comparison.py
    python scripts/v2_plates.py
    python scripts/document.py
    python scripts/optimize_png.py
    python scripts/seal.py

同机位渲染 V1 原始预览已保存 references/v1-frozen-renders；如果有冻结 V1 的源工程，可传 render_comparison.py -- --v1 指向该文件重新渲染相同观察坐标。不需要下载任何额外游戏网格。动作在 Blender Action Editor 中选择 Idle、Walk、Run、Jump、Attack、Hit；Creature.Rig["ik_fk"]：1=IK，0=FK。姿态量测及技术通过与项目美术最终签收为不同结论，未声明官方像素级一致。
