#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_textures_public — 生成 05_公共建筑 共享贴图（V1.0 明亮自然风格化 3D 皮肤，512² 可平铺）。

用系统 Python + Pillow/numpy 运行（不依赖 Blender）：
    python gen_textures_public.py

风格：Bright Natural Stylized 3D —— 干净明亮的大色块、柔和手绘感渐变、低噪点、无污渍脏旧；
屋瓦/板材/砖石带柔和倒角与浅色缝线，粗糙度按材质设定（漆瓦偏光、石木偏哑）。

输出（05_公共建筑/_共享/textures/）：
  plaster / plaster_white / stone / stone_dark / wood / wood_dark / brick / brick_yellow
  roof_teal / roof_slate / roof_red / roof_red_grid / roof_blue_grid / roof_gold_ribbed
  siding_white / paving
"""
import os
import sys

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_textures as gt

PUBLIC_TEX = os.path.join(gt.SCENE_ROOT, "05_公共建筑", "_共享", "textures")


def _mix(a, b, t):
    a = np.array(a, dtype=np.float64)
    b = np.array(b, dtype=np.float64)
    return a[None, None, :] * (1.0 - t[..., None]) + b[None, None, :] * t[..., None]


def _save(out_dir, name, h, alb, rough, normal_strength):
    gt.save_pbr_set(out_dir, name, h, np.clip(alb, 0.0, 1.0), np.clip(rough, 0.0, 1.0), normal_strength)


def gen_plaster(out_dir, name, seed, base, tint_b, amp=0.5):
    """柔和灰泥：低频手绘感明暗 + 极轻微笔触，无污渍。"""
    size = 512
    rng = np.random.default_rng(seed)
    low = gt.fbm(size, 1, 2, rng, fx=3, fy=3)
    mid = gt.fbm(size, 1, 2, rng, fx=9, fy=9)
    fine = gt.fbm(size, 1, 2, rng, fx=40, fy=40)
    t = np.clip(0.60 * low + 0.30 * mid + 0.10 * fine, 0.0, 1.0)
    alb = _mix(base, tint_b, t * amp) * (0.985 + 0.03 * fine[..., None])
    h = 0.5 * low + 0.5 * mid
    rough = np.full((size, size), 0.82) + 0.04 * (low - 0.5)
    _save(out_dir, name, h, alb, rough, 0.6)


def gen_grid_tiles(out_dir, name, seed, base, grout, n=12, tone_var=0.05, rough_base=0.52, normal_strength=3.2, tile_back=None):
    """圆润方格瓦/铺砖：干净色块 + 浅色缝 + 柔和高光倒角。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    tw = size / float(n)
    ix = np.floor(xx / tw).astype(int) % n
    iy = np.floor(yy / tw).astype(int) % n
    lx = xx - np.floor(xx / tw) * tw
    ly = yy - np.floor(yy / tw) * tw
    edge = np.minimum(np.minimum(lx, tw - lx), np.minimum(ly, tw - ly))
    # 圆角方瓦（更柔和的手绘瓦片）
    crad = tw * 0.26
    dx = np.maximum(0.0, np.maximum(crad - lx, lx - (tw - crad)))
    dy = np.maximum(0.0, np.maximum(crad - ly, ly - (tw - crad)))
    shape = np.clip(1.0 - (np.sqrt(dx * dx + dy * dy) - crad) / 3.0, 0.0, 1.0) * np.clip(edge / 3.0, 0.0, 1.0)
    tones = rng.uniform(1.0 - tone_var, 1.0 + tone_var, (n, n))
    tone = tones[iy, ix]
    bevel = np.clip(edge / (tw * 0.30), 0.0, 1.0)
    # 左上略亮 / 右下略暗的柔和手绘高光
    grad = 1.0 + 0.06 * ((1.0 - ly / tw) - 0.5) + 0.03 * ((1.0 - lx / tw) - 0.5)
    b = np.array(base, dtype=np.float64)
    col = b[None, None, :] * tone[..., None] * grad[..., None] * (0.93 + 0.11 * bevel[..., None])
    g = np.array(grout, dtype=np.float64)
    alb = col * shape[..., None] + g[None, None, :] * (1.0 - shape[..., None])
    if tile_back is not None:
        # 缝底暗色只在形状完全缺失处（圆角外）露出一点层次
        tb = np.array(tile_back, dtype=np.float64)
        alb = np.where((shape < 0.05)[..., None], tb[None, None, :], alb)
    hmap = shape * (0.40 + 0.60 * bevel)
    rough = rough_base + 0.12 * (1.0 - shape) + 0.03 * np.sin(lx * 0.05 + ly * 0.03) * 0.0
    _save(out_dir, name, hmap, alb, np.broadcast_to(rough, (size, size)), normal_strength)


