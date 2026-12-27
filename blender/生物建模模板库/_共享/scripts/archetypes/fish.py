# -*- coding: utf-8 -*-
"""06 · 鱼形 — 「翠鳍鲤 / EMERALD KOI」

Floating koi / goldfish spirit template: pearl body with jade dorsal scales,
flowing emerald fins with gold rays, emerald eyes, gold barbels & lip ring.
Spine FK, tail IK, 2 pectoral fins IK + 2 pelvic fins FK, jaw FK.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, cr_points, cr_scalar

SPEC = {
    "number": "06",
    "cn": "鱼形",
    "en": "FISH / AQUATIC",
    "slug": "fish",
    "creature_cn": "翠鳍鲤",
    "creature_en": "EMERALD KOI",
    "blurb": "鱼形/水生基础模板 · 5 节脊柱 FK、尾鳍 IK、胸鳍 IK、腹鳍/背鳍/颌 FK",
}

P = [
    (0.00, -0.56, 0.955),
    (-0.02, -0.38, 1.000),
    (0.04, -0.14, 0.995),
    (0.03, 0.10, 0.945),
    (-0.06, 0.32, 0.890),
    (-0.18, 0.52, 0.880),
]
FIN_L = ((0.16, -0.20, 0.900), (0.33, -0.12, 0.820), (0.51, 0.10, 0.715))
FIN_R = tuple((-x, y, z) for (x, y, z) in FIN_L)

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.02": {"rot": (0.0, 0.0, -4.0)},
        "Body.03": {"rot": (0.0, 0.0, -6.0)},
        "Body.04": {"rot": (0.0, 0.0, -8.0)},
        "Head": {"rot": (2.0, -3.0, -8.0)},
        "Jaw": {"rot": (3.0, 0.0, 0.0)},
        "IK.Fin.L": {"loc": (0.0, -0.04, 0.07), "rot": (-10.0, 0.0, 0.0)},
        "IK.Fin.R": {"loc": (0.0, -0.02, 0.03), "rot": (6.0, 0.0, 0.0)},
        "IK.Tail": {"loc": (0.08, 0.02, 0.06), "rot": (0.0, 8.0, 0.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.02": {"rot": (0.0, 0.0, 9.0)},
        "Body.03": {"rot": (0.0, 0.0, 11.0)},
        "Body.04": {"rot": (0.0, 0.0, 6.0)},
        "Head": {"rot": (-4.0, -4.0, 14.0)},
        "Jaw": {"rot": (16.0, 0.0, 0.0)},
        "IK.Fin.L": {"loc": (0.04, -0.10, 0.20), "rot": (-24.0, 0.0, 0.0)},
        "IK.Fin.R": {"loc": (-0.03, 0.06, 0.12), "rot": (16.0, 0.0, 0.0)},
        "Pelvic.L": {"rot": (20.0, 0.0, -12.0)},
        "Pelvic.R": {"rot": (20.0, 0.0, 12.0)},
        "IK.Tail": {"loc": (0.16, -0.04, 0.20), "rot": (12.0, 16.0, 0.0)},
    },
}


def build(b):
    W = b.weights_chain
    b.stage_radius = 0.98
    b.cam_fill = 0.92
    b.cam_target = (0.0, 0.06, 0.70)
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    body_bones = [f"Body.{i:02d}" for i in range(1, 6)]
    for i, bn in enumerate(body_bones, start=1):
        b.bone(bn, P[i - 1], P[i], "Root" if i == 1 else body_bones[i - 2], True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.44, 0.965), P[0], "Body.01", True, "2 · 头部")
    b.bone("Jaw", (0, -0.52, 0.905), (0, -0.66, 0.895), "Head", True, "2 · 头部")
    b.bone("Dorsal.01", (0, -0.06, 1.14), (0, 0.10, 1.26), "Body.02", True, "4 · 尾 / 翼 / 饰")
    b.bone("Dorsal.02", (0, 0.10, 1.26), (0, 0.36, 1.28), "Dorsal.01", True, "4 · 尾 / 翼 / 饰")
    for side, sx, fin in (("L", 1.0, FIN_L), ("R", -1.0, FIN_R)):
        f0, f1, f2 = (Vector(p) for p in fin)
        b.bone(f"Upper.Fin.{side}", f0, f1, "Body.02", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Fin.{side}", f1, f2, f"Upper.Fin.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Fin", side, f"Upper.Fin.{side}", f"Lower.Fin.{side}", f"Lower.Fin.{side}",
                  joint_pos=tuple(f2), ctrl_pos=tuple(f2 + Vector((0.0, 0.02, -0.03))),
                  pole_pos=(sx * 0.36, -0.14, 1.10), chain_count=2, copy_rot=False,
                  ctrl_size=0.13, pole_size=0.08)
    b.bone("Pelvic.L", (0.11, -0.02, 0.80), (0.25, 0.06, 0.62), "Body.02", True, "3 · 四肢与附肢")
    b.bone("Pelvic.R", (-0.11, -0.02, 0.80), (-0.25, 0.06, 0.62), "Body.02", True, "3 · 四肢与附肢")
    b.ik_limb("Tail", "", "Body.05", "Body.05", "Body.05", pole_pos=None, joint_pos=P[5],
              ctrl_pos=(-0.26, 0.66, 0.86), chain_count=4, copy_rot=False, ctrl_size=0.14,
              calibrate=False, ctrl_name="IK.Tail", target_name="Target.Tail", parent_ctrl=None)
    b.finish_rig()

    # ------------------------------------------------------------------ body
    dense = cr_points(P, 4)
    n = len(dense)
    rx = cr_scalar([0.035, 0.115, 0.175, 0.185, 0.165, 0.130, 0.095, 0.060, 0.032], n)
    ry = cr_scalar([0.045, 0.135, 0.195, 0.205, 0.180, 0.140, 0.100, 0.065, 0.035], n)
    b.add_part("Body.Tube", tube(dense, rx, ry, sides=14, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights=W(["Head"] + body_bones, blend=0.36), group="Body", subsurf=2)

    def pos_tan(frac):
        x = frac * (n - 1)
        i = min(int(x), n - 2)
        t = x - i
        c = dense[i].lerp(dense[i + 1], t)
        tan = (dense[min(i + 2, n - 1)] - dense[max(i - 1, 0)]).normalized()
        return c, tan, rx[i] * (1 - t) + rx[i + 1] * t, ry[i] * (1 - t) + ry[i + 1] * t

    # gold body rings + jade dorsal scales + emerald gems
    for i, frac in enumerate((0.16, 0.31, 0.47, 0.62, 0.77)):
        c, tan, wrad, hrad = pos_tan(frac)
        upv = (Vector((0, 0, 1)) - tan * tan.z).normalized()
        sidev = Vector((1, 0, 0)) - tan * tan.x
        sidev.normalize()
        ring = torus(c, wrad * 1.07, 0.013, axis=tan, major_seg=24, minor_seg=6)
        b.add_part(f"Body.Ring{i}", ring, "太阳金 · Gold", weights=W(body_bones, blend=0.28),
                   group="Accents", subsurf=1)
        base = c + upv * (hrad * 0.98)
        tip = base + upv * 0.085 - tan * 0.16
        mid = (base + tip) * 0.5 + upv * 0.035
        lf = blade([base, mid, tip], 0.062, 0.020, up_hint=sidev,
                   profile=(0.5, 0.9, 1.0, 0.94, 0.74, 0.48, 0.24, 0.05), samples=8, sides=8)
        b.add_part(f"Body.Scale{i}", lf, "玉青 · Jade" if i % 2 == 0 else "翠青 · JadeLight",
                   weights=W(body_bones, blend=0.28), group="Body", subsurf=1)
        b.add_gem(f"Body.Gem{i}", c + upv * (hrad * 1.04) - tan * 0.015, 0.030, direction=upv,
                  material="翡翠 · Emerald", sides=8, weights=W(body_bones, blend=0.28),
                  group="Accents", bezel_minor=0.13)

    # ivory belly stripe
    belly_pts = [c + Vector((0, 0, -0.16)) for c in dense[2:-5]]
    bn = [b.bone_info[x][0] for x in body_bones]
    bel = tube(belly_pts, 0.075, 0.028, sides=10, up_hint=(1, 0, 0))
    b.add_part("Body.Belly", bel, "暖白 · Ivory", weights=W(body_bones, blend=0.35), group="Body", subsurf=1)

    # ------------------------------------------------------------------ head
    centers = cr_points([(0, -0.575, 0.935), (0, -0.635, 0.925), (0, -0.675, 0.918)], 3)
    hn = len(centers)
    b.add_part("Head.Snout", tube(centers, cr_scalar([0.10, 0.09, 0.06, 0.03], hn),
                                  cr_scalar([0.095, 0.085, 0.058, 0.03], hn),
                                  sides=10, up_hint=(1, 0, 0)), "珍珠 · Pearl",
               weights={"Head": 1.0}, group="Head", subsurf=2)
    # gold lip ring + lower lip
    lip = torus((0, -0.685, 0.916), 0.052, 0.018, axis=(0, 1, 0.05), major_seg=22, minor_seg=6, r_second=0.026)
    b.add_part("Head.LipUpper", lip, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
    lip2 = torus((0, -0.685, 0.887), 0.046, 0.014, axis=(0, 1, 0.05), major_seg=22, minor_seg=6, r_second=0.02)
    b.add_part("Head.LipLower", lip2, "太阳金 · Gold", weights={"Jaw": 1.0}, group="Head", subsurf=1)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # barbels (gold whiskers)
        pts = cr_points([(sx * 0.058, -0.655, 0.905), (sx * 0.115, -0.635, 0.865), (sx * 0.165, -0.575, 0.84),
                         (sx * 0.19, -0.50, 0.835)], 3)
        b.add_part(f"Head.Barbel.{side}", tube(pts, cr_scalar([0.016, 0.014, 0.010, 0.006, 0.002], len(pts)),
                                                sides=8), "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
        out = Vector((sx * 0.64, -0.72, 0.26)).normalized()
        c = Vector((sx * 0.105, -0.50, 0.99)) + out * 0.004
        b.add_eye(side, c, out, (0, 0, 1), 0.052, iris="瞳绿 · Iris Emerald", aspect=1.08,
                  iris_ratio=0.72, pupil_ratio=0.44, socket_scale=1.12, bone="Head", glint_scale=0.19)
        # gill plate leaves
        gill = blade([(sx * 0.13, -0.40, 0.93), (sx * 0.20, -0.34, 0.90), (sx * 0.25, -0.26, 0.86),
                      (sx * 0.275, -0.17, 0.83)], 0.060, 0.022, up_hint=(sx * 0.3, 0.3, 0.9),
                     profile=(0.44, 0.86, 1.0, 0.92, 0.72, 0.46, 0.22, 0.05), samples=9, sides=8)
        b.add_part(f"Head.Gill.{side}", gill, "翠青 · JadeLight", weights={"Body.01": 1.0}, group="Head", subsurf=1)
        # crown whisker / horn leaf
        horn = blade([(sx * 0.05, -0.47, 1.075), (sx * 0.09, -0.42, 1.14), (sx * 0.14, -0.34, 1.20)],
                     0.030, 0.022, up_hint=(0.0, 0.8, 0.3),
                     profile=(0.55, 0.95, 1.0, 0.82, 0.52, 0.26, 0.06), samples=8, sides=8)
        b.add_part(f"Head.Horn.{side}", horn, "太阳金 · Gold", weights={"Head": 1.0}, group="Head", subsurf=1)
    b.add_gem("Head.ForeheadGem", (0, -0.46, 1.095), 0.042, direction=(0, -0.32, 0.95), material="翡翠 · Emerald",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ dorsal fin
    fin_ctrl = [(0, -0.14, 1.10), (0, 0.02, 1.25), (0, 0.20, 1.33), (0, 0.38, 1.31), (0, 0.50, 1.20)]
    dorsal = blade(fin_ctrl, 0.175, 0.022, up_hint=(0, 0.25, 0.95),
                   profile=(0.35, 0.72, 0.95, 1.0, 0.94, 0.80, 0.60, 0.40, 0.18, 0.05), samples=14, sides=10)
    b.add_part("Fin.Dorsal", dorsal, "玉青 · Jade", weights=W(["Body.02", "Body.03", "Body.04"], blend=0.4),
               group="Limbs", subsurf=1)
    for ri, (off, wd) in enumerate(((0.0, 0.0), (0.06, 0.0), (0.12, 0.0))):
        ra = cr_points([(off, c[1], c[2] + 0.022) for c in fin_ctrl], 4)
        rib = tube(ra, cr_scalar([0.016, 0.014, 0.010, 0.005], len(ra)), sides=6)
        b.add_part(f"Fin.Dorsal.Ray{ri}", rib, "太阳金 · Gold",
                   weights=W(["Body.02", "Body.03", "Body.04"], blend=0.4), group="Limbs", subsurf=1)
    b.add_gem("Fin.Dorsal.Gem", (0, -0.13, 1.11), 0.032, direction=(0, -0.35, 0.94), material="翡翠 · Emerald",
              sides=8, weights={"Body.02": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ pectoral fins
    for side, sx, fin in (("L", 1.0, FIN_L), ("R", -1.0, FIN_R)):
        f0, f1, f2 = (Vector(p) for p in fin)
        wfn = W([f"Upper.Fin.{side}", f"Lower.Fin.{side}"], blend=0.36)
        ctrl = [f0 + Vector((sx * 0.01, 0.01, 0.02)), f1 + Vector((sx * 0.04, 0.02, 0.04)),
                f2 + Vector((sx * 0.06, 0.06, 0.02)), f2 + Vector((sx * 0.12, 0.16, -0.04))]
        fl = blade(ctrl, 0.135, 0.022, up_hint=(sx * 0.35, 0.25, 0.90),
                   profile=(0.35, 0.72, 0.95, 1.0, 0.96, 0.82, 0.60, 0.36, 0.14, 0.04), samples=12, sides=10)
        b.add_part(f"Fin.Pectoral.{side}", fl, "翠青 · JadeLight", weights=wfn, group="Limbs", subsurf=1)
        # gold rays
        for ri, k in enumerate((0.0, 0.45, 0.9)):
            pts = []
            for j in range(5):
                t = j / 4.0
                p = ctrl[0].lerp(ctrl[3], t)
                p = p + Vector((sx * (0.06 + 0.05 * ri) * t, 0.05 * t, 0.022 - 0.02 * ri * t))
                pts.append(p)
            rib = tube(pts, cr_scalar([0.014, 0.012, 0.008, 0.004], len(pts)), sides=6)
            b.add_part(f"Fin.Pectoral.{side}.Ray{ri}", rib, "太阳金 · Gold", weights=wfn, group="Limbs", subsurf=1)
        b.add_gem(f"Fin.Pectoral.{side}.Gem", tuple(f0 + Vector((sx * 0.02, -0.015, 0.045))), 0.028,
                  direction=(sx * 0.4, -0.4, 0.82), material="翡翠 · Emerald", sides=8,
                  weights={f"Upper.Fin.{side}": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ pelvic fins
    for side, sx in (("L", 1.0), ("R", -1.0)):
        pts = [(sx * 0.10, -0.02, 0.80), (sx * 0.17, 0.035, 0.73), (sx * 0.24, 0.10, 0.65), (sx * 0.29, 0.20, 0.60)]
        fl = blade(pts, 0.075, 0.020, up_hint=(sx * 0.35, 0.2, 0.9),
                   profile=(0.38, 0.78, 1.0, 0.96, 0.8, 0.58, 0.34, 0.12, 0.04), samples=10, sides=8)
        b.add_part(f"Fin.Pelvic.{side}", fl, "玉青 · Jade", weights={f"Pelvic.{side}": 1.0}, group="Limbs", subsurf=1)
        rib = tube(cr_points([Vector(p) + Vector((sx * 0.01, 0.0, 0.012)) for p in pts], 3), 0.008, sides=6)
        b.add_part(f"Fin.Pelvic.{side}.Ray", rib, "太阳金 · Gold", weights={f"Pelvic.{side}": 1.0}, group="Limbs", subsurf=1)

    # ------------------------------------------------------------------ tail fin
    base = Vector(P[5])
    tail_ctrls = [
        ([base, base + Vector((-0.06, 0.16, 0.05)), base + Vector((-0.07, 0.32, 0.14)), base + Vector((-0.05, 0.46, 0.26))],
         0.135, "玉青 · Jade", (1, 0, 0)),
        ([base, base + Vector((0.02, 0.16, 0.13)), base + Vector((0.04, 0.30, 0.29)), base + Vector((0.06, 0.40, 0.46))],
         0.115, "翠青 · JadeLight", (0.4, 0.2, 0.9)),
        ([base, base + Vector((-0.07, 0.17, -0.01)), base + Vector((-0.10, 0.34, -0.04)), base + Vector((-0.11, 0.50, -0.03))],
         0.115, "翠青 · JadeLight", (0.3, -0.2, 0.93)),
    ]
    wfn = W(["Body.04", "Body.05"], blend=0.40)
    for ti, (pts, wd, mk, uh) in enumerate(tail_ctrls):
        fl = blade(pts, wd, 0.024, up_hint=uh,
                   profile=(0.38, 0.76, 0.96, 1.0, 0.94, 0.8, 0.58, 0.34, 0.14, 0.04), samples=12, sides=10)
        b.add_part(f"Fin.Tail{ti}", fl, mk, weights=wfn, group="Limbs", subsurf=1)
        rib = tube(cr_points(pts, 3), 0.010, sides=6)
        b.add_part(f"Fin.Tail{ti}.Ray", rib, "太阳金 · Gold", weights=wfn, group="Limbs", subsurf=1)
    b.add_gem("Fin.TailGem", tuple(base + Vector((0, 0.06, 0.075))), 0.036, direction=(0, 0.4, 0.92),
              material="翡翠 · Emerald", sides=8, weights={"Body.05": 1.0}, group="Accents", bezel_minor=0.12)

    # small anal fin under the rear
    pts = [(0, 0.24, 0.795), (0, 0.32, 0.72), (0, 0.40, 0.63), (0, 0.48, 0.56)]
    fl = blade(pts, 0.075, 0.020, up_hint=(0, 0.5, 0.85),
               profile=(0.4, 0.8, 1.0, 0.95, 0.78, 0.56, 0.32, 0.1, 0.04), samples=10, sides=8)
    b.add_part("Fin.Anal", fl, "玉青 · Jade", weights=wfn, group="Limbs", subsurf=1)
