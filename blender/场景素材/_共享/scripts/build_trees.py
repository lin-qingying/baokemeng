#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_trees — 构建 01_树木 模型库（4 种树：阔叶 / 针叶 / 花树 / 果树）。

运行（Blender 5.3 后台）：
    blender -b --factory-startup --python build_trees.py -- --only=oak [--draft] [--no-render] [--no-glb]
    blender -b --factory-startup --python build_trees.py -- --all

每种树输出到 01_树木/<编号_中文名>_<slug>/：
    <slug>.blend                    源工程（LOD0-2 / 碰撞体 / 交互挂点 / 季节材质 / 棚拍）
    <slug>_lod0.glb / _lod1.glb / _lod2.glb   游戏用 GLB（含 COL_ / ATT_ 节点与 extras）
    renders/raw_preview.png         主预览原始渲染
    renders/raw_season_*.png        四季材质预览原始渲染
    renders/raw_lod_*.png           LOD 对比原始渲染
    meta.json                       机读元数据
    README.md                       资产说明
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
from sa_geo import MeshBuilder, clamp, lerp, smoothstep
import sa_core as core

TREE_ROOT = os.path.join(core.SCENE_ROOT, "01_树木")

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

# 2×2 叶片图集 UV 区域（u0, v0, u1, v1），顺序：左上、右上、左下、右下
ATLAS_CELLS = [
    (0.0, 0.5, 0.5, 1.0),
    (0.5, 0.5, 1.0, 1.0),
    (0.0, 0.0, 0.5, 0.5),
    (0.5, 0.0, 1.0, 0.5),
]

# ---------------------------------------------------------------------------
# 物种配置
# ---------------------------------------------------------------------------
SPECS = {
    "oak": {
        "folder": "01_阔叶树_oak", "slug": "oak", "name_cn": "阔叶树", "name_en": "Broadleaf Oak",
        "kind": "broadleaf", "seed": 101, "atlas": "leaf_oak_albedo.png",
        "leaf_mat": "M_Oak_Leaf", "bark_mat": "M_Oak_Bark",
        "size_class": "large", "blurb": "温带阔叶乔木，粗壮分叉树干 + 多层叶簇树冠，四季分明（春嫩绿 / 夏浓绿 / 秋橙黄 / 冬枯枝）。",
        "trunk": {"split_z": 5.6, "r_base": 0.50, "r_top": 0.20, "lean_x": 0.16, "lean_y": 0.10, "phase": 0.4},
        "primary": {"count": 5, "z_min": 3.6, "z_max": 5.3, "el": 32.0, "len": 3.5, "segs": 7, "droop": 0.22, "lift": 0.14, "r_factor": 0.56, "r_tip": 0.05},
        "secondary": {"ts": [0.42, 0.72, 0.98], "el": 30.0, "len": 1.9, "segs": 5, "droop": 0.20, "r_tip": 0.022},
        "twig": {"len": 0.72, "segs": 3, "r_tip": 0.010, "prob": 0.68},
        "canopy": {"center": [0.0, 0.0, 6.35], "radii": [4.3, 4.3, 2.75], "cluster_r": 0.95, "shell_clusters": 14},
        "cards": {"base_size": 1.72, "lod": {0: (10, 1.0, True), 1: (4, 1.42, False), 2: (2, 2.20, False)}},
        "collision": {"radius": 0.56, "height": 5.6},
        "seasons": {
            "spring": {"atlas": "leaf_oak_albedo.png", "hue": 0.525, "sat": 0.90, "val": 1.16, "mix": None, "mix_fac": 0.0, "cn": "春 · 嫩绿新叶"},
            "summer": {"atlas": "leaf_oak_albedo.png", "hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 浓绿"},
            "autumn": {"atlas": "leaf_oak_albedo.png", "hue": 0.425, "sat": 1.08, "val": 1.05, "mix": [0.86, 0.44, 0.10], "mix_fac": 0.34, "cn": "秋 · 橙黄"},
            "winter": {"atlas": "leaf_oak_albedo.png", "hue": 0.510, "sat": 0.30, "val": 0.82, "mix": [0.70, 0.74, 0.80], "mix_fac": 0.18, "cn": "冬 · 枯枝灰绿"},
        },
        "base_season": "summer",
        "interaction": {"chop": True, "shake": True, "harvest": False},
    },
    "fir": {
        "folder": "02_针叶树_fir", "slug": "fir", "name_cn": "针叶树", "name_en": "Fir Spruce",
        "kind": "fir", "seed": 202, "atlas": "leaf_fir_albedo.png",
        "leaf_mat": "M_Fir_Leaf", "bark_mat": "M_Fir_Bark",
        "size_class": "tall", "blurb": "高耸圆锥形针叶乔木，轮生下垂枝条 + 针叶枝卡片，冬季带雪色。",
        "trunk": {"height": 11.4, "r_base": 0.44, "r_top": 0.035, "flare": 1.25},
        "tiers": {"count": 12, "z_min": 1.9, "z_max": 10.85, "radius_bottom": 3.05, "radius_top": 0.32, "branches_bottom": 7, "branches_top": 5, "droop": 0.17, "branch_segs": 3},
        "cards": {"base_size": 1.50, "lod": {0: (4, 1.0, True), 1: (2, 1.45, False), 2: (1, 2.30, False)}},
        "collision": {"radius": 0.50, "height": 11.6},
        "seasons": {
            "spring": {"atlas": "leaf_fir_albedo.png", "hue": 0.520, "sat": 0.95, "val": 1.14, "mix": None, "mix_fac": 0.0, "cn": "春 · 新梢"},
            "summer": {"atlas": "leaf_fir_albedo.png", "hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 深绿"},
            "autumn": {"atlas": "leaf_fir_albedo.png", "hue": 0.485, "sat": 0.96, "val": 0.96, "mix": [0.52, 0.40, 0.16], "mix_fac": 0.14, "cn": "秋 · 微黄"},
            "winter": {"atlas": "leaf_fir_albedo.png", "hue": 0.500, "sat": 0.52, "val": 0.95, "mix": [0.88, 0.92, 0.97], "mix_fac": 0.26, "cn": "冬 · 挂雪"},
        },
        "base_season": "summer",
        "interaction": {"chop": True, "shake": True, "harvest": False},
    },
    "blossom": {
        "folder": "03_花树_blossom", "slug": "blossom", "name_cn": "花树", "name_en": "Blossom Tree",
        "kind": "broadleaf", "seed": 303, "atlas": "leaf_blossom_albedo.png",
        "leaf_mat": "M_Blossom_Leaf", "bark_mat": "M_Blossom_Bark",
        "size_class": "medium", "blurb": "伞形树冠的春花乔木，春季满树粉花（默认材质），夏秋转为绿叶。",
        "trunk": {"split_z": 2.5, "r_base": 0.34, "r_top": 0.17, "lean_x": 0.12, "lean_y": 0.09, "phase": 1.1},
        "primary": {"count": 4, "z_min": 1.7, "z_max": 2.45, "el": 42.0, "len": 3.5, "segs": 7, "droop": 0.20, "lift": 0.14, "r_factor": 0.60, "r_tip": 0.04},
        "secondary": {"ts": [0.48, 0.78, 1.0], "el": 24.0, "len": 1.75, "segs": 5, "droop": 0.30, "r_tip": 0.02},
        "twig": {"len": 0.66, "segs": 3, "r_tip": 0.009, "prob": 0.62},
        "canopy": {"center": [0.0, 0.0, 5.15], "radii": [3.85, 3.85, 1.95], "cluster_r": 0.86, "shell_clusters": 12},
        "cards": {"base_size": 1.50, "lod": {0: (9, 1.0, True), 1: (4, 1.42, False), 2: (2, 2.20, False)}},
        "collision": {"radius": 0.40, "height": 2.5},
        "seasons": {
            "spring": {"atlas": "leaf_blossom_albedo.png", "hue": 0.500, "sat": 1.00, "val": 1.02, "mix": None, "mix_fac": 0.0, "cn": "春 · 粉花满树"},
            "summer": {"atlas": "leaf_blossom_green_albedo.png", "hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 绿叶"},
            "autumn": {"atlas": "leaf_blossom_green_albedo.png", "hue": 0.425, "sat": 1.05, "val": 1.02, "mix": [0.84, 0.46, 0.12], "mix_fac": 0.30, "cn": "秋 · 金红"},
            "winter": {"atlas": "leaf_blossom_green_albedo.png", "hue": 0.510, "sat": 0.32, "val": 0.84, "mix": [0.72, 0.76, 0.82], "mix_fac": 0.18, "cn": "冬 · 枯枝"},
        },
        "base_season": "spring",
        "interaction": {"chop": True, "shake": True, "harvest": False},
    },
    "fruit": {
        "folder": "04_果树_fruit", "slug": "fruit", "name_cn": "果树", "name_en": "Fruit Tree",
        "kind": "broadleaf", "seed": 404, "atlas": "leaf_fruit_albedo.png",
        "leaf_mat": "M_Fruit_Leaf", "bark_mat": "M_Fruit_Bark",
        "size_class": "small", "blurb": "矮冠果树：圆冠叶簇 + 14 个可采摘果实挂点（ATT_Fruit_01..14），独立果实网格 SM_Fruit。",
        "trunk": {"split_z": 2.1, "r_base": 0.27, "r_top": 0.14, "lean_x": 0.10, "lean_y": 0.07, "phase": 2.0},
        "primary": {"count": 4, "z_min": 1.45, "z_max": 2.05, "el": 38.0, "len": 2.55, "segs": 6, "droop": 0.22, "lift": 0.12, "r_factor": 0.62, "r_tip": 0.035},
        "secondary": {"ts": [0.5, 0.82], "el": 24.0, "len": 1.35, "segs": 4, "droop": 0.28, "r_tip": 0.018},
        "twig": {"len": 0.55, "segs": 3, "r_tip": 0.008, "prob": 0.55},
        "canopy": {"center": [0.0, 0.0, 3.95], "radii": [2.75, 2.75, 1.75], "cluster_r": 0.72, "shell_clusters": 11},
        "cards": {"base_size": 1.25, "lod": {0: (9, 1.0, True), 1: (4, 1.42, False), 2: (2, 2.20, False)}},
        "fruit": {"count": 14, "radius": 0.085, "seed": 4041},
        "collision": {"radius": 0.32, "height": 2.1},
        "seasons": {
            "spring": {"atlas": "leaf_fruit_albedo.png", "hue": 0.520, "sat": 0.92, "val": 1.14, "mix": None, "mix_fac": 0.0, "cn": "春 · 新叶"},
            "summer": {"atlas": "leaf_fruit_albedo.png", "hue": 0.500, "sat": 1.00, "val": 1.00, "mix": None, "mix_fac": 0.0, "cn": "夏 · 浓绿结果"},
            "autumn": {"atlas": "leaf_fruit_albedo.png", "hue": 0.430, "sat": 1.02, "val": 1.02, "mix": [0.82, 0.48, 0.12], "mix_fac": 0.26, "cn": "秋 · 熟果黄叶"},
            "winter": {"atlas": "leaf_fruit_albedo.png", "hue": 0.510, "sat": 0.30, "val": 0.84, "mix": [0.72, 0.76, 0.82], "mix_fac": 0.16, "cn": "冬 · 落叶后（果实隐藏）"},
        },
        "base_season": "summer",
        "interaction": {"chop": True, "shake": True, "harvest": True},
    },
}


