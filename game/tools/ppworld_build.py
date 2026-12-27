# -*- coding: utf-8 -*-
"""PPWorld 离线地图构建器（技术原型 V2）

源数据（PPWorld/）与运行时资源（PPWorld/build/）都在 data/ppworld/ 下：
  - 统一世界坐标：本地切平面投影（米），+X 东，+Z 南，+Y 上
  - 6x6 Chunk，每块 64m，1m 采样，65x65 采样点
  - 16-bit 量化高度（全局统一 offset/scale，保证相邻块边界逐位连续）
  - 4 层材质权重（草 / 土 / 岩石 / 沙）
  - Surface Type（PPST，u8 地表类型）与 Geographic Mask（PPGM，land/water/wetland 位掩码）
  - 湖泊 / 池塘矢量多边形（刻蚀地形 + 水面层）与西侧海洋/海岸（海平面水面层）
  - 道路 / 河流：连续矢量折线，石板路 / 石桥 / 隧道 surface 段、连接节点、装饰物放置规则
  - Special Geometry：石拱门 / 洞穴口 / 瀑布（程序化网格 + 碰撞 + 导航障碍）
  - 地标 / 静态物体：路牌 / 路灯 / 围栏 / 箱子（稳定唯一 ID + 可交互状态）
  - 建筑实例、植被实例（二进制 Transform，含树木/岩石简化碰撞规格）
  - build/index.json、build/terrain/fallback_coarse.hgt、build/navigation/*.nav

用法：
  python tools/ppworld_build.py            # 增量构建（内容未变则跳过写盘）
  python tools/ppworld_build.py --force    # 强制全量重写
  python tools/ppworld_build.py --chunk-size=32|64|128
"""
import hashlib
import json
import math
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "ppworld")

# ---------------------------------------------------------------------------
# 坐标基准（与 scripts/pp/pp_coords.gd 保持一致）
# ---------------------------------------------------------------------------
PLANET_R_KM = 3200.0
DEG_M = math.pi / 180.0 * PLANET_R_KM * 1000.0
ORIGIN_LON = 86.0
ORIGIN_LAT = 31.0
M_LON = DEG_M * math.cos(math.radians(ORIGIN_LAT))
M_LAT = DEG_M
BLUEPRINT_PX_PER_DEG = 20.0

CHUNK = 64
CELLS = 64
GRID = 65
NCH = 6
NCH_X = 6
NCH_Z = 6
WORLD_MIN = -NCH * CHUNK / 2.0
WORLD_SIZE = NCH * CHUNK
WORLD_MIN_X = WORLD_MIN
WORLD_MIN_Z = WORLD_MIN
WORLD_SIZE_X = WORLD_SIZE
WORLD_SIZE_Z = WORLD_SIZE
WORLD_MAX_X = WORLD_MIN + WORLD_SIZE
WORLD_MAX_Z = WORLD_MIN + WORLD_SIZE
SPACING = 1.0
GLOBAL_GRID = NCH * CELLS + 1  # 385
GLOBAL_GRID_X = GLOBAL_GRID
GLOBAL_GRID_Z = GLOBAL_GRID

H_MIN = -8.0
H_MAX = 64.0
H_SCALE = (H_MAX - H_MIN) / 65535.0

VERSION = 2

# Surface Type 枚举（PPST u8）
SURF_NATURAL = 0
SURF_DIRT = 1
SURF_ROCK = 2
SURF_SAND = 3
SURF_STONE_PAVED = 4
SURF_STONE_BRIDGE = 5
SURF_WOOD_BRIDGE = 6
SURF_MUD = 7
SURF_TUNNEL = 8
SURF_WATER = 9

# Geographic Mask 位（PPGM u8）
MASK_LAND = 1
MASK_WATER = 2
MASK_WETLAND = 4

SEA_LEVEL = 0.0
COAST_BASE = -166.0
TUNNEL_HALF_WIDTH = 3.2 * 0.5 + 1.0


def local_to_lonlat(x, z):
    lon = ORIGIN_LON + x / M_LON
    lat = ORIGIN_LAT - z / M_LAT
    return lon, lat


def lonlat_to_local(lon, lat, elev=0.0):
    x = (lon - ORIGIN_LON) * M_LON
    z = (ORIGIN_LAT - lat) * M_LAT
    return x, elev, z


def lonlat_to_global_equirect_m(lon, lat):
    return (lon + 180.0) * DEG_M, (90.0 - lat) * DEG_M


def lonlat_to_blueprint_px(lon, lat):
    return (lon + 180.0) * BLUEPRINT_PX_PER_DEG, (90.0 - lat) * BLUEPRINT_PX_PER_DEG


# ---------------------------------------------------------------------------
# 确定性噪声
# ---------------------------------------------------------------------------
def _hash2(ix, iz, seed):
    seed_mix = (seed * 2654435761) & 0xFFFFFFFF
    n = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263
         + np.int64(seed_mix)) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF).astype(np.float64) / 16777215.0


def _hash_scalar(ix, iz, salt):
    n = (ix * 73856093) ^ (iz * 19349663) ^ (salt * 83492791)
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


def value_noise(x, z, seed=0):
    x0 = np.floor(x).astype(np.int64)
    z0 = np.floor(z).astype(np.int64)
    fx = x - x0
    fz = z - z0
    ux = fx * fx * (3.0 - 2.0 * fx)
    uz = fz * fz * (3.0 - 2.0 * fz)
    a = _hash2(x0, z0, seed)
    b = _hash2(x0 + 1, z0, seed)
    c = _hash2(x0, z0 + 1, seed)
    d = _hash2(x0 + 1, z0 + 1, seed)
    return (a * (1.0 - ux) + b * ux) * (1.0 - uz) + (c * (1.0 - ux) + d * ux) * uz


def fbm(x, z, seed=0, octaves=4, lac=2.0, gain=0.5):
    amp = 1.0
    freq = 1.0
    total = 0.0
    norm = 0.0
    for i in range(octaves):
        total = total + amp * value_noise(x * freq, z * freq, seed + i * 101)
        norm += amp
        amp *= gain
        freq *= lac
    return total / norm


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 连续矢量折线（道路 / 河流）
# ---------------------------------------------------------------------------
RIVER_PTS = [
    (112, 112), (100, 104), (86, 96), (72, 90), (58, 82), (44, 74), (30, 66),
    (16, 58), (2, 52), (-16, 48), (-38, 48), (-62, 50), (-90, 54), (-120, 57),
    (-150, 58), (-176, 59), (-200, 60),
]
ROAD_PTS = [
    (-200, -30), (-176, -37), (-152, -46), (-128, -54), (-104, -56), (-80, -46),
    (-58, -34), (-36, -16), (-14, 4), (8, 24), (28, 44), (46, 62), (56, 76),
    (64, 88), (69, 100), (74, 112), (78, 122),
]
ROAD_WIDTH = 3.2
RIVER_HALF_DOWN = 3.6
RIVER_HALF_EXTRA = 2.4
RIVER_HALF_POWER = 1.5
RIVER_BASE_LEVEL = 1.6
RIVER_LEVEL_GAIN = 12.4
RIVER_LEVEL_POWER = 2.2
VILLAGE_CENTER = (-105.0, -58.0)
FOREST_CENTER = (95.0, -95.0)
MOUNTAIN_CENTER = (150.0, 125.0)

# 湖泊 / 池塘矢量定义（多边形由确定性扰动生成）
LAKE_DEFS = [
    {"id": "lake_mirror", "name": "镜湖", "center": [4.0, -78.0], "rx": 15.0, "rz": 10.0,
     "depth": 2.8, "seed": 71, "phase": 0.7, "points": 16},
    {"id": "pond_west", "name": "西林塘", "center": [-138.0, -122.0], "rx": 9.0, "rz": 6.5,
     "depth": 2.0, "seed": 83, "phase": 2.1, "points": 14},
]


def lake_polygon(defn):
    pts = []
    n = int(defn["points"])
    cx, cz = defn["center"]
    for i in range(n):
        a = 2.0 * math.pi * i / n
        r = 1.0 + 0.16 * math.sin(3.0 * a + defn["phase"]) + 0.08 * math.sin(5.0 * a + defn["phase"] * 2.0) \
            + 0.10 * (_hash_scalar(i, defn["seed"], 7) - 0.5)
        pts.append((cx + math.cos(a) * defn["rx"] * r, cz + math.sin(a) * defn["rz"] * r))
    return pts


def polyline_cumulative(pts):
    cum = [0.0]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(bx - ax, bz - az))
    return cum, cum[-1]


def polyline_nearest(px, pz, pts):
    """返回每个查询点到折线的最近距离、弧长比例 t(0..1)。"""
    cum, total = polyline_cumulative(pts)
    best_d2 = np.full(np.shape(px), 1e18)
    best_t = np.zeros(np.shape(px))
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        vx = bx - ax
        vz = bz - az
        l2 = vx * vx + vz * vz
        u = np.clip(((px - ax) * vx + (pz - az) * vz) / l2, 0.0, 1.0)
        qx = ax + u * vx
        qz = az + u * vz
        d2 = (px - qx) ** 2 + (pz - qz) ** 2
        mask = d2 < best_d2
        best_d2 = np.where(mask, d2, best_d2)
        best_t = np.where(mask, (cum[i] + u * math.sqrt(l2)) / total, best_t)
    return np.sqrt(best_d2), best_t


def polyline_nearest_arc(px, pz, pts):
    """返回最近距离与最近点弧长（米）。"""
    cum, total = polyline_cumulative(pts)
    best_d2 = np.full(np.shape(px), 1e18)
    best_s = np.zeros(np.shape(px))
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        vx = bx - ax
        vz = bz - az
        l2 = vx * vx + vz * vz
        u = np.clip(((px - ax) * vx + (pz - az) * vz) / l2, 0.0, 1.0)
        qx = ax + u * vx
        qz = az + u * vz
        d2 = (px - qx) ** 2 + (pz - qz) ** 2
        mask = d2 < best_d2
        best_d2 = np.where(mask, d2, best_d2)
        best_s = np.where(mask, cum[i] + u * math.sqrt(l2), best_s)
    return np.sqrt(best_d2), best_s


def river_half_width(t):
    return RIVER_HALF_DOWN + RIVER_HALF_EXTRA * np.power(np.clip(1.0 - t, 0.0, 1.0), RIVER_HALF_POWER)


def river_water_level(t):
    return RIVER_BASE_LEVEL + RIVER_LEVEL_GAIN * np.power(np.clip(1.0 - t, 0.0, 1.0), RIVER_LEVEL_POWER)


# ---------------------------------------------------------------------------
# 高度场（解析 + 噪声 + 河流刻蚀 + 村庄整平 + 海洋/湖泊/隧道刻蚀）
# ---------------------------------------------------------------------------
def height_field(x, z):
    h = (2.9
         + 1.5 * np.sin(x * 0.019 + 0.6) * np.cos(z * 0.017 - 0.3)
         + 0.7 * np.sin((x * 0.7 + z * 0.55) * 0.031)
         + (fbm(x * 0.035 + 10.0, z * 0.035 - 5.0, seed=11) - 0.5) * 1.6)

    # 森林缓丘
    fd = np.sqrt((x - FOREST_CENTER[0]) ** 2 + ((z - FOREST_CENTER[1]) * 1.15) ** 2)
    h = h + 2.4 * np.exp(-(fd / 70.0) ** 2)

    # 村庄整平
    vd = np.sqrt((x - VILLAGE_CENTER[0]) ** 2 + (z - VILLAGE_CENTER[1]) ** 2)
    vw = 1.0 - smoothstep(22.0, 36.0, vd)
    h = h * (1.0 - vw) + 3.1 * vw

    # 山体 + 陡崖带
    md = np.sqrt(((x - MOUNTAIN_CENTER[0]) * 0.92) ** 2 + ((z - MOUNTAIN_CENTER[1]) * 1.0) ** 2)
    mt = smoothstep(104.0, 40.0, md)
    h = h + 34.0 * np.power(mt, 1.25) + 8.0 * smoothstep(64.0, 46.0, md)
    h = h + (fbm(x * 0.06 + 3.0, z * 0.06 + 7.0, seed=23) - 0.5) * 5.0 * mt

    # 河流刻蚀
    rd, rt = polyline_nearest(x, z, RIVER_PTS)
    hw = river_half_width(rt)
    wl = river_water_level(rt)
    inside = rd <= hw
    bed = wl - 0.85 - 0.35 * (1.0 - np.clip(rd / hw, 0.0, 1.0))
    bank = wl + 0.18 + (rd - hw) * 0.62
    target = np.where(inside, bed, bank)
    w = 1.0 - smoothstep(hw + 8.0, hw + 18.0, rd)
    w = np.where(inside, 1.0, w)
    h = h * (1.0 - w) + target * w
    return h


def coast_x(z):
    return COAST_BASE + 6.0 * np.sin(z * 0.045 + 0.7) + 3.0 * np.sin(z * 0.11 - 0.4)


def apply_ocean(H, X, Z):
    """西侧海洋/海岸：s = coast_x(z) - x，s>0 为海洋方向。"""
    s = coast_x(Z) - X
    target = np.where(
        s <= 0.0,
        1.3 + (0.15 - 1.3) * np.clip((s + 12.0) / 12.0, 0.0, 1.0),
        0.15 - 0.9 * smoothstep(0.0, 3.0, s) - 0.30 * np.maximum(s - 3.0, 0.0),
    )
    target = np.maximum(target, -7.0)
    w = smoothstep(-12.0, -1.0, s)
    w = np.where(s > -1.0, 1.0, w)
    return H * (1.0 - w) + target * w


def polygon_signed_distance(X, Z, pts):
    """点到多边形有符号距离：内部为正，外部为负。"""
    inside = np.zeros(X.shape, dtype=bool)
    d2 = np.full(X.shape, 1e18)
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        cond = ((az > Z) != (bz > Z)) & (X < (bx - ax) * (Z - az) / ((bz - az) + 1e-12) + ax)
        inside = inside ^ cond
        vx = bx - ax
        vz = bz - az
        l2 = vx * vx + vz * vz
        u = np.clip(((X - ax) * vx + (Z - az) * vz) / l2, 0.0, 1.0)
        qx = ax + u * vx
        qz = az + u * vz
        d2 = np.minimum(d2, (X - qx) ** 2 + (Z - qz) ** 2)
    d = np.sqrt(d2)
    return np.where(inside, d, -d)


def polygon_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        s += ax * bz - bx * az
    return abs(s) * 0.5


def point_in_polygon(x, z, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az + 1e-12) + ax:
            inside = not inside
    return inside


def carve_lakes(H, X, Z):
    info = []
    sds = []
    for defn in LAKE_DEFS:
        pts = lake_polygon(defn)
        cx, cz = defn["center"]
        level = float(bilinear_height(H, np.float64(cx), np.float64(cz))) - 0.25
        level = max(level, SEA_LEVEL + 0.55)
        sd = polygon_signed_distance(X, Z, pts)
        inside = sd > 0.0
        bed = level - 0.45 - defn["depth"] * smoothstep(0.0, 4.0, sd)
        bank = level + 0.10 + np.maximum(-sd, 0.0) * 0.30
        target = np.where(inside, bed, bank)
        w = np.where(inside, 1.0, 1.0 - smoothstep(0.0, 6.0, -sd))
        H = H * (1.0 - w) + target * w
        sds.append(sd)
        info.append({
            "id": defn["id"],
            "name": defn["name"],
            "kind": "lake",
            "center": [float(cx), float(cz)],
            "depth": float(defn["depth"]),
            "water_level": round(float(level), 3),
            "area_m2": round(polygon_area(pts), 1),
            "polygon_local": [[round(float(x), 3), round(float(z), 3)] for x, z in pts],
            "polygon_geo": [[round(v, 7) for v in local_to_lonlat(x, z)] for x, z in pts],
        })
    return H, info, sds


def tunnel_spec():
    samples, total = sample_polyline(ROAD_PTS, 0.5)
    idx = ROAD_PTS.index((69.0, 100.0))
    best = min(samples, key=lambda p: (p[0] - ROAD_PTS[idx][0]) ** 2 + (p[1] - ROAD_PTS[idx][1]) ** 2)
    pts = ROAD_PTS[idx:]
    cum, length = polyline_cumulative(pts)
    return {"s0": float(best[2]), "s1": float(total), "points": pts,
            "half_width": TUNNEL_HALF_WIDTH, "length": float(length)}


def carve_tunnel(H, X, Z, tunnel):
    pts = tunnel["points"]
    y0 = float(bilinear_height(H, np.float64(pts[0][0]), np.float64(pts[0][1])))
    y1 = float(bilinear_height(H, np.float64(pts[-1][0]), np.float64(pts[-1][1])))
    cum, total = polyline_cumulative(pts)
    best_d2 = np.full(X.shape, 1e18)
    best_t = np.zeros(X.shape)
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        vx = bx - ax
        vz = bz - az
        l2 = vx * vx + vz * vz
        u = np.clip(((X - ax) * vx + (Z - az) * vz) / l2, 0.0, 1.0)
        qx = ax + u * vx
        qz = az + u * vz
        d2 = (X - qx) ** 2 + (Z - qz) ** 2
        m = d2 < best_d2
        best_d2 = np.where(m, d2, best_d2)
        best_t = np.where(m, (cum[i] + u * math.sqrt(l2)) / total, best_t)
    d = np.sqrt(best_d2)
    floor = y0 + (y1 - y0) * best_t
    hw = tunnel["half_width"]
    w = 1.0 - smoothstep(hw, hw + 2.5, d)
    H = H * (1.0 - w) + (floor - 0.06) * w
    tunnel["floor_start"] = round(y0, 3)
    tunnel["floor_end"] = round(y1, 3)
    return H


def build_world():
    """构建全局高度场与派生地形信息（确定性；供构建器与校验器共用）。"""
    coords = np.arange(GLOBAL_GRID, dtype=np.float64) * SPACING + WORLD_MIN
    X, Z = np.meshgrid(coords, coords)  # 行=z，列=x
    H0 = height_field(X, Z)
    H1 = apply_ocean(H0, X, Z)
    H2, lakes, lake_sds = carve_lakes(H1, X, Z)
    tunnel = tunnel_spec()
    H = carve_tunnel(H2, X, Z, tunnel)
    q_all = np.clip(np.round((H - H_MIN) / H_SCALE), 0, 65535).astype(np.uint16)
    Hq = H_MIN + q_all.astype(np.float64) * H_SCALE
    coast_s = coast_x(Z) - X
    world = {
        "X": X, "Z": Z, "H": H, "Hq": Hq, "q_all": q_all,
        "lakes": lakes, "lake_sds": lake_sds, "lake_polys": [lake_polygon(d) for d in LAKE_DEFS],
        "tunnel": tunnel, "coast_s": coast_s,
        "coast_z": Z, "coast_x_grid": coast_x(Z),
    }
    world["weights"] = build_weights(X, Z, H, world)
    return world


def build_global_heights():
    """兼容校验器：返回刻蚀后的全局高度（未量化）。"""
    w = build_world()
    return w["X"], w["Z"], w["H"]


