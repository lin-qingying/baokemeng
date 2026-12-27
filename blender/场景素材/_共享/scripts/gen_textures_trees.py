#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_textures_trees — 生成 01_树木 贴图（V1.0 明亮自然风格化 3D 皮肤）。

输出（各树目录 textures/）：leaf_<slug>_albedo.png（花树另有 _green 版）+ bark_albedo/normal/rough.png。
风格化处理：叶片图集用更鲜明干净的绿/粉色板（提高明度与彩度、保留柔和明暗）；树皮改为干净柔和纵向纹理，
无苔藓脏斑、低噪点、偏哑光。几何/UV/四季结构不变。
"""
import math
import os
import sys

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_textures as gt

TREE_ROOT = gt.TREE_ROOT
FOLDERS = gt.TREE_FOLDERS

# 风格化叶色板（base, tip）
OAK_GREEN = ((56, 118, 46), (142, 198, 78))
FRUIT_GREEN = ((52, 114, 46), (136, 192, 76))
BLOSSOM_GREEN = ((60, 124, 48), (146, 200, 80))


def draw_fir_sprig(draw, rng):
    SS = gt.SS
    S = 512 * SS
    cx = S * 0.5
    main = gt.bezier2((cx, S * 0.965), (cx + rng.uniform(-25, 25) * SS, S * 0.55),
                      (cx + rng.uniform(-20, 20) * SS, S * 0.12), 16)
    twig_c = (104, 78, 48)
    gt.draw_twig(draw, main, 11 * SS, 3 * SS, twig_c)
    branches = []
    for k, t in enumerate((0.20, 0.36, 0.52, 0.68, 0.82)):
        idx = int(round(t * (len(main) - 1)))
        bx, by = main[idx]
        side = 1 if (k % 2 == 0) else -1
        length = S * rng.uniform(0.30, 0.42) * (1.0 - 0.38 * t)
        ex = bx + side * length * 0.94
        ey = by - length * rng.uniform(0.45, 0.65)
        sub = gt.bezier2((bx, by), (bx + side * length * 0.5, by - length * 0.12), (ex, ey), 8)
        gt.draw_twig(draw, sub, 7 * SS, 2 * SS, twig_c)
        branches.append(sub)
    c_dark = (44, 108, 56)
    c_lite = (108, 172, 88)

    def needles(pts, density=1.0):
        n = len(pts)
        for i in range(1, n):
            t = i / (n - 1)
            for _ in range(int(round(5 * density))):
                bx = pts[i][0] + rng.uniform(-7, 7) * SS
                by = pts[i][1] + rng.uniform(-7, 7) * SS
                ta = gt.tangent_angle(pts, i)
                side = 1 if rng.random() < 0.5 else -1
                ang = ta + side * rng.uniform(0.62, 0.95)
                ll = rng.uniform(40, 58) * SS * (1.0 - 0.25 * t)
                c = gt.mix(c_dark, c_lite, rng.uniform(0.15, 0.90))
                ca, sa = math.cos(ang), math.sin(ang)
                px, py = bx + ll * sa, by - ll * ca
                w = 4.4 * SS
                ox, oy = ca * w * 0.5, sa * w * 0.5
                draw.polygon([(bx + ox, by + oy), (bx - ox, by - oy), (px, py)], fill=c)

    needles(main, 1.0)
    for sub in branches:
        needles(sub, 0.95)
    top = main[-1]
    for k in range(7):
        ang = rng.uniform(-1.1, 1.1)
        ll = rng.uniform(40, 58) * SS
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = top[0] + ll * sa, top[1] - ll * ca
        draw.line([(top[0], top[1]), (px, py)], fill=gt.mix((48, 112, 58), (112, 176, 92), rng.random()),
                  width=max(2, int(4.4 * SS)))


def draw_fir_cell(rng):
    layer, draw = gt.cell_draw()
    draw_fir_sprig(draw, rng)
    return gt.finish_cell(layer)


def gen_bark_stylized(out_dir, seed, dark, light, strands=7):
    """风格化树皮：干净的纵向柔和沟纹 + 暖色渐变，无苔藓脏斑。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    band = gt.fbm(size, 1, 3, rng, fx=4, fy=2)
    fine = gt.fbm(size, 1, 3, rng, fx=12, fy=2)
    ridge = 0.5 + 0.5 * np.sin((xx / float(size)) * math.tau * strands + band * 5.0)
    h = 0.45 * band + 0.35 * ridge + 0.20 * fine
    h = gt.normalize01(h)
    d = np.array(dark, dtype=np.float64)
    l = np.array(light, dtype=np.float64)
    alb = d[None, None, :] + (l - d)[None, None, :] * (h[..., None] ** 1.15)
    # 柔和纵向高光
    hl = np.clip(ridge - 0.72, 0.0, 1.0) * 0.28
    alb = alb * (1.0 - hl[..., None]) + np.clip(alb + 0.10, 0.0, 1.0) * hl[..., None]
    rough = np.clip(0.80 - 0.06 * h, 0.0, 1.0)
    gt.save_pbr_set(out_dir, "bark", h, alb, rough, normal_strength=3.6)


