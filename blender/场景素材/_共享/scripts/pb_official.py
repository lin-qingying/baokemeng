# -*- coding: utf-8 -*-
"""pb_official — 按 FRLG 官方外观复刻的公共建筑构建器：
  宝可梦中心（红橙方格瓦四坡顶 + P.C + 精灵球徽记 + 蓝色玻璃移门）
  友好商店（蓝色方格瓦顶 + SHOP + 精灵球徽记）
  大木研究所（玻璃格天窗平屋顶 + 红顶设备箱 + 米黄砖墙 + 4 圆舷窗 + 绿门）
  关都道馆（金色横纹屋顶 + GYM 牌 + 门头馆徽 + 蓝色双开门 + 立牌）—— 8 套共用官方基底，按馆徽/属性主题差异化
"""
import math
import random
from mathutils import Vector, Matrix
from sa_geo import MeshBuilder
import pb_geo as G
from pb_geo import (V, add_beam, add_sphere, add_cyl, add_disc_y, add_emblem, add_prism_xz,
                    roof_slab, add_roof_hip, add_roof_pyramid, quad_facing, tri_facing)
from pb_arch import (I, WALL_T, WALL_HALF, FLOOR_H, FOUND_H,
                     win, door, window_attachments, build_walls, build_door_leaf)
from pb_props import (add_steps, add_band, add_corners, add_planter, add_round_planter, add_wall_plaque,
                      add_standing_sign, add_banner, add_text, add_badge, add_gym_signpost)


def collect_windows(blocks):
    out = []
    idx = 1
    for facades, W, D, floor_z, cx, cy in blocks:
        wl, idx = window_attachments(facades, W, D, floor_z, cx=cx, cy=cy, start=idx)
        out += wl
    return out


def _collision(node, size, offset, note):
    return {"node": node, "shape": "box", "size_m": [round(v, 2) for v in size],
            "offset_m": [round(v, 3) for v in offset], "note": note}


def add_forecourt(mb, y_back, depth, width, tile=1.8):
    mb.add_box((0.0, y_back - depth * 0.5, 0.04), (width, depth, 0.08), mat=I["paving"], tile=tile)


# ===========================================================================
# 窗 / 门样式（FRLG 官方：白框蓝玻璃，发微光）
# ===========================================================================
PC_WIN = {"frame": "trim_white", "glass": "glass_glow", "bars_v": 1, "bars_h": 0, "sill": "trim_white"}
PC_DOOR = {"frame": "trim_white", "jamb_w": 0.10, "head_h": 0.10, "header": True, "header_h": 0.12, "header_depth": 0.34}
OAK_WIN = {"frame": "frame_brown", "glass": "glass_glow", "bars_v": 1, "bars_h": 0, "sill": "frame_brown", "lintel": "frame_brown"}
OAK_WIN_SIDE = {"frame": "frame_brown", "glass": "glass_glow", "bars_v": 1, "bars_h": 0, "sill": "frame_brown"}
OAK_DOOR = {"frame": "frame_brown", "jamb_w": 0.10, "head_h": 0.10, "architrave": "frame_brown", "architrave_w": 0.12}
GYM_WIN_UP = {"frame": "trim_white", "glass": "glass_glow", "bars_v": 1, "bars_h": 0, "sill": "trim_white"}
GYM_WIN_TINY = {"frame": "trim_white", "glass": "glass_glow", "bars_v": 0, "bars_h": 0, "sill": "trim_white"}


# ===========================================================================
# 01 宝可梦中心（FRLG P.C）
# ===========================================================================
PC_FACADES = [{
    "front": [door(0.0, 2.6, 2.66, PC_DOOR),
              win(-1.95, 1.05, 1.25, 1.75, PC_WIN), win(-3.5, 1.05, 1.25, 1.75, PC_WIN),
              win(1.95, 1.05, 1.25, 1.75, PC_WIN), win(3.5, 1.05, 1.25, 1.75, PC_WIN)],
    "back": [win(-3.2, 1.05, 1.25, 1.75, PC_WIN), win(0.0, 1.05, 1.25, 1.75, PC_WIN), win(3.2, 1.05, 1.25, 1.75, PC_WIN)],
    "left": [win(-1.6, 1.0, 1.25, 1.75, PC_WIN), win(1.6, 1.0, 1.25, 1.75, PC_WIN)],
    "right": [win(-1.6, 1.0, 1.25, 1.75, PC_WIN), win(1.6, 1.0, 1.25, 1.75, PC_WIN)],
}]


