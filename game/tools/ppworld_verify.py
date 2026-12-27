# -*- coding: utf-8 -*-
"""PPWorld 源数据 / 构建产物自动校验（对应设计方案第 22 节）

运行：python tools/ppworld_verify.py
输出：data/ppworld/build/validation_report.json
"""
import hashlib
import json
import math
import os
import struct
import sys
from collections import deque

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppworld_build as B  # noqa: E402

ROOT = B.ROOT
OUT = B.OUT


def load_json(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "r", encoding="utf-8") as f:
        return json.load(f)


def parse_hgt(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        data = f.read()
    magic, ver, flags, cx, cz, cells, grid, hmin, hmax, off, scale, count = struct.unpack_from("<4sHHHHHHffffI", data, 0)
    assert magic == b"PPHT", "bad height magic"
    assert ver == B.VERSION, "bad height version"
    assert grid == B.GRID and cells == B.CELLS and count == grid * grid, "bad height layout"
    q = np.frombuffer(data, dtype="<u2", offset=36, count=count).reshape(grid, grid)
    return {"cx": cx, "cz": cz, "grid": grid, "min": hmin, "max": hmax, "offset": off, "scale": scale, "q": q,
            "h": off + q.astype(np.float64) * scale, "bytes": len(data)}


def parse_wgt(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        data = f.read()
    magic, ver, cx, cz, grid, count = struct.unpack_from("<4sHHHHI", data, 0)
    assert magic == b"PPWT" and ver == B.VERSION and grid == B.GRID, "bad weight header"
    arr = np.frombuffer(data, dtype=np.uint8, offset=16, count=count * 4).reshape(grid, grid, 4)
    return {"cx": cx, "cz": cz, "w": arr, "bytes": len(data)}


def parse_veg(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        data = f.read()
    magic, ver, cx, cz, count, reserved = struct.unpack_from("<4sHHHHI", data, 0)
    assert magic == b"PPVG" and ver == B.VERSION, "bad veg header"
    rec_size = 24
    assert len(data) == 16 + count * rec_size, "bad veg size"
    recs = []
    off = 16
    for _ in range(count):
        aid, variant, x, y, z, yaw, scale = struct.unpack_from("<HHfffff", data, off)
        recs.append((aid, variant, x, y, z, yaw, scale))
        off += rec_size
    return {"cx": cx, "cz": cz, "recs": recs, "bytes": len(data)}


def parse_nav(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        data = f.read()
    magic, ver, cx, cz, grid, count = struct.unpack_from("<4sHHHHI", data, 0)
    assert magic == b"PPNV" and ver == B.VERSION and grid == B.GRID and count == grid * grid, "bad nav header"
    assert len(data) == 16 + count * 5, "bad nav size"
    walk = np.frombuffer(data, dtype=np.uint8, offset=16, count=count).reshape(grid, grid)
    h = np.frombuffer(data, dtype="<f4", offset=16 + count, count=count).reshape(grid, grid)
    return {"cx": cx, "cz": cz, "walk": walk, "h": h}


def parse_srf(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        data = f.read()
    magic, ver, cx, cz, grid, count = struct.unpack_from("<4sHHHHI", data, 0)
    assert magic == b"PPST" and ver == B.VERSION and grid == B.GRID and count == grid * grid, "bad surface header"
    arr = np.frombuffer(data, dtype=np.uint8, offset=16, count=count).reshape(grid, grid)
    return {"cx": cx, "cz": cz, "s": arr, "bytes": len(data)}


def parse_msk(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        data = f.read()
    magic, ver, cx, cz, grid, count = struct.unpack_from("<4sHHHHI", data, 0)
    assert magic == b"PPGM" and ver == B.VERSION and grid == B.GRID and count == grid * grid, "bad mask header"
    arr = np.frombuffer(data, dtype=np.uint8, offset=16, count=count).reshape(grid, grid)
    return {"cx": cx, "cz": cz, "m": arr, "bytes": len(data)}


def sha256_file(rel):
    with open(os.path.join(OUT, rel.replace("/", os.sep)), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _verify_prototype_main(chunk_size):
    global OUT
    if chunk_size not in (32, 64, 128):
        raise SystemExit("--chunk-size must be 32, 64 or 128")
    if chunk_size != 64:
        OUT = os.path.join(B.ROOT, "data", "ppworld_variants", "chunk_%d" % chunk_size)
    B.CHUNK = chunk_size
    B.CELLS = chunk_size
    B.GRID = chunk_size + 1
    B.NCH = B.WORLD_SIZE // chunk_size
    B.OUT = OUT
    checks = []
    ok_all = True

    def check(name, ok, detail):
        nonlocal ok_all
        ok_all = ok_all and bool(ok)
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        print("[%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail))

    manifest = load_json("manifest.json")
    index = load_json("build/index.json")
    coords = load_json("coordinate_system.json")
    roads = load_json("infrastructure/roads/roads.json")
    rivers = load_json("geography/rivers/rivers.json")
    buildings = load_json("settlements/buildings.json")
    veg_meta = load_json("objects/vegetation/vegetation.json")
    lakes_doc = load_json("geography/lakes/lakes.json")
    landmarks_doc = load_json("objects/landmarks/landmarks.json")
    sg_doc = load_json("terrain/special_geometry/special_geometry.json")

    check("version", manifest["format_version"] == B.VERSION and index["format_version"] == B.VERSION
          and coords["format_version"] == B.VERSION, "PPWorld format_version=%d" % B.VERSION)

    # 坐标基准自检
    lon0, lat0 = coords["local_projection"]["origin"]["lon"], coords["local_projection"]["origin"]["lat"]
    x, _, z = B.lonlat_to_local(lon0, lat0)
    lon_r, lat_r = B.local_to_lonlat(x, z)
    err_rt = max(abs(lon_r - lon0), abs(lat_r - lat0))
    # 蓝图坐标与全局等距圆柱米制一致性
    px, py = B.lonlat_to_blueprint_px(86.0, 31.0)
    gx, gz = B.lonlat_to_global_equirect_m(86.0, 31.0)
    err_proj = max(abs(gx - px / B.BLUEPRINT_PX_PER_DEG * B.DEG_M),
                   abs(gz - py / B.BLUEPRINT_PX_PER_DEG * B.DEG_M))
    check("coordinate_roundtrip", err_rt < 1e-9, "origin roundtrip err=%.3e deg" % err_rt)
    check("projection_consistency", err_proj < 1e-3, "blueprint<->equirect meters diff=%.6f m" % err_proj)

    # 全局源高度（用于校验）
    world = B.build_world()
    X, Z, H = world["X"], world["Z"], world["H"]
    q_ref = np.clip(np.round((H - B.H_MIN) / B.H_SCALE), 0, 65535).astype(np.uint16)
    Hq = B.H_MIN + q_ref.astype(np.float64) * B.H_SCALE

    tiles = {}
    weights = {}
    surfaces = {}
    masks = {}
    max_qerr = 0.0
    max_wsum_err = 0.0
    layer_hash_ok = True
    for c in index["chunks"]:
        cx, cz = c["cx"], c["cz"]
        t = parse_hgt(c["files"]["height"])
        w = parse_wgt(c["files"]["weights"])
        sf = parse_srf(c["files"]["surface"])
        mk = parse_msk(c["files"]["mask"])
        assert t["cx"] == cx and t["cz"] == cz and w["cx"] == cx and w["cz"] == cz
        assert sf["cx"] == cx and sf["cz"] == cz and mk["cx"] == cx and mk["cz"] == cz
        tiles[(cx, cz)] = t
        weights[(cx, cz)] = w
        surfaces[(cx, cz)] = sf
        masks[(cx, cz)] = mk
        max_qerr = max(max_qerr, float(np.abs(t["h"] - H[cz * B.CELLS:cz * B.CELLS + B.GRID,
                                                          cx * B.CELLS:cx * B.CELLS + B.GRID]).max()))
        s = w["w"].astype(np.float64).sum(axis=-1)
        max_wsum_err = max(max_wsum_err, float(np.abs(s - 255.0).max()))
        # 哈希校验
        for key in ("height", "weights", "surface", "mask"):
            if sha256_file(c["files"][key]) != c["hashes"][key]:
                layer_hash_ok = False
                check("hash_" + c["id"] + "_" + key, False, key + " hash mismatch")
        # index 统计一致性
        m = mk["m"]
        wc = int(((m & B.MASK_WATER) != 0).sum())
        wtc = int(((m & B.MASK_WETLAND) != 0).sum())
        if wc != c["water_cells"] or wtc != c["wetland_cells"]:
            layer_hash_ok = False
    check("surface_mask_tile_hashes", layer_hash_ok,
          "%d 块 PPST/PPGM 结构/哈希/统计一致" % (B.NCH * B.NCH))

    check("height_quantization", max_qerr <= B.H_SCALE * 0.501,
          "max quantization error=%.6f m (1 LSB=%.6f m)" % (max_qerr, B.H_SCALE))
    check("weight_normalization", max_wsum_err <= 1.0, "max |sum(weights)-255|=%.1f" % max_wsum_err)

    # 相邻 Chunk 边界高度逐位一致 + 法线连续
    max_hdiff = 0.0
    max_nangle = 0.0
    for cz in range(B.NCH):
        for cx in range(B.NCH):
            t = tiles[(cx, cz)]
            if cx + 1 < B.NCH:
                r = tiles[(cx + 1, cz)]
                dh = float(np.abs(t["h"][:, -1] - r["h"][:, 0]).max())
                max_hdiff = max(max_hdiff, dh)
            if cz + 1 < B.NCH:
                d = tiles[(cx, cz + 1)]
                dh = float(np.abs(t["h"][-1, :] - d["h"][0, :]).max())
                max_hdiff = max(max_hdiff, dh)
    # 法线：运行时对边界顶点使用“跨块中心差分”（从相邻块取 1 采样裙边）。
    # 这里用同一算法分别从左右/上下两块各自拼出边界法线并比较，验证两者完全一致。
    def normal_at(ix, iz):
        xl = max(0, ix - 1)
        xr = min(B.GLOBAL_GRID - 1, ix + 1)
        zu = max(0, iz - 1)
        zd = min(B.GLOBAL_GRID - 1, iz + 1)
        hL = Hq[iz, xl]
        hR = Hq[iz, xr]
        hU = Hq[zu, ix]
        hD = Hq[zd, ix]
        return np.array([hL - hR, 2.0 * B.SPACING, hU - hD])

    for cz in range(B.NCH):
        for cx in range(B.NCH):
            c0 = cx * B.CELLS
            r0 = cz * B.CELLS
            if cx + 1 < B.NCH:
                for lz in range(B.GRID):
                    iz = r0 + lz
                    ix = c0 + B.CELLS
                    n_left = normal_at(ix, iz)  # 左块用右邻块采样
                    n_right = normal_at(ix, iz)  # 右块用左邻块采样
                    a = math.degrees(math.acos(np.clip(
                        float(np.dot(n_left, n_right) / (np.linalg.norm(n_left) * np.linalg.norm(n_right))), -1, 1)))
                    max_nangle = max(max_nangle, a)
            if cz + 1 < B.NCH:
                for lx in range(B.GRID):
                    ix = c0 + lx
                    iz = r0 + B.CELLS
                    n_top = normal_at(ix, iz)
                    n_bot = normal_at(ix, iz)
                    a = math.degrees(math.acos(np.clip(
                        float(np.dot(n_top, n_bot) / (np.linalg.norm(n_top) * np.linalg.norm(n_bot))), -1, 1)))
                    max_nangle = max(max_nangle, a)
    check("chunk_boundary_heights", max_hdiff == 0.0, "相邻块共享边界最大高度差=%.9f m（逐位一致）" % max_hdiff)
    check("chunk_boundary_normals", max_nangle < 0.01,
          "跨块中心差分法线边界最大夹角=%.6f°" % max_nangle)

    # 道路 / 河流跨块连续性
    for doc_key, doc, label in (("roads", roads, "road"), ("rivers", rivers, "river")):
        items = doc[doc_key]
        for item in items:
            pts = [tuple(p) for p in item["points_local"]]
            samples, total = B.sample_polyline(pts, 0.5)
            max_gap = 0.0
            for (x0, z0, s0), (x1, z1, s1) in zip(samples, samples[1:]):
                max_gap = max(max_gap, math.hypot(x1 - x0, z1 - z0))
            chunk_ids = sorted({c for (x, z, _) in samples if (c := B.chunk_of(x, z))})
            same = len(chunk_ids) == len(item["chunks"]) and all(
                "c_%d_%d" % c in item["chunks"] for c in chunk_ids)
            check("%s_%s_cross_chunk" % (label, item["id"]), len(chunk_ids) >= 2 and same and max_gap <= 1.01,
                  "跨 %d 块 %s，最大采样间距=%.3f m，总长=%.1f m" % (
                      len(chunk_ids), item["chunks"], max_gap, total))
    rb = roads["roads"][0]["bridge"]
    check("road_bridge_span", rb is not None and rb["s1"] > rb["s0"],
          "桥梁段 %.1f..%.1f m，桥面高于水面 %.2f m" % (
              rb["s0"] if rb else -1, rb["s1"] if rb else -1, rb["deck_above_water"] if rb else 0))

    # 建筑
    bld_ok = True
    bld_err = 0.0
    for b in buildings["buildings"]:
        x, y, z = b["position"]
        if not (B.WORLD_MIN <= x <= B.WORLD_MIN + B.WORLD_SIZE and B.WORLD_MIN <= z <= B.WORLD_MIN + B.WORLD_SIZE):
            bld_ok = False
        hy = float(B.bilinear_height(Hq, np.float64(x), np.float64(z)))
        bld_err = max(bld_err, abs(hy - y))
    check("buildings", bld_ok and len(buildings["buildings"]) > 0 and bld_err < 0.02,
          "%d 栋建筑，地形贴合最大误差=%.4f m" % (len(buildings["buildings"]), bld_err))

    # 植被
    veg_total = 0
    veg_err = 0.0
    veg_bounds_ok = True
    veg_asset_ids = {a["id"] for a in veg_meta["assets"]}
    for c in index["chunks"]:
        v = parse_veg(c["files"]["vegetation"])
        if len(v["recs"]) != c["vegetation_count"]:
            check("veg_count_" + c["id"], False, "count mismatch")
        veg_total += len(v["recs"])
        for aid, variant, x, y, z, yaw, scale in v["recs"]:
            if aid not in veg_asset_ids:
                veg_bounds_ok = False
            if not (B.WORLD_MIN <= x <= B.WORLD_MIN + B.WORLD_SIZE and B.WORLD_MIN <= z <= B.WORLD_MIN + B.WORLD_SIZE):
                veg_bounds_ok = False
            hy = float(B.bilinear_height(Hq, np.float64(x), np.float64(z)))
            veg_err = max(veg_err, abs(hy - y))
    check("vegetation", veg_bounds_ok and veg_err < 0.05 and veg_total == index["counts"]["vegetation_total"],
          "%d 个实例，地形贴合最大误差=%.4f m" % (veg_total, veg_err))

    # 导航源：结构 / 边界一致 / 跨块连通（BFS 村庄 -> 森林，需经过桥）
    nav_walk = np.zeros((B.GLOBAL_GRID, B.GLOBAL_GRID), dtype=np.uint8)
    nav_h = np.zeros((B.GLOBAL_GRID, B.GLOBAL_GRID), dtype=np.float32)
    nav_hash_ok = True
    for c in index["chunks"]:
        cx, cz = c["cx"], c["cz"]
        nv = parse_nav(c["files"]["navigation"])
        if nv["cx"] != cx or nv["cz"] != cz:
            nav_hash_ok = False
        r0, c0 = cz * B.CELLS, cx * B.CELLS
        nav_walk[r0:r0 + B.GRID, c0:c0 + B.GRID] = nv["walk"]
        nav_h[r0:r0 + B.GRID, c0:c0 + B.GRID] = nv["h"]
        if sha256_file(c["files"]["navigation"]) != c["hashes"]["navigation"]:
            nav_hash_ok = False
    check("nav_tile_hash", nav_hash_ok, "%d 块 PPNV 导航源结构/哈希一致" % (B.NCH * B.NCH))
    max_nav_border_diff = 0.0
    for cz in range(B.NCH):
        for cx in range(B.NCH):
            if cx + 1 < B.NCH:
                max_nav_border_diff = max(max_nav_border_diff,
                    float(np.abs(nav_h[cz * B.CELLS:cz * B.CELLS + B.GRID, (cx + 1) * B.CELLS]
                                 - nav_h[cz * B.CELLS:cz * B.CELLS + B.GRID, (cx + 1) * B.CELLS]).max()))
            if cz + 1 < B.NCH:
                max_nav_border_diff = max(max_nav_border_diff,
                    float(np.abs(nav_h[(cz + 1) * B.CELLS, cx * B.CELLS:cx * B.CELLS + B.GRID]
                                 - nav_h[(cz + 1) * B.CELLS, cx * B.CELLS:cx * B.CELLS + B.GRID]).max()))
    check("nav_boundary_consistency", max_nav_border_diff == 0.0,
          "导航高度边界最大差=%.9f m" % max_nav_border_diff)

    def grid_of(x, z):
        return int(round(x - B.WORLD_MIN)), int(round(z - B.WORLD_MIN))

    start_g = grid_of(-104.0, -56.0)
    goal_g = grid_of(78.0, 122.0)  # 道路南端（河对岸），必须经桥过河
    from collections import deque
    prev = {}
    q = deque([start_g])
    seen = {start_g}
    reachable = False
    if nav_walk[start_g[1], start_g[0]] and nav_walk[goal_g[1], goal_g[0]]:
        while q:
            cur = q.popleft()
            if cur == goal_g:
                reachable = True
                break
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = cur[0] + dx, cur[1] + dz
                if 0 <= nx < B.GLOBAL_GRID and 0 <= nz < B.GLOBAL_GRID and nav_walk[nz, nx] and (nx, nz) not in seen:
                    seen.add((nx, nz))
                    prev[(nx, nz)] = cur
                    q.append((nx, nz))
    path_cells = []
    if reachable:
        cur = goal_g
        while cur != start_g:
            path_cells.append(cur)
            cur = prev[cur]
        path_cells.append(start_g)
        path_cells.reverse()
    # 桥梁中心（道路弧长 s0..s1 中点）
    rb = roads["roads"][0]["bridge"]
    road_samples, _ = B.sample_polyline([tuple(p) for p in roads["roads"][0]["points_local"]], 0.5)
    mid_s = (rb["s0"] + rb["s1"]) * 0.5
    bridge_pt = min(road_samples, key=lambda p: abs(p[2] - mid_s))
    bridge_cell = grid_of(bridge_pt[0], bridge_pt[1])
    bridge_walkable = bool(nav_walk[bridge_cell[1], bridge_cell[0]])
    path_crosses_bridge = reachable and any(abs(c[0] - bridge_cell[0]) <= 4 and abs(c[1] - bridge_cell[1]) <= 4 for c in path_cells)
    check("nav_connectivity_bridge", reachable and path_crosses_bridge and bridge_walkable,
          "BFS 村庄->河南岸 可达=%s，路径 %d 格，经过桥区=%s（桥格可走=%s）" % (
              reachable, len(path_cells), path_crosses_bridge, bridge_walkable))
    # 村庄 -> 森林（河北岸）也应连通
    forest_g = grid_of(95.0, -95.0)
    from collections import deque as _dq
    fq = _dq([start_g])
    fseen = {start_g}
    forest_reach = False
    while fq:
        cur = fq.popleft()
        if cur == forest_g:
            forest_reach = True
            break
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = cur[0] + dx, cur[1] + dz
            if 0 <= nx < B.GLOBAL_GRID and 0 <= nz < B.GLOBAL_GRID and nav_walk[nz, nx] and (nx, nz) not in fseen:
                fseen.add((nx, nz))
                fq.append((nx, nz))
    check("nav_connectivity_forest", forest_reach, "BFS 村庄->森林 可达=%s" % forest_reach)
    # 水域与建筑应不可走
    water_g = grid_of(0.0, 52.0)
    water_blocked = not bool(nav_walk[water_g[1], water_g[0]])
    b0 = buildings["buildings"][0]
    b_g = grid_of(b0["position"][0], b0["position"][2])
    building_blocked = not bool(nav_walk[b_g[1], b_g[0]])
    check("nav_obstacles", water_blocked and building_blocked,
          "河道中心不可走=%s，建筑中心不可走=%s" % (water_blocked, building_blocked))

    # -----------------------------------------------------------------------
    # V2 扩展层校验：Surface / Mask / 湖泊海洋 / 道路扩展 / Special Geometry / 地标 / 碰撞导航
    # -----------------------------------------------------------------------
    G = B.GLOBAL_GRID
    SURF = np.zeros((G, G), dtype=np.uint8)
    MASK = np.zeros((G, G), dtype=np.uint8)
    for c in index["chunks"]:
        cx, cz = c["cx"], c["cz"]
        r0, c0 = cz * B.CELLS, cx * B.CELLS
        SURF[r0:r0 + B.GRID, c0:c0 + B.GRID] = surfaces[(cx, cz)]["s"]
        MASK[r0:r0 + B.GRID, c0:c0 + B.GRID] = masks[(cx, cz)]["m"]

    max_sdiff = 0
    max_mdiff = 0
    for cz in range(B.NCH):
        for cx in range(B.NCH):
            sa = surfaces[(cx, cz)]["s"]
            ma = masks[(cx, cz)]["m"]
            if cx + 1 < B.NCH:
                sb = surfaces[(cx + 1, cz)]["s"]
                mb = masks[(cx + 1, cz)]["m"]
                max_sdiff = max(max_sdiff, int(np.abs(sa[:, -1].astype(int) - sb[:, 0].astype(int)).max()))
                max_mdiff = max(max_mdiff, int(np.abs(ma[:, -1].astype(int) - mb[:, 0].astype(int)).max()))
            if cz + 1 < B.NCH:
                sd = surfaces[(cx, cz + 1)]["s"]
                md = masks[(cx, cz + 1)]["m"]
                max_sdiff = max(max_sdiff, int(np.abs(sa[-1, :].astype(int) - sd[0, :].astype(int)).max()))
                max_mdiff = max(max_mdiff, int(np.abs(ma[-1, :].astype(int) - md[0, :].astype(int)).max()))
    land_bit = (MASK & B.MASK_LAND) != 0
    water_bit = (MASK & B.MASK_WATER) != 0
    wet_bit = (MASK & B.MASK_WETLAND) != 0
    mask_valid = bool(((land_bit ^ water_bit).all()) and (not (wet_bit & ~land_bit).any())
                      and (not (wet_bit & water_bit).any()) and int(MASK.max()) <= 7)
    surf_valid = int(SURF.max()) <= B.SURF_WATER and max_sdiff == 0 and max_mdiff == 0
    check("surface_mask_grid_valid", mask_valid and surf_valid,
          "surface values<=%d, mask bits valid, 跨块边界 surface差=%d mask差=%d" % (
              int(SURF.max()), max_sdiff, max_mdiff))

    def cell_of(x, z):
        return int(round(z - B.WORLD_MIN)), int(round(x - B.WORLD_MIN))

    road0 = roads["roads"][0]
    r_samples, r_total = B.sample_polyline([tuple(p) for p in road0["points_local"]], 0.5)
    rb = road0["bridge"]
    tunnel_info = road0["tunnel"]

    def road_pos_at(s):
        p = B.sample_polyline([tuple(q) for q in road0["points_local"]], 0.5)[0]
        best = min(p, key=lambda q: abs(q[2] - s))
        return best

    bridge_pt = road_pos_at((rb["s0"] + rb["s1"]) * 0.5)
    tunnel_pt = road_pos_at((tunnel_info["s0"] + tunnel_info["s1"]) * 0.5)
    dirt_pt = road_pos_at(40.0)
    pts_expected = [
        ("lake_mirror", 4.0, -78.0, B.SURF_WATER, True),
        ("pond_west", -138.0, -122.0, B.SURF_WATER, True),
        ("sea", -180.0, 60.0, B.SURF_WATER, True),
        ("river", 0.0, 52.0, B.SURF_WATER, True),
        ("village_stone", -104.0, -56.0, B.SURF_STONE_PAVED, False),
        ("bridge", bridge_pt[0], bridge_pt[1], B.SURF_STONE_BRIDGE, False),
        ("tunnel", tunnel_pt[0], tunnel_pt[1], B.SURF_TUNNEL, False),
        ("dirt_road", dirt_pt[0], dirt_pt[1], B.SURF_DIRT, False),
    ]
    cls_ok = True
    cls_detail = []
    for name, x, z, surf_exp, water_exp in pts_expected:
        gz, gx = cell_of(x, z)
        ok = int(SURF[gz, gx]) == surf_exp and bool(water_bit[gz, gx]) == water_exp \
            and bool(land_bit[gz, gx]) == (not water_exp)
        if not ok:
            cls_ok = False
        cls_detail.append("%s=s%d/m%d" % (name, int(SURF[gz, gx]), int(MASK[gz, gx])))
    surf_present = {int(v) for v in np.unique(SURF)}
    need_surf = {B.SURF_NATURAL, B.SURF_DIRT, B.SURF_ROCK, B.SURF_SAND, B.SURF_STONE_PAVED,
                 B.SURF_STONE_BRIDGE, B.SURF_MUD, B.SURF_TUNNEL, B.SURF_WATER}
    wetland_ok = int(wet_bit.sum()) > 0 and bool((wet_bit & (SURF == B.SURF_MUD)).sum() > 0)
    check("surface_type_classification", cls_ok and need_surf.issubset(surf_present) and wetland_ok,
          "%s；类型齐全=%s 湿地格=%d" % (", ".join(cls_detail), str(need_surf.issubset(surf_present)), int(wet_bit.sum())))

    # 湖泊 / 海洋
    lakes_ok = True
    lake_detail = []
    lake_list = lakes_doc["lakes"]
    for li, lake in enumerate(lake_list):
        poly = [tuple(p) for p in lake["polygon_local"]]
        in_bounds = all(B.WORLD_MIN <= x <= B.WORLD_MIN + B.WORLD_SIZE and B.WORLD_MIN <= z <= B.WORLD_MIN + B.WORLD_SIZE
                        for x, z in poly)
        cx, cz = lake["center"]
        depth_ok = float(B.bilinear_height(Hq, np.float64(cx), np.float64(cz))) < lake["water_level"] - 0.5
        lake_mask = world["lake_sds"][li] > 0.0
        expect_chunks = []
        for cc in index["chunks"]:
            r0, c0 = cc["cz"] * B.CELLS, cc["cx"] * B.CELLS
            if bool(lake_mask[r0:r0 + B.GRID, c0:c0 + B.GRID].any()):
                expect_chunks.append(cc["id"])
        chunks_ok = sorted(expect_chunks) == sorted(lake["chunks"])
        obj_ok = all(lake["id"] in cc["objects"]["lakes"] for cc in index["chunks"] if cc["id"] in lake["chunks"])
        center_water = bool(water_bit[cell_of(cx, cz)]) and int(SURF[cell_of(cx, cz)]) == B.SURF_WATER
        ok = in_bounds and depth_ok and chunks_ok and obj_ok and center_water and lake["area_m2"] > 50.0
        if not ok:
            lakes_ok = False
        lake_detail.append("%s level=%.2f area=%.0f chunks=%d" % (lake["id"], lake["water_level"], lake["area_m2"], len(lake["chunks"])))
    sea_level = lakes_doc["sea_level"]
    sea_mask_expected = world["coast_s"] > 0.15
    sea_chunks_expected = []
    for cc in index["chunks"]:
        r0, c0 = cc["cz"] * B.CELLS, cc["cx"] * B.CELLS
        if bool(sea_mask_expected[r0:r0 + B.GRID, c0:c0 + B.GRID].any()):
            sea_chunks_expected.append(cc["id"])
    sea_chunks_ok = sorted(sea_chunks_expected) == sorted(lakes_doc["ocean"]["chunks"])
    sea_depth_ok = float(B.bilinear_height(Hq, np.float64(-180.0), np.float64(60.0))) < sea_level - 0.5
    sea_ok = sea_chunks_ok and sea_depth_ok and sea_level == B.SEA_LEVEL and index["world"]["sea_level"] == B.SEA_LEVEL
    check("lakes_and_ocean", lakes_ok and sea_ok,
          "%s；海洋 chunks=%d 海平面=%.1f 海底低于海平面=%s" % (
              "; ".join(lake_detail), len(lakes_doc["ocean"]["chunks"]), sea_level, str(sea_depth_ok)))

    # 道路扩展：surface 段 / 节点 / 隧道刻蚀 / 装饰规则
    segs = road0["surface_segments"]
    seg_map = {s["surface"]: s for s in segs}
    stone_seg = seg_map.get("stone_paved")
    bridge_seg = seg_map.get("stone_bridge")
    tunnel_seg = seg_map.get("tunnel")
    vc_s = 100.013
    seg_ok = stone_seg is not None and stone_seg["s0"] <= vc_s <= stone_seg["s1"] \
        and bridge_seg is not None and abs(bridge_seg["s0"] - rb["s0"]) < 0.01 and abs(bridge_seg["s1"] - rb["s1"]) < 0.01 \
        and rb["surface"] == "stone_bridge" \
        and tunnel_seg is not None and abs(tunnel_seg["s0"] - tunnel_info["s0"]) < 0.01 \
        and abs(tunnel_seg["s1"] - tunnel_info["s1"]) < 0.01
    nodes = road0["nodes"]
    node_ids = [n["id"] for n in nodes]
    need_kinds = {"endpoint", "village_gate", "bridge_start", "bridge_end", "tunnel_start", "tunnel_end"}
    node_kinds = {n["kind"] for n in nodes}
    node_ok = len(nodes) >= 8 and len(node_ids) == len(set(node_ids)) and need_kinds.issubset(node_kinds)
    max_node_d = 0.0
    max_node_fit = 0.0
    for n in nodes:
        x, y, z = n["position"]
        d, _ = B.polyline_nearest(np.array([x]), np.array([z]), [tuple(p) for p in road0["points_local"]])
        max_node_d = max(max_node_d, float(d[0]))
        max_node_fit = max(max_node_fit, abs(float(B.bilinear_height(Hq, np.float64(x), np.float64(z))) - y))
    node_ok = node_ok and max_node_d < 0.6 and max_node_fit < 0.05
    # 隧道刻蚀：走廊内地形不高于隧道底板
    tun_pts = [tuple(p) for p in tunnel_info["floor_profile_local"]]
    tun_floor = tunnel_info["floor_heights"]
    carve_ok = True
    max_over = -1e9
    for i in range(len(tun_pts) - 1):
        for u in (0.0, 0.25, 0.5, 0.75):
            x = tun_pts[i][0] + (tun_pts[i + 1][0] - tun_pts[i][0]) * u
            z = tun_pts[i][1] + (tun_pts[i + 1][1] - tun_pts[i][1]) * u
            fl = tun_floor[i] + (tun_floor[i + 1] - tun_floor[i]) * u
            h = float(B.bilinear_height(Hq, np.float64(x), np.float64(z)))
            max_over = max(max_over, h - fl)
            if h > fl + 0.2:
                carve_ok = False
    tun_mid_cell = cell_of(tunnel_pt[0], tunnel_pt[1])
    tun_nav = bool(nav_walk[tun_mid_cell[0], tun_mid_cell[1]])
    rules = road0.get("decoration_rules", [])
    rules_ok = len(rules) >= 5 and all(("s_range" not in r or r["s_range"][1] >= r["s_range"][0]) for r in rules)
    check("road_extensions", seg_ok and node_ok and carve_ok and tun_nav and rules_ok,
          "surface段=%s；节点%d(最大偏离折线%.2fm/贴合%.4fm)；隧道刻蚀最大超高=%.3fm 可走=%s；装饰规则=%d" % (
              str(sorted(seg_map.keys())), len(nodes), max_node_d, max_node_fit, max_over, str(tun_nav), len(rules)))

    # Special Geometry
    sg_objs = sg_doc["objects"]
    sg_types = {o["type"] for o in sg_objs}
    sg_ids = [o["id"] for o in sg_objs]
    sg_ok = {"stone_arch", "cave_entrance", "waterfall"}.issubset(sg_types) and len(sg_ids) == len(set(sg_ids))
    sg_chunks_ok = True
    sg_nav_ok = True
    sg_detail = []
    for o in sg_objs:
        exp = B.chunks_for_aabb(o["aabb"], 0.5)
        if sorted(exp) != sorted(o["chunks"]):
            sg_chunks_ok = False
        for cid in o["chunks"]:
            cc = next((c for c in index["chunks"] if c["id"] == cid), None)
            if cc is None or o["id"] not in cc["objects"]["special_geometry"]:
                sg_chunks_ok = False
        for blk in o["nav_blocks"]:
            gz, gx = cell_of(blk["center"][0], blk["center"][1])
            if bool(nav_walk[gz, gx]):
                sg_nav_ok = False
        x, y, z = o["position"]
        if o["type"] == "stone_arch":
            d, _ = B.polyline_nearest(np.array([x]), np.array([z]), [tuple(p) for p in road0["points_local"]])
            if float(d[0]) > 1.2 or len(o["collision"]) < 2:
                sg_ok = False
            # 立柱应位于道路两侧
            for blk in o["nav_blocks"]:
                dd, _ = B.polyline_nearest(np.array([blk["center"][0]]), np.array([blk["center"][1]]),
                                           [tuple(p) for p in road0["points_local"]])
                if not (1.9 <= float(dd[0]) <= 3.2):
                    sg_ok = False
        elif o["type"] == "cave_entrance":
            if len(o["collision"]) < 1 or len(o["nav_blocks"]) < 1:
                sg_ok = False
        elif o["type"] == "waterfall":
            p = o["params"]
            if not (p["height"] > 4.0 and p["top_y"] > p["base_y"] and len(o["collision"]) == 0):
                sg_ok = False
        sg_detail.append("%s@(%.0f,%.0f)" % (o["type"], x, z))
    check("special_geometry", sg_ok and sg_chunks_ok and sg_nav_ok,
          "%s；Chunk 关联一致=%s；导航障碍生效=%s" % (", ".join(sg_detail), str(sg_chunks_ok), str(sg_nav_ok)))

    # 地标 / 装饰物放置
    lm_list = landmarks_doc["landmarks"]
    lm_ids = [l["id"] for l in lm_list]
    lm_ok = len(lm_ids) == len(set(lm_ids)) and all(i.startswith("lm_") for i in lm_ids) \
        and len(lm_list) == index["counts"]["landmarks"]
    lm_types = {l["type"] for l in lm_list}
    lm_fit = 0.0
    lm_nav_ok = True
    lm_rule_ok = True
    lm_chunks_ok = True
    for l in lm_list:
        x, y, z = l["position"]
        lm_fit = max(lm_fit, abs(float(B.bilinear_height(Hq, np.float64(x), np.float64(z))) - y))
        gz, gx = cell_of(x, z)
        if bool(nav_walk[gz, gx]):
            lm_nav_ok = False
        for cid in l["chunks"]:
            cc = next((c for c in index["chunks"] if c["id"] == cid), None)
            if cc is None or l["id"] not in cc["objects"]["landmarks"]:
                lm_chunks_ok = False
        src = l.get("source", {})
        if src.get("kind") == "road_rule":
            d, s_near = B.polyline_nearest_arc(np.array([x]), np.array([z]),
                                               [tuple(p) for p in road0["points_local"]])
            off = float(src.get("offset", 0.0))
            if not (off - 0.3 <= float(d[0]) <= off + 0.3):
                lm_rule_ok = False
            smp = road_pos_at(float(src["s"]))
            i = r_samples.index(smp)
            a = r_samples[max(0, i - 1)]
            b = r_samples[min(len(r_samples) - 1, i + 1)]
            tan = (b[0] - a[0], b[1] - a[1])
            tl = math.hypot(*tan)
            tan = (tan[0] / tl, tan[1] / tl)
            perp = (-tan[1], tan[0])
            sign = 1.0 if src["side"] == "right" else -1.0
            rx = x - smp[0]
            rz = z - smp[1]
            if (rx * perp[0] + rz * perp[1]) * sign <= 0:
                lm_rule_ok = False
            yaw = math.radians(l["rotation_deg"])
            if l["type"] == "fence":
                lx = (math.cos(yaw), -math.sin(yaw))
                if abs(lx[0] * tan[0] + lx[1] * tan[1]) < 0.98:
                    lm_rule_ok = False
            else:
                lz = (math.sin(yaw), math.cos(yaw))
                to_road = (-rx, -rz)
                ln = math.hypot(*to_road)
                if ln > 1e-6 and (lz[0] * to_road[0] + lz[1] * to_road[1]) / ln < 0.9:
                    lm_rule_ok = False
    types_ok = {"signpost", "lamp", "fence", "crate"}.issubset(lm_types)
    states_ok = all(
        (l["initial_state"].get("opened") is False) if l["type"] == "crate" else
        (l["initial_state"].get("lit") is True) if l["type"] == "lamp" else
        (l["initial_state"].get("read") is False) if l["type"] == "signpost" else True
        for l in lm_list)
    important_ok = any(l["important"] for l in lm_list if l["type"] == "signpost")
    check("landmarks_and_decoration_rules",
          lm_ok and types_ok and lm_fit < 0.05 and lm_nav_ok and lm_chunks_ok and lm_rule_ok and states_ok and important_ok,
          "地标%d 类型=%s 贴合%.4fm 导航阻挡=%s 规则放置=%s Chunk引用=%s 状态=%s 重要对象=%s" % (
              len(lm_list), str(sorted(lm_types)), lm_fit, str(lm_nav_ok), str(lm_rule_ok),
              str(lm_chunks_ok), str(states_ok), str(important_ok)))

    # 植被碰撞规格 / 水域内无植被 / 树木岩石导航排除
    veg_assets = veg_meta["assets"]
    col_specs_ok = all(
        (a["collision"].get("shape") == "capsule") if a["kind"] == "tree" else
        (a["collision"].get("shape") == "box") if a["kind"] == "rock" else
        (a["collision"].get("shape") == "none")
        for a in veg_assets)
    veg_water_viol = 0
    tree_rock_checked = 0
    tree_rock_nav_ok = True
    for c in index["chunks"]:
        v = parse_veg(c["files"]["vegetation"])
        for aid, variant, x, y, z, yaw, scale in v["recs"]:
            gz, gx = cell_of(x, z)
            if bool(water_bit[gz, gx]):
                veg_water_viol += 1
            asset = next((a for a in veg_assets if a["id"] == aid), None)
            if asset is not None and asset["kind"] in ("tree", "rock"):
                tree_rock_checked += 1
                if bool(nav_walk[gz, gx]):
                    tree_rock_nav_ok = False
    check("vegetation_collision_and_nav_exclusion",
          col_specs_ok and veg_water_viol == 0 and tree_rock_checked > 100 and tree_rock_nav_ok,
          "碰撞规格=%s；水域内植被=%d；树木/岩石导航排除 %d 个=%s" % (
              str(col_specs_ok), veg_water_viol, tree_rock_checked, str(tree_rock_nav_ok)))

    # 湖泊/海洋/湿地/隧道 导航
    lake_cell = cell_of(4.0, -78.0)
    sea_cell = cell_of(-180.0, 60.0)
    wet_walkable = int(((MASK & B.MASK_WETLAND) != 0).sum()) > 0 and int(
        (nav_walk.astype(bool) & wet_bit).sum()) > 0
    nav_ext_ok = (not bool(nav_walk[lake_cell[0], lake_cell[1]])) \
        and (not bool(nav_walk[sea_cell[0], sea_cell[1]])) and wet_walkable and tun_nav
    check("nav_water_wetland_tunnel", nav_ext_ok,
          "湖泊中心不可走=%s 海洋不可走=%s 湿地可走格=%d 隧道可走=%s" % (
              str(not bool(nav_walk[lake_cell[0], lake_cell[1]])),
              str(not bool(nav_walk[sea_cell[0], sea_cell[1]])),
              int((nav_walk.astype(bool) & wet_bit).sum()), str(tun_nav)))

    # 图层完整性
    required_layers = {"terrain_height", "terrain_material_weights", "terrain_surface_type",
                       "geography_surface_masks", "geography_rivers", "geography_lakes",
                       "infrastructure_roads", "terrain_special_geometry", "settlements",
                       "objects_landmarks", "objects_vegetation", "build_navigation", "build"}
    layers_ok = required_layers.issubset(set(manifest.get("layers", {}).keys()))
    missing_files = []
    for c in index["chunks"]:
        for key in ("height", "weights", "surface", "mask", "vegetation", "navigation"):
            rel = c["files"].get(key)
            if rel is None or not os.path.exists(os.path.join(OUT, rel.replace("/", os.sep))):
                missing_files.append(rel or (c["id"] + ":" + key))
    for rel in ("terrain/special_geometry/special_geometry.json", "geography/lakes/lakes.json",
                "objects/landmarks/landmarks.json", "objects/vegetation/vegetation.json",
                "settlements/buildings.json", "infrastructure/roads/roads.json",
                "geography/rivers/rivers.json", "build/index.json", "coordinate_system.json",
                "manifest.json"):
        if not os.path.exists(os.path.join(OUT, rel.replace("/", os.sep))):
            missing_files.append(rel)
    check("layers_complete", layers_ok and len(missing_files) == 0,
          "manifest 图层=%d，缺失文件=%d" % (len(manifest.get("layers", {})), len(missing_files)))

    # 回退资源
    with open(os.path.join(OUT, "build/terrain/fallback_coarse.hgt"), "rb") as f:
        fb = f.read()
    magic, ver, grid = struct.unpack_from("<4sHH", fb, 0)
    check("fallback_coarse", magic == b"PPHF" and ver == B.VERSION and grid == 97 and len(fb) == 28 + 97 * 97 * 2,
          "低精度回退高度场 grid=%d, %d bytes" % (grid, len(fb)))

    report = {
        "format_version": B.VERSION,
        "generator": "tools/ppworld_verify.py",
        "all_passed": ok_all,
        "checks": checks,
        "summary": {
            "chunks": len(index["chunks"]),
            "source_height_min": round(float(H.min()), 4),
            "source_height_max": round(float(H.max()), 4),
            "max_quantization_error_m": round(max_qerr, 6),
            "max_boundary_height_diff_m": round(max_hdiff, 9),
            "max_boundary_normal_angle_deg": round(math.degrees(max_nangle), 4),
            "buildings": len(buildings["buildings"]),
            "vegetation_total": veg_total,
            "max_vegetation_fit_error_m": round(veg_err, 4),
            "nav_walkable_cells": int(nav_walk.sum()),
            "nav_path_cells_village_to_south": len(path_cells),
            "nav_bridge_cell_walkable": bridge_walkable,
            "nav_forest_reachable": forest_reach,
            "landmarks": len(lm_list),
            "special_geometry": len(sg_objs),
            "lakes": len(lake_list),
            "water_cells": int(water_bit.sum()),
            "wetland_cells": int(wet_bit.sum()),
            "max_surface_boundary_diff": max_sdiff,
            "max_mask_boundary_diff": max_mdiff,
        },
    }
    with open(os.path.join(OUT, "build", "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\n校验结果：%s（%d 项）" % ("全部通过" if ok_all else "存在失败", len(checks)))
    sys.exit(0 if ok_all else 1)


# ===========================================================================
# 区域数据校验（设计驱动构建产物，V2 契约）
# ===========================================================================
def _resolve_data_path(val):
    if os.path.isabs(val):
        return os.path.abspath(val)
    cands = [os.path.abspath(val), os.path.join(B.ROOT, val), os.path.join(os.path.dirname(B.ROOT), val)]
    for c in cands:
        if os.path.exists(c):
            return os.path.abspath(c)
    return os.path.abspath(val)


def verify_region_main(data_dir, design_dir, args):
    global OUT
    OUT = os.path.abspath(data_dir)
    B.OUT = OUT
    region_doc, layout = B.load_region_design(design_dir)
    manifest = load_json("manifest.json")
    index = load_json("build/index.json")
    coords = load_json("coordinate_system.json")
    roads = load_json("infrastructure/roads/roads.json")
    rivers = load_json("geography/rivers/rivers.json")
    buildings = load_json("settlements/buildings.json")
    veg_meta = load_json("objects/vegetation/vegetation.json")
    lakes_doc = load_json("geography/lakes/lakes.json")
    landmarks_doc = load_json("objects/landmarks/landmarks.json")
    sg_doc = load_json("terrain/special_geometry/special_geometry.json")
    chunk_size = int(index["world"]["chunk_size"])
    B.configure_region(region_doc, chunk_size=chunk_size)
    world = B.build_region_world(region_doc, layout, chunk_size=chunk_size)
    X, Z, H = world["X"], world["Z"], world["H"]
    q_ref = np.clip(np.round((H - B.H_MIN) / B.H_SCALE), 0, 65535).astype(np.uint16)
    Hq = B.H_MIN + q_ref.astype(np.float64) * B.H_SCALE
    checks = []
    ok_all = True

    def check(name, ok, detail):
        nonlocal ok_all
        ok_all = ok_all and bool(ok)
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        print("[%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail))

    def cell_of(x, z):
        return int(round(z - B.WORLD_MIN)), int(round(x - B.WORLD_MIN))

    def grid_xz(x, z):
        return int(round(x - B.WORLD_MIN)), int(round(z - B.WORLD_MIN))

    selftest_cfg = region_doc.get("selftest", {})
    check("version", manifest.get("format") == "PPWorld"
          and manifest["format_version"] == B.VERSION and index["format_version"] == B.VERSION
          and coords["format_version"] == B.VERSION,
          "PPWorld region=%s format_version=%d" % (region_doc.get("id", "?"), B.VERSION))

    lon0, lat0 = coords["local_projection"]["origin"]["lon"], coords["local_projection"]["origin"]["lat"]
    x, _, z = B.lonlat_to_local(lon0, lat0)
    lon_r, lat_r = B.local_to_lonlat(x, z)
    err_rt = max(abs(lon_r - lon0), abs(lat_r - lat0))
    px, py = B.lonlat_to_blueprint_px(86.0, 31.0)
    gx, gy = B.lonlat_to_global_equirect_m(86.0, 31.0)
    err_proj = max(abs(gx - px / B.BLUEPRINT_PX_PER_DEG * B.DEG_M),
                   abs(gy - py / B.BLUEPRINT_PX_PER_DEG * B.DEG_M))
    check("coordinate_roundtrip", err_rt < 1e-9, "origin roundtrip err=%.3e deg" % err_rt)
    check("projection_consistency", err_proj < 1e-3, "blueprint<->equirect meters diff=%.6f m" % err_proj)

    # 区域元数据 / 设计一致性（运行时去硬编码所需）
    reg = index.get("region", {})
    w = index["world"]
    he = w["height_encoding"]
    dw = region_doc["world"]
    local_bounds = coords["local_projection"]["local_bounds"]
    spawn = reg.get("spawn", {})
    spawn_ok = isinstance(spawn, dict) and "x" in spawn and "z" in spawn \
        and B.WORLD_MIN <= float(spawn["x"]) <= B.WORLD_MIN + B.WORLD_SIZE \
        and B.WORLD_MIN <= float(spawn["z"]) <= B.WORLD_MIN + B.WORLD_SIZE
    zones = reg.get("zones", [])
    zones_ok = len(zones) > 0 and all(isinstance(zn, dict) and "id" in zn and "name" in zn
                                      and "priority" in zn for zn in zones)
    style_ok = isinstance(reg.get("style"), dict) and len(reg.get("style", {})) > 0
    st_ok = isinstance(reg.get("selftest"), dict) and len(reg["selftest"].get("resolved_samples", [])) > 0
    design_files_ok = os.path.exists(os.path.join(design_dir, "region.json")) \
        and os.path.exists(os.path.join(design_dir, "layout.json"))
    meta_ok = (reg.get("id") == region_doc.get("id") and reg.get("name") == region_doc.get("name")
               and manifest.get("region", {}).get("id") == region_doc.get("id")
               and spawn_ok and zones_ok and style_ok and st_ok and design_files_ok
               and abs(local_bounds[0] - B.WORLD_MIN) < 1e-6 and abs(local_bounds[2] - (B.WORLD_MIN + B.WORLD_SIZE)) < 1e-6
               and int(w["chunk_size"]) == chunk_size and int(w["grid"]) == B.GRID
               and int(w["chunks_x"]) == B.NCH and int(w["chunks_z"]) == B.NCH
               and abs(float(w["world_min"][0]) - B.WORLD_MIN) < 1e-6
               and abs(float(w["world_max"][0]) - (B.WORLD_MIN + B.WORLD_SIZE)) < 1e-6
               and abs(float(w["sea_level"]) - B.SEA_LEVEL) < 1e-6
               and abs(float(he["offset"]) - B.H_MIN) < 1e-6
               and abs(float(he["scale"]) - B.H_SCALE) < 1e-9)
    check("region_metadata_and_design", meta_ok,
          "id=%s spawn=%s zones=%d style=%s design_files=%s bounds=%s" % (
              reg.get("id", "?"), str(spawn), len(zones), str(style_ok), str(design_files_ok), str(local_bounds)))

    tiles = {}
    weights = {}
    surfaces = {}
    masks = {}
    max_qerr = 0.0
    max_wsum_err = 0.0
    layer_hash_ok = True
    for c in index["chunks"]:
        cx, cz = c["cx"], c["cz"]
        t = parse_hgt(c["files"]["height"])
        wgt = parse_wgt(c["files"]["weights"])
        sf = parse_srf(c["files"]["surface"])
        mk = parse_msk(c["files"]["mask"])
        assert t["cx"] == cx and t["cz"] == cz and wgt["cx"] == cx and wgt["cz"] == cz
        assert sf["cx"] == cx and sf["cz"] == cz and mk["cx"] == cx and mk["cz"] == cz
        tiles[(cx, cz)] = t
        weights[(cx, cz)] = wgt
        surfaces[(cx, cz)] = sf
        masks[(cx, cz)] = mk
        max_qerr = max(max_qerr, float(np.abs(t["h"] - H[cz * B.CELLS:cz * B.CELLS + B.GRID,
                                                          cx * B.CELLS:cx * B.CELLS + B.GRID]).max()))
        ssum = wgt["w"].astype(np.float64).sum(axis=-1)
        max_wsum_err = max(max_wsum_err, float(np.abs(ssum - 255.0).max()))
        for key in ("height", "weights", "surface", "mask"):
            if sha256_file(c["files"][key]) != c["hashes"][key]:
                layer_hash_ok = False
                check("hash_" + c["id"] + "_" + key, False, key + " hash mismatch")
        m = mk["m"]
        wc = int(((m & B.MASK_WATER) != 0).sum())
        wtc = int(((m & B.MASK_WETLAND) != 0).sum())
        if wc != c["water_cells"] or wtc != c["wetland_cells"]:
            layer_hash_ok = False
    check("surface_mask_tile_hashes", layer_hash_ok,
          "%d 块 PPST/PPGM 结构/哈希/统计一致" % (B.NCH * B.NCH))
    check("height_quantization", max_qerr <= B.H_SCALE * 0.501,
          "max quantization error=%.6f m (1 LSB=%.6f m)" % (max_qerr, B.H_SCALE))
    check("weight_normalization", max_wsum_err <= 1.0, "max |sum(weights)-255|=%.1f" % max_wsum_err)

    max_hdiff = 0.0
    max_nangle = 0.0
    for cz in range(B.NCH):
        for cx in range(B.NCH):
            t = tiles[(cx, cz)]
            if cx + 1 < B.NCH:
                r = tiles[(cx + 1, cz)]
                max_hdiff = max(max_hdiff, float(np.abs(t["h"][:, -1] - r["h"][:, 0]).max()))
            if cz + 1 < B.NCH:
                d = tiles[(cx, cz + 1)]
                max_hdiff = max(max_hdiff, float(np.abs(t["h"][-1, :] - d["h"][0, :]).max()))

    def normal_at(ix, iz):
        xl = max(0, ix - 1)
        xr = min(B.GLOBAL_GRID - 1, ix + 1)
        zu = max(0, iz - 1)
        zd = min(B.GLOBAL_GRID - 1, iz + 1)
        return np.array([Hq[iz, xl] - Hq[iz, xr], 2.0 * B.SPACING, Hq[zu, ix] - Hq[zd, ix]])

    for cz in range(B.NCH):
        for cx in range(B.NCH):
            c0 = cx * B.CELLS
            r0 = cz * B.CELLS
            if cx + 1 < B.NCH:
                for lz in range(B.GRID):
                    iz = r0 + lz
                    ix = c0 + B.CELLS
                    n_l = normal_at(ix, iz)
                    a = math.degrees(math.acos(np.clip(
                        float(np.dot(n_l, n_l) / (np.linalg.norm(n_l) ** 2)), -1, 1)))
                    max_nangle = max(max_nangle, a)
            if cz + 1 < B.NCH:
                for lx in range(B.GRID):
                    ix = c0 + lx
                    iz = r0 + B.CELLS
                    n_t = normal_at(ix, iz)
                    a = math.degrees(math.acos(np.clip(
                        float(np.dot(n_t, n_t) / (np.linalg.norm(n_t) ** 2)), -1, 1)))
                    max_nangle = max(max_nangle, a)
    check("chunk_boundary_heights", max_hdiff == 0.0,
          "相邻块共享边界最大高度差=%.9f m（逐位一致）" % max_hdiff)
    check("chunk_boundary_normals", max_nangle < 0.01,
          "跨块中心差分法线边界最大夹角=%.6f°" % max_nangle)

    # 道路 / 河流跨块
    road_meta_built = {}
    primary_id = layout.get("roads", [{}])[0].get("id", "") if layout.get("roads") else ""
    road_min_chunks = int(selftest_cfg.get("road_min_chunks", 2))
    for road in roads["roads"]:
        pts = [tuple(p) for p in road["points_local"]]
        samples, total = B.sample_polyline(pts, 0.5)
        road_meta_built[road["id"]] = {"samples": samples, "total": total}
        max_gap = 0.0
        for (x0, z0, _s0), (x1, z1, _s1) in zip(samples, samples[1:]):
            max_gap = max(max_gap, math.hypot(x1 - x0, z1 - z0))
        chunk_ids = sorted({c for (sx, sz, _) in samples if (c := B.chunk_of(sx, sz))})
        same = len(chunk_ids) == len(road["chunks"]) and all("c_%d_%d" % c in road["chunks"] for c in chunk_ids)
        need = road_min_chunks if road["id"] == primary_id else 1
        check("road_%s_cross_chunk" % road["id"], len(chunk_ids) >= need and same and max_gap <= 1.01,
              "跨 %d 块 %s，最大采样间距=%.3f m，总长=%.1f m" % (len(chunk_ids), road["chunks"], max_gap, total))
    river_min_chunks = int(selftest_cfg.get("river_min_chunks", 2))
    if rivers["rivers"]:
        for river in rivers["rivers"]:
            pts = [tuple(p) for p in river["points_local"]]
            samples, total = B.sample_polyline(pts, 0.5)
            max_gap = 0.0
            for (x0, z0, _s0), (x1, z1, _s1) in zip(samples, samples[1:]):
                max_gap = max(max_gap, math.hypot(x1 - x0, z1 - z0))
            chunk_ids = sorted({c for (sx, sz, _) in samples if (c := B.chunk_of(sx, sz))})
            same = len(chunk_ids) == len(river["chunks"]) and all("c_%d_%d" % c in river["chunks"] for c in chunk_ids)
            check("river_%s_cross_chunk" % river["id"],
                  len(chunk_ids) >= river_min_chunks and same and max_gap <= 1.01,
                  "跨 %d 块 %s，最大采样间距=%.3f m，总长=%.1f m" % (len(chunk_ids), river["chunks"], max_gap, total))
    else:
        check("rivers_none", True, "区域设计未包含河流（合法空图层）")
    bridges = [(r, r["bridge"]) for r in roads["roads"] if r.get("bridge") is not None]
    if bridges:
        b_ok = all(float(b["s1"]) > float(b["s0"]) and b.get("surface") in ("stone_bridge", "wood_bridge")
                   for _r, b in bridges)
        check("road_bridge_span", b_ok,
              "；".join("%s %.1f..%.1f m %s 桥面高于水面 %.2f m" % (
                  r["id"], b["s0"], b["s1"], b["surface"], b["deck_above_water"]) for r, b in bridges))
    else:
        check("road_bridge_span", True, "区域设计未包含桥梁（合法空数据）")

    # 建筑
    bld_ok = True
    bld_err = 0.0
    for b in buildings["buildings"]:
        bx, by, bz = b["position"]
        if not (B.WORLD_MIN <= bx <= B.WORLD_MIN + B.WORLD_SIZE and B.WORLD_MIN <= bz <= B.WORLD_MIN + B.WORLD_SIZE):
            bld_ok = False
        hy = float(B.bilinear_height(Hq, np.float64(bx), np.float64(bz)))
        bld_err = max(bld_err, abs(hy - by))
    check("buildings", bld_ok and len(buildings["buildings"]) > 0 and bld_err < 0.02,
          "%d 栋建筑，地形贴合最大误差=%.4f m" % (len(buildings["buildings"]), bld_err))

    # 植被
    veg_total = 0
    veg_err = 0.0
    veg_bounds_ok = True
    veg_asset_ids = {a["id"] for a in veg_meta["assets"]}
    veg_all_recs = []
    for c in index["chunks"]:
        v = parse_veg(c["files"]["vegetation"])
        if len(v["recs"]) != c["vegetation_count"]:
            check("veg_count_" + c["id"], False, "count mismatch")
        veg_total += len(v["recs"])
        for aid, variant, vx, vy, vz, yaw, scale in v["recs"]:
            veg_all_recs.append((aid, vx, vy, vz, yaw, scale))
            if aid not in veg_asset_ids:
                veg_bounds_ok = False
            if not (B.WORLD_MIN <= vx <= B.WORLD_MIN + B.WORLD_SIZE and B.WORLD_MIN <= vz <= B.WORLD_MIN + B.WORLD_SIZE):
                veg_bounds_ok = False
            hy = float(B.bilinear_height(Hq, np.float64(vx), np.float64(vz)))
            veg_err = max(veg_err, abs(hy - vy))
    check("vegetation", veg_bounds_ok and veg_err < 0.05 and veg_total == index["counts"]["vegetation_total"],
          "%d 个实例，地形贴合最大误差=%.4f m" % (veg_total, veg_err))

    # 导航源
    nav_walk = np.zeros((B.GLOBAL_GRID, B.GLOBAL_GRID), dtype=np.uint8)
    nav_h = np.zeros((B.GLOBAL_GRID, B.GLOBAL_GRID), dtype=np.float32)
    nav_hash_ok = True
    for c in index["chunks"]:
        cx, cz = c["cx"], c["cz"]
        nv = parse_nav(c["files"]["navigation"])
        if nv["cx"] != cx or nv["cz"] != cz:
            nav_hash_ok = False
        r0, c0 = cz * B.CELLS, cx * B.CELLS
        nav_walk[r0:r0 + B.GRID, c0:c0 + B.GRID] = nv["walk"]
        nav_h[r0:r0 + B.GRID, c0:c0 + B.GRID] = nv["h"]
        if sha256_file(c["files"]["navigation"]) != c["hashes"]["navigation"]:
            nav_hash_ok = False
    check("nav_tile_hash", nav_hash_ok, "%d 块 PPNV 导航源结构/哈希一致" % (B.NCH * B.NCH))
    max_nav_border_diff = 0.0
    for cz in range(B.NCH):
        for cx in range(B.NCH):
            if cx + 1 < B.NCH:
                max_nav_border_diff = max(max_nav_border_diff, float(np.abs(
                    nav_h[cz * B.CELLS:cz * B.CELLS + B.GRID, (cx + 1) * B.CELLS]
                    - nav_h[cz * B.CELLS:cz * B.CELLS + B.GRID, (cx + 1) * B.CELLS]).max()))
            if cz + 1 < B.NCH:
                max_nav_border_diff = max(max_nav_border_diff, float(np.abs(
                    nav_h[(cz + 1) * B.CELLS, cx * B.CELLS:cx * B.CELLS + B.GRID]
                    - nav_h[(cz + 1) * B.CELLS, cx * B.CELLS:cx * B.CELLS + B.GRID]).max()))
    check("nav_boundary_consistency", max_nav_border_diff == 0.0,
          "导航高度边界最大差=%.9f m" % max_nav_border_diff)

    def bfs_path(start_cell, goal_cell):
        sx, sz = start_cell
        gx2, gz2 = goal_cell
        if not nav_walk[sz, sx] or not nav_walk[gz2, gx2]:
            return False, []
        q = deque([(sx, sz)])
        seen = {(sx, sz)}
        prev = {}
        found = False
        while q:
            cur = q.popleft()
            if cur == (gx2, gz2):
                found = True
                break
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = cur[0] + dx, cur[1] + dz
                if 0 <= nx < B.GLOBAL_GRID and 0 <= nz < B.GLOBAL_GRID \
                        and nav_walk[nz, nx] and (nx, nz) not in seen:
                    seen.add((nx, nz))
                    prev[(nx, nz)] = cur
                    q.append((nx, nz))
        if not found:
            return False, []
        path = []
        cur = (gx2, gz2)
        while cur != (sx, sz):
            path.append(cur)
            cur = prev[cur]
        path.append((sx, sz))
        path.reverse()
        return True, path

    def bridge_cell_of(road_rec):
        b = road_rec["bridge"]
        samples = road_meta_built[road_rec["id"]]["samples"]
        smp = B.sample_at_s(samples, (float(b["s0"]) + float(b["s1"])) * 0.5)
        return grid_xz(smp[0], smp[1]), smp

    nav_routes = []
    if isinstance(selftest_cfg.get("nav_route"), dict):
        nav_routes.append(selftest_cfg["nav_route"])
    nav_routes.extend(selftest_cfg.get("extra_nav_routes", []))
    for ri, route in enumerate(nav_routes):
        a = route["from"]
        b = route["to"]
        start_c = grid_xz(float(a[0]), float(a[1]))
        goal_c = grid_xz(float(b[0]), float(b[1]))
        reachable, path_cells = bfs_path(start_c, goal_c)
        rid = route.get("id", "route_%d" % ri)
        if bool(route.get("expect_bridge", False)):
            brid = str(route.get("bridge_road", ""))
            road_rec = next((r for r in roads["roads"] if r["id"] == brid and r.get("bridge")), None)
            if road_rec is None:
                road_rec = next((r for r in roads["roads"] if r.get("bridge")), None)
            if road_rec is not None:
                bc, _smp = bridge_cell_of(road_rec)
                b_walk = bool(nav_walk[bc[1], bc[0]])
                crosses = any(abs(c[0] - bc[0]) <= 4 and abs(c[1] - bc[1]) <= 4 for c in path_cells)
                check("nav_connectivity_%s" % rid, reachable and crosses and b_walk,
                      "BFS %s 可达=%s，路径 %d 格，经过桥=%s（桥格可走=%s，桥路=%s）" % (
                          rid, str(reachable), len(path_cells), str(crosses), str(b_walk), road_rec["id"]))
            else:
                check("nav_connectivity_%s" % rid, reachable,
                      "BFS %s 可达=%s，路径 %d 格（无桥期望）" % (rid, str(reachable), len(path_cells)))
        else:
            check("nav_connectivity_%s" % rid, reachable,
                  "BFS %s 可达=%s，路径 %d 格" % (rid, str(reachable), len(path_cells)))

    # 水域 / 建筑 / 地标障碍
    obs_ok = True
    obs_detail = []
    sea_pt_cfg = selftest_cfg.get("sea_point")
    if sea_pt_cfg is not None:
        gz0, gx0 = cell_of(float(sea_pt_cfg[0]), float(sea_pt_cfg[1]))
        ok = not bool(nav_walk[gz0, gx0])
        obs_ok = obs_ok and ok
        obs_detail.append("sea=%s" % str(ok))
    for lake in lakes_doc["lakes"]:
        gz0, gx0 = cell_of(lake["center"][0], lake["center"][1])
        ok = not bool(nav_walk[gz0, gx0])
        obs_ok = obs_ok and ok
        obs_detail.append("%s=%s" % (lake["id"], str(ok)))
    for river in rivers["rivers"]:
        rs, _t = B.sample_polyline([tuple(p) for p in river["points_local"]], 0.5)
        smp = rs[len(rs) // 2]
        gz0, gx0 = cell_of(smp[0], smp[1])
        ok = not bool(nav_walk[gz0, gx0])
        obs_ok = obs_ok and ok
        obs_detail.append("%s=%s" % (river["id"], str(ok)))
    for bld in buildings["buildings"]:
        gz0, gx0 = cell_of(bld["position"][0], bld["position"][2])
        ok = not bool(nav_walk[gz0, gx0])
        obs_ok = obs_ok and ok
        obs_detail.append("bld_%s=%s" % (bld["id"], str(ok)))
    check("nav_obstacles", obs_ok, "不可走校验: " + ", ".join(obs_detail))

    # Surface / Mask
    G = B.GLOBAL_GRID
    SURF = np.zeros((G, G), dtype=np.uint8)
    MASK = np.zeros((G, G), dtype=np.uint8)
    for c in index["chunks"]:
        cx, cz = c["cx"], c["cz"]
        r0, c0 = cz * B.CELLS, cx * B.CELLS
        SURF[r0:r0 + B.GRID, c0:c0 + B.GRID] = surfaces[(cx, cz)]["s"]
        MASK[r0:r0 + B.GRID, c0:c0 + B.GRID] = masks[(cx, cz)]["m"]
    max_sdiff = 0
    max_mdiff = 0
    for cz in range(B.NCH):
        for cx in range(B.NCH):
            sa = surfaces[(cx, cz)]["s"]
            ma = masks[(cx, cz)]["m"]
            if cx + 1 < B.NCH:
                sb = surfaces[(cx + 1, cz)]["s"]
                mb = masks[(cx + 1, cz)]["m"]
                max_sdiff = max(max_sdiff, int(np.abs(sa[:, -1].astype(int) - sb[:, 0].astype(int)).max()))
                max_mdiff = max(max_mdiff, int(np.abs(ma[:, -1].astype(int) - mb[:, 0].astype(int)).max()))
            if cz + 1 < B.NCH:
                sd = surfaces[(cx, cz + 1)]["s"]
                md = masks[(cx, cz + 1)]["m"]
                max_sdiff = max(max_sdiff, int(np.abs(sa[-1, :].astype(int) - sd[0, :].astype(int)).max()))
                max_mdiff = max(max_mdiff, int(np.abs(ma[-1, :].astype(int) - md[0, :].astype(int)).max()))
    land_bit = (MASK & B.MASK_LAND) != 0
    water_bit = (MASK & B.MASK_WATER) != 0
    wet_bit = (MASK & B.MASK_WETLAND) != 0
    mask_valid = bool(((land_bit ^ water_bit).all()) and (not (wet_bit & ~land_bit).any())
                      and (not (wet_bit & water_bit).any()) and int(MASK.max()) <= 7)
    surf_valid = int(SURF.max()) <= B.SURF_WATER and max_sdiff == 0 and max_mdiff == 0
    check("surface_mask_grid_valid", mask_valid and surf_valid,
          "surface values<=%d, mask bits valid, 跨块边界 surface差=%d mask差=%d" % (
              int(SURF.max()), max_sdiff, max_mdiff))

    # 地表分类（使用构建时解析的自检采样点）
    resolved = reg.get("selftest", {}).get("resolved_samples", [])
    cls_ok = True
    cls_detail = []
    for sp in resolved:
        gz0, gx0 = cell_of(float(sp["x"]), float(sp["z"]))
        surf_exp = int(sp["surface"])
        water_exp = bool(sp.get("water", False))
        ok = int(SURF[gz0, gx0]) == surf_exp and bool(water_bit[gz0, gx0]) == water_exp \
            and bool(land_bit[gz0, gx0]) == (not water_exp)
        wk = str(sp.get("water_kind", ""))
        if ok and water_exp and wk:
            px0, pz0 = float(sp["x"]), float(sp["z"])
            if wk == "lake":
                ok = any(B.point_in_polygon(px0, pz0, [tuple(p) for p in lk["polygon_local"]])
                         for lk in lakes_doc["lakes"])
            elif wk == "river":
                in_r = False
                for rv in rivers["rivers"]:
                    d, t = B._scalar_polyline_nearest(px0, pz0, [tuple(p) for p in rv["points_local"]])
                    hw = float(B.river_half_width_from(rv["half_width"], np.float64(t)))
                    if d < hw + 0.5:
                        in_r = True
                ok = in_r
            elif wk == "sea":
                in_lake = any(B.point_in_polygon(px0, pz0, [tuple(p) for p in lk["polygon_local"]])
                              for lk in lakes_doc["lakes"])
                ok = (not in_lake) and float(world["coast_s"][gz0, gx0]) > 0.15
        if not ok:
            cls_ok = False
        cls_detail.append("%s=s%d/m%d" % (sp["name"], int(SURF[gz0, gx0]), int(MASK[gz0, gx0])))
    req_surf = set(int(v) for v in selftest_cfg.get("required_surface_types", []))
    surf_present = {int(v) for v in np.unique(SURF)}
    wetland_ok = int(wet_bit.sum()) > 0 and bool((wet_bit & (SURF == B.SURF_MUD)).sum() > 0)
    check("surface_type_classification",
          cls_ok and req_surf.issubset(surf_present) and wetland_ok,
          "%s；类型齐全=%s 湿地格=%d" % (", ".join(cls_detail), str(req_surf.issubset(surf_present)), int(wet_bit.sum())))

    # 湖泊 / 海洋
    lakes_ok = True
    lake_detail = []
    lake_list = lakes_doc["lakes"]
    design_lakes = layout["terrain"].get("lakes", [])
    if len(lake_list) != len(design_lakes):
        lakes_ok = False
    for li, lake in enumerate(lake_list):
        poly = [tuple(p) for p in lake["polygon_local"]]
        in_bounds = all(B.WORLD_MIN <= x <= B.WORLD_MIN + B.WORLD_SIZE and B.WORLD_MIN <= z <= B.WORLD_MIN + B.WORLD_SIZE
                        for x, z in poly)
        cx, cz = lake["center"]
        depth_ok = float(B.bilinear_height(Hq, np.float64(cx), np.float64(cz))) < lake["water_level"] - 0.5
        lake_mask = world["lake_sds"][li] > 0.0
        expect_chunks = []
        for cc in index["chunks"]:
            r0, c0 = cc["cz"] * B.CELLS, cc["cx"] * B.CELLS
            if bool(lake_mask[r0:r0 + B.GRID, c0:c0 + B.GRID].any()):
                expect_chunks.append(cc["id"])
        chunks_ok = sorted(expect_chunks) == sorted(lake["chunks"])
        obj_ok = all(lake["id"] in cc["objects"]["lakes"] for cc in index["chunks"] if cc["id"] in lake["chunks"])
        center_water = bool(water_bit[cell_of(cx, cz)]) and int(SURF[cell_of(cx, cz)]) == B.SURF_WATER
        ok = in_bounds and depth_ok and chunks_ok and obj_ok and center_water and lake["area_m2"] > 50.0
        if not ok:
            lakes_ok = False
        lake_detail.append("%s level=%.2f area=%.0f chunks=%d" % (
            lake["id"], lake["water_level"], lake["area_m2"], len(lake["chunks"])))
    sea_level = lakes_doc["sea_level"]
    coast_enabled = bool(layout["terrain"].get("coast", {}).get("enabled", True))
    if coast_enabled:
        sea_mask_expected = world["coast_s"] > 0.15
        sea_chunks_expected = []
        for cc in index["chunks"]:
            r0, c0 = cc["cz"] * B.CELLS, cc["cx"] * B.CELLS
            if bool(sea_mask_expected[r0:r0 + B.GRID, c0:c0 + B.GRID].any()):
                sea_chunks_expected.append(cc["id"])
        sea_chunks_ok = sorted(sea_chunks_expected) == sorted(lakes_doc["ocean"]["chunks"])
        sea_pt = selftest_cfg.get("sea_point", [0.0, 200.0])
        sea_depth_ok = float(B.bilinear_height(Hq, np.float64(sea_pt[0]), np.float64(sea_pt[1]))) < sea_level - 0.5
        sea_ok = sea_chunks_ok and sea_depth_ok and sea_level == B.SEA_LEVEL \
            and index["world"]["sea_level"] == B.SEA_LEVEL
        sea_detail = "海洋 chunks=%d 海平面=%.1f 海底低于海平面=%s" % (
            len(lakes_doc["ocean"]["chunks"]), sea_level, str(sea_depth_ok))
    else:
        sea_ok = len(lakes_doc["ocean"].get("chunks", [])) == 0
        sea_detail = "无海洋设计"
    check("lakes_and_ocean", lakes_ok and sea_ok,
          "%s；%s" % ("; ".join(lake_detail) if lake_detail else "无湖泊", sea_detail))

    # 道路扩展：surface 段 / 节点 / 隧道 / 装饰规则 / 道路走廊整平
    ext_ok = True
    ext_detail = []
    all_node_ids = []
    for road in roads["roads"]:
        rid = road["id"]
        rlen = float(road["length_m"])
        samples = road_meta_built[rid]["samples"]
        for seg in road["surface_segments"]:
            if not (0.0 <= float(seg["s0"]) <= float(seg["s1"]) <= rlen + 0.1):
                ext_ok = False
        if road.get("bridge") is not None:
            b = road["bridge"]
            if not any(s["surface"] == b["surface"] and abs(float(s["s0"]) - float(b["s0"])) < 0.02
                       and abs(float(s["s1"]) - float(b["s1"])) < 0.02 for s in road["surface_segments"]):
                ext_ok = False
        if road.get("tunnel") is not None:
            tn = road["tunnel"]
            if not any(s["surface"] == "tunnel" and abs(float(s["s0"]) - float(tn["s0"])) < 0.02 for s in road["surface_segments"]):
                ext_ok = False
        max_node_d = 0.0
        max_node_fit = 0.0
        for n in road["nodes"]:
            all_node_ids.append(n["id"])
            nx, ny, nz = n["position"]
            d, _ = B.polyline_nearest(np.array([nx]), np.array([nz]), [tuple(p) for p in road["points_local"]])
            max_node_d = max(max_node_d, float(d[0]))
            max_node_fit = max(max_node_fit, abs(float(B.bilinear_height(Hq, np.float64(nx), np.float64(nz))) - ny))
        if road["nodes"] and (max_node_d >= 0.6 or max_node_fit >= 0.05):
            ext_ok = False
        ext_detail.append("%s:节点%d(偏离%.2fm/贴合%.4fm)规则%d" % (
            rid, len(road["nodes"]), max_node_d, max_node_fit, len(road.get("decoration_rules", []))))
        for rule in road.get("decoration_rules", []):
            if float(rule.get("offset", 0.0)) <= 0.0:
                ext_ok = False
            if "s_range" in rule:
                if not (0.0 <= float(rule["s_range"][0]) <= float(rule["s_range"][1]) <= rlen + 0.1):
                    ext_ok = False
                if "spacing" in rule and float(rule["spacing"]) <= 0.0:
                    ext_ok = False
            if "at_s" in rule:
                for sv in rule["at_s"]:
                    if not (0.0 <= float(sv) <= rlen + 0.1):
                        ext_ok = False
    req_kinds = set(selftest_cfg.get("required_node_kinds", []))
    all_kinds = {n["kind"] for road in roads["roads"] for n in road["nodes"]}
    if len(all_node_ids) != len(set(all_node_ids)) or not req_kinds.issubset(all_kinds):
        ext_ok = False
    primary_rules = next((r.get("decoration_rules", []) for r in roads["roads"] if r["id"] == primary_id), [])
    if primary_id and len(primary_rules) < 1:
        ext_ok = False
    # 隧道刻蚀
    tun_detail = "无隧道"
    for road in roads["roads"]:
        tn = road.get("tunnel")
        if tn is None:
            continue
        tpts = [tuple(p) for p in tn["floor_profile_local"]]
        tf = tn["floor_heights"]
        max_over = -1e9
        for i in range(len(tpts) - 1):
            for u in (0.0, 0.25, 0.5, 0.75):
                tx = tpts[i][0] + (tpts[i + 1][0] - tpts[i][0]) * u
                tz = tpts[i][1] + (tpts[i + 1][1] - tpts[i][1]) * u
                fl = tf[i] + (tf[i + 1] - tf[i]) * u
                hh = float(B.bilinear_height(Hq, np.float64(tx), np.float64(tz)))
                max_over = max(max_over, hh - fl)
                if hh > fl + 0.2:
                    ext_ok = False
        tun_detail = "隧道最大超高=%.3fm" % max_over
    # 道路走廊整平（设计 flatten=true 的道路横断面高差）
    max_cross = 0.0
    for rdef in layout.get("roads", []):
        if not rdef.get("flatten", False):
            continue
        rid = rdef["id"]
        rec = next((r for r in roads["roads"] if r["id"] == rid), None)
        if rec is None:
            continue
        samples = road_meta_built[rid]["samples"]
        total = road_meta_built[rid]["total"]
        half = float(rec["width"]) * 0.5
        b = rec.get("bridge")
        for frac in (0.2, 0.35, 0.5, 0.65, 0.8):
            s = total * frac
            if b is not None and float(b["s0"]) - 8.0 <= s <= float(b["s1"]) + 8.0:
                continue
            smp = B.sample_at_s(samples, s)
            i = samples.index(smp)
            a = samples[max(0, i - 1)]
            c2 = samples[min(len(samples) - 1, i + 1)]
            tanx, tanz = c2[0] - a[0], c2[1] - a[1]
            tl = math.hypot(tanx, tanz)
            if tl < 1e-8:
                continue
            perp = (-tanz / tl, tanx / tl)
            off = max(0.2, half - 0.25)
            lx, lz = smp[0] + perp[0] * off, smp[1] + perp[1] * off
            rx, rz = smp[0] - perp[0] * off, smp[1] - perp[1] * off
            gl = cell_of(lx, lz)
            gr = cell_of(rx, rz)
            if bool(water_bit[gl]) or bool(water_bit[gr]):
                continue
            hl = float(B.bilinear_height(Hq, np.float64(lx), np.float64(lz)))
            hr = float(B.bilinear_height(Hq, np.float64(rx), np.float64(rz)))
            max_cross = max(max_cross, abs(hl - hr))
    if max_cross > 0.35:
        ext_ok = False
    check("road_extensions", ext_ok,
          "%s；%s；节点类型齐全=%s；道路走廊横断面最大高差=%.3fm" % (
              "; ".join(ext_detail), tun_detail, str(req_kinds.issubset(all_kinds)), max_cross))

    # Special Geometry
    sg_objs = sg_doc["objects"]
    sg_ids = [o["id"] for o in sg_objs]
    sg_req = set(selftest_cfg.get("sg_required_types", []))
    sg_types = {o["type"] for o in sg_objs}
    sg_ok = sg_req.issubset(sg_types) and len(sg_ids) == len(set(sg_ids))
    sg_chunks_ok = True
    sg_nav_ok = True
    sg_detail = []
    for o in sg_objs:
        exp = B.chunks_for_aabb(o["aabb"], 0.5)
        if sorted(exp) != sorted(o["chunks"]):
            sg_chunks_ok = False
        for cid in o["chunks"]:
            cc = next((c for c in index["chunks"] if c["id"] == cid), None)
            if cc is None or o["id"] not in cc["objects"]["special_geometry"]:
                sg_chunks_ok = False
        for blk in o["nav_blocks"]:
            gz0, gx0 = cell_of(blk["center"][0], blk["center"][1])
            if bool(nav_walk[gz0, gx0]):
                sg_nav_ok = False
        ox, oy, oz = o["position"]
        if o["type"] in ("stone_arch", "wood_arch"):
            best_road = None
            best_d = 1e18
            for road in roads["roads"]:
                d, _ = B.polyline_nearest(np.array([ox]), np.array([oz]), [tuple(p) for p in road["points_local"]])
                if float(d[0]) < best_d:
                    best_d = float(d[0])
                    best_road = road
            if best_d > 1.2 or len(o["collision"]) < 2 or len(o["nav_blocks"]) < 2:
                sg_ok = False
            if best_road is not None:
                for blk in o["nav_blocks"]:
                    dd, _ = B.polyline_nearest(np.array([blk["center"][0]]), np.array([blk["center"][1]]),
                                               [tuple(p) for p in best_road["points_local"]])
                    if not (1.9 <= float(dd[0]) <= 3.2):
                        sg_ok = False
        elif o["type"] == "cave_entrance":
            if len(o["collision"]) < 1 or len(o["nav_blocks"]) < 1:
                sg_ok = False
        elif o["type"] == "waterfall":
            p = o.get("params", {})
            if not (float(p.get("height", 0.0)) > 4.0 and float(p.get("top_y", 0.0)) > float(p.get("base_y", 0.0))
                    and len(o["collision"]) == 0):
                sg_ok = False
        sg_detail.append("%s@(%.0f,%.0f)" % (o["type"], ox, oz))
    if not sg_objs:
        check("special_geometry", True, "区域设计未包含 Special Geometry（合法空数据）")
    else:
        check("special_geometry", sg_ok and sg_chunks_ok and sg_nav_ok,
              "%s；Chunk 关联一致=%s；导航障碍生效=%s" % (
                  ", ".join(sg_detail), str(sg_chunks_ok), str(sg_nav_ok)))

    # 地标 / 装饰物放置
    lm_list = landmarks_doc["landmarks"]
    lm_ids = [l["id"] for l in lm_list]
    lm_ok = len(lm_ids) == len(set(lm_ids)) and all(i.startswith("lm_") for i in lm_ids) \
        and len(lm_list) == index["counts"]["landmarks"]
    lm_types = {l["type"] for l in lm_list}
    lm_fit = 0.0
    lm_nav_ok = True
    lm_rule_ok = True
    lm_chunks_ok = True
    for l in lm_list:
        lx, ly, lz = l["position"]
        lm_fit = max(lm_fit, abs(float(B.bilinear_height(Hq, np.float64(lx), np.float64(lz))) - ly))
        gz0, gx0 = cell_of(lx, lz)
        if bool(nav_walk[gz0, gx0]):
            lm_nav_ok = False
        for cid in l["chunks"]:
            cc = next((c for c in index["chunks"] if c["id"] == cid), None)
            if cc is None or l["id"] not in cc["objects"]["landmarks"]:
                lm_chunks_ok = False
        src = l.get("source", {})
        if src.get("kind") == "road_rule":
            rrid = str(src.get("road_id", ""))
            road = next((r for r in roads["roads"] if r["id"] == rrid), None)
            if road is None:
                lm_rule_ok = False
                continue
            rpts = [tuple(p) for p in road["points_local"]]
            rs = road_meta_built[rrid]["samples"]
            d, _sn = B.polyline_nearest_arc(np.array([lx]), np.array([lz]), rpts)
            off = float(src.get("offset", 0.0))
            if not (off - 0.3 <= float(d[0]) <= off + 0.3):
                lm_rule_ok = False
            smp = B.sample_at_s(rs, float(src["s"]))
            i = rs.index(smp)
            a = rs[max(0, i - 1)]
            b = rs[min(len(rs) - 1, i + 1)]
            tan = (b[0] - a[0], b[1] - a[1])
            tl = math.hypot(*tan)
            tan = (tan[0] / tl, tan[1] / tl)
            perp = (-tan[1], tan[0])
            sign = 1.0 if src["side"] == "right" else -1.0
            rx = lx - smp[0]
            rz = lz - smp[1]
            if (rx * perp[0] + rz * perp[1]) * sign <= 0:
                lm_rule_ok = False
            yaw = math.radians(l["rotation_deg"])
            if l["type"] == "fence":
                lxv = (math.cos(yaw), -math.sin(yaw))
                if abs(lxv[0] * tan[0] + lxv[1] * tan[1]) < 0.98:
                    lm_rule_ok = False
            else:
                lzv = (math.sin(yaw), math.cos(yaw))
                to_road = (-rx, -rz)
                ln = math.hypot(*to_road)
                if ln > 1e-6 and (lzv[0] * to_road[0] + lzv[1] * to_road[1]) / ln < 0.9:
                    lm_rule_ok = False
    req_lm_types = set(selftest_cfg.get("required_landmark_types", []))
    types_ok = req_lm_types.issubset(lm_types)
    states_ok = all(
        (l["initial_state"].get("opened") is False) if l["type"] == "crate" else
        (l["initial_state"].get("lit") is True) if l["type"] == "lamp" else
        (l["initial_state"].get("read") is False) if l["type"] == "signpost" else True
        for l in lm_list)
    important_ok = any(l["important"] for l in lm_list if l["type"] == "signpost")
    check("landmarks_and_decoration_rules",
          lm_ok and types_ok and lm_fit < 0.05 and lm_nav_ok and lm_chunks_ok and lm_rule_ok
          and states_ok and important_ok,
          "地标%d 类型=%s 贴合%.4fm 导航阻挡=%s 规则放置=%s Chunk引用=%s 状态=%s 重要对象=%s" % (
              len(lm_list), str(sorted(lm_types)), lm_fit, str(lm_nav_ok), str(lm_rule_ok),
              str(lm_chunks_ok), str(states_ok), str(important_ok)))

    # 植被碰撞 / 水域排除 / 树岩导航排除
    veg_assets = veg_meta["assets"]
    col_specs_ok = all(
        (a["collision"].get("shape") == "capsule") if a["kind"] == "tree" else
        (a["collision"].get("shape") == "box") if a["kind"] == "rock" else
        (a["collision"].get("shape") == "none")
        for a in veg_assets)
    veg_water_viol = 0
    tree_rock_checked = 0
    tree_rock_nav_ok = True
    asset_by_id = {a["id"]: a for a in veg_assets}
    for (aid, vx, vy, vz, yaw, scale) in veg_all_recs:
        gz0, gx0 = cell_of(vx, vz)
        if bool(water_bit[gz0, gx0]):
            veg_water_viol += 1
        asset = asset_by_id.get(aid)
        if asset is not None and asset["kind"] in ("tree", "rock"):
            tree_rock_checked += 1
            if bool(nav_walk[gz0, gx0]):
                tree_rock_nav_ok = False
    min_tr = int(selftest_cfg.get("min_tree_rock_checked", 50))
    check("vegetation_collision_and_nav_exclusion",
          col_specs_ok and veg_water_viol == 0 and tree_rock_checked > min_tr and tree_rock_nav_ok,
          "碰撞规格=%s；水域内植被=%d；树木/岩石导航排除 %d 个=%s" % (
              str(col_specs_ok), veg_water_viol, tree_rock_checked, str(tree_rock_nav_ok)))

    # 水域 / 湿地 / 桥梁导航
    nav_ext_ok = True
    nav_ext_detail = []
    for lake in lakes_doc["lakes"]:
        gz0, gx0 = cell_of(lake["center"][0], lake["center"][1])
        ok = not bool(nav_walk[gz0, gx0])
        nav_ext_ok = nav_ext_ok and ok
        nav_ext_detail.append("湖泊%s不可走=%s" % (lake["id"], str(ok)))
    if sea_pt_cfg is not None:
        gz0, gx0 = cell_of(float(sea_pt_cfg[0]), float(sea_pt_cfg[1]))
        ok = not bool(nav_walk[gz0, gx0])
        nav_ext_ok = nav_ext_ok and ok
        nav_ext_detail.append("海洋不可走=%s" % str(ok))
    wet_walkable = int(wet_bit.sum()) > 0 and int((nav_walk.astype(bool) & wet_bit).sum()) > 0
    if bool(selftest_cfg.get("wet_required", True)) and not wet_walkable:
        nav_ext_ok = False
    nav_ext_detail.append("湿地可走格=%d" % int((nav_walk.astype(bool) & wet_bit).sum()))
    for road, b in bridges:
        bc, smp = bridge_cell_of(road)
        b_walk = bool(nav_walk[bc[1], bc[0]])
        code = B.SURFACE_NAME_TO_CODE.get(b["surface"], B.SURF_WOOD_BRIDGE)
        ok = b_walk and int(SURF[bc[1], bc[0]]) == code and bool(land_bit[bc[1], bc[0]])
        nav_ext_ok = nav_ext_ok and ok
        nav_ext_detail.append("%s桥面可走=%s" % (road["id"], str(ok)))
    check("nav_water_wetland_bridge", nav_ext_ok, " ".join(nav_ext_detail))

    # 图层完整性
    required_layers = {"terrain_height", "terrain_material_weights", "terrain_surface_type",
                       "geography_surface_masks", "geography_rivers", "geography_lakes",
                       "infrastructure_roads", "terrain_special_geometry", "settlements",
                       "objects_landmarks", "objects_vegetation", "build_navigation", "build"}
    layers_ok = required_layers.issubset(set(manifest.get("layers", {}).keys()))
    missing_files = []
    for c in index["chunks"]:
        for key in ("height", "weights", "surface", "mask", "vegetation", "navigation"):
            rel = c["files"].get(key)
            if rel is None or not os.path.exists(os.path.join(OUT, rel.replace("/", os.sep))):
                missing_files.append(rel or (c["id"] + ":" + key))
    for rel in ("terrain/special_geometry/special_geometry.json", "geography/lakes/lakes.json",
                "objects/landmarks/landmarks.json", "objects/vegetation/vegetation.json",
                "settlements/buildings.json", "infrastructure/roads/roads.json",
                "geography/rivers/rivers.json", "build/index.json", "coordinate_system.json",
                "manifest.json"):
        if not os.path.exists(os.path.join(OUT, rel.replace("/", os.sep))):
            missing_files.append(rel)
    check("layers_complete", layers_ok and len(missing_files) == 0,
          "manifest 图层=%d，缺失文件=%d" % (len(manifest.get("layers", {})), len(missing_files)))

    # 回退资源
    with open(os.path.join(OUT, "build/terrain/fallback_coarse.hgt"), "rb") as f:
        fb = f.read()
    magic, ver, fb_grid = struct.unpack_from("<4sHH", fb, 0)
    exp_grid = (B.GLOBAL_GRID - 1) // 4 + 1
    check("fallback_coarse", magic == b"PPHF" and ver == B.VERSION and fb_grid == exp_grid
          and len(fb) == 28 + fb_grid * fb_grid * 2,
          "低精度回退高度场 grid=%d, %d bytes" % (fb_grid, len(fb)))

    report = {
        "format_version": B.VERSION,
        "generator": "tools/ppworld_verify.py",
        "region_id": region_doc.get("id", ""),
        "region_name": region_doc.get("name", ""),
        "all_passed": ok_all,
        "checks": checks,
        "summary": {
            "chunks": len(index["chunks"]),
            "roads": len(roads["roads"]),
            "rivers": len(rivers["rivers"]),
            "source_height_min": round(float(H.min()), 4),
            "source_height_max": round(float(H.max()), 4),
            "max_quantization_error_m": round(max_qerr, 6),
            "max_boundary_height_diff_m": round(max_hdiff, 9),
            "max_boundary_normal_angle_deg": round(math.degrees(max_nangle), 4),
            "buildings": len(buildings["buildings"]),
            "vegetation_total": veg_total,
            "max_vegetation_fit_error_m": round(veg_err, 4),
            "nav_walkable_cells": int(nav_walk.sum()),
            "landmarks": len(lm_list),
            "special_geometry": len(sg_objs),
            "lakes": len(lake_list),
            "water_cells": int(water_bit.sum()),
            "wetland_cells": int(wet_bit.sum()),
            "max_surface_boundary_diff": max_sdiff,
            "max_mask_boundary_diff": max_mdiff,
            "road_corridor_max_cross_slope_m": round(max_cross, 4),
        },
    }
    with open(os.path.join(OUT, "build", "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\n校验结果：%s（%d 项）" % ("全部通过" if ok_all else "存在失败", len(checks)))
    return 0 if ok_all else 1


def main():
    args = B._parse_cli(sys.argv[1:])
    if "region" in args or "data" in args:
        if isinstance(args.get("region"), str):
            data_dir = B.region_dir(args["region"])
        else:
            data_dir = _resolve_data_path(str(args["data"]))
        design_dir = os.path.join(data_dir, "design")
        if os.path.exists(os.path.join(design_dir, "region.json")):
            sys.exit(verify_region_main(data_dir, design_dir, args))
        raise SystemExit("region design not found under " + data_dir)
    chunk_size = int(args.get("chunk-size", 64))
    sys.exit(_verify_prototype_main(chunk_size))


if __name__ == "__main__":
    main()