def gen_tree_textures(slug):
    out_dir = gt.ensure_dir(os.path.join(TREE_ROOT, FOLDERS[slug], "textures"))
    if slug == "oak":
        rng = np.random.default_rng(211)
        cells = [gt.draw_leaf_cluster_cell(rng, OAK_GREEN, count=8, scale=1.0),
                 gt.draw_leaf_cluster_cell(rng, OAK_GREEN, count=7, scale=0.94),
                 gt.draw_leaf_cluster_cell(rng, OAK_GREEN, count=9, scale=0.90),
                 gt.draw_leaf_cluster_cell(rng, OAK_GREEN, count=6, scale=0.82)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_oak_albedo.png"))
        gen_bark_stylized(out_dir, 221, dark=(0.42, 0.30, 0.20), light=(0.67, 0.51, 0.35), strands=7)
    elif slug == "fir":
        rng = np.random.default_rng(222)
        cells = [draw_fir_cell(rng), draw_fir_cell(rng), draw_fir_cell(rng), draw_fir_cell(rng)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_fir_albedo.png"))
        gen_bark_stylized(out_dir, 223, dark=(0.36, 0.26, 0.20), light=(0.59, 0.45, 0.33), strands=9)
    elif slug == "blossom":
        rng = np.random.default_rng(233)
        cells = [gt.draw_blossom_cell(rng, BLOSSOM_GREEN), gt.draw_blossom_cell(rng, BLOSSOM_GREEN),
                 gt.draw_blossom_cell(rng, BLOSSOM_GREEN), gt.draw_leaf_cluster_cell(rng, BLOSSOM_GREEN, count=8, scale=0.95)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_blossom_albedo.png"))
        rng2 = np.random.default_rng(234)
        cells_g = [gt.draw_leaf_cluster_cell(rng2, BLOSSOM_GREEN, count=8, scale=1.0),
                   gt.draw_leaf_cluster_cell(rng2, BLOSSOM_GREEN, count=7, scale=0.92),
                   gt.draw_leaf_cluster_cell(rng2, BLOSSOM_GREEN, count=9, scale=0.88),
                   gt.draw_leaf_cluster_cell(rng2, BLOSSOM_GREEN, count=7, scale=0.84)]
        gt.save_img(gt.compose_atlas(cells_g), os.path.join(out_dir, "leaf_blossom_green_albedo.png"))
        gen_bark_stylized(out_dir, 235, dark=(0.44, 0.32, 0.28), light=(0.69, 0.53, 0.47), strands=8)
    elif slug == "fruit":
        rng = np.random.default_rng(244)
        cells = [gt.draw_leaf_cluster_cell(rng, FRUIT_GREEN, count=9, scale=1.0),
                 gt.draw_leaf_cluster_cell(rng, FRUIT_GREEN, count=8, scale=0.95),
                 gt.draw_leaf_cluster_cell(rng, FRUIT_GREEN, count=10, scale=0.90),
                 gt.draw_leaf_cluster_cell(rng, FRUIT_GREEN, count=7, scale=0.84)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_fruit_albedo.png"))
        gen_bark_stylized(out_dir, 245, dark=(0.42, 0.30, 0.20), light=(0.65, 0.49, 0.33), strands=7)
    else:
        raise SystemExit("unknown tree slug: " + slug)


if __name__ == "__main__":
    print("[tree textures · V1.0 stylized]")
    for s in ("oak", "fir", "blossom", "fruit"):
        print("[tree]", s)
        gen_tree_textures(s)