def build_pokemon_center(detail=0):
    W, D, H = 12.0, 7.0, 3.9
    z_eaves = FOUND_H + H              # 4.35
    rise, ov = 3.2, 0.95
    ridge_h = z_eaves + rise           # 7.55
    y_face = -(D * 0.5 + WALL_HALF)    # -3.62
    y_door = -D * 0.5                  # -3.5

    atts = [
        ("ATT_Entry", (0.0, -5.25, 0.0), {"role": "entry", "interact_radius_m": 2.6, "facing": [0.0, 1.0, 0.0]}),
        ("ATT_Door_Slide_L", (-0.605, y_door, FOUND_H), {"role": "door_slide", "slide_axis": "X", "slide_direction": -1.0,
                                                        "slide_distance_m": 1.10, "auto": True}),
        ("ATT_Door_Slide_R", (0.605, y_door, FOUND_H), {"role": "door_slide", "slide_axis": "X", "slide_direction": 1.0,
                                                       "slide_distance_m": 1.10, "auto": True}),
        ("ATT_Door_Interact", (0.0, -4.30, FOUND_H + 1.20), {"role": "door_interact", "interact_radius_m": 2.4}),
        ("ATT_Sign_Read", (0.0, -4.40, 2.90), {"role": "sign", "interact_radius_m": 5.0, "sign_kind": "pc_emblem"}),
    ]
    atts += collect_windows([(PC_FACADES, W, D, [FOUND_H], 0.0, 0.0)])

    mb = MeshBuilder()
    # 台基（P.C 台基较浅）+ 前广场
    mb.add_box((0.0, 0.0, FOUND_H * 0.5), (W + 0.5, D + 0.5, FOUND_H), mat=I["stone"], tile=1.5)
    if detail <= 1:
        mb.add_box((0.0, 0.0, 0.10), (W + 0.74, D + 0.74, 0.20), mat=I["stone"], tile=1.5)
        mb.add_box((0.0, 0.0, FOUND_H - 0.04), (W + 0.64, D + 0.64, 0.08), mat=I["trim_white"], tile=1.5)
    add_forecourt(mb, -(D * 0.5 + 0.45), 3.4, W + 3.2)
    add_steps(mb, 0.0, -(D * 0.5 + 0.37), 3.4, 2, 0.32, "stone", detail,
              cheek_mat="stone", cheek_cap="trim_white", cheek_h=0.36)
    build_walls(mb, W, D, ["siding_white"], PC_FACADES, detail, [FOUND_H], [H],
                plinth={"mat": "trim_white", "h": 0.50})
    if detail >= 2:
        mb.add_box((0.0, y_face - 0.02, FOUND_H + 1.33), (2.6, 0.08, 2.66), mat=I["door_blue"], tile=1.2)
    else:
        add_corners(mb, W, D, FOUND_H, z_eaves, 0.34, "trim_white", detail, "trim_white")
        add_band(mb, W, D, z_eaves - 0.09, 0.18, 0.06, "trim_white")
    # 红橙方格瓦四坡大屋顶
    add_roof_hip(mb, W, D, z_eaves, rise, ov, I["roof_red_grid"], I["roof_red_grid"], I["trim_white"], detail,
                 thick=0.22, tile=2.4)
    # 门口精灵球徽记（白底圆牌 + 红白精灵球）
    add_emblem(mb, 0.0, y_face - 0.10, 3.55, 0.58, "pc", I, facing=-1, simple=(detail >= 2))
    if detail <= 1:
        add_disc_y(mb, 0.0, y_face - 0.045, 3.55, 0.72, 0.06, I["trim_white"], sides=22)
    # “P.C” 红字牌（左侧墙面）
    if detail <= 1:
        mb.add_box((-3.5, y_face - 0.045, 1.50), (1.36, 0.09, 0.54), mat=I["trim_white"], tile=1.0)
        if detail == 0:
            add_text(mb, "P.C", -3.5, y_face - 0.10, 1.50, 0.42, I["accent_red"], facing=-1, extrude=0.025)
        else:
            mb.add_box((-3.5, y_face - 0.10, 1.50), (0.86, 0.03, 0.20), mat=I["accent_red"], tile=0.5)
    # 门前两侧花坛
    add_planter(mb, -4.75, -4.35, 0.9, 0.9, 0.42, detail, "stone", "trim_white", seed=21)
    add_planter(mb, 4.75, -4.35, 0.9, 0.9, 0.42, detail, "stone", "trim_white", seed=22)

    doors = []
    if detail <= 1:
        for name, cx in (("SM_Door_L", -0.605), ("SM_Door_R", 0.605)):
            doors.append({"name": name, "mb": build_door_leaf("hosp_plain", 1.19, 2.48, detail),
                          "origin": (cx, y_door, FOUND_H)})

    wn = [a[0] for a in atts if a[0].startswith("ATT_Window_")]
    return {
        "structure": mb, "doors": doors, "attachments": atts,
        "collision": _collision("COL_PokemonCenter", (W + WALL_T, D + WALL_T, z_eaves), (0.0, 0.0, z_eaves * 0.5),
                                "外墙轮廓盒到檐口；大屋顶 / 台阶 / 花坛 / 前广场不参与行走碰撞，入口由 ATT_Entry 衔接"),
        "info": {
            "footprint_m": [W, D], "floors": 1, "eaves_height_m": z_eaves,
            "roof": {"type": "hip", "tile": "roof_red_grid", "rise_m": rise, "overhang_m": ov,
                     "ridge_height_m": round(ridge_h, 2), "features": ["frlg_pc_red_grid_roof", "pc_pokeball_emblem", "pc_lettering", "blue_sliding_doors"]},
            "entrance": {
                "type": "sliding_glass", "auto": True, "opening_m": [2.6, 2.66],
                "leaves": [
                    {"node": "SM_Door_L", "origin_anchor": "ATT_Door_Slide_L", "origin_m": [-0.605, y_door, FOUND_H],
                     "size_m": [1.19, 2.48], "slide_axis": "X", "slide_direction": -1.0, "slide_distance_m": 1.10},
                    {"node": "SM_Door_R", "origin_anchor": "ATT_Door_Slide_R", "origin_m": [0.605, y_door, FOUND_H],
                     "size_m": [1.19, 2.48], "slide_axis": "X", "slide_direction": 1.0, "slide_distance_m": 1.10},
                ],
            },
            "interaction": {
                "door": {"type": "sliding_glass", "auto": True, "slide_axis": "X",
                         "left": {"node": "SM_Door_L", "anchor": "ATT_Door_Slide_L", "slide_direction": -1.0, "slide_distance_m": 1.10},
                         "right": {"node": "SM_Door_R", "anchor": "ATT_Door_Slide_R", "slide_direction": 1.0, "slide_distance_m": 1.10}},
                "entry": {"anchor": "ATT_Entry"},
                "sign": {"anchor": "ATT_Sign_Read", "kind": "pc_emblem"},
                "windows": wn,
            },
            "features": [
                "FRLG 官方宝可梦中心外观：红橙色方格瓦四坡大屋顶（脊高 7.55 m，大挑檐 0.95 m）",
                "浅蓝白横向板材墙 + 白色勒脚/角板/檐口线脚；正面 4 扇白框蓝玻璃窗（左右各 2）、侧面各 2、背面 3",
                "门口墙面正上方白底红白精灵球大徽记（直径 1.16 m），左侧白底红字 “P.C” 立体字牌",
                "蓝色玻璃自动感应双开移门（独立节点 SM_Door_L/R，白框 + 黄铜推杆）",
                "门前灰色铺装前广场 + 两级石台阶 + 两侧花坛（绿植 + 红花/白花/黄花）",
                "窗玻璃带暖蓝微光（M_GlassGlow），室内可读",
            ],
        },
    }


