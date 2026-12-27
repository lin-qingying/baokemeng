# -*- coding: utf-8 -*-
"""关都地图图块集 + 角色行走图生成器（32×32 像素，参照绿宝石实机画面的画法重画）

输出：
  assets/tileset.png        图块集（8 列，32×32）
  data/kanto/tileset.json   图块名 -> [列, 行] 索引表；animated: 带动画的图块前缀 -> 帧数
  assets/player_sheet.png   角色行走图（4 方向 × 3 帧，32×32，带脚下阴影）
  assets/_tileset_preview.png / _player_preview.png  预览

自动拼接图块（16 变体，掩码 N=1 E=2 S=4 W=8，位为 1 表示该方向是同类）：
  path_a/b_0..15     土路（靠草一侧有草沿 + 阴影）
  tall_a/b_0..15     高草（边缘圆角收进草地）
  water_0..15        水面（4 帧流动动画；靠岸有浪花 + 浅水）
  tree_a/b_0..15     树丛（相连成林；边缘圆角 + 树影 + 树干）
  cave_floor_0..15   洞窟地面（靠岩壁一侧有阴影渐变）
建筑：屋脊（ridge_*）+ 瓦面（roof_*）+ 墙/门/窗，三层拼成一栋完整的房子。
"""
import json
import os
import random
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
DATA = os.path.join(ROOT, "data", "kanto")
os.makedirs(OUT, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

S = 32
WATER_FRAMES = 4

# ---------------- 调色板 ----------------
GRASS = (132, 206, 152)
GRASS_D = (108, 182, 130)
GRASS_DD = (84, 154, 112)
GRASS_L = (164, 228, 180)
GRASS_LL = (188, 240, 202)

DIRT = (236, 216, 170)
DIRT_D = (212, 190, 142)
DIRT_DD = (182, 156, 110)
DIRT_L = (250, 236, 198)

SAND = (244, 230, 190)
SAND_D = (220, 204, 158)
SAND_L = (255, 244, 214)

WATER = (56, 132, 220)
WATER_D = (36, 96, 186)
WATER_DD = (24, 76, 156)
WATER_L = (128, 194, 248)
WATER_S = (200, 232, 255)
SHALLOW = (108, 190, 240)
FOAM = (236, 250, 255)

TREE_OUT = (14, 52, 48)
TREE_DD = (20, 76, 66)
TREE_D = (30, 98, 84)
TREE_M = (44, 124, 100)
TREE_L = (72, 156, 118)
TREE_LL = (116, 196, 146)
TRUNK = (128, 88, 56)
TRUNK_D = (92, 62, 40)
TRUNK_L = (168, 122, 80)

TALL_BASE = (56, 132, 104)
TALL_D = (40, 104, 82)
TALL_M = (74, 150, 116)
TALL_L = (118, 190, 146)
TALL_LL = (156, 216, 176)

CFLOOR = (100, 100, 116)
CFLOOR_D = (80, 80, 96)
CFLOOR_L = (122, 122, 140)
CFLOOR_LL = (140, 140, 158)
CSHADOW = (42, 42, 54)

# 四种屋顶配色：靛蓝（民居）/ 青碧（研究所·博物馆）/ 琥珀（商店）/ 梅紫（道馆）
ROOFS = {
    "red": ((154, 156, 240), (98, 100, 200), (62, 64, 152), (38, 40, 104)),
    "lab": ((120, 216, 208), (64, 164, 162), (40, 118, 120), (26, 84, 88)),
    "green": ((252, 220, 136), (226, 176, 86), (168, 120, 56), (114, 78, 40)),
    "gray": ((232, 132, 176), (186, 86, 134), (130, 54, 100), (86, 34, 70)),
}
WALLS = {
    "house": ((250, 242, 224), (218, 206, 182), (255, 252, 242), (176, 164, 142)),
    "lab": ((228, 238, 242), (192, 206, 212), (246, 252, 255), (140, 156, 164)),
}


def img(c):
    return Image.new("RGB", (S, S), c)


def darken(c, k):
    return (max(0, c[0] - k), max(0, c[1] - k), max(0, c[2] - k))


def lighten(c, k):
    return (min(255, c[0] + k), min(255, c[1] + k), min(255, c[2] + k))


# =====================================================================
# 地面
# =====================================================================
def grass_texture(im, seed, n_patch=2, n_tuft=4):
    p = im.load()
    r = random.Random(seed)
    for _ in range(n_patch):
        cx, cy = r.randrange(6, 26), r.randrange(6, 26)
        for dx in range(-5, 6):
            for dy in range(-4, 5):
                if abs(dx) + abs(dy) <= 4 and r.random() < 0.45:
                    x, y = cx + dx, cy + dy
                    if 0 <= x < S and 0 <= y < S:
                        p[x, y] = GRASS_L if r.random() < 0.5 else GRASS_D
    for _ in range(n_tuft):
        x, y = r.randrange(2, S - 3), r.randrange(4, S - 2)
        p[x, y] = GRASS_DD
        p[x + 1, y] = GRASS_DD
        p[x, y - 1] = GRASS_D
        p[x + 1, y - 1] = GRASS_L
        p[x, y - 2] = GRASS_L
    for _ in range(3):
        p[r.randrange(S), r.randrange(S)] = GRASS_L
    return im


def grass_tile(seed):
    return grass_texture(img(GRASS), seed)


def draw_flower(p, cx, cy, petal, petal_l, petal_d):
    p[cx, cy + 3] = GRASS_DD
    p[cx, cy + 4] = GRASS_DD
    p[cx - 2, cy + 4] = GRASS_DD
    p[cx - 3, cy + 3] = GRASS_DD
    p[cx + 2, cy + 4] = GRASS_DD
    p[cx + 3, cy + 3] = GRASS_DD
    for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)]:
        p[cx + dx, cy + dy] = petal_d if (dx > 0 and dy > 0) else petal
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        p[cx + dx, cy + dy] = petal_l
    p[cx, cy] = (252, 226, 120)
    p[cx, cy - 1] = (255, 244, 170)