def bilinear_height(H, x, z):
    fx = np.clip((x - WORLD_MIN_X) / SPACING, 0.0, GLOBAL_GRID_X - 1.001)
    fz = np.clip((z - WORLD_MIN_Z) / SPACING, 0.0, GLOBAL_GRID_Z - 1.001)
    ix = np.floor(fx).astype(np.int64)
    iz = np.floor(fz).astype(np.int64)
    tx = fx - ix
    tz = fz - iz
    h00 = H[iz, ix]
    h10 = H[iz, ix + 1]
    h01 = H[iz + 1, ix]
    h11 = H[iz + 1, ix + 1]
    return (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz


def build_weights(X, Z, H, world):
    gz, gx = np.gradient(H, SPACING)
    slope = np.sqrt(gx * gx + gz * gz)

    rd, rt = polyline_nearest(X, Z, RIVER_PTS)
    hw = river_half_width(rt)
    road_d, _ = polyline_nearest(X, Z, ROAD_PTS)
    vd = np.sqrt((X - VILLAGE_CENTER[0]) ** 2 + (Z - VILLAGE_CENTER[1]) ** 2)
    coast_s = world["coast_s"]

    grass = np.ones_like(H)
    dirt = smoothstep(3.4, 1.5, road_d) * 0.9 + (1.0 - smoothstep(10.0, 30.0, vd)) * 0.35
    rock = np.clip(smoothstep(0.55, 0.95, slope) * 1.25 + smoothstep(20.0, 32.0, H) * 0.75, 0.0, 1.0)
    sand = smoothstep(hw + 4.5, hw + 0.5, rd) * 0.95
    for sd in world["lake_sds"]:
        sand = np.maximum(sand, smoothstep(-4.0, -0.5, sd) * 0.95)
        dirt = np.maximum(dirt, (1.0 - smoothstep(0.4, 4.0, np.abs(sd))) * 0.55)
    sand = np.maximum(sand, smoothstep(-2.5, -0.4, coast_s) * 0.95)
    # 湿地（湖岸/河岸/海岸低地）以泥土权重表现
    wet_band = ((rd >= hw) & (rd < hw + 2.6)) | ((coast_s > -3.5) & (coast_s <= 0.15) & (H < 1.1))
    for sd in world["lake_sds"]:
        wet_band = wet_band | ((sd <= 0.0) & (sd > -4.0))
    dirt = np.clip(dirt + wet_band.astype(np.float64) * 0.85, 0.0, 1.0)
    grass = grass * (1.0 - rock * 0.75)

    total = grass + dirt + rock + sand + 1e-6
    w = np.stack([grass / total, dirt / total, rock / total, sand / total], axis=-1)
    w = np.clip(w, 0.0, 1.0)
    w = w / np.maximum(w.sum(axis=-1, keepdims=True), 1e-6)
    return (w * 255.0 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------------------
# 文件写出（增量：内容相同则跳过）
# ---------------------------------------------------------------------------
class Writer:
    def __init__(self, force=False):
        self.force = force
        self.changed = 0
        self.skipped = 0
        self.hashes = {}

    def write(self, rel, data):
        path = os.path.join(OUT, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        h = hashlib.sha256(data).hexdigest()
        self.hashes[rel] = h
        if (not self.force) and os.path.exists(path):
            with open(path, "rb") as f:
                old = f.read()
            if hashlib.sha256(old).hexdigest() == h:
                self.skipped += 1
                return h, False
        with open(path, "wb") as f:
            f.write(data)
        self.changed += 1
        return h, True

    def write_json(self, rel, obj):
        data = (json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
        return self.write(rel, data)


def pack_height_tile(cx, cz, heights_q):
    header = struct.pack("<4sHHHHHHffffI", b"PPHT", VERSION, 0, cx, cz, CELLS, GRID,
                         H_MIN, H_MAX, H_MIN, H_SCALE, GRID * GRID)
    body = heights_q.astype("<u2").tobytes()
    return header + body


def pack_weight_tile(cx, cz, w_rgba):
    header = struct.pack("<4sHHHHI", b"PPWT", VERSION, cx, cz, GRID, GRID * GRID)
    return header + w_rgba.astype(np.uint8).tobytes()


def pack_surface_tile(cx, cz, surf_u8):
    header = struct.pack("<4sHHHHI", b"PPST", VERSION, cx, cz, GRID, GRID * GRID)
    return header + surf_u8.astype(np.uint8).tobytes()


def pack_mask_tile(cx, cz, mask_u8):
    header = struct.pack("<4sHHHHI", b"PPGM", VERSION, cx, cz, GRID, GRID * GRID)
    return header + mask_u8.astype(np.uint8).tobytes()


def _bridge_weight_np(s, s0, s1, ramp=2.5):
    w = np.zeros_like(s)
    w = np.where((s > s0 - ramp) & (s < s0 + 0.5), smoothstep(s0 - ramp, s0 + 0.5, s), w)
    w = np.where((s >= s0 + 0.5) & (s <= s1 - 0.5), 1.0, w)
    w = np.where((s > s1 - 0.5) & (s < s1 + ramp), 1.0 - smoothstep(s1 - 0.5, s1 + ramp, s), w)
    return w


def pack_nav_tile(cx, cz, walk_u8, nav_h):
    header = struct.pack("<4sHHHHI", b"PPNV", VERSION, cx, cz, GRID, GRID * GRID)
    return header + walk_u8.astype(np.uint8).tobytes() + nav_h.astype("<f4").tobytes()


def pack_coarse_fallback(H):
    stride = 4
    coarse = H[::stride, ::stride]
    grid_x = int(coarse.shape[1])
    count = int(coarse.shape[0] * coarse.shape[1])
    header = struct.pack("<4sHHffffI", b"PPHF", VERSION, grid_x,
                         H_MIN, H_MAX, H_MIN, H_SCALE, count)
    q = np.clip(np.round((coarse - H_MIN) / H_SCALE), 0, 65535).astype("<u2")
    return header + q.tobytes()


# ---------------------------------------------------------------------------
# 采样折线（用于跨块引用统计与桥梁范围）
# ---------------------------------------------------------------------------
def sample_polyline(pts, step=1.0):
    out = []
    cum, total = polyline_cumulative(pts)
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        seg = cum[i + 1] - cum[i]
        n = max(1, int(math.ceil(seg / step)))
        for k in range(n):
            u = k / n
            out.append((ax + (bx - ax) * u, az + (bz - az) * u, cum[i] + seg * u))
    out.append((pts[-1][0], pts[-1][1], total))
    return out, total


def chunk_of(x, z):
    cx = int(math.floor((x - WORLD_MIN_X) / CHUNK))
    cz = int(math.floor((z - WORLD_MIN_Z) / CHUNK))
    if 0 <= cx < NCH_X and 0 <= cz < NCH_Z:
        return cx, cz
    return None


def chunks_for_aabb(aabb, margin=0.0):
    x0 = max(WORLD_MIN_X, aabb[0] - margin)
    z0 = max(WORLD_MIN_Z, aabb[2] - margin)
    x1 = min(WORLD_MAX_X, aabb[3] + margin)
    z1 = min(WORLD_MAX_Z, aabb[5] + margin)
    if x1 <= x0 or z1 <= z0:
        return []
    c0 = max(0, min(NCH_X - 1, int(math.floor((x0 - WORLD_MIN_X) / CHUNK))))
    c1 = max(0, min(NCH_X - 1, int(math.floor((x1 - WORLD_MIN_X - 1e-6) / CHUNK))))
    r0 = max(0, min(NCH_Z - 1, int(math.floor((z0 - WORLD_MIN_Z) / CHUNK))))
    r1 = max(0, min(NCH_Z - 1, int(math.floor((z1 - WORLD_MIN_Z - 1e-6) / CHUNK))))
    out = []
    for cz in range(r0, r1 + 1):
        for cx in range(c0, c1 + 1):
            out.append("c_%d_%d" % (cx, cz))
    return out


def local_to_world_xz(cx, cz, yaw_rad, lx, lz):
    c = math.cos(yaw_rad)
    s = math.sin(yaw_rad)
    return cx + lx * c + lz * s, cz - lx * s + lz * c


def local_point(pos, yaw_rad, lx, ly, lz):
    wx, wz = local_to_world_xz(pos[0], pos[2], yaw_rad, lx, lz)
    return [wx, pos[1] + ly, wz]


def rotated_aabb(cx, cz, yaw_rad, half_x, half_z, y0, y1):
    xs = []
    zs = []
    for lx in (-half_x, half_x):
        for lz in (-half_z, half_z):
            wx, wz = local_to_world_xz(cx, cz, yaw_rad, lx, lz)
            xs.append(wx)
            zs.append(wz)
    return [min(xs), y0, min(zs), max(xs), y1, max(zs)]


def sample_at_s(samples, s):
    best = samples[0]
    best_d = 1e18
    for smp in samples:
        d = abs(smp[2] - s)
        if d < best_d:
            best_d = d
            best = smp
    return best


def road_tangent_at(samples, s):
    smp = sample_at_s(samples, s)
    i = samples.index(smp)
    a = samples[max(0, i - 1)]
    b = samples[min(len(samples) - 1, i + 1)]
    vx = b[0] - a[0]
    vz = b[1] - a[1]
    ln = math.hypot(vx, vz)
    if ln < 1e-8:
        return smp, (1.0, 0.0)
    return smp, (vx / ln, vz / ln)


# ---------------------------------------------------------------------------
# 道路 / 桥梁 / 隧道 / 节点 / 装饰规则
# ---------------------------------------------------------------------------
def build_roads(world):
    Hq = world["Hq"]
    samples, road_len = sample_polyline(ROAD_PTS, 0.5)
    bridge_pts = []
    for (x, z, s) in samples:
        rd, rt = polyline_nearest(np.array([x]), np.array([z]), RIVER_PTS)
        hw = float(river_half_width(rt)[0])
        if float(rd[0]) < hw + 0.5:
            bridge_pts.append((s, float(rd[0]), float(rt[0]), hw))
    bridge = None
    if bridge_pts:
        s0 = min(p[0] for p in bridge_pts)
        s1 = max(p[0] for p in bridge_pts)
        cross_t = sum(p[2] for p in bridge_pts) / len(bridge_pts)
        cross_wl = float(river_water_level(np.float64(cross_t)))
        bridge = {
            "s0": round(s0, 3), "s1": round(s1, 3),
            "surface": "stone_bridge",
            "material": "stone",
            "deck_above_water": 1.15,
            "rail_height": 0.95,
            "water_level_at_cross": round(cross_wl, 3),
            "note": "石桥：桥面由运行时按水面上方 deck_above_water 抬升并生成石护栏",
        }

    # 石板路段（村庄内）
    def nearest_s(px, pz):
        return float(min(samples, key=lambda p: (p[0] - px) ** 2 + (p[1] - pz) ** 2)[2])

    stone_s0 = nearest_s(-127.0, -54.0)
    stone_s1 = nearest_s(-82.0, -46.5)
    tunnel = world["tunnel"]
    tunnel_s0 = float(tunnel["s0"])
    tunnel_s1 = float(tunnel["s1"])
    tunnel_pts = tunnel["points"]
    tunnel_floor = [round(float(bilinear_height(Hq, np.float64(x), np.float64(z))), 3) for x, z in tunnel_pts]

    surface_segments = [
        {"s0": round(stone_s0, 3), "s1": round(stone_s1, 3), "surface": "stone_paved"},
        {"s0": round(tunnel_s0, 3), "s1": round(tunnel_s1, 3), "surface": "tunnel"},
    ]
    if bridge is not None:
        surface_segments.append({"s0": bridge["s0"], "s1": bridge["s1"], "surface": "stone_bridge"})

    # 连接节点
    nodes = []

    def add_node(nid, kind, s):
        smp, _tan = road_tangent_at(samples, s)
        y = float(bilinear_height(Hq, np.float64(smp[0]), np.float64(smp[1])))
        lon, lat = local_to_lonlat(smp[0], smp[1])
        nodes.append({
            "id": nid, "kind": kind, "s": round(float(s), 3),
            "position": [round(smp[0], 3), round(y, 3), round(smp[1], 3)],
            "position_local": [round(smp[0], 3), round(smp[1], 3)],
            "position_geo": [round(lon, 7), round(lat, 7)],
            "connected_roads": ["route_proto"],
        })

    add_node("route_start", "endpoint", 0.0)
    add_node("village_gate", "village_gate", stone_s0)
    add_node("village_center", "village_center", nearest_s(-104.0, -56.0))
    add_node("village_east", "village_east", stone_s1)
    if bridge is not None:
        add_node("bridge_start", "bridge_start", bridge["s0"])
        add_node("bridge_end", "bridge_end", bridge["s1"])
    add_node("tunnel_start", "tunnel_start", tunnel_s0)
    add_node("route_end", "tunnel_end", tunnel_s1)

    # 装饰物放置规则（构建时展开为 landmarks）
    rules = []
    rules.append({
        "id": "lamps_village", "type": "lamp", "name": "村庄石板路路灯",
        "spacing": 14.0, "offset": 2.5, "sides": ["left", "right"],
        "s_range": [round(stone_s0 + 4.0, 2), round(stone_s1 - 4.0, 2)],
    })
    if bridge is not None:
        rules.append({
            "id": "lamps_bridge", "type": "lamp", "name": "石桥路灯",
            "at_s": [round(bridge["s0"] - 2.6, 2), round(bridge["s1"] + 2.6, 2)],
            "offset": 2.45, "sides": ["left", "right"],
        })
        fence_end1 = min(bridge["s0"] - 5.0, tunnel_s0 - 8.0)
        rules.append({
            "id": "fence_bridge_west", "type": "fence", "name": "石桥引道围栏",
            "spacing": 2.2, "offset": 2.35, "sides": ["left", "right"],
            "s_range": [round(max(bridge["s0"] - 26.0, stone_s1 + 6.0), 2), round(fence_end1, 2)],
        })
        rules.append({
            "id": "fence_bridge_east", "type": "fence", "name": "石桥东引道围栏",
            "spacing": 2.2, "offset": 2.35, "sides": ["left", "right"],
            "s_range": [round(bridge["s1"] + 5.0, 2), round(min(bridge["s1"] + 26.0, tunnel_s0 - 8.0), 2)],
        })
    rules.append({
        "id": "sign_start", "type": "signpost", "name": "道路起点路牌",
        "at_s": [6.0], "offset": 2.6, "sides": ["right"],
    })
    rules.append({
        "id": "sign_village", "type": "signpost", "name": "村庄入口路牌",
        "at_s": [round(stone_s0 - 3.0, 2)], "offset": 2.6, "sides": ["left"],
    })
    if bridge is not None:
        rules.append({
            "id": "sign_bridge", "type": "signpost", "name": "石桥路牌",
            "at_s": [round(bridge["s0"] - 4.2, 2)], "offset": 2.6, "sides": ["left"],
        })
    rules.append({
        "id": "sign_tunnel", "type": "signpost", "name": "隧道口路牌",
        "at_s": [round(tunnel_s0 - 4.5, 2)], "offset": 2.6, "sides": ["left"],
    })
    rules = [r for r in rules if "s_range" not in r or r["s_range"][1] >= r["s_range"][0]]

    road_chunks = sorted({chunk_of(x, z) for (x, z, _) in samples if chunk_of(x, z)})
    road = {
        "id": "route_proto",
        "name": "原型道路（西入口 → 村庄石板路 → 石桥 → 隧道 → 山脚）",
        "width": ROAD_WIDTH,
        "surface": "dirt",
        "surface_segments": surface_segments,
        "height_fit": "terrain",
        "points_local": [[float(x), float(z)] for x, z in ROAD_PTS],
        "points_geo": [[round(v, 7) for v in local_to_lonlat(x, z)] for x, z in ROAD_PTS],
        "length_m": round(road_len, 3),
        "bridge": bridge,
        "tunnel": {
            "s0": round(tunnel_s0, 3), "s1": round(tunnel_s1, 3),
            "half_width": round(float(tunnel["half_width"]), 3),
            "height": 3.2,
            "floor_profile_local": [[round(float(x), 3), round(float(z), 3)] for x, z in tunnel_pts],
            "floor_heights": tunnel_floor,
            "note": "隧道段地形已离线刻蚀为通道；运行时生成石壁/拱顶/洞口网格",
        },
        "nodes": nodes,
        "decoration_rules": rules,
        "chunks": ["c_%d_%d" % c for c in road_chunks],
    }
    doc = {"format_version": VERSION, "roads": [road]}
    return doc, samples, road_len, bridge, {
        "stone_s0": stone_s0, "stone_s1": stone_s1,
        "tunnel_s0": tunnel_s0, "tunnel_s1": tunnel_s1,
        "chunks": ["c_%d_%d" % c for c in road_chunks],
    }


# ---------------------------------------------------------------------------
# 地标 / 静态物体（路牌 / 路灯 / 围栏 / 箱子）
# ---------------------------------------------------------------------------
LANDMARK_TYPE_INFO = {
    "signpost": {"name": "路牌", "interactive": True, "important": True, "solid": True,
                 "collision": {"shape": "box", "size": [0.32, 2.2, 0.28], "offset": [0.0, 1.1, 0.0]},
                 "nav_half": [0.24, 0.24], "initial_state": {"read": False}, "half_x": 0.65, "half_z": 0.3, "height": 2.2},
    "lamp": {"name": "路灯", "interactive": True, "important": False, "solid": True,
             "collision": {"shape": "box", "size": [0.24, 2.8, 0.24], "offset": [0.0, 1.4, 0.0]},
             "nav_half": [0.22, 0.22], "initial_state": {"lit": True}, "half_x": 0.4, "half_z": 0.4, "height": 2.9},
    "fence": {"name": "围栏", "interactive": False, "important": False, "solid": True,
              "collision": {"shape": "box", "size": [2.2, 1.0, 0.14], "offset": [0.0, 0.5, 0.0]},
              "nav_half": [1.1, 0.12], "initial_state": {}, "half_x": 1.1, "half_z": 0.18, "height": 1.0},
    "crate": {"name": "箱子", "interactive": True, "important": False, "solid": True,
              "collision": {"shape": "box", "size": [0.8, 0.8, 0.8], "offset": [0.0, 0.4, 0.0]},
              "nav_half": [0.42, 0.42], "initial_state": {"opened": False}, "half_x": 0.45, "half_z": 0.45, "height": 0.85},
    "flower_bed": {"name": "花坛", "interactive": False, "important": False, "solid": True,
                   "collision": {"shape": "box", "size": [1.8, 0.45, 1.1], "offset": [0.0, 0.225, 0.0]},
                   "nav_half": [0.95, 0.6], "initial_state": {}, "half_x": 0.95, "half_z": 0.6, "height": 0.62},
    "bench": {"name": "木长椅", "interactive": False, "important": False, "solid": True,
              "collision": {"shape": "box", "size": [1.9, 0.95, 0.62], "offset": [0.0, 0.475, 0.0]},
              "nav_half": [0.95, 0.36], "initial_state": {}, "half_x": 1.0, "half_z": 0.42, "height": 0.98},
    "well": {"name": "石砌水井", "interactive": False, "important": False, "solid": True,
             "collision": {"shape": "box", "size": [2.24, 2.6, 2.24], "offset": [0.0, 1.3, 0.0]},
             "nav_half": [1.15, 1.15], "initial_state": {}, "half_x": 1.24, "half_z": 1.24, "height": 2.2},
    "market_stall": {"name": "集市木摊", "interactive": False, "important": False, "solid": True,
                     "collision": {"shape": "box", "size": [2.56, 2.45, 1.6], "offset": [0.0, 1.225, 0.0]},
                     "nav_half": [1.3, 0.82], "initial_state": {}, "half_x": 1.34, "half_z": 0.86, "height": 2.5},
    "barrel": {"name": "木桶", "interactive": False, "important": False, "solid": True,
               "collision": {"shape": "box", "size": [0.72, 0.92, 0.72], "offset": [0.0, 0.46, 0.0]},
               "nav_half": [0.38, 0.38], "initial_state": {}, "half_x": 0.42, "half_z": 0.42, "height": 0.95},
    "hay_bale": {"name": "干草垛", "interactive": False, "important": False, "solid": True,
                 "collision": {"shape": "box", "size": [1.3, 1.5, 0.9], "offset": [0.0, 0.75, 0.0]},
                 "nav_half": [0.68, 0.48], "initial_state": {}, "half_x": 0.72, "half_z": 0.52, "height": 1.52},
    "boat": {"name": "小木船", "interactive": False, "important": False, "solid": True,
             "collision": {"shape": "box", "size": [3.3, 1.0, 1.3], "offset": [0.0, 0.5, 0.0]},
             "nav_half": [1.7, 0.7], "initial_state": {}, "half_x": 1.78, "half_z": 0.74, "height": 0.95},
}


def make_landmark(lid, ltype, name, x, z, yaw_deg, Hq, source, extra=None):
    info = LANDMARK_TYPE_INFO[ltype]
    y = float(bilinear_height(Hq, np.float64(x), np.float64(z)))
    yaw = math.radians(yaw_deg)
    aabb = rotated_aabb(x, z, yaw, info["half_x"], info["half_z"], y - 0.05, y + info["height"])
    chunks = chunks_for_aabb(aabb, 0.4)
    rec = {
        "id": lid,
        "type": ltype,
        "name": name,
        "position": [round(x, 3), round(y, 3), round(z, 3)],
        "rotation_deg": round(yaw_deg, 3),
        "interactive": bool(info["interactive"]),
        "important": bool(info["important"]),
        "solid": bool(info["solid"]),
        "initial_state": dict(info["initial_state"]),
        "collision": dict(info["collision"]),
        "nav_block": {
            "center": [round(x, 3), round(z, 3)],
            "half": [float(info["nav_half"][0]), float(info["nav_half"][1])],
            "yaw_deg": round(yaw_deg, 3),
        },
        "aabb": [round(v, 3) for v in aabb],
        "chunks": chunks,
        "source": source,
    }
    if extra:
        rec.update(extra)
    return rec


def build_landmarks(world, road_samples, road_info, bridge):
    Hq = world["Hq"]
    out = []

    # 1) 静态地标：村庄广场路牌 + 箱子
    out.append(make_landmark(
        "lm_sign_village_square", "signpost", "村庄广场路牌", -103.0, -59.0, 20.0, Hq,
        {"kind": "static"}, {"important": True}))
    out.append(make_landmark(
        "lm_crate_shop_01", "crate", "商店门口木箱", -98.2, -68.6, 15.0, Hq,
        {"kind": "static"}))
    out.append(make_landmark(
        "lm_crate_lab_01", "crate", "研究所旁木箱", -110.8, -51.5, -10.0, Hq,
        {"kind": "static"}))

    # 2) 道路装饰规则展开
    rules = [
        {"id": "lamps_village", "type": "lamp", "name": "村庄石板路路灯",
         "spacing": 14.0, "offset": 2.5, "sides": ["left", "right"],
         "s_range": [road_info["stone_s0"] + 4.0, road_info["stone_s1"] - 4.0]},
    ]
    if bridge is not None:
        rules.append({"id": "lamps_bridge", "type": "lamp", "name": "石桥路灯",
                      "at_s": [bridge["s0"] - 2.6, bridge["s1"] + 2.6],
                      "offset": 2.45, "sides": ["left", "right"]})
        f1 = min(bridge["s0"] - 5.0, road_info["tunnel_s0"] - 8.0)
        rules.append({"id": "fence_bridge_west", "type": "fence", "name": "石桥引道围栏",
                      "spacing": 2.2, "offset": 2.35, "sides": ["left", "right"],
                      "s_range": [max(bridge["s0"] - 26.0, road_info["stone_s1"] + 6.0), f1]})
        rules.append({"id": "fence_bridge_east", "type": "fence", "name": "石桥东引道围栏",
                      "spacing": 2.2, "offset": 2.35, "sides": ["left", "right"],
                      "s_range": [bridge["s1"] + 5.0, min(bridge["s1"] + 26.0, road_info["tunnel_s0"] - 8.0)]})
    rules.append({"id": "sign_start", "type": "signpost", "name": "道路起点路牌",
                  "at_s": [6.0], "offset": 2.6, "sides": ["right"]})
    rules.append({"id": "sign_village", "type": "signpost", "name": "村庄入口路牌",
                  "at_s": [road_info["stone_s0"] - 3.0], "offset": 2.6, "sides": ["left"]})
    if bridge is not None:
        rules.append({"id": "sign_bridge", "type": "signpost", "name": "石桥路牌",
                      "at_s": [bridge["s0"] - 4.2], "offset": 2.6, "sides": ["left"]})
    rules.append({"id": "sign_tunnel", "type": "signpost", "name": "隧道口路牌",
                  "at_s": [road_info["tunnel_s0"] - 4.5], "offset": 2.6, "sides": ["left"]})

    for rule in rules:
        rtype = rule["type"]
        s_values = []
        if "at_s" in rule:
            s_values = list(rule["at_s"])
        else:
            a, b = rule["s_range"]
            if b < a:
                continue
            n = int(math.floor((b - a) / rule["spacing"])) + 1
            s_values = [a + i * rule["spacing"] for i in range(n)]
        counter = 0
        for s in s_values:
            smp, tan = road_tangent_at(road_samples, s)
            px, pz = smp[0], smp[1]
            perp = (-tan[1], tan[0])
            for side in rule["sides"]:
                sign = 1.0 if side == "right" else -1.0
                x = px + perp[0] * rule["offset"] * sign
                z = pz + perp[1] * rule["offset"] * sign
                if not (WORLD_MIN + 1.0 <= x <= WORLD_MIN + WORLD_SIZE - 1.0
                        and WORLD_MIN + 1.0 <= z <= WORLD_MIN + WORLD_SIZE - 1.0):
                    continue
                if rtype == "fence":
                    yaw_deg = math.degrees(math.atan2(-tan[1], tan[0]))
                else:
                    yaw_deg = math.degrees(math.atan2(-perp[0] * sign, -perp[1] * sign))
                lid = "lm_route_proto_%s_%03d" % (rule["id"], counter)
                counter += 1
                out.append(make_landmark(
                    lid, rtype, "%s %d" % (rule["name"], counter), x, z, yaw_deg, Hq,
                    {"kind": "road_rule", "road_id": "route_proto", "rule_id": rule["id"],
                     "s": round(float(s), 3), "side": side, "offset": float(rule["offset"])}))
    # 保证 ID 唯一
    seen = set()
    uniq = []
    for rec in out:
        lid = rec["id"]
        k = 1
        while lid in seen:
            lid = "%s_%d" % (rec["id"], k)
            k += 1
        rec["id"] = lid
        seen.add(lid)
        uniq.append(rec)
    doc = {
        "format_version": VERSION,
        "id_rule": "稳定唯一 ID；道路装饰物 lm_<road_id>_<rule_id>_<序号>，静态地标 lm_<名称>",
        "landmarks": uniq,
    }
    return doc, uniq


# ---------------------------------------------------------------------------
# Special Geometry（石拱门 / 洞穴口 / 瀑布）
# ---------------------------------------------------------------------------
def _bilinear_scalar(H, x, z):
    return float(bilinear_height(H, np.float64(x), np.float64(z)))


def _grad_at(H, x, z, eps=1.0):
    hx0 = _bilinear_scalar(H, x - eps, z)
    hx1 = _bilinear_scalar(H, x + eps, z)
    hz0 = _bilinear_scalar(H, x, z - eps)
    hz1 = _bilinear_scalar(H, x, z + eps)
    return (hx1 - hx0) / (2.0 * eps), (hz1 - hz0) / (2.0 * eps)


def find_cave_site(H):
    best = None
    for iz in range(106, 130, 2):
        for ix in range(102, 124, 2):
            h = _bilinear_scalar(H, float(ix), float(iz))
            gx, gz = _grad_at(H, float(ix), float(iz), 1.5)
            slope = math.hypot(gx, gz)
            if not (18.0 <= h <= 42.0) or slope < 0.55:
                continue
            score = slope - 0.008 * math.hypot(ix - 112.0, iz - 116.0)
            if best is None or score > best[0]:
                best = (score, float(ix), float(iz), h, gx, gz, slope)
    if best is None:
        return None
    _score, x, z, h, gx, gz, slope = best
    downhill = (-gx / slope, -gz / slope)
    yaw = math.atan2(downhill[0], downhill[1])
    return {"x": x, "z": z, "y": h, "yaw": yaw, "downhill": downhill, "slope": slope}


def find_waterfall_site(H, avoid):
    best = None
    for iz in range(92, 136, 2):
        for ix in range(104, 144, 2):
            x = float(ix)
            z = float(iz)
            if avoid is not None and math.hypot(x - avoid["x"], z - avoid["z"]) < 16.0:
                continue
            gx, gz = _grad_at(H, x, z, 1.5)
            slope = math.hypot(gx, gz)
            if slope < 0.45:
                continue
            downhill = (-gx / slope, -gz / slope)
            uphill = (gx / slope, gz / slope)
            top_x = x + uphill[0] * 7.0
            top_z = z + uphill[1] * 7.0
            if not (WORLD_MIN + 4 <= top_x <= WORLD_MIN + WORLD_SIZE - 4
                    and WORLD_MIN + 4 <= top_z <= WORLD_MIN + WORLD_SIZE - 4):
                continue
            hb = _bilinear_scalar(H, x, z)
            ht = _bilinear_scalar(H, top_x, top_z)
            drop = ht - hb
            if hb < 2.0 or drop < 4.0:
                continue
            if best is None or drop > best[0]:
                best = (drop, x, z, hb, ht, downhill, uphill, slope)
    if best is None:
        return None
    drop, x, z, hb, ht, downhill, uphill, slope = best
    yaw = math.atan2(downhill[0], downhill[1])
    return {"x": x, "z": z, "base_y": hb, "top_y": ht, "height": drop,
            "yaw": yaw, "downhill": downhill, "uphill": uphill, "slope": slope}


def build_special_geometry(world, road_samples, road_info, bridge):
    Hq = world["Hq"]
    out = []

    # 1) 村庄入口石拱门（横跨道路）
    s_arch = road_info["stone_s0"] + 1.5
    smp, tan = road_tangent_at(road_samples, s_arch)
    perp = (-tan[1], tan[0])
    yaw = math.atan2(-perp[1], perp[0])  # local +X 对齐 perp（横跨道路）
    ax, az = smp[0], smp[1]
    ay = _bilinear_scalar(Hq, ax, az)
    pos = [round(ax, 3), round(ay, 3), round(az, 3)]
    aabb = rotated_aabb(ax, az, yaw, 2.95, 0.55, ay - 0.25, ay + 6.3)
    arch_col = []
    arch_nav = []
    for sx in (-2.525, 2.525):
        wp = local_point(pos, yaw, sx, 1.7, 0.0)
        arch_col.append({"shape": "box", "center": [round(v, 3) for v in wp],
                         "size": [0.85, 3.4, 1.05], "yaw_deg": round(math.degrees(yaw), 3)})
        nx, nz = local_to_world_xz(ax, az, yaw, sx, 0.0)
        arch_nav.append({"center": [round(nx, 3), round(nz, 3)], "half": [0.48, 0.58],
                         "yaw_deg": round(math.degrees(yaw), 3)})
    out.append({
        "id": "sg_stone_arch_village",
        "type": "stone_arch",
        "name": "村庄入口石拱门",
        "position": pos,
        "rotation_deg": round(math.degrees(yaw), 3),
        "params": {"opening_half": 2.1, "pillar_center": 2.525, "pillar_width": 0.85,
                   "pillar_height": 3.3, "depth": 1.05, "ring_outer": 2.95, "ring_inner": 2.1},
        "aabb": [round(v, 3) for v in aabb],
        "chunks": chunks_for_aabb(aabb, 0.5),
        "collision": arch_col,
        "nav_blocks": arch_nav,
        "interactive": False,
        "important": False,
    })

    # 2) 山脚洞穴口
    cave = find_cave_site(Hq)
    if cave is not None:
        cx, cz, cy, cyaw = cave["x"], cave["z"], cave["y"] - 0.35, cave["yaw"]
        pos = [round(cx, 3), round(cy, 3), round(cz, 3)]
        aabb = rotated_aabb(cx, cz, cyaw, 2.9, 1.05, cy, cy + 4.6)
        cave_col = [
            {"shape": "box", "center": [round(v, 3) for v in local_point(pos, cyaw, 0.0, 1.55, 0.05)],
             "size": [3.5, 3.1, 1.0], "yaw_deg": round(math.degrees(cyaw), 3)},
            {"shape": "box", "center": [round(v, 3) for v in local_point(pos, cyaw, -2.25, 1.9, 0.0)],
             "size": [1.1, 3.8, 1.5], "yaw_deg": round(math.degrees(cyaw), 3)},
            {"shape": "box", "center": [round(v, 3) for v in local_point(pos, cyaw, 2.25, 1.9, 0.0)],
             "size": [1.1, 3.8, 1.5], "yaw_deg": round(math.degrees(cyaw), 3)},
        ]
        out.append({
            "id": "sg_cave_mountain",
            "type": "cave_entrance",
            "name": "山脚洞穴口",
            "position": pos,
            "rotation_deg": round(math.degrees(cyaw), 3),
            "params": {"opening_width": 3.4, "opening_height": 3.0, "frame_width": 1.1},
            "aabb": [round(v, 3) for v in aabb],
            "chunks": chunks_for_aabb(aabb, 0.5),
            "collision": cave_col,
            "nav_blocks": [{"center": [round(cx, 3), round(cz, 3)], "half": [2.9, 0.9],
                            "yaw_deg": round(math.degrees(cyaw), 3)}],
            "interactive": False,
            "important": False,
        })

    # 3) 瀑布
    fall = find_waterfall_site(Hq, cave)
    if fall is not None:
        fx, fz, fy, fyaw = fall["x"], fall["z"], fall["base_y"], fall["yaw"]
        width = 2.6
        pos = [round(fx, 3), round(fy, 3), round(fz, 3)]
        aabb = rotated_aabb(fx, fz, fyaw, width * 0.5 + 0.2, 0.55, fy, fy + fall["height"] + 0.2)
        out.append({
            "id": "sg_waterfall_mountain",
            "type": "waterfall",
            "name": "山崖瀑布",
            "position": pos,
            "rotation_deg": round(math.degrees(fyaw), 3),
            "params": {"width": width, "height": round(fall["height"], 3),
                       "top_y": round(fall["top_y"], 3), "base_y": round(fy, 3)},
            "aabb": [round(v, 3) for v in aabb],
            "chunks": chunks_for_aabb(aabb, 0.5),
            "collision": [],
            "nav_blocks": [{"center": [round(fx, 3), round(fz, 3)], "half": [1.5, 0.8],
                            "yaw_deg": round(math.degrees(fyaw), 3)}],
            "interactive": False,
            "important": False,
        })

    doc = {"format_version": VERSION,
           "note": "Special Geometry：按 AABB 关联 Chunk；碰撞为独立 BoxShape，nav_blocks 用于离线导航排除",
           "objects": out}
    return doc, out


# ---------------------------------------------------------------------------
# 建筑
# ---------------------------------------------------------------------------
BUILDINGS = [
    # id, style, x, z, rot_deg, width, depth
    ("village_house_a", 0, -119.0, -70.0, 0.0, 6.0, 5.0),
    ("village_shop", 2, -103.0, -72.0, 0.0, 7.0, 5.2),
    ("village_house_b", 0, -87.0, -68.0, 0.0, 6.0, 4.8),
    ("village_lab", 1, -116.0, -47.0, 180.0, 8.0, 6.0),
    ("village_house_c", 0, -96.0, -44.0, 180.0, 6.0, 5.0),
    ("village_gym", 3, -80.0, -46.0, 180.0, 7.0, 5.5),
]


def build_buildings(H):
    out = []
    for bid, style, x, z, rot, w, d in BUILDINGS:
        y = float(bilinear_height(H, np.float64(x), np.float64(z)))
        out.append({
            "id": bid,
            "resource_id": "building_style_%d" % style,
            "style": style,
            "position": [round(x, 3), round(y, 3), round(z, 3)],
            "rotation_deg": rot,
            "size": [w, d],
            "door_offset": 0,
        })
    return {"buildings": out}


# ---------------------------------------------------------------------------
# 植被实例
# ---------------------------------------------------------------------------
VEG_ASSETS = [
    # id, name, path, kind, shadow, tint, collision
    (0, "tree_island_a", "res://assets/models_gl/tree_island_a.glb", "tree", True, [0.40, 0.98, 0.56],
     {"shape": "capsule", "radius": 0.34, "height": 3.4}),
    (1, "tree_island_b", "res://assets/models_gl/tree_island_b.glb", "tree", True, [0.40, 0.96, 0.56],
     {"shape": "capsule", "radius": 0.34, "height": 3.4}),
    (2, "tree_fir", "res://assets/models_gl/tree_fir.glb", "tree", True, [0.44, 0.92, 0.58],
     {"shape": "capsule", "radius": 0.32, "height": 3.2}),
    (3, "tree_jacaranda", "res://assets/models_gl/tree_jacaranda.glb", "tree", True, [0.45, 0.95, 0.60],
     {"shape": "capsule", "radius": 0.34, "height": 3.4}),
    (4, "fern", "res://assets/models_gl/fern.glb", "small", True, [0.46, 0.95, 0.54], {"shape": "none"}),
    (5, "shrub_a", "res://assets/models_gl/shrub_a.glb", "small", True, [0.48, 0.95, 0.56], {"shape": "none"}),
    (6, "grass_clump_a", "res://assets/models_gl/grass_clump_a.glb", "small", False, [0.50, 0.94, 0.54], {"shape": "none"}),
    (7, "flower_clump", "res://assets/models_gl/flower_clump.glb", "small", False, [1.0, 0.96, 0.82], {"shape": "none"}),
    (8, "boulder", "res://assets/models_gl/boulder.glb", "rock", True, [0.92, 0.92, 0.90],
     {"shape": "box", "size": [1.0, 0.8, 1.0]}),
    (9, "rock_moss", "res://assets/models_gl/rock_moss.glb", "rock", True, [0.86, 0.94, 0.84],
     {"shape": "box", "size": [1.0, 0.7, 1.0]}),
]


VEG_LIBRARY_MAP = {
    "tree_island_a": "oak", "tree_island_b": "oak", "tree_fir": "fir", "tree_jacaranda": "blossom",
    "shrub_a": "shrub", "grass_clump_a": "grass_clump", "flower_clump": "flower_patch",
    "boulder": "rock_small", "rock_moss": "rock_flat",
}
_ASSET_CATALOG_CACHE = None


def load_asset_catalog():
    global _ASSET_CATALOG_CACHE
    if _ASSET_CATALOG_CACHE is None:
        p = os.path.join(ROOT, "data", "assets", "catalog.json")
        try:
            with open(p, encoding="utf-8") as f:
                _ASSET_CATALOG_CACHE = json.load(f)
        except Exception:
            _ASSET_CATALOG_CACHE = {}
    return _ASSET_CATALOG_CACHE


def resolve_region_veg_assets():
    """区域植被资产表：保留旧占位字段（path/name 等），按 catalog.placeholders.vegetation 追加
    asset_id / library_lods，并把 tree/rock 的碰撞规格改为资产库 meta 的同款值；返回 (assets, collision_by_id)。"""
    catalog = load_asset_catalog()
    cat_assets = catalog.get("assets", {}) if isinstance(catalog, dict) else {}
    assets = []
    col_by_id = {}
    for aid, name, path, kind, shadow, tint, collision in VEG_ASSETS:
        col = dict(collision)
        rec = {"id": aid, "name": name, "path": path, "kind": kind, "shadow": shadow, "tint": list(tint)}
        lid = VEG_LIBRARY_MAP.get(name)
        entry = cat_assets.get(lid) if lid else None
        if entry:
            lods = [{"level": int(l["level"]), "runtime_glb": l["runtime_glb"], "switch_m": float(l.get("switch_m", 0.0))}
                    for l in entry.get("lods", []) if l.get("runtime_glb")]
            rec["asset_id"] = lid
            rec["library_lods"] = lods
            ccol = entry.get("collision", {})
            if kind == "tree" and ccol.get("radius_m") and ccol.get("height_m"):
                col = {"shape": "capsule", "radius": float(ccol["radius_m"]), "height": min(float(ccol["height_m"]), 6.0)}
            elif kind == "rock":
                if ccol.get("shape") == "box" and ccol.get("size_m"):
                    sz = ccol["size_m"]
                    col = {"shape": "box", "size": [float(sz[0]), float(sz[1]), float(sz[2])]}
                elif ccol.get("shape") == "cylinder" and ccol.get("radius_m") and ccol.get("height_m"):
                    dd = float(ccol["radius_m"]) * 2.0
                    col = {"shape": "box", "size": [dd, float(ccol["height_m"]), dd]}
        rec["collision"] = col
        col_by_id[aid] = col
        assets.append(rec)
    return assets, col_by_id


def _in_world(x, z, margin=2.0):
    return (WORLD_MIN_X + margin) <= x <= (WORLD_MAX_X - margin) and \
           (WORLD_MIN_Z + margin) <= z <= (WORLD_MAX_Z - margin)


def _dist_point_polyline(x, z, pts):
    best = 1e18
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        vx, vz = bx - ax, bz - az
        l2 = vx * vx + vz * vz
        u = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / l2))
        qx, qz = ax + u * vx, az + u * vz
        d2 = (x - qx) ** 2 + (z - qz) ** 2
        if d2 < best:
            best = d2
    return math.sqrt(best)


def build_vegetation(Hq, world, landmarks, special_objs):
    """确定性生成植被实例，返回 (records, counts)。record = (aid, x, y, z, yaw, scale, variant)"""
    records = []
    counts = {a[0]: 0 for a in VEG_ASSETS}
    lake_polys = world["lake_polys"]
    tunnel = world["tunnel"]

    def slope_at(x, z):
        hx0 = _bilinear_scalar(Hq, x - 1.0, z)
        hx1 = _bilinear_scalar(Hq, x + 1.0, z)
        hz0 = _bilinear_scalar(Hq, x, z - 1.0)
        hz1 = _bilinear_scalar(Hq, x, z + 1.0)
        return math.hypot(hx1 - hx0, hz1 - hz0) * 0.5

    def blocked(x, z, road_margin, river_margin, village_r):
        if _dist_point_polyline(x, z, ROAD_PTS) < road_margin:
            return True
        if _dist_point_polyline(x, z, RIVER_PTS) < river_margin:
            return True
        if math.hypot(x - VILLAGE_CENTER[0], z - VILLAGE_CENTER[1]) < village_r:
            return True
        # 海洋/海岸
        s = float(coast_x(np.float64(z))) - x
        if s > -4.0:
            return True
        # 湖泊
        for pts in lake_polys:
            if point_in_polygon(x, z, pts):
                return True
            if _dist_point_polyline(x, z, list(pts) + [pts[0]]) < 2.2:
                return True
        # 隧道走廊
        if _dist_point_polyline(x, z, tunnel["points"]) < tunnel["half_width"] + 2.2:
            return True
        # 地标与特殊几何
        for lm in landmarks:
            lx, lz = lm["position"][0], lm["position"][2]
            if math.hypot(x - lx, z - lz) < 2.0:
                return True
        for sg in special_objs:
            sx, sz = sg["position"][0], sg["position"][2]
            if math.hypot(x - sx, z - sz) < 4.5:
                return True
        return False

    # 1) 密集森林（东北）
    step = 3.3
    gx = np.arange(WORLD_MIN + 3, WORLD_MIN + WORLD_SIZE - 3, step)
    for iz, z in enumerate(gx):
        for ix, x in enumerate(gx):
            jx = x + (_hash_scalar(ix, iz, 1) - 0.5) * step * 0.95
            jz = z + (_hash_scalar(ix, iz, 2) - 0.5) * step * 0.95
            if not _in_world(jx, jz, 3.0):
                continue
            fdx = (jx - FOREST_CENTER[0]) / 86.0
            fdz = (jz - FOREST_CENTER[1]) / 64.0
            fd = math.hypot(fdx, fdz)
            edge = 1.0 + (_hash_scalar(ix, iz, 3) - 0.5) * 0.30
            if fd > edge:
                continue
            density = 0.34 - 0.16 * fd
            if _hash_scalar(ix, iz, 4) > density:
                continue
            if blocked(jx, jz, 4.5, 7.0, 30.0):
                continue
            h = _bilinear_scalar(Hq, jx, jz)
            if h > 26.0 or slope_at(jx, jz) > 0.75:
                continue
            pick = _hash_scalar(ix, iz, 5)
            if pick < 0.62:
                aid = 2  # 冷杉（低面数，森林主体）
            elif pick < 0.92:
                aid = 0
            else:
                aid = 1
            yaw = _hash_scalar(ix, iz, 6) * math.tau
            scale = 0.56 + _hash_scalar(ix, iz, 7) * 0.28
            records.append((aid, jx, h, jz, yaw, scale, iz * 131 + ix))
            counts[aid] += 1

    # 2) 平原与山脚的零散乔木
    step = 11.0
    gx = np.arange(WORLD_MIN + 5, WORLD_MIN + WORLD_SIZE - 5, step)
    for iz, z in enumerate(gx):
        for ix, x in enumerate(gx):
            jx = x + (_hash_scalar(ix, iz, 11) - 0.5) * step * 0.9
            jz = z + (_hash_scalar(ix, iz, 12) - 0.5) * step * 0.9
            if not _in_world(jx, jz, 4.0):
                continue
            if _hash_scalar(ix, iz, 13) > 0.30:
                continue
            if blocked(jx, jz, 5.0, 7.5, 32.0):
                continue
            h = _bilinear_scalar(Hq, jx, jz)
            if h > 18.0 or slope_at(jx, jz) > 0.65:
                continue
            if math.hypot((jx - FOREST_CENTER[0]) / 86.0, (jz - FOREST_CENTER[1]) / 64.0) < 1.0:
                continue
            pick = _hash_scalar(ix, iz, 14)
            aid = 0 if pick < 0.55 else (1 if pick < 0.85 else 2)
            yaw = _hash_scalar(ix, iz, 15) * math.tau
            scale = 0.52 + _hash_scalar(ix, iz, 16) * 0.28
            records.append((aid, jx, h, jz, yaw, scale, iz * 131 + ix))
            counts[aid] += 1

    # 3) 草地草簇 / 花丛
    step = 4.6
    gx = np.arange(WORLD_MIN + 3, WORLD_MIN + WORLD_SIZE - 3, step)
    for iz, z in enumerate(gx):
        for ix, x in enumerate(gx):
            jx = x + (_hash_scalar(ix, iz, 21) - 0.5) * step * 0.9
            jz = z + (_hash_scalar(ix, iz, 22) - 0.5) * step * 0.9
            if not _in_world(jx, jz, 2.0):
                continue
            if blocked(jx, jz, 3.4, 6.5, 18.0):
                continue
            h = _bilinear_scalar(Hq, jx, jz)
            if h > 19.0 or slope_at(jx, jz) > 0.55:
                continue
            r = _hash_scalar(ix, iz, 23)
            if r < 0.08:
                aid = 6
                scale = 0.28 + _hash_scalar(ix, iz, 24) * 0.16
            elif r < 0.14:
                aid = 7
                scale = 0.34 + _hash_scalar(ix, iz, 24) * 0.16
            else:
                continue
            yaw = _hash_scalar(ix, iz, 25) * math.tau
            records.append((aid, jx, h, jz, yaw, scale, iz * 131 + ix))
            counts[aid] += 1

    # 4) 林下蕨类 / 灌木
    step = 4.4
    gx = np.arange(WORLD_MIN + 3, WORLD_MIN + WORLD_SIZE - 3, step)
    for iz, z in enumerate(gx):
        for ix, x in enumerate(gx):
            jx = x + (_hash_scalar(ix, iz, 31) - 0.5) * step * 0.9
            jz = z + (_hash_scalar(ix, iz, 32) - 0.5) * step * 0.9
            if not _in_world(jx, jz, 2.0):
                continue
            fd = math.hypot((jx - FOREST_CENTER[0]) / 86.0, (jz - FOREST_CENTER[1]) / 64.0)
            if fd > 1.05:
                continue
            if blocked(jx, jz, 3.4, 6.5, 18.0):
                continue
            if _hash_scalar(ix, iz, 33) > 0.11:
                continue
            h = _bilinear_scalar(Hq, jx, jz)
            aid = 4 if _hash_scalar(ix, iz, 34) < 0.62 else 5
            yaw = _hash_scalar(ix, iz, 35) * math.tau
            scale = 0.40 + _hash_scalar(ix, iz, 36) * 0.24
            records.append((aid, jx, h, jz, yaw, scale, iz * 131 + ix))
            counts[aid] += 1

    # 5) 山脚与河岸岩石
    step = 9.0
    gx = np.arange(WORLD_MIN + 3, WORLD_MIN + WORLD_SIZE - 3, step)
    for iz, z in enumerate(gx):
        for ix, x in enumerate(gx):
            jx = x + (_hash_scalar(ix, iz, 41) - 0.5) * step * 0.85
            jz = z + (_hash_scalar(ix, iz, 42) - 0.5) * step * 0.85
            if not _in_world(jx, jz, 3.0):
                continue
            if _dist_point_polyline(jx, jz, ROAD_PTS) < 4.0:
                continue
            if _dist_point_polyline(jx, jz, RIVER_PTS) < 7.5:
                continue
            s = float(coast_x(np.float64(jz))) - jx
            if s > -4.0:
                continue
            skip = False
            for pts in lake_polys:
                if point_in_polygon(jx, jz, pts) or _dist_point_polyline(jx, jz, list(pts) + [pts[0]]) < 2.0:
                    skip = True
                    break
            if skip:
                continue
            for lm in landmarks:
                if math.hypot(jx - lm["position"][0], jz - lm["position"][2]) < 1.8:
                    skip = True
                    break
            if skip:
                continue
            h = _bilinear_scalar(Hq, jx, jz)
            sl = slope_at(jx, jz)
            if not (sl > 0.55 or h > 17.0):
                continue
            if _hash_scalar(ix, iz, 43) > 0.32:
                continue
            aid = 8 if _hash_scalar(ix, iz, 44) < 0.5 else 9
            yaw = _hash_scalar(ix, iz, 45) * math.tau
            scale = 0.34 + _hash_scalar(ix, iz, 46) * 0.30
            records.append((aid, jx, h, jz, yaw, scale, iz * 131 + ix))
            counts[aid] += 1

    return records, counts


def pack_vegetation_tile(cx, cz, recs):
    header = struct.pack("<4sHHHHI", b"PPVG", VERSION, cx, cz, len(recs), 0)
    body = bytearray()
    for aid, x, y, z, yaw, scale, variant in recs:
        body += struct.pack("<HHfffff", aid, variant & 0xFFFF, x, y, z, yaw, scale)
    return header + bytes(body)


# ---------------------------------------------------------------------------
# Surface Type + Geographic Mask
# ---------------------------------------------------------------------------
def build_surface_and_masks(world, road_samples, road_info, bridge):
    X, Z, Hq = world["X"], world["Z"], world["Hq"]
    weights = world["weights"]
    coast_s = world["coast_s"]
    G = GLOBAL_GRID

    rd, rt = polyline_nearest(X, Z, RIVER_PTS)
    hw = river_half_width(rt)
    water_river = rd < hw
    wet_river = (rd >= hw) & (rd < hw + 2.6)
    lake_sds = world["lake_sds"]
    water_lake = np.zeros(X.shape, dtype=bool)
    wet_lake = np.zeros(X.shape, dtype=bool)
    for sd in lake_sds:
        water_lake = water_lake | (sd > 0.0)
        wet_lake = wet_lake | ((sd <= 0.0) & (sd > -4.0))
    water_sea = (coast_s > 0.15) | (Hq < SEA_LEVEL - 0.02)
    wet_sea = (coast_s > -3.5) & (coast_s <= 0.15) & (Hq < 1.1)

    water = water_river | water_lake | water_sea
    wetland = (~water) & (wet_river | wet_lake | wet_sea)
    land = ~water

    surf = np.zeros((G, G), dtype=np.uint8)
    rock_w = weights[:, :, 2].astype(np.float64) / 255.0
    sand_w = weights[:, :, 3].astype(np.float64) / 255.0
    surf[rock_w > 0.45] = SURF_ROCK
    surf[sand_w > 0.30] = SURF_SAND
    surf[wetland & (sand_w <= 0.30)] = SURF_MUD

    def raster_road(cx, cz, code, half):
        ix = int(round(cx - WORLD_MIN))
        iz = int(round(cz - WORLD_MIN))
        r = int(math.ceil(half)) + 1
        for dz in range(-r, r + 1):
            gz = iz + dz
            if gz < 0 or gz >= G:
                continue
            wz = WORLD_MIN + gz
            for dx in range(-r, r + 1):
                gx = ix + dx
                if gx < 0 or gx >= G:
                    continue
                wx = WORLD_MIN + gx
                if (wx - cx) ** 2 + (wz - cz) ** 2 <= half * half:
                    surf[gz, gx] = code

    stone_s0, stone_s1 = road_info["stone_s0"], road_info["stone_s1"]
    tunnel_s0, tunnel_s1 = road_info["tunnel_s0"], road_info["tunnel_s1"]
    half_road = ROAD_WIDTH * 0.5 + 0.35
    bridge_cells = np.zeros(X.shape, dtype=bool)
    for (x, z, s) in road_samples:
        if bridge is not None and bridge["s0"] - 0.3 <= s <= bridge["s1"] + 0.3:
            code = SURF_STONE_BRIDGE
            is_bridge = True
        elif tunnel_s0 - 0.2 <= s <= tunnel_s1 + 0.2:
            code = SURF_TUNNEL
            is_bridge = False
        elif stone_s0 <= s <= stone_s1:
            code = SURF_STONE_PAVED
            is_bridge = False
        else:
            code = SURF_DIRT
            is_bridge = False
        raster_road(x, z, code, half_road)
        if is_bridge:
            ix = int(round(x - WORLD_MIN))
            iz = int(round(z - WORLD_MIN))
            r = int(math.ceil(half_road)) + 1
            for dz in range(-r, r + 1):
                gz = iz + dz
                if 0 <= gz < G:
                    wz = WORLD_MIN + gz
                    for dx in range(-r, r + 1):
                        gx = ix + dx
                        if 0 <= gx < G:
                            wx = WORLD_MIN + gx
                            if (wx - x) ** 2 + (wz - z) ** 2 <= half_road * half_road:
                                bridge_cells[gz, gx] = True

    # 桥面覆盖水面：桥面格标记为陆地
    water = water & ~bridge_cells
    land = ~water
    wetland = wetland & ~bridge_cells
    surf[water] = SURF_WATER

    mask = np.zeros((G, G), dtype=np.uint8)
    mask[land] = mask[land] | MASK_LAND
    mask[water] = mask[water] | MASK_WATER
    mask[wetland] = mask[wetland] | MASK_WETLAND

    # 导航水域（比视觉水面略保守，防止贴水行走）
    nav_water = (rd < hw + 0.35) | (coast_s > 0.0) | (Hq < SEA_LEVEL + 0.12)
    for sd in lake_sds:
        nav_water = nav_water | (sd > 0.12)
    nav_water = nav_water & ~bridge_cells
    return surf, mask, water, wetland, nav_water, bridge_cells


# ---------------------------------------------------------------------------
# 导航源构建（坡度 + 水域 + 建筑 + 植被简化碰撞 + 地标 + Special Geometry）
# ---------------------------------------------------------------------------
def _block_rotated_rect(X, Z, block, radius_margin=0.0):
    cx, cz = block["center"]
    hx, hz = block["half"]
    yaw = math.radians(float(block.get("yaw_deg", 0.0)))
    c = math.cos(yaw)
    s = math.sin(yaw)
    dx = X - cx
    dz = Z - cz
    lx = dx * c - dz * s
    lz = dx * s + dz * c
    return (np.abs(lx) <= hx + radius_margin) & (np.abs(lz) <= hz + radius_margin)


def build_navigation(world, buildings, road_samples, bridge, veg_records, landmarks, special_objs,
                     nav_water):
    X, Z, Hq = world["X"], world["Z"], world["Hq"]
    G = GLOBAL_GRID
    gz, gx = np.gradient(Hq, SPACING)
    slope = np.sqrt(gx * gx + gz * gz)
    walk = slope <= 0.95
    walk = walk & ~nav_water
    nav_h = Hq.astype(np.float64).copy()

    # 桥梁：道路/桥面可走并使用桥面高度（先于障碍排除，避免桥旁地标被桥面覆盖误开放）
    if bridge is not None:
        s0, s1 = float(bridge["s0"]), float(bridge["s1"])
        deck_y = float(bridge["water_level_at_cross"]) + float(bridge["deck_above_water"])
        near = [(x, z, s) for (x, z, s) in road_samples if s0 - 4.0 <= s <= s1 + 4.0]
        best_d2 = np.full(X.shape, 1e18)
        best_s = np.zeros(X.shape)
        for (rx, rz, s) in near:
            d2 = (X - rx) ** 2 + (Z - rz) ** 2
            m = d2 < best_d2
            best_d2 = np.where(m, d2, best_d2)
            best_s = np.where(m, s, best_s)
        best_d = np.sqrt(best_d2)
        on_road = best_d <= ROAD_WIDTH * 0.5 + 0.6
        bw = _bridge_weight_np(best_s, s0, s1)
        road_y = (Hq + 0.07) * (1.0 - bw) + deck_y * bw
        walk = np.where(on_road, True, walk)
        nav_h = np.where(on_road, road_y, nav_h)

    for b in buildings["buildings"]:
        bx, bz = b["position"][0], b["position"][2]
        bw, bd = b["size"]
        inside = (np.abs(X - bx) <= bw * 0.5 + 0.55) & (np.abs(Z - bz) <= bd * 0.5 + 0.55)
        walk = walk & ~inside

    def block_rect(blk):
        nonlocal walk
        walk = walk & ~_block_rotated_rect(X, Z, blk, 0.1)
        cx, cz = blk["center"]
        ix = int(round(cx - WORLD_MIN))
        iz = int(round(cz - WORLD_MIN))
        if 0 <= ix < G and 0 <= iz < G:
            walk[iz, ix] = False

    # 地标障碍
    for lm in landmarks:
        if lm.get("solid", False) and lm.get("nav_block"):
            block_rect(lm["nav_block"])

    # Special Geometry 导航障碍
    for sg in special_objs:
        for blk in sg.get("nav_blocks", []):
            block_rect(blk)

    # 植被简化碰撞（树干 Capsule 投影 / 岩石 Box 投影）排除导航
    _, veg_col_by_id = resolve_region_veg_assets()
    for (aid, x, y, z, yaw, scale, _variant) in veg_records:
        col = veg_col_by_id.get(aid)
        if col is None:
            continue
        shape = col.get("shape", "none")
        if shape == "none":
            continue
        if shape == "capsule":
            r = max(0.45, float(col["radius"]) * scale * 1.5)
        else:
            r = max(0.45, max(col["size"][0], col["size"][2]) * 0.5 * scale * 1.3)
        ix = int(round(x - WORLD_MIN))
        iz = int(round(z - WORLD_MIN))
        if 0 <= ix < G and 0 <= iz < G:
            walk[iz, ix] = False
        rr = int(math.ceil(r)) + 1
        for dz in range(-rr, rr + 1):
            gz2 = iz + dz
            if gz2 < 0 or gz2 >= G:
                continue
            wz = WORLD_MIN + gz2
            for dx in range(-rr, rr + 1):
                gx2 = ix + dx
                if gx2 < 0 or gx2 >= G:
                    continue
                wx = WORLD_MIN + gx2
                if (wx - x) ** 2 + (wz - z) ** 2 <= r * r:
                    walk[gz2, gx2] = False
    return walk, nav_h


# ---------------------------------------------------------------------------
# 主构建
# ---------------------------------------------------------------------------
def main():
    global CHUNK, CELLS, GRID, NCH, NCH_X, NCH_Z, OUT, GLOBAL_GRID, GLOBAL_GRID_X, GLOBAL_GRID_Z
    global WORLD_MIN, WORLD_MIN_X, WORLD_MIN_Z, WORLD_SIZE, WORLD_SIZE_X, WORLD_SIZE_Z, WORLD_MAX_X, WORLD_MAX_Z
    args = _parse_cli(sys.argv[1:])
    if any(k in args for k in ("region", "design", "out")):
        sys.exit(build_region_main(args))
    force = bool(args.get("force", False))
    chunk_size = int(args.get("chunk-size", 64))
    if chunk_size not in (32, 64, 128):
        raise SystemExit("--chunk-size must be 32, 64 or 128")
    CHUNK = chunk_size
    CELLS = chunk_size
    GRID = chunk_size + 1
    NCH = WORLD_SIZE // CHUNK
    NCH_X = NCH
    NCH_Z = NCH
    WORLD_MIN_X = WORLD_MIN
    WORLD_MIN_Z = WORLD_MIN
    WORLD_SIZE_X = WORLD_SIZE
    WORLD_SIZE_Z = WORLD_SIZE
    WORLD_MAX_X = WORLD_MIN + WORLD_SIZE
    WORLD_MAX_Z = WORLD_MIN + WORLD_SIZE
    GLOBAL_GRID = NCH * CELLS + 1
    GLOBAL_GRID_X = GLOBAL_GRID
    GLOBAL_GRID_Z = GLOBAL_GRID
    if chunk_size != 64:
        OUT = os.path.join(ROOT, "data", "ppworld_variants", "chunk_%d" % chunk_size)
    print("[ppworld] v%d Chunk 尺寸 %dm -> %d 块，每块 %dx%d 采样，输出 %s" % (
        VERSION, CHUNK, NCH * NCH, GRID, GRID, OUT))
    w = Writer(force=force)

    print("[ppworld] 生成全局高度场 %dx%d（含海洋/湖泊/隧道刻蚀）..." % (GLOBAL_GRID, GLOBAL_GRID))
    world = build_world()
    X, Z, H, Hq = world["X"], world["Z"], world["H"], world["Hq"]
    h_src_min = float(H.min())
    h_src_max = float(H.max())
    q_all = world["q_all"]
    q_err = float(np.abs(Hq - H).max())
    print("[ppworld] 源高度范围 %.3f .. %.3f m，量化误差最大 %.6f m" % (h_src_min, h_src_max, q_err))

    weights = world["weights"]
    print("[ppworld] 材质权重计算完成")

    # 道路 / 桥梁 / 隧道 / 节点 / 装饰规则
    roads_doc, road_samples, road_len, bridge, road_info = build_roads(world)
    road_chunks = road_info["chunks"]
    print("[ppworld] 道路 %.1fm，桥段 %s，隧道 %.1f..%.1fm，节点 %d" % (
        road_len,
        ("%.1f..%.1fm" % (bridge["s0"], bridge["s1"])) if bridge else "无",
        road_info["tunnel_s0"], road_info["tunnel_s1"], len(roads_doc["roads"][0]["nodes"])))

    # 地标
    landmarks_doc, landmark_records = build_landmarks(world, road_samples, road_info, bridge)
    print("[ppworld] 地标 %d 个（路牌 %d / 路灯 %d / 围栏 %d / 箱子 %d）" % (
        len(landmark_records),
        sum(1 for l in landmark_records if l["type"] == "signpost"),
        sum(1 for l in landmark_records if l["type"] == "lamp"),
        sum(1 for l in landmark_records if l["type"] == "fence"),
        sum(1 for l in landmark_records if l["type"] == "crate")))

    # Special Geometry
    sg_doc, sg_records = build_special_geometry(world, road_samples, road_info, bridge)
    print("[ppworld] Special Geometry %d 个：%s" % (
        len(sg_records), ", ".join("%s(%s)" % (o["id"], o["type"]) for o in sg_records)))

    # 建筑
    buildings = build_buildings(Hq)
    print("[ppworld] 建筑 %d 栋" % len(buildings["buildings"]))

    # 植被
    print("[ppworld] 生成植被实例 ...")
    records, veg_counts = build_vegetation(Hq, world, landmark_records, sg_records)

    # Surface / Mask / 水域 / 导航
    surf_grid, mask_grid, water_grid, wetland_grid, nav_water, bridge_cells = build_surface_and_masks(
        world, road_samples, road_info, bridge)
    print("[ppworld] 水域格 %d / 湿地格 %d / 桥面格 %d" % (
        int(water_grid.sum()), int(wetland_grid.sum()), int(bridge_cells.sum())))

    # 每块写入：高度 / 权重 / Surface / Mask
    chunk_files = {}
    for cz in range(NCH):
        for cx in range(NCH):
            cid = "c_%d_%d" % (cx, cz)
            r0 = cz * CELLS
            c0 = cx * CELLS
            hq = q_all[r0:r0 + GRID, c0:c0 + GRID]
            wgt = weights[r0:r0 + GRID, c0:c0 + GRID, :]
            srf = surf_grid[r0:r0 + GRID, c0:c0 + GRID]
            msk = mask_grid[r0:r0 + GRID, c0:c0 + GRID]
            h_rel = "terrain/height/%s.hgt" % cid
            w_rel = "terrain/material_weights/%s.wgt" % cid
            s_rel = "terrain/surface_type/%s.srf" % cid
            m_rel = "geography/surface_masks/%s.msk" % cid
            hh, _ = w.write(h_rel, pack_height_tile(cx, cz, hq))
            wh, _ = w.write(w_rel, pack_weight_tile(cx, cz, wgt))
            sh, _ = w.write(s_rel, pack_surface_tile(cx, cz, srf))
            mh, _ = w.write(m_rel, pack_mask_tile(cx, cz, msk))
            chunk_files[(cx, cz)] = {
                "id": cid, "cx": cx, "cz": cz,
                "height": h_rel, "weights": w_rel, "surface": s_rel, "mask": m_rel,
                "height_hash": hh, "weights_hash": wh, "surface_hash": sh, "mask_hash": mh,
                "height_min": round(float(Hq[r0:r0 + GRID, c0:c0 + GRID].min()), 4),
                "height_max": round(float(Hq[r0:r0 + GRID, c0:c0 + GRID].max()), 4),
                "water_cells": int((msk & MASK_WATER).astype(bool).sum()),
                "wetland_cells": int((msk & MASK_WETLAND).astype(bool).sum()),
            }

    # 低精度回退（4m 采样，97x97）
    fb_bytes = pack_coarse_fallback(H)
    fb_hash, _ = w.write("build/terrain/fallback_coarse.hgt", fb_bytes)

    # 植被分块写出
    per_chunk = {}
    for rec in records:
        c = chunk_of(rec[1], rec[3])
        if c is None:
            continue
        per_chunk.setdefault(c, []).append(rec)
    veg_assets = []
    for aid, name, path, kind, shadow, tint, collision in VEG_ASSETS:
        veg_assets.append({
            "id": aid, "name": name, "path": path, "kind": kind,
            "shadow": shadow, "tint": tint, "collision": collision,
            "count": int(veg_counts[aid]),
        })
    w.write_json("objects/vegetation/vegetation.json", {
        "format_version": VERSION,
        "record_format": "asset_id:u16 variant:u16 x:f32 y:f32 z:f32 yaw:f32 scale:f32 reserved:f32",
        "record_bytes": 24,
        "collision_note": "tree=capsule(radius,height) rock=box(size) 运行时生成简化碰撞并排除导航",
        "assets": veg_assets,
    })
    for (cx, cz), meta in chunk_files.items():
        recs = per_chunk.get((cx, cz), [])
        vrel = "objects/vegetation/%s.veg" % meta["id"]
        vh, _ = w.write(vrel, pack_vegetation_tile(cx, cz, recs))
        meta["vegetation"] = vrel
        meta["vegetation_hash"] = vh
        meta["vegetation_count"] = len(recs)

    # 地标 / 特殊几何 / 道路 / 河流 / 湖泊 写出
    bld_hash, _ = w.write_json("settlements/buildings.json", buildings)
    roads_hash, _ = w.write_json("infrastructure/roads/roads.json", roads_doc)
    lm_hash, _ = w.write_json("objects/landmarks/landmarks.json", landmarks_doc)
    sg_hash, _ = w.write_json("terrain/special_geometry/special_geometry.json", sg_doc)

    river_samples, river_len = sample_polyline(RIVER_PTS, 0.5)
    river_chunks = sorted({chunk_of(x, z) for (x, z, _) in river_samples if chunk_of(x, z)})
    rivers_doc = {
        "format_version": VERSION,
        "rivers": [{
            "id": "river_proto",
            "name": "原型河流（山间河谷 → 平原 → 西侧入海口）",
            "half_width": {
                "downstream": RIVER_HALF_DOWN, "source_extra": RIVER_HALF_EXTRA,
                "power": RIVER_HALF_POWER,
            },
            "water_level": {
                "base": RIVER_BASE_LEVEL, "gain": RIVER_LEVEL_GAIN, "power": RIVER_LEVEL_POWER,
                "note": "level(t)=base+gain*(1-t)^power, t 为从源头(0)到出口(1)的弧长比例",
            },
            "points_local": [[float(x), float(z)] for x, z in RIVER_PTS],
            "points_geo": [[round(v, 7) for v in local_to_lonlat(x, z)] for x, z in RIVER_PTS],
            "length_m": round(river_len, 3),
            "chunks": ["c_%d_%d" % c for c in river_chunks],
        }],
    }
    rivers_hash, _ = w.write_json("geography/rivers/rivers.json", rivers_doc)

    # 湖泊 / 海洋
    lakes_list = []
    for li, lake in enumerate(world["lakes"]):
        lake_mask = world["lake_sds"][li] > 0.0
        lchunks = []
        for cz in range(NCH):
            for cx in range(NCH):
                r0, c0 = cz * CELLS, cx * CELLS
                if bool(lake_mask[r0:r0 + GRID, c0:c0 + GRID].any()):
                    lchunks.append("c_%d_%d" % (cx, cz))
        rec = dict(lake)
        rec["chunks"] = lchunks
        lakes_list.append(rec)
    sea_chunks = []
    for cz in range(NCH):
        for cx in range(NCH):
            r0, c0 = cz * CELLS, cx * CELLS
            sea_cell = (coast_s_chunk := world["coast_s"][r0:r0 + GRID, c0:c0 + GRID]) > 0.15
            if bool(sea_cell.any()):
                sea_chunks.append("c_%d_%d" % (cx, cz))
    lakes_doc = {
        "format_version": VERSION,
        "sea_level": SEA_LEVEL,
        "lakes": lakes_list,
        "ocean": {
            "id": "ocean_west",
            "name": "西侧海洋",
            "sea_level": SEA_LEVEL,
            "coast_formula": "coast_x(z) = -166 + 6*sin(0.045*z+0.7) + 3*sin(0.11*z-0.4)；x < coast_x(z) 为海洋",
            "chunks": sea_chunks,
            "note": "运行时按海平面生成 Chunk 水面层，水域格排除导航；海岸低地为湿地",
        },
    }
    lakes_hash, _ = w.write_json("geography/lakes/lakes.json", lakes_doc)

    # 导航源数据
    walk_global, nav_h_global = build_navigation(
        world, buildings, road_samples, bridge, records, landmark_records, sg_records, nav_water)
    nav_meta = {}
    for cz in range(NCH):
        for cx in range(NCH):
            r0 = cz * CELLS
            c0 = cx * CELLS
            wgt = walk_global[r0:r0 + GRID, c0:c0 + GRID].astype(np.uint8)
            nh = nav_h_global[r0:r0 + GRID, c0:c0 + GRID].astype(np.float32)
            cid = "c_%d_%d" % (cx, cz)
            nrel = "build/navigation/%s.nav" % cid
            nhash, _ = w.write(nrel, pack_nav_tile(cx, cz, wgt, nh))
            nav_meta[(cx, cz)] = {"path": nrel, "hash": nhash, "walkable": int(wgt.sum())}
    print("[ppworld] 导航源：可行走采样 %d / %d (%.1f%%)" % (
        int(walk_global.sum()), walk_global.size, 100.0 * float(walk_global.sum()) / float(walk_global.size)))

    # 每块对象引用
    def ids_in_chunks(recs):
        m = {}
        for rec in recs:
            for cid in rec.get("chunks", []):
                m.setdefault(cid, []).append(rec["id"])
        return m

    lm_by_chunk = ids_in_chunks(landmark_records)
    sg_by_chunk = ids_in_chunks(sg_records)
    lake_by_chunk = {}
    for lake in lakes_list:
        for cid in lake["chunks"]:
            lake_by_chunk.setdefault(cid, []).append(lake["id"])

    # 构建索引
    chunks_index = []
    for cz in range(NCH):
        for cx in range(NCH):
            meta = chunk_files[(cx, cz)]
            cid = meta["id"]
            chunks_index.append({
                "id": cid,
                "cx": cx,
                "cz": cz,
                "origin": [WORLD_MIN + cx * CHUNK, WORLD_MIN + cz * CHUNK],
                "size": CHUNK,
                "lods": [1, 2, 4],
                "files": {
                    "height": meta["height"],
                    "weights": meta["weights"],
                    "surface": meta["surface"],
                    "mask": meta["mask"],
                    "vegetation": meta["vegetation"],
                    "navigation": nav_meta[(cx, cz)]["path"],
                },
                "hashes": {
                    "height": meta["height_hash"],
                    "weights": meta["weights_hash"],
                    "surface": meta["surface_hash"],
                    "mask": meta["mask_hash"],
                    "vegetation": meta["vegetation_hash"],
                    "navigation": nav_meta[(cx, cz)]["hash"],
                },
                "height_min": meta["height_min"],
                "height_max": meta["height_max"],
                "vegetation_count": meta["vegetation_count"],
                "nav_walkable": nav_meta[(cx, cz)]["walkable"],
                "water_cells": meta["water_cells"],
                "wetland_cells": meta["wetland_cells"],
                "collision": {
                    "terrain": "heightmap",
                    "buildings": "box",
                    "vegetation": "capsule/box",
                    "landmarks": "box",
                    "special_geometry": "box",
                    "water": "query",
                },
                "objects": {
                    "roads": ["route_proto"] if cid in road_chunks else [],
                    "rivers": ["river_proto"] if (cx, cz) in river_chunks else [],
                    "lakes": lake_by_chunk.get(cid, []),
                    "landmarks": lm_by_chunk.get(cid, []),
                    "special_geometry": sg_by_chunk.get(cid, []),
                },
            })
    index = {
        "format_version": VERSION,
        "generator": {"tool": "tools/ppworld_build.py", "version": "2.0"},
        "world": {
            "chunk_size": CHUNK,
            "chunk_cells": CELLS,
            "grid": GRID,
            "sample_spacing": SPACING,
            "chunks_x": NCH,
            "chunks_z": NCH,
            "world_min": [WORLD_MIN, WORLD_MIN],
            "world_max": [WORLD_MIN + WORLD_SIZE, WORLD_MIN + WORLD_SIZE],
            "sea_level": SEA_LEVEL,
            "height_encoding": {"bits": 16, "offset": H_MIN, "scale": H_SCALE,
                                "source_min": round(h_src_min, 4), "source_max": round(h_src_max, 4)},
        },
        "fallback_coarse": {"path": "build/terrain/fallback_coarse.hgt", "hash": fb_hash, "stride": 4, "grid": 97},
        "vectors": {
            "roads": {"path": "infrastructure/roads/roads.json", "hash": roads_hash},
            "rivers": {"path": "geography/rivers/rivers.json", "hash": rivers_hash},
            "lakes": {"path": "geography/lakes/lakes.json", "hash": lakes_hash},
            "buildings": {"path": "settlements/buildings.json", "hash": bld_hash},
            "landmarks": {"path": "objects/landmarks/landmarks.json", "hash": lm_hash},
            "special_geometry": {"path": "terrain/special_geometry/special_geometry.json", "hash": sg_hash},
            "vegetation": {"path": "objects/vegetation/vegetation.json"},
        },
        "counts": {
            "chunks": NCH * NCH,
            "buildings": len(buildings["buildings"]),
            "landmarks": len(landmark_records),
            "special_geometry": len(sg_records),
            "lakes": len(lakes_list),
            "vegetation_total": len(records),
            "vegetation_by_asset": {a["name"]: a["count"] for a in veg_assets},
            "water_cells": int(water_grid.sum()),
            "wetland_cells": int(wetland_grid.sum()),
        },
        "chunks": chunks_index,
    }
    w.write_json("build/index.json", index)

    coord_doc = {
        "format_version": VERSION,
        "name": "PPWorld Coordinate System (Prototype V2)",
        "planet": {
            "radius_km": PLANET_R_KM,
            "circumference_km": round(2.0 * math.pi * PLANET_R_KM, 3),
            "deg_meters": round(DEG_M, 4),
        },
        "geographic": {
            "lon_range": [-180.0, 180.0],
            "lat_range": [-90.0, 90.0],
            "elevation_unit": "m",
        },
        "global_projection": {
            "name": "Equirectangular (Plate Carree)",
            "blueprint_px_per_degree": BLUEPRINT_PX_PER_DEG,
            "blueprint_canvas_px": [7200, 3600],
            "blueprint_formula": "x=(lon+180)*20; y=(90-lat)*20",
            "meters_per_degree": round(DEG_M, 4),
            "meters_formula": "gx=(lon+180)*deg_m; gz=(90-lat)*deg_m",
        },
        "local_projection": {
            "name": "Local tangent-plane equirectangular",
            "origin": {"lon": ORIGIN_LON, "lat": ORIGIN_LAT},
            "meters_per_degree_lon": round(M_LON, 4),
            "meters_per_degree_lat": round(M_LAT, 4),
            "axes": "+X east, +Z south, +Y up (meters)",
            "formula": "x=(lon-origin_lon)*m_lon; z=(origin_lat-lat)*m_lat; y=elev",
            "inverse_formula": "lon=origin_lon+x/m_lon; lat=origin_lat-z/m_lat",
            "local_bounds": [WORLD_MIN, WORLD_MIN, WORLD_MIN + WORLD_SIZE, WORLD_MIN + WORLD_SIZE],
            "note": "技术原型取样区，锚定关都枢纽附近(86E,31N)，不代表最终投影；正式投影需按全球覆盖评估后冻结。",
        },
        "runtime": {
            "coordinate_type": "Godot Vector3 float32",
            "units": "meters",
            "chunk_size": CHUNK,
            "chunk_cells": CELLS,
            "sample_spacing": SPACING,
            "height_quantization": {"bits": 16, "offset": H_MIN, "scale": H_SCALE},
        },
    }
    w.write_json("coordinate_system.json", coord_doc)

    manifest = {
        "format": "PPWorld",
        "format_version": VERSION,
        "name": "宝可梦星球 PPWorld 源数据（技术原型 V2）",
        "coordinate_system": "coordinate_system.json",
        "build_index": "build/index.json",
        "layers": {
            "terrain_height": {"path": "terrain/height/", "format": "PPHT binary 16-bit quantized height tiles", "chunks": NCH * NCH},
            "terrain_material_weights": {"path": "terrain/material_weights/", "format": "PPWT RGBA8 weights (grass,dirt,rock,sand)", "chunks": NCH * NCH},
            "terrain_surface_type": {"path": "terrain/surface_type/", "format": "PPST u8 surface type tiles (natural,dirt,rock,sand,stone_paved,stone_bridge,wood_bridge,mud,tunnel,water)", "chunks": NCH * NCH},
            "geography_surface_masks": {"path": "geography/surface_masks/", "format": "PPGM u8 bitmask (bit0 land, bit1 water, bit2 wetland)", "chunks": NCH * NCH},
            "geography_rivers": {"path": "geography/rivers/rivers.json", "format": "vector polyline + width/level profiles"},
            "geography_lakes": {"path": "geography/lakes/lakes.json", "format": "lake polygons + water levels + west ocean/sea level"},
            "infrastructure_roads": {"path": "infrastructure/roads/roads.json", "format": "vector polyline + surface segments + bridge/tunnel + nodes + decoration rules"},
            "terrain_special_geometry": {"path": "terrain/special_geometry/special_geometry.json", "format": "special geometry objects (stone_arch/cave_entrance/waterfall) with AABB/chunks/collision/nav_blocks"},
            "settlements": {"path": "settlements/buildings.json", "format": "building instance records"},
            "objects_landmarks": {"path": "objects/landmarks/landmarks.json", "format": "landmarks (signpost/lamp/fence/crate) with stable unique IDs + interactive states"},
            "objects_vegetation": {"path": "objects/vegetation/vegetation.json", "format": "binary instance transforms + asset table + simplified collision specs"},
            "build_navigation": {"path": "build/navigation/", "format": "PPNV binary walkable grid + nav heights (bridge-aware, obstacle-excluded)", "chunks": NCH * NCH},
            "build": {"path": "build/", "format": "index + fallback coarse height + validation report"},
        },
        "notes": [
            "所有尺寸、LOD 阈值、缓存预算均为初始测试值，需经原型测量后冻结。",
            "行政/地区边界不参与 Chunk 或源数据切分。",
            "道路与河流为完整连续矢量源，运行时按 Chunk 裁切渲染片段。",
            "Surface Type / Geographic Mask / Special Geometry / 地标均为独立图层，可单独重建。",
        ],
    }
    w.write_json("manifest.json", manifest)

    print("[ppworld] 写出文件：变更 %d，跳过 %d（内容未变）" % (w.changed, w.skipped))
    print("[ppworld] 植被总数 %d：%s" % (len(records), {a["name"]: a["count"] for a in veg_assets}))


# ===========================================================================
# 区域设计数据驱动构建（PPWorld Region，格式仍为 V2 产物契约）
# ===========================================================================
REGION_ROOT = os.path.join(ROOT, "data", "ppworld_regions")

SURFACE_NAME_TO_CODE = {
    "natural": SURF_NATURAL, "dirt": SURF_DIRT, "rock": SURF_ROCK, "sand": SURF_SAND,
    "stone_paved": SURF_STONE_PAVED, "stone_bridge": SURF_STONE_BRIDGE,
    "wood_bridge": SURF_WOOD_BRIDGE, "mud": SURF_MUD, "tunnel": SURF_TUNNEL,
    "water": SURF_WATER,
}


def _parse_cli(argv):
    args = {}
    for a in argv:
        if not a.startswith("--"):
            continue
        body = a[2:]
        if "=" in body:
            k, v = body.split("=", 1)
            args[k] = v
        else:
            args[body] = True
    return args


def _resolve_input_path(p):
    if os.path.isabs(p):
        return os.path.abspath(p)
    cands = [os.path.abspath(p), os.path.join(ROOT, p), os.path.join(os.path.dirname(ROOT), p)]
    for c in cands:
        if os.path.exists(c):
            return os.path.abspath(c)
    return os.path.abspath(p)


def region_dir(region_id):
    return os.path.join(REGION_ROOT, str(region_id))


def load_region_design(design_dir):
    with open(os.path.join(design_dir, "region.json"), "r", encoding="utf-8") as f:
        region_doc = json.load(f)
    with open(os.path.join(design_dir, "layout.json"), "r", encoding="utf-8") as f:
        layout_doc = json.load(f)
    return region_doc, layout_doc


def configure_region(region_doc, chunk_size=None):
    """按区域设计配置全局网格/高度量化参数（供区域构建与校验共用，支持矩形世界）。"""
    global CHUNK, CELLS, GRID, NCH, NCH_X, NCH_Z, WORLD_MIN, WORLD_MIN_X, WORLD_MIN_Z
    global WORLD_SIZE, WORLD_SIZE_X, WORLD_SIZE_Z, WORLD_MAX_X, WORLD_MAX_Z
    global SPACING, GLOBAL_GRID, GLOBAL_GRID_X, GLOBAL_GRID_Z
    global H_MIN, H_MAX, H_SCALE, SEA_LEVEL
    w = region_doc["world"]
    CHUNK = int(chunk_size or w.get("chunk_size", 64))
    CELLS = CHUNK
    GRID = CHUNK + 1
    size_m = w.get("size_m", 512.0)
    if isinstance(size_m, (list, tuple)):
        size_m = float(size_m[0])
    else:
        size_m = float(size_m)
    mn = w.get("min", [-size_m * 0.5, -size_m * 0.5])
    mx = w.get("max", [size_m * 0.5, size_m * 0.5])
    WORLD_MIN_X = float(mn[0])
    WORLD_MIN_Z = float(mn[1])
    WORLD_MAX_X = float(mx[0])
    WORLD_MAX_Z = float(mx[1])
    WORLD_SIZE_X = WORLD_MAX_X - WORLD_MIN_X
    WORLD_SIZE_Z = WORLD_MAX_Z - WORLD_MIN_Z
    WORLD_MIN = WORLD_MIN_X
    WORLD_SIZE = WORLD_SIZE_X
    SPACING = float(w.get("sample_spacing", 1.0))
    NCH_X = int(round(WORLD_SIZE_X / CHUNK))
    NCH_Z = int(round(WORLD_SIZE_Z / CHUNK))
    NCH = NCH_X
    GLOBAL_GRID_X = NCH_X * CELLS + 1
    GLOBAL_GRID_Z = NCH_Z * CELLS + 1
    GLOBAL_GRID = GLOBAL_GRID_X
    H_MIN = float(w.get("height_min", -8.0))
    H_MAX = float(w.get("height_max", 64.0))
    H_SCALE = (H_MAX - H_MIN) / 65535.0
    SEA_LEVEL = float(w.get("sea_level", 0.0))
    return CHUNK


def region_coast_z(X, coast):
    return (float(coast.get("base_z", 150.0))
            + float(coast.get("amp1", 0.0)) * np.sin(X * float(coast.get("freq1", 0.03)) + float(coast.get("phase1", 0.0)))
            + float(coast.get("amp2", 0.0)) * np.sin(X * float(coast.get("freq2", 0.07)) + float(coast.get("phase2", 0.0))))


def region_coast_s(x, z, coast):
    return float(z) - float(region_coast_z(np.float64(x), coast))


def region_height_field(X, Z, layout):
    t = layout["terrain"]
    h = np.full(X.shape, float(t.get("base_height", 4.0)), dtype=np.float64)
    nr = t.get("north_rise")
    if nr:
        h = h + float(nr.get("per_m", 0.0)) * np.maximum(0.0, float(nr.get("start_z", 0.0)) - Z)
    lf = t.get("low_freq", {})
    if lf:
        h = h + float(lf.get("sin_amp", 0.0)) * np.sin(
            X * float(lf.get("sin_fx", 0.017)) + float(lf.get("sin_px", 0.0))) * np.cos(
            Z * float(lf.get("sin_fz", 0.015)) + float(lf.get("sin_pz", 0.0)))
        if float(lf.get("fbm_amp", 0.0)) > 0.0:
            fq = float(lf.get("fbm_freq", 0.028))
            h = h + (fbm(X * fq + 10.0, Z * fq - 5.0, seed=int(lf.get("fbm_seed", 11)),
                         octaves=int(lf.get("fbm_octaves", 4))) - 0.5) * float(lf.get("fbm_amp", 0.0))
        if float(lf.get("fbm_amp2", 0.0)) > 0.0:
            fq2 = float(lf.get("fbm2_freq", 0.075))
            h = h + (fbm(X * fq2 + 3.0, Z * fq2 + 7.0, seed=int(lf.get("fbm2_seed", 53)), octaves=3) - 0.5) \
                * float(lf.get("fbm_amp2", 0.0))
    for hill in t.get("hills", []):
        cx, cz = hill["center"]
        r = float(hill["radius"])
        sx = float(hill.get("scale_x", 1.0))
        sz = float(hill.get("scale_z", 1.0))
        d2 = ((X - float(cx)) * sx) ** 2 + ((Z - float(cz)) * sz) ** 2
        w = np.exp(-d2 / (r * r))
        if float(hill.get("power", 1.0)) != 1.0:
            w = np.power(np.clip(w, 0.0, 1.0), float(hill["power"]))
        h = h + float(hill["height"]) * w
    for pl in t.get("plateaus", []):
        cx, cz = pl["center"]
        rx = float(pl["rx"])
        rz = float(pl["rz"])
        d = np.sqrt(((X - float(cx)) / rx) ** 2 + ((Z - float(cz)) / rz) ** 2)
        w = 1.0 - smoothstep(float(pl.get("inner", 0.72)), float(pl.get("outer", 1.0)), d)
        h = h * (1.0 - w) + float(pl["height"]) * w
    return h


def apply_region_coast(H, X, Z, coast):
    if not coast or not coast.get("enabled", True):
        return H, np.full(X.shape, -1e9)
    cz = region_coast_z(X, coast)
    s = Z - cz
    shore = float(coast.get("shore_height", 0.15))
    inland = float(coast.get("inland_height", 1.3))
    blend = float(coast.get("blend_width", 12.0))
    drop = float(coast.get("sea_drop", 0.9))
    sea_blend = float(coast.get("sea_blend", 3.0))
    sea_slope = float(coast.get("sea_slope", 0.30))
    max_depth = float(coast.get("max_depth", 7.0))
    land_target = inland + (shore - inland) * np.clip((s + blend) / blend, 0.0, 1.0)
    sea_target = shore - drop * smoothstep(0.0, sea_blend, s) - sea_slope * np.maximum(s - sea_blend, 0.0)
    target = np.where(s <= 0.0, land_target, sea_target)
    target = np.maximum(target, -max_depth)
    w = smoothstep(-blend, -1.0, s)
    w = np.where(s > -1.0, 1.0, w)
    return H * (1.0 - w) + target * w, s


def apply_region_perimeter_ridge(H, X, Z, layout):
    """世界边缘的自然地形屏障：西 / 东 / 北三侧沿边界抬升成陡峭山脊。
    山脊内侧坡度大于导航可行走上限（默认 0.95），玩家会被真实坡度挡住，
    不需要依赖贴着世界边界的隐形墙；海侧（南）随海岸线收束，不生成海上长墙。"""
    pr = layout["terrain"].get("perimeter_ridge")
    if not pr or not pr.get("enabled", True):
        return H
    width = float(pr.get("width", 11.0))
    inner = float(pr.get("inner", 0.32))
    height = float(pr.get("height", 8.5))
    d = np.minimum(np.minimum(X - WORLD_MIN_X, WORLD_MAX_X - X), Z - WORLD_MIN_Z)
    w = 1.0 - smoothstep(width * inner, width, d)
    coast_cfg = layout["terrain"].get("coast", {})
    if coast_cfg.get("enabled", True):
        s = Z - region_coast_z(X, coast_cfg)
        w = w * (1.0 - smoothstep(-2.0, 1.5, s))
    return H + height * w


def polyline_nearest_xy(px, pz, pts):
    """返回查询点到折线最近距离与最近点坐标。"""
    best_d2 = np.full(np.shape(px), 1e18)
    best_x = np.zeros(np.shape(px))
    best_z = np.zeros(np.shape(px))
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        vx = bx - ax
        vz = bz - az
        l2 = vx * vx + vz * vz
        if l2 < 1e-12:
            continue
        u = np.clip(((px - ax) * vx + (pz - az) * vz) / l2, 0.0, 1.0)
        qx = ax + u * vx
        qz = az + u * vz
        d2 = (px - qx) ** 2 + (pz - qz) ** 2
        m = d2 < best_d2
        best_d2 = np.where(m, d2, best_d2)
        best_x = np.where(m, qx, best_x)
        best_z = np.where(m, qz, best_z)
    return np.sqrt(best_d2), best_x, best_z


def _scalar_polyline_nearest(x, z, pts):
    best_d2 = 1e18
    best_s = 0.0
    cum = 0.0
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        vx = bx - ax
        vz = bz - az
        l2 = vx * vx + vz * vz
        if l2 < 1e-12:
            continue
        u = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / l2))
        qx = ax + u * vx
        qz = az + u * vz
        d2 = (x - qx) ** 2 + (z - qz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_s = cum + u * math.sqrt(l2)
        cum += math.sqrt(l2)
    total = cum if cum > 1e-9 else 1.0
    return math.sqrt(best_d2), best_s / total


def river_half_width_from(d, t):
    return float(d["downstream"]) + float(d["source_extra"]) * np.power(
        np.clip(1.0 - t, 0.0, 1.0), float(d["power"]))


def river_level_from(d, t):
    return float(d["base"]) + float(d["gain"]) * np.power(
        np.clip(1.0 - t, 0.0, 1.0), float(d["power"]))


def road_corridor_flatten(H, X, Z, layout):
    for road in layout.get("roads", []):
        if not road.get("flatten", False):
            continue
        pts = [tuple(p) for p in road["points"]]
        half = float(road.get("width", 3.2)) * 0.5
        extra = float(road.get("flatten_extra", 2.5))
        falloff = float(road.get("flatten_falloff", 5.0))
        d, qx, qz = polyline_nearest_xy(X, Z, pts)
        w = 1.0 - smoothstep(half + extra, half + extra + falloff, d)
        h_road = bilinear_height(H, qx, qz)
        H = H * (1.0 - w) + h_road * w
    return H


def carve_region_rivers(H, X, Z, layout):
    infos = []
    for rv in layout["terrain"].get("rivers", []):
        pts = [tuple(p) for p in rv["points"]]
        rd, rt = polyline_nearest(X, Z, pts)
        hw = river_half_width_from(rv["half_width"], rt)
        wl = river_level_from(rv["water_level"], rt)
        inside = rd <= hw
        bed_drop = float(rv.get("bed_drop", 0.85))
        bed_extra = float(rv.get("bed_center_extra", 0.35))
        bank_rise = float(rv.get("bank_rise", 0.18))
        bank_slope = float(rv.get("bank_slope", 0.62))
        b0, b1 = rv.get("bank_blend", [8.0, 18.0])
        bed = wl - bed_drop - bed_extra * (1.0 - np.clip(rd / np.maximum(hw, 1e-6), 0.0, 1.0))
        bank = wl + bank_rise + (rd - hw) * bank_slope
        target = np.where(inside, bed, bank)
        w = 1.0 - smoothstep(hw + float(b0), hw + float(b1), rd)
        w = np.where(inside, 1.0, w)
        H = H * (1.0 - w) + target * w
        infos.append({"def": rv, "pts": pts, "rd": rd, "rt": rt, "hw": hw, "wl": wl})
    return H, infos


def carve_region_lakes(H, X, Z, layout):
    info = []
    sds = []
    polys = []
    for defn in layout["terrain"].get("lakes", []):
        pts = lake_polygon(defn)
        cx, cz = defn["center"]
        level = float(bilinear_height(H, np.float64(cx), np.float64(cz))) - 0.25
        level = max(level, SEA_LEVEL + 0.55)
        sd = polygon_signed_distance(X, Z, pts)
        inside = sd > 0.0
        depth = float(defn.get("depth", 2.0))
        bed = level - 0.45 - depth * smoothstep(0.0, 4.0, sd)
        bank_rise = float(defn.get("bank_rise", 0.10))
        bank_slope = float(defn.get("bank_slope", 0.30))
        blend = float(defn.get("bank_blend", 6.0))
        bank = level + bank_rise + np.maximum(-sd, 0.0) * bank_slope
        target = np.where(inside, bed, bank)
        w = np.where(inside, 1.0, 1.0 - smoothstep(0.0, blend, -sd))
        H = H * (1.0 - w) + target * w
        sds.append(sd)
        polys.append(pts)
        info.append({
            "id": defn["id"], "name": defn["name"], "kind": "lake",
            "center": [float(cx), float(cz)], "depth": depth,
            "water_level": round(float(level), 3),
            "area_m2": round(polygon_area(pts), 1),
            "polygon_local": [[round(float(x), 3), round(float(z), 3)] for x, z in pts],
            "polygon_geo": [[round(v, 7) for v in local_to_lonlat(x, z)] for x, z in pts],
        })
    return H, info, sds, polys


def _resolve_s_bound(seg, keys, point_key, samples):
    for k in keys:
        if k in seg:
            return float(seg[k])
    if point_key in seg:
        p = seg[point_key]
        return float(min(samples, key=lambda q: (q[0] - float(p[0])) ** 2 + (q[1] - float(p[1])) ** 2)[2])
    raise ValueError("missing s bound: keys=%s point=%s" % (keys, point_key))


def _resolve_road_tunnel(rdef, samples, Hq):
    tdef = rdef.get("tunnel")
    if not tdef:
        return None
    s0 = _resolve_s_bound(tdef, ("s0", "from_s"), "from_point", samples)
    s1 = _resolve_s_bound(tdef, ("s1", "to_s"), "to_point", samples)
    if s1 < s0:
        s0, s1 = s1, s0
    pts = [tuple(p) for p in rdef["points"]]
    orig_in = []
    for (px, pz) in pts:
        ss = min(samples, key=lambda q: (q[0] - px) ** 2 + (q[1] - pz) ** 2)[2]
        if s0 - 0.6 <= ss <= s1 + 0.6:
            orig_in.append((px, pz))
    if len(orig_in) < 2:
        near = [(x, z) for (x, z, s) in samples if s0 - 0.01 <= s <= s1 + 0.01]
        if len(near) < 2:
            return None
        orig_in = [near[0], near[-1]]
    floor_heights = [round(float(bilinear_height(Hq, np.float64(x), np.float64(z))), 3) for x, z in orig_in]
    return {
        "s0": round(s0, 3), "s1": round(s1, 3),
        "half_width": float(tdef.get("half_width", 2.6)),
        "height": float(tdef.get("height", 3.2)),
        "floor_profile_local": [[round(float(x), 3), round(float(z), 3)] for x, z in orig_in],
        "floor_heights": floor_heights,
        "note": "隧道段地形已离线刻蚀为通道；运行时生成石壁/拱顶/洞口网格",
    }


def carve_region_tunnels(H, X, Z, layout):
    for rdef in layout.get("roads", []):
        if not rdef.get("tunnel"):
            continue
        pts = [tuple(p) for p in rdef["points"]]
        samples, _total = sample_polyline(pts, 0.5)
        tunnel = _resolve_road_tunnel(rdef, samples, H)
        if tunnel is None:
            continue
        tpts = [tuple(p) for p in tunnel["floor_profile_local"]]
        cum, total = polyline_cumulative(tpts)
        best_d2 = np.full(X.shape, 1e18)
        best_t = np.zeros(X.shape)
        for i in range(len(tpts) - 1):
            ax, az = tpts[i]
            bx, bz = tpts[i + 1]
            vx = bx - ax
            vz = bz - az
            l2 = vx * vx + vz * vz
            if l2 < 1e-12:
                continue
            u = np.clip(((X - ax) * vx + (Z - az) * vz) / l2, 0.0, 1.0)
            qx = ax + u * vx
            qz = az + u * vz
            d2 = (X - qx) ** 2 + (Z - qz) ** 2
            m = d2 < best_d2
            best_d2 = np.where(m, d2, best_d2)
            best_t = np.where(m, (cum[i] + u * math.sqrt(l2)) / max(total, 1e-9), best_t)
        d = np.sqrt(best_d2)
        fh = tunnel["floor_heights"]
        y0, y1 = float(fh[0]), float(fh[-1])
        floor = y0 + (y1 - y0) * best_t
        hw = float(tunnel["half_width"])
        w = 1.0 - smoothstep(hw, hw + 2.5, d)
        H = H * (1.0 - w) + (floor - 0.06) * w
    return H


def build_region_weights(X, Z, H, world, layout):
    wcfg = layout["terrain"].get("weights", {})
    gz, gx = np.gradient(H, SPACING)
    slope = np.sqrt(gx * gx + gz * gz)
    roads = layout.get("roads", [])
    grass = np.ones_like(H)
    dirt = np.zeros_like(H)
    for road in roads:
        half = float(road.get("width", 3.2)) * 0.5
        pts = [tuple(p) for p in road["points"]]
        rd, _ = polyline_nearest(X, Z, pts)
        dirt = np.maximum(dirt, smoothstep(half + 1.8, max(0.1, half - 0.4), rd) * 0.9)
    for plaza in layout.get("plazas", []):
        cx, cz = plaza["center"]
        r = float(plaza["radius"])
        pd = np.sqrt((X - float(cx)) ** 2 + (Z - float(cz)) ** 2)
        dirt = np.maximum(dirt, (1.0 - smoothstep(r - 1.0, r + 5.0, pd)) * 0.75)
    rs0, rs1 = wcfg.get("rock_slope", [0.16, 0.34])
    rh0, rh1 = wcfg.get("rock_height", [8.2, 11.0])
    rock = np.clip(smoothstep(float(rs0), float(rs1), slope) * 1.25
                   + smoothstep(float(rh0), float(rh1), H) * 0.85, 0.0, 1.0)
    sand = np.zeros_like(H)
    coast_cfg = layout["terrain"].get("coast", {})
    if coast_cfg.get("enabled", True):
        beach_width = float(coast_cfg.get("beach_width", 14.0))
        sand = np.maximum(sand, smoothstep(-beach_width, -1.0, world["coast_s"]) * 0.95)
    for info in world["river_infos"]:
        rd = info["rd"]
        hw = info["hw"]
        sand = np.maximum(sand, smoothstep(hw + 4.5, hw + 0.5, rd) * 0.95)
        dirt = np.maximum(dirt, (1.0 - smoothstep(hw + 0.2, hw + 3.0, rd)) * 0.55)
    for sd in world["lake_sds"]:
        sand = np.maximum(sand, smoothstep(-4.0, -0.5, sd) * 0.95)
        dirt = np.maximum(dirt, (1.0 - smoothstep(0.4, 4.0, np.abs(sd))) * 0.55)
    wet_band = np.zeros(X.shape, dtype=bool)
    for info in world["river_infos"]:
        rd, hw = info["rd"], info["hw"]
        wet_band = wet_band | ((rd >= hw) & (rd < hw + float(wcfg.get("wetland_river_band", 2.6))))
    if coast_cfg.get("enabled", True):
        wet_band = wet_band | ((world["coast_s"] > -float(wcfg.get("wetland_coast_band", 3.5)))
                               & (world["coast_s"] <= 0.15) & (H < 1.1))
    for sd in world["lake_sds"]:
        wet_band = wet_band | ((sd <= 0.0) & (sd > -float(wcfg.get("wetland_lake_band", 4.0))))
    dirt = np.clip(dirt + wet_band.astype(np.float64) * 0.85, 0.0, 1.0)
    grass = grass * (1.0 - rock * 0.75)
    total = grass + dirt + rock + sand + 1e-6
    w = np.stack([grass / total, dirt / total, rock / total, sand / total], axis=-1)
    w = np.clip(w, 0.0, 1.0)
    w = w / np.maximum(w.sum(axis=-1, keepdims=True), 1e-6)
    # 石铺广场：用岩石层（灰色石板贴图）覆盖草地/泥土权重，使广场在视觉上真正是石板地面
    for plaza in layout.get("plazas", []):
        if plaza.get("surface", "stone_paved") != "stone_paved":
            continue
        cx, cz = plaza["center"]
        r = float(plaza["radius"])
        pd = np.sqrt((X - float(cx)) ** 2 + (Z - float(cz)) ** 2)
        pw = 1.0 - smoothstep(r - 0.6, r + 0.6, pd)
        if coast_cfg.get("enabled", True):
            pw = pw * smoothstep(0.4, -1.2, world["coast_s"])
        pw = pw[:, :, None]
        stone = np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float64)
        w = w * (1.0 - pw) + stone * pw
    return (w * 255.0 + 0.5).astype(np.uint8)