# ===========================================================================
# 02 友好商店（FRLG Poké Mart / SHOP）
# ===========================================================================
MART_FACADES = [{
    "front": [door(0.0, 2.2, 2.5, PC_DOOR),
              win(-2.55, 1.1, 1.3, 1.75, PC_WIN), win(2.55, 1.1, 1.3, 1.75, PC_WIN)],
    "back": [win(-1.5, 1.0, 1.2, 1.8, PC_WIN), win(1.5, 1.0, 1.2, 1.8, PC_WIN)],
    "left": [win(-1.2, 0.95, 1.2, 1.8, PC_WIN), win(1.2, 0.95, 1.2, 1.8, PC_WIN)],
    "right": [win(-1.2, 0.95, 1.2, 1.8, PC_WIN), win(1.2, 0.95, 1.2, 1.8, PC_WIN)],
}]


def build_poke_mart(detail=0):
    W, D, H = 8.4, 5.4, 3.5
    z_eaves = FOUND_H + H              # 3.95
    rise, ov = 2.5, 0.7
    ridge_h = z_eaves + rise           # 6.45
    y_face = -(D * 0.5 + WALL_HALF)    # -2.82
    y_door = -D * 0.5                  # -2.7

    atts = [
        ("ATT_Entry", (0.0, -4.35, 0.0), {"role": "entry", "interact_radius_m": 2.2, "facing": [0.0, 1.0, 0.0]}),
        ("ATT_Door_Slide_L", (-0.505, y_door, FOUND_H), {"role": "door_slide", "slide_axis": "X", "slide_direction": -1.0,
                                                        "slide_distance_m": 0.95, "auto": True}),
        ("ATT_Door_Slide_R", (0.505, y_door, FOUND_H), {"role": "door_slide", "slide_axis": "X", "slide_direction": 1.0,
                                                       "slide_distance_m": 0.95, "auto": True}),
        ("ATT_Door_Interact", (0.0, -3.50, FOUND_H + 1.20), {"role": "door_interact", "interact_radius_m": 2.2}),
        ("ATT_Sign_Read", (0.0, -3.55, 2.60), {"role": "sign", "interact_radius_m": 4.5, "sign_kind": "mart_emblem"}),
    ]
    atts += collect_windows([(MART_FACADES, W, D, [FOUND_H], 0.0, 0.0)])

    mb = MeshBuilder()
    mb.add_box((0.0, 0.0, FOUND_H * 0.5), (W + 0.5, D + 0.5, FOUND_H), mat=I["stone"], tile=1.5)
    if detail <= 1:
        mb.add_box((0.0, 0.0, 0.10), (W + 0.74, D + 0.74, 0.20), mat=I["stone"], tile=1.5)
        mb.add_box((0.0, 0.0, FOUND_H - 0.04), (W + 0.64, D + 0.64, 0.08), mat=I["trim_white"], tile=1.5)
    add_forecourt(mb, -(D * 0.5 + 0.45), 2.8, W + 2.6)
    add_steps(mb, 0.0, -(D * 0.5 + 0.37), 2.8, 2, 0.30, "stone", detail,
              cheek_mat="stone", cheek_cap="trim_white", cheek_h=0.34)
    build_walls(mb, W, D, ["siding_white"], MART_FACADES, detail, [FOUND_H], [H],
                plinth={"mat": "trim_white", "h": 0.48})
    if detail >= 2:
        mb.add_box((0.0, y_face - 0.02, FOUND_H + 1.25), (2.2, 0.08, 2.5), mat=I["door_blue"], tile=1.2)
    else:
        add_corners(mb, W, D, FOUND_H, z_eaves, 0.34, "trim_white", detail, "trim_white")
        add_band(mb, W, D, z_eaves - 0.08, 0.16, 0.06, "trim_white")
    add_roof_hip(mb, W, D, z_eaves, rise, ov, I["roof_blue_grid"], I["roof_blue_grid"], I["trim_white"], detail,
                 thick=0.20, tile=2.2)
    add_disc_y(mb, 0.0, y_face - 0.045, 3.12, 0.62, 0.06, I["trim_white"], sides=20)
    add_emblem(mb, 0.0, y_face - 0.11, 3.12, 0.46, "pc", I, facing=-1, simple=(detail >= 2))
    if detail <= 1:
        mb.add_box((-2.55, y_face - 0.045, 1.42), (1.24, 0.09, 0.46), mat=I["trim_white"], tile=1.0)
        if detail == 0:
            add_text(mb, "SHOP", -2.55, y_face - 0.10, 1.42, 0.29, I["accent_red"], facing=-1, extrude=0.025)
        else:
            mb.add_box((-2.55, y_face - 0.10, 1.42), (0.84, 0.03, 0.17), mat=I["accent_red"], tile=0.5)

    doors = []
    if detail <= 1:
        for name, cx in (("SM_Door_L", -0.505), ("SM_Door_R", 0.505)):
            doors.append({"name": name, "mb": build_door_leaf("hosp_plain", 0.99, 2.32, detail),
                          "origin": (cx, y_door, FOUND_H)})

    wn = [a[0] for a in atts if a[0].startswith("ATT_Window_")]
    return {
        "structure": mb, "doors": doors, "attachments": atts,
        "collision": _collision("COL_PokeMart", (W + WALL_T, D + WALL_T, z_eaves), (0.0, 0.0, z_eaves * 0.5),
                                "外墙轮廓盒到檐口；屋顶 / 台阶 / 前广场不参与行走碰撞"),
        "info": {
            "footprint_m": [W, D], "floors": 1, "eaves_height_m": z_eaves,
            "roof": {"type": "hip", "tile": "roof_blue_grid", "rise_m": rise, "overhang_m": ov,
                     "ridge_height_m": round(ridge_h, 2), "features": ["frlg_mart_blue_grid_roof", "shop_lettering", "pokeball_emblem"]},
            "entrance": {
                "type": "sliding_glass", "auto": True, "opening_m": [2.2, 2.5],
                "leaves": [
                    {"node": "SM_Door_L", "origin_anchor": "ATT_Door_Slide_L", "origin_m": [-0.505, y_door, FOUND_H],
                     "size_m": [0.99, 2.32], "slide_axis": "X", "slide_direction": -1.0, "slide_distance_m": 0.95},
                    {"node": "SM_Door_R", "origin_anchor": "ATT_Door_Slide_R", "origin_m": [0.505, y_door, FOUND_H],
                     "size_m": [0.99, 2.32], "slide_axis": "X", "slide_direction": 1.0, "slide_distance_m": 0.95},
                ],
            },
            "interaction": {
                "door": {"type": "sliding_glass", "auto": True, "slide_axis": "X",
                         "left": {"node": "SM_Door_L", "anchor": "ATT_Door_Slide_L", "slide_direction": -1.0, "slide_distance_m": 0.95},
                         "right": {"node": "SM_Door_R", "anchor": "ATT_Door_Slide_R", "slide_direction": 1.0, "slide_distance_m": 0.95}},
                "entry": {"anchor": "ATT_Entry"},
                "sign": {"anchor": "ATT_Sign_Read", "kind": "mart_emblem"},
                "windows": wn,
            },
            "features": [
                "FRLG 官方友好商店外观：蓝色方格瓦四坡顶（脊高 6.45 m）+ 浅蓝白横向板材墙",
                "门楣上方白底精灵球圆牌，左侧白底红字 “SHOP” 牌",
                "蓝色玻璃自动感应双开移门 + 两侧白框蓝窗 + 灰色铺装前广场",
            ],
        },
    }