def flower_tile(petal, seed):
    im = grass_tile(seed)
    p = im.load()
    pl = lighten(petal, 46)
    pd = darken(petal, 36)
    draw_flower(p, 9, 10, petal, pl, pd)
    draw_flower(p, 22, 21, petal, pl, pd)
    return im


def sand_tile(seed):
    r = random.Random(seed)
    im = img(SAND)
    p = im.load()
    for _ in range(4):
        y = r.randrange(3, 27)
        x = r.randrange(0, 18)
        ln = r.randrange(6, 12)
        for i in range(ln):
            if x + i < S:
                p[x + i, y] = SAND_L
                p[x + i, y + 1] = SAND_D
    for _ in range(8):
        p[r.randrange(S), r.randrange(S)] = SAND_D
    for _ in range(5):
        p[r.randrange(S), r.randrange(S)] = SAND_L
    return im


def rock_tile(seed):
    im = grass_tile(seed)
    d = ImageDraw.Draw(im)
    d.ellipse([5, 22, 28, 31], fill=GRASS_D)
    d.ellipse([4, 6, 27, 27], fill=(128, 128, 120), outline=(58, 58, 54))
    d.ellipse([7, 8, 19, 17], fill=(170, 170, 158))
    d.ellipse([9, 9, 14, 12], fill=(206, 206, 192))
    d.arc([6, 9, 25, 26], 15, 110, fill=(96, 96, 90))
    d.line([(17, 18), (21, 23)], fill=(88, 88, 82))
    return im


def fence_tile(seed):
    im = grass_tile(seed)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 26, 31, 27], fill=GRASS_D)
    for y0 in (11, 20):
        d.rectangle([0, y0, 31, y0 + 2], fill=(162, 118, 70))
        d.line([(0, y0), (31, y0)], fill=(208, 164, 110))
        d.line([(0, y0 + 2), (31, y0 + 2)], fill=(116, 82, 48))
    for x0 in (4, 22):
        d.rectangle([x0, 6, x0 + 4, 26], fill=(124, 88, 50))
        d.line([(x0, 6), (x0, 25)], fill=(176, 136, 84))
        d.line([(x0 + 4, 7), (x0 + 4, 26)], fill=(88, 60, 34))
        d.line([(x0, 6), (x0 + 4, 6)], fill=(200, 160, 104))
    return im


def fence_v_tile(seed):
    im = grass_tile(seed)
    d = ImageDraw.Draw(im)
    d.line([(26, 0), (26, 31)], fill=GRASS_D)
    for x0 in (10, 20):
        d.rectangle([x0, 0, x0 + 2, 31], fill=(162, 118, 70))
        d.line([(x0, 0), (x0, 31)], fill=(208, 164, 110))
        d.line([(x0 + 2, 0), (x0 + 2, 31)], fill=(116, 82, 48))
    for y0 in (4, 22):
        d.rectangle([6, y0, 26, y0 + 4], fill=(124, 88, 50))
        d.line([(6, y0), (25, y0)], fill=(176, 136, 84))
        d.line([(6, y0 + 4), (26, y0 + 4)], fill=(88, 60, 34))
    return im


def sign_tile(seed):
    im = grass_tile(seed)
    d = ImageDraw.Draw(im)
    d.rectangle([12, 26, 20, 31], fill=GRASS_D)
    d.rectangle([14, 16, 17, 31], fill=(120, 86, 50))
    d.line([(14, 16), (14, 31)], fill=(164, 122, 76))
    d.rectangle([2, 3, 29, 18], fill=(184, 138, 82), outline=(112, 80, 46))
    d.rectangle([3, 4, 28, 6], fill=(224, 180, 120))
    d.rectangle([3, 16, 28, 17], fill=(132, 98, 58))
    d.line([(6, 10), (25, 10)], fill=(104, 74, 44))
    d.line([(6, 13), (20, 13)], fill=(104, 74, 44))
    d.point([(6, 10), (6, 13)], fill=(64, 44, 26))
    return im


