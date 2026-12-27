# -*- coding: utf-8 -*-
"""02 · 两足兽形 — 「碧鳞蜥 / JADE RAPTOR」

Upright small beast template: pearl body, jade dorsal crest and tail leaves,
gold claws / collar, emerald reptilian eyes, long balancing tail.
2 legs IK + 2 arms IK (pole targets), spine / neck / head / jaw / tail FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import (
    quad_sphere, tube, blade, torus, cr_points, cr_scalar,
)

SPEC = {
    "number": "02",
    "cn": "两足兽形",
    "en": "BIPED BEAST",
    "slug": "biped",
    "creature_cn": "碧鳞蜥",
    "creature_en": "JADE RAPTOR",
    "blurb": "两足兽形基础模板 · 2 足 + 2 臂 IK，脊柱/颈/头/颌/长尾 FK",
}

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Hips": {"rot": (0.0, 1.5, -3.0)},
        "Spine": {"rot": (-2.0, -1.0, 2.0)},
        "Chest": {"rot": (-1.5, 0.0, 2.0)},
        "Neck": {"rot": (-2.0, -1.5, -5.0)},
        "Head": {"rot": (2.0, -3.0, -9.0)},
        "IK.Arm.L": {"loc": (0.0, -0.05, 0.06), "rot": (-10.0, 0.0, 0.0)},
        "IK.Leg.R": {"loc": (0.0, 0.04, 0.0)},
        "Tail.01": {"rot": (-3.0, 0.0, -7.0)},
        "Tail.02": {"rot": (-4.0, 0.0, -10.0)},
        "Tail.03": {"rot": (-2.0, 0.0, -12.0)},
        "Tail.04": {"rot": (3.0, 0.0, -13.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Hips": {"rot": (-3.0, -2.0, 7.0)},
        "Spine": {"rot": (3.0, 2.0, 4.0)},
        "Chest": {"rot": (2.0, 1.0, 4.0)},
        "Neck": {"rot": (-4.0, -2.0, 5.0)},
        "Head": {"rot": (-2.0, -4.0, 10.0)},
        "Jaw": {"rot": (16.0, 0.0, 0.0)},
        "IK.Arm.L": {"loc": (0.04, -0.12, 0.20), "rot": (-25.0, 0.0, -8.0)},
        "IK.Arm.R": {"loc": (-0.05, 0.02, 0.07), "rot": (12.0, 0.0, 10.0)},
        "IK.Leg.R": {"loc": (-0.02, -0.10, 0.14), "rot": (-18.0, 0.0, 0.0)},
        "Tail.01": {"rot": (-8.0, 0.0, 12.0)},
        "Tail.02": {"rot": (-8.0, 0.0, 16.0)},
        "Tail.03": {"rot": (2.0, 0.0, 18.0)},
        "Tail.04": {"rot": (10.0, 0.0, 16.0)},
    },
}

LEG_L = ((0.155, 0.04, 0.56), (0.165, -0.08, 0.38), (0.16, 0.08, 0.17), (0.16, 0.07, 0.03))
LEG_R = tuple((-x, y, z) for (x, y, z) in LEG_L)
ARM_L = ((0.215, -0.06, 0.93), (0.285, -0.20, 0.84), (0.225, -0.345, 0.80), (0.165, -0.43, 0.79))
ARM_R = tuple((-x, y, z) for (x, y, z) in ARM_L)


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.18
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.22), None, True, "0 · 总控")
    b.bone("Hips", (0, 0.04, 0.50), (0, 0.03, 0.68), "Root", True, "1 · 躯干与颈")
    b.bone("Spine", (0, 0.03, 0.68), (0, 0.01, 0.86), "Hips", True, "1 · 躯干与颈")
    b.bone("Chest", (0, 0.01, 0.86), (0, -0.03, 1.02), "Spine", True, "1 · 躯干与颈")
    b.bone("Neck", (0, -0.03, 1.02), (0, -0.10, 1.14), "Chest", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.10, 1.14), (0, -0.34, 1.20), "Neck", True, "2 · 头部")
    b.bone("Jaw", (0, -0.18, 1.165), (0, -0.40, 1.13), "Head", True, "2 · 头部")
    b.bone("Tail.01", (-0.02, 0.20, 0.53), (-0.08, 0.36, 0.43), "Hips", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.02", (-0.08, 0.36, 0.43), (-0.16, 0.53, 0.43), "Tail.01", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.03", (-0.16, 0.53, 0.43), (-0.24, 0.67, 0.62), "Tail.02", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.04", (-0.24, 0.67, 0.62), (-0.30, 0.77, 0.92), "Tail.03", True, "4 · 尾 / 翼 / 饰")

    for side, sx, lg, arm in (("L", 1.0, LEG_L, ARM_L), ("R", -1.0, LEG_R, ARM_R)):
        hip, knee, ankle, toe = (Vector(p) for p in lg)
        b.bone(f"Upper.Leg.{side}", hip, knee, "Hips", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Leg.{side}", knee, ankle, f"Upper.Leg.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Leg.{side}", ankle, toe, f"Lower.Leg.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leg", side, f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}",
                  pole_pos=(sx * 0.165, -0.36, 0.36), ctrl_pos=(sx * 0.16, -0.13, 0.02), ctrl_size=0.17)
        sh, el, wr, hd = (Vector(p) for p in arm)
        b.bone(f"Upper.Arm.{side}", sh, el, "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Arm.{side}", el, wr, f"Upper.Arm.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hand.{side}", wr, hd, f"Lower.Arm.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Arm", side, f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}",
                  pole_pos=(sx * 0.48, -0.10, 0.88), ctrl_pos=tuple(wr + Vector((0, -0.07, 0.01))),
                  ctrl_size=0.13)
    b.finish_rig()

    # ------------------------------------------------------------------ torso
    centers = cr_points([(0, 0.045, 0.40), (0, 0.03, 0.55), (0, 0.005, 0.72), (0, -0.015, 0.88), (0, -0.03, 1.02)], 3)
    n = len(centers)
    rx = cr_scalar([0.12, 0.22, 0.25, 0.235, 0.195, 0.145], n)
    ry = cr_scalar([0.14, 0.245, 0.262, 0.238, 0.19, 0.145], n)
    b.add_part("Body.Torso", tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Hips", "Spine", "Chest"], blend=0.42), group="Body", subsurf=2)

    # jade plastron leaf on chest/belly + gold trim + emerald gem
    plast = blade([(0, -0.17, 0.95), (0, -0.225, 0.88), (0, -0.258, 0.79), (0, -0.25, 0.69), (0, -0.205, 0.60)],
                  0.108, 0.036, up_hint=(1, 0, 0),
                  profile=(0.50, 0.86, 1.0, 0.96, 0.78, 0.54, 0.30, 0.07), samples=11, sides=10)
    b.add_part("Body.Plastron", plast, "玉青 · Jade", weights=W(["Hips", "Spine", "Chest"], blend=0.42),
               group="Body", subsurf=1)
    vein = tube(cr_points([(0, -0.205, 0.94), (0, -0.258, 0.87), (0, -0.292, 0.79), (0, -0.284, 0.70), (0, -0.238, 0.63)], 3),
                0.0075, sides=6)
    b.add_part("Body.PlastronVein", vein, "太阳金 · Gold", weights=W(["Hips", "Spine", "Chest"], blend=0.42),
               group="Accents", subsurf=1)
    b.add_gem("Chest.Gem", (0, -0.205, 0.955), 0.046, direction=(0, -0.93, 0.37), material="翡翠 · Emerald",
              sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.11)
    waist = torus((0, 0.03, 0.60), 0.250, 0.013, axis=(0, 0.10, 0.995), major_seg=30, minor_seg=6, r_second=0.024)
    b.add_part("Waist.Belt", waist, "太阳金 · Gold", weights={"Spine": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ neck + head
    centers = cr_points([(0, -0.01, 0.98), (0, -0.05, 1.07), (0, -0.10, 1.15), (0, -0.13, 1.21)], 3)
    n = len(centers)
    rx = cr_scalar([0.15, 0.14, 0.13, 0.125], n)
    ry = cr_scalar([0.16, 0.152, 0.14, 0.132], n)
    b.add_part("Body.Neck", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Chest", "Neck", "Head"], blend=0.30), group="Body", subsurf=2)

    centers = cr_points([(0, -0.09, 1.27), (0, -0.185, 1.285), (0, -0.28, 1.25), (0, -0.365, 1.20), (0, -0.43, 1.175)], 3)
    n = len(centers)
    rx = cr_scalar([0.15, 0.205, 0.175, 0.115, 0.062, 0.032], n)
    ry = cr_scalar([0.155, 0.20, 0.175, 0.12, 0.07, 0.034], n)
    b.add_part("Head.Skull", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    centers = cr_points([(0, -0.145, 1.165), (0, -0.255, 1.142), (0, -0.355, 1.13), (0, -0.42, 1.14)], 3)
    n = len(centers)
    rx = cr_scalar([0.118, 0.115, 0.076, 0.038], n)
    ry = cr_scalar([0.044, 0.042, 0.032, 0.021], n)
    b.add_part("Head.Jaw", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "暖白 · Ivory",
               weights={"Jaw": 1.0}, group="Head", subsurf=2)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.add_part(f"Head.Nostril.{side}", quad_sphere((sx * 0.030, -0.412, 1.203), (0.014, 0.018, 0.010), n=2),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
        pts = cr_points([(sx * 0.02, -0.418, 1.16), (sx * 0.08, -0.35, 1.158),
                         (sx * 0.115, -0.26, 1.17), (sx * 0.15, -0.18, 1.20)], 3)
        b.add_part(f"Head.MouthSeam.{side}", tube(pts, 0.006, sides=6), "墨黑 · Onyx",
                   weights={"Head": 1.0}, group="Head", subsurf=1)
        fang = tube([(sx * 0.058, -0.372, 1.168), (sx * 0.061, -0.377, 1.146), (sx * 0.063, -0.382, 1.128)],
                    [0.015, 0.011, 0.003], sides=6)
        b.add_part(f"Head.Fang.{side}", fang, "暖白 · Ivory", weights={"Head": 1.0}, group="Head", subsurf=1)

    # eyes: forward-three-quarter placement, reptilian slit pupils
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.50, -0.84, 0.22)).normalized()
        c = Vector((sx * 0.143, -0.242, 1.302)) + out * 0.005
        b.add_eye(side, c, out, (0, 0, 1), 0.066, iris="瞳绿 · Iris Emerald", aspect=1.06,
                  iris_ratio=0.70, pupil_ratio=0.46, slit=False, socket_scale=1.12, bone="Head", glint_scale=0.18)

    b.add_gem("Head.ForeheadGem", (0, -0.186, 1.492), 0.044, direction=(0, -0.20, 0.98),
              material="翡翠 · Emerald", sides=8, weights={"Head": 1.0}, bezel_minor=0.11)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        brow = blade([(sx * 0.060, -0.205, 1.445), (sx * 0.13, -0.165, 1.458), (sx * 0.21, -0.085, 1.475),
                      (sx * 0.29, 0.005, 1.50)], 0.036, 0.016, up_hint=(0.0, 0.35, 0.94),
                     profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.48, 0.25, 0.05), samples=9, sides=8)
        b.add_part(f"Head.Brow.{side}", brow, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
        cheek = blade([(sx * 0.155, -0.225, 1.20), (sx * 0.225, -0.16, 1.185), (sx * 0.285, -0.07, 1.17),
                       (sx * 0.325, 0.02, 1.17)], 0.050, 0.024, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.48, 0.25, 0.05), samples=9, sides=8)
        b.add_part(f"Head.CheekFin.{side}", cheek, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
        horn = blade([(sx * 0.125, -0.12, 1.385), (sx * 0.185, -0.08, 1.455), (sx * 0.235, -0.02, 1.535)],
                     0.030, 0.022, up_hint=(0.0, 0.8, 0.3),
                     profile=(0.55, 0.95, 1.0, 0.82, 0.55, 0.28, 0.06), samples=8, sides=8)
        b.add_part(f"Head.Horn.{side}", horn, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)

    for li, (pts, wd, mk, uh) in enumerate((
        ([(0, -0.13, 1.48), (0, -0.09, 1.545), (0, -0.035, 1.605), (0, 0.03, 1.64)], 0.080, "玉青 · Jade", (1, 0, 0)),
        ([(0.075, -0.145, 1.425), (0.125, -0.095, 1.485), (0.175, -0.03, 1.545), (0.225, 0.04, 1.58)], 0.062, "翠青 · JadeLight", (0.3, 0.3, 0.9)),
        ([(-0.075, -0.145, 1.425), (-0.125, -0.095, 1.485), (-0.175, -0.03, 1.545), (-0.225, 0.04, 1.58)], 0.062, "翠青 · JadeLight", (-0.3, 0.3, 0.9)),
    )):
        lf = blade(pts, wd, 0.032, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.78, 0.55, 0.28, 0.06), samples=10, sides=8)
        b.add_part(f"Head.Crest{li}", lf, mk, weights={"Head": 1.0}, group="Head", subsurf=1)
    b.add_gem("Head.CrestGem", (0, -0.072, 1.565), 0.036, direction=(0, 0.10, 0.99), material="翡翠 · Emerald",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.11)

    # neck collar + pendant
    collar = torus((0, -0.012, 1.015), 0.178, 0.014, axis=(0, -0.30, 0.95), major_seg=26, minor_seg=6, r_second=0.026)
    b.add_part("Collar.Ring", collar, "太阳金 · Gold", weights={"Chest": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ dorsal plates
    dorsal = [
        ("Dorsal.01", [(0, 0.085, 0.94), (0, 0.15, 0.99), (0, 0.22, 1.035), (0, 0.29, 1.06)], 0.065, "玉青 · Jade", "Chest"),
        ("Dorsal.02", [(0, 0.04, 0.80), (0, 0.115, 0.85), (0, 0.19, 0.88), (0, 0.26, 0.885)], 0.075, "玉青 · Jade", "Spine"),
        ("Dorsal.03", [(0, 0.06, 0.63), (0, 0.14, 0.66), (0, 0.22, 0.67), (0, 0.29, 0.66)], 0.070, "翠青 · JadeLight", "Hips"),
    ]
    for name, pts, wd, mk, bn in dorsal:
        lf = blade(pts, wd, 0.032, up_hint=(1, 0, 0.05),
                   profile=(0.45, 0.88, 1.0, 0.93, 0.74, 0.5, 0.26, 0.05), samples=9, sides=8)
        b.add_part(name, lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)
        b.add_gem(name + ".Gem", (pts[0][0], pts[0][1] - 0.005, pts[0][2] + 0.045), 0.025,
                  direction=(0, -0.55, 0.83), material="翡翠 · Emerald", sides=8,
                  weights={bn: 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ tail
    centers = cr_points([(-0.01, 0.18, 0.52), (-0.08, 0.36, 0.42), (-0.16, 0.53, 0.42),
                         (-0.24, 0.67, 0.62), (-0.30, 0.77, 0.92)], 3)
    n = len(centers)
    rx = cr_scalar([0.14, 0.135, 0.12, 0.10, 0.078, 0.055, 0.03], n)
    ry = cr_scalar([0.155, 0.145, 0.125, 0.102, 0.078, 0.055, 0.03], n)
    b.add_part("Tail.Stem", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Tail.01", "Tail.02", "Tail.03", "Tail.04"], blend=0.34), group="Body", subsurf=2)
    for i, (p, ax, rr) in enumerate((((-0.10, 0.40, 0.425), (-0.32, 0.82, -0.46), 0.103),
                                     ((-0.185, 0.57, 0.50), (-0.31, 0.54, 0.78), 0.084),
                                     ((-0.262, 0.69, 0.70), (-0.19, 0.31, 0.93), 0.066))):
        ring = torus(p, rr, 0.012, axis=ax, major_seg=20, minor_seg=6)
        b.add_part(f"Tail.Ring{i}", ring, "太阳金 · Gold", weights={f"Tail.{i + 1:02d}": 1.0}, group="Accents", subsurf=1)
    # tail leaf plume
    bn = {"Tail.04": 1.0}
    for li, (pts, wd, mk, uh) in enumerate((
        ([(-0.30, 0.77, 0.92), (-0.32, 0.82, 1.00), (-0.34, 0.86, 1.09), (-0.35, 0.89, 1.19)], 0.075, "玉青 · Jade", (1, 0, 0)),
        ([(-0.29, 0.77, 0.92), (-0.25, 0.82, 0.99), (-0.21, 0.86, 1.07), (-0.17, 0.89, 1.14)], 0.058, "翠青 · JadeLight", (0.4, 0.4, 0.8)),
        ([(-0.31, 0.77, 0.92), (-0.35, 0.82, 0.99), (-0.39, 0.86, 1.07), (-0.43, 0.89, 1.14)], 0.058, "翠青 · JadeLight", (-0.4, 0.4, 0.8)),
    )):
        lf = blade(pts, wd, 0.028, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Tail.Leaf{li}", lf, mk, weights=bn, group="Body", subsurf=1)
    b.add_gem("Tail.Gem", (-0.303, 0.768, 0.948), 0.036, direction=(-0.20, 0.30, 0.93), material="翡翠 · Emerald",
              sides=8, weights=bn, group="Accents", bezel_minor=0.12)
    for i, (pts, wd, mk, bn) in enumerate((
        ([(-0.06, 0.35, 0.55), (-0.09, 0.44, 0.56), (-0.13, 0.53, 0.55), (-0.16, 0.61, 0.59)], 0.050, "玉青 · Jade", "Tail.02"),
        ([(-0.17, 0.60, 0.65), (-0.20, 0.67, 0.73), (-0.22, 0.73, 0.83), (-0.24, 0.78, 0.94)], 0.050, "翠青 · JadeLight", "Tail.03"),
        ([(-0.23, 0.74, 0.87), (-0.26, 0.80, 0.95), (-0.29, 0.85, 1.03), (-0.31, 0.89, 1.11)], 0.045, "玉青 · Jade", "Tail.04"),
    )):
        lf = blade(pts, wd, 0.022, up_hint=(1, 0, 0),
                   profile=(0.42, 0.86, 1.0, 0.90, 0.68, 0.42, 0.2, 0.04), samples=8, sides=8)
        b.add_part(f"Tail.Plate{i}", lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)

    # ------------------------------------------------------------------ legs
    for side, sx, lg in (("L", 1.0, LEG_L), ("R", -1.0, LEG_R)):
        hip, knee, ankle, toe = (Vector(p) for p in lg)
        centers = cr_points([hip + Vector((0, 0, 0.08)), hip, knee + Vector((0, -0.012, 0.02)), knee,
                             (knee + ankle) * 0.5 + Vector((0, 0.02, 0.01)), ankle,
                             ankle + Vector((0, -0.06, -0.06)), ankle + Vector((0, -0.11, -0.115))], 2)
        n = len(centers)
        rx = cr_scalar([0.10, 0.135, 0.125, 0.098, 0.07, 0.052, 0.045, 0.052, 0.064, 0.074], n)
        ry = cr_scalar([0.125, 0.16, 0.14, 0.108, 0.076, 0.055, 0.048, 0.058, 0.072, 0.082], n)
        b.add_part(f"Leg.{side}", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
                   weights=W([f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # haunch jade plate + gem
        ha = blade([(sx * 0.195, 0.02, 0.66), (sx * 0.25, -0.04, 0.58), (sx * 0.27, -0.11, 0.47),
                    (sx * 0.245, -0.17, 0.36)], 0.072, 0.032, up_hint=(0.0, 0.45, 0.89),
                   profile=(0.42, 0.88, 1.0, 0.92, 0.72, 0.48, 0.24, 0.05), samples=9, sides=8)
        b.add_part(f"Plate.Haunch.{side}", ha, "玉青 · Jade", weights={f"Upper.Leg.{side}": 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Plate.HaunchGem.{side}", (sx * 0.228, 0.005, 0.665), 0.028, direction=(sx * 0.62, 0.15, 0.77),
                  material="翡翠 · Emerald", sides=8, weights={f"Upper.Leg.{side}": 1.0}, group="Accents", bezel_minor=0.13)
        # shoulder jade plate + gem (rigid to Chest)
        sh_pl = blade([(sx * 0.18, -0.045, 1.00), (sx * 0.25, -0.045, 0.96), (sx * 0.31, -0.03, 0.885),
                       (sx * 0.335, -0.01, 0.80)], 0.062, 0.032, up_hint=(0.0, 0.35, 0.94),
                      profile=(0.42, 0.86, 1.0, 0.92, 0.70, 0.44, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Plate.Shoulder.{side}", sh_pl, "玉青 · Jade", weights={"Chest": 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Plate.ShoulderGem.{side}", (sx * 0.228, -0.075, 1.005), 0.026, direction=(sx * 0.55, -0.45, 0.70),
                  material="翡翠 · Emerald", sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.13)
        # ankle gold cuff
        cuff = torus(ankle + Vector((0, 0, 0.005)), 0.052, 0.012, axis=(0, 0.15, 0.99), major_seg=16, minor_seg=6)
        b.add_part(f"Leg.{side}.Cuff", cuff, "太阳金 · Gold", weights={f"Lower.Leg.{side}": 1.0}, group="Accents", subsurf=1)
        # foot pad connected to the leg + three toes with long gold talons
        foot_md = quad_sphere((sx * 0.16, -0.075, 0.058), (0.084, 0.128, 0.058), n=3)
        b.add_part(f"Foot.{side}", foot_md, "珍珠 · Pearl", weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        for ti, (tx, ang) in enumerate(((-0.058, -24.0), (0.0, 0.0), (0.058, 24.0))):
            a = math.radians(ang * sx)
            direction = (Matrix.Rotation(a, 3, 'Z') @ Vector((0.0, -1.0, -0.08))).normalized()
            base = Vector((sx * 0.16 + tx * 0.75, -0.135, 0.050))
            toe_c = base + direction * 0.065
            toe_md = quad_sphere(toe_c, (0.038, 0.085, 0.036), n=3, rot=Matrix.Rotation(a, 3, 'Z'))
            b.add_part(f"Foot.{side}.Toe{ti}", toe_md, "珍珠 · Pearl",
                       weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
            claw_pts = [toe_c + direction * 0.050 + Vector((0, 0, 0.022)),
                        toe_c + direction * 0.105 + Vector((0, 0, 0.016)),
                        toe_c + direction * 0.165 + Vector((0, 0, -0.018))]
            claw = tube(claw_pts, [0.030, 0.022, 0.004], sides=8)
            b.add_part(f"Foot.{side}.Claw{ti}", claw, "太阳金 · Gold",
                       weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)

    # ------------------------------------------------------------------ arms
    for side, sx, arm in (("L", 1.0, ARM_L), ("R", -1.0, ARM_R)):
        sh, el, wr, hd = (Vector(p) for p in arm)
        centers = cr_points([sh + Vector((-sx * 0.03, 0.02, 0.02)), sh, el, wr, hd], 3)
        n = len(centers)
        rx = cr_scalar([0.07, 0.078, 0.074, 0.064, 0.054, 0.050, 0.055], n)
        ry = cr_scalar([0.075, 0.084, 0.08, 0.07, 0.058, 0.052, 0.055], n)
        b.add_part(f"Arm.{side}", tube(centers, rx, ry, sides=10, up_hint=(0, 0, 1)), "珍珠 · Pearl",
                   weights=W([f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # shoulder gold band + gem
        ring = torus(sh + Vector((sx * 0.012, -0.005, -0.005)), 0.080, 0.012, axis=(sx * 0.55, -0.5, -0.35),
                     major_seg=18, minor_seg=6)
        b.add_part(f"Arm.{side}.Band", ring, "太阳金 · Gold", weights={f"Upper.Arm.{side}": 1.0}, group="Accents", subsurf=1)
        # paw + three gold claws
        paw = quad_sphere(hd + Vector((-sx * 0.005, -0.018, -0.002)), (0.066, 0.075, 0.058), n=3)
        b.add_part(f"Hand.{side}.Palm", paw, "珍珠 · Pearl", weights={f"Hand.{side}": 1.0}, group="Limbs", subsurf=1)
        T = (hd - wr).normalized()
        for ci, (ox, oy, oz) in enumerate(((-0.038, 0.0, 0.022), (0.0, 0.0, 0.032), (0.038, 0.0, 0.018))):
            base = hd + Vector((sx * ox, -0.035 + oy, -0.012 + oz))
            d = (T + Vector((sx * ox * 2.2, 0.0, -0.35))).normalized()
            pts = [base, base + d * 0.05 + Vector((0, 0, -0.008)), base + d * 0.095 + Vector((0, 0, -0.03))]
            claw = tube(pts, [0.021, 0.013, 0.003], sides=8)
            b.add_part(f"Hand.{side}.Claw{ci}", claw, "太阳金 · Gold", weights={f"Hand.{side}": 1.0},
                       group="Limbs", subsurf=1)
