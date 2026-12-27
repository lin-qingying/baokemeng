# -*- coding: utf-8 -*-
"""04 · 翼兽形（龙形）— 「碧霄龙 / EMERALD DRAKE」

Four-legged dragon template with large membrane wings: pearl body, jade dorsal
plates, emerald wing membranes and eyes, gold horns / claws / collars.
4 legs IK + 2 wings IK (pole targets), 3-segment neck, jaw, 5-bone tail FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, grid_surface, cr_points, cr_scalar

SPEC = {
    "number": "04",
    "cn": "翼兽形",
    "en": "WINGED QUADRUPED",
    "slug": "wyvern",
    "creature_cn": "碧霄龙",
    "creature_en": "EMERALD DRAKE",
    "blurb": "翼兽/龙形基础模板 · 4 足 + 2 翼 IK，三节颈/颌/五节尾 FK",
}

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (0.0, -1.0, -2.0)},
        "Chest": {"rot": (1.0, 0.0, -1.5)},
        "Neck.01": {"rot": (-2.0, -1.0, -4.0)},
        "Neck.02": {"rot": (-2.0, -1.0, -5.0)},
        "Neck.03": {"rot": (-2.0, -1.0, -5.0)},
        "Head": {"rot": (2.0, -3.0, -8.0)},
        "IK.Wing.L": {"loc": (0.08, 0.02, 0.14)},
        "IK.Wing.R": {"loc": (-0.05, 0.02, 0.08)},
        "IK.Fore.R": {"loc": (0.0, -0.07, 0.05), "rot": (-8.0, 0.0, 0.0)},
        "Tail.01": {"rot": (-2.0, 0.0, -8.0)},
        "Tail.02": {"rot": (-2.0, 0.0, -10.0)},
        "Tail.03": {"rot": (0.0, 0.0, -10.0)},
        "Tail.04": {"rot": (3.0, 0.0, -8.0)},
        "Tail.05": {"rot": (4.0, 0.0, -6.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (-2.0, 1.5, 4.0)},
        "Chest": {"rot": (-1.0, 0.0, 3.0)},
        "Neck.01": {"rot": (-4.0, -2.0, 5.0)},
        "Neck.02": {"rot": (-4.0, -2.0, 5.0)},
        "Neck.03": {"rot": (-3.0, -2.0, 4.0)},
        "Head": {"rot": (-2.0, -3.0, 8.0)},
        "Jaw": {"rot": (17.0, 0.0, 0.0)},
        "IK.Wing.L": {"loc": (0.16, -0.02, 0.36)},
        "IK.Wing.R": {"loc": (-0.10, -0.02, 0.28)},
        "IK.Fore.R": {"loc": (-0.02, -0.16, 0.22), "rot": (-22.0, 0.0, 0.0)},
        "IK.Hind.L": {"loc": (0.03, 0.06, 0.0)},
        "Tail.01": {"rot": (-6.0, 0.0, 12.0)},
        "Tail.02": {"rot": (-6.0, 0.0, 15.0)},
        "Tail.03": {"rot": (-4.0, 0.0, 16.0)},
        "Tail.04": {"rot": (2.0, 0.0, 14.0)},
        "Tail.05": {"rot": (6.0, 0.0, 12.0)},
    },
}

TAIL_CTRL = [(0, 0.52, 0.76), (-0.06, 0.70, 0.70), (-0.16, 0.88, 0.58), (-0.28, 1.04, 0.50),
             (-0.40, 1.20, 0.51), (-0.52, 1.33, 0.63), (-0.62, 1.43, 0.80)]
TAIL_PTS = [(0, 0.52, 0.76), (-0.06, 0.70, 0.70), (-0.16, 0.88, 0.58), (-0.28, 1.04, 0.50),
            (-0.40, 1.20, 0.51), (-0.52, 1.33, 0.63), (-0.62, 1.43, 0.80)]

WING_L = {"sh": (0.22, -0.02, 1.00), "el": (0.50, -0.02, 1.22), "wr": (0.76, -0.08, 1.30),
          "tip": (1.16, -0.12, 1.06)}
WING_R = {k: (-v[0], v[1], v[2]) for k, v in WING_L.items()}

A_CTRL_BASE = [(0.22, -0.02, 0.99), (0.50, -0.02, 1.21), (0.76, -0.08, 1.29), (0.97, -0.10, 1.21),
               (1.16, -0.12, 1.06)]
B_CTRL_BASE = [(0.23, 0.10, 0.80), (0.40, 0.10, 0.88), (0.52, 0.04, 0.74), (0.66, 0.04, 0.86),
               (0.78, 0.01, 0.66), (0.90, -0.02, 0.82), (1.01, -0.05, 0.66), (1.10, -0.09, 0.92),
               (1.16, -0.12, 1.06)]


def _resample(ctrl, n):
    dense = cr_points(ctrl, 8)
    m = len(dense)
    return [dense[int(round(i * (m - 1) / (n - 1)))] for i in range(n)]


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.35
    b.cam_fill = 0.94
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.25), None, True, "0 · 总控")
    b.bone("Body", (0, 0.25, 0.80), (0, -0.05, 0.86), "Root", True, "1 · 躯干与颈")
    b.bone("Chest", (0, -0.05, 0.86), (0, -0.38, 0.88), "Body", True, "1 · 躯干与颈")
    b.bone("Neck.01", (0, -0.38, 0.90), (0, -0.49, 1.07), "Chest", True, "1 · 躯干与颈")
    b.bone("Neck.02", (0, -0.49, 1.07), (0, -0.56, 1.24), "Neck.01", True, "1 · 躯干与颈")
    b.bone("Neck.03", (0, -0.56, 1.24), (0, -0.62, 1.40), "Neck.02", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.62, 1.40), (0, -0.88, 1.45), "Neck.03", True, "2 · 头部")
    b.bone("Jaw", (0, -0.68, 1.37), (0, -0.95, 1.34), "Head", True, "2 · 头部")
    for i in range(len(TAIL_CTRL) - 1):
        nm = f"Tail.{i + 1:02d}"
        b.bone(nm, TAIL_CTRL[i], TAIL_CTRL[i + 1], "Body" if i == 0 else f"Tail.{i:02d}", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.06", TAIL_PTS[5], TAIL_PTS[6], "Tail.05", True, "4 · 尾 / 翼 / 饰")

    for side, sx in (("L", 1.0), ("R", -1.0)):
        # fore
        b.bone(f"Upper.Fore.{side}", (sx * 0.25, -0.30, 0.81), (sx * 0.25, -0.27, 0.49), "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Fore.{side}", (sx * 0.25, -0.27, 0.49), (sx * 0.25, -0.33, 0.17), f"Upper.Fore.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Fore.{side}", (sx * 0.25, -0.33, 0.17), (sx * 0.25, -0.43, 0.04), f"Lower.Fore.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Fore", side, f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Foot.Fore.{side}",
                  pole_pos=(sx * 0.25, 0.14, 0.48), ctrl_pos=(sx * 0.25, -0.40, 0.02), ctrl_size=0.19)
        # hind
        b.bone(f"Upper.Hind.{side}", (sx * 0.27, 0.38, 0.81), (sx * 0.27, 0.30, 0.51), "Body", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Hind.{side}", (sx * 0.27, 0.30, 0.51), (sx * 0.27, 0.45, 0.19), f"Upper.Hind.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Hind.{side}", (sx * 0.27, 0.45, 0.19), (sx * 0.27, 0.36, 0.04), f"Lower.Hind.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Hind", side, f"Upper.Hind.{side}", f"Lower.Hind.{side}", f"Foot.Hind.{side}",
                  pole_pos=(sx * 0.27, -0.10, 0.52), ctrl_pos=(sx * 0.27, 0.38, 0.02), ctrl_size=0.19)
        # wing
        wd = WING_L if sx > 0 else WING_R
        sh, el, wr, tip = (Vector(wd[k]) for k in ("sh", "el", "wr", "tip"))
        b.bone(f"Upper.Wing.{side}", sh, el, "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Wing.{side}", el, wr, f"Upper.Wing.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hand.Wing.{side}", wr, tip, f"Lower.Wing.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Wing", side, f"Upper.Wing.{side}", f"Lower.Wing.{side}", f"Hand.Wing.{side}",
                  joint_pos=tuple(wr), ctrl_pos=tuple(wr + Vector((sx * 0.05, 0.04, -0.02))),
                  pole_pos=(sx * 0.62, -0.06, 1.58), ctrl_size=0.16, copy_rot=False)
    b.finish_rig()

    # ------------------------------------------------------------------ torso
    centers = cr_points([(0, -0.40, 0.86), (0, -0.22, 0.88), (0, 0.0, 0.88), (0, 0.22, 0.85),
                         (0, 0.42, 0.80), (0, 0.55, 0.74)], 3)
    n = len(centers)
    rx = cr_scalar([0.13, 0.245, 0.275, 0.255, 0.225, 0.17, 0.10], n)
    ry = cr_scalar([0.17, 0.27, 0.295, 0.28, 0.255, 0.20, 0.12], n)
    b.add_part("Body.Torso", tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Body", "Chest"], blend=0.45), group="Body", subsurf=2)

    # jade belly plates
    for i, (pts, wd) in enumerate((
        ([(0, -0.38, 0.76), (0, -0.30, 0.68), (0, -0.20, 0.66), (0, -0.10, 0.67)], 0.10),
        ([(0, -0.08, 0.68), (0, 0.02, 0.64), (0, 0.13, 0.64), (0, 0.24, 0.67)], 0.11),
        ([(0, 0.26, 0.68), (0, 0.35, 0.66), (0, 0.44, 0.67), (0, 0.52, 0.70)], 0.095),
    )):
        pl = blade(pts, wd, 0.03, up_hint=(1, 0, 0),
                   profile=(0.55, 0.9, 1.0, 0.95, 0.8, 0.55, 0.3, 0.08), samples=9, sides=10)
        b.add_part(f"BellyPlate.{i}", pl, "暖白 · Ivory" if i == 1 else "玉青 · Jade",
                   weights=W(["Body", "Chest"], blend=0.45), group="Body", subsurf=1)

    # ------------------------------------------------------------------ neck
    centers = cr_points([(0, -0.34, 0.90), (0, -0.43, 0.99), (0, -0.50, 1.09), (0, -0.56, 1.22),
                         (0, -0.60, 1.34), (0, -0.63, 1.42)], 3)
    n = len(centers)
    rx = cr_scalar([0.19, 0.17, 0.15, 0.13, 0.118, 0.11, 0.108], n)
    ry = cr_scalar([0.20, 0.18, 0.16, 0.14, 0.126, 0.118, 0.112], n)
    b.add_part("Body.Neck", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Chest", "Neck.01", "Neck.02", "Neck.03", "Head"], blend=0.27),
               group="Body", subsurf=2)

    # ------------------------------------------------------------------ head
    centers = cr_points([(0, -0.62, 1.42), (0, -0.72, 1.455), (0, -0.82, 1.43), (0, -0.92, 1.375),
                         (0, -0.985, 1.345)], 3)
    n = len(centers)
    rx = cr_scalar([0.15, 0.20, 0.17, 0.11, 0.062, 0.032], n)
    ry = cr_scalar([0.15, 0.19, 0.165, 0.115, 0.072, 0.036], n)
    b.add_part("Head.Skull", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    centers = cr_points([(0, -0.68, 1.345), (0, -0.78, 1.325), (0, -0.88, 1.315), (0, -0.965, 1.33)], 3)
    n = len(centers)
    rx = cr_scalar([0.12, 0.115, 0.075, 0.038], n)
    ry = cr_scalar([0.042, 0.040, 0.031, 0.02], n)
    b.add_part("Head.Jaw", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "暖白 · Ivory",
               weights={"Jaw": 1.0}, group="Head", subsurf=2)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.add_part(f"Head.Nostril.{side}", quad_sphere((sx * 0.032, -0.962, 1.378), (0.014, 0.020, 0.011), n=2),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
        pts = cr_points([(sx * 0.02, -0.972, 1.335), (sx * 0.085, -0.90, 1.33), (sx * 0.12, -0.80, 1.34),
                         (sx * 0.155, -0.71, 1.365)], 3)
        b.add_part(f"Head.MouthSeam.{side}", tube(pts, 0.007, sides=6), "墨黑 · Onyx",
                   weights={"Head": 1.0}, group="Head", subsurf=1)
        fang = tube([(sx * 0.06, -0.91, 1.355), (sx * 0.063, -0.916, 1.332), (sx * 0.066, -0.922, 1.312)],
                    [0.017, 0.012, 0.003], sides=6)
        b.add_part(f"Head.Fang.{side}", fang, "暖白 · Ivory", weights={"Head": 1.0}, group="Head", subsurf=1)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.56, -0.80, 0.22)).normalized()
        c = Vector((sx * 0.148, -0.765, 1.462)) + out * 0.005
        b.add_eye(side, c, out, (0, 0, 1), 0.068, iris="瞳金 · Iris Amber", aspect=1.02,
                  iris_ratio=0.72, pupil_ratio=0.46, slit=True, socket_scale=1.10, bone="Head", glint_scale=0.17)
        # main gold horns sweeping back + jade cheek spikes
        horn = blade([(sx * 0.115, -0.66, 1.545), (sx * 0.17, -0.58, 1.65), (sx * 0.24, -0.47, 1.745),
                      (sx * 0.31, -0.35, 1.80)], 0.040, 0.030, up_hint=(0.0, 0.9, 0.3),
                     profile=(0.62, 0.96, 1.0, 0.84, 0.58, 0.32, 0.12, 0.04), samples=10, sides=8)
        b.add_part(f"Head.Horn.{side}", horn, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        horn2 = blade([(sx * 0.15, -0.70, 1.52), (sx * 0.23, -0.66, 1.57), (sx * 0.31, -0.58, 1.60),
                       (sx * 0.39, -0.48, 1.59)], 0.032, 0.024, up_hint=(0.0, 0.3, 0.95),
                      profile=(0.55, 0.95, 1.0, 0.86, 0.6, 0.32, 0.12, 0.04), samples=9, sides=8)
        b.add_part(f"Head.Horn2.{side}", horn2, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        cheek = blade([(sx * 0.16, -0.74, 1.36), (sx * 0.23, -0.67, 1.34), (sx * 0.29, -0.57, 1.33),
                       (sx * 0.33, -0.46, 1.34)], 0.055, 0.026, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Head.CheekFin.{side}", cheek, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
        brow = blade([(sx * 0.055, -0.74, 1.545), (sx * 0.12, -0.70, 1.555), (sx * 0.19, -0.62, 1.565),
                      (sx * 0.25, -0.53, 1.575)], 0.030, 0.014, up_hint=(0.0, 0.35, 0.94),
                     profile=(0.44, 0.88, 1.0, 0.9, 0.7, 0.44, 0.22, 0.05), samples=8, sides=8)
        b.add_part(f"Head.Brow.{side}", brow, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)

    b.add_gem("Head.ForeheadGem", (0, -0.70, 1.635), 0.050, direction=(0, -0.22, 0.975),
              material="翡翠 · Emerald", sides=8, weights={"Head": 1.0}, bezel_minor=0.11)
    for i, (pts, wd, mk, uh) in enumerate((
        ([(0, -0.64, 1.61), (0, -0.58, 1.70), (0, -0.48, 1.775), (0, -0.35, 1.81)], 0.082, "玉青 · Jade", (1, 0, 0)),
        ([(0.085, -0.65, 1.59), (0.14, -0.58, 1.675), (0.20, -0.48, 1.735), (0.26, -0.36, 1.75)], 0.060, "翠青 · JadeLight", (0.3, 0.3, 0.9)),
        ([(-0.085, -0.65, 1.59), (-0.14, -0.58, 1.675), (-0.20, -0.48, 1.735), (-0.26, -0.36, 1.75)], 0.060, "翠青 · JadeLight", (-0.3, 0.3, 0.9)),
    )):
        lf = blade(pts, wd, 0.032, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.78, 0.54, 0.28, 0.06), samples=10, sides=8)
        b.add_part(f"Head.Crest{i}", lf, mk, weights={"Head": 1.0}, group="Head", subsurf=1)

    # neck collar + pendant
    collar = torus((0, -0.39, 0.94), 0.235, 0.016, axis=(0, -0.42, 0.91), major_seg=28, minor_seg=6, r_second=0.03)
    b.add_part("Collar.Ring", collar, "太阳金 · Gold", weights={"Chest": 1.0}, group="Accents", subsurf=1)
    b.add_gem("Collar.Pendant", (0, -0.585, 0.845), 0.046, direction=(0, -0.92, -0.38),
              material="翡翠 · Emerald", sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.11)

    # ------------------------------------------------------------------ wings
    for side, sx in (("L", 1.0), ("R", -1.0)):
        wd = WING_L if sx > 0 else WING_R
        sh, el, wr, tip = (Vector(wd[k]) for k in ("sh", "el", "wr", "tip"))
        wnames = [f"Upper.Wing.{side}", f"Lower.Wing.{side}", f"Hand.Wing.{side}"]
        A_ctrl = [Vector((sx * p[0], p[1], p[2])) for p in A_CTRL_BASE]
        B_ctrl = [Vector((sx * p[0], p[1], p[2])) for p in B_CTRL_BASE]
        NS, NT = 17, 7
        A = _resample(A_ctrl, NS)
        B = _resample(B_ctrl, NS)
        rows = []
        for i in range(NS):
            row = []
            for j in range(NT):
                t = j / (NT - 1)
                p = A[i].lerp(B[i], t)
                p.z += 0.045 * math.sin(math.pi * t) * (0.65 + 0.35 * math.sin(math.pi * i / (NS - 1)))
                row.append(p)
            rows.append(row)
        mem = grid_surface(rows, flip=False)
        b.add_part(f"Wing.{side}.Membrane", mem, "玉青 · Jade", weights=W(wnames, blend=0.34),
                   group="Limbs", subsurf=1, solidify=0.022, solidify_offset=0.0)
        # pearl wing arm along the leading edge
        arm_centers = cr_points([sh + Vector((-sx * 0.04, 0.02, 0.0)), sh, el, wr, tip], 3)
        n = len(arm_centers)
        ra = cr_scalar([0.070, 0.075, 0.068, 0.058, 0.048, 0.036, 0.025, 0.014], n)
        rb = cr_scalar([0.068, 0.072, 0.064, 0.056, 0.046, 0.034, 0.024, 0.014], n)
        b.add_part(f"Wing.{side}.Arm", tube(arm_centers, ra, rb, sides=10, up_hint=(0, 1, 0)), "珍珠 · Pearl",
                   weights=W(wnames, blend=0.30), group="Limbs", subsurf=2)
        # gold wing finger ribs radiating to trailing edge
        for fi, si in enumerate((8, 10, 12, 14)):
            target = B[si] + Vector((0, 0.0, 0.012))
            start = wr.lerp(tip, 0.05 + 0.22 * fi) + Vector((0, 0.015, 0.018))
            mid = (start + target) * 0.5 + Vector((sx * 0.03, 0.0, -0.035))
            rpts = cr_points([start, mid, target], 3)
            rib = tube(rpts, cr_scalar([0.020, 0.016, 0.012, 0.006], len(rpts)), sides=8)
            b.add_part(f"Wing.{side}.Finger{fi}", rib, "太阳金 · Gold",
                       weights={f"Hand.Wing.{side}": 1.0}, group="Limbs", subsurf=1)
        # shoulder ring + gem
        ring = torus(sh + Vector((sx * 0.02, -0.02, 0.0)), 0.088, 0.013, axis=(sx * 0.55, -0.35, 0.15),
                     major_seg=20, minor_seg=6)
        b.add_part(f"Wing.{side}.Ring", ring, "太阳金 · Gold", weights={f"Upper.Wing.{side}": 1.0}, group="Accents", subsurf=1)
        b.add_gem(f"Wing.{side}.Gem", sh + Vector((sx * 0.045, -0.075, 0.065)), 0.034,
                  direction=(sx * 0.4, -0.5, 0.77), material="翡翠 · Emerald", sides=8,
                  weights={f"Upper.Wing.{side}": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ dorsal plates + tail
    dorsal = [
        ("Dorsal.01", [(0, -0.33, 1.13), (0, -0.27, 1.20), (0, -0.19, 1.25), (0, -0.11, 1.27)], 0.070, "玉青 · Jade", "Chest"),
        ("Dorsal.02", [(0, -0.06, 1.16), (0, 0.02, 1.22), (0, 0.10, 1.25), (0, 0.18, 1.25)], 0.082, "玉青 · Jade", "Body"),
        ("Dorsal.03", [(0, 0.22, 1.11), (0, 0.29, 1.16), (0, 0.36, 1.18), (0, 0.43, 1.17)], 0.076, "翠青 · JadeLight", "Body"),
        ("Dorsal.04", [(0, 0.46, 1.04), (0, 0.53, 1.06), (0, 0.60, 1.06), (0, 0.66, 1.04)], 0.060, "玉青 · Jade", "Body"),
    ]
    for name, pts, wd, mk, bn in dorsal:
        lf = blade(pts, wd, 0.034, up_hint=(1, 0, 0.05),
                   profile=(0.45, 0.88, 1.0, 0.93, 0.74, 0.5, 0.26, 0.05), samples=9, sides=8)
        b.add_part(name, lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)
        b.add_gem(name + ".Gem", (pts[0][0], pts[0][1] - 0.004, pts[0][2] + 0.042), 0.026,
                  direction=(0, -0.55, 0.83), material="翡翠 · Emerald", sides=8,
                  weights={bn: 1.0}, group="Accents", bezel_minor=0.13)

    centers = cr_points(TAIL_PTS, 3)
    n = len(centers)
    rx = cr_scalar([0.17, 0.16, 0.14, 0.118, 0.095, 0.070, 0.045, 0.024], n)
    ry = cr_scalar([0.175, 0.162, 0.14, 0.118, 0.095, 0.070, 0.045, 0.024], n)
    tail_bones = ["Tail.01", "Tail.02", "Tail.03", "Tail.04", "Tail.05", "Tail.06"]
    b.add_part("Tail.Stem", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(tail_bones, blend=0.32), group="Body", subsurf=2)
    for i, (p, ax, rr) in enumerate((((-0.10, 0.77, 0.65), (0.35, 0.86, -0.50), 0.155),
                                     ((-0.34, 1.12, 0.505), (0.55, 0.70, 0.62), 0.104),
                                     ((-0.56, 1.37, 0.70), (0.55, 0.45, 0.83), 0.064))):
        ring = torus(p, rr, 0.015, axis=ax, major_seg=22, minor_seg=6)
        b.add_part(f"Tail.Ring{i}", ring, "太阳金 · Gold", weights={tail_bones[min(i * 2, 5)]: 1.0}, group="Accents", subsurf=1)
    tipb = Vector((-0.62, 1.43, 0.80))
    for li, (pts, wd, mk, uh) in enumerate((
        ([tipb, (-0.64, 1.50, 0.86), (-0.65, 1.55, 0.95), (-0.65, 1.55, 1.05)], 0.080, "玉青 · Jade", (1, 0, 0)),
        ([(-0.61, 1.43, 0.80), (-0.55, 1.50, 0.85), (-0.49, 1.55, 0.92), (-0.43, 1.55, 1.00)], 0.062, "翠青 · JadeLight", (0.4, 0.4, 0.8)),
        ([(-0.63, 1.43, 0.80), (-0.69, 1.50, 0.85), (-0.75, 1.55, 0.92), (-0.81, 1.55, 1.00)], 0.062, "翠青 · JadeLight", (-0.4, 0.4, 0.8)),
    )):
        lf = blade(pts, wd, 0.028, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Tail.Leaf{li}", lf, mk, weights={"Tail.06": 1.0}, group="Body", subsurf=1)
    b.add_gem("Tail.Gem", (-0.62, 1.43, 0.83), 0.036, direction=(0, 0.45, 0.89), material="翡翠 · Emerald",
              sides=8, weights={"Tail.06": 1.0}, group="Accents", bezel_minor=0.12)
    # jade plates along tail
    for i, (pts, wd, mk, bn) in enumerate((
        ([(-0.05, 0.62, 0.84), (-0.10, 0.70, 0.88), (-0.16, 0.78, 0.86), (-0.22, 0.86, 0.80)], 0.055, "玉青 · Jade", "Tail.02"),
        ([(-0.24, 0.92, 0.72), (-0.30, 1.00, 0.74), (-0.36, 1.08, 0.70), (-0.42, 1.16, 0.63)], 0.052, "翠青 · JadeLight", "Tail.04"),
        ([(-0.44, 1.20, 0.64), (-0.50, 1.28, 0.69), (-0.56, 1.36, 0.78), (-0.62, 1.42, 0.88)], 0.048, "玉青 · Jade", "Tail.05"),
    )):
        lf = blade(pts, wd, 0.024, up_hint=(1, 0, 0),
                   profile=(0.42, 0.86, 1.0, 0.90, 0.68, 0.42, 0.2, 0.04), samples=8, sides=8)
        b.add_part(f"Tail.Plate{i}", lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)

    # ------------------------------------------------------------------ legs
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # foreleg
        centers = cr_points([(sx * 0.25, -0.29, 0.86), (sx * 0.25, -0.29, 0.72), (sx * 0.25, -0.27, 0.49),
                             (sx * 0.25, -0.30, 0.34), (sx * 0.25, -0.33, 0.18), (sx * 0.25, -0.36, 0.09)], 2)
        n = len(centers)
        rx = cr_scalar([0.095, 0.105, 0.092, 0.072, 0.058, 0.055, 0.062, 0.07], n)
        ry = cr_scalar([0.11, 0.12, 0.104, 0.082, 0.064, 0.06, 0.068, 0.078], n)
        b.add_part(f"Leg.Fore.{side}", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
                   weights=W([f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Foot.Fore.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # hind leg
        centers = cr_points([(sx * 0.27, 0.38, 0.85), (sx * 0.275, 0.35, 0.70), (sx * 0.27, 0.30, 0.51),
                             (sx * 0.27, 0.34, 0.36), (sx * 0.27, 0.42, 0.23), (sx * 0.27, 0.45, 0.13),
                             (sx * 0.27, 0.42, 0.07)], 2)
        n = len(centers)
        rx = cr_scalar([0.11, 0.125, 0.118, 0.095, 0.07, 0.058, 0.056, 0.064, 0.074], n)
        ry = cr_scalar([0.13, 0.145, 0.135, 0.11, 0.08, 0.064, 0.06, 0.07, 0.082], n)
        b.add_part(f"Leg.Hind.{side}", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
                   weights=W([f"Upper.Hind.{side}", f"Lower.Hind.{side}", f"Foot.Hind.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # jade shoulder + haunch plates
        shp = blade([(sx * 0.29, -0.32, 0.98), (sx * 0.36, -0.22, 0.93), (sx * 0.39, -0.10, 0.84),
                     (sx * 0.37, 0.02, 0.73)], 0.075, 0.036, up_hint=(0.0, 0.45, 0.89),
                    profile=(0.42, 0.88, 1.0, 0.92, 0.72, 0.48, 0.24, 0.05), samples=9, sides=8)
        b.add_part(f"Plate.Shoulder.{side}", shp, "玉青 · Jade", weights={"Chest": 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Plate.ShoulderGem.{side}", (sx * 0.35, -0.32, 0.975), 0.032, direction=(sx * 0.72, -0.38, 0.58),
                  material="翡翠 · Emerald", sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.12)
        hap = blade([(sx * 0.32, 0.42, 0.94), (sx * 0.385, 0.33, 0.89), (sx * 0.41, 0.17, 0.79),
                     (sx * 0.39, 0.02, 0.66)], 0.078, 0.036, up_hint=(0.0, 0.45, 0.89),
                    profile=(0.42, 0.88, 1.0, 0.92, 0.72, 0.48, 0.24, 0.05), samples=9, sides=8)
        b.add_part(f"Plate.Haunch.{side}", hap, "玉青 · Jade", weights={"Body": 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Plate.HaunchGem.{side}", (sx * 0.375, 0.44, 0.93), 0.030, direction=(sx * 0.72, 0.40, 0.57),
                  material="翡翠 · Emerald", sides=8, weights={"Body": 1.0}, group="Accents", bezel_minor=0.12)
        # gold knee guards
        kring = torus((sx * 0.25, -0.275, 0.50), 0.088, 0.012, axis=(0, 0.2, 0.98), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.Fore.{side}.Knee", kring, "太阳金 · Gold", weights={f"Lower.Fore.{side}": 1.0}, group="Accents", subsurf=1)
        hring = torus((sx * 0.27, 0.305, 0.52), 0.108, 0.013, axis=(0, -0.35, 0.94), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.Hind.{side}.Knee", hring, "太阳金 · Gold", weights={f"Lower.Hind.{side}": 1.0}, group="Accents", subsurf=1)
        # feet with three gold claws
        for limb, bn, base, yaw_s in (("Fore", f"Foot.Fore.{side}", Vector((sx * 0.25, -0.36, 0.0)), 1.0),
                                      ("Hind", f"Foot.Hind.{side}", Vector((sx * 0.27, 0.42, 0.0)), 1.0)):
            pad = quad_sphere(base + Vector((0, -0.03, 0.07)), (0.088, 0.12, 0.065), n=3)
            b.add_part(f"Foot.{limb}.{side}", pad, "珍珠 · Pearl", weights={bn: 1.0}, group="Limbs", subsurf=1)
            for ti, (tx, ang) in enumerate(((-0.06, -20.0), (0.0, 0.0), (0.06, 20.0))):
                a = math.radians(ang * sx)
                d = (Matrix.Rotation(a, 3, 'Z') @ Vector((0.0, -1.0, -0.10))).normalized()
                b0 = base + Vector((tx * 0.8 * sx, -0.075, 0.055))
                pts = [b0 + d * 0.02 + Vector((0, 0, 0.01)), b0 + d * 0.07 + Vector((0, 0, -0.005)),
                       b0 + d * 0.125 + Vector((0, 0, -0.025)), b0 + d * 0.165 + Vector((0, 0, -0.048))]
                claw = tube(pts, [0.032, 0.026, 0.017, 0.004], sides=8)
                b.add_part(f"Foot.{limb}.{side}.Claw{ti}", claw, "太阳金 · Gold",
                           weights={bn: 1.0}, group="Limbs", subsurf=1)
