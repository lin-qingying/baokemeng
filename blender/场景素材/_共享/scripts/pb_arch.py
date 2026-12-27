# -*- coding: utf-8 -*-
"""pb_arch — 05_公共建筑 材质、立面墙体（真开洞）、窗、门框、门扇、碰撞体与挂点辅助。"""
import math
import os
import random
from mathutils import Vector, Matrix
from sa_geo import MeshBuilder
import sa_core as core
import pb_geo as G
from pb_geo import V, add_beam, add_sphere, add_prism_xz

PUBLIC_ROOT = os.path.join(core.SCENE_ROOT, "05_公共建筑")
TEX_DIR = os.path.join(PUBLIC_ROOT, "_共享", "textures")

WALL_T = 0.24
FLOOR_H = 3.0
FOUND_H = 0.45
WALL_HALF = WALL_T * 0.5

MAT_ORDER = [
    "plaster", "plaster_white", "stone", "stone_dark", "wood", "wood_dark", "brick",
    "roof_teal", "roof_slate", "roof_red",
    "roof_red_grid", "roof_blue_grid", "roof_gold_ribbed", "siding_white", "brick_yellow", "paving",
    "door", "door_wood", "glass", "brass", "trim", "trim_white", "accent_red", "accent_teal",
    "iron", "lamp", "soil", "leaf", "flower_red", "flower_yel", "flower_white", "dome_red",
    "door_blue", "door_green", "glass_glow", "glass_sky", "badge_grey", "badge_orange", "badge_pink",
    "badge_gold", "badge_crimson", "badge_green", "panel_gold", "unit_red", "frame_brown", "water",
    "lava", "neon_violet",
]
I = {k: i for i, k in enumerate(MAT_ORDER)}

TEXTURE_KEYS = ["plaster", "plaster_white", "stone", "stone_dark", "wood", "wood_dark", "brick",
                "roof_teal", "roof_slate", "roof_red",
                "roof_red_grid", "roof_blue_grid", "roof_gold_ribbed", "siding_white", "brick_yellow", "paving"]
