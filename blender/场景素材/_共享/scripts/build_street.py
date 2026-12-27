#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_street — 构建 08_街道设施（路牌 / 街灯 / 木围栏 / 木箱 / 花坛 / 长椅）。

与地图引擎 landmarks 运行时契约对齐（pp_landmarks.gd / ppworld_build.py LANDMARK_TYPE_INFO）：
  - 节点：SM_Structure_LOD<n> + 交互节点（lamp: Lantern；signpost: Board；crate: LidPivot → Lid）+ COL_* + ATT_*
  - 尺寸/碰撞与 runtime 地标占位一致（街灯 0.24×2.8×0.24、路牌 0.32×2.2×0.28、木围栏 2.2×1.0×0.14、
    木箱 0.8×0.8×0.8、花坛 1.8×0.45×1.1、长椅 1.9×0.95×0.62）
  - asset slug 与 landmarks type 同名（lamp / signpost / fence / crate / flower_bed / bench），
    供 catalog.placeholders.landmarks[type] → asset_id 直接映射。
Blender Z 向上、正面 -Y；导出 glTF Y 向上、正面 +Z。

运行（Blender 5.3 后台）：
    blender -b --factory-startup --python build_street.py -- --only=lamp
    blender -b --factory-startup --python build_street.py -- --all [--draft] [--no-render] [--no-glb]