# ===========================================================================
# 03 大木研究所（FRLG Oak's Lab）
# ===========================================================================
def _oak_facades():
    front = [door(0.0, 1.4, 2.5, OAK_DOOR),
             win(-3.5, 2.2, 1.5, 1.45, OAK_WIN), win(3.5, 2.2, 1.5, 1.45, OAK_WIN)]
    back = [win(-3.6, 1.8, 1.4, 1.6, OAK_WIN_SIDE), win(0.0, 1.8, 1.4, 1.6, OAK_WIN_SIDE), win(3.6, 1.8, 1.4, 1.6, OAK_WIN_SIDE)]
    side = [win(-1.5, 1.6, 1.4, 1.6, OAK_WIN_SIDE), win(1.5, 1.6, 1.4, 1.6, OAK_WIN_SIDE)]
    return [{"front": front, "back": back, "left": side, "right": side}]


OAK_FACADES = _oak_facades()


def build_oak_lab(detail=0):
    W, D, H = 13.0, 7.0, 5.0
    z_eaves = FOUND_H + H              # 5.45
    y_face = -(D * 0.5 + WALL_HALF)    # -3.62
    y_door = -D * 0.5                  # -3.5
    z_deck = z_eaves + 0.22            # 5.67
    z_par_top = z_deck + 0.50          # 6.17
    z_cope = z_par_top + 0.10          # 6.27

    atts = [
        ("ATT_Entry", (0.0, -4.95, 0.0), {"role": "entry", "interact_radius_m": 2.4, "facing": [0.0, 1.0, 0.0]}),
        ("ATT_Door_Hinge", (-0.6, y_door, FOUND_H), {"role": "door_hinge", "swing_axis": "Z", "hinge_side": "left",
                                                    "open_angle_deg": 95.0, "open_angle_signed_deg": -95.0}),
        ("ATT_Door_Handle", (0.42, y_face - 0.02, FOUND_H + 1.20), {"role": "door_handle"}),
        ("ATT_Door_Interact", (0.0, -4.20, FOUND_H + 1.25), {"role": "door_interact", "interact_radius_m": 2.2}),
    ]
    atts += collect_windows([(OAK_FACADES, W, D, [FOUND_H], 0.0, 0.0)])

    mb = MeshBuilder()
    mb.add_box((0.0, 0.0, FOUND_H * 0.5), (W + 0.5, D + 0.5, FOUND_H), mat=I["stone"], tile=1.5)
    if detail <= 1:
        mb.add_box((0.0, 0.0, 0.10), (W + 0.74, D + 0.74, 0.20), mat=I["stone"], tile=1.5)
        mb.add_box((0.0, 0.0, FOUND_H - 0.04), (W + 0.64, D + 0.64, 0.08), mat=I["trim_white"], tile=1.5)
    add_forecourt(mb, -(D * 0.5 + 0.45), 3.2, W + 3.0)
    add_steps(mb, 0.0, -(D * 0.5 + 0.37), 3.0, 3, 0.28, "stone", detail,
              cheek_mat="stone", cheek_cap="trim_white", cheek_h=0.40)
    build_walls(mb, W, D, ["brick_yellow"], OAK_FACADES, detail, [FOUND_H], [H],
                plinth={"mat": "trim_white", "h": 0.45})
    if detail >= 2:
        mb.add_box((0.0, y_face - 0.02, FOUND_H + 1.25), (1.4, 0.08, 2.5), mat=I["door_green"], tile=1.2)
    else:
        add_corners(mb, W, D, FOUND_H, z_eaves, 0.34, "trim_white", detail, "trim_white")
        add_band(mb, W, D, z_eaves - 0.09, 0.18, 0.06, "trim_white")
    # 平屋顶：屋面板 + 钢板女儿墙 + 压顶
    mb.add_box((0.0, 0.0, z_eaves + 0.11), (W + WALL_T + 0.24, D + WALL_T + 0.24, 0.22), mat=I["trim_white"], tile=1.5)
    ex, ey = W * 0.5 + WALL_HALF + 0.06, D * 0.5 + WALL_HALF + 0.06
    if detail <= 1:
        for sy in (-1, 1):
            mb.add_box((0.0, sy * ey, z_deck + 0.25), (W + WALL_T + 0.30, 0.20, 0.50), mat=I["iron"], tile=1.5)
        for sx in (-1, 1):
            mb.add_box((sx * ex, 0.0, z_deck + 0.25), (0.20, D + WALL_T + 0.30, 0.50), mat=I["iron"], tile=1.5)
        for sy in (-1, 1):
            mb.add_box((0.0, sy * ey, z_par_top + 0.04), (W + WALL_T + 0.36, 0.28, 0.10), mat=I["trim_white"], tile=1.5)
        for sx in (-1, 1):
            mb.add_box((sx * ex, 0.0, z_par_top + 0.04), (0.28, D + WALL_T + 0.36, 0.10), mat=I["trim_white"], tile=1.5)
        # 屋顶玻璃格天窗（蓝灰玻璃 + 深色格框）
        sw, sd = W - 1.6, D - 1.6
        mb.add_box((0.0, 0.0, z_deck + 0.06), (sw, sd, 0.05), mat=I["glass_sky"], tile=1.0)
        nfx, nfy = 10, 5
        for k in range(nfx + 1):
            x = -sw * 0.5 + k * sw / nfx
            add_beam(mb, (x, -sd * 0.5, z_deck + 0.10), (x, sd * 0.5, z_deck + 0.10), 0.10, 0.09, I["iron"])
        for k in range(nfy + 1):
            y = -sd * 0.5 + k * sd / nfy
            add_beam(mb, (-sw * 0.5, y, z_deck + 0.10), (sw * 0.5, y, z_deck + 0.10), 0.09, 0.10, I["iron"])
    # 暗红色屋顶设备箱（带黑色格栅）
    mb.add_box((3.9, 1.3, z_deck + 0.80), (2.0, 1.9, 1.50), mat=I["unit_red"], tile=1.5)
    if detail <= 1:
        mb.add_box((3.9, 1.3, z_deck + 1.58), (1.5, 1.3, 0.10), mat=I["iron"], tile=1.0)
        mb.add_box((3.9, 1.3 - 0.96, z_deck + 1.05), (1.1, 0.04, 0.42), mat=I["iron"], tile=0.5)
    # 檐下 4 个圆舷窗（白环 + 黄铜圈 + 蓝玻璃）
    z_porthole = z_eaves - 0.85
    for px in (-3.5, -1.75, 1.75, 3.5):
        add_disc_y(mb, px, y_face - 0.035, z_porthole, 0.48, 0.07, I["trim_white"], sides=20)
        if detail <= 1:
            add_disc_y(mb, px, y_face - 0.07, z_porthole, 0.37, 0.05, I["brass"], sides=18)
            add_disc_y(mb, px, y_face - 0.095, z_porthole, 0.30, 0.04,
                       I["glass_glow"] if detail == 0 else I["glass_sky"], sides=18)

    doors = []
    if detail <= 1:
        doors.append({"name": "SM_Door_L", "mb": build_door_leaf("oak", 1.14, 2.38, detail, direction=1),
                      "origin": (-0.6, y_door, FOUND_H)})

    wn = [a[0] for a in atts if a[0].startswith("ATT_Window_")]
    return {
        "structure": mb, "doors": doors, "attachments": atts,
        "collision": _collision("COL_OakLab", (W + WALL_T, D + WALL_T, z_eaves), (0.0, 0.0, z_eaves * 0.5),
                                "外墙轮廓盒到檐口（平屋顶）；屋顶天窗 / 设备箱 / 台阶 / 前广场不参与行走碰撞"),
        "info": {
            "footprint_m": [W, D], "floors": 2, "eaves_height_m": z_eaves,
            "roof": {"type": "flat", "tile": None, "rise_m": 0.0, "overhang_m": 0.0,
                     "ridge_height_m": round(z_cope, 2), "skylight": True, "roof_unit_top_m": round(z_deck + 1.63, 2),
                     "features": ["frlg_oak_lab_glass_grid_skylight", "red_roof_unit", "portholes_x4", "green_door"]},
            "entrance": {
                "type": "double_hinged", "opening_m": [1.4, 2.5],
                "leaves": [
                    {"node": "SM_Door_L", "hinge_anchor": "ATT_Door_Hinge", "hinge_m": [-0.6, y_door, FOUND_H],
                     "size_m": [1.14, 2.38], "hinge_side": "left", "open_angle_signed_deg": -95.0},
                ],
            },
            "interaction": {
                "door": {"type": "single_hinged", "node": "SM_Door_L", "hinge_anchor": "ATT_Door_Hinge", "open_angle_signed_deg": -95.0, "swing_axis": "Z"},
                "entry": {"anchor": "ATT_Entry"},
                "windows": wn,
            },
            "features": [
                "FRLG 官方大木研究所外观：淡柠檬黄砖墙 + 平屋顶；屋面为蓝灰玻璃格天窗（深色钢格框）+ 钢板女儿墙压顶",
                "屋顶右后方暗红色方形设备箱（带黑色格栅与通风口）",
                "檐下一排 4 个圆形舷窗（白环 + 黄铜圈 + 蓝玻璃），下方左右各一扇红棕框蓝玻璃大窗（带红棕过梁/窗台）",
                "正中绿色木门（上带蓝玻璃视窗 + 白框 + 黄铜拉手）",
                "门前灰色铺装前广场 + 三级石台阶",
            ],
        },
    }


