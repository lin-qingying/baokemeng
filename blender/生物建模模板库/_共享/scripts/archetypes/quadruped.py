# -*- coding: utf-8 -*-
"""01 · 四足兽形 — 「翠岚鹿 / EMERALD STAG」

A graceful quadruped beast template: pearl body, jade/emerald dorsal leaves,
gold hooves and collar, ivory antlers tipped with jade leaves, emerald eyes.
4 IK legs + pole targets, spine / neck / head / jaw / ears / antlers / tail FK,
deform-only game skeleton.
"""
from mathutils import Vector, Matrix
from tb_shapes import (
    quad_sphere, tube, blade, feather, torus, lathe, cr_points, cr_scalar,
    qbezier, gem, gem_bezel,
)

SPEC = {
    "number": "01",
    "cn": "四足兽形",
    "en": "QUADRUPED",
    "slug": "quadruped",
    "creature_cn": "翠岚鹿",
    "creature_en": "EMERALD STAG",
    "blurb": "四足兽形基础模板 · 4 足 IK + 脊柱/颈/头/颌/耳/角/尾 FK",
}

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (0.0, -1.2, -2.0)},
        "Chest": {"rot": (1.2, 0.0, -1.5)},
        "Neck.01": {"rot": (-2.0, -1.5, -5.0)},
        "Neck.02": {"rot": (-3.0, -2.0, -6.0)},
        "Head": {"rot": (-2.0, -3.0, -9.0)},
        "IK.Fore.R": {"loc": (0.0, -0.07, 0.045), "rot": (-8.0, 0.0, 0.0)},
        "Tail.01": {"rot": (0.0, 0.0, -6.0)},
        "Tail.02": {"rot": (0.0, 0.0, -9.0)},
        "Tail.03": {"rot": (0.0, 0.0, -11.0)},
        "Ear.L": {"rot": (0.0, 5.0, 0.0)},
        "Ear.R": {"rot": (0.0, -4.0, 0.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body": {"rot": (-1.0, 1.5, 3.0)},
        "Chest": {"rot": (-1.0, 0.0, 2.0)},
        "Neck.01": {"rot": (-4.0, -2.0, 4.0)},
        "Neck.02": {"rot": (-5.0, -2.0, 5.0)},
        "Head": {"rot": (-4.0, -3.0, 9.0)},
        "Jaw": {"rot": (9.0, 0.0, 0.0)},
        "IK.Fore.R": {"loc": (-0.02, -0.18, 0.25), "rot": (-24.0, 0.0, 0.0)},
        "IK.Fore.L": {"loc": (0.02, -0.05, 0.0)},
        "IK.Hind.L": {"loc": (0.03, 0.06, 0.0)},
        "IK.Hind.R": {"loc": (-0.02, -0.04, 0.0)},
        "Tail.01": {"rot": (-4.0, 0.0, 10.0)},
        "Tail.02": {"rot": (-5.0, 0.0, 14.0)},
        "Tail.03": {"rot": (-4.0, 0.0, 16.0)},
        "Ear.L": {"rot": (-8.0, 10.0, 0.0)},
        "Ear.R": {"rot": (-7.0, 8.0, 0.0)},
    },
}


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.28
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.25), None, True, "0 · 总控")
    b.bone("Body", (0, 0.05, 1.00), (0, -0.20, 1.01), "Root", True, "1 · 躯干与颈")
    b.bone("Chest", (0, -0.20, 1.01), (0, -0.44, 1.02), "Body", True, "1 · 躯干与颈")
    b.bone("Neck.01", (0, -0.44, 1.05), (0, -0.52, 1.26), "Chest", True, "1 · 躯干与颈")
    b.bone("Neck.02", (0, -0.52, 1.26), (0, -0.58, 1.48), "Neck.01", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.58, 1.50), (0, -0.84, 1.58), "Neck.02", True, "2 · 头部")
    b.bone("Jaw", (0, -0.68, 1.55), (0, -0.88, 1.49), "Head", True, "2 · 头部")
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.bone(f"Ear.{side}", (sx * 0.135, -0.56, 1.72), (sx * 0.50, -0.37, 1.90), "Head", True, "4 · 尾 / 翼 / 饰")
        b.bone(f"Antler.{side}", (sx * 0.105, -0.575, 1.76), (sx * 0.305, -0.49, 2.29), "Head", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.01", (0, 0.58, 0.95), (0, 0.76, 1.02), "Body", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.02", (0, 0.76, 1.02), (0, 0.90, 1.16), "Tail.01", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.03", (0, 0.90, 1.16), (0, 1.02, 1.31), "Tail.02", True, "4 · 尾 / 翼 / 饰")

    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.bone(f"Upper.Fore.{side}", (sx * 0.17, -0.34, 0.98), (sx * 0.17, -0.30, 0.58), "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Fore.{side}", (sx * 0.17, -0.30, 0.58), (sx * 0.17, -0.355, 0.20), f"Upper.Fore.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hoof.Fore.{side}", (sx * 0.17, -0.355, 0.20), (sx * 0.17, -0.39, 0.02), f"Lower.Fore.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Upper.Hind.{side}", (sx * 0.19, 0.42, 0.97), (sx * 0.19, 0.34, 0.62), "Body", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Hind.{side}", (sx * 0.19, 0.34, 0.62), (sx * 0.19, 0.49, 0.25), f"Upper.Hind.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hoof.Hind.{side}", (sx * 0.19, 0.49, 0.25), (sx * 0.19, 0.43, 0.02), f"Lower.Hind.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Fore", side, f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Hoof.Fore.{side}",
                  pole_pos=(sx * 0.17, 0.16, 0.56), ctrl_pos=(sx * 0.17, -0.39, 0.02), ctrl_size=0.20)
        b.ik_limb("Hind", side, f"Upper.Hind.{side}", f"Lower.Hind.{side}", f"Hoof.Hind.{side}",
                  pole_pos=(sx * 0.19, 0.02, 0.64), ctrl_pos=(sx * 0.19, 0.43, 0.02), ctrl_size=0.20)

    b.finish_rig()

    # ------------------------------------------------------------------ torso
    ctrl = [(0, -0.44, 0.95), (0, -0.28, 1.00), (0, -0.05, 1.02), (0, 0.20, 1.01), (0, 0.42, 0.97), (0, 0.58, 0.90)]
    centers = cr_points(ctrl, 3)
    n = len(centers)
    rx = cr_scalar([0.12, 0.245, 0.278, 0.262, 0.245, 0.20, 0.10], n)
    ry = cr_scalar([0.17, 0.285, 0.318, 0.310, 0.285, 0.235, 0.125], n)
    torso = tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0))
    b.add_part("Body.Torso", torso, "珍珠 · Pearl", weights=W(["Body", "Chest"], blend=0.42),
               group="Body", subsurf=2)

    # ------------------------------------------------------------------ neck
    ctrl = [(0, -0.40, 1.02), (0, -0.47, 1.15), (0, -0.53, 1.30), (0, -0.58, 1.45), (0, -0.60, 1.56)]
    centers = cr_points(ctrl, 3)
    n = len(centers)
    rx = cr_scalar([0.17, 0.155, 0.132, 0.112, 0.102], n)
    ry = cr_scalar([0.185, 0.17, 0.145, 0.122, 0.112], n)
    neck = tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0))
    b.add_part("Body.Neck", neck, "珍珠 · Pearl",
               weights=W(["Chest", "Neck.01", "Neck.02", "Head"], blend=0.30),
               group="Body", subsurf=2)

    # ------------------------------------------------------------------ head
    ctrl = [(0, -0.53, 1.60), (0, -0.63, 1.655), (0, -0.73, 1.635), (0, -0.815, 1.59), (0, -0.88, 1.555)]
    centers = cr_points(ctrl, 3)
    n = len(centers)
    rx = cr_scalar([0.115, 0.165, 0.155, 0.115, 0.075, 0.038], n)
    ry = cr_scalar([0.125, 0.175, 0.16, 0.12, 0.08, 0.04], n)
    head = tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0))
    b.add_part("Head.Skull", head, "珍珠 · Pearl", weights={"Head": 1.0}, group="Head", subsurf=2)

    # lower jaw
    centers = cr_points([(0, -0.63, 1.55), (0, -0.72, 1.532), (0, -0.80, 1.512), (0, -0.872, 1.50)], 3)
    n = len(centers)
    rx = cr_scalar([0.09, 0.082, 0.06, 0.032], n)
    ry = cr_scalar([0.038, 0.038, 0.03, 0.02], n)
    jaw = tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0))
    b.add_part("Head.Jaw", jaw, "暖白 · Ivory", weights={"Jaw": 1.0}, group="Head", subsurf=2)

    # nose
    b.add_part("Head.Nose", quad_sphere((0, -0.902, 1.558), (0.036, 0.028, 0.026), n=3),
               "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
    # mouth seam line
    for side, sx in (("L", 1.0), ("R", -1.0)):
        pts = cr_points([(sx * 0.012, -0.892, 1.523), (sx * 0.052, -0.84, 1.52),
                         (sx * 0.088, -0.775, 1.532), (sx * 0.108, -0.71, 1.555)], 3)
        seam = tube(pts, 0.0065, sides=6)
        b.add_part(f"Head.MouthSeam.{side}", seam, "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)

    # emerald eyes
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.72, -0.66, 0.22)).normalized()
        c = Vector((sx * 0.146, -0.702, 1.672)) + out * 0.010
        b.add_eye(side, c, out, (0, 0, 1), 0.072, iris="瞳绿 · Iris Emerald", aspect=1.06,
                  iris_ratio=0.80, pupil_ratio=0.38, bone="Head", glint_scale=0.17)

    # forehead gem + gold brow blades
    b.add_gem("Head.ForeheadGem", (0, -0.648, 1.822), 0.052, direction=(0, -0.28, 0.96),
              material="翡翠 · Emerald", sides=8, weights={"Head": 1.0}, bezel_minor=0.11)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        md = blade([(sx * 0.068, -0.655, 1.785), (sx * 0.125, -0.63, 1.83), (sx * 0.19, -0.56, 1.875),
                    (sx * 0.245, -0.49, 1.905)], 0.030, 0.012, up_hint=(0.0, 0.35, 0.94),
                   profile=(0.45, 0.9, 1.0, 0.92, 0.72, 0.5, 0.28, 0.06), samples=9, sides=8)
        b.add_part(f"Head.Brow.{side}", md, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)

    # jade cheek fins (swept back from behind the eyes)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        md = blade([(sx * 0.09, -0.64, 1.60), (sx * 0.165, -0.585, 1.585), (sx * 0.24, -0.505, 1.56),
                    (sx * 0.30, -0.415, 1.545)], 0.060, 0.026, up_hint=(0.0, 0.25, 0.97),
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.5, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Head.CheekFin.{side}", md, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
        md2 = blade([(sx * 0.095, -0.625, 1.675), (sx * 0.165, -0.555, 1.69), (sx * 0.23, -0.455, 1.70)],
                    0.030, 0.016, up_hint=(0.0, 0.2, 0.98),
                    profile=(0.4, 0.85, 1.0, 0.86, 0.55, 0.25), samples=7, sides=8)
        b.add_part(f"Head.CheekAccent.{side}", md2, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)

    # ------------------------------------------------------------------ ears
    for side, sx in (("L", 1.0), ("R", -1.0)):
        ctrl = [(sx * 0.135, -0.56, 1.72), (sx * 0.25, -0.52, 1.80), (sx * 0.38, -0.44, 1.86), (sx * 0.50, -0.37, 1.90)]
        ear = blade(ctrl, 0.088, 0.034, up_hint=(sx * 0.35, -0.10, -0.93),
                    profile=(0.45, 0.86, 1.0, 0.95, 0.78, 0.54, 0.28, 0.07), samples=11, sides=8)
        b.add_part(f"Ear.{side}.Outer", ear, "珍珠 · Pearl", weights={f"Ear.{side}": 1.0}, group="Head", subsurf=1)
        ctrl_in = [(sx * 0.18, -0.59, 1.752), (sx * 0.28, -0.545, 1.81), (sx * 0.40, -0.465, 1.855)]
        inner = blade(ctrl_in, 0.048, 0.012, up_hint=(sx * 0.35, -0.10, -0.93),
                      profile=(0.4, 0.85, 1.0, 0.92, 0.68, 0.42, 0.18), samples=9, sides=8)
        b.add_part(f"Ear.{side}.Inner", inner, "翠青 · JadeLight", weights={f"Ear.{side}": 1.0}, group="Head", subsurf=1)
        cuff = torus((sx * 0.165, -0.552, 1.742), 0.050, 0.012, axis=(sx * 0.80, 0.34, 0.49), major_seg=18, minor_seg=6)
        b.add_part(f"Ear.{side}.Cuff", cuff, "太阳金 · Gold", weights={f"Ear.{side}": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ antlers
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bn = {f"Antler.{side}": 1.0}
        main = cr_points([(sx * 0.105, -0.575, 1.75), (sx * 0.145, -0.565, 1.88), (sx * 0.195, -0.545, 2.02),
                          (sx * 0.255, -0.515, 2.16), (sx * 0.305, -0.49, 2.29)], 3)
        n = len(main)
        r = cr_scalar([0.042, 0.038, 0.032, 0.026, 0.017, 0.009], n)
        b.add_part(f"Antler.{side}.Beam", tube(main, r, sides=8, up_hint=(1, 0, 0)),
                   "暖白 · Ivory", weights=bn, group="Head", subsurf=1)
        ta = cr_points([(sx * 0.165, -0.558, 1.955), (sx * 0.15, -0.605, 2.035), (sx * 0.132, -0.645, 2.12)], 3)
        ra = cr_scalar([0.028, 0.023, 0.015, 0.008], len(ta))
        b.add_part(f"Antler.{side}.TineA", tube(ta, ra, sides=8, up_hint=(1, 0, 0)),
                   "暖白 · Ivory", weights=bn, group="Head", subsurf=1)
        tb = cr_points([(sx * 0.235, -0.527, 2.10), (sx * 0.215, -0.558, 2.19), (sx * 0.198, -0.585, 2.27)], 3)
        rb = cr_scalar([0.024, 0.020, 0.013, 0.007], len(tb))
        b.add_part(f"Antler.{side}.TineB", tube(tb, rb, sides=8, up_hint=(1, 0, 0)),
                   "暖白 · Ivory", weights=bn, group="Head", subsurf=1)
        ring = torus((sx * 0.112, -0.572, 1.785), 0.048, 0.012, axis=(sx * 0.24, 0.06, 0.97), major_seg=18, minor_seg=6)
        b.add_part(f"Antler.{side}.Ring", ring, "太阳金 · Gold", weights=bn, group="Accents", subsurf=1)
        leaves = [
            ([(sx * 0.305, -0.492, 2.275), (sx * 0.33, -0.505, 2.36), (sx * 0.352, -0.52, 2.46)], 0.060, "翠青 · JadeLight"),
            ([(sx * 0.133, -0.642, 2.105), (sx * 0.122, -0.675, 2.19), (sx * 0.112, -0.705, 2.28)], 0.050, "玉青 · Jade"),
            ([(sx * 0.199, -0.583, 2.255), (sx * 0.192, -0.62, 2.34), (sx * 0.185, -0.655, 2.43)], 0.048, "玉青 · Jade"),
        ]
        for li, (pts, wd, mk) in enumerate(leaves):
            lf = blade(pts, wd, 0.024, up_hint=(sx, 0.0, 0.18),
                       profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=9, sides=8)
            b.add_part(f"Antler.{side}.Leaf{li}", lf, mk, weights=bn, group="Head", subsurf=1)
        for gi, (c, d, sz) in enumerate((
            ((sx * 0.305, -0.50, 2.30), (sx * 0.55, -0.25, 0.80), 0.028),
            ((sx * 0.133, -0.65, 2.135), (sx * 0.35, -0.55, 0.76), 0.021),
            ((sx * 0.198, -0.59, 2.285), (sx * 0.50, -0.35, 0.79), 0.021),
        )):
            b.add_gem(f"Antler.{side}.Gem{gi}", c, sz, direction=d, material="翡翠 · Emerald",
                      sides=8, weights=bn, group="Accents", bezel_minor=0.11)

    # ------------------------------------------------------------------ legs
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # ---- foreleg
        ctrl = [(sx * 0.17, -0.34, 1.00), (sx * 0.172, -0.335, 0.86), (sx * 0.17, -0.315, 0.70),
                (sx * 0.17, -0.30, 0.57), (sx * 0.17, -0.315, 0.46), (sx * 0.17, -0.345, 0.32),
                (sx * 0.17, -0.36, 0.19)]
        centers = cr_points(ctrl, 2)
        n = len(centers)
        rx = cr_scalar([0.112, 0.106, 0.094, 0.079, 0.062, 0.053, 0.051, 0.054], n)
        ry = cr_scalar([0.132, 0.122, 0.101, 0.083, 0.064, 0.054, 0.052, 0.057], n)
        leg = tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0))
        b.add_part(f"Leg.Fore.{side}", leg, "珍珠 · Pearl",
                   weights=W([f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Hoof.Fore.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # gold hoof + jade cuff
        hc = cr_points([(sx * 0.17, -0.35, 0.17), (sx * 0.17, -0.362, 0.105), (sx * 0.17, -0.382, 0.045),
                        (sx * 0.17, -0.392, 0.0)], 2)
        hx = cr_scalar([0.054, 0.064, 0.062, 0.050, 0.044], len(hc))
        hy = cr_scalar([0.068, 0.086, 0.094, 0.082, 0.062], len(hc))
        b.add_part(f"Hoof.Fore.{side}", tube(hc, hx, hy, sides=10, up_hint=(1, 0, 0)), "太阳金 · Gold",
                   weights={f"Hoof.Fore.{side}": 1.0}, group="Limbs", subsurf=2)
        cuff = torus((sx * 0.17, -0.352, 0.174), 0.058, 0.013, axis=(0, -0.18, 0.98), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.Fore.{side}.Cuff", cuff, "玉青 · Jade", weights={f"Hoof.Fore.{side}": 1.0}, group="Accents", subsurf=1)

        # ---- hind leg
        ctrl = [(sx * 0.19, 0.43, 0.99), (sx * 0.195, 0.405, 0.84), (sx * 0.19, 0.36, 0.70),
                (sx * 0.19, 0.34, 0.62), (sx * 0.19, 0.385, 0.48), (sx * 0.19, 0.46, 0.33),
                (sx * 0.19, 0.49, 0.25), (sx * 0.19, 0.46, 0.17)]
        centers = cr_points(ctrl, 2)
        n = len(centers)
        rx = cr_scalar([0.122, 0.133, 0.119, 0.094, 0.069, 0.054, 0.049, 0.050, 0.054], n)
        ry = cr_scalar([0.148, 0.162, 0.138, 0.106, 0.077, 0.058, 0.051, 0.052, 0.058], n)
        leg = tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0))
        b.add_part(f"Leg.Hind.{side}", leg, "珍珠 · Pearl",
                   weights=W([f"Upper.Hind.{side}", f"Lower.Hind.{side}", f"Hoof.Hind.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        hc = cr_points([(sx * 0.19, 0.47, 0.205), (sx * 0.19, 0.455, 0.125), (sx * 0.19, 0.442, 0.055),
                        (sx * 0.19, 0.438, 0.0)], 2)
        hx = cr_scalar([0.054, 0.065, 0.062, 0.050, 0.044], len(hc))
        hy = cr_scalar([0.068, 0.088, 0.096, 0.084, 0.064], len(hc))
        b.add_part(f"Hoof.Hind.{side}", tube(hc, hx, hy, sides=10, up_hint=(1, 0, 0)), "太阳金 · Gold",
                   weights={f"Hoof.Hind.{side}": 1.0}, group="Limbs", subsurf=2)
        cuff = torus((sx * 0.19, 0.468, 0.212), 0.059, 0.013, axis=(0, 0.18, 0.98), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.Hind.{side}.Cuff", cuff, "玉青 · Jade", weights={f"Hoof.Hind.{side}": 1.0}, group="Accents", subsurf=1)

        # pearl shoulder & haunch plates + emerald studs
        sh = blade([(sx * 0.235, -0.35, 1.075), (sx * 0.30, -0.24, 1.02), (sx * 0.33, -0.10, 0.92),
                    (sx * 0.315, 0.04, 0.81)], 0.072, 0.036, up_hint=(0.0, 0.45, 0.89),
                   profile=(0.42, 0.88, 1.0, 0.93, 0.74, 0.5, 0.26, 0.05), samples=10, sides=8)
        b.add_part(f"Plate.Shoulder.{side}", sh, "珍珠 · Pearl", weights={"Chest": 1.0}, group="Body", subsurf=1)
        ha = blade([(sx * 0.265, 0.45, 1.02), (sx * 0.325, 0.35, 0.965), (sx * 0.35, 0.19, 0.85),
                    (sx * 0.335, 0.04, 0.73)], 0.074, 0.036, up_hint=(0.0, 0.45, 0.89),
                   profile=(0.42, 0.88, 1.0, 0.93, 0.74, 0.5, 0.26, 0.05), samples=10, sides=8)
        b.add_part(f"Plate.Haunch.{side}", ha, "珍珠 · Pearl", weights={"Body": 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Plate.ShoulderGem.{side}", (sx * 0.292, -0.35, 1.07), 0.033,
                  direction=(sx * 0.70, -0.42, 0.58), material="翡翠 · Emerald", sides=8,
                  weights={"Chest": 1.0}, group="Accents", bezel_minor=0.12)
        b.add_gem(f"Plate.HaunchGem.{side}", (sx * 0.315, 0.485, 1.005), 0.032,
                  direction=(sx * 0.70, 0.42, 0.58), material="翡翠 · Emerald", sides=8,
                  weights={"Body": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ tail
    ctrl = [(0, 0.56, 0.94), (0, 0.68, 0.99), (0, 0.81, 1.08), (0, 0.93, 1.20), (0, 1.02, 1.30)]
    centers = cr_points(ctrl, 3)
    n = len(centers)
    r = cr_scalar([0.11, 0.10, 0.085, 0.065, 0.045, 0.028], n)
    b.add_part("Tail.Stem", tube(centers, r, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Tail.01", "Tail.02", "Tail.03"], blend=0.34), group="Body", subsurf=2)
    ring = torus((0, 0.63, 0.965), 0.107, 0.016, axis=(0, 0.82, 0.57), major_seg=22, minor_seg=6)
    b.add_part("Tail.BaseRing", ring, "太阳金 · Gold", weights={"Tail.01": 1.0}, group="Accents", subsurf=1)
    # tail plume: three jade leaves swept backward like a flowing brush
    bn = {"Tail.03": 1.0}
    leaf_ctrls = [
        ([(0, 0.99, 1.29), (0, 1.10, 1.36), (0, 1.22, 1.41), (0, 1.35, 1.41)], 0.085, "玉青 · Jade", (1, 0, 0)),
        ([(0.02, 0.99, 1.29), (0.07, 1.10, 1.34), (0.15, 1.19, 1.36), (0.25, 1.25, 1.33)], 0.066, "翠青 · JadeLight", (0.7, -0.6, 0.35)),
        ([(-0.02, 0.99, 1.29), (-0.07, 1.10, 1.34), (-0.15, 1.19, 1.36), (-0.25, 1.25, 1.33)], 0.066, "翠青 · JadeLight", (-0.7, -0.6, 0.35)),
    ]
    for li, (pts, wd, mk, uh) in enumerate(leaf_ctrls):
        lf = blade(pts, wd, 0.030, up_hint=uh,
                   profile=(0.45, 0.88, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=10, sides=8)
        b.add_part(f"Tail.Leaf{li}", lf, mk, weights=bn, group="Body", subsurf=1)
        mid_pts = [Vector(p) + Vector((0, 0, 0.014 if li == 0 else 0.010)) for p in pts]
        rib = tube(cr_points(mid_pts, 3), 0.006, sides=6)
        b.add_part(f"Tail.Leaf{li}.Vein", rib, "太阳金 · Gold", weights=bn, group="Accents", subsurf=1)
    b.add_gem("Tail.Gem", (0, 1.015, 1.325), 0.043, direction=(0, 0.62, 0.78), material="翡翠 · Emerald",
              sides=8, weights=bn, group="Accents", bezel_minor=0.11)

    # ------------------------------------------------------------------ dorsal leaf plates
    dorsal = [
        ("Dorsal.01", [(0, -0.36, 1.255), (0, -0.29, 1.32), (0, -0.20, 1.375), (0, -0.10, 1.405)], 0.080, "玉青 · Jade", "Chest"),
        ("Dorsal.02", [(0, -0.10, 1.335), (0, -0.02, 1.39), (0, 0.07, 1.42), (0, 0.16, 1.42)], 0.085, "玉青 · Jade", "Body"),
        ("Dorsal.03", [(0, 0.17, 1.30), (0, 0.24, 1.35), (0, 0.32, 1.37), (0, 0.40, 1.36)], 0.075, "玉青 · Jade", "Body"),
    ]
    for name, pts, wd, mk, bn in dorsal:
        lf = blade(pts, wd, 0.034, up_hint=(1, 0, 0.05),
                   profile=(0.45, 0.88, 1.0, 0.93, 0.74, 0.5, 0.26, 0.05), samples=9, sides=8)
        b.add_part(name, lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)
    for gi, (c, d, sz, bn) in enumerate((
        ((0, -0.375, 1.295), (0, -0.55, 0.83), 0.032, "Chest"),
        ((0, -0.115, 1.365), (0, -0.55, 0.83), 0.036, "Body"),
        ((0, 0.165, 1.325), (0, -0.55, 0.83), 0.032, "Body"),
    )):
        b.add_gem(f"Dorsal.Gem{gi}", c, sz, direction=d, material="翡翠 · Emerald", sides=8,
                  weights={bn: 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ chest ruff + necklace
    ruff = [
        ([(0, -0.50, 1.10), (0, -0.56, 1.02), (0, -0.58, 0.93), (0, -0.57, 0.84)], 0.075, "珍珠 · Pearl"),
        ([(0.06, -0.47, 1.09), (0.105, -0.54, 1.02), (0.135, -0.56, 0.93), (0.15, -0.55, 0.85)], 0.060, "翠青 · JadeLight"),
        ([(-0.06, -0.47, 1.09), (-0.105, -0.54, 1.02), (-0.135, -0.56, 0.93), (-0.15, -0.55, 0.85)], 0.060, "翠青 · JadeLight"),
        ([(0.11, -0.42, 1.09), (0.17, -0.50, 1.03), (0.205, -0.52, 0.96), (0.225, -0.50, 0.89)], 0.050, "珍珠 · Pearl"),
        ([(-0.11, -0.42, 1.09), (-0.17, -0.50, 1.03), (-0.205, -0.52, 0.96), (-0.225, -0.50, 0.89)], 0.050, "珍珠 · Pearl"),
    ]
    for ri, (pts, wd, mk) in enumerate(ruff):
        lf = blade(pts, wd, 0.030, up_hint=(1, -0.15, 0.05),
                   profile=(0.45, 0.88, 1.0, 0.93, 0.74, 0.5, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Ruff.{ri}", lf, mk, weights={"Chest": 1.0}, group="Body", subsurf=1)
    collar = torus((0, -0.455, 1.115), 0.190, 0.014, axis=(0, -0.36, 0.93), major_seg=28, minor_seg=6, r_second=0.026)
    b.add_part("Collar.Ring", collar, "太阳金 · Gold", weights={"Chest": 1.0}, group="Accents", subsurf=1)
    b.add_gem("Collar.Pendant", (0, -0.575, 1.055), 0.046, direction=(0, -0.94, -0.33),
              material="翡翠 · Emerald", sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.11)
