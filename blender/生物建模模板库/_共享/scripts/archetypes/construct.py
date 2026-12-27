# -*- coding: utf-8 -*-
"""14 · 岩石 / 构装形 — 「翠玉守卫 / JADE SENTINEL」

Floating stone-construct template: basalt monolith torso, pearl face plate and
chest plate, emerald core gem and glowing eye slit, separated floating stone
arm / leg segments with gold bands and emerald gems, three orbiting shards.
4 limbs IK (pole targets), Core / Head / Shard.01-03 FK, IK/FK switch.
"""
import math
from mathutils import Vector, Matrix
from tb_shapes import quad_sphere, tube, blade, torus, box, cr_points, cr_scalar, rot_from_z

SPEC = {
    "number": "14",
    "cn": "岩石构装形",
    "en": "CONSTRUCT / GOLEM",
    "slug": "construct",
    "creature_cn": "翠玉守卫",
    "creature_en": "JADE SENTINEL",
    "blurb": "岩石/构装形基础模板 · 悬浮石构体 + 4 肢 IK（极向），核心/头/浮游碎片 FK",
}

CORE_C = Vector((0.0, 0.0, 0.86))
ARM_L = ((0.34, 0.0, 1.02), (0.56, -0.02, 0.92), (0.65, -0.12, 0.74), (0.69, -0.20, 0.62))
LEG_L = ((0.18, 0.0, 0.54), (0.22, -0.01, 0.35), (0.22, 0.0, 0.17), (0.22, -0.14, 0.04))

PREVIEW_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Core": {"rot": (0.0, -1.5, 3.0), "loc": (0.0, 0.0, 0.02)},
        "Head": {"rot": (2.0, -3.0, -10.0)},
        "IK.Arm.L": {"loc": (0.04, -0.04, 0.06), "rot": (-8.0, 0.0, 0.0)},
        "IK.Arm.R": {"loc": (-0.02, -0.02, 0.04)},
        "IK.Leg.R": {"loc": (0.0, -0.03, 0.04), "rot": (-8.0, 0.0, 0.0)},
        "Shard.01": {"rot": (0.0, 0.0, 12.0)},
        "Shard.02": {"rot": (0.0, 0.0, -8.0)},
        "Shard.03": {"rot": (0.0, 0.0, 10.0)},
    },
}

RIG_POSE = {
    "ik_fk": 1.0,
    "bones": {
        "Core": {"rot": (-3.0, 3.0, 9.0), "loc": (0.0, 0.0, 0.05)},
        "Head": {"rot": (-2.0, -4.0, 12.0)},
        "IK.Arm.L": {"loc": (0.08, -0.08, 0.40), "rot": (-22.0, 0.0, 0.0)},
        "IK.Arm.R": {"loc": (-0.10, 0.02, 0.12), "rot": (12.0, 0.0, 0.0)},
        "IK.Leg.R": {"loc": (-0.03, -0.10, 0.22), "rot": (-18.0, 0.0, 0.0)},
        "IK.Leg.L": {"loc": (0.02, 0.02, 0.0)},
        "Shard.01": {"rot": (10.0, 0.0, 40.0)},
        "Shard.02": {"rot": (-8.0, 0.0, -35.0)},
        "Shard.03": {"rot": (10.0, 0.0, 32.0)},
    },
}

SHARDS = [((0.55, 0.04, 0.96), 0.080, "翡翠 · Emerald"),
          ((0.30, 0.48, 1.12), 0.070, "玉青 · Jade"),
          ((0.84, 0.20, 0.74), 0.065, "翠青 · JadeLight")]


def _mirror(pts):
    return tuple((-x, y, z) for (x, y, z) in pts)


def _oriented_ellipsoid(center, radii, start, end, n=3, stretch=1.0):
    d = (Vector(end) - Vector(start)).normalized()
    rot = rot_from_z(d, up_hint=(0, 0, 1) if abs(d.z) < 0.9 else (0, 1, 0))
    return quad_sphere(center, (radii[0], radii[1], radii[2] * stretch), n=n, rot=rot)


