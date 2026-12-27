#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_buildings — 构建 04_住宅建筑 模块化模型库（15 个标准模块 + 3 套组合住宅）。

运行（Blender 5.3 后台）：
    blender -b --factory-startup --python build_buildings.py -- --only=modules
    blender -b --factory-startup --python build_buildings.py -- --only=house_small
    blender -b --factory-startup --python build_buildings.py -- --all [--draft] [--no-render] [--no-glb]

输出：
  04_住宅建筑/_模块/<module>.blend / <module>.glb / modules_meta.json / README.md / 00_模块总览.png
  04_住宅建筑/<编号_中文名>/house_<slug>.blend / _lod0.glb.._lod2.glb / renders/ / meta.json / README.md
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
from mathutils import Vector, Matrix
from sa_geo import MeshBuilder, clamp, lerp
import sa_core as core

BUILD_ROOT = os.path.join(core.SCENE_ROOT, "04_住宅建筑")
MODULE_DIR = os.path.join(BUILD_ROOT, "_模块")
TEX_DIR = os.path.join(BUILD_ROOT, "_共享", "textures")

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

# 模块化网格常量
WALL_W = 2.0
WALL_H = 3.0
WALL_T = 0.24
FOUND_H = 0.45
WALL_FACE_OFFSET = WALL_T * 0.5  # 墙中线到外墙面的距离

MAT_ORDER = ["plaster", "stone", "wood", "wood_dark", "roof", "brick", "door", "glass",
             "brass", "trim", "sign", "soil", "leaf", "flower_red", "flower_yel", "flower_white"]


# ===========================================================================
# 材质
# ===========================================================================
def make_building_materials():
    m = {}
    m["plaster"] = core.make_textured_material(
        "M_Plaster", albedo=os.path.join(TEX_DIR, "plaster_albedo.png"),
        normal=os.path.join(TEX_DIR, "plaster_normal.png"), rough=os.path.join(TEX_DIR, "plaster_rough.png"),
        roughness=0.86, normal_strength=1.0)
    m["stone"] = core.make_textured_material(
        "M_Stone", albedo=os.path.join(TEX_DIR, "stone_albedo.png"),
        normal=os.path.join(TEX_DIR, "stone_normal.png"), rough=os.path.join(TEX_DIR, "stone_rough.png"),
        roughness=0.90, normal_strength=1.0)
    m["wood"] = core.make_textured_material(
        "M_Wood", albedo=os.path.join(TEX_DIR, "wood_albedo.png"),
        normal=os.path.join(TEX_DIR, "wood_normal.png"), rough=os.path.join(TEX_DIR, "wood_rough.png"),
        roughness=0.78, normal_strength=1.0)
    m["wood_dark"] = core.make_textured_material(
        "M_WoodDark", albedo=os.path.join(TEX_DIR, "wood_dark_albedo.png"),
        normal=os.path.join(TEX_DIR, "wood_dark_normal.png"), rough=os.path.join(TEX_DIR, "wood_dark_rough.png"),
        roughness=0.74, normal_strength=1.0)
    m["roof"] = core.make_textured_material(
        "M_RoofTile", albedo=os.path.join(TEX_DIR, "roof_tile_albedo.png"),
        normal=os.path.join(TEX_DIR, "roof_tile_normal.png"), rough=os.path.join(TEX_DIR, "roof_tile_rough.png"),
        roughness=0.82, normal_strength=1.0)
    m["brick"] = core.make_textured_material(
        "M_Brick", albedo=os.path.join(TEX_DIR, "brick_albedo.png"),
        normal=os.path.join(TEX_DIR, "brick_normal.png"), rough=os.path.join(TEX_DIR, "brick_rough.png"),
        roughness=0.90, normal_strength=1.0)
    m["door"] = core.make_pbr_material("M_DoorPaint", base_color=(0.10, 0.40, 0.43), roughness=0.40, coat=0.15)
    m["glass"] = core.make_pbr_material("M_Glass", base_color=(0.55, 0.80, 0.95), roughness=0.08, metallic=0.10, coat=0.6)
    m["brass"] = core.make_pbr_material("M_Brass", base_color=(0.95, 0.74, 0.28), roughness=0.28, metallic=0.85)
    m["trim"] = core.make_pbr_material("M_Trim", base_color=(0.96, 0.92, 0.82), roughness=0.55)
    m["sign"] = core.make_pbr_material("M_SignPaint", base_color=(0.88, 0.24, 0.18), roughness=0.45)
    m["soil"] = core.make_pbr_material("M_Soil", base_color=(0.28, 0.19, 0.12), roughness=0.95)
    m["leaf"] = core.make_pbr_material("M_LeafGreen", base_color=(0.24, 0.50, 0.20), roughness=0.62)
    m["flower_red"] = core.make_pbr_material("M_FlowerRed", base_color=(0.92, 0.22, 0.20), roughness=0.55)
    m["flower_yel"] = core.make_pbr_material("M_FlowerYellow", base_color=(0.98, 0.80, 0.18), roughness=0.55)
    m["flower_white"] = core.make_pbr_material("M_FlowerWhite", base_color=(0.98, 0.96, 0.92), roughness=0.55)
    return m


def make_collision_material():
    return core.make_pbr_material("M_CollisionProxy", base_color=(0.2, 0.8, 0.35), roughness=0.9)


# ===========================================================================
# 几何辅助
# ===========================================================================
def quad_facing(mb, pts, normal, uv, mat, smooth=False):
    p = [Vector(q) for q in pts]
    n = (p[1] - p[0]).cross(p[2] - p[0])
    if n.dot(Vector(normal)) < 0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uv = [uv[0], uv[3], uv[2], uv[1]]
    mb.quad(pts[0], pts[1], pts[2], pts[3], uv, mat, smooth)


def tri_facing(mb, pts, normal, uv, mat, smooth=False):
    p = [Vector(q) for q in pts]
    n = (p[1] - p[0]).cross(p[2] - p[0])
    if n.dot(Vector(normal)) < 0:
        pts = [pts[0], pts[2], pts[1]]
        uv = [uv[0], uv[2], uv[1]]
    mb.tri(pts[0], pts[1], pts[2], uv, mat, smooth)


def add_beam(mb, p0, p1, w, h, mat, tile=1.0, up=(0, 0, 1)):
    """沿 p0→p1 的矩形截面梁。d=+X 时 w 沿 Y、h 沿 Z；d=+Z 时 w 沿 X、h 沿 Y。"""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-7:
        return
    d.normalize()
    upv = Vector(up)
    side = d.cross(upv)
    if side.length < 1e-4:
        upv = Vector((0, 1, 0))
        side = d.cross(upv)
    side.normalize()
    up2 = side.cross(d).normalized()
    hw, hh = w * 0.5, h * 0.5

    def corner(p, s, u):
        return p + side * (s * hw) + up2 * (u * hh)

    a = [corner(p0, -1, -1), corner(p0, 1, -1), corner(p0, 1, 1), corner(p0, -1, 1)]
    b = [corner(p1, -1, -1), corner(p1, 1, -1), corner(p1, 1, 1), corner(p1, -1, 1)]
    axis_mid = (p0 + p1) * 0.5
    perim = 2.0 * (w + h)
    for i in range(4):
        j = (i + 1) % 4
        fc = (Vector(a[i]) + Vector(a[j]) + Vector(b[i]) + Vector(b[j])) * 0.25
        out_n = fc - axis_mid
        out_n = out_n - d * out_n.dot(d)
        u0 = i * perim / 4.0 / tile
        u1 = (i + 1) * perim / 4.0 / tile
        v0, v1 = 0.0, L / tile
        quad_facing(mb, [a[i], a[j], b[j], b[i]], out_n,
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat)
    cap_uv = [(0, 0), (w / tile, 0), (w / tile, h / tile), (0, h / tile)]
    quad_facing(mb, [a[0], a[1], a[2], a[3]], -d, cap_uv, mat)
    quad_facing(mb, [b[0], b[1], b[2], b[3]], d, cap_uv, mat)