def build_region_world(region_doc, layout, chunk_size=None):
    configure_region(region_doc, chunk_size=chunk_size)
    xs = np.arange(GLOBAL_GRID_X, dtype=np.float64) * SPACING + WORLD_MIN_X
    zs = np.arange(GLOBAL_GRID_Z, dtype=np.float64) * SPACING + WORLD_MIN_Z
    X, Z = np.meshgrid(xs, zs)
    sources = layout.get("terrain_sources")
    if sources:
        blend = layout.get("terrain_blend", {})
        seam_z = float(blend.get("seam_z", 0.0))
        band = max(float(blend.get("band", 24.0)), 0.5)
        w_south = smoothstep(seam_z - band, seam_z + band, Z)
        H = None
        for si, src in enumerate(sources):
            dz = float(src.get("shift_z", 0.0))
            Zl = Z - dz
            tdoc = src["terrain"]
            Hs = region_height_field(X, Zl, {"terrain": tdoc})
            Hs, _ = apply_region_coast(Hs, X, Zl, tdoc.get("coast"))
            if len(sources) == 2:
                w = w_south if si == 0 else (1.0 - w_south)
            else:
                w = np.ones(X.shape) if si == 0 else np.zeros(X.shape)
            H = Hs * w if H is None else H + Hs * w
    else:
        H = region_height_field(X, Z, layout)
        H, _ = apply_region_coast(H, X, Z, layout["terrain"].get("coast"))
    coast_cfg = layout["terrain"].get("coast", {})
    if coast_cfg.get("enabled", True):
        coast_s = Z - region_coast_z(X, coast_cfg)
        coast_z_grid = region_coast_z(X, coast_cfg)
    else:
        coast_s = np.full(X.shape, -1e9)
        coast_z_grid = np.full(X.shape, 1e9)
    H = apply_region_perimeter_ridge(H, X, Z, layout)
    H = road_corridor_flatten(H, X, Z, layout)
    H, river_infos = carve_region_rivers(H, X, Z, layout)
    H, lakes, lake_sds, lake_polys = carve_region_lakes(H, X, Z, layout)
    H = carve_region_tunnels(H, X, Z, layout)
    q_all = np.clip(np.round((H - H_MIN) / H_SCALE), 0, 65535).astype(np.uint16)
    Hq = H_MIN + q_all.astype(np.float64) * H_SCALE
    world = {
        "X": X, "Z": Z, "H": H, "Hq": Hq, "q_all": q_all,
        "lakes": lakes, "lake_sds": lake_sds, "lake_polys": lake_polys,
        "river_infos": river_infos, "coast_s": coast_s, "coast_z": coast_z_grid,
    }
    world["weights"] = build_region_weights(X, Z, H, world, layout)
    return world


