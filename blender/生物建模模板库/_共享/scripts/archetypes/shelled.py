# -*- coding: utf-8 -*-
"""08 · 甲壳龟形 — 「翡翠玄龟 / JADE TORTOISE」

Shelled / tortoise template: pearl head, neck and sturdy legs, jade malachite
domed shell with gold rim and seven jewel scutes (emerald centre + six jade
plates), ivory plastron, gold claws, emerald eyes.
4 legs IK (pole targets), neck / head / jaw / tail FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, lathe, cr_points, cr_scalar, gem, gem_bezel

SPEC = {
    "number": "08",
    "cn": "甲壳龟形",
    "en": "SHELLED / TORTOISE",
    "slug": "shelled",
    "creature_cn": "翡翠玄龟",
    "creature_en": "JADE TORTOISE",
    "blurb": "甲壳/龟形基础模板 · 4 足 IK + 颈/头/颌/尾 FK，带宝石甲壳与腹甲",
}

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (0.0, -1.0, -2.0)},
        "Chest": {"rot": (0.0, 0.0, -1.5)},
        "Neck.01": {"rot": (-2.0, -1.0, -4.0)},
        "Neck.02": {"rot": (-3.0, -2.0, -6.0)},
        "Head": {"rot": (-2.0, -3.0, -9.0)},
        "IK.Fore.R": {"loc": (0.0, -0.07, 0.05), "rot": (-10.0, 0.0, 0.0)},
        "Tail.01": {"rot": (0.0, 0.0, -7.0)},
        "Tail.02": {"rot": (0.0, 0.0, -10.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (-2.0, 2.0, 5.0)},
        "Chest": {"rot": (-1.0, 0.0, 3.0)},
        "Neck.01": {"rot": (-4.0, -2.0, 5.0)},
        "Neck.02": {"rot": (-5.0, -2.0, 6.0)},
        "Head": {"rot": (-3.0, -4.0, 10.0)},
        "Jaw": {"rot": (15.0, 0.0, 0.0)},
        "IK.Fore.R": {"loc": (-0.02, -0.14, 0.16), "rot": (-18.0, 0.0, 0.0)},
        "IK.Fore.L": {"loc": (0.03, -0.04, 0.0)},
        "IK.Hind.L": {"loc": (0.03, 0.03, 0.0)},
        "Tail.01": {"rot": (-4.0, 0.0, 12.0)},
        "Tail.02": {"rot": (-4.0, 0.0, 15.0)},
    },
}

SHELL_C = Vector((0.0, 0.06, 0.43))
SHELL_R = Vector((0.50, 0.57, 0.40))
FORE_L = ((0.30, -0.26, 0.36), (0.33, -0.27, 0.20), (0.34, -0.30, 0.08), (0.34, -0.375, 0.03))
HIND_L = ((0.28, 0.28, 0.36), (0.31, 0.36, 0.20), (0.32, 0.38, 0.08), (0.32, 0.26, 0.03))


def shell_pt(x, y, lift=0.0):
    u = (x - SHELL_C.x) / SHELL_R.x
    v = (y - SHELL_C.y) / SHELL_R.y
    w = math.sqrt(max(0.02, 1.0 - u * u - v * v))
    p = Vector((x, y, SHELL_C.z + SHELL_R.z * w))
    n = Vector((u / SHELL_R.x, v / SHELL_R.y, w / SHELL_R.z)).normalized()
    return p + n * lift, n


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.12
    b.cam_fill = 0.88
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Body", (0, 0.30, 0.44), (0, 0.02, 0.45), "Root", True, "1 · 躯干与颈")
    b.bone("Chest", (0, 0.02, 0.45), (0, -0.28, 0.45), "Body", True, "1 · 躯干与颈")
    b.bone("Neck.01", (0, -0.28, 0.45), (0, -0.42, 0.51), "Chest", True, "1 · 躯干与颈")
    b.bone("Neck.02", (0, -0.42, 0.51), (0, -0.54, 0.61), "Neck.01", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.60, 0.645), (0, -0.80, 0.64), "Neck.02", True, "2 · 头部")
    b.bone("Jaw", (0, -0.65, 0.615), (0, -0.82, 0.61), "Head", True, "2 · 头部")
    b.bone("Tail.01", (0, 0.50, 0.38), (0, 0.68, 0.34), "Body", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.02", (0, 0.68, 0.34), (0, 0.84, 0.30), "Tail.01", True, "4 · 尾 / 翼 / 饰")
    for side, sx, fo, hi in (("L", 1.0, FORE_L, HIND_L), ("R", -1.0, tuple((-p[0], p[1], p[2]) for p in FORE_L),
                                                        tuple((-p[0], p[1], p[2]) for p in HIND_L))):
        a0, a1, a2, a3 = (Vector(p) for p in fo)
        b.bone(f"Upper.Fore.{side}", a0, a1, "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Fore.{side}", a1, a2, f"Upper.Fore.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Fore.{side}", a2, a3, f"Lower.Fore.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Fore", side, f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Foot.Fore.{side}",
                  pole_pos=(sx * 0.33, 0.0, 0.24), ctrl_pos=(sx * 0.34, -0.34, 0.02), ctrl_size=0.17)
        h0, h1, h2, h3 = (Vector(p) for p in hi)
        b.bone(f"Upper.Hind.{side}", h0, h1, "Body", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Hind.{side}", h1, h2, f"Upper.Hind.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Hind.{side}", h2, h3, f"Lower.Hind.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Hind", side, f"Upper.Hind.{side}", f"Lower.Hind.{side}", f"Foot.Hind.{side}",
                  pole_pos=(sx * 0.31, 0.08, 0.24), ctrl_pos=(sx * 0.32, 0.30, 0.02), ctrl_size=0.17)
    b.finish_rig()

    # ------------------------------------------------------------------ shell + plastron
    # upper half-ellipsoid dome (open underneath, closed by its flat base)
    prof = [(0.0, 1.0)]
    for k in range(1, 10):
        a = math.radians(90.0 * k / 10.0)
        prof.append((math.sin(a), math.cos(a)))
    prof.append((1.0, 0.0))
    dome = lathe(prof, sides=40)
    dome.v = [Vector((p.x * SHELL_R.x, SHELL_C.y + p.y * SHELL_R.y, SHELL_C.z - 0.015 + p.z * SHELL_R.z)) for p in dome.v]
    b.add_part("Shell.Dome", dome, "孔雀石 · Malachite", weights={"Body": 1.0}, group="Body", subsurf=1)
    plast = quad_sphere((0, 0.06, 0.445), (0.465, 0.535, 0.14), n=4)
    b.add_part("Shell.Plastron", plast, "暖白 · Ivory", weights={"Body": 1.0}, group="Body", subsurf=1)
    # slim gold elliptical rim (torus scaled to the shell footprint)
    rim = torus((0, 0, 0), 1.0, 0.036, minor_seg=8, major_seg=72, r_second=0.044)
    rim.v = [Vector((p.x * 0.502, 0.06 + p.y * 0.574, 0.420 + p.z * 0.9)) for p in rim.v]
    b.add_part("Shell.GoldRim", rim, "太阳金 · Gold", weights={"Body": 1.0}, group="Accents", subsurf=1)
    rim2 = torus((0, 0, 0), 0.965, 0.012, minor_seg=6, major_seg=64, r_second=0.016)
    rim2.v = [Vector((p.x * 0.502, 0.06 + p.y * 0.574, 0.452 + p.z * 0.9)) for p in rim2.v]
    b.add_part("Shell.RimLine", rim2, "太阳金 · Gold", weights={"Body": 1.0}, group="Accents", subsurf=1)
    # seven jewel scutes: centre emerald + ring of six jade plates, each with gold bezel
    cpt, cnrm = shell_pt(0.0, 0.06, 0.012)
    b.add_gem("Shell.CentreGem", tuple(cpt), 0.098, direction=cnrm, material="翡翠 · Emerald",
              sides=8, table=0.58, crown=0.18, pavilion=0.20, weights={"Body": 1.0}, group="Accents",
              bezel_minor=0.075)
    for i in range(6):
        a = math.radians(i * 60.0 + 30.0)
        x = 0.27 * math.cos(a)
        y = 0.06 + 0.33 * math.sin(a)
        pt, nrm = shell_pt(x, y, 0.010)
        # orient scute's local up to follow shell normal, with consistent tangent roll
        b.add_gem(f"Shell.Scute{i}", tuple(pt), 0.078, direction=nrm,
                  material="玉青 · Jade" if i % 2 == 0 else "翠青 · JadeLight",
                  sides=6, table=0.58, crown=0.12, pavilion=0.14, up_hint=(0, 1, 0),
                  weights={"Body": 1.0}, group="Accents", bezel_minor=0.055)
    # small gold studs around the rim
    for i in range(10):
        a = math.radians(i * 36.0 + 360.0 / 20.0)
        x = 0.43 * math.cos(a)
        y = 0.06 + 0.49 * math.sin(a)
        pt, nrm = shell_pt(x, y, 0.012)
        b.add_part(f"Shell.Stud{i}", quad_sphere(tuple(pt), (0.026, 0.026, 0.02), n=2), "太阳金 · Gold",
                   weights={"Body": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ neck + head
    centers = cr_points([(0, -0.24, 0.45), (0, -0.35, 0.47), (0, -0.45, 0.53), (0, -0.54, 0.61), (0, -0.60, 0.645)], 3)
    n = len(centers)
    rx = cr_scalar([0.145, 0.13, 0.118, 0.105, 0.10], n)
    ry = cr_scalar([0.15, 0.135, 0.122, 0.108, 0.102], n)
    b.add_part("Body.Neck", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Chest", "Neck.01", "Neck.02", "Head"], blend=0.32), group="Body", subsurf=2)
    centers = cr_points([(0, -0.595, 0.645), (0, -0.68, 0.665), (0, -0.76, 0.655), (0, -0.82, 0.63)], 3)
    n = len(centers)
    b.add_part("Head.Skull", tube(centers, cr_scalar([0.095, 0.14, 0.12, 0.075, 0.036], n),
                                  cr_scalar([0.095, 0.13, 0.112, 0.07, 0.034], n),
                                  sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    centers = cr_points([(0, -0.64, 0.615), (0, -0.72, 0.615), (0, -0.79, 0.608), (0, -0.83, 0.60)], 3)
    n = len(centers)
    b.add_part("Head.Jaw", tube(centers, cr_scalar([0.09, 0.085, 0.06, 0.03], n),
                                cr_scalar([0.035, 0.033, 0.026, 0.016], n),
                                sides=10, up_hint=(1, 0, 0)), "暖白 · Ivory",
               weights={"Jaw": 1.0}, group="Head", subsurf=2)
    # gold beak lip
    pts = cr_points([(0, -0.845, 0.628), (0, -0.835, 0.612), (0, -0.82, 0.598)], 3)
    b.add_part("Head.BeakHook", tube(pts, cr_scalar([0.028, 0.032, 0.022, 0.006], len(pts)), sides=8),
               "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.add_part(f"Head.Nostril.{side}", quad_sphere((sx * 0.025, -0.80, 0.672), (0.011, 0.015, 0.008), n=2),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
        seam = cr_points([(sx * 0.018, -0.825, 0.616), (sx * 0.07, -0.75, 0.612), (sx * 0.10, -0.68, 0.62)], 3)
        b.add_part(f"Head.MouthSeam.{side}", tube(seam, 0.006, sides=6), "墨黑 · Onyx",
                   weights={"Head": 1.0}, group="Head", subsurf=1)
        out = Vector((sx * 0.64, -0.73, 0.24)).normalized()
        c = Vector((sx * 0.112, -0.685, 0.692)) + out * 0.004
        b.add_eye(side, c, out, (0, 0, 1), 0.058, iris="瞳绿 · Iris Emerald", aspect=1.06,
                  iris_ratio=0.74, pupil_ratio=0.44, socket_scale=1.11, bone="Head", glint_scale=0.18)
        brow = blade([(sx * 0.055, -0.72, 0.752), (sx * 0.11, -0.68, 0.756), (sx * 0.165, -0.61, 0.75),
                      (sx * 0.205, -0.53, 0.735)], 0.028, 0.012, up_hint=(0.0, 0.3, 0.95),
                     profile=(0.46, 0.9, 1.0, 0.9, 0.66, 0.4, 0.18, 0.04), samples=8, sides=8)
        b.add_part(f"Head.Brow.{side}", brow, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        horn = blade([(sx * 0.06, -0.64, 0.775), (sx * 0.115, -0.56, 0.80), (sx * 0.17, -0.47, 0.795)],
                     0.030, 0.022, up_hint=(0.0, 0.8, 0.3),
                     profile=(0.55, 0.95, 1.0, 0.82, 0.52, 0.26, 0.06), samples=8, sides=8)
        b.add_part(f"Head.Horn.{side}", horn, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        cheek = blade([(sx * 0.10, -0.66, 0.62), (sx * 0.16, -0.60, 0.61), (sx * 0.21, -0.52, 0.60)],
                      0.042, 0.02, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.44, 0.88, 1.0, 0.9, 0.68, 0.42, 0.2, 0.05), samples=8, sides=8)
        b.add_part(f"Head.CheekFin.{side}", cheek, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.645, 0.765), 0.036, direction=(0, -0.3, 0.95),
              material="翡翠 · Emerald", sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ legs
    for side, sx, fo, hi in (("L", 1.0, FORE_L, HIND_L), ("R", -1.0, tuple((-p[0], p[1], p[2]) for p in FORE_L),
                                                        tuple((-p[0], p[1], p[2]) for p in HIND_L))):
        for limb, pts in (("Fore", fo), ("Hind", hi)):
            a0, a1, a2, a3 = (Vector(p) for p in pts)
            centers = cr_points([a0 + Vector((0, 0, 0.04)), a0, a0.lerp(a1, 0.6), a1, a1.lerp(a2, 0.6), a2,
                                 a2.lerp(a3, 0.5) + Vector((0, 0, -0.015))], 2)
            n = len(centers)
            rx = cr_scalar([0.085, 0.115, 0.12, 0.105, 0.092, 0.082, 0.078, 0.082], n)
            ry = cr_scalar([0.095, 0.13, 0.132, 0.115, 0.098, 0.086, 0.082, 0.088], n)
            b.add_part(f"Leg.{limb}.{side}", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
                       weights=W([f"Upper.{limb}.{side}", f"Lower.{limb}.{side}", f"Foot.{limb}.{side}"], blend=0.32),
                       group="Limbs", subsurf=2)
            # jade leg band + gold ring
            band = torus(a1, 0.104, 0.012, axis=(0, 0.15, 0.99), major_seg=18, minor_seg=6)
            b.add_part(f"Leg.{limb}.{side}.Band", band, "太阳金 · Gold", weights={f"Lower.{limb}.{side}": 1.0},
                       group="Accents", subsurf=1)
            # foot pad + three gold claws pointing forward
            fbase = a2.lerp(a3, 0.62)
            b.add_part(f"Foot.{limb}.{side}", quad_sphere(tuple(fbase + Vector((0, -0.02, 0.04))), (0.105, 0.135, 0.065), n=3),
                       "珍珠 · Pearl", weights={f"Foot.{limb}.{side}": 1.0}, group="Limbs", subsurf=1)
            for ti, (tx, ang) in enumerate(((-0.065, -18.0), (0.0, 0.0), (0.065, 18.0))):
                a = math.radians(ang * sx)
                d = (Matrix.Rotation(a, 3, 'Z') @ Vector((0.0, -1.0, -0.08))).normalized()
                b0 = fbase + Vector((sx * tx * 0.7, -0.075, 0.035))
                cp = [b0 + d * 0.02 + Vector((0, 0, 0.01)), b0 + d * 0.075 + Vector((0, 0, 0.0)),
                      b0 + d * 0.125 + Vector((0, 0, -0.025))]
                claw = tube(cp, [0.032, 0.024, 0.005], sides=8)
                b.add_part(f"Foot.{limb}.{side}.Claw{ti}", claw, "太阳金 · Gold",
                           weights={f"Foot.{limb}.{side}": 1.0}, group="Limbs", subsurf=1)

    # ------------------------------------------------------------------ tail
    centers = cr_points([(0, 0.50, 0.38), (0, 0.64, 0.345), (0, 0.78, 0.31), (0, 0.88, 0.30)], 3)
    n = len(centers)
    r = cr_scalar([0.10, 0.085, 0.065, 0.045, 0.022], n)
    b.add_part("Tail.Stem", tube(centers, r, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Tail.01", "Tail.02"], blend=0.4), group="Body", subsurf=2)
    tip = Vector((0.0, 0.87, 0.30))
    lf = blade([tip, tip + Vector((0, 0.09, 0.04)), tip + Vector((0, 0.17, 0.10)), tip + Vector((0, 0.23, 0.18))],
               0.062, 0.026, up_hint=(1, 0, 0), profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05),
               samples=9, sides=8)
    b.add_part("Tail.Leaf", lf, "玉青 · Jade", weights={"Tail.02": 1.0}, group="Body", subsurf=1)
    b.add_gem("Tail.Gem", tuple(tip + Vector((0, 0.04, 0.035))), 0.030, direction=(0, 0.35, 0.94),
              material="翡翠 · Emerald", sides=8, weights={"Tail.02": 1.0}, group="Accents", bezel_minor=0.12)
