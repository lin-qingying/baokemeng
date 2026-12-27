# -*- coding: utf-8 -*-
"""pb_geo — 05_公共建筑 几何构建辅助（在 Blender 内运行）。

在 sa_geo.MeshBuilder 之上提供：朝向修正的四边形/三角形、矩形截面梁、棱柱、球/圆柱、
圆盘/半圆盘/菱形徽章、四坡/攒尖屋顶（带厚度、封檐板、脊瓦）等。
所有 mat 参数都是调用方（build_public_buildings.py）传入的全局材质索引。
"""
import math
from mathutils import Vector
from sa_geo import MeshBuilder


def V(x, y, z):
    return Vector((float(x), float(y), float(z)))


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
    """沿 p0→p1 的矩形截面梁。d=+X 时 w 沿 Y、h 沿 Z；d=+Y 时 w 沿 X、h 沿 Z；d=+Z 时 w 沿 X、h 沿 Y。"""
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


def add_prism_xz(mb, poly_xz, y0, y1, mat, tile=2.0):
    """把 (x,z) 平面内的凸多边形沿 Y 挤出为棱柱（y0..y1）。"""
    n = len(poly_xz)
    area2 = sum(poly_xz[i][0] * poly_xz[(i + 1) % n][1] - poly_xz[(i + 1) % n][0] * poly_xz[i][1] for i in range(n))
    ccw = area2 > 0
    for y, ny in ((y0, -1.0), (y1, 1.0)):
        for i in range(1, n - 1):
            pts = [(poly_xz[0][0], y, poly_xz[0][1]), (poly_xz[i][0], y, poly_xz[i][1]),
                   (poly_xz[i + 1][0], y, poly_xz[i + 1][1])]
            uvs = [(poly_xz[0][0] / tile, poly_xz[0][1] / tile), (poly_xz[i][0] / tile, poly_xz[i][1] / tile),
                   (poly_xz[i + 1][0] / tile, poly_xz[i + 1][1] / tile)]
            tri_facing(mb, pts, (0, ny, 0), uvs, mat)
    for i in range(n):
        x0, z0 = poly_xz[i]
        x1, z1 = poly_xz[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        ln = math.hypot(dx, dz)
        if ln < 1e-7:
            continue
        nx, nz = ((dz, -dx) if ccw else (-dz, dx))
        nx /= ln
        nz /= ln
        pts = [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)]
        u0 = (x0 + z0) / tile
        u1 = (x1 + z1) / tile
        uvs = [(u0, 0.0), (u1, 0.0), (u1, (y1 - y0) / tile), (u0, (y1 - y0) / tile)]
        quad_facing(mb, pts, (nx, 0, nz), uvs, mat)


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


def add_cyl(mb, p0, p1, r0, r1, mat, sides=12, caps=True, smooth=True):
    mb.add_tube([p0, p1], [r0, r1], sides=sides, mat=mat, cap_start=caps, cap_end=caps, smooth=smooth)


def add_disc_y(mb, cx, cy, cz, radius, thick, mat, sides=20):
    """XZ 平面圆盘（轴沿 Y）。"""
    add_cyl(mb, (cx, cy - thick * 0.5, cz), (cx, cy + thick * 0.5, cz), radius, radius, mat,
            sides=sides, caps=True, smooth=False)