# ---------------------------------------------------------------------------
# 通用几何辅助
# ---------------------------------------------------------------------------
def wind_col(w, foliage, phase):
    return (clamp(w), 1.0 if foliage else 0.0, clamp(phase), 1.0)


def polyline_point_at(pts, rad, t):
    """按弧长比例取折线上的点与该处半径。"""
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
    total = max(cum[-1], 1e-6)
    target = clamp(t) * total
    for i in range(1, len(pts)):
        if cum[i] >= target or i == len(pts) - 1:
            seg = max(cum[i] - cum[i - 1], 1e-6)
            f = clamp((target - cum[i - 1]) / seg)
            p = pts[i - 1].lerp(pts[i], f)
            r = lerp(rad[i - 1], rad[i], f)
            d = (pts[i] - pts[i - 1]).normalized()
            return p, r, d
    return pts[-1], rad[-1], (pts[-1] - pts[-2]).normalized()


def subsample(pts, rad, k):
    """把折线抽稀到 k+1 个点（保留首尾）。"""
    n = len(pts)
    if n <= k + 1:
        return list(pts), list(rad)
    idx = [int(round(i * (n - 1) / k)) for i in range(k + 1)]
    return [pts[i] for i in idx], [rad[i] for i in idx]


def grow(start, az, el, length, segs, rng, droop=0.0, lift=0.0, wobble=0.03):
    """从 start 沿方向 (az, el) 生长一段弯曲枝条。"""
    d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    pts = [Vector(start)]
    cur = Vector(start)
    step = length / segs
    for _ in range(segs):
        d = d + Vector((0.0, 0.0, (lift - droop) * step))
        if wobble > 0:
            d = d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.6))) * (wobble * step)
        if d.length < 1e-6:
            d = Vector((0, 0, 1))
        d.normalize()
        cur = cur + d * step
        pts.append(cur.copy())
    return pts


def add_sphere(mb, center, radius, segs=8, rings=5, mat=0, color=None):
    """低面数 UV 球（果实）。"""
    c = Vector(center)
    rows = []
    for r in range(1, rings):
        lat = -math.pi * 0.5 + math.pi * r / rings
        rr = math.cos(lat) * radius
        zz = math.sin(lat) * radius
        row = []
        for s in range(segs):
            a = math.tau * s / segs
            row.append(mb.vert((c.x + math.cos(a) * rr, c.y + math.sin(a) * rr, c.z + zz), color))
        rows.append(row)
    top = mb.vert((c.x, c.y, c.z + radius), color)
    bot = mb.vert((c.x, c.y, c.z - radius), color)
    for s in range(segs):
        s1 = (s + 1) % segs
        mb.face([top, rows[-1][s], rows[-1][s1]], [(0.5, 1.0), (s / segs, 0.9), ((s + 1) / segs, 0.9)], mat, True)
        mb.face([bot, rows[0][s1], rows[0][s]], [(0.5, 0.0), ((s + 1) / segs, 0.1), (s / segs, 0.1)], mat, True)
    for r in range(len(rows) - 1):
        lo, hi = rows[r], rows[r + 1]
        v0 = (r + 1) / rings
        v1 = (r + 2) / rings
        for s in range(segs):
            s1 = (s + 1) % segs
            mb.face([lo[s], lo[s1], hi[s1], hi[s]],
                    [(s / segs, v0), ((s + 1) / segs, v0), ((s + 1) / segs, v1), (s / segs, v1)], mat, True)