# ===========================================================================
# 04–11 关都八大道馆（FRLG 官方道馆基底 + 馆徽 / 属性主题差异化）
# ===========================================================================
GYM_W, GYM_D, GYM_H = 12.0, 7.5, 4.6
GYM_Z_EAVES = FOUND_H + GYM_H      # 5.05
GYM_RISE, GYM_OV = 1.25, 0.85
GYM_RIDGE = GYM_Z_EAVES + GYM_RISE  # 6.30
GYM_Y_FACE = -(GYM_D * 0.5 + WALL_HALF)   # -3.87
GYM_PORTAL_FRONT = GYM_Y_FACE - 0.52      # -4.39
GYM_DOOR_Y = GYM_Y_FACE - 0.28            # -4.15


def gym_facades(theme):
    fu = dict(GYM_WIN_UP)
    if theme.get("planters"):
        fu.update({"planter": True, "planter_cols": ("flower_red", "flower_yel", "flower_white", "flower_red", "flower_white")})
    fx = (-5.0, -3.62, -2.35, 2.35, 3.62, 5.0)
    front = [win(x, 0.95, 1.25, 1.95, fu) for x in fx]
    front += [win(x, 0.55, 0.45, 1.05, GYM_WIN_TINY, attach=False) for x in (-5.0, -2.35, 2.35, 3.62, 5.0)]
    sides = []
    for x in (-1.9, 1.9):
        sides.append(win(x, 1.0, 1.25, 1.95, GYM_WIN_UP))
        sides.append(win(x, 0.55, 0.45, 1.05, GYM_WIN_TINY, attach=False))
    back = []
    for x in (-2.7, 0.0, 2.7):
        back.append(win(x, 1.0, 1.25, 1.95, GYM_WIN_UP))
        back.append(win(x, 0.55, 0.45, 1.05, GYM_WIN_TINY, attach=False))
    return [{"front": front, "back": back, "left": sides, "right": sides}]