TEX_NAMES = {
    "plaster": "M_Plaster", "plaster_white": "M_PlasterWhite", "stone": "M_Stone", "stone_dark": "M_StoneDark",
    "wood": "M_Wood", "wood_dark": "M_WoodDark", "brick": "M_Brick",
    "roof_teal": "M_RoofTeal", "roof_slate": "M_RoofSlate", "roof_red": "M_RoofRed",
    "roof_red_grid": "M_RoofRedGrid", "roof_blue_grid": "M_RoofBlueGrid", "roof_gold_ribbed": "M_RoofGoldRibbed",
    "siding_white": "M_SidingWhite", "brick_yellow": "M_BrickYellow", "paving": "M_Paving",
}
PBR_SPECS = {
    # key: (material name, base_color, roughness, metallic, coat, extra kwargs) —— V1.0 明亮自然风格化配色
    "door": ("M_DoorPaint", (0.10, 0.40, 0.43), 0.40, 0.0, 0.15, {}),
    "door_wood": ("M_DoorWood", (0.34, 0.21, 0.12), 0.50, 0.0, 0.10, {}),
    "glass": ("M_Glass", (0.55, 0.80, 0.95), 0.08, 0.10, 0.60, {}),
    "brass": ("M_Brass", (0.95, 0.74, 0.28), 0.28, 0.85, 0.0, {}),
    "trim": ("M_Trim", (0.96, 0.92, 0.82), 0.55, 0.0, 0.0, {}),
    "trim_white": ("M_TrimWhite", (0.985, 0.975, 0.95), 0.50, 0.0, 0.0, {}),
    "accent_red": ("M_AccentRed", (0.88, 0.22, 0.17), 0.42, 0.0, 0.15, {}),
    "accent_teal": ("M_AccentTeal", (0.08, 0.42, 0.45), 0.42, 0.0, 0.15, {}),
    "iron": ("M_IronDark", (0.17, 0.19, 0.23), 0.45, 0.60, 0.0, {}),
    "lamp": ("M_LampGlow", (1.0, 0.88, 0.55), 0.40, 0.0, 0.0,
             {"emission": (1.0, 0.82, 0.45), "emission_strength": 5.0}),
    "soil": ("M_Soil", (0.28, 0.19, 0.12), 0.95, 0.0, 0.0, {}),
    "leaf": ("M_LeafGreen", (0.24, 0.50, 0.20), 0.62, 0.0, 0.0, {}),
    "flower_red": ("M_FlowerRed", (0.92, 0.22, 0.20), 0.55, 0.0, 0.0, {}),
    "flower_yel": ("M_FlowerYellow", (0.98, 0.80, 0.18), 0.55, 0.0, 0.0, {}),
    "flower_white": ("M_FlowerWhite", (0.98, 0.96, 0.92), 0.55, 0.0, 0.0, {}),
    "dome_red": ("M_DomeRed", (0.88, 0.18, 0.15), 0.28, 0.0, 0.50, {}),
    "door_blue": ("M_DoorBlue", (0.20, 0.50, 0.86), 0.36, 0.0, 0.20, {}),
    "door_green": ("M_DoorGreen", (0.20, 0.58, 0.28), 0.40, 0.0, 0.15, {}),
    "glass_glow": ("M_GlassGlow", (0.50, 0.75, 0.96), 0.12, 0.08, 0.50,
                   {"emission": (0.45, 0.70, 1.0), "emission_strength": 0.70}),
    "glass_sky": ("M_GlassSky", (0.52, 0.70, 0.86), 0.14, 0.25, 0.50, {}),
    "badge_grey": ("M_BadgeGrey", (0.60, 0.64, 0.70), 0.45, 0.0, 0.10, {}),
    "badge_orange": ("M_BadgeOrange", (0.98, 0.60, 0.14), 0.42, 0.0, 0.10, {}),
    "badge_pink": ("M_BadgePink", (0.95, 0.48, 0.62), 0.42, 0.0, 0.10, {}),
    "badge_gold": ("M_BadgeGold", (0.96, 0.78, 0.24), 0.30, 0.30, 0.10, {}),
    "badge_crimson": ("M_BadgeCrimson", (0.74, 0.14, 0.16), 0.42, 0.0, 0.10, {}),
    "badge_green": ("M_BadgeGreen", (0.22, 0.62, 0.34), 0.42, 0.0, 0.10, {}),
    "panel_gold": ("M_PanelGold", (0.88, 0.70, 0.30), 0.45, 0.0, 0.05, {}),
    "unit_red": ("M_UnitRed", (0.72, 0.24, 0.20), 0.45, 0.05, 0.10, {}),
    "frame_brown": ("M_FrameBrown", (0.52, 0.28, 0.20), 0.50, 0.0, 0.05, {}),
    "water": ("M_Water", (0.28, 0.65, 0.92), 0.08, 0.10, 0.60, {"emission": (0.20, 0.55, 0.90), "emission_strength": 0.40}),
    "lava": ("M_Lava", (1.0, 0.50, 0.14), 0.45, 0.0, 0.0, {"emission": (1.0, 0.45, 0.10), "emission_strength": 6.0}),
    "neon_violet": ("M_NeonViolet", (0.65, 0.38, 0.95), 0.35, 0.0, 0.0, {"emission": (0.65, 0.38, 1.0), "emission_strength": 3.5}),
}


def make_public_materials():
    m = {}
    for key in TEXTURE_KEYS:
        m[key] = core.make_textured_material(
            TEX_NAMES[key], albedo=os.path.join(TEX_DIR, key + "_albedo.png"),
            normal=os.path.join(TEX_DIR, key + "_normal.png"), rough=os.path.join(TEX_DIR, key + "_rough.png"),
            roughness=0.86, normal_strength=1.0)
    for key, (name, col, rough, metal, coat, extra) in PBR_SPECS.items():
        m[key] = core.make_pbr_material(name, base_color=col, roughness=rough, metallic=metal, coat=coat, **extra)
    return m


def make_collision_material():
    return core.make_pbr_material("M_CollisionProxy", base_color=(0.2, 0.8, 0.35), roughness=0.9)