# ---------------------------------------------------------------------------
# 阔叶树骨架（oak / blossom / fruit 共用）
# ---------------------------------------------------------------------------
def gen_broadleaf_skeleton(spec, rng):
    tr = spec["trunk"]
    H = tr["split_z"]
    n = 10
    trunk_pts = []
    trunk_rad = []
    for i in range(n + 1):
        t = i / n
        z = H * t
        x = tr["lean_x"] * math.sin(z * 0.85 + tr["phase"])
        y = tr["lean_y"] * math.sin(z * 0.62 + tr["phase"] * 0.5)
        trunk_pts.append(Vector((x, y, z)))
        r = lerp(tr["r_base"], tr["r_top"], t ** 0.85)
        if i == 0:
            r *= 1.22
        elif i == 1:
            r *= 1.06
        trunk_rad.append(r)

    branches = []
    primaries = []
    pr = spec["primary"]
    for k in range(pr["count"]):
        z_att = lerp(pr["z_min"], pr["z_max"], k / max(1, pr["count"] - 1))
        t = clamp(z_att / H)
        pos, r_at, _ = polyline_point_at(trunk_pts, trunk_rad, t)
        az = k * math.tau / pr["count"] + rng.uniform(-0.28, 0.28)
        el = math.radians(pr["el"] + rng.uniform(-8, 8))
        length = pr["len"] * rng.uniform(0.88, 1.10)
        pts = grow(pos, az, el, length, pr["segs"], rng, droop=pr["droop"], lift=pr["lift"], wobble=0.03)
        r0 = max(0.05, r_at * pr["r_factor"])
        r1 = pr["r_tip"]
        rad = [lerp(r0, r1, (i / (len(pts) - 1)) ** 0.8) for i in range(len(pts))]
        b = {"pts": pts, "rad": rad, "level": 1, "az": az, "length": length}
        branches.append(b)
        primaries.append(b)

    se = spec["secondary"]
    for pb in primaries:
        for ti, t in enumerate(se["ts"]):
            pos, r_at, _ = polyline_point_at(pb["pts"], pb["rad"], t)
            for side in (-1, 1):
                az = pb["az"] + side * rng.uniform(0.55, 1.15)
                el = math.radians(se["el"] + rng.uniform(-12, 12))
                length = se["len"] * rng.uniform(0.82, 1.15) * (1.0 - 0.22 * t)
                spts = grow(pos, az, el, length, se["segs"], rng, droop=se["droop"], lift=0.04, wobble=0.04)
                r0 = max(0.022, r_at * 0.62)
                r1 = se["r_tip"]
                rad = [lerp(r0, r1, (i / (len(spts) - 1)) ** 0.8) for i in range(len(spts))]
                branches.append({"pts": spts, "rad": rad, "level": 2, "az": az, "length": length})

    tw = spec["twig"]
    secondaries = [b for b in branches if b["level"] == 2]
    for sb in secondaries:
        tip = sb["pts"][-1]
        for side in (-1, 1):
            if rng.random() > tw["prob"]:
                continue
            az = sb["az"] + side * rng.uniform(0.45, 1.05)
            el = math.radians(rng.uniform(5, 38))
            length = tw["len"] * rng.uniform(0.75, 1.15)
            tpts = grow(tip, az, el, length, tw["segs"], rng, droop=0.24, lift=0.0, wobble=0.05)
            rad = [lerp(sb["rad"][-1] * 0.85, tw["r_tip"], i / tw["segs"]) for i in range(tw["segs"] + 1)]
            branches.append({"pts": tpts, "rad": rad, "level": 3, "az": az, "length": length})

    can = spec["canopy"]
    clusters = []
    for sb in secondaries:
        clusters.append({"pos": sb["pts"][-1] + Vector((0, 0, 0.12)),
                         "r": can["cluster_r"] * rng.uniform(0.85, 1.15)})
    for tb in [b for b in branches if b["level"] == 3]:
        if rng.random() < 0.55:
            clusters.append({"pos": tb["pts"][-1] + Vector((0, 0, 0.08)),
                             "r": can["cluster_r"] * rng.uniform(0.72, 0.98)})
    cc = Vector(can["center"])
    cr = Vector(can["radii"])
    # 树冠外壳簇：黄金角均匀铺在椭球上半部，保证轮廓圆整不缺口
    n_shell = can["shell_clusters"]
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_shell):
        zf = 1.0 - 2.0 * ((i + 0.5) / n_shell) * 0.82
        zf = clamp(zf, -0.68, 0.97)
        ring = math.sqrt(max(0.0, 1.0 - zf * zf))
        theta = i * golden + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(theta) * ring, math.sin(theta) * ring, zf))
        p = cc + Vector((d.x * cr.x, d.y * cr.y, d.z * cr.z)) * rng.uniform(0.78, 0.95)
        clusters.append({"pos": p, "r": can["cluster_r"] * rng.uniform(0.85, 1.08)})
    # 冠顶补一簇，避免顶部中央缺口
    clusters.append({"pos": cc + Vector((0.0, 0.0, cr.z * 0.80)), "r": can["cluster_r"] * 1.20})
    # 把越出树冠椭球的簇收回到椭球内，保证树冠轮廓圆整
    for cl in clusters:
        rel = cl["pos"] - cc
        d = Vector((rel.x / cr.x, rel.y / cr.y, rel.z / cr.z))
        l = d.length
        if l > 0.96:
            d = d * (0.96 / l)
            cl["pos"] = cc + Vector((d.x * cr.x, d.y * cr.y, d.z * cr.z))
    return {"trunk": {"pts": trunk_pts, "rad": trunk_rad}, "branches": branches, "clusters": clusters}