def add_gym_portal(mb, detail, theme):
    ow, oh = 2.0, 2.45
    px0, px1 = -1.78, 1.78
    pz0, pz1 = FOUND_H, FOUND_H + 3.60          # 0.45 .. 4.05
    py_back, py_front = GYM_Y_FACE, GYM_PORTAL_FRONT
    ymid = (py_back + py_front) * 0.5
    pth = py_back - py_front
    pm = I[theme["portal_mat"]]
    side_w = (px1 - ow * 0.5)
    if detail >= 2:
        for sx in (-1, 1):
            mb.add_box((sx * (ow * 0.5 + side_w * 0.5), ymid, (pz0 + pz1) * 0.5), (side_w, pth, pz1 - pz0), mat=pm, tile=2.0)
        mb.add_box((0.0, ymid, (pz0 + oh + pz1) * 0.5), (ow, pth, pz1 - (pz0 + oh)), mat=pm, tile=2.0)
        mb.add_box((0.0, GYM_DOOR_Y, pz0 + oh * 0.5), (ow - 0.04, 0.08, oh), mat=I["door_blue"], tile=1.2)
        mb.add_box((0.0, py_front - 0.045, 3.50), (3.10, 0.09, 1.02), mat=I["panel_gold"], tile=1.0)
        add_badge(mb, 0.0, py_front - 0.12, 3.50, 0.46, theme["badge"], detail)
        return
    for sx in (-1, 1):
        mb.add_box((sx * (ow * 0.5 + side_w * 0.5), ymid, (pz0 + pz1) * 0.5), (side_w, pth, pz1 - pz0), mat=pm, tile=2.0)
    mb.add_box((0.0, ymid, (pz0 + oh + pz1) * 0.5), (ow, pth, pz1 - (pz0 + oh)), mat=pm, tile=2.0)
    # 金色门头板 + 奶白边框 + 两侧金色饰带
    mb.add_box((0.0, py_front - 0.045, 3.50), (3.10, 0.09, 1.02), mat=I["panel_gold"], tile=1.0)
    for sz in (-1, 1):
        add_beam(mb, (-1.60, py_front - 0.09, 3.50 + sz * 0.53), (1.60, py_front - 0.09, 3.50 + sz * 0.53), 0.07, 0.07, I["trim_white"])
    for sx in (-1, 1):
        add_beam(mb, (sx * 1.60, py_front - 0.09, 3.50 - 0.56), (sx * 1.60, py_front - 0.09, 3.50 + 0.56), 0.07, 0.07, I["trim_white"])
        mb.add_box((sx * 1.86, py_front - 0.07, 3.50), (0.30, 0.05, 0.14), mat=I["panel_gold"], tile=1.0)
    add_badge(mb, 0.0, py_front - 0.12, 3.50, 0.46, theme["badge"], detail)
    # 白色门框
    for sx in (-1, 1):
        add_beam(mb, (sx * (ow * 0.5 - 0.05), ymid, pz0), (sx * (ow * 0.5 - 0.05), ymid, pz0 + oh - 0.06), 0.10, pth * 0.8, I["trim_white"])
    add_beam(mb, (-ow * 0.5, ymid, pz0 + oh - 0.06), (ow * 0.5, ymid, pz0 + oh - 0.06), pth * 0.8, 0.10, I["trim_white"])
    # 门框两侧红色斜纹（FRLG 官方道馆门）
    if detail == 0:
        for sx in (-1, 1):
            for zc in (0.72, 1.02):
                add_beam(mb, (sx * 1.30, py_front - 0.015, zc), (sx * 1.10, py_front - 0.015, zc + 0.34), 0.075, 0.03, I["accent_red"])


