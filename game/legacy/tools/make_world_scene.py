# -*- coding: utf-8 -*-
"""宝可梦星球 · 世界地图生成器

以 legacy/map_v0.2/prototype_v0.1.webp（地图设计原型）为输入：
  1. 逐像素识别海洋 / 浅海 / 雪原 / 雪山 / 山脉 / 森林 / 草原 / 沙漠 / 火山
  2. 去掉原型上的文字标签、图例、标题、比例尺、云朵，并修补被遮住的地形
  3. 下采样成 450×225 图块（16px/格，共 7200×3600px）
  4. 细分内陆湖泊/河流，补海岸沙滩，清理噪点
  5. 按十地区中心点划分地区归属
输出（相对 game/legacy/）：
  data/world_scene.txt       450×225 地形字符
  data/world_regions.txt     450×225 地区归属（. = 海，0-9 = 地区序号）
  data/world_scene_meta.json 图块索引表、地区标签、海域标签、可通行信息
  assets/world_tileset.png   8 列 × 8 行 16×16 图块集
  assets/_world_preview.png  3 倍预览图
"""
import json
import math
import os
import random
from collections import deque

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # game/legacy/
REPO = os.path.dirname(os.path.dirname(ROOT))                        # 仓库根目录
PROTO = os.path.join(REPO, "legacy", "map_v0.2", "prototype_v0.1.webp")
OUT_ASSETS = os.path.join(ROOT, "assets")
OUT_DATA = os.path.join(ROOT, "data")
os.makedirs(OUT_ASSETS, exist_ok=True)

S = 16                      # 图块像素
TW, TH = 450, 225           # 图块数
DEG = 0.8                   # 每格经纬度

# ---------------- 像素类别 ----------------
UNK, WHITE, GRAY, DEEP, OCEAN, SHALLOW, FOREST, GRASS, MEADOW, DESERT, ARID, VOLC = range(12)
N_CLS = 12

# ---------------- 图块地形 ----------------
T_DEEP, T_OCEAN, T_SHALLOW, T_BEACH, T_GRASS, T_MEADOW, T_FOREST, T_TALL, T_HILLS, \
    T_MOUNTAIN, T_SNOWMTN, T_SNOW, T_TUNDRA, T_DESERT, T_ARID, T_RIVER, T_LAKE, T_VOLCANO = range(18)
T_CHAR = {
    T_DEEP: "~", T_OCEAN: "-", T_SHALLOW: "=", T_BEACH: "b", T_GRASS: "g", T_MEADOW: "m",
    T_FOREST: "F", T_TALL: ",", T_HILLS: "h", T_MOUNTAIN: "M", T_SNOWMTN: "S", T_SNOW: "s",
    T_TUNDRA: "t", T_DESERT: "d", T_ARID: "r", T_RIVER: "w", T_LAKE: "l", T_VOLCANO: "v",
}
WATER_TILES = {T_DEEP, T_OCEAN, T_SHALLOW, T_RIVER, T_LAKE}
SEA_TILES = {T_DEEP, T_OCEAN, T_SHALLOW}

# ---------------- 原型上的覆盖物（原图像素坐标） ----------------
# 地区标签（深色圆角底 + 图标 + 白字）
LABEL_BOXES = [
    (106, 271, 302, 332),    # 合众
    (470, 128, 658, 188),    # 伽勒尔
    (464, 278, 664, 338),    # 卡洛斯
    (388, 446, 604, 506),    # 帕底亚
    (1248, 98, 1434, 160),   # 神奥
    (1032, 230, 1218, 292),  # 城都
    (1298, 276, 1482, 340),  # 关都
    (760, 606, 982, 670),    # 丰缘
    (1146, 642, 1336, 706),  # 阿罗拉
    (1456, 514, 1686, 578),  # 第十世代
]
# 海域名
SEA_LABEL_BOXES = [
    (836, 38, 924, 84),      # 北洋
    (824, 408, 960, 454),    # 中央海域
    (1632, 334, 1714, 380),  # 东洋
    (988, 808, 1074, 854),   # 南洋
]
# 标题 / 图例 / 比例尺 / 罗盘
UI_BOXES = [
    (0, 0, 334, 48),
    (0, 602, 164, 887),
    (1320, 822, 1774, 887),
    (1628, 44, 1738, 186),
]
# 神奥东北的冰雪岛（白色但不是云）
ICE_ISLAND_BOX = (1528, 118, 1632, 202)

