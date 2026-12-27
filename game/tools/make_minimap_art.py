# -*- coding: utf-8 -*-
"""宝可梦星球 · 原创小地图彩绘底图生成器（Pillow，纯手绘程序化绘制，无第三方素材）

用法（真实 Python）：
    C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe tools/make_minimap_art.py
输出：
    assets/ui/minimap/route3_terrain.png   （404×404，对应游戏内 202px 圆形小地图 2x 图）
数据来源与 ui/demo/mock_game_data.gd 的 3 号道路占位地图一致：
    草地 / 林地树冠簇 / 带岸线的池塘与溪流 / 土路（主路 + 支路）/ 屋顶 / 明暗层次
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui", "minimap")
OUT_SIZE = 404    # 2x of 202
S = 6             # 内部超采样倍率（100 地图单位 → 600px 画布）
W = 100 * S

# ---- 与 mock_game_data._build_map() 对齐的地图数据 ----
ROAD_MAIN = [(6, 96), (14, 86), (22, 76), (30, 68), (38, 60), (46, 52), (52, 45),
             (58, 38), (66, 31), (74, 24), (84, 17), (96, 10)]
ROAD_MAIN_W = 5.0
ROAD_BRANCH = [(30, 68), (38, 72), (48, 76), (60, 78)]
ROAD_BRANCH_W = 3.0
POND = (79, 58)
POND_R = 13.0
AREAS = [(6, 66, 15, 9), (32, 44, 17, 10), (54, 58, 14, 8), (68, 12, 14, 8)]
BUILDINGS = [(21, 71, 3.4, 2.6), (25, 69, 4.0, 3.0), (69, 25, 3.6, 2.8),
             (73.5, 21.5, 4.4, 3.2), (45, 47, 3.0, 2.4)]
TREES = [(8, 12), (16, 20), (25, 14), (34, 20), (44, 12), (54, 18), (63, 11), (72, 9),
         (9, 30), (18, 36), (27, 32), (36, 38), (45, 31), (64, 46), (10, 44), (17, 52),
         (26, 50), (12, 58), (60, 52), (94, 46), (90, 58), (68, 66), (74, 78), (58, 84),
         (42, 90), (80, 88), (90, 84), (95, 92), (66, 92), (8, 70), (16, 82), (26, 92)]


def p(pt):
    return (pt[0] * S, pt[1] * S)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def polyline_pixels(pts, width_units, step=0.4):
    """返回沿折线均匀采样的点列表 [(x, y), ...]（地图单位）。"""
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(d / step))
        for k in range(n):
            out.append(lerp(a, b, k / n))
    out.append(pts[-1])
    return out


def dist_point_polyline(pt, samples):
    return min((pt[0] - s[0]) ** 2 + (pt[1] - s[1]) ** 2 for s in samples) ** 0.5


def draw_thick_curve(draw, pts, width_units, color):
    """用圆头 + 圆角连接画一条平滑粗线（地图单位）。"""
    w = max(1, int(round(width_units * S)))
    px = [p(q) for q in pts]
    draw.line(px, fill=color, width=w, joint="curve")
    r = w / 2.0
    for q in px:
        draw.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=color)


def paste_layer(base, layer):
    base.alpha_composite(layer)


def make():
    random.seed(20260726)
    img = Image.new("RGBA", (W, W), (140, 190, 92, 255))
    draw = ImageDraw.Draw(img)

    # ---- 1. 草甸大色块：多色多层叠加 + 模糊，形成彩绘明暗 ----
    grass_palette = [
        (128, 180, 82), (147, 197, 98), (117, 170, 74), (158, 205, 108),
        (135, 187, 88), (170, 213, 120), (108, 160, 70), (150, 200, 104),
        (92, 148, 64), (176, 212, 116), (122, 176, 78), (100, 158, 68),
        (188, 218, 128), (112, 164, 72),
    ]
    for _ in range(130):
        cx = random.uniform(-12, 112)
        cy = random.uniform(-12, 112)
        rx = random.uniform(5, 24)
        ry = random.uniform(4, 18)
        col = random.choice(grass_palette) + (random.randint(110, 205),)
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.ellipse((p((cx - rx, cy - ry)) + p((cx + rx, cy + ry))), fill=col)
        layer = layer.filter(ImageFilter.GaussianBlur(random.uniform(4, 10) * S / 6 * 2))
        paste_layer(img, layer)

    # 数据里的草甸地块（略偏黄绿 + 柔和圆角）
    for (x, y, w_, h_) in AREAS:
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle((p((x, y)) + p((x + w_, y + h_))), radius=int(2.2 * S), fill=(180, 214, 118, 120))
        layer = layer.filter(ImageFilter.GaussianBlur(2.2 * S))
        paste_layer(img, layer)

    # ---- 2. 草地细碎笔触：短草簇、亮暗点 ----
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(2600):
        x = random.uniform(0, 100) * S
        y = random.uniform(0, 100) * S
        ln = random.uniform(0.25, 0.7) * S
        ang = random.uniform(-0.5, 0.5)
        light = random.random() < 0.55
        col = (196, 228, 140, random.randint(30, 70)) if light else (78, 128, 58, random.randint(28, 60))
        d.line((x, y, x + math.sin(ang) * ln, y - math.cos(ang) * ln), fill=col, width=max(1, int(0.18 * S)))
    paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.5)))

    # ---- 3. 池塘 + 溪流（带沙岸、岸线、高光）----
    cx, cy = POND
    # 湿岸 / 草地向沙地过渡
    for r_, col, blur in [
        (POND_R * 1.55, (196, 206, 132, 130), 3.2),
        (POND_R * 1.32, (224, 210, 160, 220), 1.6),
        (POND_R * 1.2, (236, 222, 174, 255), 0.8),
    ]:
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.ellipse((p((cx - r_, cy - r_ * 0.94)) + p((cx + r_, cy + r_ * 0.94))), fill=col)
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(blur * S / 2)))

    # 溪流（从池塘西南流出）
    stream = [(75.5, 62), (76.5, 68), (80, 74), (84, 80), (86, 87), (90, 94), (93, 100)]
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_thick_curve(d, stream, 3.4, (226, 212, 164, 235))
    paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.9 * S / 2)))
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_thick_curve(d, stream, 2.1, (92, 164, 194, 255))
    draw_thick_curve(d, stream, 1.3, (124, 194, 216, 255))
    draw_thick_curve(d, stream, 0.45, (196, 234, 240, 170))
    paste_layer(img, layer)

    # 池塘本体：岸线深、中心亮、带高光
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((p((cx - POND_R, cy - POND_R * 0.94)) + p((cx + POND_R, cy + POND_R * 0.94))), fill=(86, 152, 182, 255))
    d.ellipse((p((cx - POND_R * 0.94, cy - POND_R * 0.88)) + p((cx + POND_R * 0.94, cy + POND_R * 0.88))), fill=(104, 178, 206, 255))
    d.ellipse((p((cx - POND_R * 0.72, cy - POND_R * 0.62)) + p((cx + POND_R * 0.68, cy + POND_R * 0.62))), fill=(126, 202, 222, 255))
    d.ellipse((p((cx - POND_R * 0.42, cy - POND_R * 0.34)) + p((cx + POND_R * 0.36, cy + POND_R * 0.36))), fill=(152, 219, 232, 255))
    paste_layer(img, layer)
    # 水面波纹与高光
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(6):
        yy = cy - 5.6 + i * 2.3
        ww = 7.2 - abs(i - 2.4) * 1.5
        d.arc((p((cx - ww, yy - 1.0)) + p((cx + ww, yy + 1.2))), 200, 340, fill=(236, 250, 252, 115), width=max(1, int(0.28 * S)))
    d.ellipse((p((cx - 6.4, cy - 6.2)) + p((cx - 1.6, cy - 3.4))), fill=(255, 255, 255, 55))
    paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.6)))

    # 岸边芦苇/小石点
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(26):
        a = math.pi * 0.15 + i / 26.0 * math.pi * 1.7
        r_ = POND_R * random.uniform(1.13, 1.32)
        x = (cx + math.cos(a) * r_) * S
        y = (cy + math.sin(a) * r_ * 0.94) * S
        if i % 3 == 0:
            d.ellipse((x - 0.5 * S, y - 0.4 * S, x + 0.5 * S, y + 0.4 * S), fill=(214, 202, 156, 230))
        else:
            for k in (-1, 0, 1):
                d.line((x, y, x + k * 0.35 * S, y - random.uniform(0.9, 1.5) * S), fill=(84, 140, 66, 220), width=max(1, int(0.22 * S)))
    paste_layer(img, layer)

    # ---- 4. 土路（主路 + 支路）：先画柔化草缘/暗边，再画路面与高光 ----
    road_samples = polyline_pixels(ROAD_MAIN, ROAD_MAIN_W, 0.35) + polyline_pixels(ROAD_BRANCH, ROAD_BRANCH_W, 0.35)

    def draw_road(pts, width, main):
        # 草缘压暗
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        draw_thick_curve(d, pts, width + 2.0, (96, 124, 58, 140))
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(1.6 * S / 2)))
        # 土路边（深）
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        draw_thick_curve(d, pts, width + 0.62, (158, 130, 82, 255))
        paste_layer(img, layer)
        # 路面
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        draw_thick_curve(d, pts, width, (234, 220, 178, 255) if main else (218, 202, 158, 255))
        draw_thick_curve(d, pts, width * 0.66, (244, 233, 198, 255) if main else (230, 216, 176, 255))
        if main:
            draw_thick_curve(d, pts, width * 0.26, (251, 243, 216, 225))
        paste_layer(img, layer)
        # 路面碎石与车辙
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        samples = polyline_pixels(pts, width, 0.6)
        for i, q in enumerate(samples):
            if random.random() < 0.35:
                off = random.uniform(-width * 0.36, width * 0.36)
                x = (q[0] + off) * S
                y = (q[1] + random.uniform(-0.3, 0.3)) * S
                r_ = random.uniform(0.12, 0.3) * S
                d.ellipse((x - r_, y - r_, x + r_, y + r_), fill=(160, 132, 84, 120))
            if random.random() < 0.25:
                x = q[0] * S
                y = q[1] * S
                r_ = random.uniform(0.1, 0.22) * S
                d.ellipse((x - r_, y - r_, x + r_, y + r_), fill=(250, 242, 214, 150))
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.4)))

    draw_road(ROAD_BRANCH, ROAD_BRANCH_W, False)
    draw_road(ROAD_MAIN, ROAD_MAIN_W, True)

    # ---- 5. 树林 / 树冠簇 ----
    def draw_tree(tx, ty, r):
        # 影子
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.ellipse((p((tx - r * 0.95 + 0.9, ty - r * 0.55 + 1.1)) + p((tx + r * 0.95 + 0.9, ty + r * 0.72 + 1.1))), fill=(28, 54, 36, 145))
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.55 * S)))
        # 树冠（多团叠加）
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        blobs = [(-0.35, 0.15, 0.78), (0.36, 0.22, 0.72), (0.05, -0.32, 0.82), (0.0, 0.34, 0.70)]
        for bx, by, br in blobs:
            bx *= 1.15
            by *= 1.15
            rr = r * br
            d.ellipse((p((tx + bx - rr, ty + by - rr)) + p((tx + bx + rr, ty + by + rr))), fill=(54, 106, 64, 255))
        for bx, by, br in blobs[:3]:
            bx *= 1.15
            by *= 1.15
            rr = r * br * 0.74
            d.ellipse((p((tx + bx - rr - 0.12, ty + by - rr - 0.16)) + p((tx + bx + rr - 0.12, ty + by + rr - 0.16))), fill=(76, 136, 78, 255))
        for bx, by, br in blobs[:2]:
            bx *= 1.15
            by *= 1.15
            rr = r * br * 0.44
            d.ellipse((p((tx + bx - rr - 0.28, ty + by - rr - 0.34)) + p((tx + bx + rr - 0.28, ty + by + rr - 0.34))), fill=(118, 174, 98, 255))
        d.ellipse((p((tx - r * 0.64, ty - r * 0.7)) + p((tx - r * 0.22, ty - r * 0.36))), fill=(164, 210, 124, 215))
        d.ellipse((p((tx - r * 0.52, ty - r * 0.6)) + p((tx - r * 0.3, ty - r * 0.42))), fill=(196, 230, 152, 190))
        paste_layer(img, layer)

    # 数据点树 + 成片林簇（避开道路与水面）
    def blocked(x, y, margin=4.0):
        if not (1.0 <= x <= 99.0 and 1.0 <= y <= 99.0):
            return True
        if dist_point_polyline((x, y), road_samples) < ROAD_MAIN_W * 0.5 + margin:
            return True
        if math.hypot(x - POND[0], y - POND[1]) < POND_R * 1.45:
            return True
        if dist_point_polyline((x, y), stream) < 3.6:
            return True
        for (bx, by, bw, bh) in BUILDINGS:
            if abs(x - (bx + bw / 2)) < bw * 0.95 and abs(y - (by + bh / 2)) < bh * 0.95:
                return True
        return False

    candidates = [(float(x), float(y), random.uniform(1.9, 2.6)) for (x, y) in TREES]
    # 林簇：每簇 3~6 棵紧挨的小树
    clusters = 26
    for _ in range(clusters):
        gx, gy = random.uniform(4, 96), random.uniform(4, 96)
        if blocked(gx, gy, 3.2):
            continue
        # 林下暗斑
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        er = random.uniform(4.2, 6.4)
        d.ellipse((p((gx - er, gy - er * 0.8)) + p((gx + er, gy + er * 0.8))), fill=(48, 92, 52, 120))
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(1.6 * S)))
        for _k in range(random.randint(3, 6)):
            ox, oy = random.uniform(-3.4, 3.4), random.uniform(-2.8, 2.8)
            tx, ty = gx + ox, gy + oy
            if blocked(tx, ty, 2.4):
                continue
            candidates.append((tx, ty, random.uniform(1.55, 2.35)))
    for _ in range(45):
        x = random.uniform(2, 98)
        y = random.uniform(2, 98)
        if blocked(x, y, 4.0):
            continue
        candidates.append((x, y, random.uniform(1.5, 2.2)))
    # 按 y 排序，保证南侧树冠叠在北侧之上
    for (tx, ty, r) in sorted(candidates, key=lambda t: t[1]):
        draw_tree(tx, ty, r)

    # 灌木小点
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(70):
        x, y = random.uniform(1, 99), random.uniform(1, 99)
        if dist_point_polyline((x, y), road_samples) < 3.6 or math.hypot(x - POND[0], y - POND[1]) < POND_R * 1.35:
            continue
        rr = random.uniform(0.9, 1.7)
        d.ellipse((p((x - rr, y - rr)) + p((x + rr, y + rr))), fill=(70, 126, 70, 225))
        d.ellipse((p((x - rr * 0.66 - 0.25, y - rr * 0.66 - 0.3)) + p((x + rr * 0.34, y + rr * 0.3))), fill=(122, 176, 100, 230))
    paste_layer(img, layer)

    # ---- 6. 建筑（小屋顶 + 阴影）----
    for (bx, by, bw, bh) in BUILDINGS:
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle((p((bx + 0.5, by + 0.55)) + p((bx + bw + 0.5, by + bh + 0.55))), radius=int(0.5 * S), fill=(30, 50, 34, 130))
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.8 * S / 2)))
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle((p((bx, by)) + p((bx + bw, by + bh))), radius=int(0.45 * S), fill=(244, 232, 204, 255), outline=(150, 124, 86, 220), width=max(1, int(0.22 * S)))
        d.rounded_rectangle((p((bx - 0.15, by - 0.15)) + p((bx + bw + 0.15, by + bh * 0.62))), radius=int(0.45 * S), fill=(206, 120, 76, 255))
        d.line((p((bx + 0.35, by + bh * 0.26)) + p((bx + bw - 0.35, by + bh * 0.26))), fill=(238, 164, 118, 220), width=max(1, int(0.2 * S)))
        paste_layer(img, layer.filter(ImageFilter.GaussianBlur(0.35)))

    # ---- 7. 阳光与暗角，整体质感 ----
    sun = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    for i in range(40):
        a = int(5 + i * 1.3)
        rr = W * (1.0 - i * 0.012)
        sd.ellipse((W * 0.36 - rr, W * 0.26 - rr, W * 0.36 + rr, W * 0.26 + rr), fill=(255, 250, 214, 3))
    paste_layer(img, sun.filter(ImageFilter.GaussianBlur(W * 0.05)))

    vig = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for i in range(26):
        a = int(2 + i * 1.5)
        inset = W * 0.5 * (i / 26.0)
        vd.rounded_rectangle((inset, inset, W - inset, W - inset), radius=int(W * 0.18), outline=(22, 40, 28, a), width=max(2, int(W * 0.02)))
    paste_layer(img, vig.filter(ImageFilter.GaussianBlur(W * 0.035)))

    # 收尾：轻微柔化、饱和度、对比
    img = img.convert("RGB")
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    img = ImageEnhance.Color(img).enhance(1.12)
    img = ImageEnhance.Contrast(img).enhance(1.06)
    img = img.resize((OUT_SIZE, OUT_SIZE), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=2))
    # 细微画布颗粒，避免程序化平涂感
    grain = Image.effect_noise((OUT_SIZE, OUT_SIZE), 16).convert("L")
    grain_rgb = Image.merge("RGB", (grain, grain, grain))
    img = Image.blend(img, grain_rgb, 0.045)
    os.makedirs(ROOT, exist_ok=True)
    path = os.path.normpath(os.path.join(ROOT, "route3_terrain.png"))
    img.save(path)
    print("wrote", path, img.size)


if __name__ == "__main__":
    make()