# ---------------------------------------------------------------------------
# 区域道路 / 建筑 / 地标 / Special Geometry / 植被
# ---------------------------------------------------------------------------
def road_surface_at_region(rec, s):
    bridge = rec.get("bridge")
    if bridge is not None and float(bridge["s0"]) - 0.01 <= s <= float(bridge["s1"]) + 0.01:
        return bridge["surface"]
    tunnel = rec.get("tunnel")
    if tunnel is not None and float(tunnel["s0"]) - 0.01 <= s <= float(tunnel["s1"]) + 0.01:
        return "tunnel"
    for seg in rec.get("surface_segments", []):
        if float(seg["s0"]) <= s <= float(seg["s1"]):
            return seg["surface"]
    return rec.get("surface", "dirt")


def build_region_roads(world, layout):
    Hq = world["Hq"]
    out_roads = []
    meta = {}
    for rdef in layout.get("roads", []):
        rid = rdef["id"]
        pts = [tuple(p) for p in rdef["points"]]
        samples, road_len = sample_polyline(pts, 0.5)
        width = float(rdef.get("width", 3.2))
        segs = []
        for seg in rdef.get("surface_segments", []):
            s0 = _resolve_s_bound(seg, ("s0", "from_s"), "from_point", samples)
            s1 = _resolve_s_bound(seg, ("s1", "to_s"), "to_point", samples)
            if s1 < s0:
                s0, s1 = s1, s0
            segs.append({"id": seg.get("id", seg.get("surface", "seg")),
                         "s0": round(s0, 3), "s1": round(s1, 3), "surface": seg["surface"]})
        bridge = None
        bdef = rdef.get("bridge")
        if bdef:
            if bdef.get("whole_road"):
                s0, s1 = 0.0, road_len
                wl = float(bdef.get("water_level_at_cross", SEA_LEVEL))
            elif any(k in bdef for k in ("s_range", "from_point", "to_point", "s0", "s1", "from_s", "to_s")):
                if "s_range" in bdef:
                    s0, s1 = float(bdef["s_range"][0]), float(bdef["s_range"][1])
                else:
                    s0 = _resolve_s_bound(bdef, ("s0", "from_s"), "from_point", samples)
                    s1 = _resolve_s_bound(bdef, ("s1", "to_s"), "to_point", samples)
                if s1 < s0:
                    s0, s1 = s1, s0
                wl = float(bdef.get("water_level_at_cross", SEA_LEVEL))
            else:
                margin = float(bdef.get("margin", 0.5))
                cross = []
                for (x, z, s) in samples:
                    best = None
                    for info in world["river_infos"]:
                        d, t = _scalar_polyline_nearest(x, z, info["pts"])
                        hw = float(river_half_width_from(info["def"]["half_width"], np.float64(t)))
                        if d < hw + margin:
                            wl_i = float(river_level_from(info["def"]["water_level"], np.float64(t)))
                            if best is None or d - hw < best[0]:
                                best = (d - hw, wl_i)
                    if best is not None:
                        cross.append((s, best[1]))
                if cross:
                    s0 = min(c[0] for c in cross)
                    s1 = max(c[0] for c in cross)
                    wl = sum(c[1] for c in cross) / len(cross)
                else:
                    s0 = s1 = 0.0
                    wl = SEA_LEVEL
            if s1 > s0:
                surf = bdef.get("surface", "stone_bridge")
                is_stone = surf == "stone_bridge"
                bridge = {
                    "s0": round(s0, 3), "s1": round(s1, 3),
                    "surface": surf,
                    "material": bdef.get("material", "stone" if is_stone else "wood"),
                    "deck_above_water": float(bdef.get("deck_above_water", 1.15 if is_stone else 0.95)),
                    "rail_height": float(bdef.get("rail_height", 0.95 if is_stone else 0.85)),
                    "water_level_at_cross": round(wl, 3),
                    "note": "桥梁：桥面由运行时按水面上方 deck_above_water 抬升并生成护栏",
                }
                if not any(s["surface"] == surf and abs(s["s0"] - s0) < 0.01 for s in segs):
                    segs.append({"id": "bridge", "s0": round(s0, 3), "s1": round(s1, 3), "surface": surf})
        tunnel = _resolve_road_tunnel(rdef, samples, Hq)
        if tunnel is not None and not any(s["surface"] == "tunnel" for s in segs):
            segs.append({"id": "tunnel", "s0": tunnel["s0"], "s1": tunnel["s1"], "surface": "tunnel"})
        nodes = []

        def add_node(nid, kind, s):
            smp, _tan = road_tangent_at(samples, s)
            y = float(bilinear_height(Hq, np.float64(smp[0]), np.float64(smp[1])))
            lon, lat = local_to_lonlat(smp[0], smp[1])
            nodes.append({
                "id": nid, "kind": kind, "s": round(float(s), 3),
                "position": [round(smp[0], 3), round(y, 3), round(smp[1], 3)],
                "position_local": [round(smp[0], 3), round(smp[1], 3)],
                "position_geo": [round(lon, 7), round(lat, 7)],
                "connected_roads": [rid],
            })

        for nd in rdef.get("nodes", []):
            if "at_s" in nd:
                s = float(nd["at_s"])
            elif "at_point" in nd:
                s = float(min(samples, key=lambda q: (q[0] - float(nd["at_point"][0])) ** 2
                              + (q[1] - float(nd["at_point"][1])) ** 2)[2])
            else:
                continue
            add_node(nd["id"], nd.get("kind", "node"), s)
        if bridge is not None:
            add_node(rid + "_bridge_start", "bridge_start", bridge["s0"])
            add_node(rid + "_bridge_end", "bridge_end", bridge["s1"])
        rules = []
        for rule in rdef.get("decoration_rules", []):
            r = dict(rule)
            if "at_s_points" in r:
                r["at_s"] = [round(float(min(samples, key=lambda q: (q[0] - float(p[0])) ** 2
                                                       + (q[1] - float(p[1])) ** 2)[2]), 2)
                             for p in r.pop("at_s_points")]
            if "s_range_points" in r:
                p0, p1 = r.pop("s_range_points")
                sa = float(min(samples, key=lambda q: (q[0] - float(p0[0])) ** 2 + (q[1] - float(p0[1])) ** 2)[2])
                sb = float(min(samples, key=lambda q: (q[0] - float(p1[0])) ** 2 + (q[1] - float(p1[1])) ** 2)[2])
                r["s_range"] = [round(min(sa, sb), 2), round(max(sa, sb), 2)]
            rules.append(r)
        rules = [r for r in rules if "s_range" not in r or r["s_range"][1] >= r["s_range"][0]]
        road_chunks = sorted({chunk_of(x, z) for (x, z, _) in samples if chunk_of(x, z)})
        rec = {
            "id": rid, "name": rdef.get("name", rid), "width": width,
            "surface": rdef.get("surface", "dirt"),
            "surface_segments": sorted(segs, key=lambda s: s["s0"]),
            "height_fit": "terrain",
            "points_local": [[float(x), float(z)] for x, z in pts],
            "points_geo": [[round(v, 7) for v in local_to_lonlat(x, z)] for x, z in pts],
            "length_m": round(road_len, 3),
            "bridge": bridge, "tunnel": tunnel,
            "nodes": nodes, "decoration_rules": rules,
            "chunks": ["c_%d_%d" % c for c in road_chunks],
        }
        out_roads.append(rec)
        meta[rid] = {"def": rdef, "samples": samples, "length": road_len, "bridge": bridge,
                     "tunnel": tunnel, "segments": rec["surface_segments"], "width": width,
                     "chunks": rec["chunks"], "nodes": nodes, "rules": rules}
    doc = {"format_version": VERSION, "roads": out_roads}
    return doc, meta