# ===========================================================================
# 立面坐标
# ===========================================================================
def facade_matrix(side, W, D, z_base, cx=0.0, cy=0.0):
    """立面局部系：x 沿立面（-L/2..L/2），z 从楼层底起，外表面在 y=0，墙体向 +y 延伸 WALL_T；(cx, cy) 为墙体中线中心。"""
    if side == "front":
        return Matrix.Translation(Vector((cx, cy - (D * 0.5 + WALL_HALF), z_base)))
    if side == "back":
        return Matrix.Translation(Vector((cx, cy + (D * 0.5 + WALL_HALF), z_base))) @ Matrix.Rotation(math.pi, 4, 'Z')
    if side == "right":
        return Matrix.Translation(Vector((cx + W * 0.5 + WALL_HALF, cy, z_base))) @ Matrix.Rotation(math.pi * 0.5, 4, 'Z')
    if side == "left":
        return Matrix.Translation(Vector((cx - (W * 0.5 + WALL_HALF), cy, z_base))) @ Matrix.Rotation(-math.pi * 0.5, 4, 'Z')
    raise ValueError(side)


def facade_point(side, W, D, x, y, z, cx=0.0, cy=0.0):
    off = WALL_HALF
    if side == "front":
        return Vector((cx + x, cy - (D * 0.5 + off) + y, z))
    if side == "back":
        return Vector((cx - x, cy + (D * 0.5 + off) - y, z))
    if side == "right":
        return Vector((cx + W * 0.5 + off - y, cy + x, z))
    if side == "left":
        return Vector((cx - (W * 0.5 + off) + y, cy - x, z))
    raise ValueError(side)


def win(x, w, h, zb, style, attach=True):
    return {"kind": "win", "x": float(x), "w": float(w), "h": float(h), "zb": float(zb), "zt": float(zb + h),
            "style": style, "attach": bool(attach)}


def door(x, w, h, style):
    return {"kind": "door", "x": float(x), "w": float(w), "h": float(h), "zb": 0.0, "zt": float(h), "style": style}


def window_attachments(facades, W, D, floor_z, radius=1.5, cx=0.0, cy=0.0, start=1):
    """按楼层底高 floor_z 生成 ATT_Window_## 挂点；start 为起始序号。返回 (列表, 下一个序号)。"""
    out = []
    idx = start - 1
    for fl in range(len(facades)):
        for side in ("front", "back", "right", "left"):
            for o in facades[fl].get(side, []):
                if o["kind"] != "win" or not o.get("attach", True):
                    continue
                idx += 1
                zc = floor_z[fl] + o["zb"] + o["h"] * 0.5
                p = facade_point(side, W, D, o["x"], -0.35, zc, cx, cy)
                out.append(("ATT_Window_%02d" % idx,
                            (round(p.x, 3), round(p.y, 3), round(p.z, 3)),
                            {"role": "window_interact", "index": idx, "open_type": "casement", "interact_radius_m": radius}))
    return out, idx + 1


# ===========================================================================
# 墙体开洞 + 窗
# ===========================================================================
def add_facade_shell(local, L, H, openings, wall_mat, detail, tile=2.0, plinth=None):
    xs = {-L * 0.5, L * 0.5}
    for o in openings:
        xs.add(round(o["x"] - o["w"] * 0.5, 4))
        xs.add(round(o["x"] + o["w"] * 0.5, 4))
    xs = sorted(x for x in xs if -L * 0.5 - 1e-6 <= x <= L * 0.5 + 1e-6)
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        if xb - xa < 1e-5:
            continue
        mid = (xa + xb) * 0.5
        op = None
        for o in openings:
            if (o["x"] - o["w"] * 0.5) - 1e-4 <= mid <= (o["x"] + o["w"] * 0.5) + 1e-4:
                op = o
                break
        if op is None:
            local.add_box(((xa + xb) * 0.5, WALL_HALF, H * 0.5), (xb - xa, WALL_T, H), mat=wall_mat, tile=tile)
            if plinth:
                local.add_box(((xa + xb) * 0.5, -0.03, plinth["h"] * 0.5), (xb - xa, 0.06, plinth["h"]),
                              mat=I[plinth["mat"]], tile=1.5)
        else:
            za, zb = op["zb"], op["zt"]
            if za > 1e-4:
                local.add_box(((xa + xb) * 0.5, WALL_HALF, za * 0.5), (xb - xa, WALL_T, za), mat=wall_mat, tile=tile)
                if plinth and op["kind"] != "door":
                    local.add_box(((xa + xb) * 0.5, -0.03, plinth["h"] * 0.5), (xb - xa, 0.06, plinth["h"]),
                                  mat=I[plinth["mat"]], tile=1.5)
            if H - zb > 1e-4:
                local.add_box(((xa + xb) * 0.5, WALL_HALF, (zb + H) * 0.5), (xb - xa, WALL_T, H - zb),
                              mat=wall_mat, tile=tile)


