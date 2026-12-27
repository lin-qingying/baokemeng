#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_plants — 构建 02_花草灌木 模型库（灌木 / 草丛 / 花丛）。

运行（Blender 5.3 后台）：
    blender -b --factory-startup --python build_plants.py -- --only=shrub [--draft] [--no-render] [--no-glb]
    blender -b --factory-startup --python build_plants.py -- --all

输出到 02_花草灌木/<编号_中文名>_<slug>/：
    <slug>.blend / <slug>_lod0..2.glb / textures/ / renders/ / preview.png / seasons.png / lod_sheet.png / meta.json / README.md
"""
import os
import sys
import math
import json
import time
import random

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy
from mathutils import Vector
from sa_geo import MeshBuilder, clamp, lerp
import sa_core as core

PLANT_ROOT = os.path.join(core.SCENE_ROOT, "02_花草灌木")

# V1.0 明亮自然风格化 3D 棚拍 look（仅表现层；几何不变）
STYLIZED_LOOK = {
    "sky_top": (0.24, 0.52, 0.90),
    "sky_horizon": (0.80, 0.90, 0.97),
    "ground_cols": ((0.30, 0.47, 0.22), (0.42, 0.59, 0.28)),
    "sun_energy": 3.3,
    "sun_color": (1.0, 0.96, 0.89),
    "sun_angle_deg": 4.0,
    "fill_color": (0.78, 0.88, 1.0),
    "fill_energy_scale": 0.95,
    "exposure_add": -0.08,
}

ATLAS_CELLS = [
    (0.0, 0.5, 0.5, 1.0),
    (0.5, 0.5, 1.0, 1.0),
    (0.0, 0.0, 0.5, 0.5),
    (0.5, 0.0, 1.0, 0.5),
]

PLANT_SPECS = {
    "shrub": {
        "folder": "01_灌木_shrub", "slug": "shrub", "name_cn": "灌木", "name_en": "Shrub",
        "atlas": "leaf_shrub_albedo.png", "leaf_mat": "M_Shrub_Leaf",
        "blurb": "约 1.1m 高的圆冠灌木：叶簇卡片堆叠成球冠，四季变色，可摇晃/躲藏，带圆柱碰撞体。",
        "canopy": {"center": [0.0, 0.0, 0.50], "radii": [0.80, 0.80, 0.58], "cluster_r": 0.36, "shell_clusters": 11},
        "cards": {"base_size": 0.56, "lod": {0: (7, 1.0, True), 1: (3, 1.42, False), 2: (2, 2.10, False)}},
        "collision": {"radius": 0.58, "height": 1.0},
        "seasons": {
            "spring": {"hue": 0.525, "sat": 0.90, "val": 1.16, "mix": None, "mix_fac": 0.0, "cn": "春 · 嫩绿"},
            "summer": {"hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 浓绿"},
            "autumn": {"hue": 0.430, "sat": 1.06, "val": 1.04, "mix": [0.84, 0.46, 0.12], "mix_fac": 0.32, "cn": "秋 · 橙黄"},
            "winter": {"hue": 0.510, "sat": 0.32, "val": 0.84, "mix": [0.72, 0.76, 0.82], "mix_fac": 0.16, "cn": "冬 · 灰绿"},
        },
        "base_season": "summer",
        "interaction": {"shake": True, "hide": True},
    },
    "grass_clump": {
        "folder": "02_草丛_grass_clump", "slug": "grass_clump", "name_cn": "草丛", "name_en": "Grass Clump",
        "atlas": "leaf_grass_albedo.png", "leaf_mat": "M_Grass_Leaf",
        "blurb": "约 0.6m 高的野草丛：放射状竖直草叶卡片，风动权重自下而上递增，可随风摆动/踩踏窸窣，无行走碰撞。",
        "cards": {"base_size": 0.60, "card_aspect": 1.0, "lod": {0: (7, 1.0, True), 1: (4, 1.35, False), 2: (2, 1.95, False)}},
        "collision": None,
        "seasons": {
            "spring": {"hue": 0.525, "sat": 0.94, "val": 1.14, "mix": None, "mix_fac": 0.0, "cn": "春 · 新绿"},
            "summer": {"hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 青绿"},
            "autumn": {"hue": 0.470, "sat": 0.86, "val": 1.02, "mix": [0.82, 0.66, 0.24], "mix_fac": 0.42, "cn": "秋 · 枯黄"},
            "winter": {"hue": 0.500, "sat": 0.34, "val": 0.86, "mix": [0.80, 0.82, 0.80], "mix_fac": 0.24, "cn": "冬 · 霜枯"},
        },
        "base_season": "summer",
        "interaction": {"rustle": True},
    },
    "flower_patch": {
        "folder": "03_花丛_flower_patch", "slug": "flower_patch", "name_cn": "花丛", "name_en": "Flower Patch",
        "atlas": "leaf_flower_albedo.png", "leaf_mat": "M_FlowerPatch_Leaf",
        "blurb": "约 0.55m 高的野花丛：红/黄/白三色花枝卡片 + 叶丛卡片混合，可采摘交互，无行走碰撞。",
        "cards": {"base_size": 0.58, "card_aspect": 1.0, "lod": {0: (9, 1.0, True), 1: (5, 1.35, False), 2: (2, 1.95, False)}},
        "cells": {0: [0, 3, 1, 0, 2, 3, 1, 2, 3], 1: [0, 3, 1, 2, 3], 2: [0, 3]},
        "collision": None,
        "seasons": {
            "spring": {"hue": 0.515, "sat": 0.98, "val": 1.10, "mix": None, "mix_fac": 0.0, "cn": "春 · 初花"},
            "summer": {"hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 盛花"},
            "autumn": {"hue": 0.470, "sat": 0.86, "val": 0.98, "mix": [0.80, 0.62, 0.26], "mix_fac": 0.30, "cn": "秋 · 花谢"},
            "winter": {"hue": 0.500, "sat": 0.32, "val": 0.84, "mix": [0.78, 0.80, 0.80], "mix_fac": 0.22, "cn": "冬 · 霜枯"},
        },
        "base_season": "summer",
        "interaction": {"pick": True},
    },
}
PLANT_ORDER = ["shrub", "grass_clump", "flower_patch"]


def wind_col(w, foliage, phase):
    return (clamp(w), 1.0 if foliage else 0.0, clamp(phase), 1.0)


# ---------------------------------------------------------------------------
# 灌木：叶簇球冠
# ---------------------------------------------------------------------------
def gen_shrub_clusters(spec, rng):
    can = spec["canopy"]
    cc = Vector(can["center"])
    cr = Vector(can["radii"])
    clusters = []
    n = can["shell_clusters"]
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n):
        zf = 1.0 - 2.0 * ((i + 0.5) / n) * 0.86
        zf = clamp(zf, -0.72, 0.97)
        ring = math.sqrt(max(0.0, 1.0 - zf * zf))
        theta = i * golden + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(theta) * ring, math.sin(theta) * ring, zf))
        p = cc + Vector((d.x * cr.x, d.y * cr.y, d.z * cr.z)) * rng.uniform(0.72, 0.92)
        clusters.append({"pos": p, "r": can["cluster_r"] * rng.uniform(0.85, 1.1)})
    # 冠顶与内部补簇
    clusters.append({"pos": cc + Vector((0.0, 0.0, cr.z * 0.72)), "r": can["cluster_r"] * 1.15})
    clusters.append({"pos": cc + Vector((0.0, 0.0, -cr.z * 0.05)), "r": can["cluster_r"] * 0.95})
    return {"clusters": clusters}


def add_shrub_cards(mb, spec, clusters, lod, rng, mat=0):
    can = spec["canopy"]
    cc = Vector(can["center"])
    cr = Vector(can["radii"])
    n_cards, scale, bent = spec["cards"]["lod"][lod]
    base_size = spec["cards"]["base_size"]
    z_lo = cc.z - cr.z
    z_span = max(cr.z * 2.0, 0.1)
    cls = clusters["clusters"]
    if lod == 2:
        cls = cls[::2][:8]
    for cl in cls:
        c = cl["pos"]
        r = cl["r"]
        for k in range(n_cards):
            theta = rng.uniform(0, math.tau)
            phi = rng.uniform(-0.5, 1.15)
            d = Vector((math.cos(theta) * math.cos(phi), math.sin(theta) * math.cos(phi), math.sin(phi)))
            if lod == 2 and k == 1:
                d = Vector((-d.x, -d.y, d.z * 0.5)).normalized()
            pos = c + d * r * rng.uniform(0.3, 0.9)
            rel = pos - cc
            q = Vector((rel.x / cr.x, rel.y / cr.y, rel.z / cr.z))
            ql = q.length
            if ql > 1.0:
                q = q * (1.0 / ql)
                pos = cc + Vector((q.x * cr.x, q.y * cr.y, q.z * cr.z))
            pos.z = max(pos.z, 0.05)
            out = pos - cc
            out = Vector((out.x / cr.x, out.y / cr.y, out.z / cr.z))
            out = out.normalized() if out.length > 1e-4 else Vector((0, 0, 1))
            nrm = out * 0.75 + d * 0.42 + Vector((0, 0, 0.25))
            nrm = nrm.normalized() if nrm.length > 1e-4 else Vector((0, 0, 1))
            up = Vector((rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55), 1.0)) + out * 0.25
            up.normalize()
            sz = base_size * scale * rng.uniform(0.84, 1.16)
            uv = ATLAS_CELLS[rng.randrange(4)]
            w_lo = 0.50 + 0.50 * clamp((pos.z - z_lo) / z_span)
            w_hi = clamp(w_lo + 0.18)
            phase = rng.random()
            c_bl = wind_col(w_lo, True, phase)
            c_tl = wind_col(w_hi, True, phase)
            if bent:
                c_m = wind_col((w_lo + w_hi) * 0.5, True, phase)
                cols = [c_bl, c_bl, c_m, c_m, c_tl, c_tl]
            else:
                cols = [c_bl, c_bl, c_tl, c_tl]
            mb.add_card(pos, nrm, up, sz * 0.95, sz, uv, mat=mat, colors=cols,
                        bend=(0.10 * sz if bent else 0.0))


# ---------------------------------------------------------------------------
# 草丛 / 花丛：放射状竖直卡片
# ---------------------------------------------------------------------------
def add_blade_cards(mb, spec, lod, rng, mat=0):
    n_cards, scale, bent = spec["cards"]["lod"][lod]
    base_size = spec["cards"]["base_size"]
    aspect = spec["cards"].get("card_aspect", 1.0)
    cells = spec.get("cells")
    for k in range(n_cards):
        if lod == 2:
            a = k * math.pi / n_cards + 0.25
            r = 0.015
        else:
            a = k * math.pi / n_cards + rng.uniform(-0.28, 0.28)
            r = rng.uniform(0.02, 0.16) * (1.0 if lod == 0 else 0.7)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        sz = base_size * scale * rng.uniform(0.86, 1.14)
        w = sz * aspect
        h = sz
        pos = Vector((out.x * r, out.y * r, h * 0.5 * 0.97))
        nrm = (out + Vector((0, 0, 0.18))
               + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0.0))).normalized()
        up = (-out * 0.10 + Vector((0, 0, 1.0))
              + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), 0.0))).normalized()
        if cells:
            cell_idx = cells[lod][k % len(cells[lod])]
        else:
            cell_idx = rng.randrange(4)
        uv = ATLAS_CELLS[cell_idx]
        phase = rng.random()
        c_b = wind_col(0.32, True, phase)
        c_t = wind_col(1.0, True, phase)
        if bent:
            c_m = wind_col(0.62, True, phase)
            cols = [c_b, c_b, c_m, c_m, c_t, c_t]
        else:
            cols = [c_b, c_b, c_t, c_t]
        mb.add_card(pos, nrm, up, w, h, uv, mat=mat, colors=cols,
                    bend=(0.06 * sz if bent else 0.0))


# ---------------------------------------------------------------------------
# 材质 / 构建
# ---------------------------------------------------------------------------
def make_plant_materials(spec, folder):
    tex_dir = os.path.join(folder, "textures")
    mats = {}
    atlas = os.path.join(tex_dir, spec["atlas"])
    mats["leaf"] = core.make_leaf_material(spec["leaf_mat"], atlas)
    seasons = {}
    for sname, scfg in spec["seasons"].items():
        mname = "M_%s_Leaf_%s" % (spec["slug"].replace("_", "").capitalize(), sname.capitalize())
        seasons[sname] = core.make_season_material(
            mname, atlas, hue=scfg["hue"], sat=scfg["sat"], val=scfg["val"],
            mix_color=scfg["mix"], mix_fac=scfg["mix_fac"])
    mats["seasons"] = seasons
    mats["collision"] = core.make_pbr_material("M_CollisionProxy", base_color=(0.2, 0.8, 0.35), roughness=0.9)
    return mats


def write_plant_readme(folder, meta):
    spec = PLANT_SPECS[meta["asset"]]
    lines = []
    lines.append("# %s（%s）" % (spec["name_cn"], spec["name_en"]))
    lines.append("")
    lines.append(spec["blurb"])
    lines.append("")
    lines.append("![preview](preview.png)")
    lines.append("")
    lines.append("## 规格")
    lines.append("")
    lines.append("| 项 | 值 |")
    lines.append("|---|---|")
    lines.append("| 类别 | 02_花草灌木 |")
    lines.append("| 尺寸（X×Y×Z，米） | %.2f × %.2f × %.2f |" % tuple(meta["dimensions_m"]))
    lines.append("| 高度 | %.2f m |" % meta["height_m"])
    if meta["collision"]:
        lines.append("| 碰撞体 | `%s` 圆柱 r=%.2f m，h=%.2f m |" % (
            meta["collision"]["node"], meta["collision"]["radius_m"], meta["collision"]["height_m"]))
    else:
        lines.append("| 碰撞体 | 无（可穿行，仅交互挂点） |")
    lines.append("| 默认材质季节 | %s（%s） |" % (spec["base_season"], spec["seasons"][spec["base_season"]]["cn"]))
    lines.append("")
    lines.append("## LOD")
    lines.append("")
    lines.append("| LOD | GLB | 三角面 | 建议切换距离 | 构成 |")
    lines.append("|---|---|---|---|---|")
    lod_desc = {0: "完整叶簇/草叶卡片（弯卡片）", 1: "简化大卡片", 2: "远景交叉大卡片"}
    for l in meta["lods"]:
        lines.append("| LOD%d | `%s` | %d | %s | %s |" % (
            l["level"], l["glb"], l["tris"],
            ("0 m（默认）" if l["level"] == 0 else "≈%d m" % l["suggested_switch_m"]), lod_desc[l["level"]]))
    lines.append("")
    lines.append("## 交互挂点")
    lines.append("")
    lines.append("| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |")
    lines.append("|---|---|---|---|")
    role_desc = {"shake": "摇晃：触发叶片抖动/落叶粒子", "hide": "躲藏点：草丛/灌木隐匿判定", "rustle": "窸窣点：角色穿过草丛时触发摆动", "pick": "采摘交互点：花朵/果实采摘"}
    for a in meta["attachments"]:
        lines.append("| `%s` | %s | (%.2f, %.2f, %.2f) | %s |" % (
            a["name"], a["role"], a["position_m"][0], a["position_m"][1], a["position_m"][2], role_desc.get(a["role"], "")))
    lines.append("")
    lines.append("## 材质与贴图")
    lines.append("")
    lines.append("- 叶片材质 `%s`：`textures/%s`（1024² RGBA 2×2 图集，alphaMode MASK 0.5，双面）" % (spec["leaf_mat"], spec["atlas"]))
    lines.append("- 季节材质变体 `M_*_Leaf_<Season>` 保存在 `.blend` 与 `meta.seasons`，GLB 导出默认季节")
    lines.append("")
    lines.append("![seasons](seasons.png)")
    lines.append("")
    lines.append("| 季节 | 说明 | 色相偏移 | 饱和度 | 明度 | 混色 |")
    lines.append("|---|---|---|---|---|---|")
    for sname in ("spring", "summer", "autumn", "winter"):
        s = spec["seasons"][sname]
        lines.append("| %s | %s | %.3f | %.2f | %.2f | %s |" % (
            sname, s["cn"], s["hue"], s["sat"], s["val"], ("%s × %.2f" % (s["mix"], s["mix_fac"])) if s["mix"] else "—"))
    lines.append("")
    lines.append("## 风动顶点色（`Col`）")
    lines.append("")
    lines.append("- `R` 风动权重（底部约 0.30 → 顶部 1.0），`G` = 1 树叶遮罩，`B` 随机相位，导出为 glTF `COLOR_0`")
    lines.append("")
    lines.append("## LOD 对比")
    lines.append("")
    lines.append("![lod](lod_sheet.png)")
    lines.append("")
    lines.append("## 重建")
    lines.append("")
    lines.append("```powershell")
    lines.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_plants.py" -- --only=%s' % spec["slug"])
    lines.append("```")
    lines.append("")
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote", os.path.join(folder, "README.md"))


def build_plant(slug, draft=False, do_render=True, do_glb=True):
    spec = PLANT_SPECS[slug]
    folder = os.path.join(PLANT_ROOT, spec["folder"])
    renders = os.path.join(folder, "renders")
    os.makedirs(renders, exist_ok=True)
    t0 = time.time()
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_col = core.get_collection("COL")
    col_att = core.get_collection("ATT")
    mats = make_plant_materials(spec, folder)

    rng = random.Random(hash(slug) % 1000 + 7)
    clusters = gen_shrub_clusters(spec, rng) if slug == "shrub" else None

    lod_objs = {}
    lod_tris = {}
    for lod in (0, 1, 2):
        mb = MeshBuilder()
        if slug == "shrub":
            add_shrub_cards(mb, spec, clusters, lod, random.Random(100 + lod), mat=0)
        else:
            add_blade_cards(mb, spec, lod, random.Random(200 + lod), mat=0)
        ob = mb.to_object("SM_Foliage_LOD%d" % lod, [mats["leaf"]], col_asset)
        lod_objs[lod] = [ob]
        lod_tris[lod] = {"foliage": mb.tri_count()}

    col_ob = None
    if spec["collision"]:
        cmb = MeshBuilder()
        r = spec["collision"]["radius"]
        h = spec["collision"]["height"]
        cmb.add_tube([Vector((0, 0, 0)), Vector((0, 0, h))], [r, r * 0.92], sides=8, mat=0,
                     cap_start=True, cap_end=True, smooth=False)
        col_ob = cmb.to_object("COL_%s" % slug.capitalize(), [mats["collision"]], col_col)
        col_ob.hide_render = True
        col_ob.hide_viewport = True

    att_empties = []
    if spec["interaction"].get("shake"):
        att_empties.append(core.add_empty("ATT_Shake", (0, 0, 0.55), col_att,
                                          {"role": "shake", "radius_m": 0.8}, size=0.2))
    if spec["interaction"].get("hide"):
        att_empties.append(core.add_empty("ATT_Hide", (0, 0, 0.5), col_att,
                                          {"role": "hide", "radius_m": 0.7}, size=0.2))
    if spec["interaction"].get("rustle"):
        att_empties.append(core.add_empty("ATT_Rustle", (0, 0, 0.25), col_att,
                                          {"role": "rustle", "radius_m": 0.45}, size=0.15))
    if spec["interaction"].get("pick"):
        att_empties.append(core.add_empty("ATT_Pick", (0, 0, 0.28), col_att,
                                          {"role": "pick", "interact_radius_m": 1.2, "respawn_s": 600}, size=0.15))

    for lod in (1, 2):
        for ob in lod_objs[lod]:
            ob.hide_render = True
            ob.hide_viewport = True

    lo, hi = core.object_bounds(lod_objs[0])
    core.build_studio(scene, (lo.x, lo.y, lo.z), (hi.x, hi.y, hi.z), style="nature", draft=draft,
                      res=(640 if draft else 1024), samples=(24 if draft else 48),
                      az_deg=-30.0, el_deg=13.0, lens=50.0, fill=0.74,
                      cam_target=(0.0, 0.0, (hi.z + lo.z) * 0.5), look=STYLIZED_LOOK)
    blend = os.path.join(folder, spec["slug"] + ".blend")
    core.save_blend(blend)

    clip_mats = [spec["leaf_mat"]]
    lod_entries = []
    lod_switch = [0, 28, 75]
    for lod in (0, 1, 2):
        entry = {"level": lod, "glb": "%s_lod%d.glb" % (spec["slug"], lod),
                 "tris": sum(lod_tris[lod].values()), "breakdown": lod_tris[lod], "suggested_switch_m": lod_switch[lod]}
        if do_glb:
            objs = list(lod_objs[lod]) + ([col_ob] if col_ob is not None else []) + att_empties
            core.export_glb(os.path.join(folder, entry["glb"]), objs, clip_materials=clip_mats)
        lod_entries.append(entry)

    raw_seasons = {s: "renders/raw_season_%s.png" % s for s in ("spring", "summer", "autumn", "winter")}
    raw_lods = {lod: "renders/raw_lod_%d.png" % lod for lod in (0, 1, 2)}
    if do_render:
        core.render_to(scene, os.path.join(renders, "raw_preview.png"),
                       res=(640 if draft else 1024), samples=(24 if draft else 48))
        fol_ob = lod_objs[0][0]
        for sname in ("spring", "summer", "autumn", "winter"):
            fol_ob.material_slots[0].material = mats["seasons"][sname]
            core.render_to(scene, os.path.join(renders, "raw_season_%s.png" % sname),
                           res=(384 if draft else 512), samples=(12 if draft else 20))
        fol_ob.material_slots[0].material = mats["leaf"]
        for lod in (0, 1, 2):
            for l2, objs in lod_objs.items():
                for ob in objs:
                    ob.hide_render = (l2 != lod)
            core.render_to(scene, os.path.join(renders, "raw_lod_%d.png" % lod),
                           res=(320 if draft else 448), samples=(8 if draft else 12))
        for l2, objs in lod_objs.items():
            for ob in objs:
                ob.hide_render = (l2 != 0)

    def jsonable(v):
        if isinstance(v, (list, tuple)):
            return [jsonable(x) for x in v]
        if isinstance(v, (int, float, str, bool)) or v is None:
            return v
        try:
            return float(v)
        except Exception:
            return str(v)

    att_meta = []
    for e in att_empties:
        props = {k: jsonable(e[k]) for k in e.keys()}
        att_meta.append({"name": e.name, "role": props.get("role", ""),
                         "position_m": [round(e.location.x, 3), round(e.location.y, 3), round(e.location.z, 3)],
                         "extras": props})
    seasons_meta = {}
    for sname in ("spring", "summer", "autumn", "winter"):
        s = spec["seasons"][sname]
        seasons_meta[sname] = {
            "label_cn": s["cn"],
            "material_in_blend": "M_%s_Leaf_%s" % (spec["slug"].replace("_", "").capitalize(), sname.capitalize()),
            "atlas": "textures/%s" % spec["atlas"],
            "hue_shift": s["hue"], "saturation": s["sat"], "value": s["val"],
            "mix_color": s["mix"], "mix_factor": s["mix_fac"],
        }
    height = round(hi.z, 2)
    col_desc = ("碰撞体 COL_%s" % slug.capitalize()) if spec["collision"] else "无碰撞（可穿行）"
    summary = "%s · 高 %.2f m · LOD0/1/2 = %d / %d / %d 面 · %s" % (
        spec["name_cn"], height, lod_entries[0]["tris"], lod_entries[1]["tris"], lod_entries[2]["tris"], col_desc)
    meta = {
        "asset": spec["slug"], "name_cn": spec["name_cn"], "name_en": spec["name_en"],
        "category": "02_花草灌木", "kind": "plant", "version": "1.1",
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "coordinate_system": "blender_z_up_meters",
        "gltf_axis_note": "导出 glTF 为 Y 轴向上：(x, y, z)_blender -> (x, z, -y)_gltf",
        "blend": spec["slug"] + ".blend",
        "dimensions_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
        "height_m": height,
        "base_season": spec["base_season"],
        "leaf_material": spec["leaf_mat"],
        "summary_line": summary,
        "lods": lod_entries,
        "collision": ({"node": "COL_%s" % slug.capitalize(), "shape": "cylinder",
                       "radius_m": spec["collision"]["radius"], "height_m": spec["collision"]["height"],
                       "offset_m": [0.0, 0.0, 0.0]} if spec["collision"] else None),
        "attachments": att_meta,
        "materials": [{
            "name": spec["leaf_mat"], "role": "foliage",
            "textures": {"albedo": "textures/%s" % spec["atlas"]},
            "pbr": {"alpha_mode": "MASK", "alpha_cutoff": 0.5, "double_sided": True, "roughness": 0.58, "metallic": 0.0},
        }],
        "textures": {"albedo": "textures/%s" % spec["atlas"]},
        "seasons": seasons_meta,
        "wind": {
            "vertex_color": "Col", "gltf_attribute": "COLOR_0",
            "channels": {"r": "wind_weight 0..1", "g": "foliage_mask 0/1", "b": "phase 0..1", "a": "1.0"},
            "suggested": "草叶/叶片按 R^2 摆动，顶部权重最大；B 错开相位",
        },
        "interaction": spec["interaction"],
        "renders": {"preview": "preview.png", "raw_preview": "renders/raw_preview.png",
                    "seasons": "seasons.png", "raw_seasons": raw_seasons,
                    "lod_sheet": "lod_sheet.png", "raw_lods": {str(k): v for k, v in raw_lods.items()}},
        "rebuild": "blender -b --factory-startup --python blender/场景素材/_共享/scripts/build_plants.py -- --only=%s" % spec["slug"],
    }
    core.write_meta(folder, meta)
    write_plant_readme(folder, meta)
    print("PLANT DONE", slug, "tris:", {k: sum(v.values()) for k, v in lod_tris.items()}, "height %.2f" % height,
          "%.1fs" % (time.time() - t0))
    return meta


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in argv
    no_render = "--no-render" in argv
    no_glb = "--no-glb" in argv
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    targets = only if only is not None else (list(PLANT_ORDER) if "--all" in argv else ["shrub"])
    for slug in targets:
        if slug not in PLANT_SPECS:
            print("unknown plant:", slug)
            continue
        print("=" * 70)
        print("BUILD PLANT", slug, "draft" if draft else "final")
        build_plant(slug, draft=draft, do_render=not no_render, do_glb=not no_glb)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
