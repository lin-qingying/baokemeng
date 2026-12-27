# -*- coding: utf-8 -*-
"""05 · 蛇形 — 「翠环蛇 / EMERALD COIL」

Serpentine template: one continuous pearl body rising in an S-curve from a
ground coil, jade cobra hood, gold body rings with emerald cabochons, gem eyes.
15-bone spine chain FK + head IK (5-bone chain) + tail IK (5-bone chain).
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar, gem

SPEC = {
    "number": "05",
    "cn": "蛇形",
    "en": "SERPENTINE",
    "slug": "serpent",
    "creature_cn": "翠环蛇",
    "creature_en": "EMERALD COIL",
    "blurb": "蛇形/无足基础模板 · 15 节脊柱链 FK + 头部 IK + 尾端 IK",
}

# centerline from neck top (P1) to tail tip (P15); P0 is the snout tip
P = [
    (0.00, -0.58, 1.165),   # P0 snout (Head tail)
    (0.00, -0.47, 1.095),   # P1 head base (Body.01 head)
    (0.00, -0.37, 0.975),
    (0.00, -0.42, 0.845),
    (0.00, -0.49, 0.715),
    (0.00, -0.44, 0.575),
    (0.00, -0.29, 0.435),
    (0.03, -0.05, 0.305),
    (0.27, 0.09, 0.185),
    (0.43, 0.31, 0.105),
    (0.30, 0.54, 0.075),
    (0.02, 0.585, 0.065),
    (-0.25, 0.47, 0.07),
    (-0.40, 0.23, 0.085),
    (-0.35, -0.03, 0.145),
    (-0.19, -0.16, 0.265),  # P15 tail tip
]

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.02": {"rot": (-2.0, 0.0, -4.0)},
        "Body.03": {"rot": (2.0, 0.0, 4.0)},
        "Body.04": {"rot": (2.0, 0.0, 3.0)},
        "Head": {"rot": (-2.0, -3.0, -10.0)},
        "Jaw": {"rot": (4.0, 0.0, 0.0)},
        "IK.Head": {"loc": (0.02, -0.02, 0.05), "rot": (-6.0, 0.0, 0.0)},
        "IK.Tail": {"loc": (-0.04, 0.02, 0.05)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.03": {"rot": (3.0, 0.0, 9.0)},
        "Body.04": {"rot": (4.0, 0.0, 8.0)},
        "Body.05": {"rot": (3.0, 0.0, 6.0)},
        "Head": {"rot": (-4.0, -5.0, 12.0)},
        "Jaw": {"rot": (18.0, 0.0, 0.0)},
        "IK.Head": {"loc": (0.06, -0.10, 0.30), "rot": (-12.0, 0.0, 8.0)},
        "IK.Tail": {"loc": (0.16, 0.05, 0.22), "rot": (-10.0, 0.0, 0.0)},
    },
}


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.10
    b.cam_fill = 0.88
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    body_bones = [f"Body.{i:02d}" for i in range(1, 15)]
    for i, bn in enumerate(body_bones, start=1):
        b.bone(bn, P[i], P[i + 1], "Root" if i == 1 else body_bones[i - 2], True, "1 · 躯干与颈")
    b.bone("Head", P[1], P[0], "Body.01", True, "2 · 头部")
    b.bone("Jaw", (0, -0.44, 1.07), (0, -0.60, 1.075), "Head", True, "2 · 头部")
    b.ik_limb("Head", "", "Head", "Head", "Head", pole_pos=None, joint_pos=P[0],
              ctrl_pos=(0.0, -0.68, 0.02), chain_count=5, copy_rot=False, ctrl_size=0.17,
              calibrate=False, ctrl_name="IK.Head", target_name="Target.Head", parent_ctrl=None)
    b.ik_limb("Tail", "", "Body.14", "Body.14", "Body.14", pole_pos=None, joint_pos=P[15],
              ctrl_pos=(-0.24, -0.16, 0.02), chain_count=5, copy_rot=False, ctrl_size=0.15,
              calibrate=False, ctrl_name="IK.Tail", target_name="Target.Tail", parent_ctrl=None)
    # rename auto-generated target names for clarity
    b.finish_rig()

    # ------------------------------------------------------------------ main body
    dense = cr_points(P[1:], 3)
    n = len(dense)
    r_ctrl = [0.105, 0.118, 0.126, 0.132, 0.138, 0.142, 0.146, 0.145, 0.140, 0.134,
              0.126, 0.116, 0.104, 0.090, 0.072, 0.052, 0.030]
    rr = cr_scalar(r_ctrl, n)
    b.add_part("Body.Tube", tube(dense, rr, rr, sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(body_bones, blend=0.36), group="Body", subsurf=2)

    def pos_tan(frac):
        x = frac * (n - 1)
        i = min(int(x), n - 2)
        t = x - i
        c = dense[i].lerp(dense[i + 1], t)
        tan = (dense[min(i + 2, n - 1)] - dense[max(i - 1, 0)]).normalized()
        return c, tan, rr[i] * (1 - t) + rr[i + 1] * t

    # gold rings + emerald cabochons along the body
    for i, frac in enumerate((0.07, 0.16, 0.26, 0.37, 0.48, 0.59, 0.70, 0.81, 0.91)):
        c, tan, rad = pos_tan(frac)
        ring = torus(c, rad * 1.06, 0.013, axis=tan, major_seg=24, minor_seg=6)
        b.add_part(f"Body.Ring{i}", ring, "太阳金 · Gold", weights=W(body_bones, blend=0.25),
                   group="Accents", subsurf=1)
        upv = (Vector((0, 0, 1)) - tan * tan.z)
        if upv.length < 0.05:
            upv = Vector((1, 0, 0)) - tan * tan.x
        upv.normalize()
        gc = c + upv * (rad * 1.10)
        b.add_gem(f"Body.Gem{i}", gc, 0.034 if frac < 0.6 else 0.028, direction=upv,
                  material="翡翠 · Emerald",
                  sides=8, weights=W(body_bones, blend=0.25), group="Accents", bezel_minor=0.13)
        # small jade scale leaf behind each gem
        if i < 6:
            tip = c + upv * (rad + 0.075) - tan * 0.10
            basep = c + upv * (rad + 0.004) - tan * 0.015
            mid = (basep + tip) * 0.5 + upv * 0.03
            side = Vector((1, 0, 0)) if abs(tan.x) < 0.8 else Vector((0, 1, 0))
            lf = blade([basep, mid, tip], 0.050, 0.020, up_hint=side,
                       profile=(0.5, 0.9, 1.0, 0.92, 0.7, 0.44, 0.22, 0.04), samples=8, sides=8)
            b.add_part(f"Body.Scale{i}", lf, "玉青 · Jade" if i % 2 == 0 else "翠青 · JadeLight",
                       weights=W(body_bones, blend=0.25), group="Body", subsurf=1)

    # ------------------------------------------------------------------ head
    centers = cr_points([(0, -0.44, 1.095), (0, -0.50, 1.135), (0, -0.57, 1.14), (0, -0.635, 1.125)], 3)
    hn = len(centers)
    b.add_part("Head.Skull", tube(centers, cr_scalar([0.108, 0.145, 0.12, 0.085, 0.045, 0.022], hn),
                                 cr_scalar([0.10, 0.135, 0.112, 0.078, 0.042, 0.022], hn),
                                 sides=12, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    centers = cr_points([(0, -0.44, 1.055), (0, -0.52, 1.065), (0, -0.60, 1.072), (0, -0.645, 1.078)], 3)
    hn = len(centers)
    b.add_part("Head.Jaw", tube(centers, cr_scalar([0.085, 0.082, 0.055, 0.028], hn),
                                cr_scalar([0.032, 0.03, 0.024, 0.015], hn),
                                sides=10, up_hint=(1, 0, 0)), "暖白 · Ivory",
               weights={"Jaw": 1.0}, group="Head", subsurf=2)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        b.add_part(f"Head.Nostril.{side}", quad_sphere((sx * 0.022, -0.628, 1.143), (0.011, 0.015, 0.008), n=2),
                   "墨黑 · Onyx", weights={"Head": 1.0}, group="Head", subsurf=1)
        pts = cr_points([(sx * 0.018, -0.635, 1.085), (sx * 0.065, -0.57, 1.07), (sx * 0.088, -0.50, 1.065)], 3)
        b.add_part(f"Head.MouthSeam.{side}", tube(pts, 0.006, sides=6), "墨黑 · Onyx",
                   weights={"Head": 1.0}, group="Head", subsurf=1)
        fang = tube([(sx * 0.045, -0.60, 1.075), (sx * 0.047, -0.606, 1.055), (sx * 0.048, -0.612, 1.036)],
                    [0.015, 0.011, 0.003], sides=6)
        b.add_part(f"Head.Fang.{side}", fang, "暖白 · Ivory", weights={"Head": 1.0}, group="Head", subsurf=1)
        out = Vector((sx * 0.62, -0.74, 0.25)).normalized()
        c = Vector((sx * 0.102, -0.508, 1.155)) + out * 0.004
        b.add_eye(side, c, out, (0, 0, 1), 0.056, iris="瞳绿 · Iris Emerald", aspect=1.04,
                  iris_ratio=0.72, pupil_ratio=0.44, slit=True, socket_scale=1.10, bone="Head", glint_scale=0.18)
        brow = blade([(sx * 0.05, -0.545, 1.19), (sx * 0.11, -0.50, 1.195), (sx * 0.165, -0.43, 1.195),
                      (sx * 0.205, -0.35, 1.19)], 0.028, 0.012, up_hint=(0.0, 0.3, 0.95),
                     profile=(0.46, 0.9, 1.0, 0.9, 0.66, 0.4, 0.18, 0.04), samples=8, sides=8)
        b.add_part(f"Head.Brow.{side}", brow, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        # gold crown horn
        horn = blade([(sx * 0.06, -0.50, 1.21), (sx * 0.10, -0.44, 1.27), (sx * 0.14, -0.37, 1.325)],
                     0.028, 0.022, up_hint=(0.0, 0.8, 0.3),
                     profile=(0.55, 0.95, 1.0, 0.82, 0.52, 0.26, 0.06), samples=8, sides=8)
        b.add_part(f"Head.Horn.{side}", horn, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.495, 1.238), 0.036, direction=(0, -0.35, 0.94),
              material="翡翠 · Emerald", sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ cobra hood
    hood_bn = {"Body.01": 1.0}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hood = blade([(sx * 0.055, -0.405, 1.13), (sx * 0.19, -0.39, 1.23), (sx * 0.34, -0.35, 1.31),
                      (sx * 0.46, -0.30, 1.36)], 0.155, 0.032, up_hint=(sx * 0.25, 0.20, 0.95),
                     profile=(0.42, 0.82, 1.0, 1.0, 0.90, 0.72, 0.50, 0.22, 0.06), samples=12, sides=10)
        b.add_part(f"Hood.{side}.Outer", hood, "玉青 · Jade", weights=hood_bn, group="Body", subsurf=1)
        inner = blade([(sx * 0.075, -0.42, 1.14), (sx * 0.19, -0.405, 1.23), (sx * 0.32, -0.365, 1.30),
                       (sx * 0.415, -0.32, 1.345)], 0.105, 0.018, up_hint=(sx * 0.25, 0.20, 0.95),
                      profile=(0.40, 0.80, 1.0, 1.0, 0.88, 0.68, 0.44, 0.18, 0.05), samples=11, sides=10)
        b.add_part(f"Hood.{side}.Inner", inner, "翠青 · JadeLight", weights=hood_bn, group="Body", subsurf=1)
        rib = tube(cr_points([(sx * 0.075, -0.432, 1.155), (sx * 0.21, -0.418, 1.25), (sx * 0.35, -0.378, 1.325),
                              (sx * 0.445, -0.332, 1.365)], 3), 0.011, sides=6)
        b.add_part(f"Hood.{side}.Rib", rib, "太阳金 · Gold", weights=hood_bn, group="Accents", subsurf=1)
        b.add_gem(f"Hood.{side}.Gem", (sx * 0.20, -0.445, 1.255), 0.034, direction=(sx * 0.25, -0.62, 0.74),
                  material="翡翠 · Emerald", sides=8, weights=hood_bn, group="Accents", bezel_minor=0.12)
    # hood lower lobes drooping down the neck
    for side, sx in (("L", 1.0), ("R", -1.0)):
        low = blade([(sx * 0.07, -0.40, 1.12), (sx * 0.19, -0.385, 1.07), (sx * 0.29, -0.34, 1.00),
                     (sx * 0.34, -0.29, 0.92)], 0.090, 0.028, up_hint=(sx * 0.25, 0.2, 0.95),
                    profile=(0.42, 0.84, 1.0, 0.94, 0.76, 0.52, 0.3, 0.08), samples=10, sides=8)
        b.add_part(f"Hood.{side}.Lower", low, "翠青 · JadeLight", weights={"Body.01": 0.55, "Body.02": 0.45},
                   group="Body", subsurf=1)

    # ------------------------------------------------------------------ tail fin
    tip = Vector(P[15])
    tan_t = (Vector(P[15]) - Vector(P[14])).normalized()
    for li, (pts, wd, mk, uh) in enumerate((
        ([tip, tip + Vector((0.01, -0.02, 0.11)), tip + Vector((0.02, -0.03, 0.22)), tip + Vector((0.03, -0.03, 0.32))], 0.082, "玉青 · Jade", (1, 0, 0)),
        ([tip, tip + Vector((0.08, 0.03, 0.08)), tip + Vector((0.16, 0.06, 0.16)), tip + Vector((0.24, 0.09, 0.24))], 0.064, "翠青 · JadeLight", (0.4, -0.4, 0.8)),
        ([tip, tip + Vector((-0.07, 0.04, 0.07)), tip + Vector((-0.14, 0.08, 0.15)), tip + Vector((-0.20, 0.12, 0.23))], 0.064, "翠青 · JadeLight", (-0.4, -0.4, 0.8)),
    )):
        lf = blade(pts, wd, 0.028, up_hint=uh,
                   profile=(0.42, 0.86, 1.0, 0.94, 0.76, 0.52, 0.26, 0.05), samples=9, sides=8)
        b.add_part(f"Tail.Leaf{li}", lf, mk, weights={"Body.14": 1.0}, group="Body", subsurf=1)
    b.add_gem("Tail.Gem", tuple(tip + Vector((0, -0.01, 0.035))), 0.032, direction=(0, 0.3, 0.95),
              material="翡翠 · Emerald", sides=8, weights={"Body.14": 1.0}, group="Accents", bezel_minor=0.12)