def add_window_planter(local, cx, zb, w, style):
    """窗台下的木花箱（detail 0）：木箱 + 泥土 + 绿植 + 花朵。"""
    bw = min(w * 0.72, 1.35)
    zc = zb - 0.33
    local.add_box((cx, -0.17, zc), (bw, 0.28, 0.26), mat=I["wood"], tile=0.8)
    local.add_box((cx, -0.17, zc + 0.14), (bw + 0.06, 0.32, 0.05), mat=I["wood_dark"], tile=0.8)
    local.add_box((cx, -0.17, zc + 0.165), (bw - 0.12, 0.22, 0.03), mat=I["soil"], tile=0.5)
    rng = random.Random(int(abs(cx) * 100) + int(zb * 10))
    for k in range(3):
        x = cx + (k - 1) * bw * 0.30
        add_sphere(local, (x, -0.17 + rng.uniform(-0.03, 0.03), zc + 0.26), 0.115, segs=6, rings=4, mat=I["leaf"])
    cols = style.get("planter_cols", ("flower_red", "flower_white", "flower_yel", "flower_red", "flower_white"))
    for k in range(5):
        x = cx + (k - 2) * bw * 0.17
        add_sphere(local, (x + rng.uniform(-0.03, 0.03), -0.17 + rng.uniform(-0.05, 0.05), zc + 0.385 + rng.uniform(-0.02, 0.03)),
                   0.055, segs=5, rings=3, mat=I[cols[k % len(cols)]])
    for sx in (-1, 1):
        x = cx + sx * bw * 0.30
        add_beam(local, (x, 0.0, zc - 0.15), (x, -0.11, zc - 0.13), 0.04, 0.04, I["wood_dark"])


def add_window(local, o, detail):
    """立面局部系中的窗（真实洞口内嵌）：detail 0 完整，detail 1 简化，detail 2 不调用。"""
    style = o["style"]
    cx, w, h, zb = o["x"], o["w"], o["h"], o["zb"]
    fm = I[style.get("frame", "trim_white")]
    gm = I[style.get("glass", "glass")]
    fw = 0.09
    cy = 0.10
    fd = 0.16
    xl, xr = cx - w * 0.5 + fw * 0.5, cx + w * 0.5 - fw * 0.5
    add_beam(local, (xl, cy, zb + fw), (xl, cy, zb + h - fw), fw, fd, fm)
    add_beam(local, (xr, cy, zb + fw), (xr, cy, zb + h - fw), fw, fd, fm)
    add_beam(local, (cx - w * 0.5, cy, zb + fw * 0.5), (cx + w * 0.5, cy, zb + fw * 0.5), fd, fw, fm)
    add_beam(local, (cx - w * 0.5, cy, zb + h - fw * 0.5), (cx + w * 0.5, cy, zb + h - fw * 0.5), fd, fw, fm)
    local.add_box((cx, 0.165, zb + h * 0.5), (w - 2 * fw + 0.02, 0.02, h - 2 * fw + 0.02), mat=gm, tile=1.0)
    if detail == 0:
        inner_w = w - 2 * fw
        inner_h = h - 2 * fw
        for k in range(1, int(style.get("bars_v", 0)) + 1):
            x = cx - inner_w * 0.5 + k * inner_w / (style.get("bars_v", 0) + 1)
            add_beam(local, (x, 0.135, zb + fw), (x, 0.135, zb + h - fw), 0.05, 0.05, fm)
        for k in range(1, int(style.get("bars_h", 0)) + 1):
            z = zb + fw + k * inner_h / (style.get("bars_h", 0) + 1)
            add_beam(local, (cx - inner_w * 0.5, 0.135, z), (cx + inner_w * 0.5, 0.135, z), 0.05, 0.05, fm)
    if detail <= 1 and style.get("sill"):
        local.add_box((cx, -0.05, zb - 0.035), (w + 0.22, 0.20, 0.07), mat=I[style["sill"]], tile=1.5)
    if detail == 0:
        if style.get("lintel"):
            local.add_box((cx, -0.02, zb + h + 0.06), (w + 0.26, 0.10, 0.14), mat=I[style["lintel"]], tile=1.5)
            if style.get("keystone"):
                local.add_box((cx, -0.055, zb + h + 0.06), (0.18, 0.14, 0.20), mat=I[style["lintel"]], tile=1.5)
        if style.get("shutter"):
            sm = I[style["shutter"]]
            for sx in (-1, 1):
                x = cx + sx * (w * 0.5 + 0.16)
                local.add_box((x, -0.045, zb + h * 0.5), (0.30, 0.05, h - 0.04), mat=sm, tile=1.0)
                for z in (zb + h * 0.24, zb + h * 0.76):
                    local.add_box((x, -0.075, z), (0.24, 0.02, 0.05), mat=sm, tile=1.0)
        if style.get("planter"):
            add_window_planter(local, cx, zb, w, style)


