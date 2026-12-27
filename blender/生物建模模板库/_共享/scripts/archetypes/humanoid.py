# -*- coding: utf-8 -*-
"""10 · 人形 — 「翡翠守卫 / EMERALD WARDEN」

Stylized humanoid guardian template: pearl body, jade cuirass / pauldrons /
greaves / leaf mantle, gold trim and belt, emerald core and eyes, articulated
hands with five two-joint fingers per hand.
Full humanoid deform skeleton; 2 arms + 2 legs IK with pole targets; IK/FK switch.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "10",
    "cn": "人形",
    "en": "HUMANOID",
    "slug": "humanoid",
    "creature_cn": "翡翠守卫",
    "creature_en": "EMERALD WARDEN",
    "blurb": "人形基础模板 · 双足双手 IK + 极向，脊柱/头/五指（每指 2 节）/披风 FK",
}

ARM_L = ((0.22, 0.0, 1.33), (0.34, -0.01, 1.10), (0.36, -0.08, 0.88))
LEG_L = ((0.105, 0.0, 0.93), (0.115, -0.02, 0.52), (0.115, 0.0, 0.11), (0.115, -0.17, 0.035))
FINGER_NAMES = ["Thumb", "Index", "Middle", "Ring", "Pinky"]

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Hips": {"rot": (0.0, 1.0, -4.0), "loc": (0.0, 0.0, -0.01)},
        "Spine": {"rot": (1.0, -1.0, 3.0)},
        "Chest": {"rot": (-1.0, 0.0, 3.0)},
        "Neck": {"rot": (0.0, 0.0, -3.0)},
        "Head": {"rot": (2.0, -3.0, -8.0)},
        "IK.Arm.R": {"loc": (0.03, -0.06, 0.06), "rot": (-8.0, 0.0, 0.0)},
        "IK.Arm.L": {"loc": (0.0, -0.02, 0.03)},
        "Cape.L": {"rot": (4.0, 3.0, 3.0)},
        "Cape.R": {"rot": (4.0, -3.0, -3.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Hips": {"rot": (-2.0, 2.0, 10.0), "loc": (0.0, 0.0, 0.02)},
        "Spine": {"rot": (2.0, -2.0, 6.0)},
        "Chest": {"rot": (-2.0, 0.0, 6.0)},
        "Neck": {"rot": (0.0, 0.0, -4.0)},
        "Head": {"rot": (-2.0, -3.0, -10.0)},
        "IK.Arm.L": {"loc": (0.06, -0.08, 0.46), "rot": (-24.0, 0.0, 0.0)},
        "IK.Arm.R": {"loc": (-0.10, 0.02, 0.10), "rot": (14.0, 0.0, 0.0)},
        "IK.Leg.R": {"loc": (-0.02, -0.08, 0.26), "rot": (-20.0, 0.0, 0.0)},
        "IK.Leg.L": {"loc": (0.0, 0.02, 0.0)},
        "Cape.L": {"rot": (-6.0, 10.0, 8.0)},
        "Cape.R": {"rot": (-4.0, 14.0, 10.0)},
    },
}


def _mirror(pts):
    return tuple((-x, y, z) for (x, y, z) in pts)


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.05
    b.cam_fill = 0.88
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Hips", (0, 0, 0.93), (0, 0, 1.04), "Root", True, "1 · 躯干与颈")
    b.bone("Spine", (0, 0, 1.04), (0, 0, 1.18), "Hips", True, "1 · 躯干与颈")
    b.bone("Chest", (0, 0, 1.18), (0, 0, 1.34), "Spine", True, "1 · 躯干与颈")
    b.bone("Neck", (0, 0, 1.34), (0, 0, 1.43), "Chest", True, "1 · 躯干与颈")
    b.bone("Head", (0, 0, 1.43), (0, 0, 1.62), "Neck", True, "2 · 头部")
    b.bone("Jaw", (0, -0.085, 1.47), (0, -0.125, 1.44), "Head", True, "2 · 头部")

    for side, sx, arm, leg in (("L", 1.0, ARM_L, LEG_L), ("R", -1.0, _mirror(ARM_L), _mirror(LEG_L))):
        b.bone(f"Shoulder.{side}", (sx * 0.04, 0.0, 1.33), (sx * 0.20, 0.0, 1.34), "Chest", True, "3 · 四肢与附肢")
        sh, el, wr = (Vector(p) for p in arm)
        b.bone(f"Upper.Arm.{side}", sh, el, f"Shoulder.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Arm.{side}", el, wr, f"Upper.Arm.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hand.{side}", wr, (sx * 0.36, -0.11, 0.77), f"Lower.Arm.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Arm", side, f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}",
                  pole_pos=tuple(el + Vector((sx * 0.10, 0.34, 0.04))),
                  ctrl_pos=tuple(wr + Vector((0.0, -0.07, -0.03))), chain_count=2, copy_rot=True,
                  ctrl_size=0.15, pole_size=0.09)
        # fingers (2 joints each)
        palm_c = Vector((sx * 0.36, -0.108, 0.782))
        specs = []
        for fi, (nm, off) in enumerate((("Index", -0.032), ("Middle", -0.011), ("Ring", 0.011), ("Pinky", 0.032))):
            st = Vector((palm_c.x + off, -0.112, 0.742 - 0.004 * abs(fi - 1.5)))
            md = st + Vector((off * 0.15, -0.012, -0.058))
            tp = md + Vector((off * 0.25, -0.028, -0.048))
            specs.append((nm, st, md, tp))
        th0 = Vector((palm_c.x - sx * 0.050, -0.105, 0.795))
        specs.insert(0, ("Thumb", th0, th0 + Vector((-sx * 0.026, -0.022, -0.044)),
                         th0 + Vector((-sx * 0.040, -0.052, -0.086))))
        for nm, a, m, tpt in specs:
            b.bone(f"{nm}.01.{side}", a, m, f"Hand.{side}", True, "3 · 四肢与附肢")
            b.bone(f"{nm}.02.{side}", m, tpt, f"{nm}.01.{side}", True, "3 · 四肢与附肢")
        # legs
        hip, knee, ankle, toe = (Vector(p) for p in leg)
        b.bone(f"Thigh.{side}", hip, knee, "Hips", True, "3 · 四肢与附肢")
        b.bone(f"Shin.{side}", knee, ankle, f"Thigh.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.{side}", ankle, toe, f"Shin.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leg", side, f"Thigh.{side}", f"Shin.{side}", f"Foot.{side}",
                  pole_pos=(sx * 0.115, -0.46, 0.52), ctrl_pos=(sx * 0.115, -0.08, 0.02),
                  chain_count=2, copy_rot=True, ctrl_size=0.17, pole_size=0.10)
        b.bone(f"Cape.{side}", (sx * 0.10, 0.10, 1.32), (sx * 0.27, 0.25, 0.68), "Chest", True, "4 · 尾 / 翼 / 饰")
    b.finish_rig()

    # ------------------------------------------------------------------ body core
    centers = cr_points([(0, 0.0, 0.92), (0, 0.0, 1.02), (0, 0.0, 1.13), (0, 0.0, 1.25), (0, -0.005, 1.35)], 3)
    n = len(centers)
    rx = cr_scalar([0.155, 0.165, 0.150, 0.168, 0.225, 0.235], n)
    ry = cr_scalar([0.115, 0.125, 0.112, 0.125, 0.145, 0.14], n)
    b.add_part("Body.Torso", tube(centers, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Hips", "Spine", "Chest", "Neck"], blend=0.42), group="Body", subsurf=2)
    # neck
    b.add_part("Body.Neck", tube(cr_points([(0, 0.0, 1.33), (0, 0.0, 1.38), (0, 0.0, 1.43), (0, 0.0, 1.47)], 3),
                                 cr_scalar([0.082, 0.068, 0.060, 0.064], 10),
                                 cr_scalar([0.078, 0.065, 0.058, 0.062], 10), sides=12, up_hint=(1, 0, 0)),
               "珍珠 · Pearl", weights=W(["Chest", "Neck", "Head"], blend=0.35), group="Body", subsurf=2)

    # jade cuirass (front + back) + gold vein + core gem
    front = blade([(0, -0.075, 1.355), (0, -0.135, 1.30), (0, -0.158, 1.20), (0, -0.140, 1.10), (0, -0.095, 1.04)],
                  0.175, 0.045, up_hint=(1, 0, 0),
                  profile=(0.50, 0.86, 1.0, 0.98, 0.84, 0.62, 0.38, 0.10), samples=11, sides=12)
    b.add_part("Armor.Cuirass", front, "玉青 · Jade", weights=W(["Spine", "Chest"], blend=0.4), group="Body", subsurf=1)
    fvein = tube(cr_points([(0, -0.15, 1.34), (0, -0.195, 1.27), (0, -0.215, 1.18), (0, -0.19, 1.08)], 3), 0.009, sides=6)
    b.add_part("Armor.CuirassVein", fvein, "太阳金 · Gold", weights=W(["Spine", "Chest"], blend=0.4), group="Accents", subsurf=1)
    back = blade([(0, 0.07, 1.355), (0, 0.12, 1.29), (0, 0.135, 1.19), (0, 0.11, 1.09)], 0.165, 0.042,
                 up_hint=(1, 0, 0), profile=(0.5, 0.86, 1.0, 0.96, 0.82, 0.58, 0.34, 0.10), samples=9, sides=10)
    b.add_part("Armor.CuirassBack", back, "玉青 · Jade", weights={"Chest": 1.0}, group="Body", subsurf=1)
    b.add_gem("Armor.CoreGem", (0, -0.205, 1.245), 0.056, direction=(0, -0.95, 0.30), material="翡翠 · Emerald",
              sides=8, weights={"Chest": 1.0}, group="Accents", bezel_minor=0.10)
    # gold collar + waist belt
    collar = torus((0, 0.0, 1.355), 0.155, 0.016, axis=(0, 0.06, 0.998), major_seg=28, minor_seg=6, r_second=0.030)
    b.add_part("Collar.Ring", collar, "太阳金 · Gold", weights={"Chest": 1.0}, group="Accents", subsurf=1)
    belt = torus((0, 0.0, 1.045), 0.172, 0.020, axis=(0, 0.0, 1.0), major_seg=30, minor_seg=6, r_second=0.032)
    b.add_part("Belt.Ring", belt, "太阳金 · Gold", weights={"Hips": 1.0, "Spine": 1.0}, group="Accents", subsurf=1)
    b.add_gem("Belt.Buckle", (0, -0.135, 1.045), 0.045, direction=(0, -0.97, 0.08), material="翡翠 · Emerald",
              sides=8, weights={"Hips": 1.0}, group="Accents", bezel_minor=0.11)

    # ------------------------------------------------------------------ head
    head_c = Vector((0, -0.012, 1.515))
    b.add_part("Head.Skull", quad_sphere(tuple(head_c), (0.108, 0.122, 0.138), n=4), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=1)
    # jaw / chin piece
    chin = quad_sphere((0, -0.088, 1.452), (0.072, 0.060, 0.050), n=3)
    b.add_part("Head.Jaw", chin, "珍珠 · Pearl", weights={"Jaw": 1.0}, group="Head", subsurf=1)
    b.add_part("Head.Nose", quad_sphere((0, -0.133, 1.500), (0.020, 0.024, 0.028), n=2), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=1)
    # lips line
    pts = cr_points([(-0.036, -0.118, 1.456), (-0.015, -0.130, 1.452), (0.0, -0.133, 1.451),
                     (0.015, -0.130, 1.452), (0.036, -0.118, 1.456)], 3)
    b.add_part("Head.Mouth", tube(pts, 0.0055, sides=6), "墨黑 · Onyx", weights={"Jaw": 1.0, "Head": 0.35},
               group="Face", subsurf=1)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.24, -0.95, 0.14)).normalized()
        c = Vector((sx * 0.052, -0.122, 1.528)) + out * 0.004
        b.add_eye(side, c, out, (0, 0, 1), 0.036, iris="瞳绿 · Iris Emerald", aspect=1.18,
                  iris_ratio=0.72, pupil_ratio=0.44, socket_scale=1.16, bone="Head", glint_scale=0.22,
                  tilt=sx * math.radians(-6.0))
        brow = blade([(sx * 0.020, -0.126, 1.575), (sx * 0.055, -0.118, 1.582), (sx * 0.088, -0.095, 1.578)],
                     0.013, 0.010, up_hint=(0.0, 0.3, 0.95),
                     profile=(0.5, 0.92, 1.0, 0.86, 0.6, 0.32, 0.1), samples=7, sides=8)
        b.add_part(f"Head.Brow.{side}", brow, "玉青 · Jade", weights={"Head": 1.0}, group="Face", subsurf=1)
        # gold ear fins
        ear = blade([(sx * 0.108, -0.005, 1.52), (sx * 0.155, 0.015, 1.55), (sx * 0.200, 0.055, 1.60)],
                    0.036, 0.018, up_hint=(sx * 0.15, 0.8, 0.45),
                    profile=(0.5, 0.92, 1.0, 0.86, 0.62, 0.36, 0.14, 0.04), samples=8, sides=8)
        b.add_part(f"Head.EarFin.{side}", ear, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
    # gold tiara + gem
    tiara = torus((0, -0.005, 1.57), 0.116, 0.012, axis=(0, 0.22, 0.975), major_seg=32, minor_seg=6, r_second=0.020)
    b.add_part("Head.Tiara", tiara, "太阳金 · Gold", weights={"Head": 1.0}, group="Accents", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.112, 1.63), 0.034, direction=(0, -0.38, 0.92), material="翡翠 · Emerald",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.12)
    for i, (pts, wd, mk, uh) in enumerate((
        ([(0, -0.045, 1.63), (0, 0.015, 1.72), (0, 0.095, 1.79), (0, 0.185, 1.81)], 0.068, "玉青 · Jade", (1, 0, 0)),
        ([(0.055, -0.045, 1.61), (0.105, 0.015, 1.68), (0.16, 0.095, 1.72), (0.22, 0.17, 1.71)], 0.050, "翠青 · JadeLight", (0.3, 0.3, 0.9)),
        ([(-0.055, -0.045, 1.61), (-0.105, 0.015, 1.68), (-0.16, 0.095, 1.72), (-0.22, 0.17, 1.71)], 0.050, "翠青 · JadeLight", (-0.3, 0.3, 0.9)),
    )):
        lf = blade(pts, wd, 0.030, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=10, sides=8)
        b.add_part(f"Head.Crest{i}", lf, mk, weights={"Head": 1.0}, group="Head", subsurf=1)

    # ------------------------------------------------------------------ mantle / cape
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bn = {f"Cape.{side}": 1.0}
        ctrl = [(sx * 0.10, 0.10, 1.32), (sx * 0.15, 0.17, 1.18), (sx * 0.21, 0.24, 1.00),
                (sx * 0.27, 0.28, 0.80), (sx * 0.31, 0.30, 0.62)]
        cp = blade(ctrl, 0.135, 0.030, up_hint=(sx * 0.35, 0.15, 0.92),
                   profile=(0.38, 0.72, 0.94, 1.0, 0.94, 0.78, 0.56, 0.34, 0.16, 0.05), samples=12, sides=10)
        b.add_part(f"Cape.{side}", cp, "玉青 · Jade", weights=bn, group="Body", subsurf=1)
        vein_pts = [Vector(p) + Vector((0, 0.022, 0)) for p in ctrl]
        b.add_part(f"Cape.{side}.Vein", tube(cr_points(vein_pts, 3), 0.010, sides=6), "太阳金 · Gold",
                   weights=bn, group="Accents", subsurf=1)
        b.add_gem(f"Cape.{side}.Gem", (sx * 0.115, 0.125, 1.30), 0.032, direction=(sx * 0.25, 0.55, 0.80),
                  material="翡翠 · Emerald", sides=8, weights=bn, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ tassets
    for side, sx in (("L", 1.0), ("R", -1.0)):
        ctrl = [(sx * 0.09, -0.11, 1.02), (sx * 0.13, -0.15, 0.94), (sx * 0.16, -0.16, 0.84),
                (sx * 0.175, -0.15, 0.74)]
        tp = blade(ctrl, 0.070, 0.028, up_hint=(sx * 0.55, -0.25, 0.80),
                   profile=(0.5, 0.88, 1.0, 0.94, 0.78, 0.54, 0.3, 0.08), samples=9, sides=8)
        b.add_part(f"Armor.Tasset.{side}", tp, "玉青 · Jade", weights={"Hips": 1.0}, group="Body", subsurf=1)

    # ------------------------------------------------------------------ arms + hands
    for side, sx, arm in (("L", 1.0, ARM_L), ("R", -1.0, _mirror(ARM_L))):
        sh, el, wr = (Vector(p) for p in arm)
        # shoulder pauldron (jade leaf + gold rim + gem), rigid to Shoulder bone
        pbn = {f"Shoulder.{side}": 1.0}
        pd = blade([(sx * 0.185, -0.02, 1.385), (sx * 0.285, -0.015, 1.39), (sx * 0.375, 0.015, 1.33),
                    (sx * 0.425, 0.055, 1.24)], 0.105, 0.045, up_hint=(sx * 0.15, 0.35, 0.92),
                   profile=(0.45, 0.88, 1.0, 0.98, 0.86, 0.66, 0.42, 0.20, 0.06), samples=11, sides=10)
        b.add_part(f"Armor.Pauldron.{side}", pd, "玉青 · Jade", weights=pbn, group="Limbs", subsurf=1)
        pring = torus((sx * 0.20, -0.015, 1.383), 0.095, 0.013, axis=(sx * 0.4, 0.1, 0.9), major_seg=20, minor_seg=6,
                      r_second=0.020)
        b.add_part(f"Armor.PauldronRing.{side}", pring, "太阳金 · Gold", weights=pbn, group="Accents", subsurf=1)
        b.add_gem(f"Armor.PauldronGem.{side}", (sx * 0.275, -0.06, 1.425), 0.030, direction=(sx * 0.3, -0.5, 0.81),
                  material="翡翠 · Emerald", sides=8, weights=pbn, group="Accents", bezel_minor=0.12)
        # arm tube
        centers = cr_points([sh + Vector((-sx * 0.03, 0.0, 0.01)), sh, sh.lerp(el, 0.55), el,
                             el.lerp(wr, 0.5), wr], 3)
        n = len(centers)
        b.add_part(f"Arm.{side}", tube(centers, cr_scalar([0.072, 0.078, 0.070, 0.058, 0.052, 0.047, 0.043, 0.040], n),
                                       cr_scalar([0.076, 0.082, 0.074, 0.060, 0.054, 0.048, 0.044, 0.042], n),
                                       sides=12, up_hint=(0, 0, 1)), "珍珠 · Pearl",
                   weights=W([f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # gold armband + jade bracer
        band = torus(sh.lerp(el, 0.42), 0.068, 0.012, axis=(el - sh).normalized(), major_seg=18, minor_seg=6)
        b.add_part(f"Arm.{side}.Band", band, "太阳金 · Gold", weights={f"Upper.Arm.{side}": 1.0}, group="Accents", subsurf=1)
        brc = blade([el.lerp(wr, 0.18) + Vector((0, -0.035, 0)), el.lerp(wr, 0.5) + Vector((0, -0.05, 0)),
                     el.lerp(wr, 0.86) + Vector((0, -0.04, 0))], 0.068, 0.030, up_hint=(1, 0, 0),
                   profile=(0.5, 0.86, 1.0, 0.96, 0.76, 0.5, 0.24, 0.06), samples=9, sides=10)
        b.add_part(f"Arm.{side}.Bracer", brc, "玉青 · Jade", weights={f"Lower.Arm.{side}": 1.0}, group="Limbs", subsurf=1)
        wcuff = torus(wr + Vector((0, -0.008, -0.02)), 0.046, 0.013, axis=(wr - el).normalized(), major_seg=18,
                      minor_seg=6, r_second=0.020)
        b.add_part(f"Arm.{side}.Cuff", wcuff, "太阳金 · Gold", weights={f"Hand.{side}": 1.0}, group="Accents", subsurf=1)
        # palm
        palm_c = Vector((sx * 0.36, -0.105, 0.79))
        b.add_part(f"Hand.{side}.Palm", quad_sphere(tuple(palm_c), (0.054, 0.040, 0.066), n=3), "珍珠 · Pearl",
                   weights={f"Hand.{side}": 1.0}, group="Limbs", subsurf=1)
        # fingers: two-joint tubes
        specs = []
        for fi, (nm, off) in enumerate((("Index", -0.032), ("Middle", -0.011), ("Ring", 0.011), ("Pinky", 0.032))):
            st = Vector((palm_c.x + off, -0.112, 0.742 - 0.004 * abs(fi - 1.5)))
            md = st + Vector((off * 0.15, -0.012, -0.058))
            tp = md + Vector((off * 0.25, -0.028, -0.048))
            specs.append((nm, st, md, tp, 0.0155 - 0.0015 * fi))
        th0 = Vector((palm_c.x - sx * 0.050, -0.105, 0.795))
        specs.insert(0, ("Thumb", th0, th0 + Vector((-sx * 0.026, -0.022, -0.044)),
                         th0 + Vector((-sx * 0.040, -0.052, -0.086)), 0.017))
        for nm, a, m, tpt, rad in specs:
            pts = cr_points([a, a.lerp(m, 0.55), m, m.lerp(tpt, 0.55), tpt], 2)
            wfn = W([f"{nm}.01.{side}", f"{nm}.02.{side}"], blend=0.30)
            ring = tube(pts, cr_scalar([rad * 0.95, rad, rad * 0.96, rad * 0.82, rad * 0.72], len(pts)),
                        sides=8, up_hint=(0, 0, 1))
            b.add_part(f"Hand.{side}.{nm}", ring, "珍珠 · Pearl", weights=wfn, group="Limbs", subsurf=1)
            # gold knuckle ring
            kr = torus(m, rad * 1.14, 0.0055, axis=(m - a).normalized(), major_seg=12, minor_seg=5)
            b.add_part(f"Hand.{side}.{nm}.Ring", kr, "太阳金 · Gold", weights={f"{nm}.02.{side}": 1.0},
                       group="Accents", subsurf=1)

    # ------------------------------------------------------------------ legs
    for side, sx, leg in (("L", 1.0, LEG_L), ("R", -1.0, _mirror(LEG_L))):
        hip, knee, ankle, toe = (Vector(p) for p in leg)
        centers = cr_points([hip + Vector((0, 0, 0.04)), hip, hip.lerp(knee, 0.45) + Vector((0, -0.02, 0)),
                             knee, knee.lerp(ankle, 0.45) + Vector((0, 0.015, 0)), ankle, ankle + Vector((0, -0.02, -0.03))], 2)
        n = len(centers)
        b.add_part(f"Leg.{side}", tube(centers, cr_scalar([0.10, 0.125, 0.118, 0.098, 0.078, 0.066, 0.060, 0.048, 0.044], n),
                                       cr_scalar([0.11, 0.135, 0.128, 0.106, 0.084, 0.070, 0.062, 0.050, 0.046], n),
                                       sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
                   weights=W([f"Thigh.{side}", f"Shin.{side}", f"Foot.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # jade thigh plate + gold knee ring + jade greave + gem
        thp = blade([(sx * 0.19, -0.02, 0.86), (sx * 0.215, -0.035, 0.78), (sx * 0.22, -0.045, 0.68),
                     (sx * 0.195, -0.04, 0.58)], 0.068, 0.032, up_hint=(sx * 0.5, 0.35, 0.8),
                    profile=(0.46, 0.88, 1.0, 0.94, 0.78, 0.54, 0.3, 0.07), samples=9, sides=8)
        b.add_part(f"Armor.Thigh.{side}", thp, "玉青 · Jade", weights={f"Thigh.{side}": 1.0}, group="Limbs", subsurf=1)
        b.add_gem(f"Armor.ThighGem.{side}", (sx * 0.205, -0.055, 0.855), 0.028, direction=(sx * 0.55, -0.45, 0.70),
                  material="翡翠 · Emerald", sides=8, weights={f"Thigh.{side}": 1.0}, group="Accents", bezel_minor=0.13)
        kneecap = quad_sphere((sx * 0.115, -0.095, 0.525), (0.062, 0.040, 0.070), n=3)
        b.add_part(f"Armor.Knee.{side}", kneecap, "太阳金 · Gold", weights={f"Shin.{side}": 1.0}, group="Limbs", subsurf=1)
        grv = blade([(sx * 0.115, -0.085, 0.50), (sx * 0.115, -0.092, 0.40), (sx * 0.115, -0.075, 0.27),
                     (sx * 0.115, -0.055, 0.135)], 0.078, 0.036, up_hint=(1, 0, 0),
                    profile=(0.5, 0.88, 1.0, 0.96, 0.82, 0.62, 0.38, 0.12), samples=10, sides=10)
        b.add_part(f"Armor.Greave.{side}", grv, "玉青 · Jade", weights={f"Shin.{side}": 1.0}, group="Limbs", subsurf=1)
        gv = tube(cr_points([(sx * 0.115, -0.12, 0.48), (sx * 0.115, -0.128, 0.38), (sx * 0.115, -0.11, 0.25),
                             (sx * 0.115, -0.09, 0.15)], 3), 0.0075, sides=6)
        b.add_part(f"Armor.GreaveVein.{side}", gv, "太阳金 · Gold", weights={f"Shin.{side}": 1.0}, group="Accents", subsurf=1)
        # boot (pearl) + gold toe cap & ankle cuff
        boot = quad_sphere((sx * 0.115, -0.06, 0.058), (0.080, 0.145, 0.062), n=3)
        b.add_part(f"Boot.{side}", boot, "珍珠 · Pearl", weights={f"Foot.{side}": 1.0}, group="Limbs", subsurf=1)
        toe_cap = quad_sphere((sx * 0.115, -0.166, 0.050), (0.070, 0.072, 0.050), n=3)
        b.add_part(f"Boot.{side}.Toe", toe_cap, "太阳金 · Gold", weights={f"Foot.{side}": 1.0}, group="Limbs", subsurf=1)
        bcuff = torus((sx * 0.115, 0.0, 0.118), 0.052, 0.012, axis=(0, 0.12, 0.99), major_seg=18, minor_seg=6)
        b.add_part(f"Boot.{side}.Cuff", bcuff, "太阳金 · Gold", weights={f"Foot.{side}": 1.0}, group="Accents", subsurf=1)
