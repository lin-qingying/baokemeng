# -*- coding: utf-8 -*-
"""13 · 触手 / 头足形 — 「翠须章 / EMERALD CEPHALOPOD」

Squid / octopus spirit template: pearl-jade mantle with side fins, big emerald
slit-pupil eyes, gold beak, eight curling pearl tentacles with gold sucker
rings and emerald gems. Mantle chain FK, 2 fins FK, 8 tentacle IK chains (4
bones each, IK/FK switch), custom IK controls for every tentacle.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "13",
    "cn": "触手头足形",
    "en": "CEPHALOPOD / TENTACLE",
    "slug": "cephalopod",
    "creature_cn": "翠须章",
    "creature_en": "EMERALD CEPHALOPOD",
    "blurb": "触手/头足形基础模板 · 8 条 4 节触手 IK + 外套膜/侧鳍 FK，IK/FK 切换",
}

N_TENT = 8
LEN_SCALE = [1.05, 1.12, 1.02, 0.92, 0.92, 1.02, 1.12, 1.05]

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.01": {"rot": (0.0, -1.5, -2.0)},
        "Body.02": {"rot": (-2.0, -2.0, -3.0)},
        "Body.03": {"rot": (-3.0, -3.0, -3.0)},
        "Fin.L": {"rot": (-6.0, 8.0, 0.0)},
        "Fin.R": {"rot": (-6.0, -8.0, 0.0)},
        "IK.Tentacle01": {"loc": (0.04, -0.04, 0.10)},
        "IK.Tentacle04": {"loc": (0.03, 0.03, 0.06)},
        "IK.Tentacle06": {"loc": (-0.03, 0.03, 0.06)},
        "IK.Tentacle08": {"loc": (-0.04, -0.04, 0.10)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.01": {"rot": (-6.0, 4.0, 8.0)},
        "Body.02": {"rot": (-6.0, 6.0, 8.0)},
        "Body.03": {"rot": (-6.0, 6.0, 6.0)},
        "Fin.L": {"rot": (-14.0, 18.0, 8.0)},
        "Fin.R": {"rot": (-14.0, -18.0, -8.0)},
        "IK.Tentacle01": {"loc": (0.10, -0.08, 0.30), "rot": (-20.0, 0.0, 0.0)},
        "IK.Tentacle02": {"loc": (0.06, 0.04, 0.18)},
        "IK.Tentacle03": {"loc": (0.02, 0.08, 0.26)},
        "IK.Tentacle05": {"loc": (-0.02, 0.08, 0.24)},
        "IK.Tentacle06": {"loc": (-0.06, 0.04, 0.16)},
        "IK.Tentacle08": {"loc": (-0.10, -0.08, 0.30), "rot": (-20.0, 0.0, 0.0)},
    },
}


def _tentacle_pts(i):
    a = math.radians(22.5 + i * 45.0)
    dx, dy = math.cos(a), math.sin(a)
    ls = LEN_SCALE[i]
    C = Vector((0.0, 0.01, 0.0))
    p = [Vector((C.x + dx * 0.14, C.y + dy * 0.14, 0.63)),
         Vector((C.x + dx * 0.30 * ls, C.y + dy * 0.30 * ls, 0.47)),
         Vector((C.x + dx * 0.46 * ls, C.y + dy * 0.46 * ls, 0.29)),
         Vector((C.x + dx * 0.56 * ls, C.y + dy * 0.56 * ls, 0.15)),
         Vector((C.x + dx * 0.62 * ls, C.y + dy * 0.62 * ls, 0.075)),
         Vector((C.x + dx * 0.68 * ls, C.y + dy * 0.68 * ls, 0.09))]
    return p, dx, dy


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.08
    b.cam_fill = 0.88
    b.cam_target = (0.0, 0.02, 0.66)
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Body.01", (0, 0.0, 0.63), (0, 0.035, 0.82), "Root", True, "1 · 躯干与颈")
    b.bone("Body.02", (0, 0.035, 0.82), (0, 0.085, 1.02), "Body.01", True, "1 · 躯干与颈")
    b.bone("Body.03", (0, 0.085, 1.02), (0, 0.15, 1.30), "Body.02", True, "1 · 躯干与颈")
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.bone(f"Fin.{side}", (sx * 0.10, 0.10, 0.98), (sx * 0.34, 0.22, 1.22), "Body.03", True, "4 · 尾 / 翼 / 饰")
    tent_data = []
    for i in range(N_TENT):
        pts, dx, dy = _tentacle_pts(i)
        names = [f"T{i + 1:02d}.{j + 1:02d}" for j in range(4)]
        # 4 bones follow p0->p1->p2->p3->p5
        segs = [pts[0], pts[1], pts[2], pts[3], pts[5]]
        for j in range(4):
            b.bone(names[j], segs[j], segs[j + 1], "Body.01" if j == 0 else names[j - 1], True, "3 · 四肢与附肢")
        b.ik_limb(f"Tentacle{i + 1:02d}", "", names[3], names[3], names[3], pole_pos=None,
                  joint_pos=tuple(pts[5]), ctrl_pos=(pts[5].x, pts[5].y, 0.045), chain_count=4,
                  copy_rot=False, ctrl_size=0.11, calibrate=False,
                  ctrl_name=f"IK.Tentacle{i + 1:02d}", target_name=f"Target.Tentacle{i + 1:02d}",
                  parent_ctrl=None)
        tent_data.append((pts, dx, dy, names))
    b.finish_rig()

    # ------------------------------------------------------------------ mantle
    centers = cr_points([(0, 0.0, 0.66), (0, 0.035, 0.78), (0, 0.07, 0.92), (0, 0.105, 1.06),
                         (0, 0.13, 1.18), (0, 0.155, 1.28), (0, 0.165, 1.34)], 3)
    n = len(centers)
    rx = cr_scalar([0.14, 0.245, 0.285, 0.25, 0.19, 0.12, 0.055], n)
    ry = cr_scalar([0.135, 0.22, 0.255, 0.225, 0.17, 0.108, 0.05], n)
    b.add_part("Body.Mantle", tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Body.01", "Body.02", "Body.03"], blend=0.40), group="Body", subsurf=2)
    # jade back plates on the mantle
    for i, (pts, wd, mk, bn) in enumerate((
        ([(0, -0.01, 0.90), (0, 0.03, 0.98), (0, 0.07, 1.06), (0, 0.11, 1.12)], 0.085, "玉青 · Jade", "Body.01"),
        ([(0, 0.07, 1.10), (0, 0.10, 1.17), (0, 0.125, 1.24), (0, 0.145, 1.31)], 0.072, "翠青 · JadeLight", "Body.02"),
        ([(0, -0.075, 0.78), (0, -0.01, 0.80), (0, 0.05, 0.84), (0, 0.10, 0.90)], 0.070, "玉青 · Jade", "Body.01"),
    )):
        lf = blade(pts, wd, 0.032, up_hint=(1, 0, 0.05),
                   profile=(0.46, 0.88, 1.0, 0.94, 0.76, 0.5, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Mantle.Plate{i}", lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)
    for i, (p, ax, rr) in enumerate((((0, -0.005, 0.74), (0, 0.15, 0.99), 0.235), ((0, 0.085, 1.07), (0, 0.22, 0.975), 0.238),
                                     ((0, 0.135, 1.215), (0, 0.25, 0.97), 0.165))):
        ring = torus(p, rr, 0.013, axis=ax, major_seg=28, minor_seg=6, r_second=0.022)
        bn = ["Body.01", "Body.02", "Body.03"][i]
        b.add_part(f"Mantle.Ring{i}", ring, "太阳金 · Gold", weights={bn: 1.0}, group="Accents", subsurf=1)
    b.add_gem("Mantle.FrontGem", (0, -0.235, 0.945), 0.060, direction=(0, -0.95, 0.31), material="翡翠 · Emerald",
              sides=8, weights={"Body.02": 1.0}, group="Accents", bezel_minor=0.10)
    b.add_gem("Mantle.TopGem", (0, 0.13, 1.375), 0.044, direction=(0, 0.30, 0.95), material="翡翠 · Emerald",
              sides=8, weights={"Body.03": 1.0}, group="Accents", bezel_minor=0.11)

    # ------------------------------------------------------------------ side fins
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bn = {f"Fin.{side}": 1.0}
        ctrl = [(sx * 0.11, 0.09, 0.985), (sx * 0.25, 0.13, 1.065), (sx * 0.39, 0.19, 1.17),
                (sx * 0.50, 0.24, 1.27)]
        fin = blade(ctrl, 0.135, 0.030, up_hint=(sx * 0.45, -0.25, 0.86),
                    profile=(0.42, 0.80, 1.0, 1.0, 0.92, 0.74, 0.52, 0.30, 0.12, 0.04), samples=12, sides=10)
        b.add_part(f"Fin.{side}.Blade", fin, "翠青 · JadeLight" if side == "L" else "玉青 · Jade",
                   weights=bn, group="Limbs", subsurf=1)
        rib = tube(cr_points([Vector(p) + Vector((0, 0.02, 0.012)) for p in ctrl[:4]], 3), 0.010, sides=6)
        b.add_part(f"Fin.{side}.Rib", rib, "太阳金 · Gold", weights=bn, group="Accents", subsurf=1)
        b.add_gem(f"Fin.{side}.Gem", (sx * 0.115, 0.055, 1.015), 0.034, direction=(sx * 0.5, -0.35, 0.79),
                  material="翡翠 · Emerald", sides=8, weights=bn, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ face
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.72, -0.66, 0.22)).normalized()
        c0 = Vector((sx * 0.208, -0.095, 0.765)) + out * 0.006
        b.add_eye(side, c0, out, (0, 0, 1), 0.086, iris="瞳绿 · Iris Emerald", aspect=1.06,
                  iris_ratio=0.74, pupil_ratio=0.48, slit=True, socket_scale=1.10,
                  bone="Body.01", group="Face", glint_scale=0.20)
        # jade cheek fringe
        cheek = blade([(sx * 0.16, -0.08, 0.67), (sx * 0.24, -0.05, 0.65), (sx * 0.31, 0.0, 0.62)],
                      0.050, 0.022, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.44, 0.88, 1.0, 0.92, 0.7, 0.44, 0.2, 0.05), samples=8, sides=8)
        b.add_part(f"Face.Cheek.{side}", cheek, "玉青 · Jade", weights={"Body.01": 1.0}, group="Face", subsurf=1)
    # golden beak + small smile line
    beak = cr_points([(0, -0.185, 0.665), (0, -0.235, 0.645), (0, -0.255, 0.605), (0, -0.25, 0.575)], 3)
    b.add_part("Face.Beak", tube(beak, cr_scalar([0.050, 0.044, 0.032, 0.018, 0.005], len(beak)), sides=10),
               "太阳金 · Gold", weights={"Body.01": 1.0}, group="Face", subsurf=1)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        pts = cr_points([(sx * 0.045, -0.225, 0.64), (sx * 0.085, -0.20, 0.632), (sx * 0.115, -0.165, 0.632)], 3)
        b.add_part(f"Face.Smile.{side}", tube(pts, 0.006, sides=6), "墨黑 · Onyx",
                   weights={"Body.01": 1.0}, group="Face", subsurf=1)

    # ------------------------------------------------------------------ tentacles
    r_ctrl = [0.078, 0.072, 0.064, 0.055, 0.046, 0.037, 0.028, 0.019, 0.010]
    for i in range(N_TENT):
        pts, dx, dy, names = tent_data[i]
        dense = cr_points(pts, 3)
        n = len(dense)
        r = cr_scalar(r_ctrl, n)
        wfn = W(names, blend=0.36)
        b.add_part(f"Tentacle.{i + 1:02d}", tube(dense, r, r, sides=10, up_hint=(dx, dy, 0.2)),
                   "珍珠 · Pearl" if i % 2 == 0 else "暖白 · Ivory", weights=wfn, group="Limbs", subsurf=2)
        # gold sucker rings
        for frac in (0.34, 0.58):
            idx = min(n - 2, int(frac * (n - 1)))
            c = dense[idx]
            tan = (dense[idx + 1] - dense[idx - 1]).normalized()
            ring = torus(c, r[idx] * 1.12, 0.010, axis=tan, major_seg=18, minor_seg=6)
            b.add_part(f"Tentacle.{i + 1:02d}.Ring{int(frac * 100)}", ring, "太阳金 · Gold",
                       weights=wfn, group="Accents", subsurf=1)
        # emerald gem near the tip
        idx = min(n - 2, int(0.78 * (n - 1)))
        c = dense[idx] + Vector((dx * 0.035, dy * 0.035, 0.02))
        b.add_gem(f"Tentacle.{i + 1:02d}.Gem", tuple(c), 0.028, direction=(dx * 0.6, dy * 0.6, 0.75),
                  material="翡翠 · Emerald", sides=8, weights=wfn, group="Accents", bezel_minor=0.13)