def add_prism_yz(mb, poly, x0, x1, mat, tile=2.0):
    """把 (y,z) 平面内的凸多边形沿 X 挤出为棱柱（x0..x1）。"""
    n = len(poly)
    area2 = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    ccw = area2 > 0
    for x, nx in ((x1, 1.0), (x0, -1.0)):
        for i in range(1, n - 1):
            pts = [(x, poly[0][0], poly[0][1]), (x, poly[i][0], poly[i][1]), (x, poly[i + 1][0], poly[i + 1][1])]
            uvs = [(poly[0][0] / tile, poly[0][1] / tile), (poly[i][0] / tile, poly[i][1] / tile),
                   (poly[i + 1][0] / tile, poly[i + 1][1] / tile)]
            tri_facing(mb, pts, (nx, 0, 0), uvs, mat)
    for i in range(n):
        y0, z0 = poly[i]
        y1, z1 = poly[(i + 1) % n]
        dy, dz = y1 - y0, z1 - z0
        ln = math.hypot(dy, dz)
        if ln < 1e-7:
            continue
        ny, nz = ((dz, -dy) if ccw else (-dz, dy))
        ny /= ln
        nz /= ln
        pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        u0 = (y0 + z0) / tile
        u1 = (y1 + z1) / tile
        uvs = [(0, u0), ((x1 - x0) / tile, u0), ((x1 - x0) / tile, u1), (0, u1)]
        quad_facing(mb, pts, (0, ny, nz), uvs, mat)


def add_sphere(mb, center, radius, segs=8, rings=5, mat=0):
    c = Vector(center)
    rows = []
    for r in range(1, rings):
        lat = -math.pi * 0.5 + math.pi * r / rings
        rr = math.cos(lat) * radius
        zz = math.sin(lat) * radius
        row = []
        for s in range(segs):
            a = math.tau * s / segs
            row.append(mb.vert((c.x + math.cos(a) * rr, c.y + math.sin(a) * rr, c.z + zz)))
        rows.append(row)
    top = mb.vert((c.x, c.y, c.z + radius))
    bot = mb.vert((c.x, c.y, c.z - radius))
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


def add_cylinder_y(mb, center, radius, length, mat, sides=16):
    cx, cy, cz = center
    mb.add_tube([(cx, cy - length * 0.5, cz), (cx, cy + length * 0.5, cz)], [radius, radius],
                sides=sides, mat=mat, cap_start=True, cap_end=True, smooth=True)


class B:
    """模块构建上下文：MeshBuilder + 局部材质索引表。"""

    def __init__(self, names):
        self.mb = MeshBuilder()
        self.names = list(names)
        self.i = {n: k for k, n in enumerate(self.names)}


# ===========================================================================
# 标准模块构建函数：返回 (MeshBuilder, 材质名列表, 挂点列表, 规格字典)
# ===========================================================================
def mod_foundation(w, d, detail=0):
    b = B(["stone"])
    mb = b.mb
    mb.add_box((0, 0, FOUND_H * 0.5), (w + 0.5, d + 0.5, FOUND_H), mat=b.i["stone"], tile=1.5)
    if detail <= 1:
        mb.add_box((0, 0, 0.10), (w + 0.72, d + 0.72, 0.20), mat=b.i["stone"], tile=1.5)
        mb.add_box((0, 0, FOUND_H - 0.04), (w + 0.62, d + 0.62, 0.08), mat=b.i["stone"], tile=1.5)
    return b.mb, b.names, [], {"size_m": [round(w + 0.72, 2), round(d + 0.72, 2), FOUND_H], "wall_centerline_m": [w, d]}