# 建筑 asset_id 默认映射（style → 资产库 asset_id；与 game/data/assets/catalog.json 对应）
DEFAULT_BUILDING_ASSET_BY_STYLE = {0: "house_small", 1: "oak_lab", 2: "house_two_story"}


def build_region_buildings(Hq, layout):
    out = []
    for b in layout.get("buildings", []):
        x, z = float(b["position"][0]), float(b["position"][1])
        y = float(bilinear_height(Hq, np.float64(x), np.float64(z)))
        style = int(b.get("style", 0))
        rec = {
            "id": b["id"], "name": b.get("name", b["id"]),
            "resource_id": "building_style_%d" % style, "style": style,
            "position": [round(x, 3), round(y, 3), round(z, 3)],
            "rotation_deg": float(b.get("rotation_deg", 0.0)),
            "size": [float(b["size"][0]), float(b["size"][1])],
            "door_offset": float(b.get("door_offset", 0.0)),
        }
        if b.get("asset_id"):
            rec["asset_id"] = str(b["asset_id"])
        else:
            dflt = DEFAULT_BUILDING_ASSET_BY_STYLE.get(style)
            if dflt:
                rec["asset_id"] = dflt
        if b.get("model"):
            rec["model"] = str(b["model"])
        if b.get("height"):
            rec["height"] = float(b["height"])
        out.append(rec)
    return {"buildings": out}