# ---------------------------------------------------------------------------
# 针叶树骨架
# ---------------------------------------------------------------------------
def gen_fir_skeleton(spec, rng):
    tr = spec["trunk"]
    H = tr["height"]
    n = 12
    trunk_pts = []
    trunk_rad = []
    for i in range(n + 1):
        t = i / n
        z = H * t
        x = 0.06 * math.sin(z * 0.5 + 0.8)
        y = 0.05 * math.sin(z * 0.4 + 0.2)
        trunk_pts.append(Vector((x, y, z)))
        r = lerp(tr["r_base"], tr["r_top"], t ** 0.9)
        if i == 0:
            r *= tr["flare"]
        trunk_rad.append(r)

    ti = spec["tiers"]
    branches = []
    for i in range(ti["count"]):
        t = i / max(1, ti["count"] - 1)
        z = lerp(ti["z_min"], ti["z_max"], t ** 0.92)
        tier_r = lerp(ti["radius_bottom"], ti["radius_top"], t ** 0.85)
        n_b = int(round(lerp(ti["branches_bottom"], ti["branches_top"], t)))
        az0 = i * 2.39996 + rng.uniform(-0.2, 0.2)
        # 树干该高度半径
        pos_t, r_trunk, _ = polyline_point_at(trunk_pts, trunk_rad, clamp(z / H))
        for k in range(n_b):
            az = az0 + k * math.tau / n_b + rng.uniform(-0.18, 0.18)
            length = tier_r * rng.uniform(0.88, 1.06)
            el = math.radians(-6.0 + rng.uniform(-5, 5))
            start = Vector((pos_t.x, pos_t.y, z))
            pts = grow(start, az, el, length, ti["branch_segs"], rng, droop=ti["droop"], lift=0.02, wobble=0.025)
            r0 = 0.052 * (1.0 - 0.55 * t)
            rad = [lerp(r0, 0.010, (j / (len(pts) - 1)) ** 0.8) for j in range(len(pts))]
            branches.append({"pts": pts, "rad": rad, "tier": i, "t": t, "az": az, "length": length, "tier_r": tier_r})
    clusters = []
    for i in range(ti["count"]):
        z = lerp(ti["z_min"], ti["z_max"], (i / max(1, ti["count"] - 1)) ** 0.92)
        clusters.append({"pos": Vector((0, 0, z)), "r": lerp(ti["radius_bottom"], ti["radius_top"], (i / max(1, ti["count"] - 1)) ** 0.85) * 0.55})
    return {"trunk": {"pts": trunk_pts, "rad": trunk_rad}, "branches": branches, "clusters": clusters}


# ---------------------------------------------------------------------------
# 树冠叶片
# ---------------------------------------------------------------------------
def add_foliage_cards(mb, spec, skeleton, lod, rng, tree_h, mat=0):
    can = spec["canopy"]
    cc = Vector(can["center"])
    cr = Vector(can["radii"])
    z_lo = cc.z - cr.z
    z_span = max(cr.z * 2.0, 0.1)
    n_cards, scale, bent = spec["cards"]["lod"][lod]
    base_size = spec["cards"]["base_size"]
    clusters = skeleton["clusters"]
    if lod == 2:
        # 远景只保留均匀抽样的若干簇
        step = max(1, len(clusters) // 14)
        clusters = clusters[::step][:16]
    for ci, cl in enumerate(clusters):
        c = cl["pos"]
        r = cl["r"]
        for k in range(n_cards):
            theta = rng.uniform(0, math.tau)
            phi = rng.uniform(-0.45, 1.15)
            d = Vector((math.cos(theta) * math.cos(phi), math.sin(theta) * math.cos(phi), math.sin(phi)))
            if lod == 2 and k == 1:
                d = Vector((-d.x, -d.y, d.z * 0.5)).normalized()
            pos = c + d * r * rng.uniform(0.30, 0.92)
            # 收拢到树冠椭球内，避免孤立飘出的叶片
            rel = pos - cc
            q = Vector((rel.x / cr.x, rel.y / cr.y, rel.z / cr.z))
            ql = q.length
            if ql > 1.0:
                q = q * (1.0 / ql)
                pos = cc + Vector((q.x * cr.x, q.y * cr.y, q.z * cr.z))
            out = pos - cc
            out = Vector((out.x / max(cr.x, 0.1), out.y / max(cr.y, 0.1), out.z / max(cr.z, 0.1)))
            if out.length < 1e-4:
                out = Vector((0, 0, 1))
            out.normalize()
            nrm = out * 0.78 + d * 0.42 + Vector((0, 0, 0.22))
            if nrm.length < 1e-4:
                nrm = Vector((0, 0, 1))
            nrm.normalize()
            up = Vector((rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55), 1.0)) + out * 0.28
            if up.length < 1e-4:
                up = Vector((0, 0, 1))
            up.normalize()
            sz = base_size * scale * rng.uniform(0.84, 1.18)
            w = sz * rng.uniform(0.86, 1.06)
            h = sz
            uv = ATLAS_CELLS[rng.randrange(4)]
            w_lo = 0.52 + 0.48 * clamp((pos.z - z_lo) / z_span)
            w_hi = clamp(w_lo + 0.16)
            phase = rng.random()
            c_bl = wind_col(w_lo, True, phase)
            c_br = wind_col(w_lo * 0.96, True, phase)
            c_tl = wind_col(w_hi, True, phase)
            c_tr = wind_col(w_hi * 0.97, True, phase)
            if bent:
                c_ml = wind_col((w_lo + w_hi) * 0.5, True, phase)
                c_mr = wind_col((w_lo + w_hi) * 0.48, True, phase)
                cols = [c_bl, c_br, c_ml, c_mr, c_tl, c_tr]
            else:
                cols = [c_bl, c_br, c_tl, c_tr]
            mb.add_card(pos, nrm, up, w, h, uv, mat=mat, colors=cols,
                        bend=(0.10 * sz if bent else 0.0))