def add_door_frame(local, o, detail):
    """立面局部系中的门框 / 门楣 / 上亮窗 / 门廊砖框（结构体部分，不含门扇）。"""
    style = o["style"]
    cx, w_open, h_open = o["x"], o["w"], o["h"]
    fm = I[style.get("frame", "trim")]
    jamb = style.get("jamb_w", 0.10)
    cy = WALL_HALF
    depth = WALL_T + 0.08
    if style.get("header"):
        hh = style.get("header_h", 0.12)
        hd = style.get("header_depth", 0.34)
        jamb_top = h_open - hh
        for sx in (-1, 1):
            add_beam(local, (cx + sx * (w_open * 0.5 - jamb * 0.5), cy, 0.0),
                     (cx + sx * (w_open * 0.5 - jamb * 0.5), cy, jamb_top), jamb, depth, fm)
        local.add_box((cx, cy, h_open - hh * 0.5), (w_open + 0.02, hd, hh), mat=fm, tile=1.0)
        if detail == 0:
            local.add_box((cx, -0.025, h_open - hh - 0.015), (w_open - 0.12, 0.03, 0.035), mat=I["brass"], tile=0.5)
    else:
        head_h = style.get("head_h", 0.10)
        jamb_top = h_open - head_h
        for sx in (-1, 1):
            add_beam(local, (cx + sx * (w_open * 0.5 - jamb * 0.5), cy, 0.0),
                     (cx + sx * (w_open * 0.5 - jamb * 0.5), cy, jamb_top), jamb, depth, fm)
        add_beam(local, (cx - w_open * 0.5, cy, h_open - head_h * 0.5),
                 (cx + w_open * 0.5, cy, h_open - head_h * 0.5), depth, head_h, fm)
    # 外框（石膏/石线脚）
    if detail == 0 and style.get("architrave"):
        am = I[style["architrave"]]
        aw = style.get("architrave_w", 0.14)
        for sx in (-1, 1):
            local.add_box((cx + sx * (w_open * 0.5 + aw * 0.5), -0.05, (h_open + aw) * 0.5),
                          (aw, 0.10, h_open + aw), mat=am, tile=1.5)
        local.add_box((cx, -0.05, h_open + aw * 0.5), (w_open + 2 * aw + 0.04, 0.12, aw), mat=am, tile=1.5)
        local.add_box((cx, -0.07, h_open + aw * 0.5), (0.24, 0.16, aw + 0.10), mat=am, tile=1.5)
    # 砖石门廊（道馆）
    if detail <= 1 and style.get("portal"):
        p = style["portal"]
        pw = p.get("width", 0.36)
        pm = I[p.get("mat", "brick")]
        tm = I[p.get("top_mat", "stone")]
        th = p.get("top_h", 0.34)
        for sx in (-1, 1):
            local.add_box((cx + sx * (w_open * 0.5 + pw * 0.5 - 0.02), -0.05, (h_open + 0.02) * 0.5),
                          (pw, 0.10, h_open + 0.02), mat=pm, tile=1.0)
        local.add_box((cx, -0.06, h_open + 0.02 + th * 0.5),
                      (w_open + 2 * pw + p.get("top_extra", 0.24), 0.14, th), mat=tm, tile=1.5)
        if detail == 0:
            local.add_box((cx, -0.09, h_open + 0.02 + th * 0.5), (0.34, 0.14, th + 0.10), mat=tm, tile=1.5)
    # 上亮窗（研究所）
    tr = style.get("transom")
    if tr:
        wc = w_open - 2 * jamb
        local.add_box((cx, cy, tr["bar_z"]), (wc + 0.02, WALL_T * 0.70, tr["bar_h"]), mat=fm, tile=1.0)
        gz0, gz1 = tr["glass_z0"], tr["glass_z1"]
        local.add_box((cx, 0.16, (gz0 + gz1) * 0.5), (wc - 0.04, 0.02, gz1 - gz0), mat=I["glass"], tile=1.0)
        if detail == 0:
            n = int(tr.get("mullions", 0))
            for k in range(1, n + 1):
                xk = cx - wc * 0.5 + k * wc / (n + 1)
                add_beam(local, (xk, 0.13, gz0), (xk, 0.13, gz1), 0.05, 0.05, fm)


