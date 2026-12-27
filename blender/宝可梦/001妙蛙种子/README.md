# 001 妙蛙种子 Bulbasaur · V2.1 紧凑美术返工
普通标准形态；官方图鉴身高0.700m、体重6.9kg。以真实官方游戏画面、HOME、图鉴立绘独立建模；不导入原厂网格/纹理/骨骼/动画，不修改模板、不接入game/。此前V1、V2历史交付保留。

- model.blend：完整压缩Blender 4.3.2源工程，头颈躯体一体低笼，四边面为主，非破坏Subsurf→固定对角线Geometry Nodes→Armature，完整Creature.Rig及真实6源动画、IK/FK、面部独立眨眼、颌、双耳和背种控制。
- exports/bulbasaur_deform.glb：与源固定三角拓扑一致的独立27形变骨/材质，六类动画。
- renders：001-妙蛙种子-官方多角度对照.png、001-妙蛙种子-美术返工前后细节.png、001-妙蛙种子-轮廓叠图.png、001-妙蛙种子-动作验证.png、001-妙蛙种子-动态交叉修复局部证据.png、HOME地标读数等。各板从真实资料和冷开渲染制作，V2旧版明确分列。
- reports/review.md：美术实修、实测尺寸、全部技术门禁和残差；full_intersections_source/glb.json源和真实运行时各143帧闭合网格扫描；fixed_triangulation.json及topology_roundtrip.json证明同一固三角连接；precise_before_detail.json 与 contact_patch_geometry.json 为实际旧V2三角交线和原顶点ID修复阶段证据。manifest.sha256可复核交付文件完整性。
- references：来源说明、实际3DS游戏截图、官方HOME、立绘、授权实体照片区分。revision_v2 为旧独立模型相同镜位渲染，非官方参考；revision_v1 旧证据仅在已保存的V2历史包内，本次不重复存放。纯正交官方三视未获得，不伪造成精确标定。

## 可重现工作流

使用Python 3（Pillow、NumPy、Matplotlib）及 Blender 4.3.2，工作目录为本资产。原始模型放样与重拓扑不依赖游戏模型。下列会在当前目录重建 V2 基础阶段，然后按实测交线记录重新构造 V2.1。最终ZIP保存已验证文件，不要求用户再次执行。重建到网格同拓扑所需的离散顺序由原脚本和原座标报告固定。

    python scripts/paint_v2_base.py
    blender -b -t 2 --python scripts/build.py -- --skip-renders
    python scripts/paint.py
    blender -b -t 2 --python scripts/refine_v21.py
    blender -b -t 2 --python scripts/fixed_topology_solver.py
    blender -b -t 2 --python scripts/finalize_fixed_topology.py
    blender -b -t 2 --python scripts/verify.py
    blender -b -t 2 --python scripts/measure.py
    blender -b -t 2 --python scripts/full_mesh_intersections.py -- source
    blender -b -t 2 --python scripts/full_mesh_intersections.py -- glb
    blender -b -t 2 --python scripts/topology_roundtrip.py
    blender -b -t 2 --python scripts/render.py
    blender -b -t 2 --python scripts/matched_views.py
    blender -b -t 2 --python scripts/material_roundtrip.py
    python scripts/image_validation.py
    python scripts/review_boards_v2.py
    python scripts/contact_plate.py
    python scripts/report_v21.py

修复定位脚本 precise_intersections.py 可另外对中间阶段扫描并生成实际窄相位三角交线记录。contact_patches.py 是可选的旧几何同ID局部证据提取程序；最终紧凑阶段清除退化顶点后不冒称仍有旧ID，完整最终源/GLB另有同轨迹逐帧扫描。接触板直接从已保存的几何数据重生。最终美术仍待独立审核，不以数值替代造型判断。

体积说明：授权实体摄影 band1–4 原图URL保留，目录图像等比缩至最大700px。模型渲染检查图采用无损WebP；中文对照板与回读验证原图PNG。V1旧比较证据已保存在V2历史包中，本次仅保留新精修所用V2同位实渲。