def build(b):
    W = b.weights_chain
    b.stage_radius = 1.0
    b.cam_fill = 0.88
    b.cam_target = (0.0, 0.0, 0.82)
    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.20), None, True, "0 · 总控")
    b.bone("Core", (0, 0, 0.58), (0, 0, 1.06), "Root", True, "1 · 躯干与颈")
    b.bone("Head", (0, 0, 1.12), (0, 0, 1.56), "Core", True, "2 · 头部")
    for side, sx, arm, leg in (("L", 1.0, ARM_L, LEG_L), ("R", -1.0, _mirror(ARM_L), _mirror(LEG_L))):
        a0, a1, a2, a3 = (Vector(p) for p in arm)
        b.bone(f"Upper.Arm.{side}", a0, a1, "Core", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Arm.{side}", a1, a2, f"Upper.Arm.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hand.{side}", a2, a3, f"Lower.Arm.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Arm", side, f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}",
                  pole_pos=tuple(a1 + Vector((sx * 0.08, 0.34, 0.08))),
                  ctrl_pos=tuple(a2 + Vector((0.0, -0.07, -0.03))), chain_count=2, copy_rot=True,
                  ctrl_size=0.15, pole_size=0.09)
        l0, l1, l2, l3 = (Vector(p) for p in leg)
        b.bone(f"Upper.Leg.{side}", l0, l1, "Core", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Leg.{side}", l1, l2, f"Upper.Leg.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Leg.{side}", l2, l3, f"Lower.Leg.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leg", side, f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}",
                  pole_pos=(sx * 0.22, -0.38, 0.36), ctrl_pos=(sx * 0.22, -0.08, 0.03),
                  chain_count=2, copy_rot=True, ctrl_size=0.16, pole_size=0.09)
    for i, (pos, size, mk) in enumerate(SHARDS):
        b.bone(f"Shard.{i + 1:02d}", (pos[0] * 0.55, pos[1] * 0.55, pos[2]), pos, "Core", True, "4 · 尾 / 翼 / 饰")
    b.finish_rig()

    # ------------------------------------------------------------------ torso monolith
    torso = quad_sphere(tuple(CORE_C), (0.285, 0.225, 0.335), n=4)
    b.add_part("Core.Body", torso, "玄武 · Basalt", weights={"Core": 1.0}, group="Body", subsurf=1)
    # pearl front breastplate + back plate
    fp = quad_sphere((0, -0.185, 0.90), (0.195, 0.065, 0.215), n=4)
    b.add_part("Core.FrontPlate", fp, "珍珠 · Pearl", weights={"Core": 1.0}, group="Body", subsurf=1)
    bp = quad_sphere((0, 0.165, 0.88), (0.18, 0.065, 0.20), n=3)
    b.add_part("Core.BackPlate", bp, "珍珠 · Pearl", weights={"Core": 1.0}, group="Body", subsurf=1)
    # gold belt rings
    for z, rr, ax in ((0.665, 0.305, (0, 0.08, 0.997)), (1.045, 0.295, (0, 0.06, 0.998))):
        ring = torus((0, 0, z), rr, 0.018, axis=ax, major_seg=34, minor_seg=6, r_second=0.030)
        b.add_part(f"Core.Band{int(z * 100)}", ring, "太阳金 · Gold", weights={"Core": 1.0}, group="Accents", subsurf=1)
    # emerald core gem in a gold sun-bezel
    b.add_gem("Core.HeartGem", (0, -0.255, 0.925), 0.092, direction=(0, -0.97, 0.22), material="翡翠 · Emerald",
              sides=8, table=0.56, crown=0.34, pavilion=0.36, weights={"Core": 1.0}, group="Accents",
              bezel_minor=0.085)
    halo = torus((0, -0.255, 0.925), 0.142, 0.013, axis=(0, -0.97, 0.22), major_seg=28, minor_seg=6)
    b.add_part("Core.HeartHalo", halo, "太阳金 · Gold", weights={"Core": 1.0}, group="Accents", subsurf=1)
    # glowing rune strips on the torso sides + hips
    for side, sx in (("L", 1.0), ("R", -1.0)):
        for k, (z, ln) in enumerate(((0.74, 0.10), (0.84, 0.075), (0.945, 0.065))):
            st = box((sx * 0.292, -0.055, z), (0.016, ln, 0.026))
            b.add_part(f"Core.Rune.{side}.{k}", st, "翠光 · RuneEmerald" if k != 1 else "日辉 · RuneGold",
                       weights={"Core": 1.0}, group="Accents", subsurf=1, bevel=0.006)
        b.add_gem(f"Core.HipGem.{side}", (sx * 0.258, -0.13, 0.70), 0.038, direction=(sx * 0.55, -0.65, 0.52),
                  material="翡翠 · Emerald", sides=8, weights={"Core": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ head monolith
    hc = Vector((0, -0.025, 1.375))
    head = quad_sphere(tuple(hc), (0.185, 0.175, 0.205), n=4)
    b.add_part("Head.Block", head, "石墨 · Graphite", weights={"Head": 1.0}, group="Head", subsurf=1)
    mask = quad_sphere((0, -0.165, 1.365), (0.135, 0.062, 0.155), n=4)
    b.add_part("Head.FacePlate", mask, "珍珠 · Pearl", weights={"Head": 1.0}, group="Head", subsurf=1)
    # glowing eye slit (emerald) + gold brow bar
    b.add_part("Head.EyeSlit", box((0, -0.232, 1.405), (0.205, 0.030, 0.036)), "翠光 · RuneEmerald",
               weights={"Head": 1.0}, group="Face", subsurf=1, bevel=0.010)
    brow = box((0, -0.222, 1.457), (0.245, 0.028, 0.028))
    b.add_part("Head.BrowBar", brow, "太阳金 · Gold", weights={"Head": 1.0}, group="Accents", subsurf=1, bevel=0.008)
    # forehead gem + crown ring
    b.add_gem("Head.CrownGem", (0, -0.205, 1.515), 0.046, direction=(0, -0.55, 0.83), material="翡翠 · Emerald",
              sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.11)
    crown = torus((0, -0.02, 1.53), 0.190, 0.017, axis=(0, 0.12, 0.99), major_seg=30, minor_seg=6, r_second=0.032)
    b.add_part("Head.Crown", crown, "太阳金 · Gold", weights={"Head": 1.0}, group="Accents", subsurf=1)
    # gold cheek bolts
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bolt = box((sx * 0.195, -0.03, 1.36), (0.060, 0.060, 0.13))
        b.add_part(f"Head.CheekBolt.{side}", bolt, "太阳金 · Gold", weights={"Head": 1.0}, group="Head",
                   subsurf=1, bevel=0.015)
        b.add_gem(f"Head.CheekGem.{side}", (sx * 0.228, -0.03, 1.36), 0.030, direction=(sx, 0.0, 0.0),
                  material="翡翠 · Emerald", sides=8, weights={"Head": 1.0}, group="Accents", bezel_minor=0.12)
    # lower jaw block
    jaw = box((0, -0.14, 1.245), (0.16, 0.11, 0.055))
    b.add_part("Head.JawBlock", jaw, "玄武 · Basalt", weights={"Head": 1.0}, group="Head", subsurf=1, bevel=0.018)
    # floating neck halo between torso and head
    halo2 = torus((0, 0, 1.16), 0.125, 0.020, axis=(0, 0, 1), major_seg=28, minor_seg=6, r_second=0.030)
    b.add_part("Head.NeckHalo", halo2, "太阳金 · Gold", weights={"Head": 1.0}, group="Accents", subsurf=1)

    # ------------------------------------------------------------------ arms (floating segments)
    for side, sx, arm in (("L", 1.0, ARM_L), ("R", -1.0, _mirror(ARM_L))):
        a0, a1, a2, a3 = (Vector(p) for p in arm)
        # shoulder orb
        b.add_part(f"Arm.{side}.ShoulderOrb", quad_sphere(tuple(a0), (0.105, 0.105, 0.105), n=3), "玄武 · Basalt",
                   weights={f"Upper.Arm.{side}": 1.0}, group="Limbs", subsurf=1)
        orb_ring = torus(a0, 0.118, 0.013, axis=(sx * 0.45, 0.0, 0.89), major_seg=20, minor_seg=6)
        b.add_part(f"Arm.{side}.ShoulderRing", orb_ring, "太阳金 · Gold", weights={f"Upper.Arm.{side}": 1.0},
                   group="Accents", subsurf=1)
        b.add_gem(f"Arm.{side}.ShoulderGem", tuple(a0 + Vector((sx * 0.04, -0.06, 0.07))), 0.032,
                  direction=(sx * 0.4, -0.5, 0.77), material="翡翠 · Emerald", sides=8,
                  weights={f"Upper.Arm.{side}": 1.0}, group="Accents", bezel_minor=0.12)
        # upper arm chunk (floating, bridging shoulder->elbow)
        mid1 = a0.lerp(a1, 0.55)
        b.add_part(f"Arm.{side}.UpperChunk", _oriented_ellipsoid(mid1, (0.078, 0.078, 0.050), a0, a1, n=3),
                   "石墨 · Graphite", weights={f"Upper.Arm.{side}": 1.0}, group="Limbs", subsurf=1)
        # big forearm block + gold band + jade inlay
        mid2 = a1.lerp(a2, 0.52)
        b.add_part(f"Arm.{side}.Forearm", _oriented_ellipsoid(mid2, (0.125, 0.115, 0.060), a1, a2, n=3, stretch=1.05),
                   "玄武 · Basalt", weights={f"Lower.Arm.{side}": 1.0}, group="Limbs", subsurf=1)
        fband = torus(mid2, 0.132, 0.014, axis=(a2 - a1).normalized(), major_seg=20, minor_seg=6)
        b.add_part(f"Arm.{side}.ForearmBand", fband, "太阳金 · Gold", weights={f"Lower.Arm.{side}": 1.0},
                   group="Accents", subsurf=1)
        b.add_gem(f"Arm.{side}.ForearmGem", tuple(mid2 + Vector((sx * 0.05, -0.09, 0.02))), 0.032,
                  direction=(sx * 0.4, -0.75, 0.52), material="翡翠 · Emerald", sides=8,
                  weights={f"Lower.Arm.{side}": 1.0}, group="Accents", bezel_minor=0.12)
        # wrist gap ring + fist
        wcuff = torus(a2, 0.088, 0.015, axis=(a2 - a1).normalized(), major_seg=18, minor_seg=6)
        b.add_part(f"Arm.{side}.WristCuff", wcuff, "太阳金 · Gold", weights={f"Hand.{side}": 1.0}, group="Accents", subsurf=1)
        fist_c = a3 + Vector((sx * 0.005, -0.02, -0.015))
        b.add_part(f"Arm.{side}.Fist", quad_sphere(tuple(fist_c), (0.126, 0.132, 0.118), n=3), "玄武 · Basalt",
                   weights={f"Hand.{side}": 1.0}, group="Limbs", subsurf=1)
        for ki, (ox, oz) in enumerate(((-0.075, 0.012), (-0.026, 0.022), (0.026, 0.022), (0.075, 0.012))):
            kn = quad_sphere((fist_c.x + ox, fist_c.y - 0.105, fist_c.z + oz), (0.030, 0.042, 0.038), n=2)
            b.add_part(f"Arm.{side}.Knuckle{ki}", kn, "珍珠 · Pearl", weights={f"Hand.{side}": 1.0},
                       group="Limbs", subsurf=1)
        b.add_gem(f"Arm.{side}.FistGem", tuple(fist_c + Vector((sx * 0.075, -0.055, 0.07))), 0.032,
                  direction=(sx * 0.55, -0.55, 0.63), material="翡翠 · Emerald", sides=8,
                  weights={f"Hand.{side}": 1.0}, group="Accents", bezel_minor=0.12)

    # ------------------------------------------------------------------ legs (floating segments)
    for side, sx, leg in (("L", 1.0, LEG_L), ("R", -1.0, _mirror(LEG_L))):
        l0, l1, l2, l3 = (Vector(p) for p in leg)
        b.add_part(f"Leg.{side}.HipOrb", quad_sphere(tuple(l0), (0.098, 0.098, 0.098), n=3), "玄武 · Basalt",
                   weights={f"Upper.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        hring = torus(l0, 0.110, 0.013, axis=(0.2, 0.0, 0.98), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.{side}.HipRing", hring, "太阳金 · Gold", weights={f"Upper.Leg.{side}": 1.0},
                   group="Accents", subsurf=1)
        mid1 = l0.lerp(l1, 0.62)
        b.add_part(f"Leg.{side}.ThighChunk", _oriented_ellipsoid(mid1, (0.082, 0.085, 0.050), l0, l1, n=3),
                   "石墨 · Graphite", weights={f"Upper.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        mid2 = l1.lerp(l2, 0.50)
        b.add_part(f"Leg.{side}.ShinChunk", _oriented_ellipsoid(mid2, (0.100, 0.108, 0.058), l1, l2, n=3, stretch=1.05),
                   "玄武 · Basalt", weights={f"Lower.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        sring = torus(mid2, 0.108, 0.013, axis=(l2 - l1).normalized(), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.{side}.ShinBand", sring, "太阳金 · Gold", weights={f"Lower.Leg.{side}": 1.0},
                   group="Accents", subsurf=1)
        b.add_gem(f"Leg.{side}.ShinGem", tuple(mid2 + Vector((sx * 0.05, -0.085, 0.0))), 0.028,
                  direction=(sx * 0.45, -0.72, 0.52), material="翡翠 · Emerald", sides=8,
                  weights={f"Lower.Leg.{side}": 1.0}, group="Accents", bezel_minor=0.13)
        # hovering foot slab + pearl toe plate + gold cuff
        fc = Vector((l3.x, l3.y - 0.035, 0.105))
        b.add_part(f"Leg.{side}.Foot", quad_sphere(tuple(fc), (0.120, 0.175, 0.070), n=3), "玄武 · Basalt",
                   weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        b.add_part(f"Leg.{side}.ToePlate", quad_sphere((fc.x, fc.y - 0.135, fc.z - 0.005), (0.095, 0.075, 0.062), n=3),
                   "珍珠 · Pearl", weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)
        fcuff = torus((l2.x, l2.y, l2.z - 0.01), 0.082, 0.014, axis=(0, 0.15, 0.99), major_seg=18, minor_seg=6)
        b.add_part(f"Leg.{side}.AnkleCuff", fcuff, "太阳金 · Gold", weights={f"Foot.Leg.{side}": 1.0},
                   group="Accents", subsurf=1)
        b.add_gem(f"Leg.{side}.FootGem", tuple(fc + Vector((0, -0.04, 0.075))), 0.030, direction=(0, -0.35, 0.94),
                  material="翡翠 · Emerald", sides=8, weights={f"Foot.Leg.{side}": 1.0}, group="Accents", bezel_minor=0.13)

    # ------------------------------------------------------------------ orbiting shards
    for i, (pos, size, mk) in enumerate(SHARDS):
        bn = {f"Shard.{i + 1:02d}": 1.0}
        c = Vector(pos)
        d = (c - CORE_C).normalized()
        # elongated faceted crystal pointing outward
        b.add_gem(f"Shard.{i + 1:02d}.Crystal", tuple(c), size, direction=d, material=mk, sides=6,
                  table=0.42, crown=0.55, pavilion=1.25, weights=bn, group="Accents", bezel=False)
        ring = torus(tuple(c - d * size * 0.05), size * 0.62, size * 0.10, axis=d, major_seg=16, minor_seg=6)
        b.add_part(f"Shard.{i + 1:02d}.Band", ring, "太阳金 · Gold", weights=bn, group="Accents", subsurf=1)
        # small glow rune dot
        b.add_part(f"Shard.{i + 1:02d}.Glow", quad_sphere(tuple(c + d * size * 0.9), (size * 0.16,) * 3, n=2),
                   "翠光 · RuneEmerald", weights=bn, group="Accents", subsurf=1)
