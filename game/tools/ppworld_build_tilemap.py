# -*- coding: utf-8 -*-
"""传统 RPG 图块地图 → PPWorld V2 运行时数据构建器

读取区域设计目录下的 region.json + tilemap.json（例如 kanto_south），
按 1 格 = 1m 的规则网格生成 PPWorld V2 数据层（高度/权重/地表/掩码/导航/
植被/地标/建筑/Special Geometry/湖泊），输出到区域目录。

图块字符：
  g 草地  : 土路  , 高草  f 花丛  T 树  L 土坎(单向台阶)  ~ 水面
  B 建筑占地  S 路牌  = 木栅栏

用法：
  python tools/ppworld_build_tilemap.py --region=kanto_south
"""
import hashlib
import json
import math
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGION_ROOT = os.path.join(ROOT, "data", "ppworld_regions")
VERSION = 2
H_MIN = -8.0
H_MAX = 64.0
H_SCALE = (H_MAX - H_MIN) / 65535.0
SURF_NATURAL = 0
SURF_DIRT = 1
SURF_WATER = 9
MASK_LAND = 1
MASK_WATER = 2
MASK_WETLAND = 4
WALKABLE = set("g:,f")


def _hash01(ix, iz, seed):
    h = hashlib.sha256(struct.pack("<iiI", int(ix), int(iz), int(seed))).digest()
    return struct.unpack_from("<I", h, 0)[0] / 4294967296.0


def _sha(b):
    return hashlib.sha256(b).hexdigest()