"""
import os
import sys
import math
import json
import time
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy
from mathutils import Vector
from sa_geo import MeshBuilder
import sa_core as core
import pb_geo as G
from pb_geo import V, add_beam, add_sphere, add_cyl, add_disc_y, quad_facing, tri_facing
import pb_arch as pa

STREET_ROOT = os.path.join(core.SCENE_ROOT, "08_街道设施")
TEX_DIR = os.path.join(STREET_ROOT, "_共享", "textures")
SRC_TEX = os.path.join(core.SCENE_ROOT, "05_公共建筑", "_共享", "textures")
TEX_KEYS = ["wood", "wood_dark", "stone", "stone_dark"]
PBR_KEYS = ["lamp", "brass", "trim_white", "iron", "soil", "leaf", "flower_red", "flower_yel", "flower_white",
            "accent_red", "accent_teal", "glass_glow"]
BUILD_SCRIPT = "blender/场景素材/_共享/scripts/build_street.py"

# V1.0 明亮自然风格化 3D 棚拍 look（与 05 公共建筑同一套，只影响表现层）
STYLIZED_LOOK = {
    "sky_top": (0.24, 0.52, 0.90),
    "sky_horizon": (0.80, 0.90, 0.97),
    "ground_cols": ((0.30, 0.47, 0.22), (0.42, 0.59, 0.28)),
    "sun_energy": 3.3,
    "sun_color": (1.0, 0.96, 0.89),
    "sun_angle_deg": 4.0,
    "fill_color": (0.78, 0.88, 1.0),
    "fill_energy_scale": 0.95,
    "exposure_add": -0.08,
}


def ensure_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    for k in TEX_KEYS:
        for suf in ("albedo", "normal", "rough"):
            fn = "%s_%s.png" % (k, suf)
            dst = os.path.join(TEX_DIR, fn)
            src = os.path.join(SRC_TEX, fn)
            if os.path.exists(src) and (not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src) or os.path.getmtime(src) > os.path.getmtime(dst)):
                shutil.copy2(src, dst)


def make_street_materials():
    m = {}
    for k in TEX_KEYS:
        m[k] = core.make_textured_material(
            pa.TEX_NAMES[k], albedo=os.path.join(TEX_DIR, k + "_albedo.png"),
            normal=os.path.join(TEX_DIR, k + "_normal.png"), rough=os.path.join(TEX_DIR, k + "_rough.png"),
            roughness=0.84, normal_strength=1.0)
    for k in PBR_KEYS:
        name, col, rough, metal, coat, extra = pa.PBR_SPECS[k]
        m[k] = core.make_pbr_material(name, base_color=col, roughness=rough, metallic=metal, coat=coat, **extra)
    return m


def make_collision_material():
    return core.make_pbr_material("M_CollisionProxy", base_color=(0.2, 0.8, 0.35), roughness=0.9)


class B:
    def __init__(self, names):
        self.mb = MeshBuilder()
        self.names = list(names)
        self.i = {n: k for k, n in enumerate(self.names)}


# ===========================================================================
# 资产构建器：返回 dict(structure=(mb, names), extras=[...], attachments=[...], collision={...}, info={...})
# ===========================================================================
def build_lamp(detail=0):
    # 街灯：石座 + 深青铁灯柱 + 黄铜收口 + 悬臂 + 黄铜灯帽 + 发光灯罩（独立 Lantern 节点）
    b = B(["stone_dark", "trim_white", "iron", "brass"])
    mb = b.mb
    mb.add_box((0, 0, 0.10), (0.36, 0.36, 0.20), mat=b.i["stone_dark"], tile=1.2)
    mb.add_box((0, 0, 0.26), (0.28, 0.28, 0.12), mat=b.i["trim_white"], tile=1.0)
    add_cyl(mb, (0, 0, 0.32), (0, 0, 2.50), 0.065, 0.048, b.i["iron"], sides=10)
    if detail <= 1:
        add_cyl(mb, (0, 0, 0.50), (0, 0, 0.60), 0.085, 0.085, b.i["brass"], sides=10)
        add_cyl(mb, (0, 0, 2.30), (0, 0, 2.40), 0.075, 0.075, b.i["brass"], sides=10)
    # 悬臂（+X 方向伸出）
    add_beam(mb, (0.0, 0.0, 2.46), (0.24, 0.0, 2.62), 0.055, 0.055, b.i["iron"])
    add_beam(mb, (0.24, 0.0, 2.62), (0.40, 0.0, 2.62), 0.055, 0.055, b.i["iron"])
    add_beam(mb, (0.0, 0.0, 2.30), (0.16, 0.0, 2.52), 0.04, 0.04, b.i["iron"])
    add_beam(mb, (0.38, 0.0, 2.62), (0.38, 0.0, 2.54), 0.04, 0.04, b.i["iron"])
    if detail == 0:
        add_sphere(mb, (0.0, 0.0, 2.66), 0.06, segs=8, rings=5, mat=b.i["brass"])
    # 灯帽 + 底盘 + 笼架
    add_cyl(mb, (0.38, 0.0, 2.50), (0.38, 0.0, 2.60), 0.19, 0.035, b.i["brass"], sides=10)
    mb.add_box((0.38, 0.0, 2.21), (0.28, 0.28, 0.045), mat=b.i["brass"], tile=1.0)
    if detail <= 1:
        for sx in (-1, 1):
            for sy in (-1, 1):
                add_beam(mb, (0.38 + sx * 0.13, sy * 0.13, 2.21), (0.38 + sx * 0.13, sy * 0.13, 2.50), 0.025, 0.025, b.i["iron"])
    extras = []
    lmb = MeshBuilder()
    if detail >= 2:
        lmb.add_box((0.38, 0.0, 2.35), (0.24, 0.24, 0.30), mat=0, tile=1.0)
    else:
        lmb.add_box((0.38, 0.0, 2.35), (0.23, 0.23, 0.29), mat=0, tile=1.0)
    extras.append({"name": "Lantern", "mb": lmb, "names": ["lamp"], "parent": None})
    return {
        "structure": (mb, b.names), "extras": extras,
        "attachments": [
            ("ATT_Lamp_Light", (0.38, 0.0, 2.35), {"role": "lamp_light"}),
            ("ATT_Lamp_Interact", (0.0, -0.42, 1.20), {"role": "lamp_switch", "interact_radius_m": 1.8}),
        ],
        "collision": {"node": "COL_Lamp", "shape": "box", "size_m": [0.24, 2.8, 0.24], "offset_m": [0.0, 0.0, 1.4]},
        "info": {"name_cn": "街灯", "name_en": "Street Lamp", "folder": "01_街灯_lamp", "height_m": 2.66,
                 "state_nodes": {"interactive_node": "Lantern", "state": "lit"}},
        "features": ["石座 + 深青铁灯柱（黄铜收口）+ 悬臂 + 黄铜灯帽 + 笼架",
                     "发光灯罩为独立节点 `Lantern`（亮/灭由运行时切换材质：M_LampGlow / M_IronDark）",
                     "碰撞盒 0.24×2.8×0.24；挂点 ATT_Lamp_Light / ATT_Lamp_Interact"],
    }


def build_signpost(detail=0):
    # 路牌：石基 + 深色木柱 + 横梁 + 木牌框 + 独立 Board 牌面（可读状态改材质）
    b = B(["wood_dark", "stone", "wood", "brass"])
    mb = b.mb
    mb.add_box((0, 0, 0.07), (0.36, 0.36, 0.14), mat=b.i["stone"], tile=1.2)
    add_beam(mb, (0, 0, 0.12), (0, 0, 1.94), 0.13, 0.13, b.i["wood_dark"])
    add_beam(mb, (-0.64, -0.09, 1.93), (0.64, -0.09, 1.93), 0.08, 0.08, b.i["wood_dark"])
    if detail <= 1:
        add_beam(mb, (-0.64, -0.09, 1.31), (0.64, -0.09, 1.31), 0.08, 0.08, b.i["wood_dark"])
        for sx in (-0.61, 0.61):
            add_beam(mb, (sx, -0.09, 1.31), (sx, -0.09, 1.93), 0.07, 0.07, b.i["wood_dark"])
        add_sphere(mb, (0.0, 0.0, 2.02), 0.06, segs=8, rings=5, mat=b.i["brass"])
    else:
        mb.add_box((0, -0.07, 1.62), (1.28, 0.08, 0.64), mat=b.i["wood_dark"], tile=1.0)
    extras = []
    bmb = MeshBuilder()
    bmb.add_box((0.0, -0.115, 1.62), (1.15, 0.05, 0.56), mat=0, tile=0.8)
    if detail == 0:
        for zz in (1.42, 1.62, 1.82):
            bmb.add_box((0.0, -0.142, zz), (0.86, 0.012, 0.035), mat=0, tile=0.5)
    extras.append({"name": "Board", "mb": bmb, "names": ["wood"], "parent": None})
    return {
        "structure": (mb, b.names), "extras": extras,
        "attachments": [("ATT_Sign_Read", (0.0, -0.55, 1.55), {"role": "sign", "interact_radius_m": 2.0})],
        "collision": {"node": "COL_Signpost", "shape": "box", "size_m": [0.32, 2.2, 0.28], "offset_m": [0.0, 0.0, 1.1]},
        "info": {"name_cn": "路牌", "name_en": "Signpost", "folder": "02_路牌_signpost", "height_m": 2.08,
                 "state_nodes": {"interactive_node": "Board", "state": "read"}},
        "features": ["石基 + 深色木柱 + 横梁 + 木框 + 独立牌面节点 `Board`（已读/未读由运行时切换材质）",
                     "牌面带三条刻线装饰；碰撞盒 0.32×2.2×0.28；挂点 ATT_Sign_Read"],
    }


def build_fence(detail=0):
    # 木围栏：长 2.05m 沿 X，深度 0.14m，高约 1.0m
    b = B(["wood", "wood_dark", "stone"])
    mb = b.mb
    for sx in (-0.92, 0.92):
        mb.add_box((sx, 0, 0.04), (0.22, 0.22, 0.08), mat=b.i["stone"], tile=1.0)
        add_beam(mb, (sx, 0, 0.06), (sx, 0, 0.94), 0.13, 0.13, b.i["wood_dark"])
        if detail <= 1:
            mb.add_box((sx, 0, 0.97), (0.19, 0.19, 0.06), mat=b.i["wood_dark"], tile=1.0)
    add_beam(mb, (-1.02, 0, 0.78), (1.02, 0, 0.78), 0.07, 0.11, b.i["wood"])
    add_beam(mb, (-1.02, 0, 0.44), (1.02, 0, 0.44), 0.07, 0.11, b.i["wood"])
    if detail == 0:
        for k in range(-2, 3):
            add_beam(mb, (k * 0.36, 0, 0.50), (k * 0.36, 0, 0.72), 0.075, 0.045, b.i["wood"])
    return {
        "structure": (mb, b.names), "extras": [],
        "attachments": [],
        "collision": {"node": "COL_Fence", "shape": "box", "size_m": [2.2, 1.0, 0.14], "offset_m": [0.0, 0.0, 0.5]},
        "info": {"name_cn": "木围栏", "name_en": "Wooden Fence", "folder": "03_木围栏_fence", "height_m": 1.0},
        "features": ["长 2.05m 沿 X 拼接（与运行时 2.2m 间距围栏段一致）：石墩 + 深色木柱 + 两道横栏 + 中间木条",
                     "碰撞盒 2.2×1.0×0.14；无交互挂点"],
    }


def build_crate(detail=0):
    # 木箱：箱体 + 独立 LidPivot（铰链在箱背顶部）→ Lid 盖板（运行时绕 X 旋转 -72° 开盖）
    b = B(["wood", "wood_dark", "brass", "iron"])
    mb = b.mb
    mb.add_box((0, 0, 0.04), (0.84, 0.84, 0.08), mat=b.i["wood_dark"], tile=0.9)
    mb.add_box((0, 0, 0.08 + 0.33), (0.80, 0.80, 0.66), mat=b.i["wood"], tile=0.9)
    if detail <= 1:
        for sx in (-1, 1):
            for sy in (-1, 1):
                add_beam(mb, (sx * 0.385, sy * 0.385, 0.10), (sx * 0.385, sy * 0.385, 0.72), 0.045, 0.045, b.i["wood_dark"])
        add_beam(mb, (-0.39, -0.405, 0.68), (0.39, -0.405, 0.68), 0.03, 0.05, b.i["wood_dark"])
    if detail == 0:
        mb.add_box((0.0, -0.415, 0.66), (0.13, 0.035, 0.11), mat=b.i["brass"], tile=0.5)
        mb.add_box((0.0, -0.43, 0.66), (0.05, 0.02, 0.06), mat=b.i["iron"], tile=0.5)
    extras = []
    lmb = MeshBuilder()
    lmb.add_box((0.0, -0.42, 0.05), (0.86, 0.86, 0.10), mat=0, tile=0.9)
    if detail <= 1:
        lmb.add_box((0.0, -0.42, 0.105), (0.66, 0.66, 0.02), mat=1, tile=0.8)
    extras.append({"name": "Lid", "mb": lmb, "names": ["wood_dark", "wood"], "parent": "LidPivot",
                   "pivot_origin": (0.0, 0.42, 0.76)})
    return {
        "structure": (mb, b.names), "extras": extras,
        "attachments": [
            ("ATT_Lid_Hinge", (0.0, 0.42, 0.76), {"role": "lid_hinge", "swing_axis": "X", "open_angle_deg": 72.0}),
            ("ATT_Container_Open", (0.0, -0.58, 0.45), {"role": "container_open", "interact_radius_m": 1.6}),
        ],
        "collision": {"node": "COL_Crate", "shape": "box", "size_m": [0.8, 0.8, 0.8], "offset_m": [0.0, 0.0, 0.4]},
        "info": {"name_cn": "木箱", "name_en": "Wooden Crate", "folder": "04_木箱_crate", "height_m": 0.86,
                 "state_nodes": {"interactive_node": "LidPivot", "child": "Lid", "state": "opened", "open_angle_deg": -72.0}},
        "features": ["木箱箱体（底板/箱身/角铁条/前沿横档）+ 黄铜锁扣；盖板为独立层级 `LidPivot`（空节点，位于箱背铰链）→ `Lid` 网格",
                     "开盖：运行时绕 X 旋转 LidPivot -72°；碰撞盒 0.8×0.8×0.8；挂点 ATT_Lid_Hinge / ATT_Container_Open"],
    }


def build_flower_bed(detail=0):
    # 花坛：白边矮石池 + 木压顶 + 泥土 + 绿植球 + 红/黄/白花
    b = B(["trim_white", "stone", "wood_dark", "soil", "leaf", "flower_red", "flower_yel", "flower_white"])
    mb = b.mb
    mb.add_box((0, 0, 0.07), (1.82, 1.12, 0.14), mat=b.i["stone"], tile=1.2)
    mb.add_box((0, 0, 0.20), (1.72, 1.02, 0.22), mat=b.i["trim_white"], tile=1.2)
    if detail <= 1:
        for sz in (-1, 1):
            add_beam(mb, (-0.92, sz * 0.56, 0.32), (0.92, sz * 0.56, 0.32), 0.12, 0.07, b.i["wood_dark"])
        for sx in (-1, 1):
            add_beam(mb, (sx * 0.86, -0.50, 0.32), (sx * 0.86, 0.50, 0.32), 0.12, 0.07, b.i["wood_dark"])
    mb.add_box((0, 0, 0.315), (1.54, 0.84, 0.05), mat=b.i["soil"], tile=0.6)
    if detail >= 2:
        for ix in (-1, 0, 1):
            add_sphere(mb, (ix * 0.48, 0.0, 0.46), 0.20, segs=7, rings=4, mat=b.i["leaf"])
        for k in range(4):
            add_sphere(mb, (-0.54 + k * 0.36, -0.22 + 0.44 * (k % 2), 0.55), 0.085, segs=5, rings=3,
                       mat=b.i[("flower_red", "flower_yel", "flower_white")[k % 3]])
    else:
        # 绿植球 5 个 + 花朵 8 朵（红/黄/白交替）
        for ix in (-1.0, -0.5, 0.0, 0.5, 1.0):
            add_sphere(mb, (ix * 0.50, 0.06 * (1 if int(ix * 10) % 2 == 0 else -1), 0.47), 0.19, segs=7, rings=4, mat=b.i["leaf"])
        cols = ["flower_red", "flower_yel", "flower_white"]
        for k in range(8):
            fx = -0.60 + k * 0.17
            fy = -0.26 if k % 2 == 0 else 0.24
            add_sphere(mb, (fx, fy, 0.57 + 0.02 * (k % 3)), 0.085, segs=6, rings=4, mat=b.i[cols[k % 3]])
        if detail == 0:
            for k in range(5):
                add_sphere(mb, (-0.52 + k * 0.26, 0.0, 0.63), 0.07, segs=5, rings=3, mat=b.i[cols[(k + 1) % 3]])
    return {
        "structure": (mb, b.names), "extras": [],
        "attachments": [],
        "collision": {"node": "COL_FlowerBed", "shape": "box", "size_m": [1.8, 0.45, 1.1], "offset_m": [0.0, 0.0, 0.225]},
        "info": {"name_cn": "花坛", "name_en": "Flower Bed", "folder": "05_花坛_flower_bed", "height_m": 0.66},
        "features": ["1.82×1.12 白边矮石池 + 深色木压顶 + 泥土 + 5 个绿植球 + 红/黄/白花朵（detail0 额外顶层花）",
                     "碰撞盒 1.8×0.45×1.1；无交互挂点"],
    }


def build_bench(detail=0):
    # 木长椅：铁艺侧架 + 木座板 3 条 + 靠背 2 条 + 黄铜靠柱帽
    b = B(["wood", "wood_dark", "iron", "brass"])
    mb = b.mb
    if detail >= 2:
        mb.add_box((0, 0.0, 0.43), (1.72, 0.46, 0.08), mat=b.i["wood"], tile=1.0)
        mb.add_box((0, 0.26, 0.72), (1.72, 0.08, 0.42), mat=b.i["wood"], tile=1.0)
        for sx in (-0.72, 0.72):
            mb.add_box((sx, 0.02, 0.21), (0.08, 0.46, 0.42), mat=b.i["iron"], tile=1.0)
        return {
            "structure": (mb, b.names), "extras": [], "attachments": [],
            "collision": {"node": "COL_Bench", "shape": "box", "size_m": [1.9, 0.95, 0.62], "offset_m": [0.0, 0.0, 0.475]},
            "info": {"name_cn": "木长椅", "name_en": "Park Bench", "folder": "06_长椅_bench", "height_m": 0.95},
            "features": ["木长椅：铁艺侧架 + 木座板 + 靠背"],
        }
    # 座板 3 条（沿 X）
    for yy in (-0.17, -0.02, 0.13):
        add_beam(mb, (-0.86, yy, 0.44), (0.86, yy, 0.44), 0.135, 0.055, b.i["wood"])
    # 靠背 2 条（略后倾，位于 +Y 背面）
    for zz, yy in ((0.68, 0.245), (0.86, 0.27)):
        add_beam(mb, (-0.86, yy, zz), (0.86, yy, zz), 0.06, 0.135, b.i["wood"])
        if detail == 0:
            add_beam(mb, (-0.86, yy + 0.035, zz), (0.86, yy + 0.035, zz), 0.02, 0.03, b.i["wood_dark"])
    # 铁艺侧架
    for sx in (-0.72, 0.72):
        add_beam(mb, (sx, -0.16, 0.0), (sx, -0.16, 0.40), 0.065, 0.065, b.i["iron"])
        add_beam(mb, (sx, 0.20, 0.0), (sx, 0.255, 0.92), 0.065, 0.065, b.i["iron"])
        add_beam(mb, (sx, -0.22, 0.39), (sx, 0.24, 0.39), 0.065, 0.06, b.i["iron"])
        add_beam(mb, (sx, 0.25, 0.93), (sx, 0.25, 1.00), 0.075, 0.075, b.i["brass"])
        if detail == 0:
            add_beam(mb, (sx, -0.18, 0.56), (sx, 0.26, 0.56), 0.055, 0.055, b.i["iron"])
            add_beam(mb, (sx, -0.18, 0.56), (sx, -0.18, 0.44), 0.05, 0.05, b.i["iron"])
    if detail == 0:
        add_beam(mb, (-0.72, -0.18, 0.56), (0.72, -0.18, 0.56), 0.055, 0.055, b.i["iron"])
    return {
        "structure": (mb, b.names), "extras": [],
        "attachments": [("ATT_Bench_Seat", (0.0, -0.04, 0.46), {"role": "seat", "width_m": 1.6, "depth_m": 0.45, "interact_radius_m": 1.6})],
        "collision": {"node": "COL_Bench", "shape": "box", "size_m": [1.9, 0.95, 0.62], "offset_m": [0.0, 0.0, 0.475]},
        "info": {"name_cn": "木长椅", "name_en": "Park Bench", "folder": "06_长椅_bench", "height_m": 0.98},
        "features": ["铁艺侧架 + 3 条木座板 + 2 条靠背 + 扶手 + 黄铜靠柱帽",
                     "碰撞盒 1.9×0.95×0.62；挂点 ATT_Bench_Seat"],
    }


SPECS = {
    "lamp": build_lamp, "signpost": build_signpost, "fence": build_fence,
    "crate": build_crate, "flower_bed": build_flower_bed, "bench": build_bench,
}
ORDER = ["lamp", "signpost", "fence", "crate", "flower_bed", "bench"]


def build_asset(slug, draft=False, do_render=True, do_glb=True):
    fn = SPECS[slug]
    t0 = time.time()
    r0 = fn(0)
    info = r0["info"]
    folder = os.path.join(STREET_ROOT, info["folder"])
    renders = os.path.join(folder, "renders")
    os.makedirs(renders, exist_ok=True)
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_col = core.get_collection("COL")
    col_att = core.get_collection("ATT")
    mats = make_street_materials()
    col_mat = make_collision_material()

    res = {lod: fn(lod) for lod in (0, 1, 2)}
    lod_objs = {}
    lod_tris = {}
    for lod in (0, 1, 2):
        r = res[lod]
        smb, snames = r["structure"]
        objs = [smb.to_object("SM_Structure_LOD%d" % lod, [mats[n] for n in snames], col_asset)]
        tris = {"structure": smb.tri_count()}
        for ex in r["extras"]:
            ename = ex["name"] if lod == 0 else "%s_LOD%d" % (ex["name"], lod)
            eob = ex["mb"].to_object(ename, [mats[n] for n in ex["names"]], col_asset)
            if ex.get("parent"):
                pov = ex.get("pivot_origin", (0.0, 0.0, 0.0))
                pname = ex["parent"] if lod == 0 else "%s_LOD%d" % (ex["parent"], lod)
                pivot = core.add_empty(pname, pov, col_asset, size=0.15)
                eob.parent = pivot
                eob.location = (0.0, 0.0, 0.0)
                objs.append(pivot)
            objs.append(eob)
            tris[ex["name"].lower()] = ex["mb"].tri_count()
        lod_objs[lod] = objs
        lod_tris[lod] = tris

    col_info = r0["collision"]
    col_mb = MeshBuilder()
    col_mb.add_box((0.0, 0.0, 0.0), tuple(col_info["size_m"]), mat=0, tile=1.0)
    col_ob = col_mb.to_object(col_info["node"], [col_mat], col_col)
    col_ob.location = tuple(col_info["offset_m"])

    att_empties = []
    for an, ap, props in r0["attachments"]:
        att_empties.append(core.add_empty(an, ap, col_att, props, size=0.15))

    for lod in (1, 2):
        for ob in lod_objs[lod]:
            ob.hide_render = True
            ob.hide_viewport = True
    col_ob.hide_render = True
    col_ob.hide_viewport = True

    bpy.context.view_layer.update()   # 让父子层级（LidPivot → Lid）的 matrix_world 生效后再取包围盒
    lo, hi = core.object_bounds(lod_objs[0])
    core.build_studio(scene, (lo.x, lo.y, lo.z), (hi.x, hi.y, hi.z), style="town", draft=draft,
                      res=(640 if draft else 900), samples=(24 if draft else 40),
                      az_deg=-35.0, el_deg=16.0, lens=50.0, fill=0.80,
                      cam_target=((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, (lo.z + hi.z) * 0.46),
                      look=STYLIZED_LOOK)
    blend = os.path.join(folder, slug + ".blend")
    core.save_blend(blend)

    lod_entries = []
    lod_switch = [0, 35, 90]
    for lod in (0, 1, 2):
        entry = {"level": lod, "glb": "%s_lod%d.glb" % (slug, lod),
                 "tris": sum(lod_tris[lod].values()), "breakdown": lod_tris[lod], "suggested_switch_m": lod_switch[lod]}
        if do_glb:
            core.export_glb(os.path.join(folder, entry["glb"]), list(lod_objs[lod]) + [col_ob] + att_empties)
        lod_entries.append(entry)

    raw_lods = {lod: "renders/raw_lod_%d.png" % lod for lod in (0, 1, 2)}
    if do_render:
        core.render_to(scene, os.path.join(renders, "raw_preview.png"), res=(640 if draft else 900), samples=(24 if draft else 40))
        for lod in (0, 1, 2):
            for l2, objs in lod_objs.items():
                for ob in objs:
                    ob.hide_render = (l2 != lod)
            core.render_to(scene, os.path.join(renders, "raw_lod_%d.png" % lod), res=(300 if draft else 400), samples=(8 if draft else 12))
        for l2, objs in lod_objs.items():
            for ob in objs:
                ob.hide_render = (l2 != 0)

    def jsonable(v):
        if isinstance(v, (list, tuple)):
            return [jsonable(x) for x in v]
        if isinstance(v, (int, float, str, bool)) or v is None:
            return v
        try:
            return float(v)
        except Exception:
            return str(v)

    att_meta = []
    for e in att_empties:
        props = {k: jsonable(e[k]) for k in e.keys()}
        att_meta.append({"name": e.name, "role": props.get("role", ""),
                         "position_m": [round(e.location.x, 3), round(e.location.y, 3), round(e.location.z, 3)],
                         "extras": props})

    dep = float(info.get("height_m", hi.z - lo.z))
    meta = {
        "asset": slug, "name_cn": info["name_cn"], "name_en": info["name_en"],
        "category": "08_街道设施", "kind": "street_furniture", "landmark_type": slug, "version": "1.0",
        "coordinate_system": "blender_z_up_meters",
        "gltf_axis_note": "导出 glTF 为 Y 轴向上：(x, y, z)_blender -> (x, z, -y)_gltf",
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "blend": slug + ".blend",
        "footprint_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2)], "height_m": round(hi.z, 2),
        "dimensions_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
        "lods": lod_entries,
        "collision": col_info,
        "attachments": att_meta,
        "state_nodes": info.get("state_nodes", {}),
        "materials": [{"key": k, "name": mats[k].name, "type": "textured" if k in TEX_KEYS else "pbr"}
                      for k in TEX_KEYS + PBR_KEYS],
        "textures": {k: {"albedo": "../_共享/textures/%s_albedo.png" % k,
                         "normal": "../_共享/textures/%s_normal.png" % k,
                         "roughness": "../_共享/textures/%s_rough.png" % k} for k in TEX_KEYS},
        "features": r0["features"],
        "renders": {"preview": "preview.png", "raw_preview": "renders/raw_preview.png",
                    "lod_sheet": "lod_sheet.png", "raw_lods": {str(k): v for k, v in raw_lods.items()}},
        "rebuild": "blender -b --factory-startup --python %s -- --only=%s" % (BUILD_SCRIPT, slug),
    }
    core.write_meta(folder, meta)
    write_readme(folder, meta)
    print("STREET DONE", slug, "tris:", {k: sum(v.values()) for k, v in lod_tris.items()}, "%.1fs" % (time.time() - t0))
    return meta


def write_readme(folder, meta):
    L = []
    L.append("# %s（%s）" % (meta["name_cn"], meta["name_en"]))
    L.append("")
    L.append("08_街道设施标准资产，`landmark_type = %s`；运行时 `pp_landmarks.gd` 通过 catalog `placeholders.landmarks[%s] → asset_id` 加载本资产。" % (meta["landmark_type"], meta["landmark_type"]))
    L.append("")
    L.append("![preview](preview.png)")
    L.append("")
    L.append("## 规格")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|---|---|")
    L.append("| 整体尺寸 (m) | %.2f × %.2f × %.2f |" % tuple(meta["dimensions_m"]))
    L.append("| 碰撞体 | `%s` 盒 %.2f × %.2f × %.2f m（offset %s，Blender Z-up） |" % (
        meta["collision"]["node"], meta["collision"]["size_m"][0], meta["collision"]["size_m"][1], meta["collision"]["size_m"][2], meta["collision"]["offset_m"]))
    sn = meta.get("state_nodes") or {}
    if sn:
        L.append("| 交互状态节点 | `%s`（%s） |" % (sn.get("interactive_node", ""), sn.get("state", "")))
    L.append("")
    L.append("## 资产要点")
    L.append("")
    for f in meta["features"]:
        L.append("- %s" % f)
    L.append("")
    L.append("## LOD")
    L.append("")
    L.append("| LOD | GLB | 三角面 | 建议切换距离 |")
    L.append("|---|---|---|---|")
    for l in meta["lods"]:
        L.append("| LOD%d | `%s` | %d | %s |" % (l["level"], l["glb"], l["tris"], "0 m" if l["level"] == 0 else "≈%d m" % l["suggested_switch_m"]))
    L.append("")
    L.append("每个 LOD GLB 含 `SM_Structure_LOD<n>` + 交互节点 + `%s` + 全部 `ATT_*`。" % meta["collision"]["node"])
    L.append("")
    L.append("## 节点结构")
    L.append("")
    L.append("- `SM_Structure_LOD<n>`：主体件")
    if meta["landmark_type"] == "lamp":
        L.append("- `Lantern`：发光灯罩网格（亮/灭由运行时 `apply_state` 覆盖材质）")
    elif meta["landmark_type"] == "signpost":
        L.append("- `Board`：牌面网格（已读/未读由运行时 `apply_state` 覆盖材质）")
    elif meta["landmark_type"] == "crate":
        L.append("- `LidPivot`（空节点，箱背铰链）→ `Lid`（盖板网格）；开盖时绕 X 旋转 `LidPivot` -72°")
    L.append("- `%s`：碰撞代理盒（运行时剔除不渲染，碰撞以 landmarks.json 为准）" % meta["collision"]["node"])
    L.append("- `ATT_*`：交互挂点")
    L.append("")
    if meta["attachments"]:
        L.append("## 交互挂点")
        L.append("")
        L.append("| 节点 | 角色 | 位置（Blender Z-up，米） |")
        L.append("|---|---|---|")
        for a in meta["attachments"]:
            L.append("| `%s` | %s | (%.2f, %.2f, %.2f) |" % (a["name"], a["role"], a["position_m"][0], a["position_m"][1], a["position_m"][2]))
        L.append("")
    L.append("## 重建")
    L.append("")
    L.append("```powershell")
    L.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_street.py" -- --only=%s' % meta["asset"])
    L.append("```")
    L.append("")
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("Wrote", os.path.join(folder, "README.md"))


def write_category_readme():
    L = []
    L.append("# 08_街道设施")
    L.append("")
    L.append("标准化街道设施资产库：路牌 / 街灯 / 木围栏 / 木箱 / 花坛 / 长椅；每套含 `.blend`、LOD0-2 GLB、预览、`meta.json`、`README.md`。")
    L.append("")
    L.append("皮肤：`bright_natural_stylized_v1`（V1.0 明亮自然风格化 3D：干净明亮贴图 + 柔和手绘感渐变 + 明快自然棚拍）。")
    L.append("")
    L.append("asset slug 与地图运行时 `landmarks.json` 的 `type` 同名（`lamp` / `signpost` / `fence` / `crate` / `flower_bed` / `bench`），")
    L.append("由 `game/data/assets/catalog.json` 的 `placeholders.landmarks[type] → asset_id` 直接映射；运行时 `pp_landmarks.gd` 加载 LOD0 GLB。")
    L.append("交互节点约定：街灯 `Lantern`（亮/灭）、路牌 `Board`（已读/未读）、木箱 `LidPivot → Lid`（开盖 -72°）。")
    L.append("")
    L.append("![总览](00_总览.png)")
    L.append("")
    L.append("| 目录 | 设施 | 尺寸 X×Y×Z (m) | 碰撞盒 | LOD0/1/2 三角面 | 挂点 |")
    L.append("|---|---|---|---|---|---|")
    rows = [("01_街灯_lamp", "lamp", "街灯 Street Lamp"), ("02_路牌_signpost", "signpost", "路牌 Signpost"),
            ("03_木围栏_fence", "fence", "木围栏 Wooden Fence"), ("04_木箱_crate", "crate", "木箱 Wooden Crate"),
            ("05_花坛_flower_bed", "flower_bed", "花坛 Flower Bed"), ("06_长椅_bench", "bench", "木长椅 Park Bench")]
    for folder, slug, title in rows:
        mp = os.path.join(STREET_ROOT, folder, "meta.json")
        if not os.path.exists(mp):
            continue
        with open(mp, encoding="utf-8") as f:
            m = json.load(f)
        L.append("| [`%s`](%s/README.md) | %s | %.2f × %.2f × %.2f | `%s` %.2f×%.2f×%.2f | %s | %d |" % (
            folder, folder, title, m["dimensions_m"][0], m["dimensions_m"][1], m["dimensions_m"][2],
            m["collision"]["node"], m["collision"]["size_m"][0], m["collision"]["size_m"][1], m["collision"]["size_m"][2],
            " / ".join(format(l["tris"], ",") for l in m["lods"]), len(m["attachments"])))
    L.append("")
    L.append("待建设：垃圾桶、邮筒，以及运行时其余地标类型（`well` 石砌水井、`market_stall` 集市木摊、`barrel` 木桶、`hay_bale` 干草垛、`boat` 小木船）。")
    L.append("")
    L.append("## 重建 / 校验 / 预览")
    L.append("")
    L.append("```powershell")
    L.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_street.py" -- --all')
    L.append('& "C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe" -I "blender\\场景素材\\_共享\\scripts\\finalize_street.py"')
    L.append('& "C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe" -I "blender\\场景素材\\_共享\\scripts\\verify_street.py"')
    L.append("```")
    L.append("")
    with open(os.path.join(STREET_ROOT, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in argv
    no_render = "--no-render" in argv
    no_glb = "--no-glb" in argv
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    targets = ORDER if (only is None) else only
    ensure_textures()
    for slug in targets:
        if slug not in SPECS:
            print("skip unknown:", slug)
            continue
        print("=" * 70)
        print("BUILD STREET", slug, "draft" if draft else "final")
        build_asset(slug, draft=draft, do_render=not no_render, do_glb=not no_glb)
    write_category_readme()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