# ---------------- 十地区（原型标签中心像素位置） ----------------
REGIONS = [
    # key, 中文名, 英文名, 标签底色, 标签中心(原图像素)
    ("unova", "合众地区", "UNOVA", "#8f5fd6", 204, 300),
    ("galar", "伽勒尔地区", "GALAR", "#3f7fd6", 562, 157),
    ("kalos", "卡洛斯地区", "KALOS", "#4a90d9", 564, 307),
    ("paldea", "帕底亚地区", "PALDEA", "#e05a8a", 495, 475),
    ("sinnoh", "神奥地区", "SINNOH", "#4aa3e0", 1341, 129),
    ("johto", "城都地区", "JOHTO", "#e0a93a", 1124, 261),
    ("kanto", "关都地区", "KANTO", "#e04a4a", 1390, 307),
    ("hoenn", "丰缘地区", "HOENN", "#e05050", 871, 638),
    ("alola", "阿罗拉地区", "ALOLA", "#3fb8a0", 1240, 673),
    ("gen10", "第十世代地区", "GEN X", "#9b59d0", 1570, 545),
]
SEAS = [
    ("北洋", 878, 61),
    ("中央海域", 892, 431),
    ("东洋", 1672, 356),
    ("南洋", 1030, 831),
]


# =====================================================================
# 1. 像素识别
# =====================================================================
def classify_pixels(rgb):
    """rgb: (H,W,3) float 0..1 -> (H,W) uint8 类别"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = rgb.max(-1)
    mn = rgb.min(-1)
    d = mx - mn
    v = mx
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0.0)
    h = np.zeros_like(mx)
    m = d > 1e-6
    dd = np.maximum(d, 1e-6)
    rc = np.where(m, (mx - r) / dd, 0.0)
    gc = np.where(m, (mx - g) / dd, 0.0)
    bc = np.where(m, (mx - b) / dd, 0.0)
    h = np.where(mx == r, bc - gc, np.where(mx == g, 2.0 + rc - bc, 4.0 + gc - rc))
    h = (h / 6.0) % 1.0 * 360.0

    # 雪/冰：白 & 淡蓝阴影；雪影和板岩算岩石；海水只认青蓝或高饱和深蓝
    icy = (h > 196) & (h < 236) & (s < 0.45) & (v > 0.72)
    white = ((s < 0.28) & (v > 0.74) & (h > 165)) | icy
    slate = (h > 195) & (h < 236) & (s < 0.5) & (v > 0.2) & (v <= 0.72)
    gray = (((s < 0.28) & (v > 0.16) & (v <= 0.74)) | slate) & ~white
    # 海水：亮青色（浅海/近岸，v>0.62 且 s≥0.25）或 高饱和深蓝（深海/海洋，s≥0.72 且 v≥0.40）。
    # 山脊/雪原的灰青阴影（s 0.3-0.65, v 0.4-0.55）不算水。
    bright = v > 0.62
    water = (h > 176) & (h < 232) & ~white & ~gray & (
        (bright & (s >= 0.25)) | (~bright & (s >= 0.72) & (v >= 0.40))
    )
    shallow = water & ((v > 0.66) | ((s < 0.55) & (v > 0.60)))
    deep = water & (v < 0.55)
    ocean = water & ~shallow & ~deep
    green = (h > 62) & (h < 178) & (s >= 0.25) & (v > 0.2) & ~white
    forest = green & (v < 0.52)
    grass = green & (v >= 0.52)
    meadow = green & (v > 0.76) & (h < 115)
    desertish = (h >= 12) & (h <= 62) & (s >= 0.22) & (v > 0.42) & ~green
    desert = desertish & (v > 0.62)
    arid = desertish & (v <= 0.62)
    # 火山只在丰缘火山口附近生效（其余棕褐色算旱地）
    volc = (h < 42) & (s >= 0.3) & (v > 0.28) & (v <= 0.62) & ~green
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    near_volc = ((xx - 1042) ** 2 + (yy - 588) ** 2) <= 36 ** 2
    volc &= near_volc

    cls = np.zeros(rgb.shape[:2], np.uint8)
    cls[white] = WHITE
    cls[gray] = GRAY
    cls[deep] = DEEP
    cls[ocean] = OCEAN
    cls[shallow] = SHALLOW
    cls[forest] = FOREST
    cls[grass] = GRASS
    cls[meadow] = MEADOW
    cls[desert] = DESERT
    cls[arid] = ARID
    cls[volc] = VOLC
    return cls


def components(mask, conn8=True):
    """连通域：返回 [(pixels, bbox)]"""
    H, W = mask.shape
    seen = np.zeros((H, W), bool)
    out = []
    nbrs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if conn8:
        nbrs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)])
        seen[y0, x0] = True
        pix = []
        x_min = x_max = x0
        y_min = y_max = y0
        while q:
            y, x = q.popleft()
            pix.append((y, x))
            if x < x_min: x_min = x
            if x > x_max: x_max = x
            if y < y_min: y_min = y
            if y > y_max: y_max = y
            for dy, dx in nbrs:
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        out.append((pix, (x_min, y_min, x_max, y_max)))
    return out


def inpaint(cls):
    """把 UNK 像素按邻域多数类逐层填满。"""
    H, W = cls.shape
    offsets = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    unknown = cls == UNK
    total = int(unknown.sum())
    done = 0
    while unknown.any():
        known = ~unknown
        nb_known = np.zeros((H, W), bool)
        for dy, dx in offsets:
            sh = np.zeros((H, W), bool)
            ys = slice(max(0, dy), H + min(0, dy))
            xs = slice(max(0, dx), W + min(0, dx))
            yd = slice(max(0, -dy), H + min(0, -dy))
            xd = slice(max(0, -dx), W + min(0, -dx))
            sh[yd, xd] = known[ys, xs]
            nb_known |= sh
        frontier = unknown & nb_known
        if not frontier.any():
            break
        fy, fx = np.nonzero(frontier)
        counts = np.zeros((len(fy), N_CLS), np.int16)
        rows = np.arange(len(fy))
        for dy, dx in offsets:
            ny = np.clip(fy + dy, 0, H - 1)
            nx = np.clip(fx + dx, 0, W - 1)
            c = cls[ny, nx]
            valid = c != UNK
            counts[rows[valid], c[valid]] += 1
        best = counts.argmax(1)
        cls[fy, fx] = best.astype(np.uint8)
        unknown[fy, fx] = False
        done += len(fy)
    return cls


def clean_and_trace():
    im = Image.open(PROTO).convert("RGB")
    W0, H0 = im.size
    rgb = np.array(im).astype(np.float32) / 255.0
    cls = classify_pixels(rgb)

    # 1) 覆盖物遮挡 -> UNK
    for (x0, y0, x1, y1) in LABEL_BOXES + SEA_LABEL_BOXES + UI_BOXES:
        cls[max(0, y0):min(H0, y1), max(0, x0):min(W0, x1)] = UNK

    # 2) 云朵：不接陆地的白/灰团块（冰雪岛除外）
    nonwater = (cls != DEEP) & (cls != OCEAN) & (cls != SHALLOW) & (cls != UNK)
    ix0, iy0, ix1, iy1 = ICE_ISLAND_BOX
    for pix, (bx0, by0, bx1, by1) in components(nonwater):
        n = len(pix)
        ys = np.fromiter((p[0] for p in pix), np.int32, n)
        xs = np.fromiter((p[1] for p in pix), np.int32, n)
        vals = cls[ys, xs]
        whitegray = float(((vals == WHITE) | (vals == GRAY)).sum()) / n
        solid = float(np.isin(vals, [FOREST, GRASS, MEADOW, DESERT, ARID, VOLC]).sum()) / n
        is_ice_island = (bx0 >= ix0 - 6 and bx1 <= ix1 + 6 and by0 >= iy0 - 6 and by1 <= iy1 + 6)
        if not is_ice_island and solid < 0.12 and whitegray > 0.7:
            cls[ys, xs] = UNK
    # 云影：不挨着陆地的浅海孤块
    landmask = (cls != DEEP) & (cls != OCEAN) & (cls != SHALLOW) & (cls != UNK)
    near_land = np.zeros_like(landmask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ys = slice(max(0, dy), H0 + min(0, dy))
            xs = slice(max(0, dx), W0 + min(0, dx))
            yd = slice(max(0, -dy), H0 + min(0, -dy))
            xd = slice(max(0, -dx), W0 + min(0, -dx))
            near_land[yd, xd] |= landmask[ys, xs]
    for pix, _ in components(cls == SHALLOW, conn8=False):
        n = len(pix)
        ys = np.fromiter((p[0] for p in pix), np.int32, n)
        xs = np.fromiter((p[1] for p in pix), np.int32, n)
        if not near_land[ys, xs].any():
            cls[ys, xs] = UNK

    # 3) 修补遮挡
    cls = inpaint(cls)
    return cls, W0, H0


# =====================================================================
# 2. 下采样成图块
# =====================================================================
def to_tiles(cls, W0, H0):
    pad_h = TH * 4 - H0
    pad_w = TW * 4 - W0
    cp = np.pad(cls, ((0, pad_h), (0, pad_w)), mode="edge")
    blocks = cp.reshape(TH, 4, TW, 4).transpose(0, 2, 1, 3).reshape(TH, TW, 16)
    counts = np.stack([(blocks == k).sum(-1) for k in range(N_CLS)], axis=0).astype(np.int16)

    water = counts[DEEP] + counts[OCEAN] + counts[SHALLOW]
    white = counts[WHITE]
    gray = counts[GRAY]
    green = counts[FOREST] + counts[GRASS] + counts[MEADOW]
    forest = counts[FOREST]
    grass = counts[GRASS] + counts[MEADOW]
    desert = counts[DESERT]
    arid = counts[ARID]
    volc = counts[VOLC]

    tiles = np.zeros((TH, TW), np.uint8)
    for y in range(TH):
        for x in range(TW):
            w = int(water[y, x])
            if w > 8:
                wc = (int(counts[DEEP, y, x]), int(counts[OCEAN, y, x]), int(counts[SHALLOW, y, x]))
                tiles[y, x] = [T_DEEP, T_OCEAN, T_SHALLOW][wc.index(max(wc))]
                continue
            wh, gr = int(white[y, x]), int(gray[y, x])
            gv, fo = int(green[y, x]), int(forest[y, x])
            ds, ar, vo = int(desert[y, x]), int(arid[y, x]), int(volc[y, x])
            if wh >= 3 and gr >= 2:
                t = T_SNOWMTN
            elif wh >= 8:
                t = T_SNOW
            elif gr >= 5 and gr >= wh:
                t = T_MOUNTAIN
            elif wh + gr >= 10:
                t = T_SNOWMTN if wh >= gr else T_MOUNTAIN
            elif vo >= 5 and vo >= max(gv, ds + ar):
                t = T_VOLCANO
            elif ds + ar > 0 and ds + ar >= gv:
                t = T_DESERT if ds >= ar else T_ARID
            else:
                if fo > gv - fo:
                    t = T_FOREST
                elif int(counts[MEADOW, y, x]) >= 3:
                    t = T_MEADOW
                else:
                    t = T_GRASS
            tiles[y, x] = t
    return tiles


# =====================================================================
# 3. 后处理
# =====================================================================
def hash2(x, y):
    v = (x * 73856093) ^ (y * 19349663)
    v = (v ^ (v >> 13)) * 1274126177
    return (v ^ (v >> 16)) & 0x7FFFFFFF


def neighbors8(y, x):
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            ny, nx = y + dy, x + dx
            if 0 <= ny < TH and 0 <= nx < TW:
                yield ny, nx


def postprocess(tiles):
    t = tiles.copy()

    # 1) 内陆水域：不与外海相连的水块 -> 湖泊 / 河流
    sea = np.isin(t, list(SEA_TILES))
    seen = np.zeros((TH, TW), bool)
    for y in range(TH):
        for x in range(TW):
            if not sea[y, x] or seen[y, x]:
                continue
            q = deque([(y, x)])
            seen[y, x] = True
            comp = []
            touches_edge = False
            while q:
                cy, cx = q.popleft()
                comp.append((cy, cx))
                if cy == 0 or cx == 0 or cy == TH - 1 or cx == TW - 1:
                    touches_edge = True
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < TH and 0 <= nx < TW and sea[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        q.append((ny, nx))
            if not touches_edge:
                kind = T_LAKE if len(comp) >= 24 else T_RIVER
                for cy, cx in comp:
                    t[cy, cx] = kind

    # 2) 噪点清理：孤立单格并入周围多数类
    def is_land(v):
        return v not in (T_DEEP, T_OCEAN, T_SHALLOW)

    for _ in range(2):
        src = t.copy()
        for y in range(TH):
            for x in range(TW):
                v = int(src[y, x])
                if v in (T_DEEP, T_OCEAN, T_SHALLOW, T_SNOW, T_SNOWMTN, T_MOUNTAIN, T_VOLCANO, T_LAKE, T_RIVER):
                    continue
                same = 0
                cnt = {}
                for ny, nx in neighbors8(y, x):
                    nv = int(src[ny, nx])
                    if nv == v:
                        same += 1
                    if is_land(nv):
                        cnt[nv] = cnt.get(nv, 0) + 1
                if same == 0 and cnt:
                    best, bc = max(cnt.items(), key=lambda kv: kv[1])
                    if bc >= 5:
                        t[y, x] = best
        # 陆地里被四面围住的单格水 -> 填掉
        src = t.copy()
        for y in range(1, TH - 1):
            for x in range(1, TW - 1):
                v = int(src[y, x])
                if v not in (T_SHALLOW, T_RIVER, T_LAKE):
                    continue
                n4 = [int(src[y - 1, x]), int(src[y + 1, x]), int(src[y, x - 1]), int(src[y, x + 1])]
                if all(is_land(n) for n in n4):
                    cnt = {}
                    for n in n4:
                        cnt[n] = cnt.get(n, 0) + 1
                    t[y, x] = max(cnt.items(), key=lambda kv: kv[1])[0]

    # 2.2) 雪线约束：只有北部（神奥/伽勒尔/合众北）和西脊山脉/帕底亚西山允许积雪
    for y in range(TH):
        for x in range(TW):
            v = int(t[y, x])
            if v == T_SNOW and y > 62:
                cnt = {}
                for ny, nx in neighbors8(y, x):
                    nv = int(t[ny, nx])
                    if nv not in SEA_TILES and nv != T_SNOW:
                        cnt[nv] = cnt.get(nv, 0) + 1
                if cnt:
                    t[y, x] = max(cnt.items(), key=lambda kv: kv[1])[0]
            elif v == T_SNOWMTN and y > 62 and x > 95:
                t[y, x] = T_MOUNTAIN

    # 2.5) 海水分层去噪：把深海/海洋/浅海里的细碎条纹抹平
    water_ids = (T_DEEP, T_OCEAN, T_SHALLOW)
    for _ in range(2):
        src = t.copy()
        for y in range(TH):
            for x in range(TW):
                v = int(src[y, x])
                if v not in water_ids:
                    continue
                cnt = {v: 0}
                total = 0
                for ny, nx in neighbors8(y, x):
                    nv = int(src[ny, nx])
                    if nv in water_ids:
                        total += 1
                        cnt[nv] = cnt.get(nv, 0) + 1
                if total >= 5:
                    best, bc = max(cnt.items(), key=lambda kv: kv[1])
                    if best != v and bc >= 5:
                        t[y, x] = best

    # 3) 海岸沙滩：靠海的绿色/旱地格，按概率变沙滩
    src = t.copy()
    for y in range(TH):
        for x in range(TW):
            v = int(src[y, x])
            if v not in (T_GRASS, T_MEADOW, T_FOREST, T_TALL, T_HILLS, T_DESERT, T_ARID):
                continue
            near_sea = False
            for ny, nx in neighbors8(y, x):
                if int(src[ny, nx]) in SEA_TILES:
                    near_sea = True
                    break
            if near_sea and hash2(x, y) % 10 < 8:
                t[y, x] = T_BEACH
    return t


def assign_regions(tiles, W0, H0):
    seeds = []
    for i, (key, zh, en, color, px, py) in enumerate(REGIONS):
        seeds.append((i, px * TW / W0, py * TH / H0))
    # 丰缘东侧离岛补一个种子，避免被划进阿罗拉
    seeds.append((7, 1104 * TW / W0, 640 * TH / H0))
    reg = np.full((TH, TW), -1, np.int8)
    for y in range(TH):
        for x in range(TW):
            if tiles[y, x] in SEA_TILES or tiles[y, x] in (T_RIVER, T_LAKE):
                continue
            best = 0
            bd = 1e18
            for i, sx, sy in seeds:
                d = (x - sx) ** 2 + (y - sy) ** 2
                if d < bd:
                    bd = d
                    best = i
            reg[y, x] = best
    return reg


# =====================================================================
# 4. 图块美术
# =====================================================================
def new_tile(c):
    return Image.new("RGB", (S, S), c)


def put(im, x, y, c):
    if 0 <= x < S and 0 <= y < S:
        im.putpixel((x, y), c)


def water_tile(base, dark, light, seed, dashes=3):
    r = random.Random(seed)
    im = new_tile(base)
    for _ in range(dashes):
        y = r.randrange(1, S - 1)
        x = r.randrange(0, S - 5)
        ln = r.randrange(2, 5)
        col = light if r.random() < 0.7 else dark
        for i in range(ln):
            put(im, x + i, y, col)
    for _ in range(5):
        put(im, r.randrange(S), r.randrange(S), dark)
    return im


def speck_tile(base, colors, seed, n=12):
    r = random.Random(seed)
    im = new_tile(base)
    for _ in range(n):
        x, y = r.randrange(S), r.randrange(S)
        put(im, x, y, colors[r.randrange(len(colors))])
    return im


def grass_tile(seed, flowers=False):
    r = random.Random(seed)
    im = new_tile((110, 176, 90))
    for _ in range(6):
        x = r.randrange(1, S - 2)
        y = r.randrange(1, S - 2)
        put(im, x, y, (86, 148, 72))
        put(im, x + 1, y, (86, 148, 72))
        put(im, x, y - 1, (140, 202, 110))
    if flowers:
        for _ in range(2):
            x, y = r.randrange(2, S - 3), r.randrange(2, S - 3)
            col = r.choice([(244, 240, 210), (248, 214, 104), (238, 132, 128)])
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                put(im, x + dx, y + dy, col)
    return im


def meadow_tile(seed):
    r = random.Random(seed)
    im = new_tile((128, 192, 100))
    for _ in range(5):
        x = r.randrange(1, S - 2)
        y = r.randrange(1, S - 2)
        put(im, x, y, (102, 166, 84))
        put(im, x + 1, y, (102, 166, 84))
    for _ in range(3):
        x, y = r.randrange(2, S - 3), r.randrange(2, S - 3)
        col = r.choice([(250, 246, 220), (252, 216, 110), (240, 140, 150)])
        put(im, x, y, col)
        put(im, x + 1, y, col)
        put(im, x, y + 1, col)
    return im


def tree(im, cx, cy, scale=1):
    """画一棵小树：cx,cy 为树冠中心"""
    crown = (46, 120, 68)
    dark = (26, 82, 48)
    light = (82, 158, 88)
    trunk = (92, 62, 40)
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if abs(dx) + abs(dy) <= 3:
                put(im, cx + dx, cy + dy, crown)
    for dx, dy in ((-2, -1), (-1, -2), (-2, 0), (0, -2), (1, -2), (-1, -1), (0, -1), (1, -1), (-2, 1)):
        put(im, cx + dx, cy + dy, light)
    for dx, dy in ((2, 0), (2, 1), (1, 1), (0, 2), (-1, 2), (2, -1), (1, 2)):
        put(im, cx + dx, cy + dy, dark)
    put(im, cx, cy + 3, trunk)
    put(im, cx, cy + 4, trunk)


def forest_tile(seed):
    r = random.Random(seed)
    im = new_tile((30, 92, 56))
    spots = [(4, 4), (11, 5), (5, 11), (12, 12)]
    r.shuffle(spots)
    for cx, cy in spots[:3]:
        tree(im, cx + r.randrange(-1, 2), cy + r.randrange(-1, 2))
    # 林下暗部
    for _ in range(6):
        put(im, r.randrange(S), r.randrange(S), (22, 74, 44))
    return im


def tall_tile(seed):
    r = random.Random(seed)
    im = new_tile((74, 142, 68))
    for x in range(1, S - 1, 3):
        h = r.randrange(4, 8)
        for y in range(S - h, S):
            put(im, x, y, (48, 110, 56))
            put(im, x + 1, y, (112, 180, 90) if y < S - 2 else (60, 122, 60))
    return im


def hills_tile(seed):
    r = random.Random(seed)
    im = grass_tile(seed)
    for cx, cy, rx, ry in ((6, 10, 6, 4), (12, 13, 4, 3)):
        for dx in range(-rx, rx + 1):
            for dy in range(-ry, 1):
                if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0:
                    col = (130, 190, 100)
                    if dx < -1 and dy < 0:
                        col = (156, 210, 118)
                    elif dy > -1 and dx > 1:
                        col = (88, 148, 74)
                    put(im, cx + dx, cy + dy, col)
    return im


def mountain_tile(seed, snowy=False):
    r = random.Random(seed)
    if snowy:
        rock_l, rock_d, outline, cap, cap_sh = (150, 158, 170), (86, 94, 108), (52, 58, 70), (246, 251, 255), (188, 206, 224)
        base = (78, 86, 100)
    else:
        rock_l, rock_d, outline, cap, cap_sh = (168, 164, 154), (92, 90, 84), (56, 54, 50), None, None
        base = (100, 98, 92)
    im = new_tile(base)
    peaks = [(4, 15, 12), (11, 15, 10)]
    if r.random() < 0.5:
        peaks = [(6, 15, 13), (12, 14, 8)]
    for cx, base_y, h in peaks:
        for i in range(h):
            y = base_y - i
            w = max(0, int(i * 0.52))
            for dx in range(-w, w + 1):
                x = cx + dx
                put(im, x, y, rock_l if dx <= 0 else rock_d)
            if w >= 1:
                put(im, cx - w - 1, y, outline)
                put(im, cx + w + 1, y, outline)
        if cap is not None:
            for i in range(3):
                y = base_y - h + 1 + i
                w = max(0, int((h - 3 + i) * 0.52))
                for dx in range(-w, w + 1):
                    put(im, cx + dx, y, cap if dx <= 0 else cap_sh)
    # 底部阴影
    for x in range(S):
        if im.getpixel((x, 15)) == base:
            put(im, x, 15, outline)
    return im


def volcano_tile(seed):
    """火山锥：深褐山体 + 山顶橙红熔岩口 + 向下流的岩浆"""
    r = random.Random(seed)
    rock_l, rock_d, rock_o = (126, 92, 70), (78, 58, 48), (48, 36, 32)
    lava, lava_hot, lava_dim = (238, 110, 42), (255, 196, 84), (176, 76, 40)
    im = new_tile(rock_d)
    cx, top, base = 7.5, 2, 15
    for y in range(top, base + 1):
        half = int((y - top) * 0.52) + 1
        for dx in range(-half, half + 1):
            x = int(cx) + dx
            if 0 <= x < S:
                put(im, x, y, rock_l if dx <= 0 else rock_d)
        put(im, int(cx) - half - 1, y, rock_o)
        put(im, int(cx) + half + 1, y, rock_o)
    # 火山口
    for x in range(6, 10):
        put(im, x, top, lava_dim)
    put(im, 7, top, lava_hot)
    put(im, 8, top, lava)
    # 岩浆流
    fx = 8 if seed % 2 == 0 else 7
    for y in range(top + 1, base - 1):
        if y % 3 != 0:
            put(im, fx, y, lava if y < base - 4 else lava_dim)
        if y > top + 4 and y % 4 == 1:
            put(im, fx - 1, y, lava_dim)
    for _ in range(4):
        put(im, r.randrange(1, S - 1), r.randrange(S - 3, S), rock_o)
    return im


def build_tileset():
    T = {}
    # 海洋
    T["deep"] = [water_tile((10, 74, 124), (6, 56, 100), (22, 92, 146), 1 + i, 2) for i in range(3)]
    T["ocean"] = [water_tile((14, 92, 144), (8, 70, 118), (34, 116, 170), 11 + i, 3) for i in range(3)]
    T["shallow"] = [water_tile((66, 164, 188), (40, 134, 164), (128, 208, 224), 21 + i, 4) for i in range(3)]
    # 沙滩
    T["beach"] = [speck_tile((230, 214, 162), [(206, 186, 132), (244, 232, 188), (216, 198, 146)], 31 + i, 14) for i in range(2)]
    # 草原
    T["grass"] = [grass_tile(41 + i) for i in range(3)]
    T["meadow"] = [meadow_tile(51 + i) for i in range(2)]
    T["forest"] = [forest_tile(61 + i) for i in range(4)]
    T["tall"] = [tall_tile(71 + i) for i in range(2)]
    T["hills"] = [hills_tile(81 + i) for i in range(3)]
    # 山地
    T["mountain"] = [mountain_tile(91 + i, False) for i in range(4)]
    T["snowmtn"] = [mountain_tile(101 + i, True) for i in range(4)]
    T["snow"] = [speck_tile((236, 244, 250), [(210, 226, 238), (250, 253, 255), (196, 214, 232)], 111 + i, 10) for i in range(3)]
    T["tundra"] = [speck_tile((152, 174, 156), [(126, 150, 134), (188, 204, 186), (214, 220, 206)], 121 + i, 12) for i in range(2)]
    # 荒漠
    T["desert"] = [speck_tile((232, 206, 136), [(248, 228, 164), (204, 176, 108), (240, 216, 148)], 131 + i, 12) for i in range(3)]
    T["arid"] = [speck_tile((188, 152, 104), [(158, 122, 80), (214, 180, 128), (170, 134, 90)], 141 + i, 12) for i in range(3)]
    # 河流 / 湖泊
    T["river"] = [water_tile((72, 166, 218), (46, 132, 188), (134, 208, 242), 151 + i, 5) for i in range(2)]
    T["lake"] = [water_tile((54, 142, 202), (36, 114, 172), (108, 186, 232), 161 + i, 4) for i in range(2)]
    T["volcano"] = [volcano_tile(171 + i) for i in range(2)]

    order = ["deep", "ocean", "shallow", "beach", "grass", "meadow", "forest", "tall", "hills",
             "mountain", "snowmtn", "snow", "tundra", "desert", "arid", "river", "lake", "volcano"]
    char_of = {"deep": "~", "ocean": "-", "shallow": "=", "beach": "b", "grass": "g", "meadow": "m",
               "forest": "F", "tall": ",", "hills": "h", "mountain": "M", "snowmtn": "S", "snow": "s",
               "tundra": "t", "desert": "d", "arid": "r", "river": "w", "lake": "l", "volcano": "v"}
    index = {}
    tiles = []
    for name in order:
        index[char_of[name]] = []
        for im in T[name]:
            index[char_of[name]].append(len(tiles))
            tiles.append(im)
    cols = 8
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * S, rows * S), (0, 0, 0))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * S, (i // cols) * S))
    return sheet, index, rows


PREVIEW = {
    T_DEEP: (10, 74, 124), T_OCEAN: (14, 92, 144), T_SHALLOW: (66, 164, 188), T_BEACH: (230, 214, 162),
    T_GRASS: (110, 176, 90), T_MEADOW: (128, 192, 100), T_FOREST: (34, 98, 58), T_TALL: (74, 142, 68),
    T_HILLS: (126, 186, 98), T_MOUNTAIN: (126, 122, 114), T_SNOWMTN: (196, 208, 220), T_SNOW: (236, 244, 250),
    T_TUNDRA: (152, 174, 156), T_DESERT: (232, 206, 136), T_ARID: (188, 152, 104), T_RIVER: (72, 166, 218),
    T_LAKE: (54, 142, 202), T_VOLCANO: (190, 96, 52),
}
REGION_PREVIEW = [
    (150, 100, 214), (80, 130, 214), (90, 150, 220), (224, 100, 140), (90, 170, 224),
    (224, 176, 70), (224, 90, 90), (224, 96, 96), (70, 190, 168), (160, 100, 214),
]


def main():
    cls, W0, H0 = clean_and_trace()
    print("traced", W0, H0)
    tiles = to_tiles(cls, W0, H0)
    tiles = postprocess(tiles)
    reg = assign_regions(tiles, W0, H0)

    # 写 ASCII 地形
    rows = ["".join(T_CHAR[int(v)] for v in tiles[y]) for y in range(TH)]
    with open(os.path.join(OUT_DATA, "world_scene.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    # 写地区归属
    rrows = []
    for y in range(TH):
        line = []
        for x in range(TW):
            r = int(reg[y, x])
            line.append("." if r < 0 else (str(r) if r < 10 else chr(ord("a") + r - 10)))
        rrows.append("".join(line))
    with open(os.path.join(OUT_DATA, "world_regions.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rrows) + "\n")

    # 图块集
    sheet, index, rows_n = build_tileset()
    sheet.save(os.path.join(OUT_ASSETS, "world_tileset.png"))

    # 元数据
    meta = {
        "tile_size": S,
        "map_tiles": [TW, TH],
        "tileset_cols": 8,
        "tileset_rows": rows_n,
        "tiles": index,
        "solid": ["~", "-", "=", "w", "l", "M", "S", "v"],
        "labels": [
            {
                "id": key, "text": zh, "en": en, "color": color,
                "tx": round(px * TW / W0, 1), "ty": round(py * TH / H0, 1),
            }
            for key, zh, en, color, px, py in REGIONS
        ],
        "seas": [
            {"text": txt, "tx": round(px * TW / W0, 1), "ty": round(py * TH / H0, 1)}
            for txt, px, py in SEAS
        ],
    }
    with open(os.path.join(OUT_DATA, "world_scene_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    # 预览
    prev = np.zeros((TH, TW, 3), np.uint8)
    for y in range(TH):
        for x in range(TW):
            prev[y, x] = PREVIEW[int(tiles[y, x])]
    Image.fromarray(prev).resize((TW * 4, TH * 4), Image.NEAREST).save(os.path.join(OUT_ASSETS, "_world_preview.png"))

    vals, cnts = np.unique(tiles, return_counts=True)
    inv = {k: v for k, v in T_CHAR.items()}
    print("tiles:", {inv[int(v)]: int(c) for v, c in zip(vals, cnts)})
    rv, rc = np.unique(reg, return_counts=True)
    print("regions:", {int(v): int(c) for v, c in zip(rv, rc)})
    print("done")


if __name__ == "__main__":
    main()