class Writer:
    def __init__(self, out_dir):
        self.out_dir = out_dir
        self.hashes = {}

    def write(self, rel, data):
        path = os.path.join(self.out_dir, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        h = _sha(data)
        self.hashes[rel] = h
        return h

    def write_json(self, rel, obj):
        data = (json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
        return self.write(rel, data)


def pack_height_tile(cx, cz, cells, grid, heights_q):
    header = struct.pack("<4sHHHHHHffffI", b"PPHT", VERSION, 0, cx, cz, cells, grid,
                         H_MIN, H_MAX, H_MIN, H_SCALE, grid * grid)
    return header + heights_q.astype("<u2").tobytes()


def pack_weight_tile(cx, cz, grid, w_rgba):
    header = struct.pack("<4sHHHHI", b"PPWT", VERSION, cx, cz, grid, grid * grid)
    return header + w_rgba.astype(np.uint8).tobytes()


def pack_surface_tile(cx, cz, grid, surf_u8):
    header = struct.pack("<4sHHHHI", b"PPST", VERSION, cx, cz, grid, grid * grid)
    return header + surf_u8.astype(np.uint8).tobytes()


def pack_mask_tile(cx, cz, grid, mask_u8):
    header = struct.pack("<4sHHHHI", b"PPGM", VERSION, cx, cz, grid, grid * grid)
    return header + mask_u8.astype(np.uint8).tobytes()


def pack_nav_tile(cx, cz, grid, walk_u8, nav_h):
    header = struct.pack("<4sHHHHI", b"PPNV", VERSION, cx, cz, grid, grid * grid)
    return header + walk_u8.astype(np.uint8).tobytes() + nav_h.astype("<f4").tobytes()


def pack_veg_tile(cx, cz, recs):
    header = struct.pack("<4sHHHHI", b"PPVG", VERSION, cx, cz, len(recs), 0)
    body = bytearray()
    for (aid, x, y, z, yaw, scale, variant) in recs:
        body += struct.pack("<HHfffff", aid, variant & 0xFFFF, x, y, z, yaw, scale)
    return header + bytes(body)


def pack_coarse(H):
    stride = 4
    coarse = H[::stride, ::stride]
    grid_x = int(coarse.shape[1])
    count = int(coarse.shape[0] * coarse.shape[1])
    header = struct.pack("<4sHHffffI", b"PPHF", VERSION, grid_x, H_MIN, H_MAX, H_MIN, H_SCALE, count)
    q = np.clip(np.round((coarse - H_MIN) / H_SCALE), 0, 65535).astype("<u2")
    return header + q.tobytes()


def build(region_id):
    region_dir = os.path.join(REGION_ROOT, region_id)
    design_dir = os.path.join(region_dir, "design")
    with open(os.path.join(design_dir, "region.json"), "r", encoding="utf-8") as f:
        region_doc = json.load(f)
    with open(os.path.join(design_dir, "tilemap.json"), "r", encoding="utf-8") as f:
        tm = json.load(f)

    W = int(tm["width"])
    H = int(tm["height"])
    tile = float(tm.get("tile_size_m", 1.0))
    min_x, min_z = [float(v) for v in tm["world_min"]]
    max_x, max_z = [float(v) for v in tm["world_max"]]
    chunk = int(tm.get("chunk_size", 12))
    cells = chunk
    grid = cells + 1
    nch_x = int(round((max_x - min_x) / chunk))
    nch_z = int(round((max_z - min_z) / chunk))
    ground_y = float(tm.get("ground_y", 4.0))
    rows = tm["rows"]
    assert len(rows) == H and all(len(r) == W for r in rows), "tilemap rows invalid"
    assert abs((max_x - min_x) - W * tile) < 1e-6 and abs((max_z - min_z) - H * tile) < 1e-6

    def tile_char(cx, cz):
        if 0 <= cx < W and 0 <= cz < H:
            return rows[cz][cx]
        return "T"

    def tile_center(cx, cz):
        return min_x + (cx + 0.5) * tile, min_z + (cz + 0.5) * tile

    def world_to_chunk(x, z):
        return (int(math.floor((x - min_x) / chunk)), int(math.floor((z - min_z) / chunk)))

    # ---- 高度场：平地 + 池塘下凹 ----
    Hgrid = np.full((H * cells + 1, W * cells + 1), ground_y, dtype=np.float64)
    pond_cells = [(x, y) for y in range(H) for x in range(W) if rows[y][x] == "~"]
    pond_level = ground_y - 0.45
    for (x, y) in pond_cells:
        for iz in range(y, y + 2):
            for ix in range(x, x + 2):
                Hgrid[iz, ix] = pond_level - 0.55
    q_all = np.clip(np.round((Hgrid - H_MIN) / H_SCALE), 0, 65535).astype(np.uint16)
    Hq = H_MIN + q_all.astype(np.float64) * H_SCALE

    def height_at(wx, wz):
        fx = max(0.0, min((wx - min_x) / tile, W - 0.0001))
        fz = max(0.0, min((wz - min_z) / tile, H - 0.0001))
        ix = int(math.floor(fx))
        iz = int(math.floor(fz))
        tx = fx - ix
        tz = fz - iz
        h00 = Hq[iz, ix]
        h10 = Hq[iz, ix + 1]
        h01 = Hq[iz + 1, ix]
        h11 = Hq[iz + 1, ix + 1]
        return float((h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz)

    # ---- 权重 / 地表 / 掩码（cell_layers=true：按格索引）----
    weights = np.zeros((Hgrid.shape[0], Hgrid.shape[1], 4), dtype=np.uint8)
    weights[:, :, 0] = 255  # grass
    surf = np.zeros(Hgrid.shape, dtype=np.uint8)
    mask = np.full(Hgrid.shape, MASK_LAND, dtype=np.uint8)
    for y in range(H):
        for x in range(W):
            ch = rows[y][x]
            if ch == ":":
                surf[y, x] = SURF_DIRT
                weights[y, x] = (0, 255, 0, 0)
            elif ch == "~":
                surf[y, x] = SURF_WATER
                mask[y, x] = MASK_WATER
            else:
                surf[y, x] = SURF_NATURAL
                mask[y, x] = MASK_LAND
    # 边界样本沿用相邻格
    surf[H, :] = surf[H - 1, :]
    surf[:, W] = surf[:, W - 1]
    mask[H, :] = mask[H - 1, :]
    mask[:, W] = mask[:, W - 1]
    weights[H, :] = weights[H - 1, :]
    weights[:, W] = weights[:, W - 1]

    # ---- 湖泊 ----
    lakes = []
    if pond_cells:
        pxs = [c[0] for c in pond_cells]
        pys = [c[1] for c in pond_cells]
        x0 = min_x + min(pxs) * tile
        x1 = min_x + (max(pxs) + 1) * tile
        z0 = min_z + min(pys) * tile
        z1 = min_z + (max(pys) + 1) * tile
        cxw = (x0 + x1) * 0.5
        czw = (z0 + z1) * 0.5
        poly = [[round(x0, 3), round(z0, 3)], [round(x1, 3), round(z0, 3)],
                [round(x1, 3), round(z1, 3)], [round(x0, 3), round(z1, 3)]]
        pond_chunks = sorted({world_to_chunk(px, pz) for px in (x0 + 0.01, x1 - 0.01)
                              for pz in (z0 + 0.01, z1 - 0.01)})
        lakes.append({
            "id": "pond_pallet", "name": "真新镇池塘", "kind": "lake",
            "center": [round(cxw, 3), round(czw, 3)],
            "depth": 0.55, "water_level": round(ground_y - 0.45, 3),
            "area_m2": round((x1 - x0) * (z1 - z0), 1),
            "polygon_local": poly,
            "polygon_geo": [[86.0, 31.0]] * 4,
            "chunks": ["c_%d_%d" % c for c in pond_chunks],
        })

    # ---- 植被 ----
    veg_records = {}
    tree_assets = [0, 1, 2, 3]
    tree_count = 0
    tall_count = 0
    flower_count = 0
    for y in range(H):
        for x in range(W):
            ch = rows[y][x]
            wx, wz = tile_center(x, y)
            wy = height_at(wx, wz)
            recs = None
            if ch == "T":
                # 树墙按棋盘格布置实例（碰撞/导航仍按整格阻挡），避免 1m 格距下树冠过度堆叠
                if (x + y) % 2 == 0:
                    aid = tree_assets[int(_hash01(x, y, 11) * len(tree_assets)) % len(tree_assets)]
                    scale = 0.20 + _hash01(x, y, 12) * 0.08
                    yaw = _hash01(x, y, 13) * math.tau
                    variant = int(_hash01(x, y, 14) * 4)
                    recs = (aid, round(wx, 3), round(wy, 3), round(wz, 3), round(yaw, 4), round(scale, 3), variant)
                    tree_count += 1
            elif ch == ",":
                aid = 4
                scale = 0.40 + _hash01(x, y, 21) * 0.16
                yaw = _hash01(x, y, 22) * math.tau
                variant = int(_hash01(x, y, 23) * 4)
                recs = (aid, round(wx, 3), round(wy, 3), round(wz, 3), round(yaw, 4), round(scale, 3), variant)
                tall_count += 1
            elif ch == "f":
                aid = 7
                scale = 0.24 + _hash01(x, y, 31) * 0.10
                yaw = _hash01(x, y, 32) * math.tau
                variant = int(_hash01(x, y, 33) * 4)
                recs = (aid, round(wx, 3), round(wy, 3), round(wz, 3), round(yaw, 4), round(scale, 3), variant)
                flower_count += 1
            if recs is not None:
                c = world_to_chunk(wx, wz)
                veg_records.setdefault(c, []).append(recs)

    # ---- 地标（路牌 + 木栅栏）----
    landmarks = []

    def add_landmark(rec):
        landmarks.append(rec)

    for s in tm.get("signs", []):
        x, z = tile_center(int(s["col"]), int(s["row"]))
        y = ground_y
        lid = str(s["id"])
        add_landmark({
            "id": lid, "name": s.get("name", "路牌"), "type": "signpost",
            "kind": "static", "interactive": True, "solid": True,
            "important": bool(s.get("important", False)),
            "text": s.get("text", ""), "initial_state": {"read": False},
            "position": [round(x, 3), round(y, 3), round(z, 3)], "rotation_deg": 0.0,
            "aabb": [round(x - 0.6, 3), round(y, 3), round(z - 0.25, 3),
                     round(x + 0.6, 3), round(y + 2.0, 3), round(z + 0.25, 3)],
            "collision": {"shape": "box", "size": [0.32, 1.9, 0.28], "offset": [0.0, 0.95, 0.0]},
            "nav_block": {"center": [round(x, 3), round(z, 3)], "half": [0.4, 0.4], "yaw_deg": 0.0},
        })
    fence_idx = 0
    for y in range(H):
        x = 0
        while x < W:
            if rows[y][x] != "=":
                x += 1
                continue
            x0 = x
            while x < W and rows[y][x] == "=":
                x += 1
            x1 = x
            length = (x1 - x0) * tile
            n = max(1, int(round(length / 2.0)))
            seg = length / n
            z = min_z + (y + 0.5) * tile
            for k in range(n):
                cx = min_x + x0 * tile + (k + 0.5) * seg
                lid = "lm_fence_r%d_%d_%d" % (y, x0, k)
                add_landmark({
                    "id": lid, "name": "木栅栏", "type": "fence",
                    "kind": "fence_run", "interactive": False, "solid": True, "important": False,
                    "initial_state": {},
                    "position": [round(cx, 3), round(ground_y, 3), round(z, 3)], "rotation_deg": 0.0,
                    "aabb": [round(cx - seg * 0.5, 3), round(ground_y, 3), round(z - 0.12, 3),
                             round(cx + seg * 0.5, 3), round(ground_y + 1.0, 3), round(z + 0.12, 3)],
                    "collision": {"shape": "box", "size": [round(seg, 3), 1.0, 0.16], "offset": [0.0, 0.5, 0.0]},
                    "nav_block": {"center": [round(cx, 3), round(z, 3)], "half": [round(seg * 0.5, 3), 0.2], "yaw_deg": 0.0},
                })
                fence_idx += 1

    # ---- Special Geometry：土坎（按连续段合并）----
    sg_objs = []
    for y in range(H):
        x = 0
        while x < W:
            if rows[y][x] != "L":
                x += 1
                continue
            x0 = x
            while x < W and rows[y][x] == "L":
                x += 1
            x1 = x
            length = (x1 - x0) * tile
            cx = min_x + (x0 + x1) * 0.5 * tile
            cz = min_z + (y + 0.5) * tile
            h = 0.42
            depth = 0.9
            sg_objs.append({
                "id": "sg_ledge_r%d_%d" % (y, x0), "name": "土坎", "type": "ledge",
                "interactive": False, "important": False, "rotation_deg": 0.0,
                "position": [round(cx, 3), round(ground_y, 3), round(cz, 3)],
                "params": {"length": round(length, 3), "height": h, "depth": depth},
                "aabb": [round(cx - length * 0.5, 3), round(ground_y, 3), round(cz - depth * 0.5, 3),
                         round(cx + length * 0.5, 3), round(ground_y + h, 3), round(cz + depth * 0.5, 3)],
                "collision": [{"shape": "box", "center": [round(cx, 3), round(ground_y + h * 0.5, 3), round(cz, 3)],
                               "size": [round(length, 3), h, depth], "yaw_deg": 0.0}],
                "nav_blocks": [{"center": [round(cx, 3), round(cz, 3)],
                                "half": [round(length * 0.5, 3), round(depth * 0.5, 3)], "yaw_deg": 0.0}],
            })

    # ---- 建筑 ----
    buildings = []
    for b in tm.get("buildings", []):
        w = float(b["w"])
        d = float(b["d"])
        x = min_x + (float(b["col"]) + w * 0.5) * tile
        z = min_z + (float(b["row"]) + d * 0.5) * tile
        style = int(b.get("style", 0))
        buildings.append({
            "id": str(b["id"]), "name": b.get("name", str(b["id"])),
            "resource_id": "building_style_%d" % style, "style": style,
            "position": [round(x, 3), round(ground_y, 3), round(z, 3)],
            "rotation_deg": 0.0, "size": [w, d],
            "door_offset": float(b.get("door_offset", 0.0)),
        })

    # ---- 分块写入 ----
    out_dir = region_dir
    w = Writer(out_dir)
    chunk_files = {}
    for cz in range(nch_z):
        for cx in range(nch_x):
            cid = "c_%d_%d" % (cx, cz)
            r0 = cz * cells
            c0 = cx * cells
            hs = q_all[r0:r0 + grid, c0:c0 + grid]
            wgt = weights[r0:r0 + grid, c0:c0 + grid, :]
            srf = surf[r0:r0 + grid, c0:c0 + grid]
            msk = mask[r0:r0 + grid, c0:c0 + grid]
            h_rel = "terrain/height/%s.hgt" % cid
            w_rel = "terrain/material_weights/%s.wgt" % cid
            s_rel = "terrain/surface_type/%s.srf" % cid
            m_rel = "geography/surface_masks/%s.msk" % cid
            hh = w.write(h_rel, pack_height_tile(cx, cz, cells, grid, hs))
            wh = w.write(w_rel, pack_weight_tile(cx, cz, grid, wgt))
            sh = w.write(s_rel, pack_surface_tile(cx, cz, grid, srf))
            mh = w.write(m_rel, pack_mask_tile(cx, cz, grid, msk))
            # 导航：cell 模式，walk[j*grid+i] 对应局部格 (i,j)
            walk = np.zeros((grid, grid), dtype=np.uint8)
            walkable_cnt = 0
            water_cnt = 0
            veg_cnt = 0
            for j in range(cells):
                for i in range(cells):
                    ch = rows[r0 + j][c0 + i]
                    if ch in WALKABLE:
                        walk[j, i] = 1
                        walkable_cnt += 1
                    if ch == "~":
                        water_cnt += 1
            nav_h = Hq[r0:r0 + grid, c0:c0 + grid]
            n_rel = "build/navigation/%s.nav" % cid
            nh = w.write(n_rel, pack_nav_tile(cx, cz, grid, walk, nav_h))
            recs = veg_records.get((cx, cz), [])
            v_rel = "objects/vegetation/%s.veg" % cid
            vh = w.write(v_rel, pack_veg_tile(cx, cz, recs))
            veg_cnt = len(recs)
            hmin = float(Hq[r0:r0 + grid, c0:c0 + grid].min())
            hmax = float(Hq[r0:r0 + grid, c0:c0 + grid].max())
            chunk_files[(cx, cz)] = {
                "id": cid, "cx": cx, "cz": cz,
                "origin": [min_x + cx * chunk, min_z + cz * chunk],
                "height": h_rel, "weights": w_rel, "surface": s_rel, "mask": m_rel,
                "navigation": n_rel, "vegetation": v_rel,
                "hashes": {"height": hh, "weights": wh, "surface": sh, "mask": mh,
                           "navigation": nh, "vegetation": vh},
                "height_min": round(hmin, 4), "height_max": round(hmax, 4),
                "nav_walkable": walkable_cnt, "water_cells": water_cnt, "wetland_cells": 0,
                "vegetation_count": veg_cnt,
            }

    fb_hash = w.write("build/terrain/fallback_coarse.hgt", pack_coarse(Hq))

    # ---- 对象与分块引用 ----
    def chunks_for_aabb(aabb):
        x0, z0, x1, z1 = float(aabb[0]), float(aabb[2]), float(aabb[3]), float(aabb[5])
        cx0 = max(0, min(nch_x - 1, int(math.floor((x0 - min_x) / chunk))))
        cx1 = max(0, min(nch_x - 1, int(math.floor((x1 - 1e-4 - min_x) / chunk))))
        cz0 = max(0, min(nch_z - 1, int(math.floor((z0 - min_z) / chunk))))
        cz1 = max(0, min(nch_z - 1, int(math.floor((z1 - 1e-4 - min_z) / chunk))))
        return ["c_%d_%d" % (cx, cz) for cz in range(cz0, cz1 + 1) for cx in range(cx0, cx1 + 1)]

    lm_by_chunk = {}
    for rec in landmarks:
        rec["chunks"] = chunks_for_aabb(rec["aabb"])
        for cid in rec["chunks"]:
            lm_by_chunk.setdefault(cid, []).append(rec["id"])
    sg_by_chunk = {}
    for rec in sg_objs:
        rec["chunks"] = chunks_for_aabb(rec["aabb"])
        for cid in rec["chunks"]:
            sg_by_chunk.setdefault(cid, []).append(rec["id"])
    lake_by_chunk = {}
    for lk in lakes:
        for cid in lk["chunks"]:
            lake_by_chunk.setdefault(cid, []).append(lk["id"])

    # ---- 植被资产表（沿用现有 GLB 资产）----
    old_veg = os.path.join(REGION_ROOT, "pallet_town", "objects", "vegetation", "vegetation.json")
    with open(old_veg, "r", encoding="utf-8") as f:
        veg_doc = json.load(f)
    counts_by_name = {"tree_island_a": 0, "tree_island_b": 0, "tree_fir": 0, "tree_jacaranda": 0,
                      "fern": tall_count, "shrub_a": 0, "grass_clump_a": 0, "flower_clump": flower_count,
                      "boulder": 0, "rock_moss": 0}
    # tree 具体分配计数
    for y in range(H):
        for x in range(W):
            if rows[y][x] == "T" and (x + y) % 2 == 0:
                aid = tree_assets[int(_hash01(x, y, 11) * len(tree_assets)) % len(tree_assets)]
                names = ["tree_island_a", "tree_island_b", "tree_fir", "tree_jacaranda"]
                counts_by_name[names[aid]] += 1
    for a in veg_doc.get("assets", []):
        a["count"] = int(counts_by_name.get(a["name"], 0))
    w.write_json("objects/vegetation/vegetation.json", veg_doc)

    bld_doc = {"buildings": buildings}
    roads_doc = {"format_version": VERSION, "roads": []}
    rivers_doc = {"format_version": VERSION, "rivers": []}
    lm_doc = {"format_version": VERSION,
              "id_rule": "稳定唯一 ID；路牌 lm_sign_*，栅栏 lm_fence_*", "landmarks": landmarks}
    sg_doc = {"format_version": VERSION, "note": "传统 RPG 图块地图土坎", "objects": sg_objs}
    lakes_doc = {"format_version": VERSION, "sea_level": 0.0, "lakes": lakes,
                 "ocean": {"id": "ocean_south", "name": "南侧海洋", "sea_level": 0.0, "chunks": [],
                           "note": "本地图无海洋"}}

    bld_hash = w.write_json("settlements/buildings.json", bld_doc)
    roads_hash = w.write_json("infrastructure/roads/roads.json", roads_doc)
    rivers_hash = w.write_json("geography/rivers/rivers.json", rivers_doc)
    lm_hash = w.write_json("objects/landmarks/landmarks.json", lm_doc)
    sg_hash = w.write_json("terrain/special_geometry/special_geometry.json", sg_doc)
    lakes_hash = w.write_json("geography/lakes/lakes.json", lakes_doc)

    # ---- index / manifest / coordinate_system ----
    chunks_index = []
    for cz in range(nch_z):
        for cx in range(nch_x):
            m = chunk_files[(cx, cz)]
            cid = m["id"]
            chunks_index.append({
                "id": cid, "cx": cx, "cz": cz, "origin": m["origin"], "size": chunk,
                "lods": [1, 2, 4],
                "files": {"height": m["height"], "weights": m["weights"], "surface": m["surface"],
                          "mask": m["mask"], "vegetation": m["vegetation"], "navigation": m["navigation"]},
                "hashes": m["hashes"],
                "height_min": m["height_min"], "height_max": m["height_max"],
                "vegetation_count": m["vegetation_count"], "nav_walkable": m["nav_walkable"],
                "water_cells": m["water_cells"], "wetland_cells": 0,
                "collision": {"terrain": "heightmap", "buildings": "box", "vegetation": "capsule/box",
                              "landmarks": "box", "special_geometry": "box", "water": "query"},
                "objects": {"roads": [], "rivers": [], "lakes": lake_by_chunk.get(cid, []),
                            "landmarks": lm_by_chunk.get(cid, []),
                            "special_geometry": sg_by_chunk.get(cid, [])},
            })

    region_meta = {
        "id": region_doc["id"], "name": region_doc["name"],
        "title": region_doc.get("title", region_doc["name"]),
        "default_zone": region_doc.get("default_zone", region_doc["name"]),
        "spawn": region_doc.get("spawn", {"x": 0.0, "z": 0.0}),
        "zones": region_doc.get("zones", []),
        "poi": region_doc.get("poi", []),
        "style": region_doc.get("style", {}),
        "selftest": region_doc.get("selftest", {}),
        "design": {"region": "design/region.json", "tilemap": "design/tilemap.json"},
    }
    fb_grid_x = (W + 1 - 1) // 4 + 1
    fb_grid_z = (H + 1 - 1) // 4 + 1
    index = {
        "format_version": VERSION,
        "generator": {"tool": "tools/ppworld_build_tilemap.py", "version": "1.0-tilemap"},
        "region": region_meta,
        "world": {
            "chunk_size": chunk, "chunk_cells": cells, "grid": grid, "sample_spacing": tile,
            "chunks_x": nch_x, "chunks_z": nch_z,
            "world_min": [min_x, min_z], "world_max": [max_x, max_z], "sea_level": 0.0,
            "height_encoding": {"bits": 16, "offset": H_MIN, "scale": H_SCALE,
                                "source_min": round(float(Hq.min()), 4), "source_max": round(float(Hq.max()), 4)},
            "nav_mode": "cell", "cell_layers": True,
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
            "chunks": nch_x * nch_z, "roads": 0, "rivers": 0,
            "buildings": len(buildings), "landmarks": len(landmarks),
            "special_geometry": len(sg_objs), "lakes": len(lakes),
            "vegetation_total": tree_count + tall_count + flower_count,
            "vegetation_by_asset": counts_by_name,
            "water_cells": len(pond_cells), "wetland_cells": 0,
        },
        "chunks": chunks_index,
    }
    w.write_json("build/index.json", index)

    coord_doc = {
        "format_version": VERSION,
        "name": "PPWorld Coordinate System (%s)" % region_doc["name"],
        "region_id": region_doc["id"],
        "planet": {"radius_km": 3200.0, "circumference_km": 20106.193, "deg_meters": 55850.5361},
        "geographic": {"lon_range": [-180.0, 180.0], "lat_range": [-90.0, 90.0], "elevation_unit": "m"},
        "global_projection": {"name": "Equirectangular (Plate Carree)", "blueprint_px_per_degree": 20.0,
                              "blueprint_canvas_px": [7200, 3600],
                              "blueprint_formula": "x=(lon+180)*20; y=(90-lat)*20",
                              "meters_per_degree": 55850.5361,
                              "meters_formula": "gx=(lon+180)*deg_m; gz=(90-lat)*deg_m"},
        "local_projection": {
            "name": "Local tangent-plane equirectangular",
            "origin": {"lon": 86.0, "lat": 31.0},
            "meters_per_degree_lon": 47873.2532, "meters_per_degree_lat": 55850.5361,
            "axes": "+X east, +Z south, +Y up (meters)",
            "formula": "x=(lon-origin_lon)*m_lon; z=(origin_lat-lat)*m_lat; y=elev",
            "inverse_formula": "lon=origin_lon+x/m_lon; lat=origin_lat-z/m_lat",
            "local_bounds": [min_x, min_z, max_x, max_z],
            "note": "传统 RPG 图块地图本地坐标（1 格 = 1m）。",
        },
        "runtime": {
            "coordinate_type": "Godot Vector3 float32", "units": "meters",
            "chunk_size": chunk, "chunk_cells": cells, "sample_spacing": tile,
            "height_quantization": {"bits": 16, "offset": H_MIN, "scale": H_SCALE},
        },
    }
    w.write_json("coordinate_system.json", coord_doc)

    manifest = {
        "format": "PPWorld", "format_version": VERSION,
        "name": "宝可梦星球 PPWorld 区域数据（%s）" % region_doc["name"],
        "region": {
            "id": region_doc["id"], "name": region_doc["name"],
            "title": region_doc.get("title", region_doc["name"]),
            "design": {"region": "design/region.json", "tilemap": "design/tilemap.json"},
            "spawn": region_doc.get("spawn", {}),
            "zones": len(region_doc.get("zones", [])),
        },
        "coordinate_system": "coordinate_system.json", "build_index": "build/index.json",
        "layers": {
            "terrain_height": {"path": "terrain/height/", "chunks": nch_x * nch_z},
            "terrain_material_weights": {"path": "terrain/material_weights/", "chunks": nch_x * nch_z},
            "terrain_surface_type": {"path": "terrain/surface_type/", "chunks": nch_x * nch_z},
            "geography_surface_masks": {"path": "geography/surface_masks/", "chunks": nch_x * nch_z},
            "geography_rivers": {"path": "geography/rivers/rivers.json"},
            "geography_lakes": {"path": "geography/lakes/lakes.json"},
            "infrastructure_roads": {"path": "infrastructure/roads/roads.json"},
            "terrain_special_geometry": {"path": "terrain/special_geometry/special_geometry.json"},
            "settlements": {"path": "settlements/buildings.json"},
            "objects_landmarks": {"path": "objects/landmarks/landmarks.json"},
            "objects_vegetation": {"path": "objects/vegetation/vegetation.json"},
            "build_navigation": {"path": "build/navigation/", "chunks": nch_x * nch_z},
            "build": {"path": "build/"},
        },
        "notes": [
            "传统 RPG 图块地图（1 格 = 1m），真新镇 24x20 + 1 号道路 24x40，合并为 24x60 统一世界。",
            "导航/地表/掩码采用按格索引模式（nav_mode=cell, cell_layers=true）。",
        ],
    }
    w.write_json("manifest.json", manifest)
    print("[tilemap] %s: %dx%d 格，%dx%d 块，树木 %d，高草 %d，花 %d，地标 %d，土坎 %d，建筑 %d" % (
        region_id, W, H, nch_x, nch_z, tree_count, tall_count, flower_count,
        len(landmarks), len(sg_objs), len(buildings)))


if __name__ == "__main__":
    region = "kanto_south"
    for a in sys.argv[1:]:
        if a.startswith("--region="):
            region = a.split("=", 1)[1]
    build(region)