def gen_ribbed_roof(out_dir, name, seed, base, hi, groove, rows=14, cols=8, rough_base=0.50, normal_strength=3.6):
    """金色横纹屋面：明亮暖金瓦棱 + 柔和高光带 + 浅竖缝。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    rh = size / float(rows)
    cw = size / float(cols)
    ly = (yy % rh) / rh
    lx = (xx % cw) / cw
    row = np.floor(yy / rh).astype(int) % rows
    ci = np.floor(xx / cw).astype(int) % cols
    tones = rng.uniform(0.97, 1.04, (rows, cols))
    tone = tones[row, ci]
    # 每条瓦棱：上沿亮、中段渐变、下沿压一道柔和阴影线
    ridge = 0.86 + 0.24 * ly - 0.20 * np.clip(1.0 - ly / 0.16, 0.0, 1.0)
    seam = 1.0 - 0.10 * np.clip(1.0 - np.minimum(lx, 1.0 - lx) / 0.05, 0.0, 1.0)
    b = np.array(base, dtype=np.float64)
    h_ = np.array(hi, dtype=np.float64)
    g_ = np.array(groove, dtype=np.float64)
    col = b[None, None, :] * tone[..., None] * ridge[..., None] * seam[..., None]
    # 高光带（每条瓦棱顶部）
    hlt = np.clip(1.0 - np.abs(ly - 0.30) / 0.22, 0.0, 1.0) * 0.55
    col = col * (1.0 - hlt[..., None]) + h_[None, None, :] * tone[..., None] * hlt[..., None]
    # 瓦棱下沿阴影随 (1-ly) 渐暗
    col = col * (0.92 + 0.10 * ly[..., None])
    hmap = ly * (1.0 - 0.15 * np.clip(1.0 - np.minimum(lx, 1.0 - lx) / 0.05, 0.0, 1.0))
    rough = rough_base + 0.10 * (1.0 - ly) + 0.04 * np.clip(1.0 - np.minimum(lx, 1.0 - lx) / 0.05, 0.0, 1.0)
    _save(out_dir, name, hmap, col, rough, normal_strength)


def gen_siding(out_dir, name, seed, base, groove, rows=12, rough_base=0.68, normal_strength=2.0):
    """浅蓝白横向板材墙：干净明亮 + 柔和板缝。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    rh = size / float(rows)
    ly = (yy % rh) / rh
    row = np.floor(yy / rh).astype(int) % rows
    tones = rng.uniform(0.985, 1.015, rows)
    tone = tones[row]
    # 板缝：细柔的阴影线（不是脏黑线）
    seam = np.clip(1.0 - np.exp(-np.minimum(ly, 1.0 - ly) / 0.055), 0.0, 1.0)
    vj = np.clip(1.0 - np.exp(-np.minimum(xx % 256.0, 256.0 - (xx % 256.0)) / 1.6), 0.0, 1.0)
    mask = np.minimum(seam, vj)
    b = np.array(base, dtype=np.float64)
    g = np.array(groove, dtype=np.float64)
    col = b[None, None, :] * tone[..., None] * (0.955 + 0.045 * ly[..., None])
    alb = g[None, None, :] * (1.0 - mask[..., None]) + col * mask[..., None]
    hmap = mask
    _save(out_dir, name, hmap, alb, np.broadcast_to(rough_base, (size, size)), normal_strength)