def add_fir_foliage(mb, spec, skeleton, lod, rng, tree_h, mat=0):
    n_cards, scale, bent = spec["cards"]["lod"][lod]
    base_size = spec["cards"]["base_size"]
    branches = skeleton["branches"]
    if lod == 2:
        keep_tiers = {0, 2, 4, 6, 8, 10}
        branches = [b for b in branches if b["tier"] in keep_tiers]

    def emit(pos, nrm, up, w, h, bend_amt):
        # 叶片不穿到地面以下（最低层枝叶贴近地面时抬高）
        if pos.z < 0.25 + h * 0.35:
            pos = Vector((pos.x, pos.y, 0.25 + h * 0.35))
        uv = ATLAS_CELLS[rng.randrange(4)]
        w_lo = 0.50 + 0.45 * clamp(pos.z / tree_h)
        w_hi = clamp(w_lo + 0.16)
        phase = rng.random()
        c_bl = wind_col(w_lo, True, phase)
        c_br = wind_col(w_lo * 0.96, True, phase)
        c_tl = wind_col(w_hi, True, phase)
        c_tr = wind_col(w_hi * 0.97, True, phase)
        if bend_amt > 0:
            c_ml = wind_col((w_lo + w_hi) * 0.5, True, phase)
            c_mr = wind_col((w_lo + w_hi) * 0.48, True, phase)
            cols = [c_bl, c_br, c_ml, c_mr, c_tl, c_tr]
        else:
            cols = [c_bl, c_br, c_tl, c_tr]
        mb.add_card(pos, nrm, up, w, h, uv, mat=mat, colors=cols, bend=bend_amt)

    # 枝上叶：竖直侧挂卡片（沿枝向展开，从侧面可见）+ LOD0 水平覆盖卡片
    for bi, b in enumerate(branches):
        if lod == 1 and bi % 2 == 1 and b["tier"] > 1:
            continue
        pts, rad = b["pts"], b["rad"]
        if lod == 2:
            pts, rad = subsample(pts, rad, 1)
        t_tier = b["t"]
        tier_scale = 0.72 + 0.64 * (1.0 - t_tier)
        for ci in range(n_cards):
            t = 0.72 if n_cards == 1 else (0.22 + 0.76 * ci / (n_cards - 1))
            pos, _, tangent = polyline_point_at(pts, rad, t)
            out = Vector((pos.x, pos.y, 0.0))
            out = out.normalized() if out.length > 1e-4 else Vector((1, 0, 0))
            side = Vector((-out.y, out.x, 0.0))
            sgn = 1.0 if (ci % 2 == 0) else -1.0
            nrm = (side * sgn * 0.92 + Vector((0, 0, 0.38))
                   + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0.0))).normalized()
            up = (tangent + Vector((0, 0, -0.05))
                  + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0.0))).normalized()
            size = base_size * scale * tier_scale * rng.uniform(0.88, 1.14)
            emit(pos + Vector((0, 0, 0.02)), nrm, up, size * 1.0, size * 1.15,
                 (0.08 * size if bent else 0.0))
        if lod == 0:
            pos, _, tangent = polyline_point_at(pts, rad, 0.55)
            out = Vector((pos.x, pos.y, 0.0))
            out = out.normalized() if out.length > 1e-4 else Vector((1, 0, 0))
            size = base_size * scale * tier_scale * 1.02
            nrm = (Vector((0, 0, 1)) + out * 0.35).normalized()
            emit(pos + Vector((0, 0, 0.05)), nrm, tangent, size * 1.02, size * 1.08, 0.10 * size)

    # 内侧裙摆：每层围绕树干补竖直卡片，遮住树干空隙
    n_inner = 5 if lod == 0 else (3 if lod == 1 else 0)
    for ci, cl in enumerate(skeleton["clusters"]):
        if lod == 2 and ci % 2 == 1:
            continue
        r = cl["r"]
        z = cl["pos"].z
        for k in range(n_inner):
            a = k * math.tau / max(1, n_inner) + ci * 0.7 + rng.uniform(-0.3, 0.3)
            out = Vector((math.cos(a), math.sin(a), 0.0))
            pos = Vector((out.x * r * 0.72, out.y * r * 0.72, z + 0.05))
            size = base_size * scale * (0.72 + 0.50 * clamp(1.0 - z / tree_h)) * rng.uniform(0.85, 1.10)
            nrm = (out + Vector((0, 0, 0.35))).normalized()
            up = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1.0)).normalized()
            emit(pos, nrm, up, size * 0.95, size * 1.10, 0.0)

    # 树梢顶芽
    top = skeleton["trunk"]["pts"][-1]
    n_spire = 4 if lod == 0 else (3 if lod == 1 else 2)
    for k in range(n_spire):
        a = k * math.pi / n_spire + 0.3
        nrm = Vector((math.cos(a), math.sin(a), 0.0))
        size = base_size * scale * (0.90 if lod == 0 else 1.15)
        emit(top + Vector((0, 0, size * 0.42)), nrm, Vector((0, 0, 1)),
             size * 0.85, size * 1.25, 0.0)


# ---------------------------------------------------------------------------
# 各 LOD 网格生成
# ---------------------------------------------------------------------------
def build_lod_objects(spec, skeleton, lod, mats, collection, tree_h):
    kind = spec["kind"]
    rng = random.Random(spec["seed"] * 97 + lod * 13 + 5)
    wood = MeshBuilder()
    foliage = MeshBuilder()

    # ---- 树干 ----
    tr_pts, tr_rad = skeleton["trunk"]["pts"], skeleton["trunk"]["rad"]
    if lod == 0:
        s_pts, s_rad, sides = tr_pts, tr_rad, 10
    elif lod == 1:
        s_pts, s_rad = subsample(tr_pts, tr_rad, 6)
        sides = 7
    else:
        s_pts, s_rad = subsample(tr_pts, tr_rad, 4)
        sides = 5

    def wood_col_fn(i, j, p, length):
        w = 0.30 * clamp(p.z / max(tree_h, 1.0)) ** 1.5
        return wind_col(w, False, 0.0)

    wood.add_tube(s_pts, s_rad, sides=sides, mat=0, uv_u=2.0, uv_v=1.0 / 1.4,
                  cap_end=True, color_fn=wood_col_fn, smooth=True)

    # ---- 枝干 ----
    is_fir = (kind == "fir")
    for b in skeleton["branches"]:
        lvl = b.get("level", 2)
        if not is_fir:
            if lod == 2 and lvl > 1:
                continue
            if lod == 1 and lvl == 3:
                continue
        pts, rad = b["pts"], b["rad"]
        if lod == 0:
            if is_fir:
                sides, keep = 4, len(pts) - 1
            elif lvl == 1:
                sides, keep = 6, len(pts) - 1
            elif lvl == 2:
                sides, keep = 4, len(pts) - 1
            else:
                sides, keep = 3, len(pts) - 1
        elif lod == 1:
            if is_fir:
                sides, keep = 3, 2
            elif lvl == 1:
                sides, keep = 4, 4
            else:
                sides, keep = 3, 2
        else:
            sides, keep = 3, (1 if is_fir else 2)
        p2, r2 = subsample(pts, rad, keep)
        blen = max(0.01, sum((p2[i] - p2[i - 1]).length for i in range(1, len(p2))))

        def branch_col(i, j, p, length, _bl=blen, _lvl=lvl):
            w = 0.26 * clamp(p.z / max(tree_h, 1.0)) ** 1.4 + 0.12 * clamp(length / _bl)
            return wind_col(w, False, 0.0)

        wood.add_tube(p2, r2, sides=sides, mat=0, uv_u=1.0, uv_v=1.0 / 1.4,
                      cap_end=True, color_fn=branch_col, smooth=True)

    # ---- 叶片 ----
    if kind == "fir":
        add_fir_foliage(foliage, spec, skeleton, lod, rng, tree_h, mat=0)
    else:
        add_foliage_cards(foliage, spec, skeleton, lod, rng, tree_h, mat=0)

    objs = []
    wood_ob = wood.to_object("SM_Wood_LOD%d" % lod, [mats["bark"]], collection)
    objs.append(wood_ob)
    fol_ob = foliage.to_object("SM_Foliage_LOD%d" % lod, [mats["leaf"]], collection)
    objs.append(fol_ob)
    tris = {"wood": wood.tri_count(), "foliage": foliage.tri_count()}

    # ---- 果实（仅果树 LOD0 / LOD1） ----
    if "fruit" in spec and lod <= 1:
        fr = MeshBuilder()
        segs, rings = (8, 5) if lod == 0 else (5, 3)
        for fp in skeleton["fruit_points"]:
            add_sphere(fr, fp, spec["fruit"]["radius"], segs=segs, rings=rings, mat=0)
        fr_ob = fr.to_object("SM_Fruit_LOD%d" % lod, [mats["fruit"]], collection)
        objs.append(fr_ob)
        tris["fruit"] = fr.tri_count()
    return objs, tris


def build_collision(spec, collection, material):
    col_cfg = spec["collision"]
    mb = MeshBuilder()
    r = col_cfg["radius"]
    h = col_cfg["height"]
    sides = 8
    mb.add_tube([Vector((0, 0, 0)), Vector((0, 0, h))], [r * 0.94, r], sides=sides, mat=0,
                cap_start=True, cap_end=True, smooth=False)
    ob = mb.to_object("COL_Trunk", [material], collection)
    return ob