def gym_theme_extra(mb, key, detail):
    """各馆属性主题装饰（基于 FRLG 官方道馆基底，仅做馆徽/属性层面的差异化点缀）。"""
    if detail >= 2:
        return
    yf = GYM_Y_FACE
    pf = GYM_PORTAL_FRONT
    if key == "pewter":          # 岩石：花岗岩巨石
        add_sphere(mb, (-4.35, -4.72, 0.44), 0.68, segs=7, rings=4, mat=I["stone_dark"])
        add_sphere(mb, (-5.25, -4.30, 0.28), 0.38, segs=6, rings=4, mat=I["stone"])
        add_sphere(mb, (4.45, -4.66, 0.46), 0.72, segs=7, rings=4, mat=I["stone_dark"])
        add_sphere(mb, (5.35, -4.25, 0.26), 0.34, segs=6, rings=4, mat=I["stone"])
    elif key == "cerulean":      # 水：圆形水池 + 波浪旗
        for sx in (-1, 1):
            bx, by = sx * 4.2, -4.80
            add_cyl(mb, (bx, by, 0.0), (bx, by, 0.34), 0.80, 0.80, I["trim_white"], sides=18, caps=True)
            add_cyl(mb, (bx, by, 0.30), (bx, by, 0.35), 0.64, 0.64, I["water"], sides=18, caps=True)
            add_cyl(mb, (bx, by, 0.35), (bx, by, 0.72), 0.09, 0.06, I["water"], sides=10, caps=True)
            if detail == 0:
                add_sphere(mb, (bx, by, 0.86), 0.13, segs=8, rings=5, mat=I["water"])
                add_cyl(mb, (bx, by, 0.34), (bx, by, 0.42), 0.86, 0.86, I["door_blue"], sides=18, caps=False)
        if detail == 0:
            for sx in (-1, 1):
                mb.add_box((sx * 2.06, pf - 0.02, 2.90), (0.26, 0.04, 1.50), mat=I["door_blue"], tile=0.8)
                mb.add_box((sx * 2.06, pf - 0.045, 3.30), (0.26, 0.045, 0.14), mat=I["trim_white"], tile=0.8)
                mb.add_box((sx * 2.06, pf - 0.045, 2.50), (0.26, 0.045, 0.14), mat=I["trim_white"], tile=0.8)
    elif key == "vermilion":     # 电：黄黑警示带 + 屋顶避雷针
        mb.add_box((0.0, yf - 0.105, 0.74), (GYM_W - 1.2, 0.05, 0.22), mat=I["flower_yel"], tile=1.0)
        if detail == 0:
            for k in range(-5, 6):
                x = k * 1.0
                if abs(x) < 2.2:
                    continue
                add_beam(mb, (x - 0.16, yf - 0.14, 0.64), (x + 0.16, yf - 0.14, 0.84), 0.06, 0.02, I["iron"])
        for sx in (-1, 1):
            rx = sx * 2.0
            add_cyl(mb, (rx, 1.5, 5.55), (rx, 1.5, 7.95), 0.055, 0.028, I["iron"], sides=8, caps=True)
            add_sphere(mb, (rx, 1.5, 8.02), 0.12, segs=8, rings=5, mat=I["brass"])
            add_beam(mb, (rx - 0.30, 1.5, 7.45), (rx + 0.30, 1.5, 7.45), 0.035, 0.035, I["iron"])
            add_beam(mb, (rx, 1.2, 7.10), (rx, 1.8, 7.10), 0.035, 0.035, I["iron"])
    elif key == "celadon":       # 草：花坛
        add_planter(mb, -4.3, -4.78, 1.5, 0.95, 0.52, detail, "trim_white", "stone", seed=31)
        add_planter(mb, 4.3, -4.78, 1.5, 0.95, 0.52, detail, "trim_white", "stone", seed=32)
    elif key == "fuchsia":       # 毒 / 忍者：木构门廊 + 红灯笼 + 手里剑
        for sx in (-1, 1):
            lx = sx * 2.16
            add_beam(mb, (lx, yf, 3.10), (lx, pf - 0.10, 3.10), 0.06, 0.06, I["iron"])
            add_beam(mb, (lx, pf - 0.12, 3.10), (lx, pf - 0.12, 2.86), 0.035, 0.035, I["iron"])
            add_cyl(mb, (lx, pf - 0.12, 2.42), (lx, pf - 0.12, 2.82), 0.15, 0.15, I["accent_red"], sides=12, caps=True)
            add_cyl(mb, (lx, pf - 0.12, 2.55), (lx, pf - 0.12, 2.69), 0.16, 0.16, I["lamp"], sides=12, caps=False)
            add_cyl(mb, (lx, pf - 0.12, 2.36), (lx, pf - 0.12, 2.44), 0.11, 0.11, I["iron"], sides=12, caps=True)
            add_cyl(mb, (lx, pf - 0.12, 2.80), (lx, pf - 0.12, 2.88), 0.11, 0.11, I["iron"], sides=12, caps=True)
            if detail == 0:
                G.add_diamond_y(mb, sx * 4.4, yf - 0.05, 3.85, 0.28, 0.05, I["brass"], facing=-1)
                G.add_diamond_y(mb, sx * 4.4, yf - 0.085, 3.85, 0.11, 0.04, I["accent_red"], facing=-1)
    elif key == "saffron":       # 超能：紫色霓虹灯条 + 金色浮球
        for sx in (-1, 1):
            mb.add_box((sx * 1.62, pf - 0.025, 2.15), (0.07, 0.04, 2.15), mat=I["neon_violet"], tile=0.5)
            rx = sx * 2.1
            add_cyl(mb, (rx, 1.45, 5.55), (rx, 1.45, 6.18), 0.06, 0.045, I["iron"], sides=8, caps=True)
            add_sphere(mb, (rx, 1.45, 6.42), 0.23, segs=10, rings=6, mat=I["brass"])
            add_cyl(mb, (rx, 1.45, 6.66), (rx, 1.45, 7.04), 0.05, 0.012, I["brass"], sides=8, caps=True)
    elif key == "cinnabar":      # 火：熔岩光带 + 火盆
        for x in (-4.9, -3.4, 3.4, 4.9):
            mb.add_box((x, yf - 0.075, 0.78), (0.95, 0.05, 0.07), mat=I["lava"], tile=0.5)
        for sx in (-1, 1):
            mb.add_box((sx * 1.86, pf - 0.025, 1.60), (0.06, 0.04, 1.55), mat=I["lava"], tile=0.5)
            bx, by = sx * 2.15, -4.72
            mb.add_box((bx, by, 0.45), (0.14, 0.14, 0.90), mat=I["iron"], tile=0.5)
            add_cyl(mb, (bx, by, 0.88), (bx, by, 1.10), 0.26, 0.30, I["iron"], sides=12, caps=True)
            add_sphere(mb, (bx, by, 1.14), 0.17, segs=8, rings=5, mat=I["lava"])
    elif key == "viridian":      # 地面：土石方柱 + 绿旗
        for sx in (-1, 1):
            px, py = sx * 2.38, -4.28
            mb.add_box((px, py, 1.70), (0.54, 0.54, 3.40), mat=I["stone"], tile=1.2)
            mb.add_box((px, py, 3.46), (0.70, 0.70, 0.14), mat=I["trim_white"], tile=1.0)
            if detail == 0:
                mb.add_box((px, py - 0.30, 2.55), (0.36, 0.04, 1.30), mat=I["leaf"], tile=0.8)
                add_disc_y(mb, px, py - 0.33, 2.95, 0.10, 0.03, I["trim_white"], sides=12)