def gen_brick(out_dir, name, seed, base, mortar, rows=12, cols=6, tone_var=0.06, rough_base=0.76, normal_strength=2.6):
    """风格化砖墙：圆润砖块 + 明亮浅色灰缝。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    rh = size / float(rows)
    cw = size / float(cols)
    row = np.floor(yy / rh).astype(int) % rows
    off = np.where(row % 2 == 1, cw * 0.5, 0.0)
    xs = (xx + off) % size
    ci = np.floor(xs / cw).astype(int) % cols
    lx = xs - np.floor(xs / cw) * cw
    ly = yy - np.floor(yy / rh) * rh
    edge = np.minimum(np.minimum(lx, cw - lx), np.minimum(ly, rh - ly))
    mask = np.clip(edge / 4.5, 0.0, 1.0)
    tones = rng.uniform(1.0 - tone_var, 1.0 + tone_var, (rows, cols))
    tone = tones[row, ci]
    bevel = np.clip(edge / (min(rh, cw) * 0.28), 0.0, 1.0)
    b = np.array(base, dtype=np.float64)
    col = b[None, None, :] * tone[..., None] * (0.93 + 0.11 * bevel[..., None]) * (0.97 + 0.05 * ly[..., None] / rh)
    m = np.array(mortar, dtype=np.float64)
    alb = m[None, None, :] * (1.0 - mask[..., None]) + col * mask[..., None]
    hmap = mask * (0.4 + 0.6 * bevel)
    _save(out_dir, name, hmap, alb, np.broadcast_to(rough_base, (size, size)), normal_strength)


def gen_stone(out_dir, name, seed, base, mortar, rows=4, cols=3, tone_var=0.05, rough_base=0.80, normal_strength=3.0):
    """风格化石砌：大块圆润石砖 + 干净浅缝。"""
    size = 512
    rng = np.random.default_rng(seed)
    row_h = size / float(rows)
    col_w = size / float(cols)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    alb = np.zeros((size, size, 3), dtype=np.float64)
    hmap = np.zeros((size, size), dtype=np.float64)
    b = np.array(base, dtype=np.float64)
    m = np.array(mortar, dtype=np.float64)
    for r in range(rows):
        off = (col_w * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = c * col_w + off
            x1 = x0 + col_w
            y0 = r * row_h
            y1 = y0 + row_h
            inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            if not inside.any():
                continue
            lx = xx - x0
            ly = yy - y0
            # 圆角石块的边缘距离
            cr = min(col_w, row_h) * 0.16
            dx = np.maximum(0.0, np.maximum(cr - lx, lx - (col_w - cr)))
            dy = np.maximum(0.0, np.maximum(cr - ly, ly - (row_h - cr)))
            shape = np.clip(1.0 - (np.sqrt(dx * dx + dy * dy) - cr) / 4.0, 0.0, 1.0)
            shape *= np.clip(np.minimum(np.minimum(lx, col_w - lx), np.minimum(ly, row_h - ly)) / 3.0, 0.0, 1.0)
            tone = rng.uniform(1.0 - tone_var, 1.0 + tone_var)
            warm = rng.uniform(-0.015, 0.015)
            col = np.clip(b + np.array([warm, warm * 0.5, warm * 0.3]), 0.0, 1.0) * tone
            bevel = np.clip(np.minimum(np.minimum(lx, col_w - lx), np.minimum(ly, row_h - ly)) / (min(col_w, row_h) * 0.30), 0.0, 1.0)
            col = col[None, None, :] * (0.93 + 0.11 * bevel[..., None])
            alb = np.where(inside[..., None], shape[..., None] * col + (1.0 - shape[..., None]) * m[None, None, :], alb)
            hmap = np.where(inside, np.maximum(hmap, shape * (0.40 + 0.60 * bevel)), hmap)
    rough = rough_base - 0.08 * hmap
    _save(out_dir, name, hmap, alb, rough, normal_strength)


def gen_wood(out_dir, name, seed, base, seam, planks=6, rough_base=0.70, normal_strength=2.4):
    """风格化木板：暖色干净木板 + 柔和木纹线。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    ph = size / float(planks)
    pidx = np.floor(yy / ph).astype(int) % planks
    ly = yy % ph
    gap = np.clip(np.minimum(ly, ph - ly) / 3.5, 0.0, 1.0)
    tones = np.array([0.95, 1.04, 0.90, 1.00, 0.93, 1.02, 0.97])[:planks][pidx % min(planks, 7)]
    # 柔和木纹：两道细波纹（低对比度）
    wave1 = 0.5 + 0.5 * np.sin(yy * 0.10 + np.sin(xx * 0.018) * 2.2)
    wave2 = 0.5 + 0.5 * np.sin(yy * 0.045 + 1.7 + np.sin(xx * 0.011) * 1.6)
    grain = 0.55 * wave1 + 0.45 * wave2
    b = np.array(base, dtype=np.float64)
    s = np.array(seam, dtype=np.float64)
    alb = b[None, None, :] * tones[..., None] * (0.93 + 0.12 * grain[..., None])
    alb = alb * gap[..., None] + s[None, None, :] * (1.0 - gap[..., None])
    hmap = (0.45 + 0.40 * grain) * gap
    rough = rough_base - 0.06 * grain + 0.06 * (1.0 - gap)
    _save(out_dir, name, hmap, alb, rough, normal_strength)


