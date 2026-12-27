# -*- coding: utf-8 -*-
"""07 · 鳍足水兽形 — 「碧波水兽 / TIDE PLESIO」

Plesiosaur / sea-beast template: pearl body, long graceful neck, four paddle
flippers with jade tips, jade carapace plates, emerald & sapphire gems.
4 flippers IK (pole targets), 5-bone neck chain + head IK, 3-bone tail FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "07",
    "cn": "鳍足水兽形",
    "en": "MARINE / PLESIOSAUR",
    "slug": "marine",
    "creature_cn": "碧波水兽",
    "creature_en": "TIDE PLESIO",
    "blurb": "鳍足水兽形基础模板 · 4 鳍 IK + 长颈 5 节 + 头 IK，尾 3 节 FK",
}

NECK = [(0, -0.34, 0.64), (0, -0.46, 0.76), (0, -0.51, 0.90), (0, -0.59, 1.04), (0, -0.69, 1.13), (0, -0.78, 1.20)]
HEAD_TAIL = (0, -0.985, 1.165)
TAIL = [(0, 0.44, 0.55), (0, 0.62, 0.47), (0, 0.80, 0.42), (0, 0.95, 0.48)]

FORE_L = ((0.21, -0.26, 0.51), (0.43, -0.25, 0.32), (0.68, -0.19, 0.07))
FORE_R = tuple((-x, y, z) for (x, y, z) in FORE_L)
HIND_L = ((0.18, 0.31, 0.47), (0.35, 0.39, 0.28), (0.54, 0.50, 0.07))
HIND_R = tuple((-x, y, z) for (x, y, z) in HIND_L)

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Chest": {"rot": (0.0, -1.0, -2.0)},
        "Neck.02": {"rot": (-2.0, -1.0, -4.0)},
        "Neck.03": {"rot": (-2.0, -1.0, -5.0)},
        "Neck.04": {"rot": (-2.0, -2.0, -6.0)},
        "Head": {"rot": (2.0, -3.0, -8.0)},
        "IK.Head": {"loc": (0.03, 0.0, 0.05), "rot": (-5.0, 0.0, 0.0)},
        "IK.Fore.L": {"loc": (0.05, -0.04, 0.18), "rot": (-10.0, 0.0, 0.0)},
        "IK.Fore.R": {"loc": (-0.02, 0.0, 0.03)},
        "Tail.01": {"rot": (0.0, 0.0, -6.0)},
        "Tail.02": {"rot": (0.0, 0.0, -9.0)},
        "Tail.03": {"rot": (0.0, 0.0, -10.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (0.0, 1.5, 4.0)},
        "Chest": {"rot": (-1.0, 0.0, 3.0)},
        "Neck.02": {"rot": (-3.0, -2.0, 5.0)},
        "Neck.03": {"rot": (-3.0, -2.0, 5.0)},
        "Neck.04": {"rot": (-3.0, -2.0, 4.0)},
        "Head": {"rot": (-2.0, -3.0, 8.0)},
        "Jaw": {"rot": (16.0, 0.0, 0.0)},
        "IK.Head": {"loc": (0.06, -0.06, 0.22), "rot": (-10.0, 0.0, 6.0)},
        "IK.Fore.L": {"loc": (0.08, -0.10, 0.30), "rot": (-20.0, 0.0, 0.0)},
        "IK.Fore.R": {"loc": (-0.05, -0.03, 0.13), "rot": (-12.0, 0.0, 0.0)},
        "IK.Hind.R": {"loc": (-0.06, 0.02, 0.12)},
        "Tail.01": {"rot": (-4.0, 0.0, 12.0)},
        "Tail.02": {"rot": (-4.0, 0.0, 15.0)},
        "Tail.03": {"rot": (2.0, 0.0, 14.0)},
    },
}


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.25
    b.cam_fill = 0.90
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.22), None, True, "0 · 总控")
    b.bone("Body", (0, 0.28, 0.57), (0, 0.0, 0.60), "Root", True, "1 · 躯干与颈")
    b.bone("Chest", (0, 0.0, 0.60), (0, -0.34, 0.62), "Body", True, "1 · 躯干与颈")
    for i in range(4):
        b.bone(f"Neck.{i + 1:02d}", NECK[i + 1], NECK[i + 2], "Chest" if i == 0 else f"Neck.{i:02d}",
               True, "1 · 躯干与颈")
    b.bone("Head", NECK[5], HEAD_TAIL, "Neck.04", True, "2 · 头部")
    b.bone("Jaw", (0, -0.80, 1.155), (0, -0.975, 1.135), "Head", True, "2 · 头部")
    for i in range(3):
        b.bone(f"Tail.{i + 1:02d}", TAIL[i], TAIL[i + 1], "Body" if i == 0 else f"Tail.{i:02d}", True, "4 · 尾 / 翼 / 饰")
    for side, sx, fo, hi in (("L", 1.0, FORE_L, HIND_L), ("R", -1.0, FORE_R, HIND_R)):
        f0, f1, f2 = (Vector(p) for p in fo)
        b.bone(f"Upper.Fore.{side}", f0, f1, "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Fore.{side}", f1, f2, f"Upper.Fore.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Fore", side, f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Lower.Fore.{side}",
                  joint_pos=tuple(f2), ctrl_pos=(f2.x + sx * 0.04, f2.y - 0.02, 0.02),
                  pole_pos=(sx * 0.40, -0.30, 0.72), chain_count=2, copy_rot=False,
                  ctrl_size=0.17, pole_size=0.10)
        g0, g1, g2 = (Vector(p) for p in hi)
        b.bone(f"Upper.Hind.{side}", g0, g1, "Body", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Hind.{side}", g1, g2, f"Upper.Hind.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Hind", side, f"Upper.Hind.{side}", f"Lower.Hind.{side}", f"Lower.Hind.{side}",
                  joint_pos=tuple(g2), ctrl_pos=(g2.x + sx * 0.04, g2.y + 0.02, 0.02),
                  pole_pos=(sx * 0.36, 0.34, 0.68), chain_count=2, copy_rot=False,
                  ctrl_size=0.16, pole_size=0.10)
    b.ik_limb("Head", "", "Head", "Head", "Head", pole_pos=None, joint_pos=HEAD_TAIL,
              ctrl_pos=(0.0, -1.05, 1.05), chain_count=5, copy_rot=False, ctrl_size=0.17,
              calibrate=False, ctrl_name="IK.Head", target_name="Target.Head", parent_ctrl=None)
    b.finish_rig()

    # ------------------------------------------------------------------ torso
    centers = cr_points([(0, -0.38, 0.61), (0, -0.22, 0.64), (0, 0.02, 0.62), (0, 0.26, 0.58),
                         (0, 0.44, 0.54)], 3)
    n = len(centers)
    rx = cr_scalar([0.13, 0.225, 0.255, 0.235, 0.185, 0.115], n)
    ry = cr_scalar([0.14, 0.225, 0.245, 0.22, 0.17, 0.10], n)
    b.add_part("Body.Torso", tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Body", "Chest"], blend=0.45), group="Body", subsurf=2)

    # ------------------------------------------------------------------ neck
    centers = cr_points(NECK, 3)
    n = len(centers)
    rx = cr_scalar([0.17, 0.15, 0.128, 0.108, 0.092, 0.082, 0.078], n)
    ry = cr_scalar([0.175, 0.155, 0.132, 0.112, 0.095, 0.085, 0.08], n)
    b.add_part("Body.Neck", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Chest", "Neck.01", "Neck.02", "Neck.03", "Neck.04", "Head"], blend=0.30),
               group="Body", subsurf=2)
    # gold neck ring + emerald pendant at neck base
    collar = torus((0, -0.36, 0.665), 0.195, 0.014, axis=(0, -0.55, 0.83), major_seg=26, minor_seg=6, r_second=0.026)
    b.add_part("Collar.Ring", collar, "太阳金 · Gold", weights={"Chest": 1.0}, group="Accents", subsurf=1)
    b.add_gem("Collar.Pendant", (0, -0.535, 0.615), 0.042, direction=(0, -0.90, -0.44), material="翡翠 · Emerald",
              sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.11)

    # ------------------------------------------------------------------ head
    centers = cr_points([(0, -0.77, 1.20), (0, -0.85, 1.215), (0, -0.925, 1.20), (0, -0.985, 1.165)], 3)
    n = len(centers)
    rx = cr_scalar([0.09, 0.125, 0.105, 0.062, 0.03], n)
    ry = cr_scalar([0.095, 0.13, 0.108, 0.064, 0.032], n)
    b.add_part("Head.Skull", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    centers = cr_points([(0, -0.80, 1.145), (0, -0.87, 1.145), (0, -0.94, 1.135), (0, -0.98, 1.125)], 3)
    n = len(centers)
    b.add_part("Head.Jaw", tube(centers, cr_scalar([0.085, 0.08, 0.055, 0.028], n),
                                cr_scalar([0.036, 0.034, 0.026, 0.016], n),
                                sides=10, up_hint=(1, 0, 0)), "暖白 · Ivory",
               weights={"Jaw": 1.0}, group="Head", subsurf=2)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.add_part(f"Head.Nostril.{side}", quad_sphere((sx * 0.028, -0.965, 1.185), (0.012, 0.016, 0.009), n=2),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
        pts = cr_points([(sx * 0.018, -0.975, 1.15), (sx * 0.075, -0.90, 1.15), (sx * 0.10, -0.82, 1.155)], 3)
        b.add_part(f"Head.MouthSeam.{side}", tube(pts, 0.006, sides=6), "墨黑 · Onyx",
                   weights={"Head": 1.0}, group="Head", subsurf=1)
        fang = tube([(sx * 0.045, -0.93, 1.155), (sx * 0.047, -0.936, 1.135), (sx * 0.049, -0.942, 1.117)],
                    [0.014, 0.010, 0.003], sides=6)
        b.add_part(f"Head.Fang.{side}", fang, "暖白 · Ivory", weights={"Head": 1.0}, group="Head", subsurf=1)
        out = Vector((sx * 0.62, -0.74, 0.25)).normalized()
        c = Vector((sx * 0.112, -0.845, 1.24)) + out * 0.004
        b.add_eye(side, c, out, (0, 0, 1), 0.060, iris="瞳蓝 · Iris Azure", aspect=1.06,
                  iris_ratio=0.74, pupil_ratio=0.44, socket_scale=1.11, bone="Head", glint_scale=0.18)
        # swept-back gold head fins + jade crest
        horn = blade([(sx * 0.075, -0.865, 1.30), (sx * 0.13, -0.78, 1.375), (sx * 0.20, -0.68, 1.43),
                      (sx * 0.27, -0.58, 1.445)], 0.036, 0.026, up_hint=(0.0, 0.85, 0.35),
                     profile=(0.58, 0.95, 1.0, 0.86, 0.60, 0.34, 0.14, 0.04), samples=9, sides=8)
        b.add_part(f"Head.Horn.{side}", horn, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        cheek = blade([(sx * 0.10, -0.85, 1.16), (sx * 0.17, -0.79, 1.145), (sx * 0.235, -0.71, 1.13),
                       (sx * 0.275, -0.62, 1.12)], 0.052, 0.024, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Head.CheekFin.{side}", cheek, "翠青 · JadeLight", weights={"Head": 1.0}, group="Head", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.835, 1.345), 0.042, direction=(0, -0.28, 0.96), material="海蓝 · Sapphire",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.12)
    for i, (pts, wd, mk, uh) in enumerate((
        ([(0, -0.77, 1.315), (0, -0.70, 1.39), (0, -0.60, 1.45), (0, -0.48, 1.47)], 0.070, "玉青 · Jade", (1, 0, 0)),
        ([(0.07, -0.78, 1.30), (0.12, -0.70, 1.365), (0.18, -0.60, 1.405), (0.24, -0.50, 1.41)], 0.052, "翠青 · JadeLight", (0.3, 0.3, 0.9)),
        ([(-0.07, -0.78, 1.30), (-0.12, -0.70, 1.365), (-0.18, -0.60, 1.405), (-0.24, -0.50, 1.41)], 0.052, "翠青 · JadeLight", (-0.3, 0.3, 0.9)),
    )):
        lf = blade(pts, wd, 0.028, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=10, sides=8)
        b.add_part(f"Head.Crest{i}", lf, mk, weights={"Head": 1.0}, group="Head", subsurf=1)

    # ------------------------------------------------------------------ carapace plates
    plates = [
        ("Carapace.01", [(0, -0.26, 0.86), (0, -0.18, 0.93), (0, -0.09, 0.965), (0, 0.0, 0.97)], 0.10, "玉青 · Jade", "Chest"),
        ("Carapace.02", [(0, 0.04, 0.90), (0, 0.13, 0.955), (0, 0.22, 0.975), (0, 0.31, 0.97)], 0.105, "孔雀石 · Malachite", "Body"),
        ("Carapace.03", [(0, 0.34, 0.88), (0, 0.42, 0.915), (0, 0.50, 0.92), (0, 0.57, 0.90)], 0.085, "玉青 · Jade", "Body"),
    ]
    for name, pts, wd, mk, bn in plates:
        lf = blade(pts, wd, 0.04, up_hint=(1, 0, 0.05),
                   profile=(0.5, 0.9, 1.0, 0.96, 0.8, 0.56, 0.3, 0.07), samples=10, sides=10)
        b.add_part(name, lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)
        b.add_gem(name + ".Gem", (pts[0][0], pts[0][1], pts[0][2] + 0.05), 0.034, direction=(0, -0.5, 0.86),
                  material="海蓝 · Sapphire" if name.endswith("02") else "翡翠 · Emerald", sides=8,
                  weights={bn: 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ flippers
    for side, sx, fo, hi in (("L", 1.0, FORE_L, HIND_L), ("R", -1.0, FORE_R, HIND_R)):
        for limb, pts3, scale in (("Fore", fo, 1.0), ("Hind", hi, 0.86)):
            f0, f1, f2 = (Vector(p) for p in pts3)
            wfn = W([f"Upper.{limb}.{side}", f"Lower.{limb}.{side}"], blend=0.42)
            # pearl proximal paddle
            ctrl_a = [f0 + Vector((-sx * 0.02, 0.0, 0.03)), f0.lerp(f1, 0.55), f1,
                      f1.lerp(f2, 0.55) + Vector((0, 0, 0.02))]
            pa = blade(ctrl_a, 0.105 * scale, 0.036 * scale, up_hint=(sx * 0.72, 0.0, 0.70),
                       profile=(0.55, 0.88, 1.0, 0.96, 0.86, 0.68, 0.42, 0.12), samples=10, sides=10)
            b.add_part(f"Flipper.{limb}.{side}.Base", pa, "珍珠 · Pearl", weights=wfn, group="Limbs", subsurf=1)
            # jade distal paddle
            ctrl_b = [f0.lerp(f1, 0.72), f1, f1.lerp(f2, 0.55) + Vector((0, 0, 0.012)),
                      f2 + Vector((sx * 0.04, 0.02, 0.01))]
            pb = blade(ctrl_b, 0.086 * scale, 0.028 * scale, up_hint=(sx * 0.72, 0.0, 0.70),
                       profile=(0.62, 0.94, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=10, sides=10)
            b.add_part(f"Flipper.{limb}.{side}.Tip", pb, "翠青 · JadeLight" if limb == "Fore" else "玉青 · Jade",
                       weights={f"Lower.{limb}.{side}": 1.0}, group="Limbs", subsurf=1)
            # gold wrist ring + gem at shoulder
            ring = torus(f1, 0.078 * scale, 0.012, axis=(sx * 0.5, 0.0, 0.85), major_seg=18, minor_seg=6)
            b.add_part(f"Flipper.{limb}.{side}.Ring", ring, "太阳金 · Gold",
                       weights={f"Lower.{limb}.{side}": 1.0}, group="Accents", subsurf=1)
            b.add_gem(f"Flipper.{limb}.{side}.Gem", tuple(f0 + Vector((sx * 0.035, -0.02, 0.075))), 0.030 * scale,
                      direction=(sx * 0.45, -0.35, 0.82), material="翡翠 · Emerald", sides=8,
                      weights={f"Upper.{limb}.{side}": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ tail
    centers = cr_points(TAIL, 3)
    n = len(centers)
    r = cr_scalar([0.14, 0.12, 0.095, 0.065, 0.04, 0.022], n)
    b.add_part("Tail.Stem", tube(centers, r, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Tail.01", "Tail.02", "Tail.03"], blend=0.36), group="Body", subsurf=2)
    ring = torus((0, 0.55, 0.51), 0.115, 0.013, axis=(0, 0.92, -0.39), major_seg=20, minor_seg=6)
    b.add_part("Tail.Ring", ring, "太阳金 · Gold", weights={"Tail.01": 1.0}, group="Accents", subsurf=1)
    tip = Vector(TAIL[3])
    for li, (pts, wd, mk, uh) in enumerate((
        ([tip, tip + Vector((0.01, 0.10, 0.12)), tip + Vector((0.02, 0.18, 0.26)), tip + Vector((0.02, 0.20, 0.40))], 0.090, "玉青 · Jade", (1, 0, 0)),
        ([tip, tip + Vector((0.08, 0.12, 0.07)), tip + Vector((0.17, 0.20, 0.14)), tip + Vector((0.24, 0.26, 0.22))], 0.068, "翠青 · JadeLight", (0.4, -0.4, 0.8)),
        ([tip, tip + Vector((-0.08, 0.12, 0.07)), tip + Vector((-0.17, 0.20, 0.14)), tip + Vector((-0.24, 0.26, 0.22))], 0.068, "翠青 · JadeLight", (-0.4, -0.4, 0.8)),
    )):
        lf = blade(pts, wd, 0.028, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Tail.Leaf{li}", lf, mk, weights={"Tail.03": 1.0}, group="Body", subsurf=1)
    b.add_gem("Tail.Gem", tuple(tip + Vector((0, 0.04, 0.04))), 0.034, direction=(0, 0.35, 0.94),
              material="海蓝 · Sapphire", sides=8, weights={"Tail.03": 1.0}, group="Accents", bezel_minor=0.12)