def build_gym(detail, theme):
    W, D = GYM_W, GYM_D
    y_face = GYM_Y_FACE
    pz0 = FOUND_H
    facades = gym_facades(theme)
    atts = [
        ("ATT_Entry", (0.0, -5.60, 0.0), {"role": "entry", "interact_radius_m": 2.8, "facing": [0.0, 1.0, 0.0]}),
        ("ATT_Door_Hinge", (-0.95, GYM_DOOR_Y, FOUND_H), {"role": "door_hinge", "swing_axis": "Z", "hinge_side": "left",
                                                          "open_angle_deg": 95.0, "open_angle_signed_deg": -95.0}),
        ("ATT_Door_Hinge_R", (0.95, GYM_DOOR_Y, FOUND_H), {"role": "door_hinge", "swing_axis": "Z", "hinge_side": "right",
                                                           "open_angle_deg": 95.0, "open_angle_signed_deg": 95.0}),
        ("ATT_Door_Handle", (0.0, GYM_DOOR_Y - 0.10, FOUND_H + 1.10), {"role": "door_handle"}),
        ("ATT_Door_Interact", (0.0, -4.90, FOUND_H + 1.15), {"role": "door_interact", "interact_radius_m": 2.4}),
        ("ATT_Gym_Emblem", (0.0, GYM_PORTAL_FRONT - 0.16, 3.50), {"role": "gym_emblem", "interact_radius_m": 3.5,
                                                                   "name_cn": "道馆徽记 · " + theme["badge_cn"], "badge": theme["badge"]}),
        ("ATT_Gym_Challenge", (0.0, -5.30, 0.30), {"role": "gym_challenge", "interact_radius_m": 3.2}),
        ("ATT_Sign_Read", (-5.35, -5.55, 1.35), {"role": "sign", "interact_radius_m": 2.2, "sign_kind": "standing_board"}),
    ]
    atts += collect_windows([(facades, W, D, [FOUND_H], 0.0, 0.0)])

    mb = MeshBuilder()
    mb.add_box((0.0, 0.0, FOUND_H * 0.5), (W + 0.5, D + 0.5, FOUND_H), mat=I["stone"], tile=1.5)
    if detail <= 1:
        mb.add_box((0.0, 0.0, 0.10), (W + 0.74, D + 0.74, 0.20), mat=I["stone_dark"], tile=1.5)
        mb.add_box((0.0, 0.0, FOUND_H - 0.04), (W + 0.64, D + 0.64, 0.08), mat=I["trim_white"], tile=1.5)
    add_forecourt(mb, -(D * 0.5 + 0.45), 3.4, W + 3.2)
    add_steps(mb, 0.0, -(D * 0.5 + 0.37), 3.2, 2, 0.32, "stone", detail,
              cheek_mat=theme.get("corner_mat", "stone"), cheek_cap="trim_white", cheek_h=0.36)
    build_walls(mb, W, D, ["siding_white"], facades, detail, [FOUND_H], [GYM_H],
                plinth={"mat": theme.get("plinth_mat", "trim_white"), "h": 0.62})
    if detail <= 1:
        add_corners(mb, W, D, FOUND_H, GYM_Z_EAVES, 0.36, theme.get("corner_mat", "trim_white"), detail,
                    theme.get("corner_cap", "trim_white"))
        add_band(mb, W, D, GYM_Z_EAVES - 0.09, 0.18, 0.06, "trim_white")
        # GYM 红字牌（左侧墙面）
        mb.add_box((-3.62, y_face - 0.045, 1.55), (1.55, 0.09, 0.56), mat=I["trim_white"], tile=1.0)
        if detail == 0:
            add_text(mb, "GYM", -3.62, y_face - 0.10, 1.55, 0.36, I["accent_red"], facing=-1, extrude=0.025)
        else:
            mb.add_box((-3.62, y_face - 0.10, 1.55), (0.95, 0.03, 0.19), mat=I["accent_red"], tile=0.5)
    add_gym_portal(mb, detail, theme)
    add_roof_hip(mb, W, D, GYM_Z_EAVES, GYM_RISE, GYM_OV, I["roof_gold_ribbed"], I["roof_gold_ribbed"], I["trim"], detail,
                 thick=0.22, tile=2.2)
    gym_theme_extra(mb, theme["key"], detail)
    if detail <= 1:
        add_gym_signpost(mb, -5.35, -4.65, detail)

    doors = []
    if detail <= 1:
        for name, dirn, hx in (("SM_Door_L", 1, -0.95), ("SM_Door_R", -1, 0.95)):
            doors.append({"name": name, "mb": build_door_leaf("gym_blue", 0.92, 2.34, detail, direction=dirn),
                          "origin": (hx, GYM_DOOR_Y, FOUND_H)})

    wn = [a[0] for a in atts if a[0].startswith("ATT_Window_")]
    return {
        "structure": mb, "doors": doors, "attachments": atts,
        "collision": _collision("COL_Gym", (W + WALL_T, D + WALL_T, GYM_Z_EAVES), (0.0, 0.0, GYM_Z_EAVES * 0.5),
                                "基座外墙轮廓盒到檐口；门廊（凸出入口）/ 屋顶 / 立牌 / 主题装饰 / 台阶不参与行走碰撞，入口由 ATT_Entry 衔接"),
        "info": {
            "footprint_m": [W, D], "floors": 1, "eaves_height_m": GYM_Z_EAVES,
            "roof": {"type": "hip", "tile": "roof_gold_ribbed", "rise_m": GYM_RISE, "overhang_m": GYM_OV,
                     "ridge_height_m": round(GYM_RIDGE, 2), "badge": theme["badge_cn"], "badge_key": theme["badge"],
                     "features": ["frlg_gym_base", "badge_emblem", "theme_" + theme["key"]]},
            "gym": {"city": theme["city"], "leader": theme["leader"], "type_cn": theme["type_cn"],
                    "badge_key": theme["badge"], "badge_cn": theme["badge_cn"]},
            "entrance": {
                "type": "double_hinged", "opening_m": [2.0, 2.45],
                "leaves": [
                    {"node": "SM_Door_L", "hinge_anchor": "ATT_Door_Hinge", "hinge_m": [-0.95, GYM_DOOR_Y, FOUND_H],
                     "size_m": [0.92, 2.34], "hinge_side": "left", "open_angle_signed_deg": -95.0},
                    {"node": "SM_Door_R", "hinge_anchor": "ATT_Door_Hinge_R", "hinge_m": [0.95, GYM_DOOR_Y, FOUND_H],
                     "size_m": [0.92, 2.34], "hinge_side": "right", "open_angle_signed_deg": 95.0},
                ],
            },
            "interaction": {
                "door": {"type": "double_hinged", "left": {"node": "SM_Door_L", "hinge_anchor": "ATT_Door_Hinge", "open_angle_signed_deg": -95.0},
                         "right": {"node": "SM_Door_R", "hinge_anchor": "ATT_Door_Hinge_R", "open_angle_signed_deg": 95.0},
                         "swing_axis": "Z"},
                "entry": {"anchor": "ATT_Entry"},
                "gym_emblem": {"anchor": "ATT_Gym_Emblem", "badge": theme["badge_cn"], "badge_key": theme["badge"]},
                "gym_challenge": {"anchor": "ATT_Gym_Challenge"},
                "sign": {"anchor": "ATT_Sign_Read", "kind": "standing_board"},
                "windows": wn,
            },
            "features": theme["features"],
        },
    }
