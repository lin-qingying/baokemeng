# -*- coding: utf-8 -*-
"""11 · 植物形 — 「翠苞灵 / EMERALD BLOOM」

Plant-spirit template: pearl bulb wrapped in jade calyx leaves, layered lotus
bloom (pearl outer petals, jade inner petals, emerald heart), two leaf arms and
two root legs (4 IK limbs), two curling vines (FK), emerald gems.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "11",
    "cn": "植物形",
    "en": "PLANT",
    "slug": "plant",
    "creature_cn": "翠苞灵",
    "creature_en": "EMERALD BLOOM",
    "blurb": "植物形基础模板 · 2 叶臂 + 2 根足 IK，花冠/花茎/藤蔓 FK，层叠花瓣",
}

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Stem": {"rot": (0.0, -1.5, 0.0)},
        "Flower": {"rot": (4.0, -5.0, -6.0)},
        "IK.Leaf.L": {"loc": (0.03, -0.03, 0.08)},
        "IK.Leaf.R": {"loc": (-0.02, 0.0, 0.03)},
        "IK.Leg.R": {"loc": (0.0, -0.04, 0.03), "rot": (-8.0, 0.0, 0.0)},
        "Vine.01.L": {"rot": (4.0, 8.0, -8.0)},
        "Vine.02.L": {"rot": (6.0, 10.0, -10.0)},
        "Vine.03.L": {"rot": (6.0, 12.0, -12.0)},
        "Vine.01.R": {"rot": (-2.0, -6.0, 6.0)},
        "Vine.02.R": {"rot": (4.0, -8.0, 8.0)},
        "Vine.03.R": {"rot": (6.0, -10.0, 10.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Stem": {"rot": (-3.0, 4.0, 6.0)},
        "Flower": {"rot": (-6.0, -8.0, -10.0)},
        "IK.Leaf.L": {"loc": (0.08, -0.06, 0.28), "rot": (-18.0, 0.0, 0.0)},
        "IK.Leaf.R": {"loc": (-0.04, 0.04, 0.12), "rot": (12.0, 0.0, 0.0)},
        "IK.Leg.R": {"loc": (-0.02, -0.10, 0.14), "rot": (-16.0, 0.0, 0.0)},
        "IK.Leg.L": {"loc": (0.02, 0.02, 0.0)},
        "Vine.01.L": {"rot": (-8.0, 16.0, 12.0)},
        "Vine.02.L": {"rot": (-6.0, 20.0, 14.0)},
        "Vine.03.L": {"rot": (8.0, 22.0, 16.0)},
        "Vine.01.R": {"rot": (-8.0, -14.0, -12.0)},
        "Vine.02.R": {"rot": (-4.0, -18.0, -12.0)},
        "Vine.03.R": {"rot": (10.0, -22.0, -14.0)},
    },
}

LEG_L = ((0.13, 0.0, 0.32), (0.28, -0.02, 0.25), (0.35, -0.03, 0.10), (0.42, -0.09, 0.02))
LEAF_L = ((0.15, 0.0, 0.56), (0.34, -0.03, 0.60), (0.52, -0.07, 0.84))
VINE_L = ((0.14, 0.10, 0.34), (0.30, 0.22, 0.30), (0.46, 0.28, 0.40), (0.56, 0.24, 0.58))


def _mirror(pts):
    return tuple((-x, y, z) for (x, y, z) in pts)


def build(b):
    W = b.weights_chain
    b.stage_radius = 0.96
    b.cam_fill = 0.90
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Stem", (0, 0, 0.30), (0, 0, 0.66), "Root", True, "1 · 躯干与颈")
    b.bone("Flower", (0, 0, 0.66), (0, 0, 0.95), "Stem", True, "2 · 头部")
    for side, sx, lg, lf, vn in (("L", 1.0, LEG_L, LEAF_L, VINE_L), ("R", -1.0, _mirror(LEG_L), _mirror(LEAF_L), _mirror(VINE_L))):
        hip, knee, ankle, toe = (Vector(p) for p in lg)
        b.bone(f"Upper.Leg.{side}", hip, knee, "Stem", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Leg.{side}", knee, ankle, f"Upper.Leg.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Leg.{side}", ankle, toe, f"Lower.Leg.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leg", side, f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}",
                  pole_pos=(sx * 0.38, -0.02, 0.42), ctrl_pos=(sx * 0.42, -0.08, 0.02), ctrl_size=0.16)
        sh, mid, tip = (Vector(p) for p in lf)
        b.bone(f"Upper.Leaf.{side}", sh, mid, "Stem", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Leaf.{side}", mid, tip, f"Upper.Leaf.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leaf", side, f"Upper.Leaf.{side}", f"Lower.Leaf.{side}", f"Lower.Leaf.{side}",
                  joint_pos=tuple(tip), ctrl_pos=tuple(tip + Vector((sx * 0.05, -0.02, 0.03))),
                  pole_pos=(sx * 0.36, -0.06, 0.98), chain_count=2, copy_rot=False,
                  ctrl_size=0.14, pole_size=0.08)
        for i in range(3):
            b.bone(f"Vine.{i + 1:02d}.{side}", vn[i], vn[i + 1], "Stem" if i == 0 else f"Vine.{i:02d}.{side}",
                   True, "4 · 尾 / 翼 / 饰")
    b.finish_rig()

    # ------------------------------------------------------------------ bulb
    bulb = quad_sphere((0, 0, 0.42), (0.30, 0.28, 0.32), n=4)
    b.add_part("Body.Bulb", bulb, "珍珠 · Pearl", weights={"Stem": 1.0}, group="Body", subsurf=1)
    # ivory inner belly patch
    b.add_part("Body.BulbCore", quad_sphere((0, -0.07, 0.41), (0.20, 0.22, 0.24), n=3), "暖白 · Ivory",
               weights={"Stem": 1.0}, group="Body", subsurf=1)
    # gold belt around the bulb
    belt = torus((0, 0, 0.375), 0.292, 0.014, axis=(0, 0.05, 0.998), major_seg=34, minor_seg=6, r_second=0.026)
    b.add_part("Body.Belt", belt, "太阳金 · Gold", weights={"Stem": 1.0}, group="Accents", subsurf=1)
    # jade calyx leaves wrapping the bulb
    for i in range(6):
        a = math.radians(i * 60.0 + 30.0)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        t = Vector((-math.sin(a), math.cos(a), 0.0))
        pts = [d * 0.10 + Vector((0, 0, 0.25)), d * 0.24 + Vector((0, 0, 0.255)), d * 0.36 + Vector((0, 0, 0.31)),
               d * 0.46 + Vector((0, 0, 0.41))]
        lf = blade(pts, 0.105, 0.032, up_hint=(t.x, t.y, 0.20),
                   profile=(0.48, 0.86, 1.0, 0.96, 0.82, 0.60, 0.34, 0.08), samples=10, sides=10)
        b.add_part(f"Calyx.{i}", lf, "玉青 · Jade" if i % 2 == 0 else "翠青 · JadeLight",
                   weights={"Stem": 1.0}, group="Body", subsurf=1)
        vein_pts = [p + Vector((0, 0, 0.024)) for p in pts[1:]]
        b.add_part(f"Calyx.{i}.Vein", tube(cr_points(vein_pts, 3), 0.008, sides=6), "太阳金 · Gold",
                   weights={"Stem": 1.0}, group="Accents", subsurf=1)
        b.add_gem(f"Calyx.{i}.Gem", tuple(d * 0.235 + Vector((0, 0, 0.30))), 0.028, direction=(d.x, d.y, 0.55),
                  material="翡翠 · Emerald", sides=8, weights={"Stem": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ flower bloom
    # short stem column bridging bulb top -> bloom, plus gold collar
    stem = tube(cr_points([(0, 0, 0.63), (0, 0, 0.71), (0, 0, 0.79)], 3),
                cr_scalar([0.15, 0.105, 0.095, 0.115], 7), cr_scalar([0.15, 0.105, 0.095, 0.115], 7),
                sides=14, up_hint=(1, 0, 0))
    b.add_part("Flower.Stem", stem, "珍珠 · Pearl", weights={"Stem": 0.5, "Flower": 0.5}, group="Head", subsurf=2)
    collar = torus((0, 0, 0.70), 0.118, 0.014, axis=(0, 0.04, 0.998), major_seg=24, minor_seg=6, r_second=0.026)
    b.add_part("Flower.Collar", collar, "太阳金 · Gold", weights={"Flower": 1.0}, group="Accents", subsurf=1)
    # outer pearl petals (8)
    for i in range(8):
        a = math.radians(i * 45.0 + 22.5)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        t = Vector((-math.sin(a), math.cos(a), 0.0))
        pts = [d * 0.03 + Vector((0, 0, 0.755)), d * 0.14 + Vector((0, 0, 0.80)), d * 0.27 + Vector((0, 0, 0.87)),
               d * 0.38 + Vector((0, 0, 0.895))]
        lf = blade(pts, 0.082, 0.030, up_hint=(t.x, t.y, 0.22),
                   profile=(0.42, 0.82, 1.0, 0.98, 0.86, 0.66, 0.42, 0.16, 0.05), samples=11, sides=10)
        b.add_part(f"Flower.PetalOuter.{i}", lf, "珍珠 · Pearl", weights={"Flower": 1.0}, group="Head", subsurf=1)
        b.add_part(f"Flower.PetalOuter.{i}.Rib", tube(cr_points([p + Vector((0, 0, 0.024)) for p in pts[1:]], 3),
                                                    0.007, sides=6), "太阳金 · Gold",
                   weights={"Flower": 1.0}, group="Accents", subsurf=1)
    # middle jade petals (7)
    for i in range(7):
        a = math.radians(i * 360.0 / 7.0 + 14.0)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        t = Vector((-math.sin(a), math.cos(a), 0.0))
        pts = [d * 0.03 + Vector((0, 0, 0.765)), d * 0.10 + Vector((0, 0, 0.85)), d * 0.19 + Vector((0, 0, 0.95)),
               d * 0.265 + Vector((0, 0, 1.015))]
        lf = blade(pts, 0.066, 0.026, up_hint=(t.x, t.y, 0.30),
                   profile=(0.42, 0.82, 1.0, 0.98, 0.84, 0.62, 0.38, 0.14, 0.05), samples=10, sides=10)
        b.add_part(f"Flower.PetalMid.{i}", lf, "翠青 · JadeLight" if i % 2 == 0 else "玉青 · Jade",
                   weights={"Flower": 1.0}, group="Head", subsurf=1)
    # inner upright emerald petals (5)
    for i in range(5):
        a = math.radians(i * 72.0 + 40.0)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        t = Vector((-math.sin(a), math.cos(a), 0.0))
        pts = [d * 0.02 + Vector((0, 0, 0.78)), d * 0.06 + Vector((0, 0, 0.90)), d * 0.11 + Vector((0, 0, 1.03)),
               d * 0.145 + Vector((0, 0, 1.14))]
        lf = blade(pts, 0.050, 0.022, up_hint=(t.x, t.y, 0.2),
                   profile=(0.48, 0.86, 1.0, 0.94, 0.78, 0.54, 0.3, 0.1, 0.04), samples=10, sides=10)
        b.add_part(f"Flower.PetalInner.{i}", lf, "玉青 · Jade" if i % 2 == 0 else "孔雀石 · Malachite",
                   weights={"Flower": 1.0}, group="Head", subsurf=1)
    b.add_part("Flower.Heart", quad_sphere((0, 0, 0.955), (0.085, 0.085, 0.075), n=3), "太阳金 · Gold",
               weights={"Flower": 1.0}, group="Head", subsurf=1)
    b.add_gem("Flower.HeartGem", (0, 0, 1.045), 0.070, direction=(0, -0.12, 0.99), material="翡翠 · Emerald",
              sides=8, table=0.58, crown=0.34, pavilion=0.30, weights={"Flower": 1.0}, group="Accents",
              bezel_minor=0.085)

    # ------------------------------------------------------------------ leaf arms
    for side, sx, lf in (("L", 1.0, LEAF_L), ("R", -1.0, _mirror(LEAF_L))):
        sh, mid, tip = (Vector(p) for p in lf)
        wfn = W([f"Upper.Leaf.{side}", f"Lower.Leaf.{side}"], blend=0.42)
        ctrl = [sh + Vector((-sx * 0.04, 0.0, -0.02)), sh + Vector((sx * 0.02, -0.01, 0.02)),
                mid + Vector((0, 0, 0.06)), mid.lerp(tip, 0.55) + Vector((sx * 0.02, 0.0, 0.06)), tip]
        arm = blade(ctrl, 0.125, 0.032, up_hint=(sx * 0.35, 0.20, 0.92),
                    profile=(0.36, 0.72, 0.96, 1.0, 0.96, 0.84, 0.64, 0.42, 0.22, 0.06), samples=12, sides=10)
        b.add_part(f"Arm.Leaf.{side}", arm, "玉青 · Jade", weights=wfn, group="Limbs", subsurf=1)
        vein_pts = [Vector(p) + Vector((0, 0.022, 0.02)) for p in ctrl[1:]]
        b.add_part(f"Arm.Leaf.{side}.Vein", tube(cr_points(vein_pts, 3), 0.010, sides=6), "太阳金 · Gold",
                   weights=wfn, group="Accents", subsurf=1)
        b.add_gem(f"Arm.Leaf.{side}.Gem", tuple(sh + Vector((sx * 0.015, -0.03, 0.045))), 0.032,
                  direction=(sx * 0.35, -0.5, 0.79), material="翡翠 · Emerald", sides=8,
                  weights={f"Upper.Leaf.{side}": 1.0}, group="Accents", bezel_minor=0.12)
        # small secondary leaf near elbow
        sub = blade([mid + Vector((0, 0, 0.04)), mid + Vector((sx * 0.10, 0.04, 0.09)),
                     mid + Vector((sx * 0.20, 0.08, 0.08))], 0.050, 0.020, up_hint=(sx * 0.3, 0.2, 0.93),
                    profile=(0.44, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=8, sides=8)
        b.add_part(f"Arm.Leaf.{side}.Sub", sub, "翠青 · JadeLight", weights={f"Lower.Leaf.{side}": 1.0},
                   group="Limbs", subsurf=1)

    # ------------------------------------------------------------------ root legs
    for side, sx, lg in (("L", 1.0, LEG_L), ("R", -1.0, _mirror(LEG_L))):
        hip, knee, ankle, toe = (Vector(p) for p in lg)
        wnames = [f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}"]
        centers = cr_points([hip + Vector((-sx * 0.05, 0, 0.02)), hip, knee + Vector((0, 0, 0.035)),
                             knee, knee.lerp(ankle, 0.5) + Vector((0, 0, 0.02)), ankle, toe + Vector((0, 0, 0.01))], 2)
        n = len(centers)
        b.add_part(f"Leg.{side}", tube(centers, cr_scalar([0.085, 0.092, 0.082, 0.070, 0.060, 0.052, 0.050, 0.060], n),
                                       cr_scalar([0.080, 0.088, 0.078, 0.064, 0.056, 0.048, 0.046, 0.058], n),
                                       sides=10, up_hint=(1, 0, 0)), "玉青 · Jade",
                   weights=W(wnames, blend=0.32), group="Limbs", subsurf=2)
        kr = torus(knee + Vector((0, 0, 0.01)), 0.064, 0.012, axis=(sx * 0.45, 0.0, 0.89), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.{side}.KneeRing", kr, "太阳金 · Gold", weights={f"Lower.Leg.{side}": 1.0},
                   group="Accents", subsurf=1)
        # root foot: three little pearl root toes + jade pad
        base = Vector((toe.x, toe.y, 0.035))
        b.add_part(f"Foot.{side}.Pad", quad_sphere(tuple(base + Vector((0, -0.02, 0.0))), (0.082, 0.105, 0.042), n=3),
                   "珍珠 · Pearl", weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        for ti, (tx, ang) in enumerate(((-0.045, -18.0), (0.0, 0.0), (0.045, 18.0))):
            a = math.radians(ang * sx)
            d = (Matrix.Rotation(a, 3, 'Z') @ Vector((0.0, -1.0, -0.06))).normalized()
            b0 = base + Vector((tx * sx, -0.075, 0.012))
            tp = [b0, b0 + d * 0.05 + Vector((0, 0, 0.005)), b0 + d * 0.095 + Vector((0, 0, -0.012))]
            b.add_part(f"Foot.{side}.Root{ti}", tube(tp, [0.030, 0.024, 0.008], sides=8), "暖白 · Ivory",
                       weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)

    # ------------------------------------------------------------------ vines
    for side, sx, vn in (("L", 1.0, VINE_L), ("R", -1.0, _mirror(VINE_L))):
        vnames = [f"Vine.{i + 1:02d}.{side}" for i in range(3)]
        centers = cr_points(list(vn), 3)
        n = len(centers)
        r = cr_scalar([0.040, 0.034, 0.028, 0.022, 0.018, 0.015], n)
        b.add_part(f"Vine.{side}", tube(centers, r, sides=8, up_hint=(0, 0, 1)), "翠叶 · Leaf",
                   weights=W(vnames, blend=0.36), group="Body", subsurf=2)
        ring = torus(Vector(vn[1]), 0.046, 0.010, axis=(vn[1][0] - vn[0][0], vn[1][1] - vn[0][1], vn[1][2] - vn[0][2]),
                     major_seg=16, minor_seg=6)
        b.add_part(f"Vine.{side}.Ring", ring, "太阳金 · Gold", weights={f"Vine.02.{side}": 1.0}, group="Accents", subsurf=1)
        tip = Vector(vn[3])
        leaf = blade([tip, tip + Vector((sx * 0.06, -0.04, 0.05)), tip + Vector((sx * 0.10, -0.08, 0.11))],
                     0.045, 0.018, up_hint=(sx * 0.3, 0.6, 0.4),
                     profile=(0.5, 0.9, 1.0, 0.86, 0.62, 0.36, 0.16, 0.04), samples=8, sides=8)
        b.add_part(f"Vine.{side}.Leaf", leaf, "嫩叶 · LeafLight", weights={f"Vine.03.{side}": 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Vine.{side}.Gem", tuple(tip + Vector((sx * 0.02, -0.01, 0.04))), 0.026, direction=(sx * 0.3, -0.4, 0.86),
                  material="翡翠 · Emerald", sides=8, weights={f"Vine.03.{side}": 1.0}, group="Accents", bezel_minor=0.13)