def build_walls(mb, W, D, wall_mats, facades, detail, floor_z, floor_h, plinth=None, cx=0.0, cy=0.0):
    """构建一个矩形体块的墙体（可多楼层、可偏移中心 (cx, cy)）。floor_z/floor_h 为每层底高与层高。"""
    if detail == 2:
        for fl in range(len(wall_mats)):
            mb.add_box((cx, cy, floor_z[fl] + floor_h[fl] * 0.5),
                       (W + WALL_T, D + WALL_T, floor_h[fl]), mat=I[wall_mats[fl]], tile=2.0)
        return
    for fl in range(len(wall_mats)):
        z_base = floor_z[fl]
        H = floor_h[fl]
        wm = I[wall_mats[fl]]
        for side in ("front", "back", "right", "left"):
            L = W if side in ("front", "back") else D
            openings = facades[fl].get(side, [])
            local = MeshBuilder()
            add_facade_shell(local, L, H, openings, wm, detail, plinth=(plinth if fl == 0 else None))
            for o in openings:
                if o["kind"] == "win":
                    add_window(local, o, detail)
                else:
                    add_door_frame(local, o, detail)
            mb.merge(local, facade_matrix(side, W, D, z_base, cx, cy))


# ===========================================================================
# 门扇（独立对象，局部坐标以原点=铰链/门扇中心底）
# ===========================================================================
def _panel_pair(mb, cx, y_half, z0, z1, w, mat, t=0.02):
    for sy in (-1, 1):
        mb.add_box((cx, sy * (y_half + t * 0.5 - 0.006), (z0 + z1) * 0.5), (w, t, z1 - z0), mat=mat, tile=1.0)


