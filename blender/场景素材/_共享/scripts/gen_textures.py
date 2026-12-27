#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_textures — 程序化生成场景素材 PBR 贴图（用系统 Python + Pillow/numpy 运行，不依赖 Blender）。

用法（系统 Python，需 Pillow + numpy）：
    python gen_textures.py --trees
    python gen_textures.py --buildings
    python gen_textures.py --only=oak
    python gen_textures.py --all

输出：
  01_树木/<物种>/textures/leaf_<slug>_albedo.png   1024² RGBA 2×2 叶片图集（alpha 裁切）
  01_树木/<物种>/textures/bark_albedo.png / bark_normal.png / bark_rough.png  512² 可平铺树皮
  04_住宅建筑/_共享/textures/<name>_albedo/normal/rough.png  512² 可平铺建筑贴图
"""
import os
import sys
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
TREE_ROOT = os.path.join(SCENE_ROOT, "01_树木")
BUILD_ROOT = os.path.join(SCENE_ROOT, "04_住宅建筑")
BUILD_TEX = os.path.join(BUILD_ROOT, "_共享", "textures")

SS = 2  # 叶片图集超采样倍数

TREE_FOLDERS = {
    "oak": "01_阔叶树_oak",
    "fir": "02_针叶树_fir",
    "blossom": "03_花树_blossom",
    "fruit": "04_果树_fruit",
}


# ===========================================================================
# 基础工具
# ===========================================================================
def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def save_img(img, path):
    ensure_dir(os.path.dirname(path))
    img.save(path, optimize=True)
    print("  wrote", os.path.relpath(path, SCENE_ROOT), img.size, img.mode)


def value_noise(size, fx, fy, rng):
    """周期值噪声，可无缝平铺。fx/fy 为整数频率。"""
    g = rng.random((fy, fx))
    ys = np.linspace(0.0, fy, size, endpoint=False)
    xs = np.linspace(0.0, fx, size, endpoint=False)
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    tx = xs - x0
    ty = ys - y0
    tx = tx * tx * (3.0 - 2.0 * tx)
    ty = ty * ty * (3.0 - 2.0 * ty)
    x1 = (x0 + 1) % fx
    y1 = (y0 + 1) % fy
    x0 = x0 % fx
    y0 = y0 % fy
    v00 = g[np.ix_(y0, x0)]
    v10 = g[np.ix_(y0, x1)]
    v01 = g[np.ix_(y1, x0)]
    v11 = g[np.ix_(y1, x1)]
    top = v00 * (1.0 - tx)[None, :] + v10 * tx[None, :]
    bot = v01 * (1.0 - tx)[None, :] + v11 * tx[None, :]
    return top * (1.0 - ty)[:, None] + bot * ty[:, None]


def fbm(size, freq, octaves, rng, persistence=0.5, fx=None, fy=None):
    """可平铺分形噪声。freq 为基准频率；可用 fx/fy 单独指定（各向异性）。"""
    total = np.zeros((size, size), dtype=np.float64)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        f = freq * (2 ** o)
        nfx = (fx * (2 ** o)) if fx is not None else f
        nfy = (fy * (2 ** o)) if fy is not None else f
        total += amp * value_noise(size, max(1, int(nfx)), max(1, int(nfy)), rng)
        norm += amp
        amp *= persistence
    total /= norm
    return total


def normalize01(a):
    lo, hi = float(a.min()), float(a.max())
    if hi - lo < 1e-9:
        return np.zeros_like(a)
    return (a - lo) / (hi - lo)


def normal_from_height(h, strength):
    """由周期高度场生成 OpenGL 约定切线空间法线贴图（RGB 0..255）。"""
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255.0).clip(0, 255).astype(np.uint8)


def to_rgb_u8(arr):
    return (arr.clip(0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def save_pbr_set(out_dir, name, height, albedo, rough, normal_strength):
    save_img(Image.fromarray(to_rgb_u8(albedo)), os.path.join(out_dir, name + "_albedo.png"))
    save_img(Image.fromarray(normal_from_height(height, normal_strength)), os.path.join(out_dir, name + "_normal.png"))
    r = to_rgb_u8(np.stack([rough, rough, rough], axis=-1))
    save_img(Image.fromarray(r), os.path.join(out_dir, name + "_rough.png"))


# ===========================================================================
# 叶片图集绘制（Pillow）
# ===========================================================================
def leaf_polygon(cx, cy, length, width, angle, n=14, shape=0.75, tip_taper=0.35):
    """叶片轮廓。angle=0 指向图像上方（-Y），顺时针为正。"""
    pts = []
    for i in range(n + 1):
        t = i / n
        hw = width * 0.5 * (math.sin(math.pi * t) ** shape) * (1.0 - tip_taper * t)
        pts.append((hw, t * length))
    poly = [(-x, y) for x, y in reversed(pts)] + pts
    ca, sa = math.cos(angle), math.sin(angle)
    return [(cx + x * ca + y * sa, cy + x * sa - y * ca) for x, y in poly]


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def draw_leaf(draw, cx, cy, length, width, angle, col_base, col_tip, veins=True):
    mid = mix(col_base, col_tip, 0.55)
    hi = mix(col_tip, (255, 255, 220), 0.22)
    dark = mix(col_base, (10, 24, 10), 0.35)
    draw.polygon(leaf_polygon(cx, cy, length, width, angle), fill=mid)
    # 靠一侧的高光叶面
    ca, sa = math.cos(angle), math.sin(angle)
    off = width * 0.10
    draw.polygon(leaf_polygon(cx + off * ca, cy + off * sa, length * 0.92, width * 0.46, angle), fill=hi)
    if veins:
        # 主叶脉
        tipx = cx + math.sin(angle) * length * 0.95
        tipy = cy - math.cos(angle) * length * 0.95
        draw.line([(cx, cy), (tipx, tipy)], fill=dark, width=max(2, int(length * 0.022)))
        # 侧叶脉
        nv = 5
        for k in range(1, nv + 1):
            t = k / (nv + 1.0)
            bx = cx + math.sin(angle) * length * t
            by = cy - math.cos(angle) * length * t
            for s in (-1, 1):
                a2 = angle + s * 0.85
                ll = width * 0.34 * (1.0 - 0.5 * t)
                ex = bx + math.sin(a2) * ll
                ey = by - math.cos(a2) * ll
                draw.line([(bx, by), (ex, ey)], fill=dark, width=max(1, int(length * 0.012)))


def draw_twig(draw, pts, w0, w1, color):
    n = len(pts)
    for i in range(n - 1):
        t0 = i / max(1, n - 1)
        t1 = (i + 1) / max(1, n - 1)
        w = max(1, int(round(lerp(w0, w1, (t0 + t1) * 0.5))))
        draw.line([pts[i], pts[i + 1]], fill=color, width=w)
        r = w * 0.5
        draw.ellipse([pts[i + 1][0] - r, pts[i + 1][1] - r, pts[i + 1][0] + r, pts[i + 1][1] + r], fill=color)


def lerp(a, b, t):
    return a + (b - a) * t


def bezier2(p0, p1, p2, n=12):
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def tangent_angle(pts, i):
    """折线在点 i 处的方向角（0=向上）。"""
    a = pts[max(0, i - 1)]
    b = pts[min(len(pts) - 1, i + 1)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    return math.atan2(dx, -dy)


def new_cell_layer():
    return Image.new("RGBA", (512 * SS, 512 * SS), (0, 0, 0, 0))


def finish_cell(layer):
    return layer.resize((512, 512), Image.LANCZOS)


def cell_draw():
    layer = new_cell_layer()
    return layer, ImageDraw.Draw(layer)


# ---- 阔叶枝（oak / fruit / blossom 夏季通用） ------------------------------
def draw_broadleaf_sprig(draw, rng, palette, leaf_count=8, scale=1.0, blossom=False):
    """在 512×SS 画布内画一根带叶小枝。palette=(base, tip)。"""
    S = 512 * SS
    cx = S * 0.5 + rng.uniform(-24, 24) * SS
    p0 = (cx, S * 0.975)
    bend = rng.uniform(-52, 52) * SS
    p2 = (cx + bend, S * 0.345)
    p1 = (cx - bend * 0.6, S * 0.66)
    twig = bezier2(p0, p1, p2, 14)
    draw_twig(draw, twig, 14 * SS, 4 * SS, (78, 52, 32))
    base, tip = palette
    # 沿小枝分布叶片
    for k in range(leaf_count):
        t = 0.18 + 0.78 * (k / max(1, leaf_count - 1))
        idx = int(round(t * (len(twig) - 1)))
        bx, by = twig[idx]
        ta = tangent_angle(twig, idx)
        side = 1 if (k % 2 == 0) else -1
        ang = ta + side * rng.uniform(0.85, 1.25)
        length = rng.uniform(126, 166) * SS * scale * (1.0 - 0.20 * t)
        width = length * rng.uniform(0.56, 0.68)
        cb = mix(base, (base[0] * 0.82, base[1] * 0.86, base[2] * 0.82), rng.uniform(0, 0.5))
        ct = mix(tip, (tip[0] * 1.04, tip[1] * 1.04, tip[2] * 0.92), rng.uniform(0, 0.4))
        draw_leaf(draw, bx, by, length, width, ang, cb, ct)
    # 顶叶
    ta = tangent_angle(twig, len(twig) - 1)
    length = rng.uniform(128, 158) * SS * scale
    draw_leaf(draw, p2[0], p2[1], length, length * 0.5, ta + rng.uniform(-0.15, 0.15), base, tip)


def draw_leaf_cluster_cell(rng, palette, count=8, scale=1.0):
    layer, draw = cell_draw()
    draw_broadleaf_sprig(draw, rng, palette, leaf_count=count, scale=scale)
    return finish_cell(layer)


# ---- 针叶枝（fir） ---------------------------------------------------------
def draw_fir_sprig(draw, rng):
    S = 512 * SS
    cx = S * 0.5
    main = bezier2((cx, S * 0.965), (cx + rng.uniform(-25, 25) * SS, S * 0.55), (cx + rng.uniform(-20, 20) * SS, S * 0.12), 16)
    draw_twig(draw, main, 11 * SS, 3 * SS, (70, 52, 34))
    branches = []
    # 侧枝
    for k, t in enumerate((0.20, 0.36, 0.52, 0.68, 0.82)):
        idx = int(round(t * (len(main) - 1)))
        bx, by = main[idx]
        side = 1 if (k % 2 == 0) else -1
        length = S * rng.uniform(0.30, 0.42) * (1.0 - 0.38 * t)
        ex = bx + side * length * 0.94
        ey = by - length * rng.uniform(0.45, 0.65)
        sub = bezier2((bx, by), (bx + side * length * 0.5, by - length * 0.12), (ex, ey), 8)
        draw_twig(draw, sub, 7 * SS, 2 * SS, (70, 52, 34))
        branches.append(sub)

    def needles(pts, density=1.0):
        n = len(pts)
        for i in range(1, n):
            t = i / (n - 1)
            for _ in range(int(round(5 * density))):
                bx = pts[i][0] + rng.uniform(-7, 7) * SS
                by = pts[i][1] + rng.uniform(-7, 7) * SS
                ta = tangent_angle(pts, i)
                side = 1 if rng.random() < 0.5 else -1
                ang = ta + side * rng.uniform(0.62, 0.95)
                ll = rng.uniform(40, 58) * SS * (1.0 - 0.25 * t)
                c_dark = (28, 78, 40)
                c_lite = (76, 138, 70)
                c = mix(c_dark, c_lite, rng.uniform(0.15, 0.85))
                # 针叶：细长三角形
                ca, sa = math.cos(ang), math.sin(ang)
                px, py = bx + ll * sa, by - ll * ca
                w = 4.2 * SS
                ox, oy = ca * w * 0.5, sa * w * 0.5
                draw.polygon([(bx + ox, by + oy), (bx - ox, by - oy), (px, py)], fill=c)

    needles(main, 1.0)
    for sub in branches:
        needles(sub, 0.95)
    # 顶部小簇
    top = main[-1]
    for k in range(7):
        ang = rng.uniform(-1.1, 1.1)
        ll = rng.uniform(40, 58) * SS
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = top[0] + ll * sa, top[1] - ll * ca
        draw.line([(top[0], top[1]), (px, py)], fill=mix((32, 86, 44), (80, 144, 74), rng.random()), width=max(2, int(4.2 * SS)))


def draw_fir_cell(rng):
    layer, draw = cell_draw()
    draw_fir_sprig(draw, rng)
    return finish_cell(layer)


# ---- 花枝（blossom） -------------------------------------------------------
def draw_blossom(draw, cx, cy, rng, radius=26):
    n = 5
    base_ang = rng.uniform(0, math.tau)
    petal_dark = (224, 120, 158)
    petal_mid = (246, 176, 200)
    petal_hi = (255, 224, 234)
    for i in range(n):
        a = base_ang + i * math.tau / n
        px = cx + math.cos(a) * radius * 0.62
        py = cy + math.sin(a) * radius * 0.62
        rw, rh = radius * 0.66, radius * 0.50
        pts = []
        for k in range(14):
            t = k / 14.0 * math.tau
            x = math.cos(t) * rw
            y = math.sin(t) * rh
            # 花瓣外缘略微凹口
            if math.cos(t) > 0.55:
                x *= 0.86
            xr = px + x * math.cos(a) - y * math.sin(a)
            yr = py + x * math.sin(a) + y * math.cos(a)
            pts.append((xr, yr))
        draw.polygon(pts, fill=petal_mid)
        inner = [(px + (p[0] - px) * 0.62, py + (p[1] - py) * 0.62) for p in pts]
        draw.polygon(inner, fill=petal_hi)
        # 花瓣根部深色
        draw.ellipse([cx - radius * 0.34, cy - radius * 0.34, cx + radius * 0.34, cy + radius * 0.34], fill=petal_dark)
    draw.ellipse([cx - radius * 0.2, cy - radius * 0.2, cx + radius * 0.2, cy + radius * 0.2], fill=(250, 214, 112))


def draw_blossom_sprig(draw, rng, palette, blossom_count=5):
    S = 512 * SS
    cx = S * 0.5 + rng.uniform(-25, 25) * SS
    p0 = (cx, S * 0.95)
    bend = rng.uniform(-55, 55) * SS
    p2 = (cx + bend, S * 0.22)
    twig = bezier2(p0, (cx - bend * 0.5, S * 0.60), p2, 14)
    draw_twig(draw, twig, 13 * SS, 4 * SS, (76, 48, 40))
    base, tip = palette
    # 少量绿叶
    for k in range(4):
        t = 0.2 + 0.68 * (k / 3.0)
        idx = int(round(t * (len(twig) - 1)))
        bx, by = twig[idx]
        ta = tangent_angle(twig, idx)
        side = 1 if (k % 2 == 0) else -1
        ang = ta + side * rng.uniform(0.9, 1.3)
        length = rng.uniform(120, 155) * SS
        draw_leaf(draw, bx, by, length, length * 0.42, ang, base, tip)
    # 花簇
    for k in range(blossom_count):
        t = 0.16 + 0.80 * (k / max(1, blossom_count - 1))
        idx = int(round(t * (len(twig) - 1)))
        bx, by = twig[idx]
        ta = tangent_angle(twig, idx)
        side = 1 if (k % 2 == 0) else -1
        off = rng.uniform(50, 95) * SS
        fx = bx + side * math.cos(ta) * off + rng.uniform(-15, 15) * SS
        fy = min(S * 0.80, by - rng.uniform(0, 45) * SS + rng.uniform(-15, 15) * SS)
        draw_blossom(draw, fx, fy, rng, radius=rng.uniform(50, 70) * SS)


def draw_blossom_cell(rng, palette):
    layer, draw = cell_draw()
    draw_blossom_sprig(draw, rng, palette, blossom_count=rng.choice([4, 5, 6]))
    return finish_cell(layer)


# ---- 图集合成与 RGB 边缘扩散 ------------------------------------------------
def dilate_rgb(rgba_arr, iters=8):
    """把不透明像素颜色向外扩散到透明像素，避免 mip 黑边。"""
    rgb = rgba_arr[..., :3].astype(np.float32)
    a = rgba_arr[..., 3:4].astype(np.float32) / 255.0
    for _ in range(iters):
        acc = np.zeros_like(rgb)
        wsum = np.zeros_like(a)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sr = np.roll(rgb, dy, axis=0)
            sr = np.roll(sr, dx, axis=1)
            sa = np.roll(a, dy, axis=0)
            sa = np.roll(sa, dx, axis=1)
            acc += sr * sa
            wsum += sa
        fill = acc / np.maximum(wsum, 1e-6)
        mask = (a < 0.02) & (wsum > 0.01)
        rgb = np.where(mask, fill, rgb)
        a = np.where(mask, 1.0, a)
    out = np.concatenate([rgb, rgba_arr[..., 3:4]], axis=-1)
    return out.clip(0, 255).astype(np.uint8)


def compose_atlas(cells):
    """cells: 4 张 512×512 RGBA（顺序：左上、右上、左下、右下）。"""
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    positions = [(0, 0), (512, 0), (0, 512), (512, 512)]
    for cell, pos in zip(cells, positions):
        atlas.paste(cell, pos)
    arr = np.array(atlas)
    arr = dilate_rgb(arr, iters=10)
    return Image.fromarray(arr)


# ===========================================================================
# 树皮贴图
# ===========================================================================
def gen_bark(out_dir, seed, dark, light, moss_amt=0.22, ridge_freq=(26, 3)):
    size = 512
    rng = np.random.default_rng(seed)
    n1 = fbm(size, 1, 4, rng, fx=ridge_freq[0], fy=ridge_freq[1])
    ridges = 1.0 - np.abs(2.0 * n1 - 1.0)
    ridges = ridges ** 1.8
    n2 = fbm(size, 1, 4, rng, fx=7, fy=2)
    h = 0.68 * ridges + 0.32 * n2
    h = normalize01(h)
    dark_a = np.array(dark, dtype=np.float64)
    light_a = np.array(light, dtype=np.float64)
    alb = dark_a[None, None, :] + (light_a - dark_a)[None, None, :] * (h[..., None] ** 1.25)
    # 苔藓斑块
    if moss_amt > 0:
        m = fbm(size, 1, 3, rng, fx=4, fy=3)
        m = np.clip((m - (0.86 - moss_amt)) * 4.0, 0.0, 1.0) * (0.35 + 0.65 * h)
        moss_col = np.array([0.20, 0.30, 0.13])
        alb = alb * (1.0 - m[..., None] * 0.65) + moss_col[None, None, :] * (m[..., None] * 0.65)
    rough = np.clip(0.96 - 0.22 * h, 0.0, 1.0)
    save_pbr_set(out_dir, "bark", h, alb, rough, normal_strength=7.0)


# ===========================================================================
# 建筑贴图
# ===========================================================================
def gen_plaster(out_dir):
    size = 512
    rng = np.random.default_rng(101)
    fine = fbm(size, 1, 4, rng, fx=32, fy=32)
    blotch = fbm(size, 1, 3, rng, fx=4, fy=4)
    h = 0.55 * fine + 0.45 * blotch
    base = np.array([0.90, 0.855, 0.755])
    shade = 0.86 + 0.14 * h
    alb = base[None, None, :] * shade[..., None]
    # 轻微水渍/暖色变化
    stain = np.clip((fbm(size, 1, 3, rng, fx=3, fy=5) - 0.55) * 2.4, 0.0, 1.0)
    alb = alb * (1.0 - 0.10 * stain[..., None]) + np.array([0.78, 0.72, 0.60])[None, None, :] * (0.10 * stain[..., None])
    rough = np.clip(0.86 - 0.12 * h + 0.06 * stain, 0.0, 1.0)
    save_pbr_set(out_dir, "plaster", h, alb, rough, normal_strength=1.6)


def gen_stone(out_dir, name="stone", seed=202, base=(0.62, 0.60, 0.56), mortar=(0.30, 0.29, 0.27),
              rows=4, cols=3, size=512):
    rng = np.random.default_rng(seed)
    row_h = size / rows
    col_w = size / cols
    alb = np.zeros((size, size, 3), dtype=np.float64)
    hmap = np.zeros((size, size), dtype=np.float64)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    for r in range(rows):
        off = (col_w * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = c * col_w + off
            x1 = x0 + col_w
            y0 = r * row_h
            y1 = y0 + row_h
            # 单元内局部坐标
            lx = np.minimum(xx - x0, x1 - xx)
            ly = np.minimum(yy - y0, y1 - yy)
            inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            if not inside.any():
                continue
            edge = np.minimum(lx, ly)
            bevel = np.clip(edge / 14.0, 0.0, 1.0)
            tone = rng.uniform(0.86, 1.10)
            warm = rng.uniform(-0.03, 0.03)
            col = np.array([base[0] + warm, base[1] + warm * 0.6, base[2]])
            col = np.clip(col * tone, 0, 1)
            alb = np.where(inside[..., None], col[None, None, :], alb)
            hmap = np.where(inside, 0.45 + 0.55 * bevel, hmap)
    mortar_mask = hmap < 0.2
    alb = np.where(mortar_mask[..., None], np.array(mortar)[None, None, :], alb)
    n = fbm(size, 1, 4, rng, fx=24, fy=24)
    hmap = hmap * (0.8 + 0.2 * n)
    alb = alb * (0.86 + 0.24 * n[..., None])
    rough = np.clip(0.92 - 0.14 * hmap + 0.08 * n, 0.0, 1.0)
    save_pbr_set(out_dir, name, hmap, alb, rough, normal_strength=5.0)


def gen_wood(out_dir, name="wood", seed=303, base=(0.50, 0.34, 0.19), planks=6, dark=(0.20, 0.12, 0.06)):
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    ph = size / planks
    plank_idx = np.floor(yy / ph).astype(int) % planks
    local_y = yy % ph
    gap = np.minimum(local_y, ph - local_y)
    gap_mask = np.clip(gap / 5.0, 0.0, 1.0)  # 0 = 缝
    # 木纹：沿 u 方向拉长
    grain = fbm(size, 1, 4, rng, fx=3, fy=26)
    wave = 0.5 + 0.5 * np.sin((yy * 0.09 + grain * 5.0) * 2.0)
    g = 0.55 * grain + 0.45 * wave
    tones = np.array([0.84, 0.95, 1.05, 0.90, 1.0, 0.88])[:planks][plank_idx % min(planks, 6)]
    alb = np.zeros((size, size, 3), dtype=np.float64)
    b = np.array(base)
    for k in range(3):
        alb[..., k] = b[k] * tones * (0.78 + 0.34 * g)
    # 拼缝
    alb = alb * gap_mask[..., None] + np.array(dark)[None, None, :] * (1.0 - gap_mask[..., None])
    hmap = (0.35 + 0.45 * g) * gap_mask
    rough = np.clip(0.78 - 0.12 * g + 0.12 * (1.0 - gap_mask), 0.0, 1.0)
    save_pbr_set(out_dir, name, hmap, alb, rough, normal_strength=3.5)


def gen_roof_tiles(out_dir, name="roof_tile", seed=404, base=(0.64, 0.25, 0.16), rows=8, cols=8):
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    rh = size / rows
    cw = size / cols
    alb = np.zeros((size, size, 3), dtype=np.float64)
    hmap = np.zeros((size, size), dtype=np.float64)
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = c * cw + off
            x1 = x0 + cw
            y0 = r * rh
            y1 = y0 + rh
            inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            if not inside.any():
                continue
            lx = xx - x0
            ly = yy - y0
            # 圆底瓦片：底部两角削圆
            corner_r = cw * 0.30
            dx = np.maximum(0.0, np.maximum(corner_r - lx, lx - (cw - corner_r)))
            dy = np.maximum(0.0, ly - (rh - corner_r))
            dist = np.sqrt(dx * dx + dy * dy)
            shape = np.clip(1.0 - (dist - corner_r) / 4.0, 0.0, 1.0) * np.clip(np.minimum(lx, cw - lx) / 3.0, 0, 1)
            tone = rng.uniform(0.80, 1.14)
            warm = rng.uniform(-0.05, 0.05)
            col = np.array([base[0] + warm, base[1] + warm * 0.5, base[2] + warm * 0.3]) * tone
            # 瓦片下沿略暗，上沿略亮
            lip = np.clip(ly / rh, 0.0, 1.0)
            col = col[None, None, :] * (1.12 - 0.26 * lip)[..., None]
            alb = np.where((inside & (shape > 0.5))[..., None], col, alb)
            hm = (0.25 + 0.75 * np.clip(ly / rh * 1.6, 0.0, 1.0)) * shape
            hmap = np.where(inside, np.maximum(hmap, hm), hmap)
    gap_mask = hmap < 0.15
    alb = np.where(gap_mask[..., None], np.array([0.16, 0.07, 0.05])[None, None, :], alb)
    n = fbm(size, 1, 4, rng, fx=20, fy=20)
    alb = alb * (0.88 + 0.22 * n[..., None])
    hmap = hmap * (0.82 + 0.18 * n)
    rough = np.clip(0.82 - 0.10 * hmap + 0.10 * n, 0.0, 1.0)
    save_pbr_set(out_dir, name, hmap, alb, rough, normal_strength=6.0)


def gen_brick(out_dir, name="brick", seed=505, base=(0.56, 0.27, 0.20), mortar=(0.66, 0.62, 0.55), rows=10, cols=5):
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    rh = size / rows
    cw = size / cols
    alb = np.zeros((size, size, 3), dtype=np.float64)
    hmap = np.zeros((size, size), dtype=np.float64)
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = c * cw + off
            x1 = x0 + cw
            y0 = r * rh
            y1 = y0 + rh
            lx = np.minimum(xx - x0, x1 - xx)
            ly = np.minimum(yy - y0, y1 - yy)
            inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            if not inside.any():
                continue
            edge = np.minimum(lx, ly)
            bevel = np.clip(edge / 3.5, 0.0, 1.0)
            tone = rng.uniform(0.82, 1.15)
            warm = rng.uniform(-0.04, 0.04)
            col = np.array([base[0] + warm, base[1] + warm * 0.6, base[2] + warm * 0.4]) * tone
            alb = np.where(inside[..., None], col[None, None, :], alb)
            hmap = np.where(inside, 0.35 + 0.65 * bevel, hmap)
    mortar_mask = hmap < 0.25
    alb = np.where(mortar_mask[..., None], np.array(mortar)[None, None, :], alb)
    n = fbm(size, 1, 4, rng, fx=28, fy=28)
    alb = alb * (0.86 + 0.24 * n[..., None])
    rough = np.clip(0.90 - 0.10 * hmap + 0.08 * n, 0.0, 1.0)
    save_pbr_set(out_dir, name, hmap, alb, rough, normal_strength=4.5)


# ===========================================================================
# 各树木贴图
# ===========================================================================
GREEN_OAK = ((38, 86, 34), (104, 152, 54))
GREEN_FRUIT = ((30, 78, 32), (84, 140, 50))
GREEN_BLOSSOM = ((44, 98, 40), (118, 168, 62))
GREEN_AUTUMN = ((150, 78, 26), (214, 150, 44))


def gen_tree_textures(slug):
    out_dir = ensure_dir(os.path.join(TREE_ROOT, TREE_FOLDERS[slug], "textures"))
    if slug == "oak":
        rng = random.Random(11)
        cells = [draw_leaf_cluster_cell(rng, GREEN_OAK, count=8, scale=1.0),
                 draw_leaf_cluster_cell(rng, GREEN_OAK, count=7, scale=0.94),
                 draw_leaf_cluster_cell(rng, GREEN_OAK, count=9, scale=0.90),
                 draw_leaf_cluster_cell(rng, GREEN_OAK, count=6, scale=0.82)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_oak_albedo.png"))
        gen_bark(out_dir, seed=21, dark=(0.14, 0.10, 0.07), light=(0.44, 0.34, 0.24), moss_amt=0.24)
    elif slug == "fir":
        rng = random.Random(22)
        cells = [draw_fir_cell(rng), draw_fir_cell(rng), draw_fir_cell(rng), draw_fir_cell(rng)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_fir_albedo.png"))
        gen_bark(out_dir, seed=23, dark=(0.13, 0.09, 0.07), light=(0.40, 0.29, 0.22), moss_amt=0.18, ridge_freq=(18, 2))
    elif slug == "blossom":
        rng = random.Random(33)
        cells = [draw_blossom_cell(rng, GREEN_BLOSSOM), draw_blossom_cell(rng, GREEN_BLOSSOM),
                 draw_blossom_cell(rng, GREEN_BLOSSOM), draw_leaf_cluster_cell(rng, GREEN_BLOSSOM, count=8, scale=0.95)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_blossom_albedo.png"))
        rng2 = random.Random(34)
        cells_g = [draw_leaf_cluster_cell(rng2, GREEN_BLOSSOM, count=8, scale=1.0),
                   draw_leaf_cluster_cell(rng2, GREEN_BLOSSOM, count=7, scale=0.92),
                   draw_leaf_cluster_cell(rng2, GREEN_BLOSSOM, count=9, scale=0.88),
                   draw_leaf_cluster_cell(rng2, GREEN_BLOSSOM, count=7, scale=0.84)]
        save_img(compose_atlas(cells_g), os.path.join(out_dir, "leaf_blossom_green_albedo.png"))
        gen_bark(out_dir, seed=35, dark=(0.15, 0.10, 0.09), light=(0.40, 0.29, 0.25), moss_amt=0.10, ridge_freq=(30, 4))
    elif slug == "fruit":
        rng = random.Random(44)
        cells = [draw_leaf_cluster_cell(rng, GREEN_FRUIT, count=9, scale=1.0),
                 draw_leaf_cluster_cell(rng, GREEN_FRUIT, count=8, scale=0.95),
                 draw_leaf_cluster_cell(rng, GREEN_FRUIT, count=10, scale=0.90),
                 draw_leaf_cluster_cell(rng, GREEN_FRUIT, count=7, scale=0.84)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_fruit_albedo.png"))
        gen_bark(out_dir, seed=45, dark=(0.17, 0.12, 0.08), light=(0.46, 0.35, 0.24), moss_amt=0.20)
    else:
        raise SystemExit("unknown tree slug: " + slug)


def gen_building_textures():
    out_dir = ensure_dir(BUILD_TEX)
    gen_plaster(out_dir)
    gen_stone(out_dir, "stone", seed=202)
    gen_wood(out_dir, "wood", seed=303, base=(0.52, 0.36, 0.20), planks=6)
    gen_wood(out_dir, "wood_dark", seed=313, base=(0.30, 0.20, 0.12), planks=5, dark=(0.10, 0.06, 0.03))
    gen_roof_tiles(out_dir, "roof_tile", seed=404)
    gen_brick(out_dir, "brick", seed=505)


# ===========================================================================
# 02_花草灌木 / 03_岩石山体 贴图
# ===========================================================================
PLANT_ROOT = os.path.join(SCENE_ROOT, "02_花草灌木")
ROCK_ROOT = os.path.join(SCENE_ROOT, "03_岩石山体")

PLANT_FOLDERS = {
    "shrub": "01_灌木_shrub",
    "grass_clump": "02_草丛_grass_clump",
    "flower_patch": "03_花丛_flower_patch",
}

GREEN_SHRUB = ((30, 76, 32), (88, 140, 50))
GREEN_GRASS = ((52, 104, 38), (138, 182, 66))
GREEN_GRASS_DRY = ((126, 112, 52), (186, 168, 86))


def draw_blade(draw, rng, bx, base_y, h, lean, w0, palette, vein=True):
    """一根草叶：从 (bx, base_y) 向上弯曲的锥形带。"""
    p0 = (bx, base_y)
    p1 = (bx + lean * 0.35, base_y - h * 0.55)
    p2 = (bx + lean, base_y - h)
    pts = bezier2(p0, p1, p2, 10)
    left, right = [], []
    n = len(pts)
    for k, (x, y) in enumerate(pts):
        t = k / (n - 1)
        w = w0 * (1.0 - 0.86 * t) * (0.55 + 0.45 * min(1.0, t * 5.0))
        a = pts[max(0, k - 1)]
        b = pts[min(n - 1, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        left.append((x + nx * w * 0.5, y + ny * w * 0.5))
        right.append((x - nx * w * 0.5, y - ny * w * 0.5))
    poly = left + list(reversed(right))
    c = mix(palette[0], palette[1], rng.uniform(0.1, 0.95))
    draw.polygon(poly, fill=c)
    if vein and rng.random() < 0.55:
        draw.line(pts[1:-1], fill=mix(c, (232, 242, 196), 0.22), width=max(1, int(1.6 * SS)))


def draw_grass_tuft(draw, rng, palette, blades=16, scale=1.0, lean_spread=0.42, width_scale=1.0):
    S = 512 * SS
    cx = S * 0.5
    base_y = S * 0.985
    # 后排先画、前排后画，形成层次
    order = list(range(blades))
    rng.shuffle(order)
    for i in order:
        bx = cx + rng.uniform(-0.11, 0.11) * S
        h = rng.uniform(0.55, 0.93) * S * scale
        lean = rng.uniform(-lean_spread, lean_spread) * S
        w0 = rng.uniform(11, 17) * SS * width_scale
        draw_blade(draw, rng, bx, base_y, h, lean, w0, palette)


def draw_grass_cell(rng, palette, blades=16, scale=1.0):
    layer, draw = cell_draw()
    draw_grass_tuft(draw, rng, palette, blades=blades, scale=scale)
    return finish_cell(layer)


def draw_flower_head(draw, cx, cy, rng, radius, petal, petal_hi, center_col=(250, 214, 112)):
    n = 5 if rng.random() < 0.65 else 6
    base_ang = rng.uniform(0, math.tau)
    for i in range(n):
        a = base_ang + i * math.tau / n
        px = cx + math.cos(a) * radius * 0.60
        py = cy + math.sin(a) * radius * 0.60
        rw, rh = radius * 0.68, radius * 0.52
        pts = []
        for k in range(14):
            t = k / 14.0 * math.tau
            x = math.cos(t) * rw
            y = math.sin(t) * rh
            if math.cos(t) > 0.55:
                x *= 0.88
            pts.append((px + x * math.cos(a) - y * math.sin(a), py + x * math.sin(a) + y * math.cos(a)))
        draw.polygon(pts, fill=petal)
        inner = [(px + (p[0] - px) * 0.6, py + (p[1] - py) * 0.6) for p in pts]
        draw.polygon(inner, fill=petal_hi)
    draw.ellipse([cx - radius * 0.24, cy - radius * 0.24, cx + radius * 0.24, cy + radius * 0.24], fill=center_col)


def draw_flower_clump(draw, rng, petal, petal_hi, flower_count=5, scale=1.0):
    S = 512 * SS
    cx = S * 0.5
    base_y = S * 0.98
    # 底层叶丛
    for i in range(11):
        bx = cx + rng.uniform(-0.14, 0.14) * S
        h = rng.uniform(0.30, 0.58) * S * scale
        lean = rng.uniform(-0.40, 0.40) * S
        w0 = rng.uniform(18, 28) * SS
        draw_blade(draw, rng, bx, base_y, h, lean, w0, GREEN_GRASS)
    # 花茎与花头
    for k in range(flower_count):
        sx = cx + rng.uniform(-0.15, 0.15) * S
        h = rng.uniform(0.55, 0.84) * S * scale
        lean = rng.uniform(-0.22, 0.22) * S
        stem = bezier2((sx, base_y), (sx + lean * 0.4, base_y - h * 0.55), (sx + lean, base_y - h), 10)
        draw_twig(draw, stem, 7 * SS, 3 * SS, (58, 100, 44))
        fx, fy = stem[-1]
        fy = min(fy, S * 0.86)
        draw_flower_head(draw, fx, fy, rng, rng.uniform(36, 48) * SS, petal, petal_hi)


def draw_flower_cell(rng, petal, petal_hi, flower_count=5, scale=1.0):
    layer, draw = cell_draw()
    draw_flower_clump(draw, rng, petal, petal_hi, flower_count=flower_count, scale=scale)
    return finish_cell(layer)


def draw_leafy_tuft_cell(rng, scale=1.0):
    layer, draw = cell_draw()
    draw_grass_tuft(draw, rng, GREEN_SHRUB, blades=12, scale=0.82 * scale, lean_spread=0.36, width_scale=2.0)
    return finish_cell(layer)


def draw_bush_tuft_cell(rng, palette, leaf_count=10, scale=1.0):
    """灌木叶簇：无长枝干，叶片从底部呈扇形密铺，整张卡片填满叶片。"""
    layer, draw = cell_draw()
    S = 512 * SS
    cx = S * 0.5
    base_y = S * 0.93
    base, tip = palette
    order = list(range(leaf_count))
    rng.shuffle(order)
    for k in order:
        ang = lerp(-0.85, 0.85, (k + 0.5) / leaf_count) + rng.uniform(-0.10, 0.10)
        length = rng.uniform(230, 300) * SS * scale * (1.0 - 0.16 * abs(ang))
        width = length * rng.uniform(0.54, 0.66)
        cb = mix(base, (base[0] * 0.82, base[1] * 0.86, base[2] * 0.82), rng.uniform(0, 0.5))
        ct = mix(tip, (tip[0] * 1.04, tip[1] * 1.04, tip[2] * 0.92), rng.uniform(0, 0.4))
        bx = cx + rng.uniform(-42, 42) * SS
        by = base_y + rng.uniform(-18, 12) * SS
        draw_leaf(draw, bx, by, length, width, ang, cb, ct)
    return finish_cell(layer)


def gen_rock_textures():
    out_dir = ensure_dir(os.path.join(ROCK_ROOT, "_共享", "textures"))
    size = 512
    rng = np.random.default_rng(606)
    base_n = fbm(size, 1, 5, rng, fx=6, fy=6)
    cracks_n = fbm(size, 1, 4, rng, fx=8, fy=8)
    cracks = 1.0 - np.abs(2.0 * cracks_n - 1.0)
    cracks = cracks ** 6.0
    fine = fbm(size, 1, 3, rng, fx=48, fy=48)
    h = 0.60 * base_n + 0.30 * fine - 0.24 * cracks
    h = normalize01(h)
    dark = np.array([0.25, 0.25, 0.26])
    light = np.array([0.47, 0.46, 0.43])
    alb = dark[None, None, :] + (light - dark)[None, None, :] * (h[..., None] ** 1.15)
    # 苔藓斑块
    m = fbm(size, 1, 3, rng, fx=4, fy=4)
    m = np.clip((m - 0.58) * 3.4, 0.0, 1.0) * (0.4 + 0.6 * h)
    moss_col = np.array([0.20, 0.30, 0.13])
    alb = alb * (1.0 - m[..., None] * 0.60) + moss_col[None, None, :] * (m[..., None] * 0.60)
    # 裂隙压暗
    alb = alb * (1.0 - 0.26 * (cracks[..., None] ** 1.3))
    rough = np.clip(0.90 - 0.14 * h + 0.08 * fine, 0.0, 1.0)
    save_pbr_set(out_dir, "rock", h, alb, rough, normal_strength=7.0)


def gen_plant_textures(slug):
    out_dir = ensure_dir(os.path.join(PLANT_ROOT, PLANT_FOLDERS[slug], "textures"))
    if slug == "shrub":
        rng = random.Random(51)
        cells = [draw_bush_tuft_cell(rng, GREEN_SHRUB, leaf_count=10, scale=1.02),
                 draw_bush_tuft_cell(rng, GREEN_SHRUB, leaf_count=11, scale=0.98),
                 draw_bush_tuft_cell(rng, GREEN_SHRUB, leaf_count=9, scale=1.00),
                 draw_bush_tuft_cell(rng, GREEN_SHRUB, leaf_count=12, scale=0.94)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_shrub_albedo.png"))
    elif slug == "grass_clump":
        rng = random.Random(52)
        cells = [draw_grass_cell(rng, GREEN_GRASS, blades=16, scale=1.0),
                 draw_grass_cell(rng, GREEN_GRASS, blades=14, scale=0.94),
                 draw_grass_cell(rng, GREEN_GRASS, blades=18, scale=0.90),
                 draw_grass_cell(rng, GREEN_GRASS, blades=12, scale=0.86)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_grass_albedo.png"))
    elif slug == "flower_patch":
        rng = random.Random(53)
        red = ((226, 62, 56), (250, 150, 132))
        yel = ((240, 186, 46), (252, 228, 130))
        wht = ((238, 232, 222), (255, 252, 246))
        cells = [draw_flower_cell(rng, red[0], red[1], flower_count=5, scale=1.0),
                 draw_flower_cell(rng, yel[0], yel[1], flower_count=5, scale=0.96),
                 draw_flower_cell(rng, wht[0], wht[1], flower_count=4, scale=0.92),
                 draw_leafy_tuft_cell(rng, scale=1.0)]
        save_img(compose_atlas(cells), os.path.join(out_dir, "leaf_flower_albedo.png"))
    else:
        raise SystemExit("unknown plant slug: " + slug)


def main():
    argv = sys.argv[1:]
    do_trees = "--trees" in argv or "--all" in argv
    do_buildings = "--buildings" in argv or "--all" in argv
    do_plants = "--plants" in argv or "--all" in argv
    do_rocks = "--rocks" in argv or "--all" in argv
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    if only:
        for slug in only:
            if slug in ("oak", "fir", "blossom", "fruit"):
                print("[tree]", slug)
                gen_tree_textures(slug)
            elif slug in PLANT_FOLDERS:
                print("[plant]", slug)
                gen_plant_textures(slug)
            elif slug == "rock":
                print("[rock]")
                gen_rock_textures()
            else:
                print("skip unknown:", slug)
        if "--buildings" in argv:
            print("[buildings]")
            gen_building_textures()
        return
    if do_trees:
        for slug in ("oak", "fir", "blossom", "fruit"):
            print("[tree]", slug)
            gen_tree_textures(slug)
    if do_plants:
        for slug in PLANT_FOLDERS:
            print("[plant]", slug)
            gen_plant_textures(slug)
    if do_rocks:
        print("[rock]")
        gen_rock_textures()
    if do_buildings:
        print("[buildings]")
        gen_building_textures()


if __name__ == "__main__":
    main()
