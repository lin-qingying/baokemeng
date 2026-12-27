# -*- coding: utf-8 -*-
"""为 3D 场景生成无缝材质贴图与法线贴图（写实平滑质感，非像素）"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "tex3d")
os.makedirs(OUT, exist_ok=True)
N = 512


def tileable_noise(n, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells)).astype(np.float32)
    # 环绕拼接做双三次插值
    gp = np.pad(g, ((0, 2), (0, 2)), mode="wrap")
    # 用 PIL 做可平铺缩放：扩边后 resize 再裁回中心 n×n
    im = Image.fromarray((gp * 255).astype(np.uint8)).resize(((cells + 2) * (n // cells), (cells + 2) * (n // cells)), Image.BICUBIC)
    arr = np.asarray(im, np.float32) / 255.0
    off = (cells + 2) * (n // cells)
    # 直接对周期网格采样，保证严格周期
    yy = np.linspace(0, cells, n, endpoint=False)[:, None]
    xx = np.linspace(0, cells, n, endpoint=False)[None, :]
    y0 = np.floor(yy).astype(int) % cells; x0 = np.floor(xx).astype(int) % cells
    fy = yy - np.floor(yy); fx = xx - np.floor(xx)
    y1 = (y0 + 1) % cells; x1 = (x0 + 1) % cells
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    return (g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x1] * fx * (1 - fy) +
            g[y1, x0] * (1 - fx) * fy + g[y1, x1] * fx * fy)


def fbm(n, base_cells=8, octaves=4, seed=1):
    acc = np.zeros((n, n), np.float32)
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        acc += tileable_noise(n, base_cells * (2 ** o), seed + o * 17) * amp
        tot += amp
        amp *= 0.5
    return acc / tot


def save_normal(h, name, strength=3.0):
    gy, gx = np.gradient(h)
    nx = -gx * strength
    ny = gy * strength      # Godot OpenGL 约定：图像向下 v 增大，取正
    nz = np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / l, ny / l, nz / l], axis=-1) * 0.5 + 0.5
    Image.fromarray((rgb * 255).astype(np.uint8)).save(os.path.join(OUT, name + "_normal.png"))


def save_rgb(arr, name):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))


# 1. 草地（平滑有机纹理 + 细草叶 + 法线）
def grass():
    n = fbm(N, 4, 4, 11)
    n2 = fbm(N, 16, 3, 23)
    base = np.array([96, 164, 104], np.float32)[None, None, :]
    arr = np.broadcast_to(base, (N, N, 3)).copy()
    arr += (n - 0.5)[..., None] * np.array([52, 66, 44])
    arr += (n2 - 0.5)[..., None] * np.array([26, 34, 24])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(im, "RGBA")
    r = np.random.default_rng(31)
    for _ in range(9000):
        x = r.uniform(0, N); y = r.uniform(0, N)
        ln = r.uniform(5, 14); ang = r.normal(-math.pi / 2, 0.35)
        x2 = x + math.cos(ang) * ln; y2 = y + math.sin(ang) * ln
        col = (146, 204, 128, int(r.uniform(40, 100))) if r.random() < 0.55 else (58, 118, 78, int(r.uniform(30, 80)))
        # 周期绘制
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                if -20 < x + dx < N + 20 and -20 < y + dy < N + 20:
                    d.line([(x + dx, y + dy), (x2 + dx, y2 + dy)], fill=col, width=1)
    im = im.filter(ImageFilter.GaussianBlur(0.7))
    im.save(os.path.join(OUT, "grass_albedo.png"))
    save_normal(fbm(N, 24, 3, 41), "grass", 1.6)


# 2. 土路（暖沙土 + 小石子）
def dirt():
    n = fbm(N, 6, 4, 51)
    arr = np.array([204, 178, 132], np.float32)[None, None, :].repeat(N, 0).repeat(N, 1).copy()
    arr += (n - 0.5)[..., None] * np.array([40, 38, 30])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
    d = ImageDraw.Draw(im, "RGBA")
    r = np.random.default_rng(53)
    for _ in range(900):
        x = r.uniform(0, N); y = r.uniform(0, N); rad = r.uniform(1.5, 5)
        col = (182, 158, 116, 120) if r.random() < 0.5 else (232, 212, 176, 120)
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                if -10 < x + dx < N + 10 and -10 < y + dy < N + 10:
                    d.ellipse([x + dx - rad, y + dy - rad * 0.7, x + dx + rad, y + dy + rad * 0.7], fill=col)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(os.path.join(OUT, "dirt_albedo.png"))
    save_normal(fbm(N, 32, 3, 57), "dirt", 1.4)


# 3. 灰泥墙（细腻粉刷纹理）
def stucco():
    n = fbm(N, 32, 3, 61)
    n2 = fbm(N, 4, 2, 67)
    arr = np.array([242, 234, 216], np.float32)[None, None, :].repeat(N, 0).repeat(N, 1).copy()
    arr += (n - 0.5)[..., None] * np.array([14, 14, 14])
    arr += (n2 - 0.5)[..., None] * np.array([10, 10, 8])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    im.save(os.path.join(OUT, "stucco_albedo.png"))
    save_normal(n * 0.6 + n2 * 0.4, "stucco", 2.0)


# 4. 石砖（错缝石块 + 灰缝 + 倒角高度 -> 法线）
def stone():
    h = np.zeros((N, N), np.float32)
    im = Image.new("RGB", (N, N), (132, 128, 120))
    d = ImageDraw.Draw(im)
    hh = Image.new("L", (N, N), 0)
    hd = ImageDraw.Draw(hh)
    rows = 8
    bh = N / rows
    bw = N / 4
    for r in range(rows):
        off = (bw / 2) if r % 2 else 0
        for c in range(5):
            x0 = c * bw - off
            y0 = r * bh
            tone = 178 + ((r * 13 + c * 7) % 30) - 15
            for dx in (-N, 0, N):
                d.rounded_rectangle([x0 + dx + 2, y0 + 2, x0 + dx + bw - 2, y0 + bh - 2], radius=5, fill=(tone, tone - 4, tone - 12))
            hd.rounded_rectangle([x0 - 1, y0 + 2, x0 + bw - 1, y0 + bh - 2], radius=6, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(os.path.join(OUT, "stone_albedo.png"))
    h = np.asarray(hh.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255.0
    h += (fbm(N, 32, 3, 71) - 0.5) * 0.15
    save_normal(h, "stone", 6.0)


# 5. 陶瓦屋顶（筒瓦弧度 + 行叠压）
def roof(name, color_lo, color_hi):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    cols = 12
    rows = 8
    u = (xx / N) * cols
    v = (yy / N) * rows
    col_id = np.floor(u).astype(int)
    row_id = np.floor(v).astype(int)
    fu = u - col_id
    fv = v - row_id
    barrel = np.sqrt(np.clip(1.0 - ((fu - 0.5) * 2) ** 2, 0, 1))      # 半圆筒剖面
    overlap = np.clip(fv * 1.4, 0, 1)                                   # 上排压下排
    h = barrel * 0.8 + overlap * 0.45
    shade = (0.78 + 0.22 * overlap) * (0.86 + 0.14 * barrel)
    lo = np.array(color_lo, np.float32); hi = np.array(color_hi, np.float32)
    var = (tileable_noise(N, 64, 83) - 0.5) * 22
    arr = (lo[None, None, :] + (hi - lo)[None, None, :] * h[..., None].clip(0, 1)) * shade[..., None] + var[..., None]
    # 行间投影
    shadow = np.clip((0.16 - fv) * 6.0, 0, 1) * 0.35
    arr *= (1 - shadow[..., None])
    save_rgb(arr, name + "_albedo")
    save_normal(h, name, 7.0)


# 6. 木纹（门、桥、栅栏）
def wood():
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    grain = np.sin(xx * 0.42 + fbm(N, 4, 3, 91) * 14) * 0.5 + 0.5
    arr = np.array([122, 82, 50], np.float32)[None, None, :] + grain[..., None] * np.array([34, 24, 14])
    save_rgb(arr, "wood_albedo")
    save_normal(grain, "wood", 2.5)


# 7. 水面法线（柔和波纹）
def water():
    n = fbm(N, 8, 4, 101) * 0.7 + fbm(N, 24, 2, 113) * 0.3
    save_normal(n, "water", 2.2)


if __name__ == "__main__":
    grass(); dirt(); stucco(); stone()
    roof("roof_terra", (168, 76, 56), (228, 126, 92))
    roof("roof_copper", (38, 116, 112), (88, 176, 166))
    roof("roof_slate", (66, 76, 128), (118, 130, 182))
    roof("roof_plum", (124, 48, 92), (186, 98, 146))
    wood(); water()
    print("3D textures generated in", OUT)
