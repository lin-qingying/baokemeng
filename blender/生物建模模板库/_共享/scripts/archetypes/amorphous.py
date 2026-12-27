# -*- coding: utf-8 -*-
"""12 · 软体 / 不定形 — 「碧露灵 / EMERALD SLIME」

Amorphous slime-spirit template: translucent emerald jelly droplet with a
glowing inner core, golden nucleus, pearl bubble accents, big gem eyes, tiny
open smile, little golden sprout on top and two gel arms with IK controls.
Body chain FK + two arm IK (pole targets); IK/FK switch.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, lathe, cr_points, cr_scalar, qbezier

SPEC = {
    "number": "12",
    "cn": "软体不定形",
    "en": "AMORPHOUS",
    "slug": "amorphous",
    "creature_cn": "碧露灵",
    "creature_en": "EMERALD SLIME",
    "blurb": "软体/不定形基础模板 · 胶体躯干 FK + 双凝胶臂 IK，半透明碧露材质与发光内核",
}

# lathe profile of the jelly droplet: (radius, z)
BLOB_PROFILE = [(0.0, 0.015), (0.20, 0.015), (0.32, 0.06), (0.385, 0.16), (0.40, 0.28), (0.375, 0.42),
                (0.315, 0.56), (0.235, 0.67), (0.14, 0.755), (0.055, 0.80), (0.0, 0.815)]
_BP_Z = [p[1] for p in BLOB_PROFILE]
_BP_R = [p[0] for p in BLOB_PROFILE]

ARM_L = ((0.30, 0.0, 0.34), (0.46, -0.02, 0.42), (0.60, -0.06, 0.54))
ARM_R = tuple((-x, y, z) for (x, y, z) in ARM_L)

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.02": {"rot": (0.0, -2.0, 2.0)},
        "Body.03": {"rot": (0.0, -3.0, -2.0)},
        "Sprout": {"rot": (4.0, 5.0, 0.0)},
        "IK.Arm.L": {"loc": (0.04, -0.03, 0.08)},
        "IK.Arm.R": {"loc": (-0.02, 0.0, 0.02)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Body.02": {"rot": (0.0, -8.0, 6.0), "loc": (0.02, 0.0, 0.05)},
        "Body.03": {"rot": (0.0, -10.0, -6.0)},
        "Sprout": {"rot": (-8.0, 12.0, 6.0)},
        "IK.Arm.L": {"loc": (0.08, -0.06, 0.26), "rot": (-18.0, 0.0, 0.0)},
        "IK.Arm.R": {"loc": (-0.04, -0.02, 0.12), "rot": (10.0, 0.0, 0.0)},
    },
}


def blob_r(z):
    if z <= _BP_Z[0]:
        return _BP_R[0]
    if z >= _BP_Z[-1]:
        return _BP_R[-1]
    for i in range(len(_BP_Z) - 1):
        if _BP_Z[i] <= z <= _BP_Z[i + 1]:
            t = (z - _BP_Z[i]) / (_BP_Z[i + 1] - _BP_Z[i])
            t = t * t * (3 - 2 * t)
            return _BP_R[i] + (_BP_R[i + 1] - _BP_R[i]) * t
    return _BP_R[-1]


def blob_front(x, z, offset=0.012):
    r = blob_r(z)
    y = -math.sqrt(max(0.003, r * r - x * x)) - offset
    n = Vector((x, y, (z - 0.36) * 0.55)).normalized()
    return Vector((x, y, z)) + n * offset


def build(b):
    W = b.weights_chain
    b.stage_radius = 0.95
    b.cam_fill = 0.88
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Body.01", (0, 0, 0.08), (0, 0, 0.34), "Root", True, "1 · 躯干与颈")
    b.bone("Body.02", (0, 0, 0.34), (0, 0, 0.60), "Body.01", True, "1 · 躯干与颈")
    b.bone("Body.03", (0, 0, 0.60), (0, 0, 0.80), "Body.02", True, "1 · 躯干与颈")
    b.bone("Sprout", (0, 0, 0.79), (0.035, 0.025, 0.98), "Body.03", True, "4 · 尾 / 翼 / 饰")
    for side, sx, arm in (("L", 1.0, ARM_L), ("R", -1.0, ARM_R)):
        a0, a1, a2 = (Vector(p) for p in arm)
        b.bone(f"Upper.Arm.{side}", a0, a1, "Body.02", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Arm.{side}", a1, a2, f"Upper.Arm.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Arm", side, f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Lower.Arm.{side}",
                  joint_pos=tuple(a2), ctrl_pos=tuple(a2 + Vector((sx * 0.03, -0.02, 0.0))),
                  pole_pos=(sx * 0.44, -0.08, 0.78), chain_count=2, copy_rot=False,
                  ctrl_size=0.13, pole_size=0.08)
    b.finish_rig()

    body_bones = ["Body.01", "Body.02", "Body.03"]
    # ------------------------------------------------------------------ jelly body
    profile = [(r * 1.0, z) for (r, z) in BLOB_PROFILE]
    blob = lathe(profile, sides=44)
    b.add_part("Body.Jelly", blob, "碧露 · Slime", weights=W(body_bones, blend=0.42), group="Body", subsurf=1)
    # glowing jade core + golden nucleus + pearl bubbles (inside the translucent body)
    core = lathe([(r * 0.44, 0.16 + (z - 0.015) * 0.50) for (r, z) in BLOB_PROFILE], sides=28)
    b.add_part("Body.Core", core, "碧露芯 · SlimeCore", weights={"Body.02": 1.0}, group="Body", subsurf=1)
    nuc = quad_sphere((0, 0.015, 0.405), (0.105, 0.105, 0.105), n=3)
    b.add_part("Body.Nucleus", nuc, "太阳金 · Gold", weights={"Body.02": 1.0}, group="Body", subsurf=1)
    nring = torus((0, 0.015, 0.405), 0.148, 0.016, axis=(0, 0.25, 0.97), major_seg=26, minor_seg=6)
    b.add_part("Body.NucleusRing", nring, "太阳金 · Gold", weights={"Body.02": 1.0}, group="Body", subsurf=1)
    b.add_gem("Body.NucleusGem", (0, -0.01, 0.505), 0.046, direction=(0, -0.35, 0.94), material="翡翠 · Emerald",
              sides=8, weights={"Body.02": 1.0}, group="Body", bezel_minor=0.11)
    for i, (x, y, z, rr) in enumerate(((0.13, 0.10, 0.60, 0.035), (-0.15, 0.04, 0.53, 0.028),
                                       (0.07, 0.16, 0.28, 0.040), (-0.10, 0.12, 0.22, 0.026),
                                       (0.17, -0.05, 0.46, 0.024))):
        b.add_part(f"Body.Bubble{i}", quad_sphere((x, y, z), (rr, rr, rr), n=2), "珍珠 · Pearl",
                   weights={"Body.02": 1.0}, group="Body", subsurf=1)
    # a few outer droplets floating beside the body
    for i, (x, y, z, rr) in enumerate(((0.46, 0.04, 0.72, 0.038), (-0.44, 0.10, 0.66, 0.030),
                                       (0.36, -0.22, 0.86, 0.026))):
        b.add_part(f"Body.Droplet{i}", quad_sphere((x, y, z), (rr, rr, rr * 1.25), n=2), "碧露 · Slime",
                   weights={"Body.03": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ face
    for side, sx in (("L", 1.0), ("R", -1.0)):
        out = Vector((sx * 0.28, -0.94, 0.16)).normalized()
        c0 = Vector((sx * 0.138, -0.36, 0.475))
        b.add_eye(side, c0, out, (0, 0, 1), 0.082, iris="瞳绿 · Iris Emerald", aspect=1.14,
                  iris_ratio=0.74, pupil_ratio=0.44, socket_scale=1.10, bone="Body.02", group="Face",
                  glint_scale=0.24)
        # coral blush spots
        bx, bz = sx * 0.255, 0.355
        bp = blob_front(bx, bz, 0.004)
        b.add_part(f"Face.Blush.{side}", quad_sphere(tuple(bp), (0.055, 0.018, 0.040), n=3, rot=Matrix.Rotation(sx * 0.6, 3, 'Z')),
                   "珊瑚 · Coral", weights={"Body.02": 1.0}, group="Face", subsurf=1)
    # tiny open smile + tongue
    m0 = blob_front(0.0, 0.335, 0.006)
    sm = quad_sphere(tuple(m0), (0.072, 0.022, 0.052), n=3)
    b.add_part("Face.Mouth", sm, "深瞳 · Pupil", weights={"Body.02": 1.0}, group="Face", subsurf=1)
    tg = quad_sphere(tuple(m0 + Vector((0.0, -0.012, -0.020))), (0.040, 0.016, 0.024), n=3)
    b.add_part("Face.Tongue", tg, "珊瑚 · Coral", weights={"Body.02": 1.0}, group="Face", subsurf=1)
    # smile corners
    for side, sx in (("L", 1.0), ("R", -1.0)):
        pts = [blob_front(sx * 0.068, 0.358, 0.008), blob_front(sx * 0.095, 0.366, 0.008),
               blob_front(sx * 0.118, 0.384, 0.008)]
        b.add_part(f"Face.Smile.{side}", tube(pts, 0.0075, sides=6), "墨黑 · Onyx",
                   weights={"Body.02": 1.0}, group="Face", subsurf=1)

    # ------------------------------------------------------------------ golden sprout
    sp = cr_points([(0, 0, 0.795), (0.012, 0.008, 0.875), (0.028, 0.02, 0.945), (0.035, 0.025, 0.995)], 3)
    b.add_part("Sprout.Stem", tube(sp, cr_scalar([0.032, 0.026, 0.020, 0.014, 0.009], len(sp)), sides=8),
               "太阳金 · Gold", weights={"Sprout": 1.0}, group="Head", subsurf=1)
    for li, (pts, wd, mk, uh) in enumerate((
        ([(0.03, 0.02, 0.955), (0.09, 0.02, 1.00), (0.155, 0.015, 1.035)], 0.050, "翠青 · JadeLight", (0.1, 0.8, 0.5)),
        ([(0.025, 0.018, 0.955), (-0.04, 0.02, 0.985), (-0.11, 0.02, 1.005)], 0.046, "玉青 · Jade", (0.1, 0.8, 0.5)),
    )):
        lf = blade(pts, wd, 0.018, up_hint=uh,
                   profile=(0.5, 0.9, 1.0, 0.9, 0.68, 0.42, 0.2, 0.05), samples=8, sides=8)
        b.add_part(f"Sprout.Leaf{li}", lf, mk, weights={"Sprout": 1.0}, group="Head", subsurf=1)
    b.add_gem("Sprout.Gem", (0.035, 0.028, 1.005), 0.036, direction=(0.05, 0.1, 0.99), material="翡翠 · Emerald",
              sides=8, weights={"Sprout": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ gel arms
    for side, sx, arm in (("L", 1.0, ARM_L), ("R", -1.0, ARM_R)):
        a0, a1, a2 = (Vector(p) for p in arm)
        wnames = [f"Upper.Arm.{side}", f"Lower.Arm.{side}"]
        centers = cr_points([a0 + Vector((-sx * 0.08, 0.0, -0.01)), a0, a0.lerp(a1, 0.6),
                             a1 + Vector((0, 0, 0.03)), a1.lerp(a2, 0.6) + Vector((0, 0, 0.015)), a2], 3)
        n = len(centers)
        r = cr_scalar([0.085, 0.105, 0.098, 0.085, 0.072, 0.060, 0.048, 0.034, 0.018], n)
        b.add_part(f"Arm.Gel.{side}", tube(centers, r, sides=12, up_hint=(0, 0, 1)), "碧露 · Slime",
                   weights=W(wnames, blend=0.42), group="Limbs", subsurf=2)
        # little golden cuff ring where the arm meets the body
        ring = torus(a0 + Vector((sx * 0.01, 0, 0.01)), 0.112, 0.013, axis=(sx * 0.85, -0.1, 0.5),
                     major_seg=20, minor_seg=6, r_second=0.022)
        b.add_part(f"Arm.{side}.Ring", ring, "太阳金 · Gold", weights={f"Upper.Arm.{side}": 1.0},
                   group="Accents", subsurf=1)
        # pearl bubble at the tip + emerald gem
        b.add_part(f"Arm.{side}.Bubble", quad_sphere(tuple(a2 + Vector((sx * 0.005, -0.005, 0.012))),
                                                    (0.050, 0.050, 0.050), n=3), "珍珠 · Pearl",
                   weights={f"Lower.Arm.{side}": 1.0}, group="Limbs", subsurf=1)
        b.add_gem(f"Arm.{side}.Gem", tuple(a1 + Vector((sx * 0.015, -0.02, 0.075))), 0.030,
                  direction=(sx * 0.35, -0.35, 0.87), material="翡翠 · Emerald", sides=8,
                  weights={f"Lower.Arm.{side}": 1.0}, group="Accents", bezel_minor=0.12)
