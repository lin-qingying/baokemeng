#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_textures_residential — 生成 04_住宅建筑 共享贴图（V1.0 明亮自然风格化 3D 皮肤，512² 可平铺）。

输出（04_住宅建筑/_共享/textures/）：plaster / stone / wood / wood_dark / brick / roof_tile（各 albedo/normal/rough）。
复用 gen_textures_public.py 的风格化材质函数（只读导入），红陶瓦用同风格圆底瓦片生成。
"""
import os
import sys

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_textures_public as gp

OUT_DIR = os.path.join(gp.gt.SCENE_ROOT, "04_住宅建筑", "_共享", "textures")


def gen_roof_clay(out_dir, name="roof_tile", seed=404, base=(0.87, 0.38, 0.27), gap=(0.99, 0.62, 0.44),
                  rows=8, cols=8, rough_base=0.52, normal_strength=3.4):
    """风格化红陶圆底瓦：干净暖红 + 浅橙瓦缝 + 柔和高光。"""
    size = 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    rh = size / float(rows)
    cw = size / float(cols)
    alb = np.zeros((size, size, 3), dtype=np.float64)
    hmap = np.zeros((size, size), dtype=np.float64)
    b = np.array(base, dtype=np.float64)
    g = np.array(gap, dtype=np.float64)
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
            corner_r = cw * 0.30
            dx = np.maximum(0.0, np.maximum(corner_r - lx, lx - (cw - corner_r)))
            dy = np.maximum(0.0, ly - (rh - corner_r))
            shape = np.clip(1.0 - (np.sqrt(dx * dx + dy * dy) - corner_r) / 3.5, 0.0, 1.0)
            shape *= np.clip(np.minimum(lx, cw - lx) / 3.5, 0.0, 1.0)
            tone = rng.uniform(0.95, 1.06)
            col = b * tone
            # 柔和高光带 + 瓦底阴影渐变
            hl = np.clip(1.0 - np.abs(ly / rh - 0.32) / 0.26, 0.0, 1.0) * 0.22
            col = col[None, None, :] * (1.0 - hl[..., None]) + np.clip(col + 0.14, 0.0, 1.0)[None, None, :] * hl[..., None]
            col = col * (1.08 - 0.20 * np.clip(ly / rh, 0.0, 1.0))[..., None]
            alb = np.where((inside & (shape > 0.5))[..., None], col, alb)
            hmap = np.where(inside, np.maximum(hmap, shape * (0.30 + 0.70 * ly / rh)), hmap)
    gap_mask = hmap < 0.12
    alb = np.where(gap_mask[..., None], g[None, None, :], alb)
    rough = rough_base + 0.12 * gap_mask
    gp._save(out_dir, name, hmap, alb, rough, normal_strength)


def gen_residential_textures():
    out_dir = gp.gt.ensure_dir(OUT_DIR)
    gp.gen_plaster(out_dir, "plaster", 121, (0.955, 0.925, 0.83), (0.91, 0.87, 0.74), 0.45)
    gp.gen_stone(out_dir, "stone", 131, base=(0.80, 0.77, 0.71), mortar=(0.62, 0.60, 0.56), rows=4, cols=3)
    gp.gen_wood(out_dir, "wood", 141, base=(0.72, 0.50, 0.28), seam=(0.46, 0.31, 0.17), planks=6)
    gp.gen_wood(out_dir, "wood_dark", 151, base=(0.46, 0.31, 0.20), seam=(0.27, 0.17, 0.11), planks=5, rough_base=0.68)
    gp.gen_brick(out_dir, "brick", 161, base=(0.87, 0.40, 0.30), mortar=(0.96, 0.90, 0.80), rows=12, cols=6)
    gen_roof_clay(out_dir, "roof_tile", 171)


if __name__ == "__main__":
    print("[residential textures · V1.0 stylized]")
    gen_residential_textures()