def build_region_landmarks(world, layout, buildings, road_doc, road_meta):
    Hq = world["Hq"]
    out = []
    for spec in layout.get("landmarks", []):
        ltype = spec["type"]
        if ltype not in LANDMARK_TYPE_INFO:
            raise ValueError("unknown landmark type: " + str(ltype))
        x, z = float(spec["position"][0]), float(spec["position"][1])
        extra = {"kind": "static"}
        if "text" in spec:
            extra["text"] = spec["text"]
        if "important" in spec:
            extra["important"] = bool(spec["important"])
        if "interactive" in spec:
            extra["interactive"] = bool(spec["interactive"])
        for _k in ("asset_id", "model"):
            if spec.get(_k):
                extra[_k] = str(spec[_k])
        out.append(make_landmark(
            str(spec["id"]), ltype, spec.get("name", spec["id"]), x, z,
            float(spec.get("rotation_deg", 0.0)), Hq, extra, extra))
    for fb in layout.get("flower_beds", []):
        x, z = float(fb["position"][0]), float(fb["position"][1])
        fb_id = str(fb["id"])
        if not fb_id.startswith("lm_"):
            fb_id = "lm_" + fb_id
        out.append(make_landmark(
            fb_id, "flower_bed", fb.get("name", "花坛"), x, z,
            float(fb.get("rotation_deg", 0.0)), Hq, {"kind": "static"}))
    for run in layout.get("fence_runs", []):
        ax, az = float(run["from"][0]), float(run["from"][1])
        bx, bz = float(run["to"][0]), float(run["to"][1])
        dx, dz = bx - ax, bz - az
        length = math.hypot(dx, dz)
        if length < 0.1:
            continue
        n = max(1, int(math.ceil(length / 2.2)))
        seg_len = length / n
        ux, uz = dx / length, dz / length
        yaw_deg = math.degrees(math.atan2(-uz, ux))
        for i in range(n):
            cx = ax + ux * (i + 0.5) * seg_len
            cz = az + uz * (i + 0.5) * seg_len
            lid = "lm_fence_%s_%03d" % (run["id"], i)
            out.append(make_landmark(
                lid, "fence", "%s %d" % (run.get("name", "木栅栏"), i + 1), cx, cz, yaw_deg, Hq,
                {"kind": "fence_run", "run_id": run["id"]}))
    for rec in road_doc["roads"]:
        rid = rec["id"]
        samples = road_meta[rid]["samples"]
        for rule in rec.get("decoration_rules", []):
            rtype = rule["type"]
            s_values = []
            if "at_s" in rule:
                s_values = list(rule["at_s"])
            else:
                a, b = rule["s_range"]
                if b < a or float(rule.get("spacing", 0.0)) <= 0.0:
                    continue
                n = int(math.floor((b - a) / float(rule["spacing"]))) + 1
                s_values = [a + i * float(rule["spacing"]) for i in range(n)]
            counter = 0
            for s in s_values:
                smp, tan = road_tangent_at(samples, s)
                px, pz = smp[0], smp[1]
                perp = (-tan[1], tan[0])
                for side in rule.get("sides", ["left", "right"]):
                    sign = 1.0 if side == "right" else -1.0
                    x = px + perp[0] * float(rule["offset"]) * sign
                    z = pz + perp[1] * float(rule["offset"]) * sign
                    if not _in_world(x, z, 1.0):
                        continue
                    if rtype == "fence":
                        yaw_deg = math.degrees(math.atan2(-tan[1], tan[0]))
                    else:
                        yaw_deg = math.degrees(math.atan2(-perp[0] * sign, -perp[1] * sign))
                    lid = "lm_%s_%s_%03d" % (rid, rule["id"], counter)
                    counter += 1
                    out.append(make_landmark(
                        lid, rtype, "%s %d" % (rule.get("name", rtype), counter), x, z, yaw_deg, Hq,
                        {"kind": "road_rule", "road_id": rid, "rule_id": rule["id"],
                         "s": round(float(s), 3), "side": side, "offset": float(rule["offset"])}))
    seen = set()
    uniq = []
    for rec in out:
        lid = rec["id"]
        k = 1
        while lid in seen:
            lid = "%s_%d" % (rec["id"], k)
            k += 1
        rec["id"] = lid
        seen.add(lid)
        uniq.append(rec)
    doc = {
        "format_version": VERSION,
        "id_rule": "稳定唯一 ID；道路装饰物 lm_<road_id>_<rule_id>_<序号>，静态地标 lm_<名称>",
        "landmarks": uniq,
    }
    return doc, uniq


def build_region_special_geometry(world, layout, road_doc, road_meta):
    Hq = world["Hq"]
    out = []
    for spec in layout.get("special_geometry", []):
        stype = spec["type"]
        params = dict(spec.get("params", {}))
        if "anchor_road" in spec:
            rid = spec["anchor_road"]
            samples = road_meta[rid]["samples"]
            ap = spec.get("anchor_point", [0.0, 0.0])
            s = float(min(samples, key=lambda q: (q[0] - float(ap[0])) ** 2 + (q[1] - float(ap[1])) ** 2)[2])
            smp, tan = road_tangent_at(samples, s)
            perp = (-tan[1], tan[0])
            yaw = math.atan2(-perp[1], perp[0])
            ax, az = smp[0], smp[1]
            ay = _bilinear_scalar(Hq, ax, az)
        else:
            pos0 = spec.get("position", [0.0, 0.0, 0.0])
            ax, ay, az = float(pos0[0]), float(pos0[1]), float(pos0[2])
            yaw = math.radians(float(spec.get("rotation_deg", 0.0)))
            perp = (math.cos(yaw), -math.sin(yaw))
        pos = [round(ax, 3), round(ay, 3), round(az, 3)]
        if stype in ("wood_arch", "stone_arch"):
            oh = float(params.get("opening_half", 2.1 if stype == "stone_arch" else 2.2))
            pw = float(params.get("post_width", 0.85 if stype == "stone_arch" else 0.5))
            ph = float(params.get("post_height", 3.3))
            depth = float(params.get("depth", 1.05 if stype == "stone_arch" else 0.55))
            beam_h = float(params.get("beam_height", 0.45))
            roof_h = float(params.get("roof_height", 0.55 if stype == "wood_arch" else 0.0))
            sx_post = oh + pw * 0.5
            cols = []
            navs = []
            for sx in (-sx_post, sx_post):
                wp = local_point(pos, yaw, sx, ph * 0.5, 0.0)
                cols.append({"shape": "box", "center": [round(v, 3) for v in wp],
                             "size": [pw, ph, depth], "yaw_deg": round(math.degrees(yaw), 3)})
                nx, nz = local_to_world_xz(ax, az, yaw, sx, 0.0)
                navs.append({"center": [round(nx, 3), round(nz, 3)],
                             "half": [pw * 0.5 + 0.1, depth * 0.5 + 0.15],
                             "yaw_deg": round(math.degrees(yaw), 3)})
            aabb = rotated_aabb(ax, az, yaw, oh + pw + 0.15, depth * 0.5 + 0.35,
                                ay - 0.25, ay + ph + beam_h + roof_h + 0.2)
            if stype == "wood_arch":
                params.update({"opening_half": oh, "post_width": pw, "post_height": ph,
                               "beam_height": beam_h, "depth": depth, "roof_height": roof_h,
                               "sign_width": float(params.get("sign_width", 2.4)),
                               "sign_height": float(params.get("sign_height", 0.7))})
            out.append({
                "id": spec["id"], "type": stype, "name": spec.get("name", spec["id"]),
                "position": pos, "rotation_deg": round(math.degrees(yaw), 3),
                "params": params, "aabb": [round(v, 3) for v in aabb],
                "chunks": chunks_for_aabb(aabb, 0.5),
                "collision": cols, "nav_blocks": navs,
                "interactive": False, "important": False,
            })
        else:
            # 通用显式对象（cave_entrance / waterfall 等由设计显式给出碰撞与障碍）
            hx = float(spec.get("half_x", 2.5))
            hz = float(spec.get("half_z", 1.0))
            hgt = float(spec.get("height", 4.0))
            aabb = rotated_aabb(ax, az, yaw, hx, hz, ay - 0.25, ay + hgt)
            out.append({
                "id": spec["id"], "type": stype, "name": spec.get("name", spec["id"]),
                "position": pos, "rotation_deg": round(math.degrees(yaw), 3),
                "params": params, "aabb": [round(v, 3) for v in aabb],
                "chunks": chunks_for_aabb(aabb, 0.5),
                "collision": spec.get("collision", []),
                "nav_blocks": spec.get("nav_blocks", []),
                "interactive": False, "important": False,
            })
    doc = {"format_version": VERSION,
           "note": "Special Geometry：按 AABB 关联 Chunk；碰撞为独立 BoxShape，nav_blocks 用于离线导航排除",
           "objects": out}
    return doc, out