def build_attachments(spec, skeleton, collection):
    empties = []
    kind = spec["kind"]
    can = spec["canopy"] if kind != "fir" else None
    if kind == "fir":
        canopy_center = Vector((0, 0, spec["tiers"]["z_min"] + (spec["tiers"]["z_max"] - spec["tiers"]["z_min"]) * 0.42))
        canopy_r = spec["tiers"]["radius_bottom"] * 0.72
    else:
        canopy_center = Vector(can["center"])
        canopy_r = max(can["radii"][0], can["radii"][1]) * 0.95

    empties.append(core.add_empty("ATT_Chop", (0.0, 0.0, 1.2), collection,
                                  {"role": "chop", "interact_radius_m": 1.6, "stump_height_m": 0.35,
                                   "fall_dir": [0.0, -1.0, 0.0], "tool": "axe"}, size=0.25))
    empties.append(core.add_empty("ATT_Shake", tuple(canopy_center), collection,
                                  {"role": "shake", "radius_m": round(canopy_r, 3), "fruit_drop_m": 0.0}, size=0.3))
    empties.append(core.add_empty("ATT_CanopyCenter", tuple(canopy_center), collection,
                                  {"role": "occlusion", "radius_m": round(canopy_r, 3)}, size=0.3, kind='SPHERE'))
    if "fruit_points" in skeleton:
        for i, fp in enumerate(skeleton["fruit_points"]):
            empties.append(core.add_empty("ATT_Fruit_%02d" % (i + 1), tuple(fp), collection,
                                          {"role": "fruit_slot", "index": i + 1, "fruit_radius_m": spec["fruit"]["radius"],
                                           "grow_season": "summer", "ripe_season": "autumn"}, size=0.12))
    return empties, canopy_center, canopy_r


def make_fruit_points(spec, rng):
    can = spec["canopy"]
    cc = Vector(can["center"])
    cr = Vector(can["radii"])
    pts = []
    n = spec["fruit"]["count"]
    # 在树冠中下部外表面均匀分布（黄金角），保证从地面可见
    for i in range(n):
        frac = (i + 0.5) / n
        az = i * 2.39996 + rng.uniform(-0.25, 0.25)
        zf = lerp(-0.35, 0.62, frac)  # 相对树冠中心的归一化高度
        zf = clamp(zf, -0.75, 0.75)
        ring = math.sqrt(max(0.05, 1.0 - zf * zf))
        d = Vector((math.cos(az) * ring, math.sin(az) * ring, zf))
        p = cc + Vector((d.x * cr.x, d.y * cr.y, d.z * cr.z)) * rng.uniform(0.80, 0.92)
        # 果实略向下垂
        p.z -= rng.uniform(0.02, 0.10)
        pts.append(p)
    return pts


# ---------------------------------------------------------------------------
# 材质
# ---------------------------------------------------------------------------
def make_tree_materials(spec, folder):
    tex_dir = os.path.join(folder, "textures")
    mats = {}
    bark = core.make_textured_material(
        spec["bark_mat"], albedo=os.path.join(tex_dir, "bark_albedo.png"),
        normal=os.path.join(tex_dir, "bark_normal.png"),
        rough=os.path.join(tex_dir, "bark_rough.png"),
        roughness=0.88, normal_strength=1.0, use_rough_tex=True)
    mats["bark"] = bark
    base_atlas = os.path.join(tex_dir, spec["atlas"])
    mats["leaf"] = core.make_leaf_material(spec["leaf_mat"], base_atlas)
    if "fruit" in spec:
        mats["fruit"] = core.make_pbr_material("M_%s_Fruit" % spec["slug"].capitalize(),
                                               base_color=(0.94, 0.28, 0.16), roughness=0.34, coat=0.30)
    # 季节材质（只用于 .blend 与季节预览）
    seasons = {}
    for sname, scfg in spec["seasons"].items():
        mname = "M_%s_Leaf_%s" % (spec["slug"].capitalize(), sname.capitalize())
        seasons[sname] = core.make_season_material(
            mname, os.path.join(tex_dir, scfg["atlas"]), hue=scfg["hue"], sat=scfg["sat"], val=scfg["val"],
            mix_color=scfg["mix"], mix_fac=scfg["mix_fac"])
    mats["seasons"] = seasons
    mats["collision"] = core.make_pbr_material("M_CollisionProxy", base_color=(0.2, 0.8, 0.35), roughness=0.9)
    return mats


