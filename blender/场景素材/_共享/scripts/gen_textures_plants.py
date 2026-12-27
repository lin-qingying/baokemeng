#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_textures_plants — 生成 02_花草灌木 叶片图集（V1.0 明亮自然风格化 3D 皮肤）。

输出（各资产 textures/）：leaf_shrub_albedo.png / leaf_grass_albedo.png / leaf_flower_albedo.png
风格：更鲜明干净的绿/暖花色板、清晰叶片轮廓、柔和明暗；2×2 1024² RGBA 图集 + alpha 裁切结构不变。
"""
import os
import sys
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_textures as gt

PLANT_ROOT = gt.SCENE_ROOT and os.path.join(gt.SCENE_ROOT, "02_花草灌木")
FOLDERS = {"shrub": "01_灌木_shrub", "grass_clump": "02_草丛_grass_clump", "flower_patch": "03_花丛_flower_patch"}

SHRUB_GREEN = ((52, 122, 48), (140, 200, 84))
GRASS_GREEN = ((60, 130, 46), (150, 206, 86))
FLOWER_RED = ((238, 70, 62), (255, 148, 132))
FLOWER_YEL = ((248, 196, 50), (255, 232, 140))
FLOWER_WHT = ((244, 240, 230), (255, 253, 248))
FLOWER_CENTER = (255, 220, 108)


def draw_leafy_tuft_cell(rng, palette=SHRUB_GREEN, scale=1.0):
    layer, draw = gt.cell_draw()
    gt.draw_grass_tuft(draw, rng, palette, blades=12, scale=0.82 * scale, lean_spread=0.36, width_scale=2.0)
    return gt.finish_cell(layer)


def gen_plant_textures(slug):
    out_dir = gt.ensure_dir(os.path.join(PLANT_ROOT, FOLDERS[slug], "textures"))
    if slug == "shrub":
        rng = random.Random(51)
        cells = [gt.draw_bush_tuft_cell(rng, SHRUB_GREEN, leaf_count=10, scale=1.02),
                 gt.draw_bush_tuft_cell(rng, SHRUB_GREEN, leaf_count=11, scale=0.98),
                 gt.draw_bush_tuft_cell(rng, SHRUB_GREEN, leaf_count=9, scale=1.00),
                 gt.draw_bush_tuft_cell(rng, SHRUB_GREEN, leaf_count=12, scale=0.94)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_shrub_albedo.png"))
    elif slug == "grass_clump":
        rng = random.Random(52)
        cells = [gt.draw_grass_cell(rng, GRASS_GREEN, blades=16, scale=1.0),
                 gt.draw_grass_cell(rng, GRASS_GREEN, blades=14, scale=0.94),
                 gt.draw_grass_cell(rng, GRASS_GREEN, blades=18, scale=0.90),
                 gt.draw_grass_cell(rng, GRASS_GREEN, blades=12, scale=0.86)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_grass_albedo.png"))
    elif slug == "flower_patch":
        rng = random.Random(53)
        cells = [gt.draw_flower_cell(rng, FLOWER_RED[0], FLOWER_RED[1], flower_count=5, scale=1.0),
                 gt.draw_flower_cell(rng, FLOWER_YEL[0], FLOWER_YEL[1], flower_count=5, scale=0.96),
                 gt.draw_flower_cell(rng, FLOWER_WHT[0], FLOWER_WHT[1], flower_count=4, scale=0.92),
                 draw_leafy_tuft_cell(rng, scale=1.0)]
        gt.save_img(gt.compose_atlas(cells), os.path.join(out_dir, "leaf_flower_albedo.png"))
    else:
        raise SystemExit("unknown plant slug: " + slug)


if __name__ == "__main__":
    print("[plant textures · V1.0 stylized]")
    for s in ("shrub", "grass_clump", "flower_patch"):
        print("[plant]", s)
        gen_plant_textures(s)