def mod_wall_plain(detail=0):
    b = B(["plaster", "wood_dark"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, 0, WALL_H * 0.5), (WALL_W, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
        return b.mb, b.names, [], {"size_m": [WALL_W, 0.30, WALL_H]}
    mb.add_box((0, 0, WALL_H * 0.5), (WALL_W, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
    add_beam(mb, (-1.0, 0, 0.10), (1.0, 0, 0.10), 0.27, 0.20, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-1.0, 0, 2.90), (1.0, 0, 2.90), 0.27, 0.20, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-0.94, 0, 0.18), (-0.94, 0, 2.82), 0.14, 0.27, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (0.94, 0, 0.18), (0.94, 0, 2.82), 0.14, 0.27, b.i["wood_dark"], tile=1.0)
    if detail == 0:
        add_beam(mb, (-0.88, 0, 1.50), (0.88, 0, 1.50), 0.27, 0.12, b.i["wood_dark"], tile=1.0)
    return b.mb, b.names, [], {"size_m": [WALL_W, 0.30, WALL_H]}


def mod_wall_window(detail=0):
    b = B(["plaster", "wood_dark", "trim"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, 0, WALL_H * 0.5), (WALL_W, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
        return b.mb, b.names, [], {"size_m": [WALL_W, 0.30, WALL_H], "opening_m": [1.10, 1.30], "opening_bottom_m": 0.95}
    ox, oz0, oz1 = 0.55, 0.95, 2.25
    mb.add_box((-(1.0 + ox) * 0.5, 0, WALL_H * 0.5), (1.0 - ox, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
    mb.add_box(((1.0 + ox) * 0.5, 0, WALL_H * 0.5), (1.0 - ox, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
    mb.add_box((0, 0, oz0 * 0.5), (ox * 2.0, WALL_T, oz0), mat=b.i["plaster"], tile=2.0)
    mb.add_box((0, 0, (oz1 + WALL_H) * 0.5), (ox * 2.0, WALL_T, WALL_H - oz1), mat=b.i["plaster"], tile=2.0)
    fd = WALL_T + 0.06
    add_beam(mb, (-ox, 0, oz0 + 0.045), (-ox, 0, oz1 - 0.045), 0.09, fd, b.i["trim"], tile=1.0)
    add_beam(mb, (ox, 0, oz0 + 0.045), (ox, 0, oz1 - 0.045), 0.09, fd, b.i["trim"], tile=1.0)
    add_beam(mb, (-ox + 0.045, 0, oz1 - 0.045), (ox - 0.045, 0, oz1 - 0.045), fd, 0.09, b.i["trim"], tile=1.0)
    add_beam(mb, (-ox + 0.045, 0, oz0 + 0.045), (ox - 0.045, 0, oz0 + 0.045), fd, 0.09, b.i["trim"], tile=1.0)
    add_beam(mb, (-1.0, 0, 0.10), (1.0, 0, 0.10), 0.27, 0.20, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-1.0, 0, 2.90), (1.0, 0, 2.90), 0.27, 0.20, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-0.94, 0, 0.18), (-0.94, 0, 2.82), 0.14, 0.27, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (0.94, 0, 0.18), (0.94, 0, 2.82), 0.14, 0.27, b.i["wood_dark"], tile=1.0)
    return b.mb, b.names, [], {"size_m": [WALL_W, 0.30, WALL_H], "opening_m": [1.10, 1.30], "opening_bottom_m": 0.95}


def mod_wall_door(detail=0):
    b = B(["plaster", "wood_dark", "trim"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, 0, WALL_H * 0.5), (WALL_W, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
        return b.mb, b.names, [], {"size_m": [WALL_W, 0.30, WALL_H], "opening_m": [1.10, 2.20], "opening_bottom_m": 0.0}
    ox, oz1 = 0.55, 2.20
    mb.add_box((-(1.0 + ox) * 0.5, 0, WALL_H * 0.5), (1.0 - ox, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
    mb.add_box(((1.0 + ox) * 0.5, 0, WALL_H * 0.5), (1.0 - ox, WALL_T, WALL_H), mat=b.i["plaster"], tile=2.0)
    mb.add_box((0, 0, (oz1 + WALL_H) * 0.5), (ox * 2.0, WALL_T, WALL_H - oz1), mat=b.i["plaster"], tile=2.0)
    fd = WALL_T + 0.06
    add_beam(mb, (-ox, 0, 0.02), (-ox, 0, oz1), 0.09, fd, b.i["trim"], tile=1.0)
    add_beam(mb, (ox, 0, 0.02), (ox, 0, oz1), 0.09, fd, b.i["trim"], tile=1.0)
    add_beam(mb, (-ox + 0.045, 0, oz1 - 0.045), (ox - 0.045, 0, oz1 - 0.045), fd, 0.09, b.i["trim"], tile=1.0)
    add_beam(mb, (-1.0, 0, 2.90), (1.0, 0, 2.90), 0.27, 0.20, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-0.94, 0, 0.05), (-0.94, 0, 2.82), 0.14, 0.27, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (0.94, 0, 0.05), (0.94, 0, 2.82), 0.14, 0.27, b.i["wood_dark"], tile=1.0)
    return b.mb, b.names, [], {"size_m": [WALL_W, 0.30, WALL_H], "opening_m": [1.10, 2.20], "opening_bottom_m": 0.0}


def mod_corner_post(detail=0):
    b = B(["wood_dark", "stone"])
    mb = b.mb
    mb.add_box((0, 0, 0.17), (0.42, 0.42, 0.34), mat=b.i["stone"], tile=1.2)
    mb.add_box((0, 0, 1.5), (0.30, 0.30, 3.0), mat=b.i["wood_dark"], tile=1.0)
    if detail == 0:
        mb.add_box((0, 0, 2.98), (0.36, 0.36, 0.06), mat=b.i["wood_dark"], tile=1.0)
    return b.mb, b.names, [], {"size_m": [0.42, 0.42, 3.0]}


def mod_roof_gable(w, d, detail=0):
    b = B(["roof", "wood_dark", "plaster"])
    mb = b.mb
    ov_y = 0.45
    ov_x = 0.35
    eave_y = d * 0.5 + ov_y
    z_eave = -0.12
    z_ridge = 1.85
    L = w + ov_x * 2.0
    for sgn in (-1.0, 1.0):
        add_beam(mb, (0.0, sgn * eave_y, z_eave), (0.0, 0.0, z_ridge), L, 0.16, b.i["roof"], tile=1.5)
    add_beam(mb, (-(w * 0.5 + ov_x + 0.05), 0, z_ridge + 0.10), ((w * 0.5 + ov_x + 0.05), 0, z_ridge + 0.10),
             0.34, 0.14, b.i["roof"], tile=1.5)
    if detail <= 1:
        for sx in (-1.0, 1.0):
            add_prism_yz(mb, [(-d * 0.5, 0.0), (d * 0.5, 0.0), (0.0, z_ridge - 0.02)],
                         sx * (w * 0.5) - 0.12, sx * (w * 0.5) + 0.12, b.i["plaster"], tile=2.0)
    if detail == 0:
        for sx in (-1.0, 1.0):
            xb = sx * (w * 0.5 + ov_x)
            for sy in (-1.0, 1.0):
                add_beam(mb, (xb, sy * (eave_y + 0.04), z_eave - 0.06), (xb, 0.0, z_ridge + 0.04),
                         0.08, 0.20, b.i["wood_dark"], tile=1.0)
        for sy in (-1.0, 1.0):
            add_beam(mb, (-(w * 0.5 + ov_x + 0.04), sy * (eave_y + 0.02), z_eave - 0.10),
                     ((w * 0.5 + ov_x + 0.04), sy * (eave_y + 0.02), z_eave - 0.10),
                     0.08, 0.16, b.i["wood_dark"], tile=1.0)
    return b.mb, b.names, [], {"size_m": [round(w + ov_x * 2.0, 2), round(d + ov_y * 2.0, 2), round(z_ridge + 0.20, 2)],
                               "ridge_axis": "X", "rise_m": z_ridge, "overhang_m": [ov_x, ov_y]}


def mod_door_front(detail=0):
    b = B(["door", "brass"])
    mb = b.mb
    w, h, t = 1.08, 2.18, 0.08
    mb.add_box((w * 0.5, 0, h * 0.5), (w, t, h), mat=b.i["door"], tile=1.2)
    if detail <= 1:
        for zc, ph in ((1.50, 0.86), (0.58, 0.68)):
            for sy in (-1.0, 1.0):
                mb.add_box((w * 0.5, sy * (t * 0.5 + 0.015), zc), (0.78, 0.03, ph), mat=b.i["door"], tile=1.2)
        for sy in (-1.0, 1.0):
            add_sphere(mb, (0.94, sy * (t * 0.5 + 0.05), 1.05), 0.055, segs=8, rings=5, mat=b.i["brass"])
            mb.add_box((0.94, sy * (t * 0.5 + 0.01), 1.05), (0.10, 0.02, 0.24), mat=b.i["brass"], tile=0.5)
    if detail == 0:
        for zc in (0.35, 1.85):
            mb.add_box((0.03, -(t * 0.5 + 0.012), zc), (0.07, 0.025, 0.16), mat=b.i["brass"], tile=0.5)
    atts = [
        ("ATT_Door_Hinge", (0.0, 0.0, 0.0), {"role": "door_hinge", "swing_axis": "Z", "hinge_side": "left", "open_angle_deg": 95.0}),
        ("ATT_Door_Handle", (0.94, -0.10, 1.05), {"role": "door_handle"}),
        ("ATT_Door_Interact", (0.54, -0.55, 1.10), {"role": "door_interact", "interact_radius_m": 1.6}),
    ]
    return b.mb, b.names, atts, {"size_m": [w, t, h], "origin": "铰链底端（左下角），绕 Z 轴旋转开门"}


def mod_window_2m(detail=0):
    b = B(["trim", "glass", "door"])
    mb = b.mb
    w, h = 1.10, 1.30
    if detail >= 2:
        mb.add_box((0, 0, h * 0.5), (w, 0.04, h), mat=b.i["glass"], tile=1.0)
        return b.mb, b.names, [], {"size_m": [w, 0.30, h]}
    fd = 0.30
    add_beam(mb, (-w * 0.5 + 0.045, 0, 0.045), (-w * 0.5 + 0.045, 0, h - 0.045), 0.09, fd, b.i["trim"], tile=1.0)
    add_beam(mb, (w * 0.5 - 0.045, 0, 0.045), (w * 0.5 - 0.045, 0, h - 0.045), 0.09, fd, b.i["trim"], tile=1.0)
    add_beam(mb, (-w * 0.5 + 0.09, 0, h - 0.045), (w * 0.5 - 0.09, 0, h - 0.045), fd, 0.09, b.i["trim"], tile=1.0)
    add_beam(mb, (-w * 0.5 + 0.09, 0, 0.045), (w * 0.5 - 0.09, 0, 0.045), fd, 0.09, b.i["trim"], tile=1.0)
    mb.add_box((0, 0, h * 0.5), (w - 0.18, 0.02, h - 0.18), mat=b.i["glass"], tile=1.0)
    if detail == 0:
        mb.add_box((0, -0.005, h * 0.5), (0.05, 0.05, h - 0.18), mat=b.i["trim"], tile=1.0)
        mb.add_box((0, -0.005, h * 0.56), (w - 0.18, 0.05, 0.05), mat=b.i["trim"], tile=1.0)
        mb.add_box((0, -0.04, -0.035), (w + 0.16, 0.38, 0.07), mat=b.i["trim"], tile=1.0)
        for sx in (-1.0, 1.0):
            mb.add_box((sx * (w * 0.5 + 0.20), -0.15, h * 0.5), (0.32, 0.05, h - 0.06), mat=b.i["door"], tile=1.0)
    atts = [("ATT_Window_Interact", (0.0, -0.35, h * 0.5), {"role": "window_interact", "open_type": "casement", "interact_radius_m": 1.4})]
    return b.mb, b.names, atts, {"size_m": [w, 0.30, h], "origin": "洞口底边中点"}


def mod_chimney(detail=0):
    b = B(["brick", "stone", "soil"])
    mb = b.mb
    mb.add_box((0, 0, 0.9), (0.62, 0.62, 1.8), mat=b.i["brick"], tile=1.0)
    mb.add_box((0, 0, 1.86), (0.80, 0.80, 0.12), mat=b.i["stone"], tile=1.0)
    mb.add_box((0, 0, 1.935), (0.44, 0.44, 0.05), mat=b.i["soil"], tile=1.0)
    if detail <= 1:
        mb.add_box((0, 0, 0.12), (0.76, 0.76, 0.24), mat=b.i["stone"], tile=1.0)
    atts = [("ATT_Chimney_Smoke", (0.0, 0.0, 2.05), {"role": "smoke_emitter"})]
    return b.mb, b.names, atts, {"size_m": [0.80, 0.80, 2.05]}


def mod_balcony_2m(detail=0):
    b = B(["wood", "wood_dark", "trim"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, -0.475, -0.06), (2.0, 0.95, 0.12), mat=b.i["wood"], tile=1.0)
        return b.mb, b.names, [], {"size_m": [2.0, 0.95, 1.0]}
    mb.add_box((0, -0.475, -0.06), (2.0, 0.95, 0.12), mat=b.i["wood"], tile=1.0)
    for sx in (-0.78, 0.78):
        add_beam(mb, (sx, 0.0, -0.62), (sx, -0.72, -0.15), 0.09, 0.11, b.i["wood_dark"], tile=1.0)
    for sx in (-0.95, 0.95):
        add_beam(mb, (sx, -0.90, 0.0), (sx, -0.90, 0.95), 0.09, 0.09, b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-1.0, -0.90, 0.95), (1.0, -0.90, 0.95), 0.12, 0.08, b.i["wood"], tile=1.0)
    for sx in (-0.95, 0.95):
        add_beam(mb, (sx, -0.90, 0.95), (sx, -0.06, 0.95), 0.10, 0.08, b.i["wood"], tile=1.0)
    if detail == 0:
        for k in range(-3, 4):
            x = k * 0.24
            add_beam(mb, (x, -0.90, 0.0), (x, -0.90, 0.91), 0.045, 0.045, b.i["trim"], tile=1.0)
        for sx in (-0.95, 0.95):
            for k in range(1, 4):
                y = -0.90 + k * 0.21
                add_beam(mb, (sx, y, 0.0), (sx, y, 0.91), 0.045, 0.045, b.i["trim"], tile=1.0)
    atts = [("ATT_Balcony_Stand", (0.0, -0.45, 0.0), {"role": "balcony_stand", "width_m": 2.0, "depth_m": 0.95})]
    return b.mb, b.names, atts, {"size_m": [2.0, 0.95, 1.0], "origin": "贴墙线底边中点，向 -Y 外挑 0.95m"}


def mod_sign_board(detail=0):
    b = B(["wood", "wood_dark", "stone", "trim", "sign"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, -0.02, 1.45), (0.86, 0.07, 0.58), mat=b.i["wood"], tile=1.0)
        return b.mb, b.names, [], {"size_m": [0.86, 0.20, 1.92]}
    mb.add_box((0, 0, 0.08), (0.36, 0.36, 0.16), mat=b.i["stone"], tile=1.0)
    add_beam(mb, (0, 0, 0.12), (0, 0, 1.92), 0.10, 0.10, b.i["wood_dark"], tile=1.0)
    mb.add_box((0, -0.02, 1.55), (0.86, 0.07, 0.58), mat=b.i["wood"], tile=0.8)
    if detail == 0:
        for zc in (1.55 - 0.29, 1.55 + 0.29):
            add_beam(mb, (-0.47, -0.02, zc), (0.47, -0.02, zc), 0.10, 0.06, b.i["wood_dark"], tile=1.0)
        for xc in (-0.43, 0.43):
            add_beam(mb, (xc, -0.02, 1.55 - 0.29), (xc, -0.02, 1.55 + 0.29), 0.06, 0.10, b.i["wood_dark"], tile=1.0)
        add_cylinder_y(mb, (0, -0.075, 1.55), 0.16, 0.03, b.i["trim"], sides=16)
        add_cylinder_y(mb, (0, -0.09, 1.55), 0.10, 0.02, b.i["sign"], sides=16)
        add_cylinder_y(mb, (0, 0.075, 1.55), 0.16, 0.03, b.i["trim"], sides=16)
        add_cylinder_y(mb, (0, 0.09, 1.55), 0.10, 0.02, b.i["sign"], sides=16)
    atts = [("ATT_Sign_Read", (0.0, -0.65, 1.50), {"role": "sign", "interact_radius_m": 2.2})]
    return b.mb, b.names, atts, {"size_m": [0.94, 0.36, 1.92]}


def mod_flower_box(detail=0):
    b = B(["wood", "wood_dark", "soil", "leaf", "flower_red", "flower_yel", "flower_white"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, 0, 0.14), (0.96, 0.30, 0.28), mat=b.i["wood"], tile=0.8)
        return b.mb, b.names, [], {"size_m": [1.02, 0.34, 0.55]}
    mb.add_box((0, 0, 0.14), (0.96, 0.30, 0.28), mat=b.i["wood"], tile=0.8)
    mb.add_box((0, 0, 0.295), (1.02, 0.34, 0.05), mat=b.i["wood_dark"], tile=0.8)
    mb.add_box((0, 0, 0.30), (0.88, 0.24, 0.04), mat=b.i["soil"], tile=0.5)
    if detail == 0:
        rng = random.Random(77)
        for k in range(5):
            x = -0.34 + k * 0.17
            add_sphere(mb, (x, rng.uniform(-0.04, 0.04), 0.385 + rng.uniform(-0.01, 0.03)),
                       rng.uniform(0.10, 0.13), segs=6, rings=4, mat=b.i["leaf"])
        cols = ["flower_red", "flower_yel", "flower_white", "flower_red", "flower_white"]
        for k in range(5):
            x = -0.34 + k * 0.17
            add_sphere(mb, (x + rng.uniform(-0.03, 0.03), rng.uniform(-0.05, 0.05), 0.50 + rng.uniform(-0.01, 0.04)),
                       0.055, segs=5, rings=3, mat=b.i[cols[k]])
    atts = [("ATT_Flower_Interact", (0.0, -0.32, 0.30), {"role": "flower_box", "interact_radius_m": 1.2})]
    return b.mb, b.names, atts, {"size_m": [1.02, 0.34, 0.56], "origin": "箱体底边中点，向 -Y 一侧为正面"}


def mod_step_2m(detail=0):
    b = B(["stone"])
    mb = b.mb
    mb.add_box((0, -0.58, 0.1125), (2.0, 0.40, 0.225), mat=b.i["stone"], tile=1.5)
    mb.add_box((0, -0.20, 0.225), (2.0, 0.40, 0.45), mat=b.i["stone"], tile=1.5)
    return b.mb, b.names, [], {"size_m": [2.0, 0.80, 0.45], "origin": "贴墙线底边中点，向 -Y 外伸 0.8m，两级踏步 0.225/0.45m"}


# 模块注册表：name -> (中文名, 类别, 构建函数, 说明, 放置规则)
MODULE_SPECS = {
    "foundation_4x4": ("地基 4×4", "基础", lambda detail=0: mod_foundation(4.0, 4.0, detail),
                       "石砌台基 4.5×4.5×0.45m，承托 4×4 墙中线的一层住宅", "原点在底面中心，顶面 z=0.45m 放置墙体"),
    "foundation_6x4": ("地基 6×4", "基础", lambda detail=0: mod_foundation(6.0, 4.0, detail),
                       "石砌台基 6.5×4.5×0.45m，承托 6×4 墙中线的一层住宅", "原点在底面中心，顶面 z=0.45m 放置墙体"),
    "wall_plain_2m": ("实墙板 2m", "墙体", mod_wall_plain,
                      "2m 宽 3m 高灰泥墙板 + 深色木构架（底梁/顶梁/边柱/中横档）", "原点在墙板底边中点；正面朝 -Y；相邻墙板首尾相接"),
    "wall_window_2m": ("窗墙板 2m", "墙体", mod_wall_window,
                       "带 1.10×1.30m 窗洞的墙板，窗台高 0.95m；配套 window_2m 模块", "原点在墙板底边中点；window_2m 放在 (0, 0, 0.95)"),
    "wall_door_2m": ("门墙板 2m", "墙体", mod_wall_door,
                     "带 1.10×2.20m 门洞的墙板；配套 door_front 模块", "原点在墙板底边中点；door_front 铰链放在 (-0.55, 0, 0)"),
    "corner_post": ("转角柱", "墙体", mod_corner_post,
                    "0.30m 方木转角柱 + 石柱础，压在墙体转角处", "原点在柱底中心；放在墙中线交点 (±W/2, ±D/2)"),
    "roof_gable_4x4": ("人字屋顶 4×4", "屋顶", lambda detail=0: mod_roof_gable(4.0, 4.0, detail),
                       "4×4 墙中线人字屋顶，脊线沿 X，檐口出挑 0.45m、山墙出挑 0.35m，含山墙三角与封檐板", "原点在檐口水平面（墙体顶面 z=檐口标高）中心"),
    "roof_gable_6x4": ("人字屋顶 6×4", "屋顶", lambda detail=0: mod_roof_gable(6.0, 4.0, detail),
                       "6×4 墙中线人字屋顶，脊线沿 X，构造同 4×4", "原点在檐口水平面中心"),
    "door_front": ("入户门", "门窗（可交互）", mod_door_front,
                   "1.08×2.18m 绿色木门：门芯板、黄铜把手/合页；原点在铰链，绕 Z 轴旋转开门", "铰链点放在门洞左侧 (-0.55, 0, 0)（相对墙板原点）"),
    "window_2m": ("窗户 2m", "门窗（可交互）", mod_window_2m,
                  "1.10×1.30m 木框玻璃窗：十字窗棂、窗台、两侧绿色百叶窗板", "原点在窗洞底边中点；放在墙板 (0, 0, 0.95)"),
    "chimney": ("烟囱", "屋顶", mod_chimney,
                "0.62m 方砖烟囱 1.8m 高 + 石压顶 + 烟道口；顶部带烟雾挂点", "原点在烟囱底中心；底部插入屋面约 0.5m"),
    "balcony_2m": ("阳台 2m", "构件", mod_balcony_2m,
                   "2.0×0.95m 木阳台：地板、斜撑、立柱、扶手、栏杆条", "原点在贴墙线底边中点（墙面处），向 -Y 外挑"),
    "sign_board": ("招牌", "构件", mod_sign_board,
                   "1.9m 高木立柱招牌：木牌面、边框、双面圆形徽记；带阅读交互挂点", "原点在柱脚中心；正面朝 -Y"),
    "flower_box": ("花箱", "装饰", mod_flower_box,
                   "0.96m 木花箱 + 泥土 + 绿植与红/黄/白花；挂在窗台下", "原点在箱体底边中点；放在窗洞底下方约 0.35m 贴墙面"),
    "step_2m": ("台阶 2m", "构件", mod_step_2m,
                "2.0m 宽两级石台阶（0.225 / 0.45m），衔接地基顶面与地面", "原点在贴墙线底边中点，向 -Y 外伸 0.8m"),
}

MODULE_ORDER = ["foundation_4x4", "foundation_6x4", "wall_plain_2m", "wall_window_2m", "wall_door_2m",
                "corner_post", "roof_gable_4x4", "roof_gable_6x4", "door_front", "window_2m",
                "chimney", "balcony_2m", "sign_board", "flower_box", "step_2m"]


# ===========================================================================
# 模块资产：.blend / .glb / meta
# ===========================================================================
def build_module_asset(name, do_glb=True):
    cn, cat, fn, desc, rule = MODULE_SPECS[name]
    folder = MODULE_DIR
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_att = core.get_collection("ATT")
    mats = make_building_materials()
    mb, names, atts, info = fn(detail=0)
    ob = mb.to_object("SM_%s_LOD0" % name, [mats[n] for n in names], col_asset)
    empties = [core.add_empty(an, ap, col_att, props) for an, ap, props in atts]
    lo, hi = core.object_bounds([ob])
    pad = 0.6
    core.build_studio(scene, (lo.x - pad, lo.y - pad, lo.z), (hi.x + pad, hi.y + pad, hi.z),
                      style="town", res=640, samples=24, az_deg=-32.0, el_deg=14.0, lens=50.0, fill=0.80,
                      look=STYLIZED_LOOK)
    blend = os.path.join(folder, name + ".blend")
    core.save_blend(blend)
    glb = None
    if do_glb:
        glb = os.path.join(folder, name + ".glb")
        core.export_glb(glb, [ob] + empties)
    meta = {
        "name": name,
        "name_cn": cn,
        "category": cat,
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "grid": "2m 墙板网格 / 1m 细部网格 / 墙高 3.0m / 墙厚 0.24m",
        "origin": rule,
        "description": desc,
        "size_m": [round(hi.x - lo.x, 3), round(hi.y - lo.y, 3), round(hi.z - lo.z, 3)],
        "tris": mb.tri_count(),
        "blend": name + ".blend",
        "glb": (name + ".glb") if glb else None,
        "mesh_nodes": ["SM_%s_LOD0" % name],
        "attachments": [{"name": an, "position_m": list(ap), "extras": props} for an, ap, props in atts],
        "materials": names,
        "spec": info,
    }
    print("MODULE DONE", name, "tris", mb.tri_count(), "size", meta["size_m"])
    return meta


def write_modules_readme(metas):
    lines = []
    lines.append("# 住宅建筑标准模块库")
    lines.append("")
    lines.append("![modules](00_模块总览.png)")
    lines.append("")
    lines.append("15 个可自由组合的标准模块，按 **2m 墙板网格 / 墙高 3.0m / 墙厚 0.24m / 地基顶面 z=0.45m** 对齐；")
    lines.append("每块模块原点在底面中心（门在铰链、窗在洞口底边中点），正面朝 **-Y**（导出 glTF 后为 +Z）。")
    lines.append("")
    lines.append("## 模块清单")
    lines.append("")
    lines.append("| 模块 | 中文名 | 类别 | 尺寸 X×Y×Z (m) | 三角面 | 挂点 | 说明 |")
    lines.append("|---|---|---|---|---|---|---|")
    for m in metas:
        atts = ", ".join("`%s`" % a["name"] for a in m["attachments"]) or "—"
        lines.append("| `%s` | %s | %s | %.2f × %.2f × %.2f | %d | %s | %s |" % (
            m["name"], m["name_cn"], m["category"], m["size_m"][0], m["size_m"][1], m["size_m"][2],
            m["tris"], atts, m["description"]))
    lines.append("")
    lines.append("## 组合规则")
    lines.append("")
    lines.append("- 墙中线矩形 W×D（如 4×4 / 6×4）：墙板中心沿中线每 2m 放一块，转角放 `corner_post`。")
    lines.append("- 地基顶面 z=0.45m 放墙体；每层墙高 3.0m；屋顶原点放在檐口水平面（即最上层墙顶）。")
    lines.append("- 门洞墙板配 `door_front`：铰链放在墙板原点 (-0.55, 0, 0)，绕 Z 轴负向（或正向，视铰链侧）开门。")
    lines.append("- 窗洞墙板配 `window_2m`：放在墙板原点 (0, 0, 0.95)；`flower_box` 挂在窗洞下方约 0.35m 的墙面外。")
    lines.append("- 烟囱底部插入屋面约 0.5m；`step_2m` 放在门外墙脚（墙外表面处，向 -Y 外伸）；`balcony_2m` 原点放在二层墙外表面处。")
    lines.append("- 所有模块 GLB 自带材质贴图（内嵌），贴图源文件在 `../_共享/textures/`。")
    lines.append("")
    lines.append("## 重建")
    lines.append("")
    lines.append("```powershell")
    lines.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_buildings.py" -- --only=modules')
    lines.append("```")
    lines.append("")
    path = os.path.join(MODULE_DIR, "README.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote", path)


# ===========================================================================
# 模块总览画廊
# ===========================================================================
GALLERY_PLACEMENTS = [
    # (模块, 位置, 绕Z旋转, 标签y偏移)
    ("wall_plain_2m", (-7.4, 0.0, 0.0), 0, -0.45),
    ("wall_window_2m", (-4.6, 0.0, 0.0), 0, -0.45),
    ("window_2m", (-4.6, 0.0, 0.95), 0, None),
    ("wall_door_2m", (-1.8, 0.0, 0.0), 0, -0.45),
    ("door_front", (-2.35, 0.0, 0.0), 0, None),
    ("corner_post", (0.35, 0.0, 0.0), 0, -0.45),
    ("door_front", (2.6, 0.0, 0.0), 0, -0.45),
    ("window_2m", (4.8, 0.0, 0.25), 0, -0.45),
    ("flower_box", (6.8, 0.0, 0.0), 0, -0.45),
    ("step_2m", (9.0, 0.0, 0.0), 0, -0.95),
    ("sign_board", (-10.4, 8.0, 0.0), 0, -1.0),
    ("foundation_4x4", (-6.4, 8.0, 0.0), 0, -3.0),
    ("roof_gable_4x4", (-1.2, 8.0, 0.0), 0, -3.0),
    ("roof_gable_6x4", (5.2, 8.0, 0.0), 0, -3.0),
    ("chimney", (10.6, 8.0, 0.0), 0, -0.8),
    ("foundation_6x4", (-6.0, 15.5, 0.0), 0, -3.0),
    ("balcony_2m", (0.8, 15.5, 0.0), 0, -1.4),
]


def render_gallery(draft=False):
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_label = core.get_collection("LABELS")
    mats = make_building_materials()
    mat_index = {n: i for i, n in enumerate(MAT_ORDER)}
    mats_list = [mats[n] for n in MAT_ORDER]
    mb_all = MeshBuilder()
    label_mat = core.make_pbr_material("M_Label", base_color=(0.05, 0.05, 0.06), roughness=0.9)
    label_items = []
    for name, pos, rz, label_dy in GALLERY_PLACEMENTS:
        fn = MODULE_SPECS[name][2]
        mb, names, atts, info = fn(detail=0)
        mm = [mat_index[n] for n in names]
        mb_all.merge(mb, Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(rz), 4, 'Z'), mm)
        if label_dy is not None:
            label_items.append((name, Vector((pos[0], pos[1] + label_dy, 0.03))))
    ob = mb_all.to_object("SM_Gallery", mats_list, col_asset)
    # 地面平放的 3D 文字标签（沿 +X 阅读，+Y 为字头，与相机方向一致）
    for text, lp in label_items:
        cu = bpy.data.curves.new("LBL_" + text, type='FONT')
        cu.body = text
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.size = 0.34
        cu.extrude = 0.003
        tob = bpy.data.objects.new("LBL_" + text, cu)
        tob.location = lp
        tob.data.materials.append(label_mat)
        col_label.objects.link(tob)
    lo, hi = core.object_bounds([ob])
    res_x = 1200 if draft else 1800
    res_y = 780 if draft else 1170
    aspect = res_y / res_x
    core.build_studio(scene, (lo.x, lo.y - 0.8, lo.z), (hi.x, hi.y, hi.z + 0.3),
                      style="town", draft=draft, res=res_x, samples=(20 if draft else 40),
                      az_deg=-6.0, el_deg=40.0, lens=50.0, fill=0.96,
                      cam_target=((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5 - 0.2, 0.5),
                      aspect=aspect, res_y=res_y, look=STYLIZED_LOOK)
    out = os.path.join(MODULE_DIR, "renders", "raw_gallery.png")
    core.render_to(scene, out)
    return out


# ===========================================================================
# 组合住宅
# ===========================================================================
def house_small_placements():
    z0 = FOUND_H
    pl = [("foundation_4x4", (0, 0, 0), 0)]
    pl += [
        ("wall_window_2m", (-1.0, -2.0, z0), 0), ("wall_door_2m", (1.0, -2.0, z0), 0),
        ("wall_plain_2m", (-1.0, 2.0, z0), 180), ("wall_window_2m", (1.0, 2.0, z0), 180),
        ("wall_window_2m", (-2.0, -1.0, z0), -90), ("wall_plain_2m", (-2.0, 1.0, z0), -90),
        ("wall_plain_2m", (2.0, -1.0, z0), 90), ("wall_window_2m", (2.0, 1.0, z0), 90),
    ]
    for sx in (-2.0, 2.0):
        for sy in (-2.0, 2.0):
            pl.append(("corner_post", (sx, sy, z0), 0))
    pl.append(("roof_gable_4x4", (0, 0, z0 + 3.0), 0))
    pl.append(("chimney", (-1.0, 0.5, z0 + 3.0 + 0.80), 0))
    pl.append(("step_2m", (1.0, -2.12, 0.0), 0))
    pl.append(("flower_box", (-1.0, -2.30, z0 + 0.95 - 0.35), 0))
    doors = [("door_front", (0.45, -2.0, z0), 0)]
    windows = [
        ("window_2m", (-1.0, -2.0, z0 + 0.95), 0),
        ("window_2m", (1.0, 2.0, z0 + 0.95), 180),
        ("window_2m", (-2.0, -1.0, z0 + 0.95), -90),
        ("window_2m", (2.0, 1.0, z0 + 0.95), 90),
    ]
    return pl, doors, windows


def house_two_story_placements():
    z0 = FOUND_H
    z1 = FOUND_H + 3.0
    z2 = FOUND_H + 6.0
    pl = [("foundation_4x4", (0, 0, 0), 0)]
    pl += [
        ("wall_window_2m", (-1.0, -2.0, z0), 0), ("wall_door_2m", (1.0, -2.0, z0), 0),
        ("wall_plain_2m", (-1.0, 2.0, z0), 180), ("wall_window_2m", (1.0, 2.0, z0), 180),
        ("wall_window_2m", (-2.0, -1.0, z0), -90), ("wall_plain_2m", (-2.0, 1.0, z0), -90),
        ("wall_plain_2m", (2.0, -1.0, z0), 90), ("wall_window_2m", (2.0, 1.0, z0), 90),
        ("wall_window_2m", (-1.0, -2.0, z1), 0), ("wall_door_2m", (1.0, -2.0, z1), 0),
        ("wall_plain_2m", (-1.0, 2.0, z1), 180), ("wall_window_2m", (1.0, 2.0, z1), 180),
        ("wall_window_2m", (-2.0, -1.0, z1), -90), ("wall_plain_2m", (-2.0, 1.0, z1), -90),
        ("wall_plain_2m", (2.0, -1.0, z1), 90), ("wall_window_2m", (2.0, 1.0, z1), 90),
    ]
    for zz in (z0, z1):
        for sx in (-2.0, 2.0):
            for sy in (-2.0, 2.0):
                pl.append(("corner_post", (sx, sy, zz), 0))
    pl.append(("roof_gable_4x4", (0, 0, z2), 0))
    pl.append(("chimney", (-1.0, 0.5, z2 + 0.80), 0))
    pl.append(("balcony_2m", (1.0, -2.12, z1), 0))
    pl.append(("step_2m", (1.0, -2.12, 0.0), 0))
    pl.append(("flower_box", (-1.0, -2.30, z0 + 0.95 - 0.35), 0))
    pl.append(("flower_box", (-1.0, -2.30, z1 + 0.95 - 0.35), 0))
    doors = [("door_front", (0.45, -2.0, z0), 0), ("door_front", (0.45, -2.0, z1), 0)]
    windows = [
        ("window_2m", (-1.0, -2.0, z0 + 0.95), 0), ("window_2m", (1.0, 2.0, z0 + 0.95), 180),
        ("window_2m", (-2.0, -1.0, z0 + 0.95), -90), ("window_2m", (2.0, 1.0, z0 + 0.95), 90),
        ("window_2m", (-1.0, -2.0, z1 + 0.95), 0), ("window_2m", (1.0, 2.0, z1 + 0.95), 180),
        ("window_2m", (-2.0, -1.0, z1 + 0.95), -90), ("window_2m", (2.0, 1.0, z1 + 0.95), 90),
    ]
    return pl, doors, windows


def house_cottage_placements():
    z0 = FOUND_H
    z2 = z0 + 3.0
    pl = [("foundation_6x4", (0, 0, 0), 0)]
    pl += [
        ("wall_window_2m", (-2.0, -2.0, z0), 0), ("wall_door_2m", (0.0, -2.0, z0), 0),
        ("wall_window_2m", (2.0, -2.0, z0), 0),
        ("wall_window_2m", (-2.0, 2.0, z0), 180), ("wall_plain_2m", (0.0, 2.0, z0), 180),
        ("wall_plain_2m", (2.0, 2.0, z0), 180),
        ("wall_plain_2m", (-3.0, -1.0, z0), -90), ("wall_window_2m", (-3.0, 1.0, z0), -90),
        ("wall_plain_2m", (3.0, -1.0, z0), 90), ("wall_window_2m", (3.0, 1.0, z0), 90),
    ]
    for sx in (-3.0, 3.0):
        for sy in (-2.0, 2.0):
            pl.append(("corner_post", (sx, sy, z0), 0))
    pl.append(("roof_gable_6x4", (0, 0, z2), 0))
    pl.append(("chimney", (-1.8, 0.6, z2 + 0.80), 0))
    pl.append(("step_2m", (0.0, -2.12, 0.0), 0))
    pl.append(("flower_box", (-2.0, -2.30, z0 + 0.95 - 0.35), 0))
    pl.append(("flower_box", (2.0, -2.30, z0 + 0.95 - 0.35), 0))
    pl.append(("sign_board", (3.55, -2.55, 0.0), 0))
    doors = [("door_front", (-0.55, -2.0, z0), 0)]
    windows = [
        ("window_2m", (-2.0, -2.0, z0 + 0.95), 0), ("window_2m", (2.0, -2.0, z0 + 0.95), 0),
        ("window_2m", (-2.0, 2.0, z0 + 0.95), 180), ("window_2m", (-3.0, 1.0, z0 + 0.95), -90),
        ("window_2m", (3.0, 1.0, z0 + 0.95), 90),
    ]
    return pl, doors, windows


HOUSE_SPECS = {
    "house_small": {
        "folder": "01_一层小屋_house_small", "slug": "house_small", "name_cn": "一层小屋", "name_en": "One-storey Cottage",
        "footprint": (4.0, 4.0), "floors": 1,
        "placements": house_small_placements,
        "blurb": "4×4 一层住宅：地基 + 8 块墙板 + 4 根转角柱 + 4×4 人字屋顶 + 门 + 4 窗 + 烟囱 + 花箱 + 台阶，共 22 个模块实例。",
    },
    "house_two_story": {
        "folder": "02_二层住宅_house_two_story", "slug": "house_two_story", "name_cn": "二层住宅", "name_en": "Two-storey Town House",
        "footprint": (4.0, 4.0), "floors": 2,
        "placements": house_two_story_placements,
        "blurb": "4×4 两层住宅：两层墙板与角柱叠放，二层带外挑阳台与阳台门，8 扇窗、2 扇门、2 个花箱，共 41 个模块实例。",
    },
    "house_cottage": {
        "folder": "03_门廊住宅_house_cottage", "slug": "house_cottage", "name_cn": "门廊住宅", "name_en": "Veranda Cottage",
        "footprint": (6.0, 4.0), "floors": 1,
        "placements": house_cottage_placements,
        "blurb": "6×4 一层住宅：10 块墙板 + 4 根角柱 + 6×4 人字屋顶 + 双前窗 + 招牌 + 花箱 + 烟囱，共 27 个模块实例。",
    },
}
HOUSE_ORDER = ["house_small", "house_two_story", "house_cottage"]


def build_house(name, draft=False, do_render=True, do_glb=True):
    spec = HOUSE_SPECS[name]
    folder = os.path.join(BUILD_ROOT, spec["folder"])
    renders = os.path.join(folder, "renders")
    os.makedirs(renders, exist_ok=True)
    t0 = time.time()
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_col = core.get_collection("COL")
    col_att = core.get_collection("ATT")
    mats = make_building_materials()
    col_mat = make_collision_material()
    mat_index = {n: i for i, n in enumerate(MAT_ORDER)}
    mats_list = [mats[n] for n in MAT_ORDER]

    pl, doors, windows = spec["placements"]()
    lod_objs = {}
    lod_tris = {}
    for lod in (0, 1, 2):
        struct = MeshBuilder()
        for mod_name, pos, rz in pl:
            if lod == 2 and mod_name in ("flower_box", "step_2m", "balcony_2m", "sign_board", "corner_post"):
                continue
            mb, names, atts, info = MODULE_SPECS[mod_name][2](detail=lod)
            mm = [mat_index[n] for n in names]
            struct.merge(mb, Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(rz), 4, 'Z'), mm)
        struct_ob = struct.to_object("SM_Structure_LOD%d" % lod, mats_list, col_asset)
        objs = [struct_ob]
        tris = {"structure": struct.tri_count()}
        if lod <= 1:
            dm = MeshBuilder()
            for mod_name, pos, rz in doors:
                mb, names, atts, info = MODULE_SPECS[mod_name][2](detail=lod)
                mm = [mat_index[n] for n in names]
                dm.merge(mb, Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(rz), 4, 'Z'), mm)
            if dm.faces:
                hinge = Vector(doors[0][1])
                door_ob = dm.to_object("SM_Door_LOD%d" % lod, mats_list, col_asset)
                door_ob.data.transform(Matrix.Translation(-hinge))
                door_ob.location = hinge
                objs.append(door_ob)
                tris["door"] = dm.tri_count()
            wm = MeshBuilder()
            for mod_name, pos, rz in windows:
                mb, names, atts, info = MODULE_SPECS[mod_name][2](detail=lod)
                mm = [mat_index[n] for n in names]
                wm.merge(mb, Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(rz), 4, 'Z'), mm)
            if wm.faces:
                win_ob = wm.to_object("SM_Windows_LOD%d" % lod, mats_list, col_asset)
                objs.append(win_ob)
                tris["windows"] = wm.tri_count()
        lod_objs[lod] = objs
        lod_tris[lod] = tris

    # 碰撞体：外墙轮廓盒（到檐口高度）
    W, D = spec["footprint"]
    eaves_h = FOUND_H + 3.0 * spec["floors"]
    col_mb = MeshBuilder()
    col_mb.add_box((0, 0, eaves_h * 0.5), (W + 0.24, D + 0.24, eaves_h), mat=0, tile=1.0)
    col_ob = col_mb.to_object("COL_House", [col_mat], col_col)

    # 交互挂点
    att_empties = []
    hinge = Vector(doors[0][1])
    att_empties.append(core.add_empty("ATT_Entry", (hinge.x + 0.54, hinge.y - 1.15, 0.0), col_att,
                                      {"role": "entry", "interact_radius_m": 2.0, "facing": [0.0, 1.0, 0.0]}, size=0.3))
    att_empties.append(core.add_empty("ATT_Door_Hinge", tuple(hinge), col_att,
                                      {"role": "door_hinge", "swing_axis": "Z", "hinge_side": "left", "open_angle_deg": 95.0}, size=0.2))
    att_empties.append(core.add_empty("ATT_Door_Handle", tuple(hinge + Vector((0.94, -0.10, 1.05))), col_att,
                                      {"role": "door_handle"}, size=0.12))
    att_empties.append(core.add_empty("ATT_Door_Interact", tuple(hinge + Vector((0.54, -0.55, 1.10))), col_att,
                                      {"role": "door_interact", "interact_radius_m": 1.6}, size=0.2))
    for mod_name, pos, rz in pl:
        if mod_name == "chimney":
            att_empties.append(core.add_empty("ATT_Chimney_Smoke", (pos[0], pos[1], pos[2] + 2.05), col_att,
                                              {"role": "smoke_emitter"}, size=0.2))
        elif mod_name == "sign_board":
            att_empties.append(core.add_empty("ATT_Sign_Read", (pos[0], pos[1] - 0.65, pos[2] + 1.50), col_att,
                                              {"role": "sign", "interact_radius_m": 2.2}, size=0.2))
        elif mod_name == "balcony_2m":
            att_empties.append(core.add_empty("ATT_Balcony_Stand", (pos[0], pos[1] - 0.45, pos[2]), col_att,
                                              {"role": "balcony_stand", "width_m": 2.0, "depth_m": 0.95}, size=0.2))
    for wi, (mod_name, pos, rz) in enumerate(windows):
        off = Matrix.Rotation(math.radians(rz), 3, 'Z') @ Vector((0.0, -0.35, 0.65))
        att_empties.append(core.add_empty("ATT_Window_%02d" % (wi + 1), (pos[0] + off.x, pos[1] + off.y, pos[2] + off.z),
                                          col_att, {"role": "window_interact", "index": wi + 1, "open_type": "casement"}, size=0.15))

    # 默认隐藏非 LOD0 与碰撞体
    for lod in (1, 2):
        for ob in lod_objs[lod]:
            ob.hide_render = True
            ob.hide_viewport = True
    col_ob.hide_render = True
    col_ob.hide_viewport = True

    lo, hi = core.object_bounds(lod_objs[0])
    core.build_studio(scene, (lo.x, lo.y, lo.z), (hi.x, hi.y, hi.z), style="town", draft=draft,
                      res=(640 if draft else 1024), samples=(24 if draft else 48),
                      az_deg=-33.0, el_deg=13.0, lens=50.0, fill=0.84,
                      cam_target=((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, (lo.z + hi.z) * 0.48),
                      look=STYLIZED_LOOK)
    blend = os.path.join(folder, spec["slug"] + ".blend")
    core.save_blend(blend)

    lod_entries = []
    lod_switch = [0, 55, 140]
    for lod in (0, 1, 2):
        entry = {"level": lod, "glb": "%s_lod%d.glb" % (spec["slug"], lod),
                 "tris": sum(lod_tris[lod].values()), "breakdown": lod_tris[lod], "suggested_switch_m": lod_switch[lod]}
        if do_glb:
            glb = os.path.join(folder, entry["glb"])
            core.export_glb(glb, list(lod_objs[lod]) + [col_ob] + att_empties)
        lod_entries.append(entry)

    raw_lods = {lod: "renders/raw_lod_%d.png" % lod for lod in (0, 1, 2)}
    if do_render:
        core.render_to(scene, os.path.join(renders, "raw_preview.png"),
                       res=(640 if draft else 1024), samples=(24 if draft else 48))
        for lod in (0, 1, 2):
            for l2, objs in lod_objs.items():
                for ob in objs:
                    ob.hide_render = (l2 != lod)
            rp = os.path.join(renders, "raw_lod_%d.png" % lod)
            core.render_to(scene, rp, res=(320 if draft else 448), samples=(8 if draft else 12))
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
    modules_used = {}
    for mod_name, pos, rz in pl:
        modules_used[mod_name] = modules_used.get(mod_name, 0) + 1
    for mod_name, pos, rz in doors:
        modules_used[mod_name] = modules_used.get(mod_name, 0) + 1
    for mod_name, pos, rz in windows:
        modules_used[mod_name] = modules_used.get(mod_name, 0) + 1

    meta = {
        "asset": spec["slug"], "name_cn": spec["name_cn"], "name_en": spec["name_en"],
        "category": "04_住宅建筑", "kind": "house", "version": "1.1",
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "coordinate_system": "blender_z_up_meters",
        "gltf_axis_note": "导出 glTF 为 Y 轴向上：(x, y, z)_blender -> (x, z, -y)_gltf",
        "blend": spec["slug"] + ".blend",
        "footprint_m": [W, D], "floors": spec["floors"], "eaves_height_m": eaves_h,
        "dimensions_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
        "lods": lod_entries,
        "collision": {"node": "COL_House", "shape": "box",
                      "size_m": [round(W + 0.24, 2), round(D + 0.24, 2), round(eaves_h, 2)],
                      "offset_m": [0.0, 0.0, round(eaves_h * 0.5, 2)],
                      "note": "外墙轮廓盒到檐口高度；屋顶与阳台不参与行走碰撞，台阶/地基可另行按 meta 里的基础高度做地面衔接"},
        "modules_used": modules_used,
        "module_count": sum(modules_used.values()),
        "attachments": att_meta,
        "materials": [{"name": mats[n].name, "key": n, "textures_dir": "../_共享/textures/"} for n in MAT_ORDER],
        "textures": {n: {"albedo": "../_共享/textures/%s_albedo.png" % n,
                         "normal": "../_共享/textures/%s_normal.png" % n,
                         "roughness": "../_共享/textures/%s_rough.png" % n}
                     for n in ("plaster", "stone", "wood", "wood_dark", "roof_tile", "brick")},
        "interaction": {
            "door": {"object": "SM_Door_LOD0", "hinge_anchor": "ATT_Door_Hinge", "handle_anchor": "ATT_Door_Handle",
                     "interact_anchor": "ATT_Door_Interact", "open_angle_deg": 95.0, "swing_axis": "Z"},
            "entry": {"anchor": "ATT_Entry"},
            "sign": {"anchor": "ATT_Sign_Read", "enabled": "sign_board" in modules_used},
            "balcony": {"anchor": "ATT_Balcony_Stand", "enabled": "balcony_2m" in modules_used},
            "chimney": {"anchor": "ATT_Chimney_Smoke"},
            "windows": [a["name"] for a in att_meta if a["role"] == "window_interact"],
        },
        "renders": {"preview": "preview.png", "raw_preview": "renders/raw_preview.png",
                    "lod_sheet": "lod_sheet.png", "raw_lods": {str(k): v for k, v in raw_lods.items()}},
        "rebuild": "blender -b --factory-startup --python blender/场景素材/_共享/scripts/build_buildings.py -- --only=%s" % spec["slug"],
    }
    core.write_meta(folder, meta)
    write_house_readme(folder, meta, spec)
    print("HOUSE DONE", name, "tris:", {k: sum(v.values()) for k, v in lod_tris.items()}, "%.1fs" % (time.time() - t0))
    return meta


def write_house_readme(folder, meta, spec):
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
    lines.append("| 墙中线占地 | %s × %s m，%d 层，檐口高 %.2f m |" % (meta["footprint_m"][0], meta["footprint_m"][1], meta["floors"], meta["eaves_height_m"]))
    lines.append("| 整体尺寸（含屋顶/台阶，米） | %.2f × %.2f × %.2f |" % tuple(meta["dimensions_m"]))
    lines.append("| 模块实例数 | %d（%s） |" % (meta["module_count"], "、".join("`%s`×%d" % (k, v) for k, v in meta["modules_used"].items())))
    lines.append("| 碰撞体 | `COL_House` 盒 %.2f × %.2f × %.2f m |" % tuple(meta["collision"]["size_m"]))
    lines.append("")
    lines.append("## LOD")
    lines.append("")
    lines.append("| LOD | GLB | 三角面 | 建议切换距离 | 构成 |")
    lines.append("|---|---|---|---|---|")
    lod_desc = {0: "完整模块（墙板木构架、封檐板、窗棂百叶、花箱花朵、栏杆条、门芯板/合页）",
                1: "简化模块（保留体块、屋面板、窗框玻璃、门板，去掉小装饰与细条）",
                2: "极简体块（墙板/地基/屋顶/烟囱/门/窗），无小构件"}
    for l in meta["lods"]:
        lines.append("| LOD%d | `%s` | %d | %s | %s |" % (
            l["level"], l["glb"], l["tris"], ("0 m（默认）" if l["level"] == 0 else "≈%d m" % l["suggested_switch_m"]),
            lod_desc[l["level"]]))
    lines.append("")
    lines.append("每个 LOD GLB 都包含 `COL_House` 与全部 `ATT_*` 挂点；LOD2 不含独立门窗对象，门与窗合并为结构体块。")
    lines.append("")
    lines.append("## 节点结构（LOD0）")
    lines.append("")
    lines.append("- `SM_Structure_LOD0`：地基、墙板、转角柱、屋顶、烟囱、台阶、花箱、阳台、招牌（按材质分 surface）")
    lines.append("- `SM_Door_LOD0`：门（对象原点在 `ATT_Door_Hinge`，绕 Z 轴旋转即可开门）")
    lines.append("- `SM_Windows_LOD0`：全部窗户（木框 + 玻璃 + 窗棂 + 百叶）")
    lines.append("- `COL_House`：碰撞代理盒")
    lines.append("- `ATT_*`：交互挂点（见下表）")
    lines.append("")
    lines.append("## 交互挂点")
    lines.append("")
    lines.append("| 节点 | 角色 | 位置（Blender Z-up，米） |")
    lines.append("|---|---|---|")
    for a in meta["attachments"]:
        lines.append("| `%s` | %s | (%.2f, %.2f, %.2f) |" % (a["name"], a["role"], a["position_m"][0], a["position_m"][1], a["position_m"][2]))
    lines.append("")
    lines.append("## 材质")
    lines.append("")
    lines.append("| 材质 | 说明 | 贴图（`../_共享/textures/`） |")
    lines.append("|---|---|---|")
    tex_rows = [
        ("M_Plaster", "灰泥墙面", "`plaster_albedo/normal/rough.png`"),
        ("M_Stone", "石砌台基/台阶/压顶", "`stone_albedo/normal/rough.png`"),
        ("M_Wood", "木板（阳台/花箱/招牌/门框）", "`wood_albedo/normal/rough.png`"),
        ("M_WoodDark", "深色木梁/立柱/封檐板", "`wood_dark_albedo/normal/rough.png`"),
        ("M_RoofTile", "红陶瓦屋面/脊瓦", "`roof_tile_albedo/normal/rough.png`"),
        ("M_Brick", "烟囱砖砌", "`brick_albedo/normal/rough.png`"),
        ("M_DoorPaint / M_Trim / M_Glass / M_Brass / M_LeafGreen / M_Flower* / M_Soil", "纯 PBR 色（无贴图）", "—"),
    ]
    for mn, desc, tx in tex_rows:
        lines.append("| `%s` | %s | %s |" % (mn, desc, tx))
    lines.append("")
    lines.append("## LOD 对比")
    lines.append("")
    lines.append("![lod](lod_sheet.png)")
    lines.append("")
    lines.append("## 重建")
    lines.append("")
    lines.append("```powershell")
    lines.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_buildings.py" -- --only=%s' % spec["slug"])
    lines.append("```")
    lines.append("")
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote", os.path.join(folder, "README.md"))


# ===========================================================================
# 入口
# ===========================================================================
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
        targets = (["modules"] if "--all" not in argv else ["modules"] + HOUSE_ORDER)
    else:
        targets = only
    if "modules" in targets:
        print("=" * 70)
        print("BUILD MODULES")
        metas = []
        for name in MODULE_ORDER:
            metas.append(build_module_asset(name, do_glb=not no_glb))
        with open(os.path.join(MODULE_DIR, "modules_meta.json"), "w", encoding="utf-8") as f:
            json.dump({"category": "04_住宅建筑/_模块", "grid": {"wall_panel_m": 2.0, "wall_height_m": 3.0, "wall_thickness_m": 0.24, "foundation_top_m": 0.45},
                       "modules": metas}, f, ensure_ascii=False, indent=2)
        write_modules_readme(metas)
        if not no_render:
            print("RENDER GALLERY")
            render_gallery(draft=draft)
    if "gallery" in targets:
        print("RENDER GALLERY")
        render_gallery(draft=draft)
    for slug in targets:
        if slug in HOUSE_SPECS:
            print("=" * 70)
            print("BUILD HOUSE", slug, "draft" if draft else "final")
            build_house(slug, draft=draft, do_render=not no_render, do_glb=not no_glb)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