def add_half_disc_y(mb, cx, cy, cz, r, thick, mat, half=1, sides=14, facing=-1):
    """XZ 平面半圆盘：half=+1 上半（z>=cz），half=-1 下半。只建可见正面与弧面侧壁。"""
    y0 = cy - thick * 0.5
    y1 = cy + thick * 0.5
    yf = y0 if facing < 0 else y1
    yn = -1.0 if facing < 0 else 1.0
    arc = []
    for i in range(sides + 1):
        a = math.pi * i / sides
        s = half * math.sin(a)
        arc.append((cx + math.cos(a) * r, cz + s * r, a))
    # 正面扇形
    c3 = (cx, yf, cz)
    for i in range(sides):
        xa, za, aa = arc[i]
        xb, zb, ab = arc[i + 1]
        tri_facing(mb, [c3, (xa, yf, za), (xb, yf, zb)], (0, yn, 0),
                   [(0.5, 0.5), (0.5 + 0.5 * math.cos(aa), 0.5 + 0.5 * half * math.sin(aa)),
                    (0.5 + 0.5 * math.cos(ab), 0.5 + 0.5 * half * math.sin(ab))], mat)
    # 弧面侧壁
    for i in range(sides):
        xa, za, aa = arc[i]
        xb, zb, ab = arc[i + 1]
        nrm = (math.cos((aa + ab) * 0.5), 0.0, half * math.sin((aa + ab) * 0.5))
        quad_facing(mb, [(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], nrm,
                    [(aa, 0), (ab, 0), (ab, 1), (aa, 1)], mat)


def add_diamond_y(mb, cx, cy, cz, d, thick, mat, facing=-1):
    yf = cy + facing * thick * 0.5
    pts = [(cx - d, yf, cz), (cx, yf, cz - d), (cx + d, yf, cz), (cx, yf, cz + d)]
    quad_facing(mb, pts, (0, facing, 0), [(0, 0.5), (0.5, 0), (1, 0.5), (0.5, 1)], mat)


def add_emblem(mb, cx, cy, cz, R, kind, I, facing=-1, both=False, simple=False):
    """圆形徽记（轴沿 Y）：poke = 红白精灵球；cross = 白底红十字；gym = 金边红底金色菱形。
    facing=-1 朝 -Y（正面），+1 朝 +Y；both=True 时前后两面都建。"""
    sides = 14 if simple else 22
    add_disc_y(mb, cx, cy, cz, R, 0.07, I["trim_white"] if kind == "pc" else I["brass"], sides=sides)
    faces = [facing] if not both else [facing, -facing]
    for f in faces:
        def off(d):
            return cy + f * d
        if kind == "poke":
            add_disc_y(mb, cx, off(0.045), cz, R * 0.84, 0.025, I["trim_white"], sides=sides)
            add_half_disc_y(mb, cx, off(0.068), cz, R * 0.84, 0.03, I["accent_red"], half=1, sides=max(8, sides // 2), facing=f)
            mb.add_box((cx, off(0.072), cz), (R * 1.7, 0.03, R * 0.12), mat=I["iron"], tile=1.0)
            add_disc_y(mb, cx, off(0.082), cz, R * 0.26, 0.03, I["brass"], sides=12)
            if not simple:
                add_disc_y(mb, cx, off(0.100), cz, R * 0.15, 0.025, I["trim_white"], sides=12)
        elif kind == "cross":
            add_disc_y(mb, cx, off(0.045), cz, R * 0.86, 0.025, I["trim_white"], sides=sides)
            mb.add_box((cx, off(0.065), cz), (R * 0.74, 0.03, R * 0.26), mat=I["accent_red"], tile=1.0)
            mb.add_box((cx, off(0.068), cz), (R * 0.26, 0.035, R * 0.74), mat=I["accent_red"], tile=1.0)
        elif kind == "pc":
            add_disc_y(mb, cx, off(0.045), cz, R * 0.86, 0.025, I["trim_white"], sides=sides)
            add_half_disc_y(mb, cx, off(0.068), cz, R * 0.86, 0.03, I["accent_red"], half=1, sides=max(8, sides // 2), facing=f)
            mb.add_box((cx, off(0.072), cz), (R * 1.72, 0.03, R * 0.16), mat=I["accent_red"], tile=1.0)
            add_disc_y(mb, cx, off(0.082), cz, R * 0.30, 0.03, I["accent_red"], sides=14)
            add_disc_y(mb, cx, off(0.102), cz, R * 0.22, 0.025, I["trim_white"], sides=14)
        elif kind == "gym":
            add_disc_y(mb, cx, off(0.045), cz, R * 0.86, 0.025, I["accent_red"], sides=sides)
            add_diamond_y(mb, cx, off(0.068), cz, R * 0.60, 0.03, I["brass"], facing=f)
            add_diamond_y(mb, cx, off(0.084), cz, R * 0.26, 0.025, I["accent_red"], facing=f)


# ===========================================================================
# 屋顶
# ===========================================================================
def roof_slab(mb, pts, thick, mat, tile, z_eave, rise, slope_len, uv_axis="x"):
    """带厚度的屋面板：顶面、底面 + 檐口/山墙边条（脊线共用边跳过）。"""
    pts = [Vector(p) for p in pts]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if n.z < 0:
        pts = list(reversed(pts))
    top_z = z_eave + rise

    def uv_of(p):
        u = (p.x if uv_axis == "x" else p.y) / tile
        v = ((p.z - z_eave) / rise * slope_len) / tile if rise > 1e-6 else 0.0
        return (u, v)

    top = [mb.vert(p) for p in pts]
    bot_pts = [p - Vector((0, 0, thick)) for p in pts]
    bot = [mb.vert(p) for p in bot_pts]
    nb = len(pts)
    mb.face(top, [uv_of(p) for p in pts], mat, False)
    mb.face(list(reversed(bot)), [uv_of(p) for p in reversed(pts)], mat, False)
    cen = sum(pts, Vector((0, 0, 0))) / nb
    for i in range(nb):
        j = (i + 1) % nb
        pi, pj = pts[i], pts[j]
        if abs(pi.z - top_z) < 1e-3 and abs(pj.z - top_z) < 1e-3:
            continue  # 屋脊共用边
        e = pj - pi
        horiz = Vector((e.x, e.y, 0.0))
        if horiz.length < 1e-6:
            continue
        outn = Vector((horiz.y, -horiz.x, 0.0)).normalized()
        fc = (pi + pj) * 0.5
        if outn.dot(fc - cen) < 0:
            outn = -outn
        uvs = [(uv_of(pi)[0], 0.0), (uv_of(pj)[0], 0.0),
               (uv_of(pj)[0], thick / tile), (uv_of(pi)[0], thick / tile)]
        quad_facing(mb, [pi, pj, bot_pts[j], bot_pts[i]], outn, uvs, mat)


def add_eave_fascia(mb, hw, hd, z_eave, thick, mat, cx=0.0, cy=0.0, bw=0.08, bh=0.20):
    zc = z_eave - thick * 0.5
    ex, ey = 0.02, 0.02
    add_beam(mb, (cx - hw - ex, cy - hd - ey, zc), (cx + hw + ex, cy - hd - ey, zc), bw, bh, mat)
    add_beam(mb, (cx - hw - ex, cy + hd + ey, zc), (cx + hw + ex, cy + hd + ey, zc), bw, bh, mat)
    add_beam(mb, (cx - hw - ex, cy - hd - ey, zc), (cx - hw - ex, cy + hd + ey, zc), bw, bh, mat)
    add_beam(mb, (cx + hw + ex, cy - hd - ey, zc), (cx + hw + ex, cy + hd + ey, zc), bw, bh, mat)


def add_roof_hip(mb, W, D, z_eave, rise, overhang, mat, ridge_mat, fascia_mat, detail,
                 thick=0.18, tile=1.5, cx=0.0, cy=0.0):
    """四坡顶（W >= D，屋脊沿 X）。"""
    hw, hd = W * 0.5 + overhang, D * 0.5 + overhang
    rl = max(W - D, 0.0)
    if rl < 1e-3:
        add_roof_pyramid(mb, W, D, z_eave, rise, overhang, mat, ridge_mat, fascia_mat, detail,
                         thick=thick, tile=tile, cx=cx, cy=cy)
        return
    zt = z_eave + rise
    a = V(cx - hw, cy - hd, z_eave)
    b = V(cx + hw, cy - hd, z_eave)
    c = V(cx + hw, cy + hd, z_eave)
    d = V(cx - hw, cy + hd, z_eave)
    r0 = V(cx - rl * 0.5, cy, zt)
    r1 = V(cx + rl * 0.5, cy, zt)
    sl_y = math.hypot(hd, rise)
    sl_x = math.hypot(hw, rise)
    roof_slab(mb, [a, b, r1, r0], thick, mat, tile, z_eave, rise, sl_y, "x")
    roof_slab(mb, [c, d, r0, r1], thick, mat, tile, z_eave, rise, sl_y, "x")
    roof_slab(mb, [b, c, r1], thick, mat, tile, z_eave, rise, sl_x, "y")
    roof_slab(mb, [d, a, r0], thick, mat, tile, z_eave, rise, sl_x, "y")
    if detail <= 1:
        add_eave_fascia(mb, hw, hd, z_eave, thick, fascia_mat, cx=cx, cy=cy)
        add_beam(mb, (r0.x, r0.y, zt + 0.05), (r1.x, r1.y, zt + 0.05), 0.26, 0.14, ridge_mat)
        for corner, rend in ((a, r0), (b, r1), (c, r1), (d, r0)):
            s = V(corner.x + (cx - corner.x) * 0.015, corner.y + (cy - corner.y) * 0.015, z_eave + 0.07)
            e = V(rend.x, rend.y, zt + 0.06)
            add_beam(mb, s, e, 0.20, 0.12, ridge_mat)


def add_roof_pyramid(mb, W, D, z_eave, rise, overhang, mat, ridge_mat, fascia_mat, detail,
                     thick=0.18, tile=1.5, cx=0.0, cy=0.0, finial=True, finial_mat=None):
    """攒尖（四角锥）顶。"""
    hw, hd = W * 0.5 + overhang, D * 0.5 + overhang
    zt = z_eave + rise
    a = V(cx - hw, cy - hd, z_eave)
    b = V(cx + hw, cy - hd, z_eave)
    c = V(cx + hw, cy + hd, z_eave)
    d = V(cx - hw, cy + hd, z_eave)
    apex = V(cx, cy, zt)
    sl_y = math.hypot(hd, rise)
    sl_x = math.hypot(hw, rise)
    roof_slab(mb, [a, b, apex], thick, mat, tile, z_eave, rise, sl_y, "x")
    roof_slab(mb, [c, d, apex], thick, mat, tile, z_eave, rise, sl_y, "x")
    roof_slab(mb, [b, c, apex], thick, mat, tile, z_eave, rise, sl_x, "y")
    roof_slab(mb, [d, a, apex], thick, mat, tile, z_eave, rise, sl_x, "y")
    if detail <= 1:
        add_eave_fascia(mb, hw, hd, z_eave, thick, fascia_mat, cx=cx, cy=cy)
        for corner in (a, b, c, d):
            s = V(corner.x + (cx - corner.x) * 0.02, corner.y + (cy - corner.y) * 0.02, z_eave + 0.07)
            e = V(cx, cy, zt + 0.05)
            add_beam(mb, s, e, 0.22, 0.13, ridge_mat)
        if finial:
            fm = finial_mat if finial_mat is not None else ridge_mat
            add_sphere(mb, (cx, cy, zt + 0.24), 0.20, segs=10, rings=6, mat=fm)
            add_cyl(mb, (cx, cy, zt + 0.36), (cx, cy, zt + 1.0), 0.09, 0.012, fm, sides=8)


def add_roof_gable(mb, W, D, z_eave, rise, ov_eave, ov_gable, mat, ridge_mat, fascia_mat, gable_mat, detail,
                   thick=0.18, tile=1.5, cx=0.0, cy=0.0, ridge_axis="x"):
    """人字（双坡）屋顶。ridge_axis='x'：屋脊沿 X，山墙在 ±X；'y'：屋脊沿 Y，山墙在 ±Y（-Y 为正面山墙）。"""
    zt = z_eave + rise
    if ridge_axis == "x":
        hw, hd = W * 0.5 + ov_gable, D * 0.5 + ov_eave
        a = V(cx - hw, cy - hd, z_eave)
        b = V(cx + hw, cy - hd, z_eave)
        c = V(cx + hw, cy + hd, z_eave)
        d = V(cx - hw, cy + hd, z_eave)
        r0 = V(cx - hw, cy, zt)
        r1 = V(cx + hw, cy, zt)
        slope = math.hypot(hd, rise)
        roof_slab(mb, [a, b, r1, r0], thick, mat, tile, z_eave, rise, slope, "x")
        roof_slab(mb, [c, d, r0, r1], thick, mat, tile, z_eave, rise, slope, "x")
        if detail <= 1:
            if gable_mat is not None:
                for sx in (-1, 1):
                    xc = cx + sx * W * 0.5
                    add_prism_yz(mb, [(cy - D * 0.5, z_eave), (cy + D * 0.5, z_eave), (cy, zt - 0.04)],
                                 xc - 0.12, xc + 0.12, gable_mat, tile=2.0)
            zc = z_eave - thick * 0.5
            for sy in (-1, 1):
                add_beam(mb, (cx - hw - 0.02, cy + sy * (hd + 0.02), zc), (cx + hw + 0.02, cy + sy * (hd + 0.02), zc),
                         0.08, 0.20, fascia_mat)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    add_beam(mb, (cx + sx * (hw - 0.04), cy + sy * (hd - 0.02), z_eave - 0.02),
                             (cx + sx * (hw - 0.04), cy, zt + 0.03), 0.08, 0.22, fascia_mat)
            add_beam(mb, (r0.x, r0.y, zt + 0.05), (r1.x, r1.y, zt + 0.05), 0.26, 0.14, ridge_mat)
    else:
        hw, hd = W * 0.5 + ov_eave, D * 0.5 + ov_gable
        a = V(cx - hw, cy - hd, z_eave)
        b = V(cx - hw, cy + hd, z_eave)
        c = V(cx + hw, cy + hd, z_eave)
        d = V(cx + hw, cy - hd, z_eave)
        r0 = V(cx, cy - hd, zt)
        r1 = V(cx, cy + hd, zt)
        slope = math.hypot(hw, rise)
        roof_slab(mb, [a, b, r1, r0], thick, mat, tile, z_eave, rise, slope, "y")
        roof_slab(mb, [d, c, r1, r0], thick, mat, tile, z_eave, rise, slope, "y")
        if detail <= 1:
            if gable_mat is not None:
                for sy in (-1, 1):
                    yc = cy + sy * D * 0.5
                    add_prism_xz(mb, [(cx - W * 0.5, z_eave), (cx + W * 0.5, z_eave), (cx, zt - 0.04)],
                                 yc - 0.12, yc + 0.12, gable_mat, tile=2.0)
            zc = z_eave - thick * 0.5
            for sx in (-1, 1):
                add_beam(mb, (cx + sx * (hw + 0.02), cy - hd - 0.02, zc), (cx + sx * (hw + 0.02), cy + hd + 0.02, zc),
                         0.08, 0.20, fascia_mat)
                for sy in (-1, 1):
                    add_beam(mb, (cx + sx * (hw - 0.04), cy + sy * (hd - 0.02), z_eave - 0.02),
                             (cx, cy + sy * (hd - 0.02), zt + 0.03), 0.08, 0.22, fascia_mat)
            add_beam(mb, (r0.x, r0.y, zt + 0.05), (r1.x, r1.y, zt + 0.05), 0.26, 0.14, ridge_mat)


def add_skirt_roof(mb, W_out, D_out, W_in, D_in, z_eave, rise, mat, ridge_mat, fascia_mat, detail,
                   thick=0.18, tile=1.5, cx=0.0, cy=0.0):
    """四坡裙檐（重檐下层）：外檐口矩形 W_out×D_out（z=z_eave）收到内口 W_in×D_in（z=z_eave+rise）。"""
    zt = z_eave + rise
    ho_x, ho_y = W_out * 0.5, D_out * 0.5
    hi_x, hi_y = W_in * 0.5, D_in * 0.5
    O = [V(cx - ho_x, cy - ho_y, z_eave), V(cx + ho_x, cy - ho_y, z_eave),
         V(cx + ho_x, cy + ho_y, z_eave), V(cx - ho_x, cy + ho_y, z_eave)]
    I_ = [V(cx - hi_x, cy - hi_y, zt), V(cx + hi_x, cy - hi_y, zt),
          V(cx + hi_x, cy + hi_y, zt), V(cx - hi_x, cy + hi_y, zt)]
    sl_y = math.hypot(ho_y - hi_y, rise)
    sl_x = math.hypot(ho_x - hi_x, rise)
    roof_slab(mb, [O[0], O[1], I_[1], I_[0]], thick, mat, tile, z_eave, rise, sl_y, "x")
    roof_slab(mb, [O[2], O[3], I_[3], I_[2]], thick, mat, tile, z_eave, rise, sl_y, "x")
    roof_slab(mb, [O[1], O[2], I_[2], I_[1]], thick, mat, tile, z_eave, rise, sl_x, "y")
    roof_slab(mb, [O[3], O[0], I_[0], I_[3]], thick, mat, tile, z_eave, rise, sl_x, "y")
    if detail <= 1:
        add_eave_fascia(mb, ho_x, ho_y, z_eave, thick, fascia_mat, cx=cx, cy=cy)
        for k in range(4):
            add_beam(mb, (O[k].x, O[k].y, z_eave + 0.06), (I_[k].x, I_[k].y, zt + 0.04), 0.24, 0.13, ridge_mat)