def _pick_weighted_asset(assets, p, ps):
    total = sum(float(a.get("weight", 1.0)) for a in assets)
    if total <= 0.0:
        total = 1.0
    acc = 0.0
    for a in assets:
        acc += float(a.get("weight", 1.0)) / total
        if p <= acc or a is assets[-1]:
            sc = a.get("scale", [0.6, 0.9])
            return int(a["id"]), float(sc[0]) + (float(sc[1]) - float(sc[0])) * ps
    sc = assets[-1].get("scale", [0.6, 0.9])
    return int(assets[-1]["id"]), float(sc[0]) + (float(sc[1]) - float(sc[0])) * ps


def build_region_vegetation(world, layout, region_doc, buildings, landmarks, sg_objs, road_doc, road_meta):
    X, Z, Hq = world["X"], world["Z"], world["Hq"]
    GX, GZ = GLOBAL_GRID_X, GLOBAL_GRID_Z
    road_d = np.full(X.shape, 1e18)
    for rec in road_doc["roads"]:
        pts = [tuple(p) for p in rec["points_local"]]
        rd, _ = polyline_nearest(X, Z, pts)
        road_d = np.minimum(road_d, rd)
    river_clear = np.full(X.shape, 1e18)
    for info in world["river_infos"]:
        river_clear = np.minimum(river_clear, info["rd"] - info["hw"])
    lake_clear = np.full(X.shape, 1e18)
    for sd in world["lake_sds"]:
        lake_clear = np.minimum(lake_clear, -sd)
    coast_s = world["coast_s"]
    coast_cfg = layout["terrain"].get("coast", {})
    coast_enabled = bool(coast_cfg.get("enabled", True))
    gz, gx = np.gradient(Hq, SPACING)
    slope = np.sqrt(gx * gx + gz * gz)

    def raster_points_mask(points, radius):
        mask = np.zeros(X.shape, dtype=bool)
        if radius <= 0.0:
            return mask
        r = int(math.ceil(radius)) + 1
        for (px, pz) in points:
            ix = int(round(px - WORLD_MIN_X))
            iz = int(round(pz - WORLD_MIN_Z))
            ix0 = max(0, ix - r)
            ix1 = min(GX, ix + r + 1)
            iz0 = max(0, iz - r)
            iz1 = min(GZ, iz + r + 1)
            if ix1 <= ix0 or iz1 <= iz0:
                continue
            sub_x = X[iz0:iz1, ix0:ix1]
            sub_z = Z[iz0:iz1, ix0:ix1]
            mask[iz0:iz1, ix0:ix1] |= ((sub_x - px) ** 2 + (sub_z - pz) ** 2) <= radius * radius
        return mask

    def raster_rect_mask(cx, cz, yaw_deg, half_x, half_z, margin):
        mask = np.zeros(X.shape, dtype=bool)
        yaw = math.radians(yaw_deg)
        c = math.cos(yaw)
        s = math.sin(yaw)
        r = int(math.ceil(math.hypot(half_x + margin, half_z + margin))) + 1
        ix = int(round(cx - WORLD_MIN_X))
        iz = int(round(cz - WORLD_MIN_Z))
        ix0 = max(0, ix - r)
        ix1 = min(GX, ix + r + 1)
        iz0 = max(0, iz - r)
        iz1 = min(GZ, iz + r + 1)
        if ix1 <= ix0 or iz1 <= iz0:
            return mask
        sub_x = X[iz0:iz1, ix0:ix1]
        sub_z = Z[iz0:iz1, ix0:ix1]
        dx = sub_x - cx
        dz = sub_z - cz
        lx = dx * c - dz * s
        lz = dx * s + dz * c
        mask[iz0:iz1, ix0:ix1] = (np.abs(lx) <= half_x + margin) & (np.abs(lz) <= half_z + margin)
        return mask

    landmark_pts = [(float(l["position"][0]), float(l["position"][2])) for l in landmarks]
    sg_pts = [(float(o["position"][0]), float(o["position"][2])) for o in sg_objs]
    bld_list = []
    for b in buildings["buildings"]:
        bld_list.append((float(b["position"][0]), float(b["position"][2]),
                         float(b.get("rotation_deg", 0.0)),
                         float(b["size"][0]) * 0.5, float(b["size"][1]) * 0.5))
    keepouts = {k["id"]: k for k in layout.get("keepout_areas", [])}

    records = []
    counts = {a[0]: 0 for a in VEG_ASSETS}
    for rule in layout.get("vegetation", {}).get("rules", []):
        seed = int(rule.get("seed", 1))
        step = float(rule.get("step", 8.0))
        density = float(rule.get("density", 0.3))
        av = rule.get("avoid", {})
        cons = rule.get("constraints", {})
        allow_coast = bool(rule.get("allow_coast", False))
        blocked = np.zeros(X.shape, dtype=bool)
        blocked |= road_d < float(av.get("road", 4.0))
        blocked |= river_clear < float(av.get("river", 3.0))
        blocked |= lake_clear < float(av.get("lake", 3.0))
        if not allow_coast and coast_enabled:
            blocked |= coast_s > -float(av.get("coast", 4.0))
        blocked |= raster_points_mask(landmark_pts, float(av.get("landmark", 1.8)))
        blocked |= raster_points_mask(sg_pts, float(av.get("sg", 4.5)))
        for (bx, bz, brot, bhx, bhz) in bld_list:
            blocked |= raster_rect_mask(bx, bz, brot, bhx, bhz, float(av.get("building", 3.5)))
        for kid in av.get("keepouts", []):
            ko = keepouts.get(kid)
            if ko is None:
                continue
            cx, cz = ko["center"]
            rx, rz = float(ko["rx"]), float(ko["rz"])
            blocked |= (((X - float(cx)) / rx) ** 2 + ((Z - float(cz)) / rz) ** 2) < 1.0
        # 水体/水域保护
        blocked |= river_clear <= 0.25
        blocked |= lake_clear <= 0.25
        if coast_enabled:
            if allow_coast:
                blocked |= coast_s > 0.15
            else:
                blocked |= coast_s > -0.3
        blocked |= Hq <= SEA_LEVEL + 0.08
        area = rule.get("area", {"type": "all"})
        atype = area.get("type", "all")
        if atype == "rect":
            b = area["bounds"]
            xs = np.arange(float(b[0]), float(b[2]) + 1e-6, step)
            zs = np.arange(float(b[1]), float(b[3]) + 1e-6, step)
        elif atype == "ellipse":
            cx, cz = area["center"]
            rx, rz = float(area["rx"]), float(area["rz"])
            xs = np.arange(float(cx) - rx, float(cx) + rx + 1e-6, step)
            zs = np.arange(float(cz) - rz, float(cz) + rz + 1e-6, step)
        else:
            ab = area.get("bounds")
            if ab:
                xs = np.arange(float(ab[0]) + 3.0, float(ab[2]) - 3.0, step)
                zs = np.arange(float(ab[1]) + 3.0, float(ab[3]) - 3.0, step)
            else:
                xs = np.arange(WORLD_MIN_X + 3.0, WORLD_MAX_X - 3.0, step)
                zs = np.arange(WORLD_MIN_Z + 3.0, WORLD_MAX_Z - 3.0, step)
        min_h = cons.get("min_height", None)
        max_h = cons.get("max_height", None)
        min_sl = cons.get("min_slope", None)
        max_sl = cons.get("max_slope", None)
        cs_range = cons.get("coast_s_range", None)
        for iz, z in enumerate(zs):
            for ix, x in enumerate(xs):
                jx = float(x) + (_hash_scalar(ix, iz, seed + 1) - 0.5) * step * 0.9
                jz = float(z) + (_hash_scalar(ix, iz, seed + 2) - 0.5) * step * 0.9
                if jx < WORLD_MIN_X + 2.0 or jx > WORLD_MAX_X - 2.0 \
                        or jz < WORLD_MIN_Z + 2.0 or jz > WORLD_MAX_Z - 2.0:
                    continue
                if atype == "rect":
                    b = area["bounds"]
                    if not (float(b[0]) <= jx <= float(b[2]) and float(b[1]) <= jz <= float(b[3])):
                        continue
                elif atype == "ellipse":
                    cx, cz = area["center"]
                    if ((jx - float(cx)) / float(area["rx"])) ** 2 + ((jz - float(cz)) / float(area["rz"])) ** 2 > 1.0:
                        continue
                if _hash_scalar(ix, iz, seed + 3) > density:
                    continue
                gxi = min(max(int(round(jx - WORLD_MIN_X)), 0), GX - 1)
                gzi = min(max(int(round(jz - WORLD_MIN_Z)), 0), GZ - 1)
                if blocked[gzi, gxi]:
                    continue
                h = float(bilinear_height(Hq, np.float64(jx), np.float64(jz)))
                if min_h is not None and h < float(min_h):
                    continue
                if max_h is not None and h > float(max_h):
                    continue
                sl = float(slope[gzi, gxi])
                if min_sl is not None and sl < float(min_sl):
                    continue
                if max_sl is not None and sl > float(max_sl):
                    continue
                if cs_range is not None and coast_enabled:
                    cs = region_coast_s(jx, jz, coast_cfg)
                    if not (float(cs_range[0]) <= cs <= float(cs_range[1])):
                        continue
                pick = _hash_scalar(ix, iz, seed + 4)
                ps = _hash_scalar(ix, iz, seed + 5)
                aid, scale = _pick_weighted_asset(rule.get("assets", []), pick, ps)
                yaw = _hash_scalar(ix, iz, seed + 6) * math.tau
                records.append((aid, jx, h, jz, yaw, scale, iz * 131 + ix))
                counts[aid] += 1
    style = region_doc.get("style", {})
    tints = style.get("vegetation_tints", {})
    resolved, _ = resolve_region_veg_assets()
    veg_assets = []
    for rec in resolved:
        tt = tints.get(rec["name"], rec["tint"])
        out_rec = dict(rec)
        out_rec["tint"] = [float(tt[0]), float(tt[1]), float(tt[2])]
        out_rec["count"] = int(counts[rec["id"]])
        veg_assets.append(out_rec)
    return records, counts, veg_assets


# ---------------------------------------------------------------------------
# 区域 Surface / Mask / 导航 / 自检元数据 / 主流程
# ---------------------------------------------------------------------------
def build_region_surface_and_masks(world, layout, road_doc, road_meta):
    X, Z, Hq = world["X"], world["Z"], world["Hq"]
    weights = world["weights"]
    coast_s = world["coast_s"]
    GX, GZ = GLOBAL_GRID_X, GLOBAL_GRID_Z
    wcfg = layout["terrain"].get("weights", {})
    coast_cfg = layout["terrain"].get("coast", {})
    coast_enabled = bool(coast_cfg.get("enabled", True))
    water = np.zeros(X.shape, dtype=bool)
    wetland = np.zeros(X.shape, dtype=bool)
    for info in world["river_infos"]:
        rd, hw = info["rd"], info["hw"]
        water |= rd < hw
        wetland |= (rd >= hw) & (rd < hw + float(wcfg.get("wetland_river_band", 2.6)))
    for sd in world["lake_sds"]:
        water |= sd > 0.0
        wetland |= (sd <= 0.0) & (sd > -float(wcfg.get("wetland_lake_band", 4.0)))
    if coast_enabled:
        water |= (coast_s > 0.15) | (Hq < SEA_LEVEL - 0.02)
        wetland |= (coast_s > -float(wcfg.get("wetland_coast_band", 3.5))) & (coast_s <= 0.15) & (Hq < 1.1)
    wetland = wetland & ~water
    surf = np.zeros(X.shape, dtype=np.uint8)
    rock_w = weights[:, :, 2].astype(np.float64) / 255.0
    sand_w = weights[:, :, 3].astype(np.float64) / 255.0
    surf[rock_w > 0.45] = SURF_ROCK
    surf[sand_w > 0.30] = SURF_SAND
    surf[wetland & (sand_w <= 0.30)] = SURF_MUD
    for plaza in layout.get("plazas", []):
        cx, cz = plaza["center"]
        r = float(plaza["radius"])
        code = SURFACE_NAME_TO_CODE.get(plaza.get("surface", "stone_paved"), SURF_STONE_PAVED)
        pd = np.sqrt((X - float(cx)) ** 2 + (Z - float(cz)) ** 2)
        surf[pd <= r] = code

    def raster_disc(cx, cz, code, half):
        ix = int(round(cx - WORLD_MIN_X))
        iz = int(round(cz - WORLD_MIN_Z))
        r = int(math.ceil(half)) + 1
        for dz in range(-r, r + 1):
            gz = iz + dz
            if gz < 0 or gz >= GZ:
                continue
            wz = WORLD_MIN_Z + gz
            for dx in range(-r, r + 1):
                gx = ix + dx
                if gx < 0 or gx >= GX:
                    continue
                wx = WORLD_MIN_X + gx
                if (wx - cx) ** 2 + (wz - cz) ** 2 <= half * half:
                    surf[gz, gx] = code

    bridge_cells = np.zeros(X.shape, dtype=bool)
    for rec in road_doc["roads"]:
        rid = rec["id"]
        samples = road_meta[rid]["samples"]
        half_road = float(rec["width"]) * 0.5 + 0.35
        bridge = rec.get("bridge")
        for (x, z, s) in samples:
            surface = road_surface_at_region(rec, s)
            code = SURFACE_NAME_TO_CODE.get(surface, SURF_DIRT)
            raster_disc(x, z, code, half_road)
            if bridge is not None and surface in ("stone_bridge", "wood_bridge") \
                    and float(bridge["s0"]) - 0.3 <= s <= float(bridge["s1"]) + 0.3:
                ix = int(round(x - WORLD_MIN_X))
                iz = int(round(z - WORLD_MIN_Z))
                r = int(math.ceil(half_road)) + 1
                for dz in range(-r, r + 1):
                    gz = iz + dz
                    if gz < 0 or gz >= GZ:
                        continue
                    wz = WORLD_MIN_Z + gz
                    for dx in range(-r, r + 1):
                        gx = ix + dx
                        if gx < 0 or gx >= GX:
                            continue
                        wx = WORLD_MIN_X + gx
                        if (wx - x) ** 2 + (wz - z) ** 2 <= half_road * half_road:
                            bridge_cells[gz, gx] = True
    water = water & ~bridge_cells
    wetland = wetland & ~bridge_cells
    surf[water] = SURF_WATER
    land = ~water
    mask = np.zeros(X.shape, dtype=np.uint8)
    mask[land] = mask[land] | MASK_LAND
    mask[water] = mask[water] | MASK_WATER
    mask[wetland] = mask[wetland] | MASK_WETLAND
    nav_water = np.zeros(X.shape, dtype=bool)
    for info in world["river_infos"]:
        nav_water |= info["rd"] < info["hw"] + 0.35
    if coast_enabled:
        nav_water |= (coast_s > 0.0) | (Hq < SEA_LEVEL + 0.12)
    for sd in world["lake_sds"]:
        nav_water |= sd > 0.12
    nav_water = nav_water & ~bridge_cells
    return surf, mask, water, wetland, nav_water, bridge_cells


def build_region_navigation(world, layout, buildings, road_doc, road_meta, veg_records,
                            landmarks, sg_objs, nav_water):
    X, Z, Hq = world["X"], world["Z"], world["Hq"]
    GX, GZ = GLOBAL_GRID_X, GLOBAL_GRID_Z
    gz, gx = np.gradient(Hq, SPACING)
    slope = np.sqrt(gx * gx + gz * gz)
    max_slope = float(layout.get("navigation", {}).get("max_slope", 0.95))
    walk = slope <= max_slope
    walk = walk & ~nav_water
    nav_h = Hq.astype(np.float64).copy()
    for rec in road_doc["roads"]:
        bridge = rec.get("bridge")
        if bridge is None:
            continue
        samples = road_meta[rec["id"]]["samples"]
        width = float(rec["width"])
        s0, s1 = float(bridge["s0"]), float(bridge["s1"])
        deck_y = float(bridge["water_level_at_cross"]) + float(bridge["deck_above_water"])
        near = [(x, z, s) for (x, z, s) in samples if s0 - 4.0 <= s <= s1 + 4.0]
        if not near:
            continue
        best_d2 = np.full(X.shape, 1e18)
        best_s = np.zeros(X.shape)
        for (rx, rz, s) in near:
            d2 = (X - rx) ** 2 + (Z - rz) ** 2
            m = d2 < best_d2
            best_d2 = np.where(m, d2, best_d2)
            best_s = np.where(m, s, best_s)
        best_d = np.sqrt(best_d2)
        on_road = best_d <= width * 0.5 + 0.6
        bw = _bridge_weight_np(best_s, s0, s1)
        road_y = (Hq + 0.07) * (1.0 - bw) + deck_y * bw
        walk = np.where(on_road, True, walk)
        nav_h = np.where(on_road, road_y, nav_h)
    for b in buildings["buildings"]:
        bx, bz = b["position"][0], b["position"][2]
        bw, bd = b["size"]
        blk = {"center": [bx, bz], "half": [bw * 0.5 + 0.55, bd * 0.5 + 0.55],
               "yaw_deg": float(b.get("rotation_deg", 0.0))}
        walk = walk & ~_block_rotated_rect(X, Z, blk, 0.0)
        ix = int(round(bx - WORLD_MIN_X))
        iz = int(round(bz - WORLD_MIN_Z))
        if 0 <= ix < GX and 0 <= iz < GZ:
            walk[iz, ix] = False

    def block_rect(blk):
        nonlocal walk
        walk = walk & ~_block_rotated_rect(X, Z, blk, 0.1)
        cx, cz = blk["center"]
        ix = int(round(cx - WORLD_MIN_X))
        iz = int(round(cz - WORLD_MIN_Z))
        if 0 <= ix < GX and 0 <= iz < GZ:
            walk[iz, ix] = False

    for lm in landmarks:
        if lm.get("solid", False) and lm.get("nav_block"):
            block_rect(lm["nav_block"])
    for sg in sg_objs:
        for blk in sg.get("nav_blocks", []):
            block_rect(blk)
    veg_asset_by_id = {a[0]: a for a in VEG_ASSETS}
    for (aid, x, y, z, yaw, scale, _variant) in veg_records:
        asset = veg_asset_by_id.get(aid)
        if asset is None:
            continue
        col = asset[6]
        shape = col.get("shape", "none")
        if shape == "none":
            continue
        if shape == "capsule":
            r = max(0.45, float(col["radius"]) * scale * 1.5)
        else:
            r = max(0.45, max(col["size"][0], col["size"][2]) * 0.5 * scale * 1.3)
        ix = int(round(x - WORLD_MIN_X))
        iz = int(round(z - WORLD_MIN_Z))
        if 0 <= ix < GX and 0 <= iz < GZ:
            walk[iz, ix] = False
        rr = int(math.ceil(r)) + 1
        for dz in range(-rr, rr + 1):
            gz2 = iz + dz
            if gz2 < 0 or gz2 >= GZ:
                continue
            wz = WORLD_MIN_Z + gz2
            for dx in range(-rr, rr + 1):
                gx2 = ix + dx
                if gx2 < 0 or gx2 >= GX:
                    continue
                wx = WORLD_MIN_X + gx2
                if (wx - x) ** 2 + (wz - z) ** 2 <= r * r:
                    walk[gz2, gx2] = False
    return walk, nav_h


