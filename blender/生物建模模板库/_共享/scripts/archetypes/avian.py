# -*- coding: utf-8 -*-
"""03 · 鸟形 — 「翡翠隼 / EMERALD FALCON」

Avian biped template: pearl plumage, emerald layered wings and crest, gold
hooked beak and talons, amber falcon eyes, long emerald tail fan.
2 legs IK + 2 wings IK (pole targets), spine / neck / head / jaw / tail FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "03",
    "cn": "鸟形",
    "en": "AVIAN",
    "slug": "avian",
    "creature_cn": "翡翠隼",
    "creature_en": "EMERALD FALCON",
    "blurb": "鸟形基础模板 · 2 足 + 2 翼 IK，脊柱/颈/头/喙/尾羽 FK",
}

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Chest": {"rot": (-1.0, 0.0, -2.0)},
        "Neck.01": {"rot": (-2.0, -1.0, -4.0)},
        "Neck.02": {"rot": (-2.0, -1.0, -5.0)},
        "Head": {"rot": (2.0, -3.0, -8.0)},
        "IK.Wing.L": {"loc": (0.02, 0.0, 0.06)},
        "IK.Wing.R": {"loc": (-0.02, 0.0, 0.04)},
        "Tail.01": {"rot": (2.0, 0.0, -5.0)},
        "Tail.02": {"rot": (4.0, 0.0, -8.0)},
        "IK.Leg.R": {"loc": (0.0, -0.04, 0.03), "rot": (-10.0, 0.0, 0.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Chest": {"rot": (-4.0, 0.0, 5.0)},
        "Neck.01": {"rot": (-4.0, -2.0, 4.0)},
        "Neck.02": {"rot": (-4.0, -2.0, 5.0)},
        "Head": {"rot": (-2.0, -4.0, 10.0)},
        "Jaw": {"rot": (14.0, 0.0, 0.0)},
        "IK.Wing.L": {"loc": (0.06, -0.04, 0.18)},
        "IK.Wing.R": {"loc": (-0.10, -0.04, 0.26)},
        "IK.Leg.R": {"loc": (-0.02, -0.10, 0.12), "rot": (-20.0, 0.0, 0.0)},
        "Tail.01": {"rot": (-4.0, 0.0, 10.0)},
        "Tail.02": {"rot": (-6.0, 0.0, 14.0)},
    },
}

LEG_L = ((0.105, 0.08, 0.46), (0.115, -0.03, 0.32), (0.110, 0.035, 0.12), (0.110, -0.10, 0.02))
LEG_R = tuple((-x, y, z) for (x, y, z) in LEG_L)
WING_L = ((0.16, -0.02, 0.70), (0.38, 0.035, 0.815), (0.50, 0.16, 0.815), (0.56, 0.265, 0.79))
WING_R = tuple((-x, y, z) for (x, y, z) in WING_L)


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.15
    b.cam_fill = 0.92
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Hips", (0, 0.28, 0.55), (0, 0.12, 0.60), "Root", True, "1 · 躯干与颈")
    b.bone("Chest", (0, 0.12, 0.60), (0, -0.09, 0.65), "Hips", True, "1 · 躯干与颈")
    b.bone("Neck.01", (0, -0.09, 0.65), (0, -0.155, 0.80), "Chest", True, "1 · 躯干与颈")
    b.bone("Neck.02", (0, -0.155, 0.80), (0, -0.17, 0.955), "Neck.01", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.17, 0.955), (0, -0.34, 1.005), "Neck.02", True, "2 · 头部")
    b.bone("Jaw", (0, -0.25, 0.955), (0, -0.45, 0.925), "Head", True, "2 · 头部")
    b.bone("Tail.01", (0, 0.38, 0.50), (0, 0.58, 0.49), "Hips", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.02", (0, 0.58, 0.49), (0, 0.82, 0.41), "Tail.01", True, "4 · 尾 / 翼 / 饰")
    # crest feathers (FK)
    b.bone("Crest.01", (0, -0.17, 1.075), (0, 0.04, 1.16), "Head", True, "4 · 尾 / 翼 / 饰")
    for side, sx, lg, wg in (("L", 1.0, LEG_L, WING_L), ("R", -1.0, LEG_R, WING_R)):
        hip, knee, ankle, toe = (Vector(p) for p in lg)
        b.bone(f"Upper.Leg.{side}", hip, knee, "Hips", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Leg.{side}", knee, ankle, f"Upper.Leg.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Leg.{side}", ankle, toe, f"Lower.Leg.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leg", side, f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}",
                  pole_pos=(sx * 0.115, -0.34, 0.30), ctrl_pos=(sx * 0.11, -0.12, 0.02), ctrl_size=0.15)
        sh, el, wr, tip = (Vector(p) for p in wg)
        b.bone(f"Upper.Wing.{side}", sh, el, "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Wing.{side}", el, wr, f"Upper.Wing.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hand.Wing.{side}", wr, tip, f"Lower.Wing.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Wing", side, f"Upper.Wing.{side}", f"Lower.Wing.{side}", f"Hand.Wing.{side}",
                  joint_pos=tuple(wr), ctrl_pos=tuple(wr + Vector((0.0, 0.06, -0.02))),
                  pole_pos=(sx * 0.54, -0.06, 1.02), ctrl_size=0.15, copy_rot=False)
    b.finish_rig()

    # ------------------------------------------------------------------ body
    centers = cr_points([(0, -0.20, 0.62), (0, -0.06, 0.60), (0, 0.12, 0.57), (0, 0.29, 0.53), (0, 0.41, 0.47)], 3)
    n = len(centers)
    rx = cr_scalar([0.11, 0.195, 0.21, 0.185, 0.13, 0.07], n)
    ry = cr_scalar([0.125, 0.205, 0.218, 0.19, 0.135, 0.075], n)
    b.add_part("Body.Torso", tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Hips", "Chest"], blend=0.45), group="Body", subsurf=2)
    # breast jade plumage
    for i, (pts, wd, mk) in enumerate((
        ([(0, -0.165, 0.70), (0, -0.205, 0.63), (0, -0.215, 0.55), (0, -0.20, 0.48)], 0.070, "玉青 · Jade"),
        ([(0.06, -0.15, 0.69), (0.095, -0.19, 0.62), (0.11, -0.195, 0.555), (0.10, -0.18, 0.50)], 0.052, "翠青 · JadeLight"),
        ([(-0.06, -0.15, 0.69), (-0.095, -0.19, 0.62), (-0.11, -0.195, 0.555), (-0.10, -0.18, 0.50)], 0.052, "翠青 · JadeLight"),
    )):
        lf = blade(pts, wd, 0.028, up_hint=(1, 0, 0),
                   profile=(0.44, 0.88, 1.0, 0.93, 0.74, 0.5, 0.25, 0.05), samples=9, sides=8)
        b.add_part(f"Breast.{i}", lf, mk, weights={"Chest": 1.0}, group="Body", subsurf=1)
    b.add_gem("Chest.Gem", (0, -0.232, 0.66), 0.036, direction=(0, -0.97, 0.20), material="翡翠 · Emerald",
              sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ neck + head
    centers = cr_points([(0, -0.075, 0.64), (0, -0.13, 0.74), (0, -0.165, 0.85), (0, -0.172, 0.955)], 3)
    n = len(centers)
    rx = cr_scalar([0.11, 0.095, 0.082, 0.076], n)
    ry = cr_scalar([0.118, 0.10, 0.086, 0.08], n)
    b.add_part("Body.Neck", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Chest", "Neck.01", "Neck.02", "Head"], blend=0.30), group="Body", subsurf=2)
    centers = cr_points([(0, -0.14, 0.985), (0, -0.22, 1.01), (0, -0.30, 0.995), (0, -0.365, 0.975)], 3)
    n = len(centers)
    rx = cr_scalar([0.095, 0.135, 0.115, 0.078], n)
    ry = cr_scalar([0.10, 0.142, 0.12, 0.082], n)
    b.add_part("Head.Skull", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    # hooked gold upper beak
    bc = cr_points([(0, -0.34, 0.985), (0, -0.415, 0.978), (0, -0.47, 0.958), (0, -0.505, 0.925), (0, -0.512, 0.885)], 3)
    n = len(bc)
    bx = cr_scalar([0.060, 0.050, 0.038, 0.024, 0.012, 0.004], n)
    by = cr_scalar([0.056, 0.048, 0.038, 0.028, 0.014, 0.005], n)
    b.add_part("Head.BeakUpper", tube(bc, bx, by, sides=10, up_hint=(1, 0, 0)), "太阳金 · Gold",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    lc = cr_points([(0, -0.335, 0.948), (0, -0.40, 0.938), (0, -0.46, 0.922), (0, -0.483, 0.905)], 3)
    n = len(lc)
    lx = cr_scalar([0.046, 0.036, 0.022, 0.008, 0.003], n)
    ly = cr_scalar([0.026, 0.022, 0.015, 0.008, 0.004], n)
    b.add_part("Head.BeakLower", tube(lc, lx, ly, sides=8, up_hint=(1, 0, 0)), "太阳金 · Gold",
               weights={"Jaw": 1.0}, group="Head", subsurf=2)
    # cere / nostrils
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.add_part(f"Head.Nostril.{side}", quad_sphere((sx * 0.028, -0.383, 1.005), (0.011, 0.016, 0.008), n=2),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
    # amber eyes
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.66, -0.72, 0.22)).normalized()
        c = Vector((sx * 0.108, -0.262, 1.012)) + out * 0.005
        b.add_eye(side, c, out, (0, 0, 1), 0.058, iris="瞳金 · Iris Amber", aspect=1.04,
                  iris_ratio=0.72, pupil_ratio=0.46, socket_scale=1.12, bone="Head", glint_scale=0.18)
        # gold brow sweep
        brow = blade([(sx * 0.055, -0.285, 1.065), (sx * 0.10, -0.255, 1.07), (sx * 0.155, -0.19, 1.07),
                      (sx * 0.21, -0.11, 1.075)], 0.024, 0.011, up_hint=(0.0, 0.3, 0.95),
                     profile=(0.5, 0.9, 1.0, 0.86, 0.62, 0.36, 0.14), samples=8, sides=8)
        b.add_part(f"Head.Brow.{side}", brow, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        # jade cheek feathers
        cheek = blade([(sx * 0.095, -0.235, 0.96), (sx * 0.16, -0.19, 0.945), (sx * 0.225, -0.10, 0.93),
                       (sx * 0.27, -0.01, 0.925)], 0.045, 0.022, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Head.Cheek.{side}", cheek, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.205, 1.10), 0.034, direction=(0, -0.30, 0.95), material="翡翠 · Emerald",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.13)

    # three-feather jade crest + gold crest band
    for i, (pts, wd, mk, bn) in enumerate((
        ([(0, -0.175, 1.075), (0, -0.10, 1.14), (0, 0.0, 1.185), (0, 0.10, 1.19)], 0.072, "玉青 · Jade", "Crest.01"),
        ([(0.03, -0.175, 1.07), (0.08, -0.10, 1.12), (0.15, -0.02, 1.145), (0.22, 0.06, 1.14)], 0.056, "翠青 · JadeLight", "Head"),
        ([(-0.03, -0.175, 1.07), (-0.08, -0.10, 1.12), (-0.15, -0.02, 1.145), (-0.22, 0.06, 1.14)], 0.056, "翠青 · JadeLight", "Head"),
    )):
        lf = blade(pts, wd, 0.028, up_hint=(1, 0, 0) if i == 0 else (0.3, 0.3, 0.9),
                   profile=(0.42, 0.86, 1.0, 0.94, 0.78, 0.54, 0.28, 0.06), samples=10, sides=8)
        b.add_part(f"Crest.{i}", lf, mk, weights={bn: 1.0}, group="Head", subsurf=1)
    band = torus((0, -0.185, 1.07), 0.082, 0.011, axis=(0, -0.55, 0.83), major_seg=20, minor_seg=6, r_second=0.02)
    b.add_part("Crest.Band", band, "太阳金 · Gold", weights={"Head": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ wings
    for side, sx, wg in (("L", 1.0, WING_L), ("R", -1.0, WING_R)):
        sh, el, wr, tip = (Vector(p) for p in wg)
        # wing arm bones geometry
        centers = cr_points([sh + Vector((-sx * 0.03, 0.02, 0.01)), sh, el, wr, tip], 3)
        n = len(centers)
        rx = cr_scalar([0.055, 0.06, 0.055, 0.048, 0.040, 0.033, 0.025], n)
        ry = cr_scalar([0.058, 0.064, 0.058, 0.05, 0.042, 0.035, 0.027], n)
        b.add_part(f"Wing.{side}.Arm", tube(centers, rx, ry, sides=10, up_hint=(0, 0, 1)), "珍珠 · Pearl",
                   weights=W([f"Upper.Wing.{side}", f"Lower.Wing.{side}", f"Hand.Wing.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # shoulder gold ring + gem
        ring = torus(sh + Vector((sx * 0.015, -0.005, 0.0)), 0.072, 0.011, axis=(sx * 0.50, -0.35, -0.15),
                     major_seg=18, minor_seg=6)
        b.add_part(f"Wing.{side}.Ring", ring, "太阳金 · Gold", weights={f"Upper.Wing.{side}": 1.0}, group="Accents", subsurf=1)
        b.add_gem(f"Wing.{side}.Gem", sh + Vector((sx * 0.03, -0.05, 0.055)), 0.028,
                  direction=(sx * 0.35, -0.45, 0.82), material="翡翠 · Emerald", sides=8,
                  weights={f"Upper.Wing.{side}": 1.0}, group="Accents", bezel_minor=0.13)
        # primary feathers from wrist / hand
        starts = [(wr + Vector((0, 0.01, -0.01)), 0.46, 0.066, "玉青 · Jade"),
                  (wr.lerp(tip, 0.35) + Vector((0, 0.01, -0.01)), 0.56, 0.072, "玉青 · Jade"),
                  (wr.lerp(tip, 0.7) + Vector((0, 0.01, -0.005)), 0.64, 0.078, "翠青 · JadeLight"),
                  (tip + Vector((0, 0.0, -0.005)), 0.60, 0.070, "翠青 · JadeLight")]
        for fi, (s0, length, wd, mk) in enumerate(starts):
            d = Vector((sx * (0.16 + fi * 0.20), 0.80, -0.50 + fi * 0.05)).normalized()
            pts = [s0, s0 + d * (length * 0.35), s0 + d * (length * 0.70) + Vector((0, 0, 0.015)),
                   s0 + d * length + Vector((0, 0.02, 0.055))]
            lf = blade(pts, wd, 0.026, up_hint=(sx * 0.55, -0.25, 0.80) if True else (1, 0, 0),
                       profile=(0.36, 0.82, 1.0, 0.96, 0.80, 0.58, 0.36, 0.12), samples=11, sides=8)
            b.add_part(f"Wing.{side}.Primary{fi}", lf, mk,
                       weights={f"Hand.Wing.{side}": 1.0}, group="Limbs", subsurf=1)
        # secondary feathers (shorter, from forearm)
        for fi in range(3):
            s0 = el.lerp(wr, 0.25 + 0.3 * fi)
            d = Vector((sx * (0.10 + 0.10 * fi), 0.74, -0.65)).normalized()
            length = 0.42 + 0.05 * fi
            pts = [s0, s0 + d * (length * 0.4), s0 + d * (length * 0.75), s0 + d * length]
            lf = blade(pts, 0.095 + 0.012 * fi, 0.024, up_hint=(sx * 0.55, -0.25, 0.80),
                       profile=(0.4, 0.85, 1.0, 0.95, 0.78, 0.54, 0.3, 0.08), samples=9, sides=8)
            b.add_part(f"Wing.{side}.Secondary{fi}", lf, "玉青 · Jade",
                       weights={f"Lower.Wing.{side}": 1.0}, group="Limbs", subsurf=1)
        # pearl coverts along the upper arm
        for fi in range(3):
            s0 = sh.lerp(el, 0.2 + 0.3 * fi)
            d = Vector((sx * 0.10, 0.70, -0.70)).normalized()
            pts = [s0, s0 + d * 0.09, s0 + d * 0.18, s0 + d * 0.25]
            lf = blade(pts, 0.068, 0.020, up_hint=(sx * 0.55, -0.25, 0.80),
                       profile=(0.45, 0.88, 1.0, 0.9, 0.68, 0.42, 0.2, 0.05), samples=8, sides=8)
            b.add_part(f"Wing.{side}.Covert{fi}", lf, "珍珠 · Pearl",
                       weights={f"Upper.Wing.{side}": 1.0}, group="Limbs", subsurf=1)
        # gold feather-tip gem
        b.add_gem(f"Wing.{side}.TipGem", tip + Vector((sx * 0.01, 0.03, 0.02)), 0.026,
                  direction=(sx * 0.3, 0.5, 0.8), material="翡翠 · Emerald", sides=8,
                  weights={f"Hand.Wing.{side}": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ tail fan
    centers = cr_points([(0, 0.36, 0.50), (0, 0.50, 0.49), (0, 0.64, 0.46), (0, 0.82, 0.41)], 3)
    n = len(centers)
    r = cr_scalar([0.105, 0.09, 0.07, 0.045, 0.025], n)
    b.add_part("Tail.Stem", tube(centers, r, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Tail.01", "Tail.02"], blend=0.4), group="Body", subsurf=2)
    ring = torus((0, 0.47, 0.495), 0.088, 0.012, axis=(0, 0.96, 0.28), major_seg=20, minor_seg=6)
    b.add_part("Tail.Ring", ring, "太阳金 · Gold", weights={"Tail.01": 1.0}, group="Accents", subsurf=1)
    base = Vector((0, 0.72, 0.45))
    for ti, (ang, length, wd, mk) in enumerate(((0.0, 0.62, 0.075, "玉青 · Jade"),
                                                (22.0, 0.54, 0.062, "翠青 · JadeLight"),
                                                (-22.0, 0.54, 0.062, "翠青 · JadeLight"),
                                                (44.0, 0.42, 0.050, "玉青 · Jade"),
                                                (-44.0, 0.42, 0.050, "玉青 · Jade"))):
        a = math.radians(ang)
        d = Vector((math.sin(a), math.cos(a), -0.02)).normalized()
        pts = [base, base + d * (length * 0.35), base + d * (length * 0.7) + Vector((0, 0, 0.01)),
               base + d * length + Vector((0, 0, 0.03))]
        lf = blade(pts, wd, 0.024, up_hint=(1, 0, 0),
                   profile=(0.5, 0.9, 1.0, 0.94, 0.78, 0.56, 0.34, 0.10), samples=10, sides=8)
        bn = {"Tail.02": 1.0} if abs(ang) < 30 else {"Tail.01": 1.0}
        b.add_part(f"Tail.Feather{ti}", lf, mk, weights=bn, group="Body", subsurf=1)
    b.add_gem("Tail.Gem", (0, 0.73, 0.475), 0.034, direction=(0, 0.35, 0.94), material="翡翠 · Emerald",
              sides=8, weights={"Tail.02": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ legs
    for side, sx, lg in (("L", 1.0, LEG_L), ("R", -1.0, LEG_R)):
        hip, knee, ankle, toe = (Vector(p) for p in lg)
        # feathered thigh
        centers = cr_points([hip + Vector((0, 0, 0.06)), hip, hip.lerp(knee, 0.55), knee, knee + Vector((0, 0.005, -0.025))], 2)
        n = len(centers)
        rx = cr_scalar([0.075, 0.10, 0.092, 0.072, 0.05, 0.042], n)
        ry = cr_scalar([0.085, 0.112, 0.10, 0.078, 0.052, 0.044], n)
        b.add_part(f"Leg.{side}.Thigh", tube(centers, rx, ry, sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
                   weights={f"Upper.Leg.{side}": 1.0}, group="Limbs", subsurf=2)
        # gold tarsus
        centers = cr_points([knee, knee.lerp(ankle, 0.5), ankle, ankle + Vector((0, -0.015, -0.03))], 3)
        n = len(centers)
        r = cr_scalar([0.032, 0.028, 0.024, 0.022, 0.026], n)
        b.add_part(f"Leg.{side}.Tarsus", tube(centers, r, sides=8, up_hint=(1, 0, 0)), "太阳金 · Gold",
                   weights=W([f"Lower.Leg.{side}", f"Foot.Leg.{side}"], blend=0.35), group="Limbs", subsurf=2)
        # jade knee cuff
        cuff = torus(knee + Vector((0, -0.005, 0.005)), 0.056, 0.012, axis=(0, 0.25, 0.97), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.{side}.Cuff", cuff, "玉青 · Jade", weights={f"Lower.Leg.{side}": 1.0}, group="Accents", subsurf=1)
        # foot: three forward talons + rear talon
        foot_base = ankle + Vector((0, -0.015, -0.035))
        for ti, (ang, length) in enumerate(((-26.0, 0.19), (0.0, 0.23), (26.0, 0.19), (180.0, 0.11))):
            a = math.radians(ang * sx)
            d = (Matrix.Rotation(a, 3, 'Z') @ Vector((0.0, -1.0, -0.10))).normalized()
            pts = [foot_base + d * 0.015 + Vector((0, 0, 0.03)),
                   foot_base + d * (length * 0.45) + Vector((0, 0, 0.005)),
                   foot_base + d * (length * 0.8) + Vector((0, 0, -0.018)),
                   foot_base + d * length + Vector((0, 0, -0.036))]
            talon = tube(pts, [0.026, 0.020, 0.013, 0.003], sides=8, up_hint=(1, 0, 0))
            b.add_part(f"Foot.{side}.Talon{ti}", talon, "太阳金 · Gold",
                       weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        b.add_part(f"Foot.{side}.Pad", quad_sphere(foot_base + Vector((0, -0.01, 0.035)), (0.06, 0.075, 0.048), n=3),
                   "太阳金 · Gold", weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