def build_door_leaf(style, leaf_w, leaf_h, detail, direction=1):
    """返回门扇局部 MeshBuilder。铰链式：原点=铰链底端，direction=+1 门扇向 +X 展开，-1 向 -X。
    平移式（style='hosp'）：原点=门扇中心底，geometry 以 x=0 居中。"""
    mb = MeshBuilder()
    if style in ("hosp", "hosp_plain"):
        hw = leaf_w * 0.5
        fm = I["trim_white"]
        # 边框：上/下冒头 + 左右梃
        mb.add_box((0, 0, 0.06), (leaf_w, 0.055, 0.12), mat=fm, tile=1.0)
        mb.add_box((0, 0, leaf_h - 0.05), (leaf_w, 0.055, 0.10), mat=fm, tile=1.0)
        sh = leaf_h - 0.20
        for sx in (-1, 1):
            mb.add_box((sx * (hw - 0.035), 0, 0.12 + sh * 0.5), (0.07, 0.055, sh), mat=fm, tile=1.0)
        gh = leaf_h - 0.19
        mb.add_box((0, 0, 0.115 + gh * 0.5), (leaf_w - 0.14, 0.02, gh), mat=I["glass"], tile=1.0)
        # 推杆
        for sy in (-1, 1):
            add_beam(mb, (-(leaf_w * 0.5 - 0.20), sy * 0.060, 1.06), (leaf_w * 0.5 - 0.20, sy * 0.060, 1.06), 0.028, 0.032, I["brass"])
            for sx in (-1, 1):
                add_beam(mb, (sx * (leaf_w * 0.5 - 0.28), sy * 0.028, 1.06), (sx * (leaf_w * 0.5 - 0.28), sy * 0.060, 1.06), 0.03, 0.03, I["brass"])
        if detail == 0 and style == "hosp":
            for sy in (-1, 1):
                mb.add_box((0, sy * 0.018, 1.62), (leaf_w - 0.26, 0.012, 0.10), mat=I["accent_red"], tile=1.0)
        return mb
    # 铰链式门扇
    d = 1.0 if direction >= 0 else -1.0
    if style == "gym":
        body = I["door_wood"]
        th = 0.10
        mb.add_box((d * leaf_w * 0.5, 0, leaf_h * 0.5), (leaf_w, th, leaf_h), mat=body, tile=1.2)
        if detail <= 1:
            for sy in (-1, 1):
                x = d * (leaf_w - 0.17)
                add_beam(mb, (x, sy * 0.085, 1.25), (x, sy * 0.115, 1.25), 0.03, 0.03, I["brass"])
                G.add_disc_y(mb, x, sy * 0.062, 1.25, 0.105, 0.03, I["brass"], sides=12)
                G.add_disc_y(mb, x, sy * 0.082, 1.25, 0.045, 0.02, I["iron"], sides=10)
        if detail == 0:
            for zc, ph in ((1.78, 0.95), (0.62, 0.80)):
                _panel_pair(mb, d * (leaf_w * 0.5 + 0.02), th * 0.5, zc - ph * 0.5, zc + ph * 0.5, leaf_w - 0.36, body)
            for sy in (-1, 1):
                for zc in (0.58, 1.84):
                    mb.add_box((d * leaf_w * 0.5, sy * (th * 0.5 + 0.012), zc), (leaf_w - 0.04, 0.022, 0.10), mat=I["brass"], tile=0.8)
                    for sx in (0.12, 0.30, 0.50, 0.70, 0.88):
                        add_sphere(mb, (d * leaf_w * sx, sy * (th * 0.5 + 0.030), zc), 0.022, segs=5, rings=3, mat=I["brass"])
                mb.add_box((d * leaf_w * 0.5, sy * (th * 0.5 + 0.010), 0.14), (leaf_w - 0.06, 0.020, 0.20), mat=I["brass"], tile=0.8)
        return mb
    # 'lab' / 'gym_blue' / 'oak'：带视窗的漆木门（研究所青绿门 / 道馆蓝色玻璃双开门 / 大木研究所绿门）
    body = I["door"] if style == "lab" else (I["door_blue"] if style == "gym_blue" else I["door_green"])
    glass_m = I["glass_glow"] if style in ("oak", "gym_blue") else I["glass"]
    th = 0.09
    mb.add_box((d * leaf_w * 0.5, 0, leaf_h * 0.5), (leaf_w, th, leaf_h), mat=body, tile=1.2)
    if detail <= 1:
        for sy in (-1, 1):
            x = d * (leaf_w - 0.13)
            add_beam(mb, (x, sy * 0.085, 0.86), (x, sy * 0.085, 1.34), 0.035, 0.035, I["brass"])
            for z in (0.92, 1.28):
                add_beam(mb, (x, sy * 0.045, z), (x, sy * 0.085, z), 0.03, 0.03, I["brass"])
    if detail == 0:
        _panel_pair(mb, d * (leaf_w * 0.5 + 0.03), th * 0.5, 0.22, 1.02, leaf_w - 0.34, body)
        _panel_pair(mb, d * (leaf_w * 0.5 + 0.03), th * 0.5, 1.10, 1.42, leaf_w - 0.34, body)
        # 上部视窗（两面玻璃 + 白色窗框）
        gx = d * (leaf_w * 0.5 + 0.03)
        for sy2 in (-1, 1):
            mb.add_box((gx, sy2 * (th * 0.5 + 0.006), 1.68), (0.34, 0.02, 0.44), mat=glass_m, tile=1.0)
            mb.add_box((gx, sy2 * (th * 0.5 + 0.018), 1.46), (0.42, 0.03, 0.05), mat=I["trim_white"], tile=1.0)
            mb.add_box((gx, sy2 * (th * 0.5 + 0.018), 1.90), (0.42, 0.03, 0.05), mat=I["trim_white"], tile=1.0)
            for sx in (-1, 1):
                mb.add_box((gx + sx * 0.185, sy2 * (th * 0.5 + 0.018), 1.68), (0.05, 0.03, 0.48), mat=I["trim_white"], tile=1.0)
        for sy in (-1, 1):
            mb.add_box((d * (leaf_w * 0.5 + 0.03), sy * (th * 0.5 + 0.010), 0.14), (leaf_w - 0.34, 0.020, 0.16), mat=I["brass"], tile=0.8)
    return mb