def build_region_selftest_meta(region_doc, layout, world, road_doc, road_meta,
                               surf, mask, lakes_list, sea_chunks):
    st = json.loads(json.dumps(region_doc.get("selftest", {})))
    GX, GZ = GLOBAL_GRID_X, GLOBAL_GRID_Z

    def cell_of(x, z):
        return int(round(z - WORLD_MIN_Z)), int(round(x - WORLD_MIN_X))

    samples = []
    for s in st.get("surface_samples", []):
        samples.append(dict(s))
    for rec in road_doc["roads"]:
        rid = rec["id"]
        rs = road_meta[rid]["samples"]
        default_surf = rec.get("surface", "dirt")
        default_code = SURFACE_NAME_TO_CODE.get(default_surf, SURF_DIRT)
        chosen = None
        for (x, z, s) in rs:
            if road_surface_at_region(rec, s) != default_surf:
                continue
            gz, gx = cell_of(x, z)
            if 0 <= gz < GZ and 0 <= gx < GX and (int(mask[gz, gx]) & MASK_WATER) == 0 \
                    and int(surf[gz, gx]) == default_code:
                chosen = (x, z)
                break
        if chosen is not None:
            samples.append({"name": rid + "_default", "x": round(chosen[0], 2), "z": round(chosen[1], 2),
                            "surface": default_code, "water": False})
        for seg in rec.get("surface_segments", []):
            if seg["surface"] == default_surf:
                continue
            smid = (float(seg["s0"]) + float(seg["s1"])) * 0.5
            smp = sample_at_s(rs, smid)
            code = SURFACE_NAME_TO_CODE.get(seg["surface"], SURF_DIRT)
            samples.append({"name": "%s_%s" % (rid, seg.get("id", seg["surface"])),
                            "x": round(smp[0], 2), "z": round(smp[1], 2),
                            "surface": code, "water": False})
    for lake in lakes_list:
        cx, cz = lake["center"]
        samples.append({"name": lake["id"], "x": float(cx), "z": float(cz),
                        "surface": SURF_WATER, "water": True, "water_kind": "lake"})
    for info in world["river_infos"]:
        rs, _ = sample_polyline(info["pts"], 0.5)
        smp = rs[len(rs) // 2]
        samples.append({"name": info["def"]["id"], "x": round(smp[0], 2), "z": round(smp[1], 2),
                        "surface": SURF_WATER, "water": True, "water_kind": "river"})
    sea_pt = st.get("sea_point")
    if sea_pt is None and sea_chunks:
        c0 = sea_chunks[0]
        cx = int(c0.split("_")[1])
        cz = int(c0.split("_")[2])
        sea_pt = [WORLD_MIN_X + (cx + 0.5) * CHUNK, WORLD_MIN_Z + (cz + 0.5) * CHUNK]
        st["sea_point"] = sea_pt
    if sea_pt is not None:
        samples.append({"name": "sea", "x": float(sea_pt[0]), "z": float(sea_pt[1]),
                        "surface": SURF_WATER, "water": True, "water_kind": "sea"})
    st["resolved_samples"] = samples
    # 渲染期望（运行时 selftest 使用）
    stone_chunks = set()
    bridge_chunks = set()
    total_nodes = 0
    for rec in road_doc["roads"]:
        rid = rec["id"]
        rs = road_meta[rid]["samples"]
        total_nodes += len(rec.get("nodes", []))
        bridge = rec.get("bridge")
        for (x, z, s) in rs:
            surf_name = road_surface_at_region(rec, s)
            c = chunk_of(x, z)
            if c is None:
                continue
            if surf_name == "stone_paved":
                stone_chunks.add(c)
            if bridge is not None and float(bridge["s0"]) - 0.3 <= s <= float(bridge["s1"]) + 0.3:
                bridge_chunks.add(c)
    st["render_expect"] = {
        "lake_meshes": 1 if lakes_list else 0,
        "sea_meshes": 1 if sea_chunks else 0,
        "stone_road_chunks": len(stone_chunks),
        "bridge_chunks": len(bridge_chunks),
        "nodes": total_nodes,
    }
    for rec in road_doc["roads"]:
        if rec.get("bridge") is not None:
            st["bridge_check"] = {"road_id": rec["id"]}
            break
    return st


def build_region_main(args):
    global OUT
    region_id = args.get("region") if isinstance(args.get("region"), str) else None
    if isinstance(args.get("design"), str):
        design_dir = _resolve_input_path(args["design"])
    elif region_id:
        design_dir = os.path.join(region_dir(region_id), "design")
    else:
        raise SystemExit("region build requires --region=<id> or --design=<dir>")
    if isinstance(args.get("out"), str):
        out_dir = os.path.abspath(args["out"])
    elif region_id:
        out_dir = region_dir(region_id)
    else:
        out_dir = os.path.dirname(os.path.normpath(design_dir))
    if not os.path.exists(os.path.join(design_dir, "region.json")):
        raise SystemExit("region design not found: " + design_dir)
    region_doc, layout = load_region_design(design_dir)
    chunk_override = int(args["chunk-size"]) if isinstance(args.get("chunk-size"), str) else None
    configure_region(region_doc, chunk_size=chunk_override)
    OUT = os.path.abspath(out_dir)
    force = bool(args.get("force", False))
    print("[ppworld] region %s (%s) v%d Chunk %dm -> %d 块（%d×%d），输出 %s" % (
        region_doc.get("name", region_id or ""), region_doc.get("id", "?"), VERSION,
        CHUNK, NCH_X * NCH_Z, NCH_X, NCH_Z, OUT))
    w = Writer(force=force)
    world = build_region_world(region_doc, layout, chunk_size=chunk_override)
    X, Z, H, Hq = world["X"], world["Z"], world["H"], world["Hq"]
    h_src_min = float(H.min())
    h_src_max = float(H.max())
    q_all = world["q_all"]
    q_err = float(np.abs(Hq - H).max())
    print("[ppworld] 源高度范围 %.3f .. %.3f m，量化误差最大 %.6f m" % (h_src_min, h_src_max, q_err))
    weights = world["weights"]

    roads_doc, road_meta = build_region_roads(world, layout)
    print("[ppworld] 道路 %d 条：%s" % (
        len(roads_doc["roads"]),
        ", ".join("%s(%.1fm%s)" % (r["id"], r["length_m"], ",桥" if r.get("bridge") else "") for r in roads_doc["roads"])))
    buildings = build_region_buildings(Hq, layout)
    print("[ppworld] 建筑 %d 栋" % len(buildings["buildings"]))
    landmarks_doc, landmark_records = build_region_landmarks(world, layout, buildings, roads_doc, road_meta)
    print("[ppworld] 地标 %d 个" % len(landmark_records))
    sg_doc, sg_records = build_region_special_geometry(world, layout, roads_doc, road_meta)
    print("[ppworld] Special Geometry %d 个：%s" % (
        len(sg_records), ", ".join("%s(%s)" % (o["id"], o["type"]) for o in sg_records)))
    records, veg_counts, veg_assets = build_region_vegetation(
        world, layout, region_doc, buildings, landmark_records, sg_records, roads_doc, road_meta)
    print("[ppworld] 植被实例 %d" % len(records))
    surf_grid, mask_grid, water_grid, wetland_grid, nav_water, bridge_cells = \
        build_region_surface_and_masks(world, layout, roads_doc, road_meta)
    print("[ppworld] 水域格 %d / 湿地格 %d / 桥面格 %d" % (
        int(water_grid.sum()), int(wetland_grid.sum()), int(bridge_cells.sum())))

    chunk_files = {}
    for cz in range(NCH_Z):
        for cx in range(NCH_X):
            cid = "c_%d_%d" % (cx, cz)
            r0 = cz * CELLS
            c0 = cx * CELLS
            hq = q_all[r0:r0 + GRID, c0:c0 + GRID]
            wgt = weights[r0:r0 + GRID, c0:c0 + GRID, :]
            srf = surf_grid[r0:r0 + GRID, c0:c0 + GRID]
            msk = mask_grid[r0:r0 + GRID, c0:c0 + GRID]
            h_rel = "terrain/height/%s.hgt" % cid
            w_rel = "terrain/material_weights/%s.wgt" % cid
            s_rel = "terrain/surface_type/%s.srf" % cid
            m_rel = "geography/surface_masks/%s.msk" % cid
            hh, _ = w.write(h_rel, pack_height_tile(cx, cz, hq))
            wh, _ = w.write(w_rel, pack_weight_tile(cx, cz, wgt))
            sh, _ = w.write(s_rel, pack_surface_tile(cx, cz, srf))
            mh, _ = w.write(m_rel, pack_mask_tile(cx, cz, msk))
            chunk_files[(cx, cz)] = {
                "id": cid, "cx": cx, "cz": cz,
                "height": h_rel, "weights": w_rel, "surface": s_rel, "mask": m_rel,
                "height_hash": hh, "weights_hash": wh, "surface_hash": sh, "mask_hash": mh,
                "height_min": round(float(Hq[r0:r0 + GRID, c0:c0 + GRID].min()), 4),
                "height_max": round(float(Hq[r0:r0 + GRID, c0:c0 + GRID].max()), 4),
                "water_cells": int((msk & MASK_WATER).astype(bool).sum()),
                "wetland_cells": int((msk & MASK_WETLAND).astype(bool).sum()),
            }
    fb_bytes = pack_coarse_fallback(H)
    fb_hash, _ = w.write("build/terrain/fallback_coarse.hgt", fb_bytes)

    per_chunk = {}
    for rec in records:
        c = chunk_of(rec[1], rec[3])
        if c is None:
            continue
        per_chunk.setdefault(c, []).append(rec)
    w.write_json("objects/vegetation/vegetation.json", {
        "format_version": VERSION,
        "record_format": "asset_id:u16 variant:u16 x:f32 y:f32 z:f32 yaw:f32 scale:f32 reserved:f32",
        "record_bytes": 24,
        "collision_note": "tree=capsule(radius,height) rock=box(size) 运行时生成简化碰撞并排除导航",
        "assets": veg_assets,
    })
    for (cx, cz), meta in chunk_files.items():
        recs = per_chunk.get((cx, cz), [])
        vrel = "objects/vegetation/%s.veg" % meta["id"]
        vh, _ = w.write(vrel, pack_vegetation_tile(cx, cz, recs))
        meta["vegetation"] = vrel
        meta["vegetation_hash"] = vh
        meta["vegetation_count"] = len(recs)

    bld_hash, _ = w.write_json("settlements/buildings.json", buildings)
    roads_hash, _ = w.write_json("infrastructure/roads/roads.json", roads_doc)
    lm_hash, _ = w.write_json("objects/landmarks/landmarks.json", landmarks_doc)
    sg_hash, _ = w.write_json("terrain/special_geometry/special_geometry.json", sg_doc)

    # 河流
    rivers_list = []
    for info in world["river_infos"]:
        rv = info["def"]
        pts = info["pts"]
        rs, rlen = sample_polyline(pts, 0.5)
        rchunks = sorted({chunk_of(x, z) for (x, z, _) in rs if chunk_of(x, z)})
        wl = dict(rv["water_level"])
        wl["note"] = "level(t)=base+gain*(1-t)^power, t 为从源头(0)到出口(1)的弧长比例"
        rivers_list.append({
            "id": rv["id"], "name": rv.get("name", rv["id"]),
            "half_width": dict(rv["half_width"]), "water_level": wl,
            "points_local": [[float(x), float(z)] for x, z in pts],
            "points_geo": [[round(v, 7) for v in local_to_lonlat(x, z)] for x, z in pts],
            "length_m": round(rlen, 3),
            "chunks": ["c_%d_%d" % c for c in rchunks],
        })
    rivers_hash, _ = w.write_json("geography/rivers/rivers.json",
                                  {"format_version": VERSION, "rivers": rivers_list})

    # 湖泊 / 海洋
    lakes_list = []
    for li, lake in enumerate(world["lakes"]):
        lake_mask = world["lake_sds"][li] > 0.0
        lchunks = []
        for cz in range(NCH_Z):
            for cx in range(NCH_X):
                r0, c0 = cz * CELLS, cx * CELLS
                if bool(lake_mask[r0:r0 + GRID, c0:c0 + GRID].any()):
                    lchunks.append("c_%d_%d" % (cx, cz))
        rec = dict(lake)
        rec["chunks"] = lchunks
        lakes_list.append(rec)
    coast_cfg = layout["terrain"].get("coast", {})
    coast_enabled = bool(coast_cfg.get("enabled", True))
    sea_chunks = []
    if coast_enabled:
        for cz in range(NCH_Z):
            for cx in range(NCH_X):
                r0, c0 = cz * CELLS, cx * CELLS
                if bool((world["coast_s"][r0:r0 + GRID, c0:c0 + GRID] > 0.15).any()):
                    sea_chunks.append("c_%d_%d" % (cx, cz))
    ocean_doc = {
        "id": "ocean_south",
        "name": "南侧海洋",
        "sea_level": SEA_LEVEL,
        "coast_formula": "coast_z(x) = %.2f + %.2f*sin(%.4f*x+%.3f) + %.2f*sin(%.4f*x+%.3f)；z > coast_z(x) 为海洋" % (
            float(coast_cfg.get("base_z", 150.0)), float(coast_cfg.get("amp1", 0.0)),
            float(coast_cfg.get("freq1", 0.03)), float(coast_cfg.get("phase1", 0.0)),
            float(coast_cfg.get("amp2", 0.0)), float(coast_cfg.get("freq2", 0.07)),
            float(coast_cfg.get("phase2", 0.0))),
        "chunks": sea_chunks,
        "note": "运行时按海平面生成 Chunk 水面层，水域格排除导航；海岸低地为湿地",
    }
    lakes_doc = {"format_version": VERSION, "sea_level": SEA_LEVEL,
                 "lakes": lakes_list, "ocean": ocean_doc}
    lakes_hash, _ = w.write_json("geography/lakes/lakes.json", lakes_doc)

    walk_global, nav_h_global = build_region_navigation(
        world, layout, buildings, roads_doc, road_meta, records, landmark_records, sg_records, nav_water)
    nav_meta = {}
    for cz in range(NCH_Z):
        for cx in range(NCH_X):
            r0, c0 = cz * CELLS, cx * CELLS
            wgt = walk_global[r0:r0 + GRID, c0:c0 + GRID].astype(np.uint8)
            nh = nav_h_global[r0:r0 + GRID, c0:c0 + GRID].astype(np.float32)
            cid = "c_%d_%d" % (cx, cz)
            nrel = "build/navigation/%s.nav" % cid
            nhash, _ = w.write(nrel, pack_nav_tile(cx, cz, wgt, nh))
            nav_meta[(cx, cz)] = {"path": nrel, "hash": nhash, "walkable": int(wgt.sum())}
    print("[ppworld] 导航源：可行走采样 %d / %d (%.1f%%)" % (
        int(walk_global.sum()), walk_global.size, 100.0 * float(walk_global.sum()) / float(walk_global.size)))

    lm_by_chunk = {}
    for rec in landmark_records:
        for cid in rec.get("chunks", []):
            lm_by_chunk.setdefault(cid, []).append(rec["id"])
    sg_by_chunk = {}
    for rec in sg_records:
        for cid in rec.get("chunks", []):
            sg_by_chunk.setdefault(cid, []).append(rec["id"])
    lake_by_chunk = {}
    for lake in lakes_list:
        for cid in lake["chunks"]:
            lake_by_chunk.setdefault(cid, []).append(lake["id"])
    road_by_chunk = {}
    for rec in roads_doc["roads"]:
        for cid in rec["chunks"]:
            road_by_chunk.setdefault(cid, []).append(rec["id"])
    river_by_chunk = {}
    for rv in rivers_list:
        for cid in rv["chunks"]:
            river_by_chunk.setdefault(cid, []).append(rv["id"])

    chunks_index = []
    for cz in range(NCH_Z):
        for cx in range(NCH_X):
            meta = chunk_files[(cx, cz)]
            cid = meta["id"]
            chunks_index.append({
                "id": cid, "cx": cx, "cz": cz,
                "origin": [WORLD_MIN_X + cx * CHUNK, WORLD_MIN_Z + cz * CHUNK],
                "size": CHUNK,
                "lods": [1, 2, 4],
                "files": {
                    "height": meta["height"], "weights": meta["weights"],
                    "surface": meta["surface"], "mask": meta["mask"],
                    "vegetation": meta["vegetation"], "navigation": nav_meta[(cx, cz)]["path"],
                },
                "hashes": {
                    "height": meta["height_hash"], "weights": meta["weights_hash"],
                    "surface": meta["surface_hash"], "mask": meta["mask_hash"],
                    "vegetation": meta["vegetation_hash"], "navigation": nav_meta[(cx, cz)]["hash"],
                },
                "height_min": meta["height_min"], "height_max": meta["height_max"],
                "vegetation_count": meta["vegetation_count"],
                "nav_walkable": nav_meta[(cx, cz)]["walkable"],
                "water_cells": meta["water_cells"], "wetland_cells": meta["wetland_cells"],
                "collision": {
                    "terrain": "heightmap", "buildings": "box", "vegetation": "capsule/box",
                    "landmarks": "box", "special_geometry": "box", "water": "query",
                },
                "objects": {
                    "roads": road_by_chunk.get(cid, []),
                    "rivers": river_by_chunk.get(cid, []),
                    "lakes": lake_by_chunk.get(cid, []),
                    "landmarks": lm_by_chunk.get(cid, []),
                    "special_geometry": sg_by_chunk.get(cid, []),
                },
            })

    selftest_meta = build_region_selftest_meta(
        region_doc, layout, world, roads_doc, road_meta, surf_grid, mask_grid, lakes_list, sea_chunks)
    region_meta = {
        "id": region_doc["id"], "name": region_doc["name"],
        "title": region_doc.get("title", region_doc["name"]),
        "default_zone": region_doc.get("default_zone", region_doc["name"]),
        "spawn": region_doc.get("spawn", {"x": 0.0, "z": 0.0}),
        "zones": region_doc.get("zones", []),
        "poi": region_doc.get("poi", []),
        "style": region_doc.get("style", {}),
        "selftest": selftest_meta,
        "design": {"region": "design/region.json", "layout": "design/layout.json"},
    }
    fb_grid_x = (GLOBAL_GRID_X - 1) // 4 + 1
    fb_grid_z = (GLOBAL_GRID_Z - 1) // 4 + 1
    index = {
        "format_version": VERSION,
        "generator": {"tool": "tools/ppworld_build.py", "version": "2.2-world"},
        "region": region_meta,
        "world": {
            "chunk_size": CHUNK, "chunk_cells": CELLS, "grid": GRID,
            "sample_spacing": SPACING, "chunks_x": NCH_X, "chunks_z": NCH_Z,
            "world_min": [WORLD_MIN_X, WORLD_MIN_Z],
            "world_max": [WORLD_MAX_X, WORLD_MAX_Z],
            "sea_level": SEA_LEVEL,
            "height_encoding": {"bits": 16, "offset": H_MIN, "scale": H_SCALE,
                                "source_min": round(h_src_min, 4), "source_max": round(h_src_max, 4)},
        },
        "fallback_coarse": {"path": "build/terrain/fallback_coarse.hgt", "hash": fb_hash,
                            "stride": 4, "grid": fb_grid_x, "grid_z": fb_grid_z},
        "vectors": {
            "roads": {"path": "infrastructure/roads/roads.json", "hash": roads_hash},
            "rivers": {"path": "geography/rivers/rivers.json", "hash": rivers_hash},
            "lakes": {"path": "geography/lakes/lakes.json", "hash": lakes_hash},
            "buildings": {"path": "settlements/buildings.json", "hash": bld_hash},
            "landmarks": {"path": "objects/landmarks/landmarks.json", "hash": lm_hash},
            "special_geometry": {"path": "terrain/special_geometry/special_geometry.json", "hash": sg_hash},
            "vegetation": {"path": "objects/vegetation/vegetation.json"},
        },
        "counts": {
            "chunks": NCH_X * NCH_Z,
            "roads": len(roads_doc["roads"]),
            "rivers": len(rivers_list),
            "buildings": len(buildings["buildings"]),
            "landmarks": len(landmark_records),
            "special_geometry": len(sg_records),
            "lakes": len(lakes_list),
            "vegetation_total": len(records),
            "vegetation_by_asset": {a["name"]: a["count"] for a in veg_assets},
            "water_cells": int(water_grid.sum()),
            "wetland_cells": int(wetland_grid.sum()),
        },
        "chunks": chunks_index,
    }
    w.write_json("build/index.json", index)

    coord_doc = {
        "format_version": VERSION,
        "name": "PPWorld Coordinate System (%s Region)" % region_doc["name"],
        "region_id": region_doc["id"],
        "planet": {
            "radius_km": PLANET_R_KM,
            "circumference_km": round(2.0 * math.pi * PLANET_R_KM, 3),
            "deg_meters": round(DEG_M, 4),
        },
        "geographic": {"lon_range": [-180.0, 180.0], "lat_range": [-90.0, 90.0], "elevation_unit": "m"},
        "global_projection": {
            "name": "Equirectangular (Plate Carree)",
            "blueprint_px_per_degree": BLUEPRINT_PX_PER_DEG,
            "blueprint_canvas_px": [7200, 3600],
            "blueprint_formula": "x=(lon+180)*20; y=(90-lat)*20",
            "meters_per_degree": round(DEG_M, 4),
            "meters_formula": "gx=(lon+180)*deg_m; gz=(90-lat)*deg_m",
        },
        "local_projection": {
            "name": "Local tangent-plane equirectangular",
            "origin": {"lon": ORIGIN_LON, "lat": ORIGIN_LAT},
            "meters_per_degree_lon": round(M_LON, 4),
            "meters_per_degree_lat": round(M_LAT, 4),
            "axes": "+X east, +Z south, +Y up (meters)",
            "formula": "x=(lon-origin_lon)*m_lon; z=(origin_lat-lat)*m_lat; y=elev",
            "inverse_formula": "lon=origin_lon+x/m_lon; lat=origin_lat-z/m_lat",
            "local_bounds": [WORLD_MIN_X, WORLD_MIN_Z, WORLD_MAX_X, WORLD_MAX_Z],
            "note": "区域本地切平面坐标（米），锚定关都枢纽附近(86E,31N)；正式投影需按全球覆盖评估后冻结。",
        },
        "runtime": {
            "coordinate_type": "Godot Vector3 float32", "units": "meters",
            "chunk_size": CHUNK, "chunk_cells": CELLS, "sample_spacing": SPACING,
            "height_quantization": {"bits": 16, "offset": H_MIN, "scale": H_SCALE},
        },
    }
    w.write_json("coordinate_system.json", coord_doc)

    manifest = {
        "format": "PPWorld",
        "format_version": VERSION,
        "name": "宝可梦星球 PPWorld 区域数据（%s）" % region_doc["name"],
        "region": {
            "id": region_doc["id"], "name": region_doc["name"],
            "title": region_doc.get("title", region_doc["name"]),
            "design": {"region": "design/region.json", "layout": "design/layout.json"},
            "spawn": region_doc.get("spawn", {}),
            "zones": len(region_doc.get("zones", [])),
        },
        "coordinate_system": "coordinate_system.json",
        "build_index": "build/index.json",
        "layers": {
            "terrain_height": {"path": "terrain/height/", "format": "PPHT binary 16-bit quantized height tiles", "chunks": NCH_X * NCH_Z},
            "terrain_material_weights": {"path": "terrain/material_weights/", "format": "PPWT RGBA8 weights (grass,dirt,rock,sand)", "chunks": NCH_X * NCH_Z},
            "terrain_surface_type": {"path": "terrain/surface_type/", "format": "PPST u8 surface type tiles (natural,dirt,rock,sand,stone_paved,stone_bridge,wood_bridge,mud,tunnel,water)", "chunks": NCH_X * NCH_Z},
            "geography_surface_masks": {"path": "geography/surface_masks/", "format": "PPGM u8 bitmask (bit0 land, bit1 water, bit2 wetland)", "chunks": NCH_X * NCH_Z},
            "geography_rivers": {"path": "geography/rivers/rivers.json", "format": "vector polyline + width/level profiles"},
            "geography_lakes": {"path": "geography/lakes/lakes.json", "format": "lake polygons + water levels + south ocean/sea level"},
            "infrastructure_roads": {"path": "infrastructure/roads/roads.json", "format": "vector polyline + surface segments + bridge/tunnel + nodes + decoration rules"},
            "terrain_special_geometry": {"path": "terrain/special_geometry/special_geometry.json", "format": "special geometry objects (wood_arch/stone_arch/cave_entrance/waterfall) with AABB/chunks/collision/nav_blocks"},
            "settlements": {"path": "settlements/buildings.json", "format": "building instance records"},
            "objects_landmarks": {"path": "objects/landmarks/landmarks.json", "format": "landmarks (signpost/lamp/fence/crate/flower_bed) with stable unique IDs + interactive states"},
            "objects_vegetation": {"path": "objects/vegetation/vegetation.json", "format": "binary instance transforms + asset table + simplified collision specs"},
            "build_navigation": {"path": "build/navigation/", "format": "PPNV binary walkable grid + nav heights (bridge-aware, obstacle-excluded)", "chunks": NCH_X * NCH_Z},
            "build": {"path": "build/", "format": "index + fallback coarse height + validation report"},
        },
        "notes": [
            "区域设计源位于 design/region.json 与 design/layout.json；构建器读取设计生成全部 V2 图层。",
            "地形高度/地表/掩码/矢量/放置属于数据层；材质/模型/光照/画质属于表现层（style 仅影响运行时表现）。",
            "道路与河流为完整连续矢量源，运行时按 Chunk 裁切渲染片段；桥梁桥面由运行时按桥面高度抬升。",
            "行政/地区边界不参与 Chunk 或源数据切分。",
        ],
    }
    w.write_json("manifest.json", manifest)
    print("[ppworld] 写出文件：变更 %d，跳过 %d（内容未变）" % (w.changed, w.skipped))
    print("[ppworld] 植被总数 %d：%s" % (len(records), {a["name"]: a["count"] for a in veg_assets}))
    return 0




if __name__ == "__main__":
    main()
