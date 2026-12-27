# -*- coding: utf-8 -*-
"""用 Blender 建模真新镇建筑与道具并导出 GLB。

用法：
  blender --background --python tools/blender_pallet_models.py

模型坐标：Blender Z 向上，正面朝 -Y（导出 glTF 后在 Godot 中正面朝 +Z）。
"""
import math
import os

import bpy
from mathutils import Vector

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_BUILDINGS = os.path.join(GAME, "assets", "models_gl", "buildings")
OUT_PROPS = os.path.join(GAME, "assets", "models_gl", "props")
os.makedirs(OUT_BUILDINGS, exist_ok=True)
os.makedirs(OUT_PROPS, exist_ok=True)

_MATS = {}


def reset_scene():
    global _MATS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS = {}


def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, color, rough=0.82, metal=0.0, emission=0.0):
    if name in _MATS:
        return _MATS[name]
    lin = tuple(_srgb_to_linear(max(0.0, min(1.0, float(c)))) for c in color[:3])
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (lin[0], lin[1], lin[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission > 0.0:
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (lin[0], lin[1], lin[2], 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission
    _MATS[name] = m
    return m


def M():
    return {
        "stucco": mat("stucco", (0.93, 0.89, 0.78)),
        "stucco_warm": mat("stucco_warm", (0.94, 0.82, 0.64)),
        "stucco_cool": mat("stucco_cool", (0.84, 0.88, 0.90)),
        "wood": mat("wood", (0.55, 0.36, 0.22)),
        "wood_light": mat("wood_light", (0.70, 0.52, 0.34)),
        "wood_dark": mat("wood_dark", (0.30, 0.20, 0.14)),
        "barn_red": mat("barn_red", (0.58, 0.22, 0.16)),
        "boat_blue": mat("boat_blue", (0.26, 0.42, 0.46)),
        "stone": mat("stone", (0.62, 0.60, 0.55), 0.9),
        "stone_dark": mat("stone_dark", (0.44, 0.43, 0.39), 0.92),
        "roof_red": mat("roof_red", (0.70, 0.28, 0.18)),
        "roof_blue": mat("roof_blue", (0.33, 0.45, 0.49)),
        "roof_purple": mat("roof_purple", (0.45, 0.44, 0.55)),
        "roof_brown": mat("roof_brown", (0.40, 0.27, 0.18)),
        "roof_red_dark": mat("roof_red_dark", (0.50, 0.17, 0.11)),
        "roof_blue_dark": mat("roof_blue_dark", (0.21, 0.31, 0.35)),
        "roof_purple_dark": mat("roof_purple_dark", (0.31, 0.30, 0.40)),
        "roof_brown_dark": mat("roof_brown_dark", (0.26, 0.17, 0.10)),
        "gutter": mat("gutter", (0.18, 0.15, 0.12), 0.6, 0.3),
        "glass": mat("glass", (0.08, 0.16, 0.24), 0.2, 0.1),
        "brass": mat("brass", (0.74, 0.57, 0.25), 0.35, 0.6),
        "iron": mat("iron", (0.14, 0.15, 0.16), 0.5, 0.5),
        "shutter_green": mat("shutter_green", (0.24, 0.42, 0.30)),
        "shutter_teal": mat("shutter_teal", (0.22, 0.40, 0.44)),
        "shutter_red": mat("shutter_red", (0.48, 0.24, 0.20)),
        "canvas_red": mat("canvas_red", (0.72, 0.25, 0.22)),
        "canvas_cream": mat("canvas_cream", (0.92, 0.86, 0.72)),
        "flower_red": mat("flower_red", (0.85, 0.2, 0.22)),
        "flower_yel": mat("flower_yel", (0.95, 0.78, 0.2)),
        "flower_white": mat("flower_white", (0.95, 0.93, 0.88)),
        "leaf": mat("leaf", (0.24, 0.55, 0.28)),
        "soil": mat("soil", (0.28, 0.20, 0.14), 0.95),
        "hay": mat("hay", (0.82, 0.68, 0.28)),
        "lamp_glow": mat("lamp_glow", (1.0, 0.82, 0.45), 0.3, 0.0, 1.6),
        "sign_paper": mat("sign_paper", (0.93, 0.90, 0.82)),
        "rope": mat("rope", (0.72, 0.62, 0.42), 0.95),
    }


def _finish(ob, material, bevel_w=0.03, segments=1):
    if material is not None:
        ob.data.materials.append(material)
    if bevel_w > 0.0:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel_w
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(40)
    return ob


def box(name, size, loc, material, rot=(0.0, 0.0, 0.0), bevel=0.03, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = Vector(size)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = min(bevel, min(size) * 0.25) if bevel > 0 else 0.0
    _finish(ob, material, b)
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def cyl(name, radius, depth, loc, material, rot=(0.0, 0.0, 0.0), verts=12, bevel=0.02, r2=None, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=(radius if r2 is None else r2),
                                    depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    _finish(ob, material, bevel)
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def sphere(name, radius, loc, material, scale=(1.0, 1.0, 1.0), segments=12, rings=8, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = Vector(scale)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _finish(ob, material, 0.0)
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def torus(name, major, minor, loc, material, rot=(0.0, 0.0, 0.0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=16, minor_segments=8,
                                     location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    _finish(ob, material, 0.0)
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def mesh_obj(name, verts, faces, material, bevel_w=0.025):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)
    return _finish(ob, material, bevel_w)


def slab_between(name, x0, x1, y1, z1, y2, z2, thick, material, bevel=0.025):
    verts = [
        (x0, y1, z1), (x1, y1, z1), (x1, y2, z2), (x0, y2, z2),
        (x0, y1, z1 - thick), (x1, y1, z1 - thick), (x1, y2, z2 - thick), (x0, y2, z2 - thick),
    ]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
    return mesh_obj(name, verts, faces, material, bevel)


def polygon_prism_x(name, x_out, x_in, pts_yz, material, bevel=0.02):
    n = len(pts_yz)
    verts = [(x_out, y, z) for (y, z) in pts_yz] + [(x_in, y, z) for (y, z) in pts_yz]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return mesh_obj(name, verts, faces, material, bevel)


def gable_roof(name, w, d, wall_h, roof_h, m_roof, m_wall, m_trim, ox=0.55, oy=0.55, m_tile=None):
    gutter = mat("gutter", (0.18, 0.15, 0.12), 0.6, 0.3)
    tile_mat = m_tile or m_roof
    for s in (-1, 1):
        ye = s * (d * 0.5 + oy)
        ze = wall_h - 0.04
        zr = wall_h + roof_h
        slab_between("%s_slope_%d" % (name, s), -(w * 0.5 + ox), (w * 0.5 + ox), ye, ze, 0.0, zr, 0.16, m_roof)
        box("%s_fascia_%d" % (name, s), (w + ox * 2.0, 0.12, 0.14), (0.0, ye, wall_h - 0.08), m_trim, bevel=0.02)
        box("%s_gutter_%d" % (name, s), (w + ox * 2.0 + 0.1, 0.13, 0.11), (0.0, ye + s * 0.03, wall_h - 0.17), gutter, bevel=0.02)
        # 屋面瓦垄
        for k in range(1, 7):
            t = k / 7.0
            t0 = max(0.02, t - 0.028)
            t1 = min(0.98, t + 0.028)
            y0 = s * (d * 0.5 + oy) * (1.0 - t0)
            z0 = ze + roof_h * t0 + 0.025
            y1 = s * (d * 0.5 + oy) * (1.0 - t1)
            z1 = ze + roof_h * t1 + 0.025
            slab_between("%s_tile_%d_%d" % (name, s, k), -(w * 0.5 + ox - 0.08), (w * 0.5 + ox - 0.08),
                         y0, z0, y1, z1, 0.055, tile_mat, 0.008)
    # 落水管
    for sx in (-1, 1):
        box("%s_downspout" % name, (0.075, 0.075, wall_h - 0.28), (sx * (w * 0.5 + ox - 0.14), -(d * 0.5 + oy - 0.02), 0.14 + (wall_h - 0.28) * 0.5),
            gutter, bevel=0.012)
    for sx in (-1, 1):
        x_out = sx * (w * 0.5 - 0.01)
        x_in = sx * (w * 0.5 - 0.24)
        pts = [(-d * 0.5, wall_h), (d * 0.5, wall_h), (0.0, wall_h + roof_h * 0.97)]
        polygon_prism_x("%s_gable_%d" % (name, sx), x_out, x_in, pts, m_wall, 0.015)
    cyl(name + "_ridge", 0.11, w + ox * 2.0 + 0.12, (0.0, 0.0, wall_h + roof_h + 0.02), m_roof,
        rot=(0.0, math.radians(90.0), 0.0), verts=10, bevel=0.0)


def hip_roof(name, w, d, wall_h, roof_h, m_roof, m_trim, ox=0.55, oy=0.55):
    x0, x1 = -(w * 0.5 + ox), (w * 0.5 + ox)
    y0, y1 = -(d * 0.5 + oy), (d * 0.5 + oy)
    z0, z1 = wall_h - 0.04, wall_h + roof_h
    rh = max(0.35, (w - d) * 0.5)
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (-rh, 0.0, z1), (rh, 0.0, z1)]
    faces = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)]
    mesh_obj(name + "_hip", verts, faces, m_roof, 0.03)
    cyl(name + "_ridge", 0.12, rh * 2.0 + 0.2, (0.0, 0.0, z1 + 0.02), m_roof,
        rot=(0.0, math.radians(90.0), 0.0), verts=10, bevel=0.0)
    box(name + "_fascia_f", (w + ox * 2.0, 0.12, 0.14), (0.0, y0, wall_h - 0.08), m_trim, bevel=0.02)
    box(name + "_fascia_b", (w + ox * 2.0, 0.12, 0.14), (0.0, y1, wall_h - 0.08), m_trim, bevel=0.02)
    box(name + "_fascia_l", (0.12, d + oy * 2.0, 0.14), (x0, 0.0, wall_h - 0.08), m_trim, bevel=0.02)
    box(name + "_fascia_r", (0.12, d + oy * 2.0, 0.14), (x1, 0.0, wall_h - 0.08), m_trim, bevel=0.02)


def gambrel_roof(name, w, d, wall_h, roof_h, m_roof, m_wall, m_trim, ox=0.55, oy=0.42, m_tile=None):
    half = d * 0.5
    tile_mat = m_tile or m_roof
    for s in (-1, 1):
        ye = s * (half + oy)
        ze = wall_h - 0.04
        ym = s * half * 0.56
        zm = wall_h + roof_h * 0.60
        zr = wall_h + roof_h
        slab_between("%s_low_%d" % (name, s), -(w * 0.5 + ox), (w * 0.5 + ox), ye, ze, ym, zm, 0.16, m_roof)
        slab_between("%s_up_%d" % (name, s), -(w * 0.5 + ox), (w * 0.5 + ox), ym, zm, 0.0, zr, 0.16, m_roof)
        box("%s_fascia_%d" % (name, s), (w + ox * 2.0, 0.12, 0.14), (0.0, ye, wall_h - 0.08), m_trim, bevel=0.02)
        for k in range(1, 5):
            t = k / 5.0
            t0 = max(0.02, t - 0.04)
            t1 = min(0.98, t + 0.04)
            y0 = ye * (1.0 - t0)
            z0 = ze + (zm - ze) * t0 + 0.025
            y1 = ye * (1.0 - t1)
            z1 = ze + (zm - ze) * t1 + 0.025
            slab_between("%s_tilelow_%d_%d" % (name, s, k), -(w * 0.5 + ox - 0.08), (w * 0.5 + ox - 0.08),
                         y0, z0, y1, z1, 0.055, tile_mat, 0.008)
        for k in range(1, 4):
            t = k / 4.0
            t0 = max(0.02, t - 0.045)
            t1 = min(0.98, t + 0.045)
            y0 = ym * (1.0 - t0)
            z0 = zm + (zr - zm) * t0 + 0.025
            y1 = ym * (1.0 - t1)
            z1 = zm + (zr - zm) * t1 + 0.025
            slab_between("%s_tileup_%d_%d" % (name, s, k), -(w * 0.5 + ox - 0.08), (w * 0.5 + ox - 0.08),
                         y0, z0, y1, z1, 0.055, tile_mat, 0.008)
    pts = [(-half, wall_h), (half, wall_h), (half * 0.56, wall_h + roof_h * 0.60),
           (0.0, wall_h + roof_h), (-half * 0.56, wall_h + roof_h * 0.60)]
    for sx in (-1, 1):
        polygon_prism_x("%s_gable_%d" % (name, sx), sx * (w * 0.5 - 0.01), sx * (w * 0.5 - 0.22), pts, m_wall, 0.015)
    cyl(name + "_ridge", 0.12, w + ox * 2.0 + 0.12, (0.0, 0.0, wall_h + roof_h + 0.02), m_roof,
        rot=(0.0, math.radians(90.0), 0.0), verts=10, bevel=0.0)


def wall_xform(side, width, depth):
    if side == "front":
        return Vector((0.0, -depth * 0.5, 0.0)), 0.0
    if side == "back":
        return Vector((0.0, depth * 0.5, 0.0)), math.pi
    if side == "left":
        return Vector((-width * 0.5, 0.0, 0.0)), -math.pi * 0.5
    return Vector((width * 0.5, 0.0, 0.0)), math.pi * 0.5


def wbox(side, width, depth, name, u, z, lx, ly, lz, size, material, bevel=0.025, extra_rot_y=0.0):
    origin, rot = wall_xform(side, width, depth)
    v = Vector((u + lx, ly, z + lz))
    cr, sr = math.cos(rot), math.sin(rot)
    wx = origin.x + v.x * cr - v.y * sr
    wy = origin.y + v.x * sr + v.y * cr
    wz = origin.z + v.z
    return box(name, size, (wx, wy, wz), material, rot=(0.0, extra_rot_y, rot), bevel=bevel)


def add_window(side, width, depth, u, z, mats, ww=1.0, wh=0.95, shutter_mat=None, flower_box=False):
    wbox(side, width, depth, "win_frame", u, z, 0.0, -0.04, 0.0, (ww + 0.18, 0.12, wh + 0.18), mats["wood_dark"])
    wbox(side, width, depth, "win_glass", u, z, 0.0, -0.10, 0.0, (ww, 0.06, wh), mats["glass"], bevel=0.0)
    wbox(side, width, depth, "win_mv", u, z, 0.0, -0.13, 0.0, (0.055, 0.06, wh), mats["wood_dark"], bevel=0.01)
    wbox(side, width, depth, "win_mh", u, z, 0.0, -0.13, 0.02, (ww, 0.06, 0.055), mats["wood_dark"], bevel=0.01)
    wbox(side, width, depth, "win_sill", u, z, 0.0, -0.10, -wh * 0.5 - 0.09, (ww + 0.32, 0.20, 0.10), mats["stone"])
    if shutter_mat is not None:
        wbox(side, width, depth, "shutter_l", u, z, -(ww * 0.5 + 0.20), -0.06, 0.0, (0.24, 0.07, wh + 0.10), shutter_mat)
        wbox(side, width, depth, "shutter_r", u, z, (ww * 0.5 + 0.20), -0.06, 0.0, (0.24, 0.07, wh + 0.10), shutter_mat)
    if flower_box:
        wbox(side, width, depth, "fbox", u, z, 0.0, -0.20, -wh * 0.5 - 0.27, (ww + 0.24, 0.26, 0.20), mats["wood"])
        wbox(side, width, depth, "fbox_soil", u, z, 0.0, -0.20, -wh * 0.5 - 0.16, (ww + 0.08, 0.18, 0.05), mats["soil"], bevel=0.0)
        for k, fx in enumerate((-0.32, 0.0, 0.32)):
            wbox(side, width, depth, "fbox_leaf", u, z, fx, -0.20, -wh * 0.5 - 0.11, (0.18, 0.16, 0.10), mats["leaf"], bevel=0.02)
            fm = mats["flower_red"] if k != 1 else mats["flower_yel"]
            origin, rot = wall_xform(side, width, depth)
            v = Vector((u + fx, -0.21, z - wh * 0.5 - 0.02))
            cr, sr = math.cos(rot), math.sin(rot)
            sphere("fbox_flower", 0.095, (origin.x + v.x * cr - v.y * sr, origin.y + v.x * sr + v.y * cr, v.z), fm, segments=8, rings=6)


def add_door(side, width, depth, u, z, mats, panel_mat=None, frame_mat=None, double=False, step_mat=None):
    panel = panel_mat or mats["wood"]
    frame = frame_mat or mats["wood_dark"]
    step = step_mat or mats["stone"]
    dw = 1.08 if not double else 1.92
    wbox(side, width, depth, "door_frame", u, z, 0.0, -0.04, 0.0, (dw + 0.28, 0.14, 2.10), frame)
    if double:
        for sx in (-0.48, 0.48):
            wbox(side, width, depth, "door_panel", u, z, sx, -0.10, 0.0, (0.90, 0.10, 1.88), panel)
            wbox(side, width, depth, "door_brace", u, z, sx, -0.16, 0.0, (0.78, 0.04, 0.08), frame, bevel=0.01)
            wbox(side, width, depth, "door_knob", u, z, sx * 0.35, -0.17, 0.0, (0.08, 0.08, 0.08), mats["brass"], bevel=0.0)
    else:
        wbox(side, width, depth, "door_panel", u, z, 0.0, -0.10, 0.0, (1.04, 0.10, 1.88), panel)
        for pz in (-0.55, 0.15, 0.62):
            wbox(side, width, depth, "door_brace", u, z, 0.0, -0.16, pz, (0.82, 0.04, 0.10), frame, bevel=0.01)
        wbox(side, width, depth, "door_knob", u, z, 0.36, -0.17, 0.0, (0.085, 0.085, 0.085), mats["brass"], bevel=0.0)
    wbox(side, width, depth, "door_lintel", u, z, 0.0, -0.06, 1.10, (dw + 0.42, 0.18, 0.16), frame)
    wbox(side, width, depth, "door_step", u, z, 0.0, -0.32, -1.02, (dw + 0.42, 0.56, 0.16), step)
    wbox(side, width, depth, "door_step2", u, z, 0.0, -0.22, -1.15, (dw + 0.16, 0.34, 0.10), step)


def add_chimney(x, y, base_z, mats, h=1.9, w=0.62):
    box("chimney", (w, w, h), (x, y, base_z + h * 0.5), mats["stone"], bevel=0.04)
    box("chimney_cap", (w + 0.18, w + 0.18, 0.14), (x, y, base_z + h + 0.04), mats["stone_dark"], bevel=0.03)
    box("chimney_flue", (w * 0.45, w * 0.45, 0.16), (x, y, base_z + h + 0.16), mats["stone_dark"], bevel=0.02)


def add_timber(w, d, wall_h, mats, mid_band=False):
    for sz in (-1.0, 1.0):
        y = sz * (d * 0.5 + 0.035)
        for sx in (-1.0, 1.0):
            box("timber_post", (0.17, 0.08, wall_h - 0.40), (sx * (w * 0.5 - 0.09), y, 0.40 + (wall_h - 0.40) * 0.5), mats["wood_dark"], bevel=0.015)
        box("timber_top", (w, 0.16, 0.10), (0.0, y, wall_h - 0.10), mats["wood_dark"], bevel=0.015)
        box("timber_bottom", (w, 0.10, 0.08), (0.0, y, 0.52), mats["wood_dark"], bevel=0.015)
        if mid_band:
            box("timber_mid", (w, 0.10, 0.09), (0.0, y, 1.45), mats["wood_dark"], bevel=0.015)
    for sx in (-1.0, 1.0):
        x = sx * (w * 0.5 + 0.035)
        box("timber_side", (0.08, 0.17, wall_h - 0.40), (x, 0.0, 0.40 + (wall_h - 0.40) * 0.5), mats["wood_dark"], bevel=0.015)


def build_house_a(mats):
    w, d, wall_h, roof_h = 10.0, 7.0, 3.0, 2.1
    box("foundation", (w + 0.16, d + 0.16, 0.42), (0.0, 0.0, 0.21), mats["stone"], bevel=0.04)
    box("base_trim", (w + 0.04, d + 0.04, 0.12), (0.0, 0.0, 0.48), mats["stone_dark"], bevel=0.02)
    box("wall", (w, wall_h - 0.42, d), (0.0, 0.0, 0.42 + (wall_h - 0.42) * 0.5), mats["stucco"], bevel=0.03)
    add_timber(w, d, wall_h, mats, mid_band=True)
    gable_roof("roof", w, d, wall_h, roof_h, mats["roof_red"], mats["stucco"], mats["wood_dark"], m_tile=mats["roof_red_dark"])
    add_chimney(2.9, 1.4, wall_h + roof_h * 0.48, mats, h=1.75)
    add_door("front", w, d, 0.0, 1.38, mats)
    add_door("back", w, d, 0.0, 1.38, mats)
    box("rear_awning", (2.1, 0.8, 0.09), (0.0, d * 0.5 + 0.36, 2.60), mats["roof_red"], rot=(math.radians(12.0), 0.0, 0.0))
    # 门廊小遮阳棚
    box("porch_awning", (2.3, 0.95, 0.10), (0.0, -d * 0.5 - 0.42, 2.62), mats["roof_red"], rot=(math.radians(-12.0), 0.0, 0.0))
    for sx in (-0.95, 0.95):
        box("porch_post", (0.10, 0.10, 2.25), (sx, -d * 0.5 - 0.62, 1.15), mats["wood_dark"], bevel=0.015)
    add_window("front", w, d, -3.15, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
    add_window("front", w, d, 3.15, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
    for side in ("left", "right"):
        add_window(side, w, d, -1.65, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
        add_window(side, w, d, 1.65, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=False)
    add_window("back", w, d, -3.0, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
    add_window("back", w, d, 3.0, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
    for sx in (-1, 1):
        origin, rot = wall_xform("front", w, d)
        wbox("front", w, d, "attic_vent", sx * 3.2, 3.55, 0.0, -0.07, 0.0, (0.55, 0.08, 0.42), mats["wood_dark"])


def build_house_b(mats):
    w, d, wall_h, roof_h = 9.0, 7.0, 3.0, 2.2
    box("foundation", (w + 0.16, d + 0.16, 0.42), (0.0, 0.0, 0.21), mats["stone"], bevel=0.04)
    box("base_trim", (w + 0.04, d + 0.04, 0.12), (0.0, 0.0, 0.48), mats["stone_dark"], bevel=0.02)
    box("wall", (w, wall_h - 0.42, d), (0.0, 0.0, 0.42 + (wall_h - 0.42) * 0.5), mats["stucco_cool"], bevel=0.03)
    add_timber(w, d, wall_h, mats, mid_band=True)
    gable_roof("roof", w, d, wall_h, roof_h, mats["roof_blue"], mats["stucco_cool"], mats["wood_dark"], m_tile=mats["roof_blue_dark"])
    add_chimney(-2.6, 1.5, wall_h + roof_h * 0.48, mats, h=1.8)
    add_door("back", w, d, 0.0, 1.38, mats, panel_mat=mats["shutter_teal"])
    box("rear_awning", (2.1, 0.8, 0.09), (0.0, d * 0.5 + 0.36, 2.60), mats["roof_blue"], rot=(math.radians(12.0), 0.0, 0.0))
    # 前廊/veranda
    porch_y = -d * 0.5 - 0.72
    box("veranda_floor", (w - 0.4, 1.25, 0.16), (0.0, porch_y, 0.18), mats["stone"], bevel=0.03)
    box("veranda_step", (2.4, 0.45, 0.12), (0.0, porch_y - 0.82, 0.10), mats["stone_dark"], bevel=0.02)
    for sx in (-3.4, 0.0, 3.4):
        box("veranda_post", (0.14, 0.14, 2.45), (sx, porch_y - 0.35, 1.32), mats["wood_dark"], bevel=0.02)
    slab_between("veranda_roof", -(w * 0.5 + 0.15), (w * 0.5 + 0.15),
                 porch_y - 0.75, 2.48, -d * 0.5 + 0.1, 2.95, 0.12, mats["roof_blue"])
    box("veranda_beam", (w + 0.2, 0.14, 0.16), (0.0, porch_y - 0.35, 2.42), mats["wood_dark"], bevel=0.02)
    add_door("front", w, d, 0.0, 1.38, mats, panel_mat=mats["shutter_teal"])
    add_window("front", w, d, -2.7, 1.78, mats, shutter_mat=mats["shutter_teal"], flower_box=True)
    add_window("front", w, d, 2.7, 1.78, mats, shutter_mat=mats["shutter_teal"], flower_box=True)
    for side in ("left", "right"):
        add_window(side, w, d, -1.55, 1.78, mats, shutter_mat=mats["shutter_teal"])
        add_window(side, w, d, 1.55, 1.78, mats, shutter_mat=mats["shutter_teal"])
        # 山墙圆窗
        origin, rot = wall_xform(side, w, d)
        v = Vector((0.0, -0.07, wall_h + roof_h * 0.42))
        cr, sr = math.cos(rot), math.sin(rot)
        pos = (origin.x + v.x * cr - v.y * sr, origin.y + v.x * sr + v.y * cr, v.z)
        cyl("attic_window_frame", 0.38, 0.10, pos, mats["wood_dark"], rot=(math.radians(90.0), 0.0, rot), verts=16, bevel=0.01)
        cyl("attic_window", 0.29, 0.12, (pos[0], pos[1], pos[2]), mats["glass"], rot=(math.radians(90.0), 0.0, rot), verts=16, bevel=0.0)
    add_window("back", w, d, -2.7, 1.78, mats, shutter_mat=mats["shutter_teal"], flower_box=True)
    add_window("back", w, d, 2.7, 1.78, mats, shutter_mat=mats["shutter_teal"], flower_box=True)


def build_house_c(mats):
    w, d, wall_h, roof_h = 9.0, 6.5, 3.05, 2.25
    box("foundation", (w + 0.16, d + 0.16, 0.42), (0.0, 0.0, 0.21), mats["stone"], bevel=0.04)
    box("base_trim", (w + 0.04, d + 0.04, 0.12), (0.0, 0.0, 0.48), mats["stone_dark"], bevel=0.02)
    box("wall", (w, wall_h - 0.42, d), (0.0, 0.0, 0.42 + (wall_h - 0.42) * 0.5), mats["stucco_warm"], bevel=0.03)
    add_timber(w, d, wall_h, mats, mid_band=True)
    # 正面斜撑木构
    for sx in (-1.0, 1.0):
        box("brace", (0.10, 0.08, 1.35), (sx * 2.9, -d * 0.5 - 0.045, 1.55), mats["wood_dark"],
            rot=(0.0, math.radians(sx * 28.0), 0.0), bevel=0.015)
    gable_roof("roof", w, d, wall_h, roof_h, mats["roof_purple"], mats["stucco_warm"], mats["wood_dark"], m_tile=mats["roof_purple_dark"])
    add_chimney(2.5, 1.2, wall_h + roof_h * 0.46, mats, h=1.75)
    add_door("front", w, d, 1.2, 1.38, mats, panel_mat=mats["wood_light"])
    add_door("back", w, d, 0.0, 1.38, mats, panel_mat=mats["wood_light"])
    box("rear_awning", (2.1, 0.8, 0.09), (0.0, d * 0.5 + 0.36, 2.60), mats["roof_purple"], rot=(math.radians(12.0), 0.0, 0.0))
    # 小门廊
    box("porch_roof", (2.0, 0.85, 0.10), (1.2, -d * 0.5 - 0.38, 2.58), mats["roof_purple"], rot=(math.radians(-12.0), 0.0, 0.0))
    for sx in (-0.72, 0.72):
        box("porch_post", (0.10, 0.10, 2.2), (1.2 + sx, -d * 0.5 - 0.55, 1.15), mats["wood_dark"], bevel=0.015)
    add_window("front", w, d, -2.1, 1.78, mats, shutter_mat=mats["shutter_red"], flower_box=True)
    add_window("front", w, d, 3.0, 1.78, mats, shutter_mat=mats["shutter_red"], flower_box=False)
    for side in ("left", "right"):
        add_window(side, w, d, -1.35, 1.78, mats, shutter_mat=mats["shutter_red"])
        add_window(side, w, d, 1.35, 1.78, mats, shutter_mat=mats["shutter_red"], flower_box=True)
        # 山墙木构装饰
        origin, rot = wall_xform(side, w, d)
        for sy in (-1.4, 1.4):
            v = Vector((sy, -0.07, wall_h + roof_h * 0.38))
            cr, sr = math.cos(rot), math.sin(rot)
            pos = (origin.x + v.x * cr - v.y * sr, origin.y + v.x * sr + v.y * cr, v.z)
            box("gable_beam", (0.10, 0.08, 1.15), pos, mats["wood_dark"],
                rot=(0.0, math.radians(28.0 if sy < 0 else -28.0), rot), bevel=0.015)
    add_window("back", w, d, -2.6, 1.78, mats, shutter_mat=mats["shutter_red"], flower_box=True)
    add_window("back", w, d, 2.6, 1.78, mats, shutter_mat=mats["shutter_red"], flower_box=True)


def build_shop(mats):
    w, d, wall_h, roof_h = 11.0, 8.0, 4.0, 2.0
    box("foundation", (w + 0.16, d + 0.16, 0.42), (0.0, 0.0, 0.21), mats["stone"], bevel=0.04)
    box("base_trim", (w + 0.04, d + 0.04, 0.12), (0.0, 0.0, 0.48), mats["stone_dark"], bevel=0.02)
    box("wall", (w, wall_h - 0.42, d), (0.0, 0.0, 0.42 + (wall_h - 0.42) * 0.5), mats["stucco_warm"], bevel=0.03)
    add_timber(w, d, wall_h, mats)
    gable_roof("roof", w, d, wall_h, roof_h, mats["roof_red"], mats["stucco_warm"], mats["wood_dark"], m_tile=mats["roof_red_dark"])
    add_chimney(-3.6, 1.6, wall_h + roof_h * 0.45, mats, h=1.8)
    # 底层大橱窗 + 门
    add_door("front", w, d, 2.0, 1.38, mats, panel_mat=mats["wood"], double=True)
    add_door("back", w, d, 0.0, 1.38, mats, panel_mat=mats["wood"])
    box("rear_awning", (2.4, 0.9, 0.09), (0.0, d * 0.5 + 0.4, 2.75), mats["roof_red"], rot=(math.radians(12.0), 0.0, 0.0))
    # 大橱窗
    wbox("front", w, d, "shop_frame", -1.6, 1.72, 0.0, -0.05, 0.0, (4.6, 0.16, 1.75), mats["wood_dark"])
    wbox("front", w, d, "shop_glass", -1.6, 1.72, 0.0, -0.14, 0.0, (4.2, 0.06, 1.38), mats["glass"], bevel=0.0)
    for lx in (-1.05, 0.0, 1.05):
        wbox("front", w, d, "shop_mullion", -1.6, 1.72, lx, -0.17, 0.0, (0.08, 0.06, 1.38), mats["wood_dark"], bevel=0.01)
    wbox("front", w, d, "shop_sill", -1.6, 1.72, 0.0, -0.16, -0.84, (4.7, 0.24, 0.14), mats["stone"])
    # 条纹遮阳棚
    aw_z = 2.75
    for i in range(9):
        sx = -4.35 + i * 1.08
        m = mats["canvas_red"] if i % 2 == 0 else mats["canvas_cream"]
        box("awning_stripe", (1.04, 1.55, 0.09), (sx, -d * 0.5 - 0.68, aw_z), m, rot=(math.radians(-18.0), 0.0, 0.0), bevel=0.015)
    box("awning_beam", (9.9, 0.12, 0.12), (0.0, -d * 0.5 - 1.34, aw_z - 0.33), mats["wood_dark"], bevel=0.015)
    for sx in (-4.8, 4.8):
        box("awning_post", (0.10, 0.10, 2.55), (sx, -d * 0.5 - 1.30, 1.28), mats["wood_dark"], bevel=0.015)
    # 店招
    box("shop_sign_board", (4.6, 0.14, 0.95), (0.0, -d * 0.5 - 0.12, 3.45), mats["wood_light"], bevel=0.04)
    box("shop_sign_frame_t", (4.8, 0.16, 0.12), (0.0, -d * 0.5 - 0.15, 3.97), mats["wood_dark"], bevel=0.02)
    box("shop_sign_frame_b", (4.8, 0.16, 0.12), (0.0, -d * 0.5 - 0.15, 2.93), mats["wood_dark"], bevel=0.02)
    # 招牌图案：叶片/包裹
    box("sign_leaf_a", (0.55, 0.08, 0.28), (-1.45, -d * 0.5 - 0.22, 3.48), mats["leaf"], rot=(0.0, math.radians(35.0), 0.0), bevel=0.02)
    box("sign_leaf_b", (0.55, 0.08, 0.28), (-1.15, -d * 0.5 - 0.22, 3.38), mats["leaf"], rot=(0.0, math.radians(-35.0), 0.0), bevel=0.02)
    box("sign_stripe_a", (0.95, 0.08, 0.16), (0.25, -d * 0.5 - 0.22, 3.48), mats["canvas_red"], bevel=0.02)
    box("sign_stripe_b", (0.95, 0.08, 0.16), (0.25, -d * 0.5 - 0.22, 3.20), mats["wood_dark"], bevel=0.02)
    # 二层窗
    add_window("front", w, d, -3.2, 3.45, mats, ww=0.9, wh=0.85, shutter_mat=mats["shutter_green"])
    add_window("front", w, d, 3.2, 3.45, mats, ww=0.9, wh=0.85, shutter_mat=mats["shutter_green"])
    for side in ("left", "right"):
        add_window(side, w, d, -2.0, 1.78, mats, shutter_mat=mats["shutter_green"])
        add_window(side, w, d, 2.0, 1.78, mats, shutter_mat=mats["shutter_green"])
        add_window(side, w, d, 0.0, 3.4, mats, ww=0.85, wh=0.8, shutter_mat=mats["shutter_green"])
    add_window("back", w, d, -3.2, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
    add_window("back", w, d, 3.2, 1.78, mats, shutter_mat=mats["shutter_green"], flower_box=True)
    add_window("back", w, d, 0.0, 3.4, mats, ww=0.85, wh=0.8, shutter_mat=mats["shutter_green"])


def build_community_hall(mats):
    w, d, wall_h, roof_h = 12.0, 8.0, 3.4, 2.5
    box("foundation", (w + 0.25, d + 0.25, 0.72), (0.0, 0.0, 0.36), mats["stone"], bevel=0.05)
    box("base_trim", (w + 0.08, d + 0.08, 0.14), (0.0, 0.0, 0.78), mats["stone_dark"], bevel=0.02)
    box("wall", (w, wall_h - 0.72, d), (0.0, 0.0, 0.72 + (wall_h - 0.72) * 0.5), mats["stucco_cool"], bevel=0.03)
    add_timber(w, d, wall_h, mats)
    hip_roof("roof", w, d, wall_h, roof_h, mats["roof_blue"], mats["wood_dark"])
    add_door("back", w, d, 0.0, 1.55, mats, panel_mat=mats["wood"], double=True)
    box("rear_awning", (2.8, 0.95, 0.10), (0.0, d * 0.5 + 0.42, 3.25), mats["roof_blue"], rot=(math.radians(12.0), 0.0, 0.0))
    # 前廊：柱子 + 顶 + 台阶
    porch_y = -d * 0.5 - 0.95
    box("porch_floor", (w - 0.6, 1.75, 0.24), (0.0, porch_y + 0.05, 0.52), mats["stone"], bevel=0.04)
    for k in range(3):
        box("porch_step", (5.2 - k * 0.5, 0.42, 0.14), (0.0, porch_y - 0.95 - k * 0.38, 0.40 - k * 0.14), mats["stone"], bevel=0.02)
    for sx in (-4.4, -1.5, 1.5, 4.4):
        box("column_base", (0.52, 0.52, 0.32), (sx, porch_y - 0.55, 0.78), mats["stone"], bevel=0.03)
        cyl("column", 0.19, 2.45, (sx, porch_y - 0.55, 2.16), mats["stucco_cool"], verts=14, bevel=0.02)
        box("column_cap", (0.48, 0.48, 0.18), (sx, porch_y - 0.55, 3.42), mats["stone"], bevel=0.03)
    slab_between("porch_roof", -(w * 0.5 + 0.35), (w * 0.5 + 0.35),
                 porch_y - 1.0, 3.60, -d * 0.5 + 0.25, 4.05, 0.16, mats["roof_blue"])
    box("porch_beam", (w + 0.5, 0.18, 0.22), (0.0, porch_y - 0.55, 3.52), mats["wood_dark"], bevel=0.02)
    # 双开门 + 高窗
    add_door("front", w, d, 0.0, 1.55, mats, panel_mat=mats["wood"], double=True)
    add_window("front", w, d, -4.3, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"])
    add_window("front", w, d, 4.3, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"])
    add_window("front", w, d, -2.4, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"])
    add_window("front", w, d, 2.4, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"])
    for side in ("left", "right"):
        add_window(side, w, d, -2.0, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"])
        add_window(side, w, d, 2.0, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"])
    add_window("back", w, d, -3.3, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"], flower_box=True)
    add_window("back", w, d, 3.3, 2.0, mats, ww=0.95, wh=1.25, shutter_mat=mats["shutter_teal"], flower_box=True)
    # 公告栏
    wbox("front", w, d, "notice_board", -4.3, 1.25, 0.0, -0.16, 0.0, (1.55, 0.12, 1.05), mats["wood_dark"])
    for i, (px, pz) in enumerate([(-0.42, 0.18), (0.25, 0.20), (-0.15, -0.22), (0.45, -0.20)]):
        wbox("front", w, d, "notice_paper", -4.3, 1.25, px, -0.24, pz, (0.42, 0.04, 0.36), mats["sign_paper"], bevel=0.0)
    # 屋顶钟楼
    cup_z = wall_h + roof_h
    box("cupola_base", (2.1, 2.1, 0.95), (0.0, 0.0, cup_z - 0.15), mats["stucco_cool"], bevel=0.03)
    for sx in (-0.75, 0.75):
        for sy in (-0.75, 0.75):
            box("cupola_post", (0.13, 0.13, 1.25), (sx, sy, cup_z + 0.92), mats["wood_dark"], bevel=0.015)
    box("cupola_roof", (2.35, 2.35, 0.18), (0.0, 0.0, cup_z + 1.62), mats["roof_blue"], bevel=0.03)
    for k in range(4):
        a = k * math.pi * 0.25 + math.pi * 0.25
        box("cupola_roof_slope", (1.8, 1.5, 0.12), (0.0, 0.0, cup_z + 1.86), mats["roof_blue"],
            rot=(0.0, 0.0, a), bevel=0.02)
    cyl("bell", 0.34, 0.52, (0.0, 0.0, cup_z + 1.08), mats["brass"], verts=16, bevel=0.02, r2=0.24)
    cyl("spire", 0.05, 1.1, (0.0, 0.0, cup_z + 2.75), mats["iron"], verts=8, bevel=0.0)
    sphere("spire_ball", 0.13, (0.0, 0.0, cup_z + 2.30), mats["brass"], segments=10, rings=6)


def build_barn(mats):
    w, d, wall_h, roof_h = 11.0, 7.0, 3.3, 2.9
    box("foundation", (w + 0.18, d + 0.18, 0.42), (0.0, 0.0, 0.21), mats["stone"], bevel=0.04)
    box("wall", (w, wall_h - 0.42, d), (0.0, 0.0, 0.42 + (wall_h - 0.42) * 0.5), mats["barn_red"], bevel=0.03)
    # 竖向木板压条
    for i in range(14):
        x = -5.1 + i * (10.2 / 13.0)
        box("plank_f", (0.09, 0.06, wall_h - 0.52), (x, -d * 0.5 - 0.035, 0.46 + (wall_h - 0.52) * 0.5), mats["wood_dark"], bevel=0.01)
        box("plank_b", (0.09, 0.06, wall_h - 0.52), (x, d * 0.5 + 0.035, 0.46 + (wall_h - 0.52) * 0.5), mats["wood_dark"], bevel=0.01)
    for i in range(9):
        y = -3.1 + i * (6.2 / 8.0)
        for sx in (-1, 1):
            box("plank_s", (0.06, 0.09, wall_h - 0.52), (sx * (w * 0.5 + 0.035), y, 0.46 + (wall_h - 0.52) * 0.5), mats["wood_dark"], bevel=0.01)
    gambrel_roof("roof", w, d, wall_h, roof_h, mats["roof_brown"], mats["barn_red"], mats["wood_dark"], m_tile=mats["roof_brown_dark"])
    # 大双门
    add_door("front", w, d, 0.0, 1.50, mats, panel_mat=mats["barn_red"], double=True, frame_mat=mats["wood_dark"], step_mat=mats["stone"])
    add_door("back", w, d, 0.0, 1.38, mats, panel_mat=mats["barn_red"], frame_mat=mats["wood_dark"], step_mat=mats["stone"])
    # 门板 X 撑
    for sx in (-0.48, 0.48):
        wbox("front", w, d, "door_x1", 0.0, 1.50, sx, -0.18, 0.0, (0.08, 0.05, 1.8), mats["wood_dark"],
             extra_rot_y=math.radians(38.0))
        wbox("front", w, d, "door_x2", 0.0, 1.50, sx, -0.18, 0.0, (0.08, 0.05, 1.8), mats["wood_dark"],
             extra_rot_y=math.radians(-38.0))
    # 草料阁楼门 + 吊梁
    wbox("front", w, d, "loft_frame", 0.0, wall_h + 1.25, 0.0, -0.10, 0.0, (1.65, 0.12, 1.65), mats["wood_dark"])
    wbox("front", w, d, "loft_door", 0.0, wall_h + 1.25, 0.0, -0.17, 0.0, (1.35, 0.08, 1.35), mats["wood"])
    box("pulley_beam", (0.18, 1.35, 0.18), (0.0, -d * 0.5 - 0.65, wall_h + 0.35), mats["wood_dark"], bevel=0.02)
    cyl("pulley", 0.16, 0.12, (0.0, -d * 0.5 - 1.22, wall_h + 0.18), mats["iron"], rot=(0.0, math.radians(90.0), 0.0), verts=12, bevel=0.01)
    cyl("pulley_rope", 0.025, 1.1, (0.0, -d * 0.5 - 1.22, wall_h - 0.35), mats["rope"], verts=6, bevel=0.0)
    # 侧窗
    for side in ("left", "right"):
        add_window(side, w, d, -1.5, 1.95, mats, ww=0.8, wh=0.75, shutter_mat=mats["wood_dark"])
        add_window(side, w, d, 1.5, 1.95, mats, ww=0.8, wh=0.75, shutter_mat=mats["wood_dark"])
    add_window("back", w, d, -3.0, 1.95, mats, ww=0.8, wh=0.75, shutter_mat=mats["wood_dark"])
    add_window("back", w, d, 3.0, 1.95, mats, ww=0.8, wh=0.75, shutter_mat=mats["wood_dark"])
    # 屋顶通风小塔
    cz = wall_h + roof_h
    box("cupola", (1.15, 1.15, 0.85), (0.0, 0.0, cz + 0.25), mats["barn_red"], bevel=0.03)
    box("cupola_roof", (1.5, 1.5, 0.16), (0.0, 0.0, cz + 0.76), mats["roof_brown"], bevel=0.03)
    cyl("weather_vane", 0.035, 0.95, (0.0, 0.0, cz + 1.28), mats["iron"], verts=6, bevel=0.0)
    box("weather_arrow", (0.55, 0.05, 0.12), (0.12, 0.0, cz + 1.55), mats["iron"], bevel=0.01)


def build_boathouse(mats):
    w, d, wall_h, roof_h = 10.0, 6.5, 2.9, 1.95
    box("foundation", (w + 0.2, d + 0.2, 0.45), (0.0, 0.0, 0.22), mats["stone"], bevel=0.04)
    box("wall", (w, wall_h - 0.45, d), (0.0, 0.0, 0.45 + (wall_h - 0.45) * 0.5), mats["boat_blue"], bevel=0.03)
    for i in range(12):
        x = -4.6 + i * (9.2 / 11.0)
        box("plank_f", (0.09, 0.06, wall_h - 0.55), (x, -d * 0.5 - 0.035, 0.48 + (wall_h - 0.55) * 0.5), mats["wood_dark"], bevel=0.01)
        box("plank_b", (0.09, 0.06, wall_h - 0.55), (x, d * 0.5 + 0.035, 0.48 + (wall_h - 0.55) * 0.5), mats["wood_dark"], bevel=0.01)
    gable_roof("roof", w, d, wall_h, roof_h, mats["roof_blue"], mats["boat_blue"], mats["wood_dark"], m_tile=mats["roof_blue_dark"])
    # 宽船门
    wbox("front", w, d, "boatdoor_frame", -0.8, 1.42, 0.0, -0.05, 0.0, (3.75, 0.16, 2.35), mats["wood_dark"])
    wbox("front", w, d, "boatdoor_l", -0.8, 1.42, -0.9, -0.12, 0.0, (1.72, 0.10, 2.10), mats["wood"])
    wbox("front", w, d, "boatdoor_r", -0.8, 1.42, 0.9, -0.12, 0.0, (1.72, 0.10, 2.10), mats["wood"])
    for sx in (-0.9, 0.9):
        wbox("front", w, d, "boatdoor_brace", -0.8, 1.42, sx, -0.18, 0.0, (0.08, 0.05, 2.0), mats["wood_dark"],
             extra_rot_y=math.radians(38.0))
        wbox("front", w, d, "boatdoor_brace2", -0.8, 1.42, sx, -0.18, 0.0, (0.08, 0.05, 2.0), mats["wood_dark"],
             extra_rot_y=math.radians(-38.0))
    # 救生圈
    origin, rot = wall_xform("front", w, d)
    v = Vector((3.6, -0.22, 1.85))
    cr, sr = math.cos(rot), math.sin(rot)
    pos = (origin.x + v.x * cr - v.y * sr, origin.y + v.x * sr + v.y * cr, v.z)
    torus("life_ring", 0.34, 0.09, pos, mats["canvas_red"], rot=(math.radians(90.0), 0.0, rot))
    box("life_ring_plate", (0.42, 0.06, 0.42), (pos[0], pos[1] - 0.02, pos[2]), mats["sign_paper"], bevel=0.02)
    add_window("front", w, d, 3.6, 1.35, mats, ww=0.8, wh=0.75, shutter_mat=mats["wood_dark"])
    for side in ("left", "right"):
        add_window(side, w, d, 0.0, 1.72, mats, ww=0.95, wh=0.85, shutter_mat=mats["wood_dark"])
    add_window("back", w, d, -2.9, 1.72, mats, ww=0.85, wh=0.8, shutter_mat=mats["wood_dark"])
    add_window("back", w, d, 2.9, 1.72, mats, ww=0.85, wh=0.8, shutter_mat=mats["wood_dark"])
    add_door("back", w, d, 0.0, 1.38, mats, panel_mat=mats["wood"])
    box("rear_awning", (2.1, 0.8, 0.09), (0.0, d * 0.5 + 0.36, 2.55), mats["roof_blue"], rot=(math.radians(12.0), 0.0, 0.0))
    # 屋顶小塔
    cz = wall_h + roof_h
    box("cupola", (1.0, 1.0, 0.8), (1.5, 0.0, cz + 0.22), mats["boat_blue"], bevel=0.03)
    box("cupola_roof", (1.35, 1.35, 0.14), (1.5, 0.0, cz + 0.70), mats["roof_blue"], bevel=0.03)
    cyl("vane", 0.03, 0.8, (1.5, 0.0, cz + 1.10), mats["iron"], verts=6, bevel=0.0)


def build_bait_shed(mats):
    w, d, wall_h, roof_h = 7.0, 6.0, 2.65, 1.55
    box("foundation", (w + 0.15, d + 0.15, 0.30), (0.0, 0.0, 0.15), mats["stone"], bevel=0.04)
    # 后墙与侧墙半高
    box("back_wall", (w, wall_h - 0.30, 0.22), (0.0, d * 0.5 - 0.11, 0.30 + (wall_h - 0.30) * 0.5), mats["wood"], bevel=0.03)
    for i in range(8):
        x = -3.2 + i * (6.4 / 7.0)
        box("back_plank", (0.08, 0.06, wall_h - 0.45), (x, d * 0.5 - 0.25, 0.35 + (wall_h - 0.45) * 0.5), mats["wood_dark"], bevel=0.01)
    for sx in (-1, 1):
        box("side_wall", (0.22, d - 0.5, 1.15), (sx * (w * 0.5 - 0.11), 0.1, 0.30 + 0.575), mats["wood"], bevel=0.03)
        for sy in (-2.1, -0.9, 0.3, 1.5):
            box("post_front", (0.16, 0.16, wall_h), (sx * (w * 0.5 - 0.25), -d * 0.5 + 0.25, wall_h * 0.5), mats["wood_dark"], bevel=0.02)
    # 前柜台
    box("counter", (w - 0.9, 0.65, 0.92), (0.0, -d * 0.5 + 0.55, 0.30 + 0.46), mats["wood"], bevel=0.04)
    box("counter_top", (w - 0.7, 0.82, 0.10), (0.0, -d * 0.5 + 0.55, 1.30), mats["wood_light"], bevel=0.03)
    # 后架与货物
    for sx in (-2.4, 2.4):
        box("shelf_side", (0.14, 0.55, 1.75), (sx, d * 0.5 - 0.48, 1.18), mats["wood_dark"], bevel=0.02)
    for z in (0.95, 1.55):
        box("shelf", (w - 1.2, 0.52, 0.09), (0.0, d * 0.5 - 0.48, z), mats["wood"], bevel=0.02)
    for i, (px, pz, m) in enumerate([(-1.9, 1.72, mats["canvas_red"]), (-1.2, 1.72, mats["wood_light"]),
                                     (-0.4, 1.72, mats["hay"]), (0.5, 1.72, mats["boat_blue"]),
                                     (1.4, 1.72, mats["canvas_red"]), (-1.6, 1.12, mats["wood_light"]),
                                     (0.0, 1.12, mats["hay"]), (1.6, 1.12, mats["boat_blue"])]):
        box("goods", (0.42, 0.36, 0.42), (px, d * 0.5 - 0.55, pz), m, bevel=0.04)
    # 遮阳棚 + 支架
    aw_z = 2.62
    for i in range(7):
        sx = -3.0 + i * 1.0
        m = mats["canvas_red"] if i % 2 == 0 else mats["canvas_cream"]
        box("awning", (0.96, 1.75, 0.08), (sx, -d * 0.5 - 0.30, aw_z - 0.22), m, rot=(math.radians(-20.0), 0.0, 0.0), bevel=0.012)
    box("awning_beam", (w + 0.1, 0.12, 0.12), (0.0, -d * 0.5 - 1.05, aw_z - 0.60), mats["wood_dark"], bevel=0.015)
    # 鱼形招牌
    box("fish_sign_board", (2.3, 0.12, 0.72), (0.0, -d * 0.5 - 0.18, 3.02), mats["wood_light"], bevel=0.04)
    sphere("fish_body", 0.32, (0.0, -d * 0.5 - 0.27, 3.02), mats["boat_blue"], scale=(1.5, 0.35, 0.75), segments=12, rings=8)
    box("fish_tail", (0.42, 0.12, 0.42), (0.62, -d * 0.5 - 0.27, 3.02), mats["boat_blue"], rot=(0.0, math.radians(45.0), 0.0), bevel=0.02)
    # 屋顶
    gable_roof("roof", w, d, wall_h, roof_h, mats["roof_brown"], mats["wood"], mats["wood_dark"], ox=0.45, oy=0.5, m_tile=mats["roof_brown_dark"])
    # 吊灯
    for sx in (-1.6, 1.6):
        cyl("lantern_cord", 0.02, 0.55, (sx, -d * 0.5 + 0.4, 2.35), mats["iron"], verts=6, bevel=0.0)
        sphere("lantern_glass", 0.15, (sx, -d * 0.5 + 0.4, 2.02), mats["lamp_glow"], scale=(1.0, 1.0, 1.15), segments=10, rings=6)
        cyl("lantern_cap", 0.17, 0.08, (sx, -d * 0.5 + 0.4, 2.17), mats["iron"], verts=10, bevel=0.01)


def build_wood_arch(mats):
    # 与 special_geometry wood_arch 参数对齐：opening_half=2.2, post_width=0.5, post_height=3.4, depth=0.55
    px = 2.45
    for sx in (-1, 1):
        box("arch_base", (0.78, 0.78, 0.34), (sx * px, 0.0, 0.17), mats["stone"], bevel=0.05)
        box("arch_post", (0.48, 0.52, 3.10), (sx * px, 0.0, 0.34 + 1.55), mats["wood_dark"], bevel=0.05)
        box("arch_post_plate", (0.62, 0.66, 0.12), (sx * px, 0.0, 0.40), mats["wood"], bevel=0.03)
        # 斜撑
        for sy in (-1, 1):
            box("arch_brace", (0.14, 0.16, 0.95), (sx * (px - 0.55), sy * 0.26, 3.10), mats["wood"],
                rot=(0.0, math.radians(sx * 42.0), 0.0), bevel=0.025)
        # 侧向抱鼓石/木托
        box("arch_corbel", (0.30, 0.70, 0.26), (sx * (px - 0.36), 0.0, 2.86), mats["wood"], bevel=0.04)
    # 双层横梁
    box("arch_beam_low", (5.55, 0.44, 0.34), (0.0, 0.0, 3.42), mats["wood_dark"], bevel=0.05)
    box("arch_beam_high", (5.95, 0.58, 0.30), (0.0, 0.0, 3.82), mats["wood_dark"], bevel=0.05)
    box("arch_beam_trim", (5.70, 0.62, 0.10), (0.0, 0.0, 3.66), mats["wood"], bevel=0.025)
    # 小屋顶（双坡）
    for sy in (-1, 1):
        slab_between("arch_roof_%d" % sy, -3.15, 3.15, sy * 0.72, 4.10, 0.0, 4.58, 0.13, mats["roof_brown"], 0.03)
        box("arch_eave_%d" % sy, (6.3, 0.10, 0.11), (0.0, sy * 0.72, 4.04), mats["wood_dark"], bevel=0.02)
    cyl("arch_ridge", 0.10, 6.35, (0.0, 0.0, 4.62), mats["roof_brown"], rot=(0.0, math.radians(90.0), 0.0), verts=10, bevel=0.0)
    # 悬挂匾额（双面）
    box("arch_sign_frame", (2.75, 0.16, 0.86), (0.0, 0.0, 3.02), mats["wood_dark"], bevel=0.04)
    box("arch_sign_board", (2.42, 0.22, 0.62), (0.0, 0.0, 3.02), mats["wood_light"], bevel=0.03)
    for sy in (-1, 1):
        for sx in (-0.95, 0.95):
            cyl("arch_sign_chain", 0.025, 0.32, (sx, sy * 0.10, 3.42), mats["iron"], verts=6, bevel=0.0)
        box("arch_sign_text", (1.5, 0.04, 0.09), (0.0, sy * 0.13, 3.02), mats["wood_dark"], bevel=0.008)
    # 两侧吊灯
    for sx in (-1.45, 1.45):
        cyl("arch_lantern_cord", 0.02, 0.40, (sx, 0.0, 3.30), mats["iron"], verts=6, bevel=0.0)
        cyl("arch_lantern_cap", 0.19, 0.10, (sx, 0.0, 3.08), mats["iron"], verts=8, bevel=0.015)
        sphere("arch_lantern_glass", 0.16, (sx, 0.0, 2.90), mats["lamp_glow"], scale=(1.0, 1.0, 1.2), segments=10, rings=6)
        cyl("arch_lantern_bottom", 0.12, 0.07, (sx, 0.0, 2.72), mats["iron"], verts=8, bevel=0.01)


def empty(name, loc):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    return ob


def parent_to(ob, parent):
    bpy.context.view_layer.update()
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()


def build_player_trainer(mats):
    # 原创训练家角色，高约 1.68m；正面朝 -Y（Godot +Z），腿/手臂为可动枢轴
    skin = mat("p_skin", (0.95, 0.78, 0.62), 0.85)
    hair = mat("p_hair", (0.16, 0.11, 0.08), 0.9)
    cap = mat("p_cap", (0.78, 0.13, 0.12), 0.8)
    cap_dark = mat("p_cap_dark", (0.56, 0.08, 0.08), 0.82)
    white = mat("p_white", (0.94, 0.93, 0.89), 0.8)
    jacket = mat("p_jacket", (0.15, 0.36, 0.68), 0.82)
    jacket_dark = mat("p_jacket_dark", (0.10, 0.24, 0.48), 0.84)
    pants = mat("p_pants", (0.14, 0.17, 0.26), 0.88)
    shoe = mat("p_shoe", (0.12, 0.12, 0.14), 0.8)
    sole = mat("p_sole", (0.86, 0.85, 0.82), 0.9)
    pack = mat("p_pack", (0.72, 0.52, 0.24), 0.86)
    pack_dark = mat("p_pack_dark", (0.48, 0.33, 0.16), 0.88)
    strap = mat("p_strap", (0.30, 0.20, 0.12), 0.86)
    eye = mat("p_eye", (0.06, 0.05, 0.05), 0.4)
    mouth = mat("p_mouth", (0.42, 0.16, 0.14), 0.7)

    # 腿：枢轴在髋部 (x=±0.11, z=0.62)
    for name, sx in (("LegL", -0.11), ("LegR", 0.11)):
        piv = empty(name, (sx, 0.0, 0.62))
        for ob in [
            box("leg_pants", (0.155, 0.17, 0.46), (sx, 0.0, 0.37), pants, bevel=0.055),
            box("leg_cuff", (0.17, 0.185, 0.09), (sx, 0.0, 0.155), jacket_dark, bevel=0.035),
            box("shoe", (0.17, 0.28, 0.115), (sx, -0.045, 0.065), shoe, bevel=0.045),
            box("shoe_sole", (0.185, 0.30, 0.04), (sx, -0.045, 0.022), sole, bevel=0.018),
            box("shoe_toe", (0.16, 0.10, 0.09), (sx, -0.155, 0.075), white, bevel=0.04),
            box("shoe_lace", (0.10, 0.04, 0.025), (sx, -0.09, 0.128), white, bevel=0.01),
        ]:
            parent_to(ob, piv)

    # 手臂：枢轴在肩部 (x=±0.255, z=1.12)
    for name, sx in (("ArmL", -0.255), ("ArmR", 0.255)):
        piv = empty(name, (sx, 0.0, 1.12))
        sgn = -1.0 if sx < 0 else 1.0
        for ob in [
            cyl("arm_sleeve", 0.078, 0.34, (sx + sgn * 0.015, 0.0, 0.93), jacket, rot=(0.0, 0.0, 0.0), verts=10, bevel=0.035),
            cyl("arm_cuff", 0.085, 0.07, (sx + sgn * 0.03, 0.0, 0.765), jacket_dark, verts=10, bevel=0.025),
            sphere("arm_hand", 0.072, (sx + sgn * 0.04, -0.005, 0.685), skin, scale=(0.95, 1.0, 1.05), segments=12, rings=8),
            box("arm_glove", (0.11, 0.13, 0.055), (sx + sgn * 0.04, -0.005, 0.70), jacket_dark, bevel=0.025),
            sphere("arm_thumb", 0.035, (sx + sgn * 0.005, -0.07, 0.69), skin, segments=8, rings=6),
        ]:
            parent_to(ob, piv)

    # 躯干 / 外套
    box("torso", (0.40, 0.27, 0.56), (0.0, 0.0, 0.93), jacket, bevel=0.09)
    box("jacket_hem", (0.42, 0.29, 0.10), (0.0, 0.0, 0.67), jacket_dark, bevel=0.04)
    box("zipper", (0.045, 0.025, 0.50), (0.0, -0.142, 0.94), white, bevel=0.01)
    box("collar_l", (0.12, 0.06, 0.10), (-0.10, -0.115, 1.19), white, rot=(0.0, math.radians(-18.0), 0.0), bevel=0.025)
    box("collar_r", (0.12, 0.06, 0.10), (0.10, -0.115, 1.19), white, rot=(0.0, math.radians(18.0), 0.0), bevel=0.025)
    box("pocket", (0.12, 0.035, 0.10), (-0.11, -0.145, 0.80), jacket_dark, bevel=0.02)
    box("pocket_r", (0.12, 0.035, 0.10), (0.11, -0.145, 0.80), jacket_dark, bevel=0.02)
    # 腰带
    box("belt", (0.41, 0.285, 0.075), (0.0, 0.0, 0.66), strap, bevel=0.025)
    box("buckle", (0.085, 0.035, 0.085), (0.0, -0.15, 0.66), mats["brass"], bevel=0.02)

    # 背包
    box("pack_main", (0.34, 0.21, 0.42), (0.0, 0.235, 0.96), pack, bevel=0.08)
    box("pack_flap", (0.36, 0.23, 0.12), (0.0, 0.24, 1.15), pack_dark, bevel=0.05)
    box("pack_pocket", (0.25, 0.08, 0.18), (0.0, 0.355, 0.90), pack_dark, bevel=0.04)
    for sx in (-0.19, 0.19):
        box("pack_side", (0.075, 0.15, 0.22), (sx, 0.23, 0.94), pack_dark, bevel=0.035)
    for sx in (-0.12, 0.12):
        box("pack_strap_front", (0.055, 0.035, 0.34), (sx, -0.145, 1.02), strap, bevel=0.018)
        box("pack_strap_top", (0.06, 0.32, 0.045), (sx, 0.04, 1.215), strap, bevel=0.018)
        box("pack_buckle", (0.075, 0.04, 0.07), (sx, -0.17, 0.91), mats["brass"], bevel=0.018)
    cyl("bedroll", 0.075, 0.40, (0.0, 0.24, 1.25), mats["canvas_cream"], rot=(0.0, math.radians(90.0), 0.0), verts=12, bevel=0.03)
    for sx in (-0.14, 0.14):
        cyl("bedroll_band", 0.08, 0.035, (sx, 0.24, 1.25), strap, rot=(0.0, math.radians(90.0), 0.0), verts=12, bevel=0.01)

    # 脖子 / 头 / 五官
    cyl("neck", 0.058, 0.14, (0.0, 0.0, 1.23), skin, verts=12, bevel=0.02)
    sphere("head", 0.185, (0.0, 0.0, 1.42), skin, scale=(0.96, 0.94, 1.02), segments=16, rings=10)
    sphere("hair_back", 0.19, (0.0, 0.045, 1.455), hair, scale=(1.0, 0.95, 0.9), segments=14, rings=8)
    for sx in (-0.17, 0.17):
        sphere("ear", 0.045, (sx, 0.0, 1.40), skin, scale=(0.55, 0.9, 1.0), segments=8, rings=6)
        box("sideburn", (0.045, 0.08, 0.15), (sx * 1.02, -0.03, 1.46), hair, bevel=0.02)
    box("fringe", (0.26, 0.07, 0.09), (0.0, -0.155, 1.545), hair, bevel=0.03)
    for sx in (-0.07, 0.07):
        sphere("eye", 0.042, (sx, -0.166, 1.435), eye, scale=(0.75, 0.42, 1.1), segments=10, rings=8)
        sphere("eye_highlight", 0.013, (sx - 0.012, -0.186, 1.455), white, segments=6, rings=4)
        box("eyebrow", (0.075, 0.025, 0.022), (sx, -0.17, 1.505), hair, rot=(0.0, math.radians(-8.0 if sx < 0 else 8.0), 0.0), bevel=0.008)
    sphere("nose", 0.032, (0.0, -0.188, 1.385), skin, scale=(0.8, 1.0, 0.9), segments=8, rings=6)
    box("mouth", (0.075, 0.02, 0.022), (0.0, -0.17, 1.315), mouth, bevel=0.008)
    # 帽子
    sphere("cap_crown", 0.205, (0.0, 0.015, 1.555), cap, scale=(1.0, 0.97, 0.56), segments=16, rings=8)
    box("cap_brim", (0.30, 0.22, 0.035), (0.0, -0.205, 1.50), cap, rot=(math.radians(-10.0), 0.0, 0.0), bevel=0.02)
    box("cap_front", (0.17, 0.035, 0.10), (0.0, -0.185, 1.565), white, bevel=0.02)
    sphere("cap_button", 0.035, (0.0, 0.015, 1.675), cap_dark, scale=(1.0, 1.0, 0.6), segments=8, rings=6)


def build_street_lamp(mats):
    cyl("base", 0.24, 0.16, (0.0, 0.0, 0.08), mats["stone_dark"], verts=12, bevel=0.02)
    cyl("plinth", 0.13, 0.24, (0.0, 0.0, 0.26), mats["iron"], verts=10, bevel=0.02, r2=0.09)
    cyl("pole", 0.055, 2.25, (0.0, 0.0, 1.48), mats["iron"], verts=10, bevel=0.01)
    cyl("pole_ring", 0.085, 0.10, (0.0, 0.0, 0.85), mats["iron"], verts=10, bevel=0.01)
    cyl("arm", 0.045, 0.55, (0.24, 0.0, 2.62), mats["iron"], rot=(0.0, math.radians(90.0), 0.0), verts=8, bevel=0.01)
    box("lantern_cap", (0.34, 0.34, 0.08), (0.48, 0.0, 2.66), mats["iron"], bevel=0.02)
    cyl("lantern_roof", 0.22, 0.20, (0.48, 0.0, 2.78), mats["iron"], verts=4, bevel=0.02, r2=0.05)
    cyl("Lantern", 0.14, 0.30, (0.48, 0.0, 2.40), mats["lamp_glow"], verts=6, bevel=0.01)
    box("lantern_bottom", (0.28, 0.28, 0.06), (0.48, 0.0, 2.23), mats["iron"], bevel=0.015)


def build_signpost(mats):
    box("base", (0.42, 0.42, 0.16), (0.0, 0.0, 0.08), mats["stone"], bevel=0.03)
    box("post", (0.15, 0.15, 1.85), (0.0, 0.0, 1.02), mats["wood_dark"], bevel=0.025)
    box("board_frame", (1.28, 0.10, 0.66), (0.0, -0.055, 1.52), mats["wood_dark"], bevel=0.03)
    box("Board", (1.08, 0.06, 0.46), (0.0, -0.115, 1.52), mats["wood_light"], bevel=0.02)
    for z in (1.60, 1.48):
        box("board_line", (0.78, 0.035, 0.045), (0.0, -0.15, z), mats["wood_dark"], bevel=0.005)
    box("roof_cap", (1.45, 0.22, 0.08), (0.0, -0.04, 1.90), mats["wood_dark"], bevel=0.02)
    cyl("cap_top", 0.06, 0.18, (0.0, 0.0, 2.02), mats["wood_dark"], verts=8, bevel=0.01)


def build_fence(mats):
    for sx in (-0.92, 0.92):
        box("post", (0.14, 0.14, 1.04), (sx, 0.0, 0.52), mats["wood_dark"], bevel=0.025)
        cyl("post_cap", 0.10, 0.14, (sx, 0.0, 1.10), mats["wood_dark"], verts=4, bevel=0.015, r2=0.02)
    box("rail_top", (2.05, 0.09, 0.13), (0.0, 0.0, 0.80), mats["wood"], bevel=0.02)
    box("rail_mid", (2.05, 0.09, 0.13), (0.0, 0.0, 0.46), mats["wood"], bevel=0.02)
    box("brace", (1.85, 0.06, 0.08), (0.0, 0.04, 0.63), mats["wood_dark"], rot=(0.0, math.radians(12.0), 0.0), bevel=0.012)


def build_crate(mats):
    box("base", (0.86, 0.86, 0.08), (0.0, 0.0, 0.06), mats["wood_dark"], bevel=0.02)
    box("body", (0.80, 0.80, 0.66), (0.0, 0.0, 0.41), mats["wood"], bevel=0.03)
    for sx in (-0.38, 0.38):
        box("strap", (0.07, 0.84, 0.70), (sx, 0.0, 0.41), mats["wood_dark"], bevel=0.012)
    for sy in (-0.38, 0.38):
        box("strap_s", (0.84, 0.07, 0.70), (0.0, sy, 0.41), mats["wood_dark"], bevel=0.012)
    pivot = bpy.data.objects.new("LidPivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = (0.0, 0.40, 0.74)
    bpy.context.view_layer.update()
    lid = box("Lid", (0.86, 0.86, 0.09), (0.0, 0.0, 0.74), mats["wood_dark"], bevel=0.025)
    lid.parent = pivot
    lid.matrix_parent_inverse = pivot.matrix_world.inverted()
    lid_inner = box("Lid_inner", (0.70, 0.70, 0.05), (0.0, 0.0, 0.79), mats["wood"], bevel=0.015)
    lid_inner.parent = pivot
    lid_inner.matrix_parent_inverse = pivot.matrix_world.inverted()


def build_flower_bed(mats):
    box("planter_base", (1.82, 1.12, 0.20), (0.0, 0.0, 0.10), mats["stone_dark"], bevel=0.04)
    box("planter_rim", (1.74, 1.04, 0.18), (0.0, 0.0, 0.28), mats["wood_dark"], bevel=0.03)
    box("soil", (1.58, 0.88, 0.08), (0.0, 0.0, 0.38), mats["soil"], bevel=0.0)
    cols = [mats["flower_red"], mats["flower_yel"], mats["flower_white"]]
    for ix in range(4):
        for iy in range(2):
            px = -0.57 + ix * 0.38
            py = -0.23 + iy * 0.46
            box("leaf", (0.22, 0.18, 0.10), (px, py, 0.46), mats["leaf"], bevel=0.03)
            cyl("stem", 0.025, 0.22, (px, py, 0.56), mats["leaf"], verts=6, bevel=0.0)
            sphere("petals", 0.12, (px, py, 0.70), cols[(ix + iy) % 3], scale=(1.0, 1.0, 0.65), segments=10, rings=6)
            sphere("center", 0.045, (px, py, 0.76), mats["flower_yel"], segments=6, rings=4)


def build_bench(mats):
    # 公园木长椅：宽 1.9m，正面朝 -Y
    for sx in (-0.78, 0.78):
        box("bench_leg", (0.10, 0.46, 0.42), (sx, 0.0, 0.21), mats["iron"], bevel=0.02)
        box("bench_leg_foot", (0.18, 0.54, 0.07), (sx, 0.0, 0.035), mats["iron"], bevel=0.02)
        box("bench_back_post", (0.08, 0.08, 0.56), (sx, 0.235, 0.68), mats["iron"],
            rot=(math.radians(-8.0), 0.0, 0.0), bevel=0.02)
        box("bench_arm", (0.09, 0.52, 0.07), (sx, 0.02, 0.64), mats["iron"], bevel=0.02)
    for y in (-0.16, 0.0, 0.16):
        box("bench_seat", (1.86, 0.14, 0.055), (0.0, y, 0.455), mats["wood_light"], bevel=0.018)
    for z, y in ((0.70, 0.25), (0.84, 0.265)):
        box("bench_back", (1.86, 0.055, 0.12), (0.0, y, z), mats["wood"], bevel=0.018)


def build_well(mats):
    # 石砌水井：井口半径 1.05，木架 + 小瓦顶 + 吊桶
    cyl("well_ring", 1.02, 0.86, (0.0, 0.0, 0.43), mats["stone"], verts=14, bevel=0.04)
    cyl("well_ring_top", 1.12, 0.12, (0.0, 0.0, 0.90), mats["stone_dark"], verts=14, bevel=0.03)
    cyl("well_water", 0.80, 0.05, (0.0, 0.0, 0.86), mats["glass"], verts=14, bevel=0.0)
    for i in range(10):
        a = i / 10.0 * math.tau
        box("well_stone", (0.34, 0.24, 0.15), (math.cos(a) * 0.96, math.sin(a) * 0.96, 1.0), mats["stone"],
            rot=(0.0, 0.0, a + math.pi * 0.5), bevel=0.03)
    for sx in (-0.94, 0.94):
        box("well_post", (0.14, 0.14, 1.56), (sx, 0.0, 0.78), mats["wood_dark"], bevel=0.025)
    cyl("well_axle", 0.07, 2.0, (0.0, 0.0, 1.28), mats["wood"], rot=(0.0, math.radians(90.0), 0.0), verts=10, bevel=0.015)
    cyl("well_crank", 0.035, 0.28, (1.10, 0.0, 1.20), mats["iron"], rot=(0.0, math.radians(90.0), 0.0), verts=8, bevel=0.01)
    box("well_crank_handle", (0.06, 0.26, 0.06), (1.22, 0.12, 1.20), mats["iron"], bevel=0.015)
    for sy in (-1, 1):
        slab_between("well_roof_%d" % sy, -1.18, 1.18, sy * 0.62, 1.68, 0.0, 2.04, 0.09, mats["roof_brown"], 0.02)
        box("well_eave_%d" % sy, (2.42, 0.09, 0.09), (0.0, sy * 0.62, 1.63), mats["wood_dark"], bevel=0.015)
    cyl("well_ridge", 0.07, 2.48, (0.0, 0.0, 2.07), mats["roof_brown"],
        rot=(0.0, math.radians(90.0), 0.0), verts=8, bevel=0.0)
    cyl("well_rope", 0.02, 0.44, (0.0, 0.16, 1.06), mats["rope"], verts=6, bevel=0.0)
    cyl("well_bucket", 0.15, 0.24, (0.0, 0.16, 0.74), mats["wood"], verts=10, bevel=0.02)
    torus("well_bucket_hoop", 0.155, 0.02, (0.0, 0.16, 0.80), mats["iron"])


def build_market_stall(mats):
    # 集市木摊：2.5m 宽，红/米条纹遮阳篷，台面摆蔬果筐
    for sx in (-1.15, 1.15):
        for sy in (-0.55, 0.55):
            box("stall_post", (0.11, 0.11, 2.0), (sx, sy, 1.0), mats["wood_dark"], bevel=0.02)
        box("stall_side", (0.06, 1.12, 0.52), (sx, 0.0, 0.80), mats["wood"], bevel=0.02)
    box("stall_counter", (2.44, 1.16, 0.10), (0.0, 0.0, 0.86), mats["wood_light"], bevel=0.025)
    box("stall_front", (2.26, 0.06, 0.60), (0.0, -0.56, 0.50), mats["wood"], bevel=0.02)
    for i in range(5):
        box("stall_slat", (0.08, 0.035, 0.54), (-0.9 + i * 0.45, -0.60, 0.50), mats["wood_dark"], bevel=0.01)
    stripes = 7
    step = 2.5 / stripes
    for i in range(stripes):
        x0 = -1.25 + i * step
        x1 = x0 + step - 0.01
        m = mats["canvas_red"] if i % 2 == 0 else mats["canvas_cream"]
        for sy in (-1, 1):
            slab_between("stall_awning", x0, x1, sy * 0.98, 1.86, 0.0, 2.42, 0.055, m, 0.01)
        box("stall_valance", (step - 0.02, 0.05, 0.22), (x0 + step * 0.5, -1.0, 1.76), m, bevel=0.012)
    box("stall_ridge", (2.62, 0.10, 0.10), (0.0, 0.0, 2.44), mats["wood_dark"], bevel=0.02)
    for sx in (-1.25, 1.25):
        box("stall_rafter", (0.08, 2.0, 0.08), (sx, 0.0, 2.06), mats["wood_dark"], bevel=0.015)
    # 悬挂招牌
    box("stall_sign_frame", (1.06, 0.06, 0.36), (0.0, -1.02, 1.60), mats["wood_dark"], bevel=0.02)
    box("stall_sign", (0.90, 0.035, 0.24), (0.0, -1.055, 1.60), mats["wood_light"], bevel=0.012)
    box("stall_sign_line", (0.62, 0.02, 0.05), (0.0, -1.078, 1.60), mats["wood_dark"], bevel=0.005)
    # 台面货筐与蔬果
    produce = [mats["flower_red"], mats["flower_yel"], mats["leaf"], mats["flower_red"]]
    for i, px in enumerate((-0.82, -0.18, 0.46, 0.96)):
        box("stall_crate", (0.50, 0.42, 0.22), (px, 0.02, 1.02), mats["wood"], bevel=0.025)
        for ix in range(3):
            for iy in range(2):
                sphere("stall_fruit", 0.075, (px - 0.15 + ix * 0.15, -0.08 + iy * 0.16, 1.16),
                       produce[i % 4], scale=(1.0, 1.0, 0.9), segments=8, rings=6)


def build_barrel(mats):
    cyl("barrel_body", 0.34, 0.86, (0.0, 0.0, 0.43), mats["wood"], verts=12, bevel=0.05)
    for z in (0.14, 0.72):
        torus("barrel_hoop", 0.345, 0.035, (0.0, 0.0, z), mats["iron"])
    cyl("barrel_lid", 0.30, 0.05, (0.0, 0.0, 0.885), mats["wood_dark"], verts=12, bevel=0.015)


def build_hay_bale(mats):
    box("bale_low", (1.25, 0.82, 0.78), (0.0, 0.0, 0.39), mats["hay"], bevel=0.07)
    box("bale_top", (1.15, 0.78, 0.72), (0.06, 0.02, 1.12), mats["hay"],
        rot=(0.0, 0.0, math.radians(8.0)), bevel=0.07)
    for sx in (-0.34, 0.34):
        box("bale_rope_l", (0.065, 0.86, 0.82), (sx, 0.0, 0.39), mats["rope"], bevel=0.02)
        box("bale_rope_t", (0.065, 0.82, 0.76), (0.06 + sx * 0.92, 0.02, 1.12), mats["rope"],
            rot=(0.0, 0.0, math.radians(8.0)), bevel=0.02)


def build_boat(mats):
    # 海边小木船：平底小艇，船头收窄，配双桨与缆绳
    box("boat_bottom", (3.0, 0.86, 0.12), (0.0, 0.0, 0.14), mats["wood_dark"], bevel=0.03)
    for sy in (-1, 1):
        box("boat_side", (3.06, 0.09, 0.58), (0.0, sy * 0.47, 0.42), mats["boat_blue"],
            rot=(math.radians(-sy * 14.0), 0.0, 0.0), bevel=0.025)
        box("boat_gunwale", (3.14, 0.15, 0.09), (0.0, sy * 0.57, 0.70), mats["wood"],
            rot=(math.radians(-sy * 14.0), 0.0, 0.0), bevel=0.025)
    box("boat_stern", (0.10, 0.98, 0.52), (-1.50, 0.0, 0.42), mats["wood"], bevel=0.025)
    box("boat_bow", (0.62, 0.62, 0.54), (1.64, 0.0, 0.43), mats["boat_blue"],
        rot=(0.0, 0.0, math.radians(45.0)), bevel=0.03)
    box("boat_floor", (2.70, 0.70, 0.06), (0.0, 0.0, 0.22), mats["wood_light"], bevel=0.015)
    for sx in (-0.58, 0.55):
        box("boat_thwart", (0.26, 0.98, 0.07), (sx, 0.0, 0.56), mats["wood_light"], bevel=0.02)
    for sy in (-0.24, 0.26):
        cyl("boat_oar_shaft", 0.032, 2.0, (0.0, sy, 0.62), mats["wood_light"],
            rot=(0.0, math.radians(90.0), 0.0), verts=8, bevel=0.01)
        box("boat_oar_blade", (0.60, 0.15, 0.045), (-0.70, sy, 0.62), mats["wood"], bevel=0.015)
    torus("boat_rope", 0.17, 0.045, (1.0, 0.0, 0.30), mats["rope"])


def optimize_scene():
    """应用倒角修改器，并按交互节点分组后合并静态网格，显著减少 Godot 节点与 DrawCall。"""
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.convert(target="MESH")
    preserve_meshes = {"Board", "Lantern"}
    preserve_parents = {"LegL", "LegR", "ArmL", "ArmR", "LidPivot"}
    groups = {}
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name in preserve_meshes:
            continue
        key = "static"
        p = o.parent
        while p is not None:
            if p.name in preserve_parents:
                key = p.name
                break
            p = p.parent
        groups.setdefault(key, []).append(o)
    for key, objs in groups.items():
        if len(objs) < 2:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()


def export(name, out_dir):
    optimize_scene()
    bpy.ops.object.select_all(action="SELECT")
    out = os.path.join(out_dir, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True,
                              export_apply=True, export_yup=True, export_cameras=False, export_lights=False)
    print("[blender] exported", out, os.path.getsize(out), "bytes")


def run_model(name, out_dir, builder):
    reset_scene()
    mats = M()
    builder(mats)
    export(name, out_dir)


def main():
    run_model("house_a", OUT_BUILDINGS, build_house_a)
    run_model("house_b", OUT_BUILDINGS, build_house_b)
    run_model("house_c", OUT_BUILDINGS, build_house_c)
    run_model("shop_general", OUT_BUILDINGS, build_shop)
    run_model("community_hall", OUT_BUILDINGS, build_community_hall)
    run_model("barn_farm", OUT_BUILDINGS, build_barn)
    run_model("boathouse", OUT_BUILDINGS, build_boathouse)
    run_model("bait_shed", OUT_BUILDINGS, build_bait_shed)
    run_model("player_trainer", OUT_PROPS, build_player_trainer)
    run_model("wood_arch", OUT_PROPS, build_wood_arch)
    run_model("street_lamp", OUT_PROPS, build_street_lamp)
    run_model("signpost", OUT_PROPS, build_signpost)
    run_model("fence", OUT_PROPS, build_fence)
    run_model("crate", OUT_PROPS, build_crate)
    run_model("flower_bed", OUT_PROPS, build_flower_bed)
    run_model("bench", OUT_PROPS, build_bench)
    run_model("well", OUT_PROPS, build_well)
    run_model("market_stall", OUT_PROPS, build_market_stall)
    run_model("barrel", OUT_PROPS, build_barrel)
    run_model("hay_bale", OUT_PROPS, build_hay_bale)
    run_model("boat", OUT_PROPS, build_boat)


if __name__ == "__main__":
    main()
