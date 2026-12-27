# -*- coding: utf-8 -*-
"""pb_props — 05_公共建筑 通用场景构件：台基/台阶/腰线/角柱/花池/壁灯/牌匾/天窗/观测塔/屋顶标志/立牌/旗帜。"""
import math
import os
import random
import bpy
from mathutils import Vector
from pb_geo import (V, add_beam, add_sphere, add_cyl, add_disc_y, add_diamond_y, add_emblem, add_prism_xz,
                    quad_facing, tri_facing, add_roof_pyramid)
from pb_arch import I, WALL_T, WALL_HALF, FOUND_H


def add_foundation(mb, W, D, detail, mat="stone", cap_mat="stone", rim_mat="stone_dark", cx=0.0, cy=0.0):
    mb.add_box((cx, cy, FOUND_H * 0.5), (W + 0.5, D + 0.5, FOUND_H), mat=I[mat], tile=1.5)
    if detail <= 1:
        mb.add_box((cx, cy, 0.10), (W + 0.74, D + 0.74, 0.20), mat=I[rim_mat], tile=1.5)
        mb.add_box((cx, cy, FOUND_H - 0.04), (W + 0.64, D + 0.64, 0.08), mat=I[cap_mat], tile=1.5)


def add_steps(mb, cx, y_attach, width, n, step_d, mat, detail,
              cheek_mat=None, cheek_cap=None, cheek_h=0.52, cheek_w=0.26):
    step_h = FOUND_H / n
    total = n * step_d
    if detail >= 2:
        mb.add_box((cx, y_attach - total * 0.5, FOUND_H * 0.25), (width, total, FOUND_H * 0.5),
                   mat=I[mat], tile=1.5)
        return
    for k in range(n):
        top = FOUND_H - k * step_h
        yc = y_attach - (k + 0.5) * step_d
        mb.add_box((cx, yc, top * 0.5), (width, step_d, top), mat=I[mat], tile=1.5)
    if cheek_mat:
        for sx in (-1, 1):
            x = cx + sx * (width * 0.5 + cheek_w * 0.5)
            mb.add_box((x, y_attach - total * 0.5, cheek_h * 0.5), (cheek_w, total + 0.04, cheek_h),
                       mat=I[cheek_mat], tile=1.5)
            if detail == 0 and cheek_cap:
                mb.add_box((x, y_attach - total * 0.5, cheek_h + 0.04), (cheek_w + 0.08, total + 0.12, 0.08),
                           mat=I[cheek_cap], tile=1.5)


def add_band(mb, W, D, z, h, proud, mat, tile=1.5, cx=0.0, cy=0.0):
    mb.add_box((cx, cy, z), (W + WALL_T + 2 * proud, D + WALL_T + 2 * proud, h), mat=I[mat], tile=tile)


def add_corners(mb, W, D, z0, z1, s, mat, detail, cap_mat, cx=0.0, cy=0.0):
    if detail >= 2:
        return
    h = z1 - z0
    zc = (z0 + z1) * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * W * 0.5, cy + sy * D * 0.5
            mb.add_box((x, y, zc), (s, s, h), mat=I[mat], tile=1.0)
            if detail == 0:
                mb.add_box((x, y, z0 + 0.11), (s + 0.10, s + 0.10, 0.22), mat=I[cap_mat], tile=1.0)
                mb.add_box((x, y, z1 - 0.08), (s + 0.10, s + 0.10, 0.16), mat=I[cap_mat], tile=1.0)


def add_planter(mb, cx, cy, sx, sy, h, detail, box_mat="stone", cap_mat="trim_white", seed=0):
    mb.add_box((cx, cy, h * 0.5), (sx, sy, h), mat=I[box_mat], tile=1.5)
    if detail <= 1:
        mb.add_box((cx, cy, h - 0.02), (sx + 0.08, sy + 0.08, 0.08), mat=I[cap_mat], tile=1.5)
        mb.add_box((cx, cy, h + 0.02), (sx - 0.14, sy - 0.14, 0.04), mat=I["soil"], tile=0.5)
    if detail == 0:
        rng = random.Random(seed)
        for k in range(3):
            add_sphere(mb, (cx + (k - 1) * sx * 0.24, cy + rng.uniform(-0.08, 0.08), h + 0.16),
                       rng.uniform(0.20, 0.24), segs=7, rings=4, mat=I["leaf"])
        cols = ("flower_red", "flower_white", "flower_yel")
        for k in range(5):
            add_sphere(mb, (cx + (k - 2) * sx * 0.15, cy + rng.uniform(-0.14, 0.14), h + 0.33),
                       0.06, segs=5, rings=3, mat=I[cols[k % 3]])