def cliff_tile(seed):
    r = random.Random(seed)
    im = img((132, 124, 112))
    p = im.load()
    for x in range(S):
        p[x, 0] = (150, 216, 124)
        p[x, 1] = GRASS_L if x % 5 == 0 else GRASS
        p[x, 2] = GRASS_D if x % 4 == 1 else GRASS
        p[x, 3] = GRASS
        p[x, 4] = GRASS_DD if x % 5 else GRASS_D
        p[x, 5] = GRASS_DD
    for y in range(6, S):
        for x in range(S):
            p[x, y] = (134, 126, 114) if (x // 3 + y // 4) % 2 else (122, 114, 102)
    for y in (10, 17, 24):
        for x in range(S):
            if (x * 5 + y) % 9 < 3:
                p[x, y] = (98, 90, 80)
    for _ in range(16):
        x, y = r.randrange(S), r.randrange(7, 30)
        p[x, y] = (160, 150, 136) if r.random() < 0.6 else (104, 96, 86)
    for x in range(S):
        p[x, 6] = (92, 84, 74)
        p[x, 30] = (96, 90, 80)
        p[x, 31] = (72, 66, 58)
    return im


def ledge_tile(seed):
    im = img((168, 132, 90))
    p = im.load()
    for x in range(S):
        p[x, 0] = (150, 216, 124)
        p[x, 1] = GRASS_L if x % 5 == 0 else GRASS
        p[x, 2] = GRASS_D if x % 4 == 1 else GRASS
        p[x, 3] = GRASS
        p[x, 4] = GRASS_DD if x % 5 else GRASS_D
        p[x, 5] = GRASS_DD
    for y in range(6, S):
        for x in range(S):
            p[x, y] = (170, 134, 92) if (x + y) % 6 else (150, 116, 76)
    for x in range(1, S, 9):
        for y in range(7, 29):
            p[x + 1, y] = (122, 92, 60)
            p[x + 2, y] = (194, 156, 108)
    for x in range(S):
        p[x, 6] = (204, 168, 118)
        p[x, 7] = (184, 148, 102)
        p[x, 29] = (130, 100, 66)
        p[x, 30] = (106, 80, 52)
        p[x, 31] = (88, 66, 42)
    return im


def bridge_tile(seed):
    im = img((176, 134, 84))
    p = im.load()
    for y in range(0, S, 6):
        for x in range(S):
            p[x, y] = (112, 80, 48)
            if y + 1 < S:
                p[x, y + 1] = (206, 162, 108)
            if y + 4 < S and x % 7 == 0:
                p[x, y + 4] = (142, 104, 64)
    for y in range(S):
        p[0, y] = (92, 64, 40)
        p[1, y] = (128, 94, 58)
        p[2, y] = (162, 122, 78)
        p[29, y] = (162, 122, 78)
        p[30, y] = (128, 94, 58)
        p[31, y] = (92, 64, 40)
    for y in (3, 15, 27):
        for x in (0, 1, 2, 29, 30, 31):
            p[x, y] = (210, 168, 112)
            if y + 1 < S:
                p[x, y + 1] = (118, 86, 52)
    return im


def gate_tile(seed):
    im = img((214, 212, 200))
    p = im.load()
    for y in range(S):
        for x in range(S):
            if x % 16 == 0 or y % 16 == 0:
                p[x, y] = (176, 172, 160)
            elif x % 16 == 1 or y % 16 == 1:
                p[x, y] = (238, 236, 224)
            elif (x * 3 + y) % 11 == 0:
                p[x, y] = (198, 194, 182)
    return im


def cave_wall_tile(seed):
    r = random.Random(seed)
    im = img((58, 52, 58))
    p = im.load()
    blocks = [(6, 8, 7, 5), (20, 7, 8, 5), (10, 19, 8, 6), (25, 22, 6, 5), (4, 27, 7, 4), (22, 14, 5, 4)]
    for (cx, cy, rw, rh) in blocks:
        for dx in range(-rw, rw + 1):
            for dy in range(-rh, rh + 1):
                if abs(dx) / max(1, rw) + abs(dy) / max(1, rh) <= 1.15:
                    x, y = cx + dx, cy + dy
                    if 0 <= x < S and 0 <= y < S:
                        if dy <= -rh // 2:
                            p[x, y] = (98, 90, 92)
                        elif dy >= rh // 2:
                            p[x, y] = (66, 60, 64)
                        else:
                            p[x, y] = (84, 76, 80)
        for (dx, dy) in [(-rw + 2, -2), (-2, -rh + 1), (0, -rh + 1), (-rw + 1, -1)]:
            x, y = cx + dx, cy + dy
            if 0 <= x < S and 0 <= y < S:
                p[x, y] = (122, 114, 114)
    for x in range(S):
        p[x, 0] = (34, 30, 36)
        p[x, 1] = (44, 38, 44)
    for _ in range(14):
        p[r.randrange(S), r.randrange(S)] = (40, 34, 40)
    return im


def cave_entrance_tile(seed):
    im = img((124, 114, 104))
    p = im.load()
    for y in range(S):
        for x in range(S):
            if (x * 5 + y * 3) % 11 == 0:
                p[x, y] = (102, 94, 86)
            elif (x * 3 + y * 7) % 17 == 0:
                p[x, y] = (142, 132, 120)
    for x in range(S):
        p[x, 0] = (158, 150, 136)
        p[x, 1] = (140, 132, 120)
        p[x, 2] = (124, 116, 106)
    for y in range(6, 32):
        for x in range(2, 30):
            dx = x - 15.5
            dy = y - 30
            if (dx / 11.0) ** 2 + (dy / 24.0) ** 2 <= 1.0:
                if (dx / 7.0) ** 2 + (dy / 19.0) ** 2 <= 1.0:
                    p[x, y] = (12, 10, 14)
                else:
                    p[x, y] = (46, 40, 46)
    for x in range(2, 30):
        p[x, 30] = (88, 80, 72)
        p[x, 31] = (72, 64, 60)
    return im


def cave_floor_tile(mask, seed=0):
    r = random.Random(seed)
    im = img(CFLOOR)
    p = im.load()
    for _ in range(3):
        cx, cy = r.randrange(4, 28), r.randrange(4, 28)
        for dx in range(-3, 4):
            for dy in range(-2, 3):
                if abs(dx) + abs(dy) <= 3 and r.random() < 0.45:
                    x, y = cx + dx, cy + dy
                    if 0 <= x < S and 0 <= y < S:
                        p[x, y] = CFLOOR_D if r.random() < 0.6 else CFLOOR_L
    for _ in range(6):
        x, y = r.randrange(1, S - 3), r.randrange(1, S - 3)
        p[x, y] = CFLOOR_LL
        p[x + 1, y] = CFLOOR_L
        p[x, y + 1] = CFLOOR_D
    for _ in range(4):
        p[r.randrange(S), r.randrange(S)] = CFLOOR_D
    if not (mask & 1):
        for x in range(S):
            p[x, 0] = CSHADOW
            p[x, 1] = (60, 52, 56)
            p[x, 2] = (78, 70, 68)
            p[x, 3] = (94, 84, 78)
    if not (mask & 4):
        for x in range(S):
            p[x, 31] = CSHADOW
            p[x, 30] = (60, 52, 56)
            p[x, 29] = (78, 70, 68)
            p[x, 28] = (94, 84, 78)
    if not (mask & 8):
        for y in range(S):
            p[0, y] = CSHADOW
            p[1, y] = (60, 52, 56)
            p[2, y] = (78, 70, 68)
            p[3, y] = (94, 84, 78)
    if not (mask & 2):
        for y in range(S):
            p[31, y] = CSHADOW
            p[30, y] = (60, 52, 56)
            p[29, y] = (78, 70, 68)
            p[28, y] = (94, 84, 78)
    return im


def rock_cave_tile(seed):
    im = cave_floor_tile(15, seed)
    d = ImageDraw.Draw(im)
    d.ellipse([5, 22, 28, 31], fill=CSHADOW)
    d.ellipse([4, 6, 27, 27], fill=(128, 122, 116), outline=(46, 40, 44))
    d.ellipse([7, 8, 19, 17], fill=(168, 160, 152))
    d.ellipse([9, 9, 14, 12], fill=(204, 196, 186))
    d.arc([6, 9, 25, 26], 15, 110, fill=(92, 84, 80))
    return im


def sign_cave_tile(seed):
    im = cave_floor_tile(15, seed)
    d = ImageDraw.Draw(im)
    d.rectangle([12, 26, 20, 31], fill=CSHADOW)
    d.rectangle([14, 16, 17, 31], fill=(120, 86, 50))
    d.line([(14, 16), (14, 31)], fill=(164, 122, 76))
    d.rectangle([2, 3, 29, 18], fill=(184, 138, 82), outline=(112, 80, 46))
    d.rectangle([3, 4, 28, 6], fill=(224, 180, 120))
    d.rectangle([3, 16, 28, 17], fill=(132, 98, 58))
    d.line([(6, 10), (25, 10)], fill=(104, 74, 44))
    d.line([(6, 13), (20, 13)], fill=(104, 74, 44))
    return im


# =====================================================================
# 建筑：屋脊 / 瓦面 / 墙 / 门 / 窗
# =====================================================================
def shingles(p, hi, mid, dk, y0, y1, variant):
    for row_i, y in enumerate(range(y0, y1, 6)):
        for x in range(S):
            p[x, y] = dk
            if y - 1 >= 0 and (x + row_i) % 2 == 0:
                p[x, y - 1] = hi
        off = (variant * 5 + row_i * 5) % 10
        for x in range(off, S, 10):
            for yy in range(max(0, y - 4), y):
                p[x, yy] = dk
            if x + 1 < S:
                p[x + 1, y - 4] = hi


def roof_tile(hi, mid, dk, shadow, variant=0):
    """瓦面（屋脊下面一行）：顶部瓦沿高光 + 错缝瓦片 + 檐口阴影"""
    im = img(mid)
    p = im.load()
    for x in range(S):
        p[x, 0] = hi
        p[x, 1] = hi if x % 2 == 0 else mid
        p[x, 2] = mid
    shingles(p, hi, mid, dk, 4, 24, variant)
    for x in range(S):
        p[x, 24] = dk
        p[x, 25] = shadow
        p[x, 26] = shadow
        p[x, 27] = darken(shadow, 6)
        p[x, 28] = darken(shadow, 10)
        p[x, 29] = darken(shadow, 14)
        p[x, 30] = darken(shadow, 18)
        p[x, 31] = darken(shadow, 22)
    return im


def ridge_tile(hi, mid, dk, shadow, variant=0):
    """屋脊：顶部圆脊高光 + 瓦面"""
    im = img(mid)
    p = im.load()
    for x in range(S):
        p[x, 0] = lighten(hi, 24)
        p[x, 1] = hi
        p[x, 2] = hi if x % 3 else mid
        p[x, 3] = mid
        p[x, 4] = dk
        p[x, 5] = dk if x % 4 else mid
        p[x, 6] = mid
    shingles(p, hi, mid, dk, 9, 31, variant)
    for x in range(S):
        p[x, 31] = dk
    return im


def wall_tile(base, dark, light, shadow, variant=0):
    im = img(base)
    p = im.load()
    for x in range(S):
        p[x, 0] = shadow
        p[x, 1] = shadow if x % 2 == 0 else dark
        p[x, 2] = dark
        p[x, 3] = dark if x % 3 else base
        p[x, 4] = dark if x % 5 == 0 else base
    for y in (10, 19):
        for x in range(S):
            if (x + y + variant * 3) % 5 != 0:
                p[x, y] = dark
        for x in range((y * 3 + variant * 5) % 8, S, 8):
            for yy in range(y - 4, y):
                if (x + yy) % 2:
                    p[x, yy] = dark
    for x in range(S):
        p[x, 26] = light if x % 4 == 0 else base
        p[x, 27] = dark
        p[x, 28] = dark
        p[x, 29] = darken(dark, 10)
        p[x, 30] = darken(dark, 20)
        p[x, 31] = darken(dark, 30)
    return im


def door_tile(frame, panel, panel_l, panel_d, knob, wall_style="house"):
    base, dark, light, shadow = WALLS[wall_style]
    im = wall_tile(base, dark, light, shadow)
    d = ImageDraw.Draw(im)
    d.rectangle([5, 4, 26, 31], fill=frame)
    d.rectangle([8, 7, 23, 31], fill=panel)
    d.rectangle([10, 9, 21, 17], fill=panel_l)
    d.rectangle([10, 9, 21, 10], fill=lighten(panel_l, 26))
    d.rectangle([10, 20, 21, 30], fill=panel_d)
    d.rectangle([10, 20, 21, 21], fill=panel)
    d.line([(10, 23), (21, 23)], fill=panel_l)
    d.rectangle([19, 18, 20, 20], fill=knob)
    d.point([(19, 18)], fill=lighten(knob, 40))
    d.line([(5, 4), (26, 4)], fill=lighten(frame, 40))
    d.line([(5, 31), (26, 31)], fill=darken(frame, 26))
    return im


def window_tile(frame, glass, glass_l, glass_d, wall_style="house"):
    base, dark, light, shadow = WALLS[wall_style]
    im = wall_tile(base, dark, light, shadow)
    d = ImageDraw.Draw(im)
    d.rectangle([3, 4, 28, 25], fill=frame)
    d.rectangle([5, 6, 26, 23], fill=glass)
    d.rectangle([6, 7, 14, 11], fill=glass_l)
    d.line([(6, 13), (10, 9)], fill=glass_l)
    d.rectangle([5, 20, 26, 23], fill=glass_d)
    d.line([(15, 6), (15, 23)], fill=frame)
    d.line([(16, 6), (16, 23)], fill=frame)
    d.line([(5, 14), (26, 14)], fill=frame)
    d.rectangle([6, 8, 10, 8], fill=(244, 252, 255))
    d.point([(7, 9), (6, 9)], fill=(244, 252, 255))
    d.rectangle([2, 25, 29, 27], fill=(128, 100, 68))
    d.line([(2, 25), (29, 25)], fill=(184, 150, 104))
    # 窗台花箱
    d.rectangle([4, 28, 27, 31], fill=(156, 108, 66))
    d.line([(4, 28), (27, 28)], fill=(198, 148, 96))
    for cx, col in [(7, (240, 96, 96)), (12, (252, 212, 96)), (17, (244, 120, 140)), (22, (250, 240, 230))]:
        d.rectangle([cx, 25, cx + 2, 27], fill=col)
        d.point([(cx + 1, 26)], fill=(250, 226, 120))
        d.point([(cx, 28)], fill=(84, 150, 74))
        d.point([(cx + 2, 28)], fill=(84, 150, 74))
    return im


# =====================================================================
# 自动拼接：土路 / 高草 / 水面 / 树 / 洞窟地面
# =====================================================================
def path_base(seed):
    r = random.Random(seed)
    im = img(DIRT)
    p = im.load()
    for _ in range(4):
        cx, cy = r.randrange(4, 28), r.randrange(4, 28)
        for dx in range(-3, 4):
            for dy in range(-2, 3):
                if abs(dx) + abs(dy) <= 3 and r.random() < 0.45:
                    x, y = cx + dx, cy + dy
                    if 0 <= x < S and 0 <= y < S:
                        p[x, y] = DIRT_D if r.random() < 0.6 else DIRT_L
    for _ in range(6):
        x, y = r.randrange(1, S - 2), r.randrange(1, S - 2)
        p[x, y] = DIRT_DD
        p[x + 1, y] = DIRT_D
        p[x, y - 1] = DIRT_L
    for _ in range(6):
        p[r.randrange(S), r.randrange(S)] = DIRT_D
    return im


def path_tile(mask, seed=0):
    im = path_base(seed)
    p = im.load()
    if not (mask & 1):
        for x in range(S):
            p[x, 0] = GRASS_L if x % 6 == 0 else GRASS
            p[x, 1] = GRASS_D if x % 5 == 1 else GRASS
            p[x, 2] = GRASS
            p[x, 3] = GRASS_D if x % 3 == 0 else GRASS
            p[x, 4] = GRASS_DD if x % 6 != 4 else GRASS_D
            p[x, 5] = GRASS_DD if x % 4 == 1 else GRASS_D
            p[x, 6] = DIRT_D if x % 2 == 0 else DIRT
            p[x, 7] = DIRT_D if x % 3 == 0 else p[x, 7]
            if x % 7 == 2:
                p[x, 2] = GRASS_LL
    if not (mask & 4):
        for x in range(S):
            p[x, 31] = GRASS_D if x % 5 == 0 else GRASS
            p[x, 30] = GRASS_D if x % 6 == 2 else GRASS
            p[x, 29] = GRASS
            p[x, 28] = GRASS_D if x % 3 == 1 else GRASS
            p[x, 27] = GRASS_DD if x % 6 != 1 else GRASS_D
            p[x, 26] = GRASS_DD if x % 4 == 2 else GRASS_D
            p[x, 25] = DIRT_D if x % 2 == 0 else DIRT
            p[x, 24] = DIRT_D if x % 3 == 0 else p[x, 24]
            if x % 8 == 5:
                p[x, 30] = GRASS_LL
    if not (mask & 8):
        for y in range(S):
            p[0, y] = GRASS_L if y % 6 == 0 else GRASS
            p[1, y] = GRASS_D if y % 5 == 1 else GRASS
            p[2, y] = GRASS
            p[3, y] = GRASS_D if y % 3 == 0 else GRASS
            p[4, y] = GRASS_DD if y % 6 != 4 else GRASS_D
            p[5, y] = GRASS_DD if y % 4 == 1 else GRASS_D
            p[6, y] = DIRT_D if y % 2 == 0 else DIRT
            p[7, y] = DIRT_D if y % 3 == 0 else p[7, y]
            if y % 7 == 2:
                p[2, y] = GRASS_LL
    if not (mask & 2):
        for y in range(S):
            p[31, y] = GRASS_D if y % 5 == 0 else GRASS
            p[30, y] = GRASS_D if y % 6 == 2 else GRASS
            p[29, y] = GRASS
            p[28, y] = GRASS_D if y % 3 == 1 else GRASS
            p[27, y] = GRASS_DD if y % 6 != 1 else GRASS_D
            p[26, y] = GRASS_DD if y % 4 == 2 else GRASS_D
            p[25, y] = DIRT_D if y % 2 == 0 else DIRT
            p[24, y] = DIRT_D if y % 3 == 0 else p[24, y]
            if y % 8 == 5:
                p[30, y] = GRASS_LL
    return im


def tall_base(seed):
    r = random.Random(seed)
    im = img(TALL_BASE)
    p = im.load()
    for x in range(1, S - 1, 4):
        h = r.randrange(11, 17)
        x0 = x + r.randrange(0, 2)
        for y in range(S - h, S):
            p[x0, y] = TALL_L if y < S - h + 3 else (TALL_M if y < S - h + 7 else TALL_D)
            if x0 + 1 < S:
                p[x0 + 1, y] = TALL_LL if y == S - h else (TALL_L if y < S - h + 4 else TALL_M)
            if x0 + 2 < S and y > S - h + 3:
                p[x0 + 2, y] = TALL_D
    for x in range(S):
        p[x, 30] = TALL_D
        p[x, 31] = darken(TALL_D, 14)
    return im


def tall_tile(mask, seed=0):
    im = tall_base(seed)
    p = im.load()
    if not (mask & 1):
        for x in range(S):
            p[x, 0] = GRASS_L if x % 6 == 0 else GRASS
            p[x, 1] = GRASS_D if x % 5 == 1 else GRASS
            p[x, 2] = GRASS
            p[x, 3] = TALL_D if x % 6 != 4 else GRASS_D
            p[x, 4] = TALL_D if x % 3 == 0 else TALL_M
    if not (mask & 4):
        for x in range(S):
            p[x, 31] = TALL_D if x % 4 else GRASS_D
            p[x, 30] = GRASS_D if x % 5 == 0 else GRASS
            p[x, 29] = GRASS
            p[x, 28] = TALL_D if x % 6 != 1 else GRASS_D
            p[x, 27] = TALL_D if x % 3 == 1 else TALL_M
    if not (mask & 8):
        for y in range(S):
            p[0, y] = GRASS_L if y % 6 == 0 else GRASS
            p[1, y] = GRASS_D if y % 5 == 1 else GRASS
            p[2, y] = GRASS
            p[3, y] = TALL_D if y % 6 != 4 else GRASS_D
            p[4, y] = TALL_D if y % 3 == 0 else TALL_M
    if not (mask & 2):
        for y in range(S):
            p[31, y] = TALL_D if y % 4 else GRASS_D
            p[30, y] = GRASS_D if y % 5 == 0 else GRASS
            p[29, y] = GRASS
            p[28, y] = TALL_D if y % 6 != 1 else GRASS_D
            p[27, y] = TALL_D if y % 3 == 1 else TALL_M
    return im


def water_tile(mask, frame=0, seed=0):
    r = random.Random(seed)
    im = img(WATER)
    p = im.load()
    for i in range(5):
        y = (6 + i * 6 + frame * 2 + (i % 2) * 3) % 26 + 3
        x0 = (i * 9 + frame * 4 + seed * 3) % 22 + 2
        ln = 7 + (i % 3) * 2
        for k in range(ln):
            x = x0 + k
            if 0 <= x < S:
                p[x, y] = WATER_L
                if k % 3 == 1:
                    p[x, y - 1] = WATER_S
                if y + 1 < S and k % 2 == 0:
                    p[x, y + 1] = WATER_D
    for i in range(3):
        x = (i * 11 + frame * 5 + seed) % S
        y = (i * 9 + frame * 3 + 7) % S
        p[x, y] = WATER_S
        if x + 1 < S:
            p[x + 1, y] = WATER_L
    for _ in range(3):
        x = r.randrange(0, S - 5)
        y = r.randrange(2, S - 2)
        for k in range(r.randrange(3, 6)):
            if x + k < S:
                p[x + k, y] = WATER_DD
    if not (mask & 1):
        for x in range(S):
            p[x, 0] = FOAM if x % 5 else SHALLOW
            p[x, 1] = SHALLOW if x % 3 else FOAM
            p[x, 2] = SHALLOW
            p[x, 3] = SHALLOW if x % 2 else WATER_L
            p[x, 4] = WATER_L if x % 3 == 0 else p[x, 4]
    if not (mask & 4):
        for x in range(S):
            p[x, 31] = FOAM if x % 5 else SHALLOW
            p[x, 30] = SHALLOW if x % 3 else FOAM
            p[x, 29] = SHALLOW
            p[x, 28] = SHALLOW if x % 2 else WATER_L
            p[x, 27] = WATER_L if x % 3 == 0 else p[x, 27]
    if not (mask & 8):
        for y in range(S):
            p[0, y] = FOAM if y % 5 else SHALLOW
            p[1, y] = SHALLOW if y % 3 else FOAM
            p[2, y] = SHALLOW
            p[3, y] = SHALLOW if y % 2 else WATER_L
            p[4, y] = WATER_L if y % 3 == 0 else p[4, y]
    if not (mask & 2):
        for y in range(S):
            p[31, y] = FOAM if y % 5 else SHALLOW
            p[30, y] = SHALLOW if y % 3 else FOAM
            p[29, y] = SHALLOW
            p[28, y] = SHALLOW if y % 2 else WATER_L
            p[27, y] = WATER_L if y % 3 == 0 else p[27, y]
    return im


def tree_base(seed):
    """满格树冠：多团簇 + 左上高光 + 右下暗面"""
    r = random.Random(seed)
    im = img(TREE_D)
    p = im.load()
    blobs = [(8, 9, 7), (22, 8, 7), (15, 16, 8), (6, 22, 6), (24, 21, 6), (14, 27, 5)]
    r.shuffle(blobs)
    for (cx, cy, rad) in blobs:
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                if dx * dx + dy * dy <= rad * rad:
                    x, y = cx + dx, cy + dy
                    if 0 <= x < S and 0 <= y < S:
                        t = (dx + dy) / (rad * 1.4)
                        if t < -0.35:
                            col = TREE_L
                        elif t < 0.15:
                            col = TREE_M
                        elif t < 0.55:
                            col = TREE_D
                        else:
                            col = TREE_DD
                        p[x, y] = col
        hx, hy = cx - rad // 2, cy - rad // 2
        if 0 <= hx < S and 0 <= hy < S:
            p[hx, hy] = TREE_LL
        if 0 <= hx + 1 < S and 0 <= hy < S:
            p[hx + 1, hy] = TREE_LL
        if 0 <= hx < S and 0 <= hy + 1 < S:
            p[hx, hy + 1] = TREE_L
    return im


def tree_tile(mask, seed=0):
    im = tree_base(seed)
    p = im.load()
    if not (mask & 1):      # 北侧没有树：草边 + 树冠轮廓
        for x in range(S):
            p[x, 0] = GRASS_L if x % 6 == 0 else GRASS
            p[x, 1] = GRASS_D if x % 5 == 1 else GRASS
            p[x, 2] = GRASS_D if x % 4 == 0 else GRASS
            p[x, 3] = TREE_OUT
            p[x, 4] = TREE_DD
    if not (mask & 4):      # 南侧：树冠底轮廓 + 树干 + 树影
        for x in range(S):
            p[x, 31] = GRASS_D if x % 4 == 0 else GRASS
            p[x, 30] = GRASS_D if x % 7 == 2 else GRASS
            p[x, 29] = GRASS if 6 <= x <= 25 else GRASS_D
            p[x, 28] = TREE_OUT if 5 <= x <= 26 else GRASS_D
            p[x, 27] = TREE_DD if 5 <= x <= 26 else p[x, 27]
        for y in range(25, 32):
            p[13, y] = TRUNK_L
            p[14, y] = TRUNK
            p[15, y] = TRUNK
            p[16, y] = TRUNK
            p[17, y] = TRUNK_D
            p[18, y] = TRUNK_D
        p[12, 31] = TRUNK_D
        p[19, 31] = TRUNK_D
        for x in range(8, 25):
            if x < 12 or x > 19:
                p[x, 31] = GRASS_D
    if not (mask & 8):      # 西侧
        for y in range(S):
            p[0, y] = GRASS_L if y % 6 == 0 else GRASS
            p[1, y] = GRASS_D if y % 5 == 1 else GRASS
            p[2, y] = GRASS_D if y % 4 == 0 else GRASS
            p[3, y] = TREE_OUT
            p[4, y] = TREE_DD
    if not (mask & 2):      # 东侧
        for y in range(S):
            p[31, y] = GRASS_D if y % 4 == 0 else GRASS
            p[30, y] = GRASS_D if y % 7 == 2 else GRASS
            p[29, y] = GRASS if 6 <= y <= 25 else GRASS_D
            p[28, y] = TREE_OUT if 5 <= y <= 26 else GRASS_D
            p[27, y] = TREE_DD if 5 <= y <= 26 else p[27, y]
    return im


# =====================================================================
# 组装图块集
# =====================================================================
def build():
    tiles = []
    index = {}

    def add(key, im):
        index[key] = [len(tiles) % 8, len(tiles) // 8]
        tiles.append((key, im))

    for gi, gs in enumerate((1, 2, 3, 11, 12, 13)):
        add("grass_" + "abcdef"[gi], grass_tile(gs))
    add("flower_r", flower_tile((236, 96, 96), 4))
    add("flower_y", flower_tile((250, 212, 92), 5))
    add("flower_w", flower_tile((248, 248, 240), 6))
    add("sand_a", sand_tile(7))
    add("sand_b", sand_tile(8))
    add("rock", rock_tile(9))
    add("fence", fence_tile(10))
    add("fence_v", fence_v_tile(11))
    add("sign", sign_tile(12))
    add("cliff", cliff_tile(13))
    add("ledge", ledge_tile(14))
    add("bridge", bridge_tile(15))
    add("gate", gate_tile(16))
    add("cave_wall", cave_wall_tile(17))
    add("cave_entrance", cave_entrance_tile(18))
    add("rock_cave", rock_cave_tile(19))
    add("sign_cave", sign_cave_tile(20))
    # 建筑：每种屋顶 = 屋脊 a/b + 瓦面 a/b
    for name in ("red", "lab", "green", "gray"):
        hi, mid, dk, shadow = ROOFS[name]
        add("ridge_%s_a" % name, ridge_tile(hi, mid, dk, shadow, 0))
        add("ridge_%s_b" % name, ridge_tile(hi, mid, dk, shadow, 1))
        add("roof_%s_a" % name, roof_tile(hi, mid, dk, shadow, 0))
        add("roof_%s_b" % name, roof_tile(hi, mid, dk, shadow, 1))
    hb, hd, hl, hs = WALLS["house"]
    lb, ld, ll, ls = WALLS["lab"]
    add("wall", wall_tile(hb, hd, hl, hs, 0))
    add("lab_wall", wall_tile(lb, ld, ll, ls, 1))
    add("door", door_tile((100, 68, 42), (162, 116, 72), (188, 142, 94), (134, 92, 56), (252, 220, 128)))
    add("lab_door", door_tile((70, 94, 120), (126, 154, 180), (160, 188, 212), (98, 126, 152), (244, 226, 148), "lab"))
    add("window", window_tile((108, 82, 56), (122, 194, 228), (188, 232, 250), (74, 138, 184)))
    add("lab_window", window_tile((80, 104, 130), (142, 202, 230), (206, 240, 254), (94, 152, 192), "lab"))
    for vi, vn in enumerate("ab"):
        for mask in range(16):
            add("path_%s_%d" % (vn, mask), path_tile(mask, 20 + vi * 64 + mask))
    for vi, vn in enumerate("ab"):
        for mask in range(16):
            add("tall_%s_%d" % (vn, mask), tall_tile(mask, 40 + vi * 64 + mask))
    for vi, vn in enumerate("ab"):
        for mask in range(16):
            add("tree_%s_%d" % (vn, mask), tree_tile(mask, 80 + vi * 64 + mask))
    for mask in range(16):
        add("cave_floor_%d" % mask, cave_floor_tile(mask, 100 + mask))

    # 水面动画区块：排在普通图块之后，8 列 × 8 行，每行放 2 个掩码（各 4 帧横排）
    water_row0 = (len(tiles) + 7) // 8
    water_block = Image.new("RGB", (8 * S, 8 * S), (0, 0, 0))
    for mask in range(16):
        col0 = (mask % 2) * 4
        row = mask // 2
        for f in range(WATER_FRAMES):
            water_block.paste(water_tile(mask, f, 60 + mask), (col0 * S + f * S, row * S))
        index["water_%d" % mask] = [col0, water_row0 + row]

    rows = water_row0 + 8
    sheet = Image.new("RGB", (8 * S, rows * S), (0, 0, 0))
    for i, (key, im) in enumerate(tiles):
        sheet.paste(im, ((i % 8) * S, (i // 8) * S))
    sheet.paste(water_block, (0, water_row0 * S))
    sheet.save(os.path.join(OUT, "tileset.png"))
    sheet.resize((8 * S * 2, rows * S * 2), Image.NEAREST).save(os.path.join(OUT, "_tileset_preview.png"))
    with open(os.path.join(DATA, "tileset.json"), "w", encoding="utf-8") as f:
        json.dump({"tiles": index, "animated": {"water": WATER_FRAMES}}, f, ensure_ascii=False, indent=0)
    # 3D/2.5D 用的单张材质图：树冠
    sheet.crop((index["tree_a_15"][0] * S, index["tree_a_15"][1] * S,
                index["tree_a_15"][0] * S + S, index["tree_a_15"][1] * S + S)).save(
        os.path.join(OUT, "tree_canopy.png"))
    print("tileset:", len(tiles) + 16 * WATER_FRAMES, "tiles,", rows, "rows")


# =====================================================================
# 角色行走图（32×32，4 方向 × 3 帧，程序化绘制）
# =====================================================================
SKIN = (248, 212, 172)
SKIN_D = (216, 172, 134)
SKIN_L = (255, 230, 200)
HAIR = (64, 46, 38)
HAIR_D = (44, 32, 28)
CAP = (218, 72, 64)
CAP_D = (164, 46, 44)
CAP_L = (244, 124, 104)
JACKET = (54, 116, 192)
JACKET_D = (34, 82, 148)
JACKET_L = (92, 156, 226)
PANTS = (48, 60, 96)
PANTS_D = (34, 44, 74)
SHOE = (40, 36, 42)
SHOE_L = (74, 68, 76)
OUTLINE = (26, 30, 44)
PACK = (156, 108, 64)
PACK_D = (112, 74, 44)
PACK_L = (192, 144, 94)
EYE = (30, 30, 40)


def draw_player(direction, frame):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # 脚下阴影
    d.ellipse([4, 26, 27, 31], fill=(0, 0, 0, 72))
    d.ellipse([9, 28, 22, 31], fill=(0, 0, 0, 60))

    bob = 0 if frame == 0 else -1
    lx, rx = 10, 18
    ly = ry = 25
    if frame == 1:
        lx, ly = 8, 24
        rx, ry = 19, 26
    elif frame == 2:
        lx, ly = 11, 26
        rx, ry = 17, 24

    def leg(x, y):
        d.rectangle([x, y, x + 4, y + 5], fill=PANTS)
        d.line([(x, y), (x, y + 5)], fill=PANTS_D)
        d.rectangle([x - 1, y + 5, x + 5, y + 7], fill=SHOE)
        d.line([(x - 1, y + 5), (x + 4, y + 5)], fill=SHOE_L)

    leg(lx, ly)
    leg(rx, ry)

    by = 17 + bob
    # 身体（夹克 + 轮廓）
    d.rounded_rectangle([9, by, 22, by + 9], radius=3, fill=JACKET, outline=OUTLINE)
    d.rectangle([11, by + 1, 13, by + 7], fill=JACKET_L)
    d.rectangle([19, by + 1, 21, by + 8], fill=JACKET_D)
    d.line([(15, by + 1), (15, by + 8)], fill=JACKET_D)
    # 手臂
    d.rectangle([6, by + 1, 8, by + 7], fill=JACKET, outline=OUTLINE)
    d.rectangle([23, by + 1, 25, by + 7], fill=JACKET_D, outline=OUTLINE)
    d.rectangle([6, by + 8, 8, by + 9], fill=SKIN)
    d.rectangle([23, by + 8, 25, by + 9], fill=SKIN_D)

    hy = 7 + bob
    if direction == "up":
        d.ellipse([9, hy, 22, hy + 13], fill=HAIR, outline=OUTLINE)
        d.rectangle([11, hy + 6, 20, hy + 12], fill=HAIR_D)
        d.pieslice([8, hy - 2, 23, hy + 9], 180, 360, fill=CAP, outline=OUTLINE)
        d.rectangle([15, hy + 2, 16, hy + 10], fill=CAP_D)
        d.rectangle([12, hy + 11, 19, hy + 15], fill=SKIN_D)
        d.rounded_rectangle([10, by - 1, 21, by + 7], radius=2, fill=PACK, outline=OUTLINE)
        d.rectangle([12, by, 14, by + 5], fill=PACK_L)
        d.rectangle([18, by, 20, by + 6], fill=PACK_D)
    else:
        d.ellipse([9, hy, 22, hy + 13], fill=SKIN, outline=OUTLINE)
        d.ellipse([11, hy + 8, 20, hy + 12], fill=SKIN_D)
        if direction == "down":
            d.rectangle([11, hy + 2, 12, hy + 3], fill=HAIR)
            d.rectangle([19, hy + 2, 20, hy + 3], fill=HAIR)
            d.rectangle([11, hy + 6, 12, hy + 8], fill=EYE)
            d.rectangle([19, hy + 6, 20, hy + 8], fill=EYE)
            d.point([(11, hy + 6), (19, hy + 6)], fill=(255, 255, 255))
            d.point([(10, hy + 9), (21, hy + 9)], fill=(240, 178, 158))
            d.line([(15, hy + 10), (16, hy + 10)], fill=(180, 100, 88))
        elif direction == "left":
            d.rectangle([9, hy + 2, 12, hy + 8], fill=HAIR)
            d.rectangle([10, hy + 6, 11, hy + 8], fill=EYE)
            d.point([(10, hy + 6)], fill=(255, 255, 255))
            d.point([(8, hy + 9)], fill=(240, 178, 158))
        else:
            d.rectangle([19, hy + 2, 22, hy + 8], fill=HAIR)
            d.rectangle([20, hy + 6, 21, hy + 8], fill=EYE)
            d.point([(21, hy + 6)], fill=(255, 255, 255))
            d.point([(23, hy + 9)], fill=(240, 178, 158))
        # 红色帽子（帽檐朝前）
        d.pieslice([8, hy - 3, 23, hy + 9], 180, 360, fill=CAP, outline=OUTLINE)
        d.rectangle([12, hy - 1, 18, hy + 1], fill=CAP_L)
        d.rectangle([15, hy + 1, 16, hy + 4], fill=(250, 248, 242))
        if direction == "down":
            d.rectangle([8, hy + 3, 23, hy + 5], fill=CAP_D)
            d.line([(8, hy + 3), (23, hy + 3)], fill=CAP_L)
        elif direction == "left":
            d.rectangle([5, hy + 3, 14, hy + 5], fill=CAP_D)
            d.line([(5, hy + 3), (14, hy + 3)], fill=CAP_L)
        else:
            d.rectangle([17, hy + 3, 26, hy + 5], fill=CAP_D)
            d.line([(17, hy + 3), (26, hy + 3)], fill=CAP_L)
    return im


def build_player():
    player = Image.new("RGBA", (3 * S, 4 * S), (0, 0, 0, 0))
    for row_i, name in enumerate(["down", "up", "left", "right"]):
        for col_i in range(3):
            player.paste(draw_player(name, col_i), (col_i * S, row_i * S))
    player.save(os.path.join(OUT, "player_sheet.png"))
    player.resize((3 * S * 4, 4 * S * 4), Image.NEAREST).save(os.path.join(OUT, "_player_preview.png"))


if __name__ == "__main__":
    build()
    build_player()
    print("tileset + player sheet done")