# ---------------------------------------------------------------------------
# README 生成
# ---------------------------------------------------------------------------
def write_tree_readme(folder, meta):
    spec = SPECS[meta["asset"]]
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
    lines.append("| 类别 | 01_树木 / %s |" % spec["size_class"])
    lines.append("| 尺寸（X×Y×Z，米） | %.2f × %.2f × %.2f |" % tuple(meta["dimensions_m"]))
    lines.append("| 树高 | %.2f m |" % meta["height_m"])
    lines.append("| 树冠半径 | %.2f m |" % meta["canopy_radius_m"])
    lines.append("| 碰撞体 | `COL_Trunk` 圆柱 r=%.2f m，h=%.2f m |" % (meta["collision"]["radius_m"], meta["collision"]["height_m"]))
    lines.append("| 默认材质季节 | %s（%s） |" % (spec["base_season"], spec["seasons"][spec["base_season"]]["cn"]))
    lines.append("")
    lines.append("## LOD")
    lines.append("")
    lines.append("| LOD | GLB | 三角面 | 建议切换距离 | 构成 |")
    lines.append("|---|---|---|---|---|")
    lod_desc = {0: "树干+全部枝干+完整叶簇（弯卡片）+果实", 1: "简化枝干+大卡片叶簇", 2: "极简树干+大卡片远景剪影"}
    for l in meta["lods"]:
        lines.append("| LOD%d | `%s` | %d | %s | %s |" % (
            l["level"], l["glb"], l["tris"],
            ("0 m（默认）" if l["level"] == 0 else "≈%d m" % l["suggested_switch_m"]),
            lod_desc[l["level"]]))
    lines.append("")
    lines.append("每个 LOD GLB 都同时包含 `COL_Trunk` 碰撞代理与全部 `ATT_*` 挂点（空节点，带 glTF extras）；引擎按 LOD0 实例化一次碰撞体即可。")
    lines.append("")
    lines.append("## 交互挂点")
    lines.append("")
    lines.append("| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |")
    lines.append("|---|---|---|---|")
    role_desc = {
        "chop": "砍伐交互点：角色面向树干时触发；树倒后保留 `stump_height_m` 树桩",
        "shake": "摇晃交互点：触发落叶/落果粒子与果实掉落",
        "occlusion": "树冠中心与半径：用于相机遮挡淡化射线检测",
        "fruit_slot": "果实挂点：果实生长/成熟/采摘位置",
    }
    for a in meta["attachments"]:
        lines.append("| `%s` | %s | (%.2f, %.2f, %.2f) | %s |" % (
            a["name"], a["role"], a["position_m"][0], a["position_m"][1], a["position_m"][2],
            role_desc.get(a["role"], "")))
    lines.append("")
    lines.append("## 材质与贴图")
    lines.append("")
    lines.append("| 材质 | 用途 | 贴图（`textures/`） |")
    lines.append("|---|---|---|")
    lines.append("| `%s` | 树干与枝干 | `bark_albedo.png` / `bark_normal.png` / `bark_rough.png`（512² 可平铺） |" % spec["bark_mat"])
    lines.append("| `%s` | 树叶（默认季节） | `%s`（1024² RGBA 2×2 图集，alpha 裁切 MASK，双面） |" % (spec["leaf_mat"], spec["atlas"]))
    if "fruit" in spec:
        lines.append("| `M_%s_Fruit` | 果实 | 纯 PBR 色（无贴图） |" % spec["slug"].capitalize())
    lines.append("")
    lines.append("### 四季材质")
    lines.append("")
    lines.append("![seasons](seasons.png)")
    lines.append("")
    lines.append("| 季节 | 说明 | 图集 | 色相偏移 | 饱和度 | 明度 | 混色 |")
    lines.append("|---|---|---|---|---|---|---|")
    for sname in ("spring", "summer", "autumn", "winter"):
        s = spec["seasons"][sname]
        lines.append("| %s | %s | `%s` | %.3f | %.2f | %.2f | %s |" % (
            sname, s["cn"], s["atlas"], s["hue"], s["sat"], s["val"],
            ("%s × %.2f" % (s["mix"], s["mix_fac"])) if s["mix"] else "—"))
    lines.append("")
    lines.append("`.blend` 内保留了 `M_%s_Leaf_<Season>` 季节材质变体（直接替换叶片材质槽即可）；GLB 内导出的是默认季节材质 `%s`。" % (spec["slug"].capitalize(), spec["leaf_mat"]))
    lines.append("")
    lines.append("## 风动顶点色（`Col`）")
    lines.append("")
    lines.append("- `R` = 风动权重 0–1（根部 0 → 树干顶部约 0.30 → 树冠外缘约 1.0）")
    lines.append("- `G` = 树叶遮罩（叶片 1，木质 0）")
    lines.append("- `B` = 每张叶片卡片的随机相位 0–1（错开摆动）")
    lines.append("- 导出为 glTF `COLOR_0`，着色器可按 `R * sin(TIME * speed + B * TAU)` 做风摆。")
    lines.append("")
    lines.append("## LOD 对比")
    lines.append("")
    lines.append("![lod](lod_sheet.png)")
    lines.append("")
    lines.append("## 文件")
    lines.append("")
    lines.append("```text")
    lines.append("%s/" % spec["folder"])
    lines.append("  %s.blend              源工程（集合 ASSET / COL / ATT / STUDIO）" % spec["slug"])
    lines.append("  %s_lod0.glb / _lod1.glb / _lod2.glb" % spec["slug"])
    lines.append("  textures/             贴图源文件")
    lines.append("  renders/              原始渲染（raw_preview / raw_season_* / raw_lod_*）")
    lines.append("  preview.png           主预览（带标题）")
    lines.append("  seasons.png           四季材质对比")
    lines.append("  lod_sheet.png         LOD0-2 对比")
    lines.append("  meta.json             机读元数据")
    lines.append("```")
    lines.append("")
    lines.append("## 重建")
    lines.append("")
    lines.append("```powershell")
    lines.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_trees.py" -- --only=%s' % spec["slug"])
    lines.append("```")
    lines.append("")
    path = os.path.join(folder, "README.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote", path)