def gen_public_textures():
    out_dir = gt.ensure_dir(PUBLIC_TEX)
    # —— 灰泥墙（暖象牙 / 纯白）——
    gen_plaster(out_dir, "plaster", 101, (0.955, 0.925, 0.840), (0.92, 0.88, 0.76), 0.45)
    gen_plaster(out_dir, "plaster_white", 111, (0.985, 0.985, 0.975), (0.94, 0.955, 0.965), 0.40)
    # —— 石砌（浅暖石 / 冷蓝灰石）——
    gen_stone(out_dir, "stone", 212, base=(0.74, 0.72, 0.66), mortar=(0.55, 0.54, 0.50), rows=4, cols=3)
    gen_stone(out_dir, "stone_dark", 222, base=(0.42, 0.46, 0.57), mortar=(0.29, 0.33, 0.44), rows=4, cols=3, rough_base=0.78)
    # —— 木 / 砖 ——
    gen_wood(out_dir, "wood", 303, base=(0.70, 0.49, 0.28), seam=(0.45, 0.30, 0.17), planks=6)
    gen_wood(out_dir, "wood_dark", 313, base=(0.46, 0.31, 0.20), seam=(0.27, 0.17, 0.11), planks=5, rough_base=0.68)
    gen_brick(out_dir, "brick", 515, base=(0.85, 0.38, 0.28), mortar=(0.96, 0.90, 0.80), rows=12, cols=6)
    gen_brick(out_dir, "brick_yellow", 525, base=(0.93, 0.82, 0.48), mortar=(0.985, 0.95, 0.82), rows=12, cols=6)
    # —— 屋顶格瓦（P.C 红橙 / 商店天蓝 / 备用青瓦、岩瓦、红瓦）——
    gen_grid_tiles(out_dir, "roof_red_grid", 441, base=(0.82, 0.28, 0.20), grout=(0.95, 0.48, 0.32), n=12,
                   tone_var=0.06, rough_base=0.50, normal_strength=3.2)
    gen_grid_tiles(out_dir, "roof_blue_grid", 442, base=(0.22, 0.48, 0.84), grout=(0.50, 0.72, 0.95), n=12,
                   tone_var=0.06, rough_base=0.50, normal_strength=3.2)
    gen_grid_tiles(out_dir, "roof_teal", 414, base=(0.16, 0.50, 0.54), grout=(0.36, 0.68, 0.70), n=12,
                   tone_var=0.05, rough_base=0.52, normal_strength=3.0)
    gen_grid_tiles(out_dir, "roof_slate", 424, base=(0.38, 0.42, 0.52), grout=(0.56, 0.60, 0.70), n=12,
                   tone_var=0.05, rough_base=0.52, normal_strength=3.0)
    gen_grid_tiles(out_dir, "roof_red", 434, base=(0.90, 0.36, 0.28), grout=(0.99, 0.60, 0.44), n=12,
                   tone_var=0.05, rough_base=0.52, normal_strength=3.0)
    # —— 道馆金色横纹屋顶 ——
    gen_ribbed_roof(out_dir, "roof_gold_ribbed", 444, base=(0.82, 0.60, 0.20), hi=(0.96, 0.80, 0.36), groove=(0.56, 0.40, 0.13),
                    rows=14, cols=8, rough_base=0.50, normal_strength=3.6)
    # —— 浅蓝白横向板材墙（P.C / 道馆 / 商店）——
    gen_siding(out_dir, "siding_white", 445, base=(0.87, 0.91, 0.95), groove=(0.60, 0.69, 0.82), rows=12, rough_base=0.66)
    # —— 前广场铺装（浅暖灰圆角石砖）——
    gen_grid_tiles(out_dir, "paving", 443, base=(0.74, 0.73, 0.69), grout=(0.54, 0.56, 0.60), n=8,
                   tone_var=0.06, rough_base=0.80, normal_strength=2.4)


if __name__ == "__main__":
    print("[public textures · V1.0 stylized]")
    gen_public_textures()
