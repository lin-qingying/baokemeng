# -*- coding: utf-8 -*-
"""Generate pixel-art game map assets from world_v0.2.json (720x360, 1 deg = 2 px)."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "world_v0.2.json")
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)

W, H = 720, 360
PXD = 2.0  # px per degree


def px(lon, lat):
    return ((lon + 180.0) * PXD, (90.0 - lat) * PXD)


def chaikin(points, iterations=2, closed=False):
    pts = list(points)
    for _ in range(iterations):
        n = len(pts)
        if n < 3:
            break
        out = []
        if not closed:
            out.append(pts[0])
        limit = n if closed else n - 1
        for i in range(limit):
            p = pts[i]
            q = pts[(i + 1) % n]
            out.append((p[0] * 0.75 + q[0] * 0.25, p[1] * 0.75 + q[1] * 0.25))
            out.append((p[0] * 0.25 + q[0] * 0.75, p[1] * 0.25 + q[1] * 0.75))
        if not closed:
            out.append(pts[-1])
        pts = out
    return pts


def densify_px(points, step=2.6):
    res = []
    for i in range(len(points) - 1):
        p = px(*points[i])
        q = px(*points[i + 1])
        dist = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(dist / step))
        for j in range(n):
            t = j / n
            res.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    res.append(px(*points[-1]))
    return res


with open(DATA, encoding="utf-8") as f:
    data = json.load(f)

regions = data["regions"]
coasts = data["coasts"]

# ---------------- masks ----------------
land_img = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(land_img)
for poly in coasts:
    d.polygon([px(lon, lat) for lon, lat in poly], fill=255)
land = np.array(land_img) > 127

reg_img = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(reg_img)
for idx, r in enumerate(regions):
    fill = (idx + 1) * 20
    for poly in r["polys"]:
        d.polygon([px(lon, lat) for lon, lat in poly], fill=fill)
reg = np.array(reg_img)

# ---------------- base colors ----------------
PALETTE = {
    1: (108, 170, 86),    # 合众
    2: (104, 160, 118),   # 伽勒尔
    3: (140, 180, 90),    # 卡洛斯
    4: (208, 172, 98),    # 帕底亚
    5: (178, 206, 204),   # 神奥
    6: (118, 172, 92),    # 城都
    7: (148, 180, 90),    # 关都
    8: (92, 172, 104),    # 丰缘
    9: (76, 190, 150),    # 阿罗拉
    10: (82, 186, 186),   # 第十世代
}
WILD = (120, 150, 108)

img = np.zeros((H, W, 3), dtype=np.float32)
img[:, :] = (12, 50, 84)

# ocean depth rings
land_i = Image.fromarray((land * 255).astype(np.uint8))
d1 = (np.array(land_i.filter(ImageFilter.MaxFilter(3))) > 127) & ~land
d3 = (np.array(land_i.filter(ImageFilter.MaxFilter(5))) > 127) & ~land
d7 = (np.array(land_i.filter(ImageFilter.MaxFilter(11))) > 127) & ~land
er1 = np.array(land_i.filter(ImageFilter.MinFilter(3))) > 127
img[d7] = (16, 68, 108)
img[d3] = (22, 84, 128)
img[d1] = (88, 164, 198)

# low frequency variation
rng = np.random.default_rng(11)
low = rng.random((H // 8 + 1, W // 8 + 1))
low_img = Image.fromarray((low * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
lowf = (np.array(low_img).astype(np.float32) / 255.0 - 0.5)

# land base per pixel
lut = np.zeros((256, 3), dtype=np.float32)
for k, v in PALETTE.items():
    lut[k * 20] = v
lut[0] = WILD
base = lut[reg].copy()

lat_grid = 90.0 - (np.arange(H) + 0.5) / PXD
lon_grid = (np.arange(W) + 0.5) / PXD - 180.0
lat2d = np.repeat(lat_grid[:, None], W, axis=1)
lon2d = np.repeat(lon_grid[None, :], H, axis=0)

snow = np.array([230, 240, 242], dtype=np.float32)
sand = np.array([222, 190, 110], dtype=np.float32)

# snow caps
snow_mask = ((reg == 5 * 20) & (lat2d > 53 + lowf * 7)) | ((reg == 2 * 20) & (lat2d > 62 + lowf * 4))
base[snow_mask] = snow
# paldea desert
desert = (reg == 4 * 20) & (lat2d > 11) & (lat2d < 31) & (lon2d > -100) & (lon2d < -60) & (lowf > -0.18)
base[desert] = sand

# soften region colour seams (pixel dither)
for _ in range(2):
    dx = int(rng.integers(-2, 3))
    dy = int(rng.integers(-2, 3))
    shifted_reg = np.roll(np.roll(reg, dy, 0), dx, 1)
    shifted_base = np.roll(np.roll(base, dy, 0), dx, 1)
    seam = land & (reg != shifted_reg) & (shifted_reg > 0)
    pick = seam & (rng.random((H, W)) < 0.45)
    base[pick] = shifted_base[pick]

base *= (1.0 + lowf[..., None] * 0.16)
noise = rng.normal(0.0, 0.04, (H, W, 1)).astype(np.float32)
land_rgb = np.clip(base * (1.0 + noise), 0, 255)
img[land] = land_rgb[land]

# ocean subtle variation + waves
ocean_noise = rng.normal(0.0, 0.03, (H, W, 1)).astype(np.float32)
img[~land] = np.clip(img[~land] * (1.0 + ocean_noise[~land]), 0, 255)

# coastline dark edge
edge = land & ~er1
img[edge] = img[edge] * 0.62

out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
draw = ImageDraw.Draw(out)

# ---------------- ocean waves ----------------
for _ in range(260):
    rx = int(rng.integers(2, W - 4))
    ry = int(rng.integers(2, H - 2))
    if not land[ry, rx] and not land[ry, rx + 2] and not land[ry - 1, rx] and not land[ry + 1, rx]:
        c = (30, 84, 122) if d7[ry, rx] else (22, 66, 100)
        draw.line([(rx, ry), (rx + 2, ry)], fill=c)

# ---------------- lakes ----------------
LAKES = [(60, 56, 3), (92, 58, 2), (-118, 38, 3), (2, -30, 3), (-74, 40, 2), (-86, 18, 2), (46, 30, 2)]
for lon, lat, r in LAKES:
    cx, cy = px(lon, lat)
    draw.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(58, 146, 204), outline=(36, 108, 160))

# ---------------- rivers ----------------
for r in data["rivers"]:
    pts = chaikin([px(lon, lat) for lon, lat in r["points"]], 2, False)
    w = 2 if float(r["width"]) >= 3.0 else 1
    draw.line(pts, fill=(72, 168, 220), width=w)
    if w == 2:
        draw.line([(x, y - 1) for x, y in pts], fill=(122, 202, 236), width=1)

# ---------------- trees / hills / dunes ----------------
green_ids = {1 * 20, 3 * 20, 6 * 20, 7 * 20, 8 * 20, 9 * 20, 10 * 20}
for _ in range(900):
    rx = int(rng.integers(1, W - 2))
    ry = int(rng.integers(1, H - 2))
    if not land[ry, rx]:
        continue
    rid = int(reg[ry, rx])
    if rid in green_ids and not snow_mask[ry, rx] and lowf[ry, rx] > -0.18:
        draw.point((rx, ry), fill=(58, 122, 64))
        draw.point((rx, ry + 1), fill=(42, 92, 52))
        if rx + 1 < W:
            draw.point((rx + 1, ry), fill=(84, 150, 78))
            draw.point((rx + 1, ry + 1), fill=(42, 92, 52))
        draw.point((rx, ry + 2), fill=(78, 62, 42))
    elif snow_mask[ry, rx] and (ry % 3 == 0):
        # snow pines
        draw.point((rx, ry), fill=(48, 96, 88))
        draw.point((rx, ry + 1), fill=(36, 78, 72))
        draw.point((rx, ry + 2), fill=(92, 74, 56))

# desert dunes
desert_px = np.argwhere(desert)
if len(desert_px) > 0:
    for _ in range(90):
        i = int(rng.integers(0, len(desert_px)))
        ry, rx = int(desert_px[i][0]), int(desert_px[i][1])
        if 0 < rx < W - 3 and 0 < ry < H - 1:
            draw.line([(rx, ry), (rx + 2, ry)], fill=(238, 212, 140))
            draw.point((rx + 3, ry + 1), fill=(176, 144, 78))

# ---------------- mountains ----------------
def draw_range(pts, size, snow_range):
    if snow_range:
        shadow, mid, top, cap = (112, 132, 142), (192, 208, 214), (228, 238, 240), (252, 255, 255)
    else:
        shadow, mid, top, cap = (86, 80, 66), (132, 122, 100), (168, 156, 128), None
    tall = 5 if size >= 1.0 else 4
    for i, (x, y) in enumerate(pts):
        ix, iy = int(round(x)), int(round(y))
        draw.line([(ix - 3, iy + 1), (ix + 3, iy + 1)], fill=shadow)
        draw.line([(ix - 2, iy), (ix + 2, iy)], fill=mid)
        draw.line([(ix - 1, iy - 1), (ix + 1, iy - 1)], fill=top)
        draw.point((ix, iy - 2), fill=cap if cap else top)
        if tall >= 5:
            draw.point((ix, iy - 3), fill=cap if cap else top)


for m in data["mountains"]:
    pts = densify_px(m["points"], 2.8)
    draw_range(pts, float(m["size"]), bool(m["snow"]))

# hoenn volcano
vx, vy = px(10, -14)
for dx in range(-4, 5):
    h = 4 - abs(dx)
    draw.line([(vx + dx, vy + 4 - h), (vx + dx, vy + 4)], fill=(104, 88, 72))
draw.rectangle([vx - 1, vy - 2, vx + 1, vy - 1], fill=(224, 96, 48))
draw.point((vx, vy - 3), fill=(255, 196, 88))

out.save(os.path.join(OUT, "world_pixel.png"))

# ---------------- mask ----------------
mask = np.zeros((H, W, 3), dtype=np.uint8)
mask[:, :, 0] = reg
mask[:, :, 1] = np.where(land, 255, 0)
Image.fromarray(mask, "RGB").save(os.path.join(OUT, "world_mask.png"))

# ---------------- trainer sprite 16x16 ----------------
PAL = {
    ".": (0, 0, 0, 0),
    "r": (214, 69, 61, 255),
    "R": (170, 44, 40, 255),
    "s": (242, 201, 160, 255),
    "S": (214, 168, 128, 255),
    "k": (30, 30, 34, 255),
    "b": (47, 109, 181, 255),
    "B": (32, 78, 140, 255),
    "p": (42, 53, 80, 255),
    "y": (255, 209, 102, 255),
}
SPRITE = [
    "................",
    ".....RRRRRR.....",
    "....RrrrrrrR....",
    "....RrrrrrrR....",
    "....SssssssS....",
    "....sskssksss...",
    "....ssssssss....",
    ".....SssssS.....",
    "...ybbbbbbbby...",
    "..ybbbbbbbbbbY..",
    "..sbBbbbbbbBs...",
    "..sbbbbbbbbbs...",
    "...bbbbbbbb.....",
    "....pppppp......",
    "....pp..pp......",
    "....kk..kk......",
]
im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
for yy, row in enumerate(SPRITE):
    for xx, ch in enumerate(row[:16]):
        if ch in PAL:
            im.putpixel((xx, yy), PAL[ch])
im.save(os.path.join(OUT, "trainer.png"))

out.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, "world_pixel_preview.png"))
print("done", out.size)