# ---------------------------------------------------------------------------
# 单棵树构建
# ---------------------------------------------------------------------------
def build_tree(slug, draft=False, do_render=True, do_glb=True):
    spec = SPECS[slug]
    folder = os.path.join(TREE_ROOT, spec["folder"])
    renders = os.path.join(folder, "renders")
    os.makedirs(renders, exist_ok=True)
    t0 = time.time()
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_col = core.get_collection("COL")
    col_att = core.get_collection("ATT")

    mats = make_tree_materials(spec, folder)

    rng = random.Random(spec["seed"])
    if spec["kind"] == "fir":
        skeleton = gen_fir_skeleton(spec, rng)
        tree_h = spec["trunk"]["height"]
    else:
        skeleton = gen_broadleaf_skeleton(spec, rng)
        tree_h = spec["canopy"]["center"][2] + spec["canopy"]["radii"][2]
    if "fruit" in spec:
        skeleton["fruit_points"] = make_fruit_points(spec, random.Random(spec["fruit"]["seed"]))

    lod_objs = {}
    lod_tris = {}
    for lod in (0, 1, 2):
        objs, tris = build_lod_objects(spec, skeleton, lod, mats, col_asset, tree_h)
        lod_objs[lod] = objs
        lod_tris[lod] = tris

    col_ob = build_collision(spec, col_col, mats["collision"])
    att_empties, canopy_center, canopy_r = build_attachments(spec, skeleton, col_att)

    # 默认隐藏 LOD1/LOD2/COL（保留在 .blend 里）
    for lod in (1, 2):
        for ob in lod_objs[lod]:
            ob.hide_render = True
            ob.hide_viewport = True
    col_ob.hide_render = True
    col_ob.hide_viewport = True

    lo, hi = core.object_bounds(lod_objs[0])
    bbox_min = (lo.x, lo.y, lo.z)
    bbox_max = (hi.x, hi.y, hi.z)

    # 棚拍（先 1024 默认；实际渲染时按需覆盖分辨率）
    cam = core.build_studio(scene, bbox_min, bbox_max, style="nature", draft=draft,
                            res=(640 if draft else 1024), samples=(24 if draft else 48),
                            az_deg=-30.0, el_deg=9.0, lens=50.0, fill=0.84,
                            cam_target=(0.0, 0.0, (hi.z + lo.z) * 0.5), look=STYLIZED_LOOK)

    blend_path = os.path.join(folder, spec["slug"] + ".blend")
    core.save_blend(blend_path)

    # ---- GLB 导出 ----
    clip_mats = [spec["leaf_mat"]]
    lod_entries = []
    lod_switch = [0, 45, 120]
    for lod in (0, 1, 2):
        tris_total = sum(lod_tris[lod].values())
        entry = {
            "level": lod,
            "glb": "%s_lod%d.glb" % (spec["slug"], lod),
            "tris": tris_total,
            "breakdown": lod_tris[lod],
            "suggested_switch_m": lod_switch[lod],
        }
        if do_glb:
            glb_path = os.path.join(folder, entry["glb"])
            objs = list(lod_objs[lod]) + [col_ob] + att_empties
            core.export_glb(glb_path, objs, clip_materials=clip_mats)
        lod_entries.append(entry)

    # ---- 渲染 ----
    raw_preview = os.path.join(renders, "raw_preview.png")
    raw_seasons = {s: "renders/raw_season_%s.png" % s for s in ("spring", "summer", "autumn", "winter")}
    raw_lods = {lod: "renders/raw_lod_%d.png" % lod for lod in (0, 1, 2)}
    if do_render:
        # 主预览（LOD0）
        core.render_to(scene, raw_preview, res=(640 if draft else 1024), samples=(24 if draft else 48))
        # 季节预览
        fol_ob = lod_objs[0][1]
        base_leaf = mats["leaf"]
        fruit_obs = [ob for ob in lod_objs[0] if ob.name.startswith("SM_Fruit")]
        for sname in ("spring", "summer", "autumn", "winter"):
            fol_ob.material_slots[0].material = mats["seasons"][sname]
            hide_fruit = ("fruit" in spec and sname == "winter")
            for fo in fruit_obs:
                fo.hide_render = hide_fruit
            rp = os.path.join(renders, "raw_season_%s.png" % sname)
            core.render_to(scene, rp, res=(384 if draft else 512), samples=(12 if draft else 20))
        fol_ob.material_slots[0].material = base_leaf
        for fo in fruit_obs:
            fo.hide_render = False
        # LOD 对比
        for lod in (0, 1, 2):
            for l2, objs in lod_objs.items():
                for ob in objs:
                    ob.hide_render = (l2 != lod)
            rp = os.path.join(renders, "raw_lod_%d.png" % lod)
            core.render_to(scene, rp, res=(320 if draft else 448), samples=(8 if draft else 12))
        for l2, objs in lod_objs.items():
            for ob in objs:
                ob.hide_render = (l2 != 0)

    # ---- meta ----
    leaf_tex = {
        "albedo": "textures/%s" % spec["atlas"],
        "bark_albedo": "textures/bark_albedo.png",
        "bark_normal": "textures/bark_normal.png",
        "bark_rough": "textures/bark_rough.png",
    }
    material_entries = [
        {
            "name": spec["bark_mat"], "role": "trunk_branches",
            "textures": {"albedo": "textures/bark_albedo.png", "normal": "textures/bark_normal.png",
                         "roughness": "textures/bark_rough.png"},
            "pbr": {"roughness_from_texture": True, "metallic": 0.0, "tile_m": 1.4},
        },
        {
            "name": spec["leaf_mat"], "role": "foliage",
            "textures": {"albedo": "textures/%s" % spec["atlas"]},
            "pbr": {"alpha_mode": "MASK", "alpha_cutoff": 0.5, "double_sided": True, "roughness": 0.58, "metallic": 0.0},
        },
    ]
    if "fruit" in spec:
        material_entries.append({
            "name": "M_%s_Fruit" % spec["slug"].capitalize(), "role": "fruit",
            "textures": {}, "pbr": {"base_color": [0.94, 0.28, 0.16], "roughness": 0.34, "metallic": 0.0, "coat": 0.30},
        })
    seasons_meta = {}
    for sname in ("spring", "summer", "autumn", "winter"):
        s = spec["seasons"][sname]
        seasons_meta[sname] = {
            "label_cn": s["cn"],
            "material_in_blend": "M_%s_Leaf_%s" % (spec["slug"].capitalize(), sname.capitalize()),
            "atlas": "textures/%s" % s["atlas"],
            "hue_shift": s["hue"], "saturation": s["sat"], "value": s["val"],
            "mix_color": s["mix"], "mix_factor": s["mix_fac"],
            "fruit_visible": not ("fruit" in spec and sname == "winter"),
        }
    def jsonable(v):
        if isinstance(v, (list, tuple)):
            return [jsonable(x) for x in v]
        try:
            if hasattr(v, "__iter__") and not isinstance(v, (str, bytes, dict)):
                return [jsonable(x) for x in v]
        except Exception:
            pass
        if isinstance(v, (int, float, str, bool)) or v is None:
            return v
        try:
            return float(v)
        except Exception:
            return str(v)

    attachments_meta = []
    for e in att_empties:
        props = {k: jsonable(e[k]) for k in e.keys()}
        attachments_meta.append({
            "name": e.name,
            "role": props.get("role", ""),
            "position_m": [round(e.location.x, 3), round(e.location.y, 3), round(e.location.z, 3)],
            "extras": props,
        })
    meta = {
        "asset": spec["slug"],
        "name_cn": spec["name_cn"],
        "name_en": spec["name_en"],
        "category": "01_树木",
        "kind": "tree",
        "size_class": spec["size_class"],
        "version": "1.1",
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "coordinate_system": "blender_z_up_meters",
        "gltf_axis_note": "导出 glTF 为 Y 轴向上：(x, y, z)_blender -> (x, z, -y)_gltf",
        "blend": spec["slug"] + ".blend",
        "dimensions_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
        "height_m": round(hi.z, 2),
        "canopy_radius_m": round(canopy_r, 2),
        "canopy_center_m": [round(canopy_center.x, 2), round(canopy_center.y, 2), round(canopy_center.z, 2)],
        "trunk_radius_m": spec["collision"]["radius"],
        "base_season": spec["base_season"],
        "lods": lod_entries,
        "collision": {
            "node": "COL_Trunk",
            "shape": "cylinder",
            "radius_m": spec["collision"]["radius"],
            "height_m": spec["collision"]["height"],
            "offset_m": [0.0, 0.0, 0.0],
            "capsule_note": "引擎可把 COL_Trunk 转为半径 radius_m、总高 height_m 的胶囊体；树冠不参与行走碰撞",
        },
        "attachments": attachments_meta,
        "materials": material_entries,
        "textures": leaf_tex,
        "seasons": seasons_meta,
        "wind": {
            "vertex_color": "Col",
            "gltf_attribute": "COLOR_0",
            "channels": {"r": "wind_weight 0..1", "g": "foliage_mask 0/1", "b": "phase 0..1", "a": "1.0"},
            "suggested": "offset = sway_dir * (R^2) * amp * sin(TIME * speed + B * TAU); 树干仅做极轻微摆动",
        },
        "interaction": {
            "chop": {"anchor": "ATT_Chop", "stump_height_m": 0.35, "interact_radius_m": 1.6, "tool": "axe", "fall_dir": [0.0, -1.0, 0.0]} if spec["interaction"]["chop"] else None,
            "shake": {"anchor": "ATT_Shake", "radius_m": round(canopy_r, 2), "drops": ["leaf"] + (["fruit"] if spec["interaction"]["harvest"] else [])},
            "harvest": {"enabled": spec["interaction"]["harvest"], "slots": [a["name"] for a in attachments_meta if a["role"] == "fruit_slot"],
                        "fruit_object_lods": [0, 1]} if spec["interaction"]["harvest"] else {"enabled": False},
        },
        "renders": {
            "preview": "preview.png",
            "raw_preview": "renders/raw_preview.png",
            "seasons": "seasons.png",
            "raw_seasons": raw_seasons,
            "lod_sheet": "lod_sheet.png",
            "raw_lods": {str(k): v for k, v in raw_lods.items()},
        },
        "rebuild": "blender -b --factory-startup --python blender/场景素材/_共享/scripts/build_trees.py -- --only=%s" % spec["slug"],
    }
    core.write_meta(folder, meta)
    write_tree_readme(folder, meta)
    print("TREE DONE", slug, "tris:", {k: sum(v.values()) for k, v in lod_tris.items()},
          "height %.2f" % (hi.z - lo.z), "%.1fs" % (time.time() - t0))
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
    if only is None:
        if "--all" in argv:
            targets = list(SPECS.keys())
        else:
            targets = ["oak"]
    else:
        targets = only
    for slug in targets:
        if slug not in SPECS:
            print("unknown tree:", slug)
            continue
        print("=" * 70)
        print("BUILD TREE", slug, "draft" if draft else "final")
        build_tree(slug, draft=draft, do_render=not no_render, do_glb=not no_glb)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