def add_lantern(mb, x, y_face, z):
    """壁挂灯（detail 0）：铁臂 + 斜撑 + 黄铜帽/底座 + 发光灯体。y_face 为墙外表面（朝 -Y）。"""
    iron, brass, lamp = I["iron"], I["brass"], I["lamp"]
    add_beam(mb, (x, y_face, z + 0.28), (x, y_face - 0.40, z + 0.28), 0.05, 0.05, iron)
    add_beam(mb, (x, y_face, z - 0.02), (x, y_face - 0.32, z + 0.25), 0.04, 0.04, iron)
    ly = y_face - 0.34
    add_beam(mb, (x, ly, z + 0.28), (x, ly, z + 0.16), 0.03, 0.03, iron)
    mb.add_box((x, ly, z + 0.15), (0.26, 0.26, 0.05), mat=brass, tile=0.5)
    mb.add_box((x, ly, z - 0.02), (0.19, 0.19, 0.30), mat=lamp, tile=0.5)
    mb.add_box((x, ly, z - 0.19), (0.22, 0.22, 0.04), mat=brass, tile=0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add_box((x + sx * 0.085, ly + sy * 0.085, z - 0.02), (0.03, 0.03, 0.30), mat=iron, tile=0.5)


def add_wall_plaque(mb, cx, y_face, cz, w, h, base_mat, frame_mat, emblem_kind, emblem_R, detail):
    """前墙（朝 -Y）上的铭牌：底板 + 外框 + 徽记（detail 0 完整徽记，detail 1 简化圆牌）。"""
    mb.add_box((cx, y_face - 0.045, cz), (w, 0.09, h), mat=I[base_mat], tile=1.0)
    fm = I[frame_mat]
    for sz in (-1, 1):
        add_beam(mb, (cx - w * 0.5 - 0.05, y_face - 0.10, cz + sz * h * 0.5),
                 (cx + w * 0.5 + 0.05, y_face - 0.10, cz + sz * h * 0.5), 0.08, 0.08, fm)
    for sx in (-1, 1):
        add_beam(mb, (cx + sx * w * 0.5, y_face - 0.10, cz - h * 0.5 - 0.04),
                 (cx + sx * w * 0.5, y_face - 0.10, cz + h * 0.5 + 0.04), 0.08, 0.08, fm)
    if detail == 0:
        add_emblem(mb, cx, y_face - 0.125, cz, emblem_R, emblem_kind, I, facing=-1)
    else:
        add_disc_y(mb, cx, y_face - 0.115, cz, emblem_R, 0.03, I["brass"], sides=12)
        add_disc_y(mb, cx, y_face - 0.135, cz, emblem_R * 0.82, 0.02,
                   I["trim_white"] if emblem_kind == "cross" else I["accent_red"], sides=12)


def add_skylight(mb, x, hd, z_eave, rise, w=1.1, length=0.9, t_center=0.5):
    """前坡（-Y）上的天窗（detail 0）：玻璃 + 白色框 + 中梃。"""
    ln = math.hypot(hd, rise)
    n = Vector((0.0, -rise, hd)).normalized()

    def P(xx, t, lift=0.0):
        return Vector((xx, -hd + hd * t, z_eave + rise * t)) + n * lift

    dt = (length * 0.5) / ln
    t0, t1 = t_center - dt, t_center + dt
    hw = w * 0.5
    pts = [P(x - hw, t0, 0.035), P(x + hw, t0, 0.035), P(x + hw, t1, 0.035), P(x - hw, t1, 0.035)]
    quad_facing(mb, pts, n, [(0, 0), (w, 0), (w, length), (0, length)], I["glass"])
    fm = I["trim_white"]
    up = tuple(n)
    add_beam(mb, P(x - hw - 0.04, t0, 0.06), P(x - hw - 0.04, t1, 0.06), 0.09, 0.08, fm, up=up)
    add_beam(mb, P(x + hw + 0.04, t0, 0.06), P(x + hw + 0.04, t1, 0.06), 0.09, 0.08, fm, up=up)
    add_beam(mb, P(x - hw - 0.08, t0, 0.06), P(x + hw + 0.08, t0, 0.06), 0.09, 0.08, fm, up=up)
    add_beam(mb, P(x - hw - 0.08, t1, 0.06), P(x + hw + 0.08, t1, 0.06), 0.09, 0.08, fm, up=up)
    add_beam(mb, P(x, t0, 0.065), P(x, t1, 0.065), 0.05, 0.05, fm, up=up)


def add_cupola(mb, cx, cy, z0, detail):
    """研究所屋顶观测塔：基座 + 角柱玻璃带 + 小攒尖顶 + 黄铜球 + 天线桅杆与信标。返回桅杆顶高度。"""
    if detail >= 2:
        mb.add_box((cx, cy, z0 + 0.52), (1.7, 1.7, 1.04), mat=I["accent_teal"], tile=1.0)
        zr = z0 + 1.04
    else:
        mb.add_box((cx, cy, z0 + 0.09), (1.92, 1.92, 0.18), mat=I["accent_teal"], tile=1.0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                mb.add_box((cx + sx * 0.80, cy + sy * 0.80, z0 + 0.18 + 0.35), (0.14, 0.14, 0.70),
                           mat=I["trim_white"], tile=1.0)
        zc = z0 + 0.18 + 0.35
        for sy in (-1, 1):
            mb.add_box((cx, cy + sy * 0.84, zc), (1.56, 0.03, 0.62), mat=I["glass"], tile=1.0)
        for sx in (-1, 1):
            mb.add_box((cx + sx * 0.84, cy, zc), (0.03, 1.56, 0.62), mat=I["glass"], tile=1.0)
        if detail == 0:
            for sy in (-1, 1):
                for xo in (-0.27, 0.27):
                    add_beam(mb, (cx + xo, cy + sy * 0.86, z0 + 0.18), (cx + xo, cy + sy * 0.86, z0 + 0.88),
                             0.04, 0.04, I["trim_white"])
            for sx in (-1, 1):
                for yo in (-0.27, 0.27):
                    add_beam(mb, (cx + sx * 0.86, cy + yo, z0 + 0.18), (cx + sx * 0.86, cy + yo, z0 + 0.88),
                             0.04, 0.04, I["trim_white"])
        mb.add_box((cx, cy, z0 + 0.95), (1.95, 1.95, 0.14), mat=I["accent_teal"], tile=1.0)
        zr = z0 + 1.02
    add_roof_pyramid(mb, 1.7, 1.7, zr, 0.78, 0.24, I["roof_teal"], I["accent_teal"], I["accent_teal"],
                     min(detail, 1), thick=0.12, tile=1.0, cx=cx, cy=cy, finial=False)
    zt = zr + 0.78
    if detail <= 1:
        add_sphere(mb, (cx, cy, zt + 0.16), 0.11, segs=8, rings=5, mat=I["brass"])
        add_cyl(mb, (cx, cy, zt + 0.20), (cx, cy, zt + 1.85), 0.055, 0.016, I["iron"], sides=8)
        add_beam(mb, (cx - 0.28, cy, zt + 1.05), (cx + 0.28, cy, zt + 1.05), 0.03, 0.03, I["iron"])
        add_beam(mb, (cx, cy - 0.22, zt + 1.38), (cx, cy + 0.22, zt + 1.38), 0.03, 0.03, I["iron"])
        add_sphere(mb, (cx, cy, zt + 1.87), 0.075, segs=8, rings=5, mat=I["lamp"])
    else:
        add_cyl(mb, (cx, cy, zt), (cx, cy, zt + 1.85), 0.05, 0.02, I["iron"], sides=6, caps=False)
    return zt + 1.87


def add_roof_sign(mb, cx, cy, cz, R, detail):
    """医院屋顶红十字圆牌（前后双面）。"""
    if detail >= 2:
        add_emblem(mb, cx, cy, cz, R, "cross", I, facing=-1, simple=True)
    else:
        add_emblem(mb, cx, cy, cz, R, "cross", I, facing=-1, both=True)


def add_standing_sign(mb, cx, cy, detail):
    """道馆立牌（正面朝 -Y）：石座 + 深色木柱 + 木牌 + 金框 + 双面道馆徽记。"""
    mb.add_box((cx, cy, 0.12), (0.56, 0.56, 0.24), mat=I["stone"], tile=1.0)
    add_beam(mb, (cx, cy, 0.22), (cx, cy, 2.48), 0.14, 0.14, I["wood_dark"])
    mb.add_box((cx, cy, 1.82), (1.15, 0.10, 0.82), mat=I["wood"], tile=0.8)
    for sz in (-1, 1):
        add_beam(mb, (cx - 0.60, cy, 1.82 + sz * 0.41), (cx + 0.60, cy, 1.82 + sz * 0.41), 0.14, 0.08, I["wood_dark"])
    for sx in (-1, 1):
        add_beam(mb, (cx + sx * 0.575, cy, 1.82 - 0.45), (cx + sx * 0.575, cy, 1.82 + 0.45), 0.08, 0.14, I["wood_dark"])
    if detail == 0:
        add_sphere(mb, (cx, cy, 2.52), 0.085, segs=8, rings=5, mat=I["brass"])
        add_emblem(mb, cx, cy - 0.07, 1.82, 0.26, "gym", I, facing=-1)
        add_emblem(mb, cx, cy + 0.07, 1.82, 0.26, "gym", I, facing=1)
    else:
        add_disc_y(mb, cx, cy - 0.07, 1.82, 0.26, 0.03, I["brass"], sides=12)
        add_disc_y(mb, cx, cy + 0.07, 1.82, 0.26, 0.03, I["brass"], sides=12)


def add_banner(mb, cx, y_face, z_top, w=0.52, h=1.48, detail=0, kind="gym"):
    """挂在墙面的竖幅旗帜（detail 0）。"""
    if detail != 0:
        return
    rod = I["brass"]
    add_beam(mb, (cx - w * 0.5 - 0.10, y_face - 0.09, z_top), (cx + w * 0.5 + 0.10, y_face - 0.09, z_top), 0.05, 0.05, rod)
    for sx in (-1, 1):
        mb.add_box((cx + sx * (w * 0.5 + 0.06), y_face - 0.045, z_top), (0.05, 0.05, 0.14), mat=rod, tile=0.5)
    mb.add_box((cx, y_face - 0.045, z_top - 0.08 - h * 0.5), (w, 0.035, h), mat=I["accent_red"], tile=1.0)
    mb.add_box((cx, y_face - 0.05, z_top - 0.08 - h - 0.03), (w + 0.02, 0.045, 0.07), mat=I["brass"], tile=0.8)
    add_emblem(mb, cx, y_face - 0.075, z_top - 0.08 - h * 0.32, 0.17, kind, I, facing=-1)


def add_round_planter(mb, cx, cy, r, h, detail, box_mat="stone", cap_mat="trim_white", seed=0):
    """圆形石花池：圆柱池体 + 压顶 + 泥土 + 绿植球 + 花朵（detail 0 完整，detail 1 池体+压顶，detail 2 仅池体）。"""
    add_cyl(mb, (cx, cy, 0.0), (cx, cy, h), r, r, I[box_mat], sides=14, caps=True, smooth=True)
    if detail <= 1:
        add_cyl(mb, (cx, cy, h - 0.02), (cx, cy, h + 0.06), r + 0.05, r + 0.05, I[cap_mat], sides=14, caps=True, smooth=True)
        add_cyl(mb, (cx, cy, h + 0.06), (cx, cy, h + 0.085), r - 0.11, r - 0.11, I["soil"], sides=14, caps=True, smooth=True)
    if detail == 0:
        rng = random.Random(seed)
        for k in range(3):
            a = math.tau * k / 3.0 + 0.4
            add_sphere(mb, (cx + math.cos(a) * r * 0.36, cy + math.sin(a) * r * 0.36, h + 0.22),
                       rng.uniform(0.20, 0.25), segs=7, rings=4, mat=I["leaf"])
        cols = ("flower_red", "flower_white", "flower_yel")
        for k in range(5):
            a = math.tau * k / 5.0
            add_sphere(mb, (cx + math.cos(a) * r * 0.52, cy + math.sin(a) * r * 0.52, h + 0.34),
                       0.06, segs=5, rings=3, mat=I[cols[k % 3]])


# ===========================================================================
# 官方建筑复刻用：3D 文字 / 馆徽 / 立牌
# ===========================================================================
_FONT = None


def _font():
    global _FONT
    if _FONT is not None:
        try:
            _ = _FONT.name          # reset_scene 后旧 datablock 会失效，需要重新加载
            return _FONT
        except Exception:
            _FONT = None
    if _FONT is None:
        for pth in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/arial.ttf"):
            if os.path.exists(pth):
                try:
                    _FONT = bpy.data.fonts.load(pth)
                    break
                except Exception:
                    pass
    return _FONT


def add_text(mb, text, x, y, z, size, mat, facing=-1, extrude=0.03):
    """把 3D 立体文字（挤出）合并进 MeshBuilder。文字默认躺 XY 平面，facing=-1 贴在朝 -Y 的墙面上。"""
    try:
        cu = bpy.data.curves.new("tmp_txt", type='FONT')
        cu.body = text
        cu.size = float(size)
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.extrude = float(extrude)
        cu.resolution_u = 2
        f = _font()
        if f is not None:
            cu.font = f
        ob = bpy.data.objects.new("tmp_txt", cu)
        bpy.context.scene.collection.objects.link(ob)
        deps = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        base = len(mb.verts)
        fs = float(facing)
        for v in me.vertices:
            X, Y, Zc = v.co.x, v.co.y, v.co.z
            mb.vert((x - fs * X, y + fs * Zc, z + Y))
        for poly in me.polygons:
            idxs = [base + vi for vi in poly.vertices]
            mb.face(idxs, [(0.0, 0.0)] * len(idxs), mat, False)
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.curves.remove(cu)
    except Exception as e:
        print("add_text failed:", text, e)


def add_badge(mb, cx, cy, cz, R, kind, detail, facing=-1):
    """FRLG 道馆门头馆徽：白色圆盘 + 馆徽色圆盘 + 白色符号。kind: boulder/cascade/thunder/rainbow/soul/marsh/volcano/earth"""
    f = float(facing)

    def Y(d):
        return cy + f * d

    add_disc_y(mb, cx, Y(0.0), cz, R, 0.07, I["trim_white"], sides=22)
    col = {"boulder": "badge_grey", "cascade": "door_blue", "thunder": "badge_orange", "rainbow": "accent_red",
           "soul": "badge_pink", "marsh": "badge_gold", "volcano": "badge_crimson", "earth": "badge_green"}[kind]
    if detail >= 2:
        add_disc_y(mb, cx, Y(0.045), cz, R * 0.80, 0.03, I[col], sides=14)
        add_disc_y(mb, cx, Y(0.070), cz, R * 0.34, 0.025, I["trim_white"], sides=12)
        return
    if kind == "boulder":
        add_cyl(mb, (cx, Y(0.045) - 0.02, cz), (cx, Y(0.045) + 0.02, cz), R * 0.80, R * 0.80, I[col], sides=8, caps=True, smooth=False)
        add_cyl(mb, (cx, Y(0.080) - 0.02, cz), (cx, Y(0.080) + 0.02, cz), R * 0.50, R * 0.50, I["trim_white"], sides=8, caps=True, smooth=False)
        add_cyl(mb, (cx, Y(0.105) - 0.015, cz), (cx, Y(0.105) + 0.015, cz), R * 0.28, R * 0.28, I[col], sides=8, caps=True, smooth=False)
        return
    add_disc_y(mb, cx, Y(0.045), cz, R * 0.82, 0.03, I[col], sides=22)
    yf = Y(0.078)
    wn = I["trim_white"]
    if kind == "cascade":
        add_disc_y(mb, cx, yf, cz - R * 0.14, R * 0.30, 0.03, wn, sides=14)
        tri_facing(mb, [(cx - R * 0.29, yf + f * 0.015, cz - R * 0.12), (cx + R * 0.29, yf + f * 0.015, cz - R * 0.12),
                        (cx, yf + f * 0.015, cz + R * 0.56)], (0, f, 0), [(0, 0), (1, 0), (0.5, 1)], wn)
    elif kind == "thunder":
        add_beam(mb, (cx - R * 0.30, yf + f * 0.02, cz + R * 0.48), (cx + R * 0.12, yf + f * 0.02, cz - R * 0.04), R * 0.20, 0.035, wn, up=(0, 1, 0))
        add_beam(mb, (cx + R * 0.30, yf + f * 0.02, cz - R * 0.48), (cx - R * 0.12, yf + f * 0.02, cz + R * 0.04), R * 0.20, 0.035, wn, up=(0, 1, 0))
    elif kind == "rainbow":
        add_disc_y(mb, cx, Y(0.060), cz, R * 0.74, 0.025, I["accent_red"], sides=20)
        add_disc_y(mb, cx, Y(0.082), cz, R * 0.60, 0.025, I["flower_yel"], sides=20)
        add_disc_y(mb, cx, Y(0.104), cz, R * 0.46, 0.025, I["leaf"], sides=20)
        add_disc_y(mb, cx, Y(0.126), cz, R * 0.32, 0.025, I["door_blue"], sides=18)
        add_disc_y(mb, cx, Y(0.148), cz, R * 0.17, 0.025, wn, sides=14)
    elif kind == "soul":
        add_disc_y(mb, cx - R * 0.19, yf, cz + R * 0.12, R * 0.27, 0.03, wn, sides=14)
        add_disc_y(mb, cx + R * 0.19, yf, cz + R * 0.12, R * 0.27, 0.03, wn, sides=14)
        tri_facing(mb, [(cx - R * 0.43, yf + f * 0.015, cz + R * 0.06), (cx + R * 0.43, yf + f * 0.015, cz + R * 0.06),
                        (cx, yf + f * 0.015, cz - R * 0.58)], (0, f, 0), [(0, 0), (1, 0), (0.5, 1)], wn)
    elif kind == "marsh":
        add_diamond_y(mb, cx, yf, cz, R * 0.56, 0.03, wn, facing=f)
        add_diamond_y(mb, cx, Y(0.100), cz, R * 0.28, 0.03, I[col], facing=f)
    elif kind == "volcano":
        add_disc_y(mb, cx, yf, cz - R * 0.20, R * 0.30, 0.03, wn, sides=14)
        tri_facing(mb, [(cx - R * 0.32, yf + f * 0.015, cz - R * 0.12), (cx + R * 0.32, yf + f * 0.015, cz - R * 0.12),
                        (cx + R * 0.06, yf + f * 0.015, cz + R * 0.56)], (0, f, 0), [(0, 0), (1, 0), (0.5, 1)], wn)
        tri_facing(mb, [(cx - R * 0.30, yf + f * 0.015, cz - R * 0.06), (cx - R * 0.02, yf + f * 0.015, cz - R * 0.06),
                        (cx - R * 0.34, yf + f * 0.015, cz + R * 0.30)], (0, f, 0), [(0, 0), (1, 0), (0.5, 1)], wn)
    elif kind == "earth":
        add_disc_y(mb, cx, yf, cz, R * 0.54, 0.03, wn, sides=18)
        add_box_y = lambda w, h, zc, yy, m: mb.add_box((cx, yy, zc), (w, 0.03, h), mat=m, tile=1.0)
        add_box_y(R * 1.06, R * 0.12, cz, Y(0.100), I[col])
        mb.add_box((cx, Y(0.100), cz), (R * 0.12, 0.03, R * 1.06), mat=I[col], tile=1.0)
        add_disc_y(mb, cx, Y(0.118), cz, R * 0.16, 0.025, wn, sides=12)


def add_gym_signpost(mb, cx, cy, detail):
    """FRLG 道馆门前立牌：灰色短柱 + 白底牌面 + 红精灵球 + 红色 “GYM” 字。正面朝 -Y，背面朝 +Y。"""
    if detail >= 2:
        return
    mb.add_box((cx, cy, 0.12), (0.50, 0.26, 0.24), mat=I["metal_frame"] if "metal_frame" in I else I["iron"], tile=1.0)
    add_beam(mb, (cx, cy, 0.20), (cx, cy, 0.95), 0.14, 0.12, I["iron"])
    mb.add_box((cx, cy, 1.28), (1.02, 0.09, 0.76), mat=I["trim_white"], tile=1.0)
    for sy, f in ((-1, -1), (1, 1)):
        yb = cy + sy * 0.055
        add_emblem(mb, cx, yb + sy * 0.03, 1.46, 0.16, "pc", I, facing=f)
        if detail == 0:
            add_text(mb, "GYM", cx, yb + sy * 0.04, 1.08, 0.30, I["accent_red"], facing=f, extrude=0.02)
