# -*- coding: utf-8 -*-
"""09 · 虫形 / 节肢 — 「翠甲螳 / EMERALD MANTIS」

Mantis / jewel-beetle hybrid template: pearl thorax and head, faceted emerald
compound eyes, jade elytra (wing covers) with gold veins, segmented abdomen,
four walking legs + two raptorial forelegs — all six with IK controls.
Antennae, mandibles, abdomen and elytra FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "09",
    "cn": "虫形",
    "en": "ARTHROPOD / INSECT",
    "slug": "arthropod",
    "creature_cn": "翠甲螳",
    "creature_en": "EMERALD MANTIS",
    "blurb": "虫形/节肢基础模板 · 6 足 IK（4 步足 + 2 捕捉足），触角/螯牙/腹节/鞘翅 FK",
}

# limb chains: (coxa, knee, ankle, toe)
MID_L = ((0.13, -0.03, 0.63), (0.38, -0.04, 0.78), (0.50, 0.02, 0.22), (0.54, 0.04, 0.0))
HIND_L = ((0.12, 0.16, 0.57), (0.34, 0.27, 0.78), (0.47, 0.42, 0.22), (0.52, 0.50, 0.0))
FORE_L = ((0.12, -0.12, 0.72), (0.25, -0.24, 0.88), (0.17, -0.44, 0.79), (0.11, -0.56, 0.60))


def _mirror(pts):
    return tuple((-x, y, z) for (x, y, z) in pts)


PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Thorax": {"rot": (0.0, -1.5, -3.0)},
        "Head": {"rot": (5.0, -7.0, -15.0)},
        "Abdomen.01": {"rot": (-3.0, 0.0, 5.0)},
        "Abdomen.02": {"rot": (-3.0, 0.0, 6.0)},
        "Abdomen.03": {"rot": (-2.0, 0.0, 6.0)},
        "IK.Fore.L": {"loc": (0.0, -0.04, 0.07), "rot": (-10.0, 0.0, 0.0)},
        "IK.Fore.R": {"loc": (0.0, 0.02, 0.0)},
        "Elytra.L": {"rot": (0.0, 4.0, 4.0)},
        "Elytra.R": {"rot": (0.0, -4.0, -4.0)},
        "Antenna.L": {"rot": (-4.0, 4.0, 0.0)},
        "Antenna.R": {"rot": (-4.0, -3.0, 0.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Thorax": {"rot": (-3.0, 2.0, 6.0)},
        "Head": {"rot": (-3.0, -4.0, 11.0)},
        "Abdomen.01": {"rot": (-8.0, 0.0, 12.0)},
        "Abdomen.02": {"rot": (-6.0, 0.0, 12.0)},
        "Abdomen.03": {"rot": (2.0, 0.0, 10.0)},
        "IK.Fore.L": {"loc": (0.04, -0.10, 0.20), "rot": (-22.0, 0.0, 0.0)},
        "IK.Fore.R": {"loc": (-0.02, -0.12, 0.08), "rot": (8.0, 0.0, 0.0)},
        "IK.Mid.R": {"loc": (-0.02, -0.07, 0.09), "rot": (-12.0, 0.0, 0.0)},
        "IK.Hind.L": {"loc": (0.03, 0.03, 0.0)},
        "Elytra.L": {"rot": (8.0, 18.0, 16.0)},
        "Elytra.R": {"rot": (8.0, -18.0, -16.0)},
        "Antenna.L": {"rot": (-10.0, 8.0, 0.0)},
        "Antenna.R": {"rot": (-8.0, -6.0, 0.0)},
    },
}


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.08
    b.cam_fill = 0.88
    b.cam_target = (0.0, 0.10, 0.60)
    b.cam_el = 6.5
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Thorax", (0, 0.10, 0.66), (0, -0.08, 0.70), "Root", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.20, 0.80), (0, -0.38, 0.845), "Thorax", True, "2 · 头部")
    b.bone("Abdomen.01", (0, 0.15, 0.64), (0, 0.34, 0.55), "Thorax", True, "4 · 尾 / 翼 / 饰")
    b.bone("Abdomen.02", (0, 0.34, 0.55), (0, 0.54, 0.45), "Abdomen.01", True, "4 · 尾 / 翼 / 饰")
    b.bone("Abdomen.03", (0, 0.54, 0.45), (0, 0.80, 0.35), "Abdomen.02", True, "4 · 尾 / 翼 / 饰")
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.bone(f"Antenna.{side}", (sx * 0.045, -0.28, 0.90), (sx * 0.17, -0.46, 1.16), "Head", True, "4 · 尾 / 翼 / 饰")
        b.bone(f"Elytra.{side}", (sx * 0.06, 0.08, 0.75), (sx * 0.36, 0.56, 1.04), "Thorax", True, "4 · 尾 / 翼 / 饰")
        # raptorial forelegs
        a0, a1, a2, a3 = (Vector(p) for p in (FORE_L if sx > 0 else _mirror(FORE_L)))
        b.bone(f"Upper.Fore.{side}", a0, a1, "Thorax", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Fore.{side}", a1, a2, f"Upper.Fore.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Claw.Fore.{side}", a2, a3, f"Lower.Fore.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Fore", side, f"Upper.Fore.{side}", f"Lower.Fore.{side}", f"Claw.Fore.{side}",
                  joint_pos=tuple(a2), ctrl_pos=tuple(a2 + Vector((sx * 0.02, -0.08, 0.01))),
                  pole_pos=(sx * 0.46, -0.24, 1.04), chain_count=2, copy_rot=False,
                  ctrl_size=0.13, pole_size=0.08)
        for limb, pts in (("Mid", MID_L if sx > 0 else _mirror(MID_L)),
                          ("Hind", HIND_L if sx > 0 else _mirror(HIND_L))):
            p0, p1, p2, p3 = (Vector(p) for p in pts)
            b.bone(f"Upper.{limb}.{side}", p0, p1, "Thorax", True, "3 · 四肢与附肢")
            b.bone(f"Lower.{limb}.{side}", p1, p2, f"Upper.{limb}.{side}", True, "3 · 四肢与附肢")
            b.bone(f"Foot.{limb}.{side}", p2, p3, f"Lower.{limb}.{side}", True, "3 · 四肢与附肢")
            b.ik_limb(limb, side, f"Upper.{limb}.{side}", f"Lower.{limb}.{side}", f"Foot.{limb}.{side}",
                      pole_pos=(sx * (0.44 if limb == "Mid" else 0.40), (-0.05 if limb == "Mid" else 0.30), 1.02),
                      ctrl_pos=(p3.x, p3.y + (0.01 if limb == "Mid" else 0.02), 0.02), ctrl_size=0.15)
    b.finish_rig()

    # ------------------------------------------------------------------ thorax
    centers = cr_points([(0, -0.18, 0.67), (0, -0.06, 0.705), (0, 0.08, 0.69), (0, 0.20, 0.65)], 3)
    n = len(centers)
    rx = cr_scalar([0.10, 0.175, 0.195, 0.16, 0.09], n)
    ry = cr_scalar([0.105, 0.17, 0.185, 0.155, 0.09], n)
    b.add_part("Body.Thorax", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Thorax": 1.0}, group="Body", subsurf=2)
    # jade pronotum shield on the back of the thorax
    shield = blade([(0, -0.17, 0.775), (0, -0.05, 0.86), (0, 0.10, 0.85), (0, 0.23, 0.77)], 0.135, 0.035,
                   up_hint=(1, 0, 0.05), profile=(0.5, 0.86, 1.0, 0.96, 0.82, 0.58, 0.32, 0.08), samples=10, sides=10)
    b.add_part("Body.Pronotum", shield, "玉青 · Jade", weights={"Thorax": 1.0}, group="Body", subsurf=1)
    b.add_gem("Body.PronotumGem", (0, -0.12, 0.855), 0.042, direction=(0, -0.35, 0.94), material="翡翠 · Emerald",
              sides=8, weights={"Thorax": 1.0}, group="Accents", bezel_minor=0.11)
    b.add_gem("Body.ThoraxGem", (0, -0.225, 0.69), 0.036, direction=(0, -0.95, 0.3), material="翡翠 · Emerald",
              sides=8, weights={"Thorax": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ head
    centers = cr_points([(0, -0.17, 0.74), (0, -0.25, 0.82), (0, -0.33, 0.85), (0, -0.41, 0.835)], 3)
    n = len(centers)
    rx = cr_scalar([0.082, 0.15, 0.155, 0.115, 0.056], n)
    ry = cr_scalar([0.088, 0.145, 0.15, 0.108, 0.054], n)
    b.add_part("Head.Skull", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    # faceted emerald compound eyes in onyx sockets
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.72, -0.58, 0.38)).normalized()
        c0 = Vector((sx * 0.142, -0.305, 0.862))
        b.add_part(f"Eye.{side}.Socket", quad_sphere(tuple(c0 - out * 0.034), (0.086, 0.104, 0.064), n=3,
                                                    rot=Matrix.Rotation(sx * math.radians(24), 3, 'Z')),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Face", subsurf=1)
        b.add_gem(f"Eye.{side}", tuple(c0 + out * 0.020), 0.080, direction=out, material="翡翠 · Emerald", sides=6,
                  table=0.56, crown=0.40, pavilion=0.30, up_hint=(0, 0, 1),
                  weights={"Head": 1.0}, group="Face", bezel=False)
        b.add_gem(f"Eye.{side}.Bezel", tuple(c0 + out * 0.020), 0.080, direction=out, material="翡翠 · Emerald",
                  sides=6, table=0.56, crown=0.40, pavilion=0.30, up_hint=(0, 0, 1),
                  weights={"Head": 1.0}, group="Face", bezel=True, bezel_minor=0.055) if False else None
        b.add_part(f"Eye.{side}.Glint", quad_sphere(tuple(c0 + out * 0.068 + Vector((-sx * 0.018, -0.012, 0.026))),
                                                    (0.016, 0.016, 0.011), n=2),
                   "高光 · Glint", weights={"Head": 1.0}, group="Face", subsurf=1)
        # gold mandibles + jade cheek plate
        mand = tube([(sx * 0.055, -0.415, 0.80), (sx * 0.075, -0.47, 0.79), (sx * 0.05, -0.515, 0.775),
                     (sx * 0.012, -0.53, 0.765)], [0.026, 0.022, 0.015, 0.004], sides=8)
        b.add_part(f"Head.Mandible.{side}", mand, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        cheek = blade([(sx * 0.10, -0.34, 0.80), (sx * 0.165, -0.28, 0.785), (sx * 0.225, -0.20, 0.765),
                       (sx * 0.26, -0.11, 0.75)], 0.050, 0.022, up_hint=(0.0, 0.25, 0.97),
                      profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Head.Cheek.{side}", cheek, "玉青 · Jade", weights={"Head": 1.0}, group="Head", subsurf=1)
        # antenna: pearl stalk with gold rings and jade leaf tip
        ap = cr_points([(sx * 0.045, -0.28, 0.90), (sx * 0.09, -0.35, 1.01), (sx * 0.145, -0.42, 1.11),
                        (sx * 0.19, -0.47, 1.19)], 3)
        b.add_part(f"Antenna.{side}.Stalk", tube(ap, cr_scalar([0.020, 0.016, 0.012, 0.008, 0.004], len(ap)),
                                                  sides=8), "太阳金 · Gold", weights={f"Antenna.{side}": 1.0},
                   group="Head", subsurf=1)
        leaf = blade([(sx * 0.17, -0.455, 1.16), (sx * 0.21, -0.50, 1.23), (sx * 0.235, -0.53, 1.31)],
                     0.032, 0.014, up_hint=(sx * 0.3, 0.6, 0.3),
                     profile=(0.55, 0.95, 1.0, 0.84, 0.58, 0.34, 0.14, 0.04), samples=8, sides=8)
        b.add_part(f"Antenna.{side}.Leaf", leaf, "翠青 · JadeLight", weights={f"Antenna.{side}": 1.0},
                   group="Head", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.31, 0.935), 0.038, direction=(0, -0.30, 0.95), material="翡翠 · Emerald",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.11)
    for i, (pts, wd, mk, uh) in enumerate((
        ([(0, -0.28, 0.925), (0, -0.22, 1.00), (0, -0.13, 1.045), (0, -0.03, 1.06)], 0.060, "玉青 · Jade", (1, 0, 0)),
        ([(0.05, -0.285, 0.91), (0.085, -0.22, 0.97), (0.12, -0.14, 1.005), (0.15, -0.05, 1.005)], 0.044, "翠青 · JadeLight", (0.3, 0.3, 0.9)),
        ([(-0.05, -0.285, 0.91), (-0.085, -0.22, 0.97), (-0.12, -0.14, 1.005), (-0.15, -0.05, 1.005)], 0.044, "翠青 · JadeLight", (-0.3, 0.3, 0.9)),
    )):
        lf = blade(pts, wd, 0.026, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Head.Crest{i}", lf, mk, weights={"Head": 1.0}, group="Head", subsurf=1)

    # ------------------------------------------------------------------ abdomen
    centers = cr_points([(0, 0.16, 0.645), (0, 0.31, 0.565), (0, 0.46, 0.49), (0, 0.62, 0.42),
                         (0, 0.77, 0.365), (0, 0.86, 0.34)], 3)
    n = len(centers)
    rx = cr_scalar([0.12, 0.14, 0.135, 0.115, 0.09, 0.062, 0.036], n)
    ry = cr_scalar([0.13, 0.145, 0.135, 0.115, 0.09, 0.062, 0.036], n)
    ab_bones = ["Abdomen.01", "Abdomen.02", "Abdomen.03"]
    b.add_part("Body.Abdomen", tube(centers, rx, ry, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(ab_bones, blend=0.36), group="Body", subsurf=2)
    for i, (p, r, ax) in enumerate((((0, 0.29, 0.585), 0.146, (0, 0.8, 0.6)), ((0, 0.45, 0.50), 0.142, (0, 0.85, 0.52)),
                                    ((0, 0.61, 0.43), 0.118, (0, 0.9, 0.44)), ((0, 0.75, 0.38), 0.085, (0, 0.95, 0.3)))):
        ring = torus(p, r, 0.013, axis=ax, major_seg=22, minor_seg=6)
        b.add_part(f"Abdomen.Ring{i}", ring, "太阳金 · Gold", weights=W(ab_bones, blend=0.3), group="Accents", subsurf=1)
    for i, (pts, wd, mk, bn) in enumerate((
        ([(0, 0.18, 0.76), (0, 0.27, 0.74), (0, 0.36, 0.68), (0, 0.44, 0.60)], 0.062, "玉青 · Jade", "Abdomen.01"),
        ([(0, 0.40, 0.58), (0, 0.48, 0.56), (0, 0.56, 0.52), (0, 0.63, 0.46)], 0.056, "翠青 · JadeLight", "Abdomen.02"),
        ([(0, 0.62, 0.45), (0, 0.69, 0.45), (0, 0.76, 0.43), (0, 0.82, 0.39)], 0.046, "玉青 · Jade", "Abdomen.03"),
    )):
        lf = blade(pts, wd, 0.024, up_hint=(1, 0, 0),
                   profile=(0.42, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Abdomen.Plate{i}", lf, mk, weights={bn: 1.0}, group="Body", subsurf=1)
        b.add_gem(f"Abdomen.Gem{i}", (pts[0][0], pts[0][1], pts[0][2] + 0.03), 0.028, direction=(0, -0.35, 0.94),
                  material="翡翠 · Emerald", sides=8, weights={bn: 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ elytra
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bn = {f"Elytra.{side}": 1.0}
        ctrl = [(sx * 0.055, 0.06, 0.755), (sx * 0.13, 0.20, 0.88), (sx * 0.24, 0.37, 0.985),
                (sx * 0.36, 0.54, 1.04), (sx * 0.43, 0.66, 1.02)]
        wing = blade(ctrl, 0.125, 0.030, up_hint=(sx * 0.35, 0.2, 0.92),
                     profile=(0.42, 0.82, 1.0, 1.0, 0.92, 0.74, 0.52, 0.32, 0.14, 0.04), samples=13, sides=10)
        b.add_part(f"Wing.Elytra.{side}", wing, "玉青 · Jade", weights=bn, group="Limbs", subsurf=1)
        inner_ctrl = [(sx * 0.06, 0.09, 0.74), (sx * 0.15, 0.23, 0.84), (sx * 0.27, 0.40, 0.92),
                      (sx * 0.40, 0.57, 0.94), (sx * 0.47, 0.69, 0.91)]
        inner = blade(inner_ctrl, 0.092, 0.018, up_hint=(sx * 0.35, 0.2, 0.92),
                      profile=(0.42, 0.82, 1.0, 1.0, 0.9, 0.7, 0.48, 0.28, 0.12, 0.04), samples=12, sides=10)
        b.add_part(f"Wing.Membrane.{side}", inner, "翠青 · JadeLight", weights=bn, group="Limbs", subsurf=1)
        for ri, off in enumerate((0.0, 0.045, 0.09)):
            rp = cr_points([Vector((sx * (0.06 + off * 0.6), 0.07 + off, 0.78 + off * 0.4)),
                            Vector((sx * (0.14 + off), 0.21, 0.90 + off * 0.3)),
                            Vector((sx * (0.25 + off), 0.38, 1.0 + off * 0.2)),
                            Vector((sx * (0.37 + off * 0.8), 0.55, 1.06 - off * 0.1))], 3)
            rib = tube(rp, cr_scalar([0.014, 0.012, 0.008, 0.004], len(rp)), sides=6)
            b.add_part(f"Wing.Elytra.{side}.Vein{ri}", rib, "太阳金 · Gold", weights=bn, group="Limbs", subsurf=1)
        ring = torus((sx * 0.06, 0.075, 0.765), 0.060, 0.011, axis=(sx * 0.4, 0.6, 0.5), major_seg=18, minor_seg=6)
        b.add_part(f"Wing.Elytra.{side}.Ring", ring, "太阳金 · Gold", weights=bn, group="Accents", subsurf=1)
        b.add_gem(f"Wing.Elytra.{side}.Gem", (sx * 0.075, 0.13, 0.845), 0.032, direction=(sx * 0.42, 0.5, 0.76),
                  material="翡翠 · Emerald", sides=8, weights=bn, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ walking legs (Mid, Hind)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        for limb, pts in (("Mid", MID_L if sx > 0 else _mirror(MID_L)),
                          ("Hind", HIND_L if sx > 0 else _mirror(HIND_L))):
            p0, p1, p2, p3 = (Vector(p) for p in pts)
            wnames = [f"Upper.{limb}.{side}", f"Lower.{limb}.{side}", f"Foot.{limb}.{side}"]
            # femur (pearl, with jade leaf armor)
            fem = cr_points([p0 + Vector((-sx * 0.03, 0, 0.02)), p0, p0.lerp(p1, 0.5) + Vector((0, 0, 0.025)), p1], 3)
            b.add_part(f"Leg.{limb}.{side}.Femur", tube(fem, cr_scalar([0.060, 0.070, 0.064, 0.050, 0.042, 0.036], len(fem)),
                                                        sides=10, up_hint=(0, 0, 1)), "珍珠 · Pearl",
                       weights={f"Upper.{limb}.{side}": 1.0}, group="Limbs", subsurf=2)
            # tibia (jade)
            tib = cr_points([p1, p1.lerp(p2, 0.45) + Vector((sx * 0.03, 0, 0.015)), p2 + Vector((0, 0, 0.01))], 3)
            b.add_part(f"Leg.{limb}.{side}.Tibia", tube(tib, cr_scalar([0.044, 0.038, 0.030, 0.024, 0.020, 0.022], len(tib)),
                                                        sides=10, up_hint=(0, 0, 1)), "玉青 · Jade",
                       weights={f"Lower.{limb}.{side}": 1.0}, group="Limbs", subsurf=2)
            # tarsus / claw (gold)
            tar = cr_points([p2, p2.lerp(p3, 0.55) + Vector((sx * 0.01, 0.01, 0.015)), p3], 3)
            b.add_part(f"Leg.{limb}.{side}.Tarsus", tube(tar, cr_scalar([0.026, 0.022, 0.016, 0.010, 0.004], len(tar)),
                                                         sides=8, up_hint=(0, 0, 1)), "太阳金 · Gold",
                       weights={f"Foot.{limb}.{side}": 1.0}, group="Limbs", subsurf=1)
            # joint rings + gem + thigh leaf
            for ji, (jp, jr) in enumerate(((p1, 0.058), (p2, 0.034))):
                ring = torus(jp, jr, 0.011, axis=(sx * 0.45, 0.15, 0.88), major_seg=16, minor_seg=6)
                wb = {f"Lower.{limb}.{side}" if ji == 0 else f"Foot.{limb}.{side}": 1.0}
                b.add_part(f"Leg.{limb}.{side}.Ring{ji}", ring, "太阳金 · Gold", weights=wb, group="Accents", subsurf=1)
            leaf = blade([p0.lerp(p1, 0.18) + Vector((0, 0, 0.05)), p0.lerp(p1, 0.5) + Vector((0, -0.01, 0.085)),
                          p1 + Vector((0, 0, 0.055))], 0.036, 0.016, up_hint=(0, 0.2, 0.98),
                         profile=(0.5, 0.9, 1.0, 0.84, 0.6, 0.34, 0.14, 0.04), samples=8, sides=8)
            b.add_part(f"Leg.{limb}.{side}.Plate", leaf, "翠青 · JadeLight", weights={f"Upper.{limb}.{side}": 1.0},
                       group="Limbs", subsurf=1)
            b.add_gem(f"Leg.{limb}.{side}.Gem", tuple(p0 + Vector((sx * 0.015, -0.01, 0.068))), 0.028,
                      direction=(sx * 0.4, -0.35, 0.85), material="翡翠 · Emerald", sides=8,
                      weights={f"Upper.{limb}.{side}": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ raptorial forelegs
    for side, sx in (("L", 1.0), ("R", -1.0)):
        p0, p1, p2, p3 = (Vector(p) for p in (FORE_L if sx > 0 else _mirror(FORE_L)))
        # coxa + femur (pearl thick arm)
        fem = cr_points([p0 + Vector((-sx * 0.03, 0.03, -0.01)), p0, p0.lerp(p1, 0.5) + Vector((0, 0, 0.03)), p1], 3)
        b.add_part(f"Arm.Fore.{side}.Femur", tube(fem, cr_scalar([0.068, 0.080, 0.072, 0.060, 0.052, 0.046], len(fem)),
                                                  sides=10, up_hint=(0, 0, 1)), "珍珠 · Pearl",
                   weights={f"Upper.Fore.{side}": 1.0}, group="Limbs", subsurf=2)
        # tibia (jade)
        tib = cr_points([p1, p1.lerp(p2, 0.5) + Vector((-sx * 0.03, -0.02, 0.035)), p2], 3)
        b.add_part(f"Arm.Fore.{side}.Tibia", tube(tib, cr_scalar([0.052, 0.048, 0.040, 0.032, 0.028], len(tib)),
                                                  sides=10, up_hint=(0, 0, 1)), "玉青 · Jade",
                   weights={f"Lower.Fore.{side}": 1.0}, group="Limbs", subsurf=2)
        # serrated jade blade on the tibia
        bl = blade([p1.lerp(p2, 0.15) + Vector((sx * 0.04, 0, 0.02)), p1.lerp(p2, 0.5) + Vector((sx * 0.06, 0.0, 0.055)),
                    p2 + Vector((sx * 0.025, -0.01, 0.02))], 0.040, 0.018, up_hint=(sx * 0.5, -0.1, 0.86),
                   profile=(0.48, 0.9, 1.0, 0.86, 0.66, 0.42, 0.2, 0.04), samples=8, sides=8)
        b.add_part(f"Arm.Fore.{side}.Blade", bl, "翠青 · JadeLight", weights={f"Lower.Fore.{side}": 1.0},
                   group="Limbs", subsurf=1)
        # sickle claw (gold)
        cl = cr_points([p2 + Vector((0, 0.02, 0.02)), p2 + Vector((-sx * 0.02, -0.06, -0.02)),
                        p2.lerp(p3, 0.55) + Vector((sx * 0.015, -0.05, 0.0)), p3], 3)
        b.add_part(f"Arm.Fore.{side}.Sickle", tube(cl, cr_scalar([0.036, 0.034, 0.026, 0.017, 0.003], len(cl)),
                                                   sides=8, up_hint=(0, 0, 1)), "太阳金 · Gold",
                   weights={f"Claw.Fore.{side}": 1.0}, group="Limbs", subsurf=1)
        for ji, (jp, jr, wb) in enumerate(((p1, 0.056, f"Upper.Fore.{side}"), (p2, 0.040, f"Lower.Fore.{side}"))):
            ring = torus(jp, jr, 0.011, axis=(sx * 0.4, 0.2, 0.9), major_seg=16, minor_seg=6)
            b.add_part(f"Arm.Fore.{side}.Ring{ji}", ring, "太阳金 · Gold", weights={wb: 1.0}, group="Accents", subsurf=1)
        b.add_gem(f"Arm.Fore.{side}.Gem", tuple(p0 + Vector((sx * 0.02, -0.02, 0.07))), 0.030,
                  direction=(sx * 0.4, -0.4, 0.82), material="翡翠 · Emerald", sides=8,
                  weights={f"Upper.Fore.{side}": 1.0}, group="Accents", bezel_minor=0.13)
