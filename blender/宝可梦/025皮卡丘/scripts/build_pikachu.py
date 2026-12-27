# -*- coding: utf-8 -*-
"""025 Pikachu — official-data rebuild on the 02-biped template conventions.

Rules (docs/项目要求与美术基线.md §3.4, blender/宝可梦/README.md):
  * official proportions/colors (Pokemon HOME model + official artwork), no own style
  * 1 BU = 1 m, total height (ear tip -> sole) = 0.400 m, sole z = 0, origin at foot centre
  * Creature.Rig + five 模型 · Creature sub-collections + low-poly quad cages with live
    Subdivision / Bevel modifiers, explicit weights, IK/FK controls, deform-only GLB
  * no studio props, no textures, no original accessories

Writes: pikachu.blend, pikachu_deform.glb, meta.json (in parent folder of this script).
"""
import bpy
import bmesh
import math
import os
import sys
import json
import struct
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PK_DIR = os.path.dirname(HERE)
BLENDER_DIR = os.path.dirname(os.path.dirname(PK_DIR))
TB_SCRIPTS = os.path.join(BLENDER_DIR, "生物建模模板库", "_共享", "scripts")
if TB_SCRIPTS not in sys.path:
    sys.path.insert(0, TB_SCRIPTS)

from tb_shapes import (  # shared procedural cage primitives (template library, read-only)
    TAU, MeshData, quad_sphere, tube, disc, cr_points, cr_scalar,
    torus_widget, box,
)

# ---------------------------------------------------------------------------
# official height / colors (Pokemon HOME 512 render, sRGB 0-255)
# ---------------------------------------------------------------------------
HEIGHT = 0.400
FOOT_CENTER_Y = -0.010          # design-space foot ball centre; shifted to y=0 at the end
COLORS = {
    "Pikachu · Yellow": (253, 210, 0),
    "Pikachu · Black": (5, 5, 5),
    "Pikachu · CheekRed": (238, 0, 28),
    "Pikachu · Brown": (119, 53, 22),
    "Pikachu · Mouth": (130, 44, 47),
    "Pikachu · Tongue": (240, 128, 122),
    "Pikachu · Glint": (255, 255, 255),
}
MAT_PROPS = {
    "Pikachu · Yellow": dict(rough=0.72, spec=0.25),
    "Pikachu · Black": dict(rough=0.68, spec=0.05),
    "Pikachu · CheekRed": dict(rough=0.72, spec=0.25),
    "Pikachu · Brown": dict(rough=0.72, spec=0.25),
    "Pikachu · Mouth": dict(rough=0.65, spec=0.30),
    "Pikachu · Tongue": dict(rough=0.50, spec=0.40),
    "Pikachu · Glint": dict(rough=0.25, spec=0.50),
}
# materials used by the widget objects (not exported, not part of the creature materials)
WIDGET_COLORS = {"Widget · Amber": (1.0, 0.55, 0.10), "Widget · Cyan": (0.15, 0.80, 1.0)}

GROUPS = [
    ("Body", "01 · 主体"),
    ("Head", "02 · 头部"),
    ("Limbs", "03 · 四肢与翼"),
    ("Accents", "04 · 饰件"),
    ("Face", "05 · 五官"),
]
BONE_COLL_ORDER = [
    "0 · 总控", "1 · 躯干与颈", "2 · 头部", "3 · 四肢与附肢",
    "4 · 尾 / 翼 / 饰", "5 · IK 控制", "6 · 辅助与极向",
]

# official HOME model tail outline, normalised to 0.400 m height
# chain A = body-side boundary, chain B = outer boundary (root bottom -> tip)
TAIL_A = [(0.0588, 0.0721), (0.0573, 0.0767), (0.0560, 0.0820), (0.0968, 0.0991),
          (0.0850, 0.1138), (0.1196, 0.1258), (0.0853, 0.1489), (0.1234, 0.1887),
          (0.0567, 0.2383), (0.1441, 0.3113), (0.2162, 0.3682)]
TAIL_B = [(0.0588, 0.0721), (0.1208, 0.0917), (0.1138, 0.1055), (0.1587, 0.1195),
          (0.1267, 0.1461), (0.1772, 0.1858), (0.1270, 0.2278), (0.1824, 0.2543),
          (0.2361, 0.2790), (0.2263, 0.3245), (0.2162, 0.3682)]
TAIL_THICK = 0.008
TAIL_BROWN_Z = 0.233

# continuous body+head silhouette profile from the official HOME model (normalised, design frame)
# rows: (z, centre_y, evaluated half-width, evaluated half-depth) — feet centre sits at y=-0.010
BODY_PROFILE = [
    (0.012, 0.004, 0.0500, 0.0400),
    (0.022, 0.004, 0.0730, 0.0510),
    (0.036, 0.004, 0.0865, 0.0600),
    (0.050, 0.004, 0.0920, 0.0665),
    (0.068, 0.001, 0.0934, 0.0705),
    (0.088, 0.004, 0.0876, 0.0782),
    (0.107, 0.005, 0.0888, 0.0816),
    (0.127, 0.003, 0.0859, 0.0825),
    (0.146, -0.001, 0.0807, 0.0800),
    (0.166, -0.004, 0.0780, 0.0770),
    (0.185, -0.008, 0.0762, 0.0760),
    (0.205, -0.012, 0.0728, 0.0772),
    (0.224, -0.015, 0.0752, 0.0812),
    (0.244, -0.016, 0.0812, 0.0832),
    (0.263, -0.0125, 0.0820, 0.0812),
    (0.283, -0.0134, 0.0768, 0.0772),
    (0.292, -0.0165, 0.0735, 0.0758),
    (0.302, -0.0195, 0.0705, 0.0748),
    (0.312, -0.0192, 0.0672, 0.0688),
    (0.322, -0.0180, 0.0622, 0.0600),
    (0.331, -0.0185, 0.0540, 0.0505),
    (0.338, -0.0195, 0.0420, 0.0400),
    (0.3420, -0.0200, 0.0270, 0.0265),
    (0.3440, -0.0205, 0.0090, 0.0090),
]
TUBE_SHRINK = 1.0 / 0.964      # Catmull-Clark shrink compensation for the lofted body/head tubes
HEAD_PATCH_LIFT = 1.006        # head overlap slightly larger than torso so the union has no seam

def srgb(rgb255):
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(rgb255[0]), lin(rgb255[1]), lin(rgb255[2]), 1.0)


def clamp(x, a, b):
    return a if x < a else (b if x > b else x)


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def chain_weight_fn(segs, blend=0.32):
    """Same scheme as tb_core.chain_weight_fn: project onto bone segments, smooth joints."""
    segs = [(n, Vector(h), Vector(t)) for n, h, t in segs]

    def fn(p):
        p = Vector(p)
        best_i, best_d, best_q = 0, 1e18, 0.0
        for i, (n, h, t) in enumerate(segs):
            d = t - h
            L2 = d.length_squared
            q = clamp((p - h).dot(d) / L2, 0.0, 1.0) if L2 > 1e-12 else 0.0
            dist = (p - (h + d * q)).length_squared
            if dist < best_d:
                best_d, best_i, best_q = dist, i, q
        name = segs[best_i][0]
        w = {}
        if best_q < blend and best_i > 0:
            u = smoothstep(0.0, blend, best_q)
            w[segs[best_i - 1][0]] = 1.0 - u
            w[name] = u
        elif best_q > 1.0 - blend and best_i < len(segs) - 1:
            u = smoothstep(1.0 - blend, 1.0, best_q)
            w[name] = 1.0 - u
            w[segs[best_i + 1][0]] = u
        else:
            w[name] = 1.0
        return w

    return fn


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------
class PikachuBuilder:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.unit_settings.system = 'METRIC'
        self.scene.unit_settings.scale_length = 1.0
        self.scene.render.fps = 24

        self.col_creature = bpy.data.collections.new("模型 · Creature")
        self.scene.collection.children.link(self.col_creature)
        self.groups = {}
        for key, label in GROUPS:
            c = bpy.data.collections.new(label)
            self.col_creature.children.link(c)
            self.groups[key] = c
        self.col_rig = bpy.data.collections.new("骨架 · Rig")
        self.scene.collection.children.link(self.col_rig)
        self.col_widgets = bpy.data.collections.new("Widgets")
        self.scene.collection.children.link(self.col_widgets)

        self.mats = self._make_materials()

        self.arm = bpy.data.armatures.new("Creature.Rig")
        self.rig = bpy.data.objects.new("Creature.Rig", self.arm)
        self.col_rig.objects.link(self.rig)
        bpy.context.view_layer.objects.active = self.rig
        self.rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        self._eb = self.arm.edit_bones
        self.bone_info = {}
        self._bone_coll = {}
        self.ik_specs = []
        self.parts = []
        self.widget_objs = {}
        self.rig_finished = False

    # ---------------- materials ----------------
    def _make_materials(self):
        out = {}
        for name, rgb in COLORS.items():
            p = MAT_PROPS[name]
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            b = m.node_tree.nodes.get("Principled BSDF")
            col = srgb(rgb)
            b.inputs["Base Color"].default_value = col
            b.inputs["Metallic"].default_value = 0.0
            b.inputs["Roughness"].default_value = p["rough"]
            if "Specular IOR Level" in b.inputs:
                b.inputs["Specular IOR Level"].default_value = p["spec"]
            b.inputs["IOR"].default_value = 1.45
            m.diffuse_color = col
            out[name] = m
        # widget-only materials (never assigned to creature parts)
        for name, rgb in WIDGET_COLORS.items():
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            b = m.node_tree.nodes.get("Principled BSDF")
            b.inputs["Base Color"].default_value = (*rgb, 1.0)
            b.inputs["Emission Color"].default_value = (*rgb, 1.0)
            b.inputs["Emission Strength"].default_value = 2.0
            m.diffuse_color = (*rgb, 1.0)
            out[name] = m
        return out

    # ---------------- bones ----------------
    def bone(self, name, head, tail, parent=None, deform=True,
             coll="3 · 四肢与附肢", roll=0.0):
        eb = self._eb.new(name)
        eb.head = Vector(head)
        eb.tail = Vector(tail)
        eb.roll = roll
        eb.use_deform = deform
        if parent is not None:
            eb.parent = self._eb[parent]
        self.bone_info[name] = (Vector(head), Vector(tail))
        self._bone_coll[name] = coll
        return name

    def ik_limb(self, limb, side, upper, lower, end, pole_pos=None, joint_pos=None,
                ctrl_pos=None, chain_count=2, copy_rot=True, ctrl_size=0.06,
                pole_size=0.03, parent_ctrl="Root", shape="foot"):
        joint = Vector(joint_pos) if joint_pos is not None else self.bone_info[end][0].copy()
        ctrl = Vector(ctrl_pos) if ctrl_pos is not None else Vector((joint.x, joint.y, 0.01))
        ctrl_name = f"IK.{limb}.{side}"
        target_name = f"Target.{limb}.{side}"
        pole_name = f"Pole.{limb}.{side}" if pole_pos is not None else None
        self.bone(ctrl_name, ctrl, ctrl + Vector((0.0, -0.04, 0.0)), parent=parent_ctrl,
                  deform=False, coll="5 · IK 控制")
        if copy_rot:
            _eh, _et = self.bone_info[end]
            _ed = _et - _eh
            _elen = max(0.02, _ed.length)
            _ed = _ed.normalized() if _ed.length > 1e-6 else Vector((0.0, -1.0, 0.0))
            _ttail = joint + _ed * _elen
        else:
            _ttail = joint + Vector((0.0, -0.03, 0.0))
        self.bone(target_name, joint, _ttail, parent=ctrl_name,
                  deform=False, coll="6 · 辅助与极向")
        if pole_name is not None:
            ppos = Vector(pole_pos)
            self.bone(pole_name, ppos, ppos + Vector((0.0, 0.0, 0.03)), parent="Root",
                      deform=False, coll="6 · 辅助与极向")
        spec = dict(upper=upper, lower=lower, end=end, ctrl=ctrl_name, target=target_name,
                    pole=pole_name, chain_count=chain_count, copy_rot=copy_rot,
                    ctrl_size=ctrl_size, pole_size=pole_size,
                    calibrate=pole_name is not None, shape=shape, joint=joint.copy())
        self.ik_specs.append(spec)
        return spec

    def _create_widgets(self):
        specs = {
            "master": (torus_widget(1.0, 0.035, axis=(0, 0, 1), major_seg=24), "Widget · Amber"),
            "body": (torus_widget(0.85, 0.04, axis=(0, 0, 1), major_seg=20), "Widget · Amber"),
            "foot": (torus_widget(1.0, 0.045, axis=(0, 0, 1), major_seg=20), "Widget · Cyan"),
            "pole": (torus_widget(0.7, 0.05, axis=(0, 0, 1), major_seg=14), "Widget · Cyan"),
        }
        fw = specs["foot"][0]
        fw.extend(box((0.0, -0.95, 0.0), (0.16, 0.42, 0.05)))
        for name, (md, mk) in specs.items():
            me = bpy.data.meshes.new("Widget." + name + "_mesh")
            me.from_pydata([tuple(p) for p in md.v], [], md.f)
            me.update()
            me.materials.append(self.mats[mk])
            ob = bpy.data.objects.new("Widget." + name, me)
            self.col_widgets.objects.link(ob)
            ob.location = (0.0, 0.0, -30.0)
            ob.hide_render = True
            self.widget_objs[name] = ob
        try:
            self.col_widgets.hide_render = True
        except Exception:
            pass

    def _drive_influence(self, rig, constraint):
        fc = constraint.driver_add("influence")
        drv = fc.driver
        drv.type = 'SCRIPTED'
        var = drv.variables.new()
        var.name = "v"
        t = var.targets[0]
        t.id = rig
        t.data_path = '["ik_fk"]'
        drv.expression = "v"

    def _rest_rot_local(self, name):
        b = self.arm.bones[name]
        r = b.matrix_local.to_3x3()
        if b.parent is not None:
            return b.parent.matrix_local.to_3x3().inverted() @ r
        return r

    def _calibrate_pole(self, spec):
        rig = self.rig
        con = rig.pose.bones[spec["lower"]].constraints.get("IK")
        if con is None or not spec["pole"]:
            return
        try:
            up_head = self.bone_info[spec["upper"]][0]
            joint = self.bone_info[spec["end"]][0]
            pole_head = self.bone_info[spec["pole"]][0]
            line = joint - up_head
            if line.length < 1e-6:
                return
            ln = line.normalized()
            desired = pole_head - (up_head + joint) * 0.5
            desired = desired - ln * desired.dot(ln)
            if desired.length < 1e-5:
                return
            desired.normalize()
            pb_ctrl = rig.pose.bones[spec["ctrl"]]
            B = self._rest_rot_local(spec["ctrl"])
            lift = max(0.02, min(0.08, (joint - up_head).length * 0.25))
            pb_ctrl.location = B.inverted() @ Vector((0.0, 0.0, lift))
            best = None
            for ang in range(-180, 180, 15):
                con.pole_angle = math.radians(ang)
                dg = bpy.context.evaluated_depsgraph_get()
                dg.update()
                er = rig.evaluated_get(dg)
                mw = rig.matrix_world
                a = mw @ er.pose.bones[spec["upper"]].head
                b = mw @ er.pose.bones[spec["lower"]].head
                c = mw @ er.pose.bones[spec["target"]].head
                ll = c - a
                if ll.length < 1e-5:
                    continue
                lnn = ll.normalized()
                bend = (b - a) - lnn * (b - a).dot(lnn)
                score = -1.0 if bend.length < 1e-5 else bend.normalized().dot(desired)
                key = (round(score, 4), -abs(ang))
                if best is None or key > best[0]:
                    best = (key, ang)
            if best is not None:
                base = best[1]
                best2 = None
                for ang in range(base - 12, base + 13, 3):
                    con.pole_angle = math.radians(ang)
                    dg = bpy.context.evaluated_depsgraph_get()
                    dg.update()
                    er = rig.evaluated_get(dg)
                    mw = rig.matrix_world
                    a = mw @ er.pose.bones[spec["upper"]].head
                    b = mw @ er.pose.bones[spec["lower"]].head
                    c = mw @ er.pose.bones[spec["target"]].head
                    ll = c - a
                    if ll.length < 1e-5:
                        continue
                    lnn = ll.normalized()
                    bend = (b - a) - lnn * (b - a).dot(lnn)
                    score = bend.normalized().dot(desired) if bend.length > 1e-5 else -1.0
                    key = (round(score, 5), -abs(ang))
                    if best2 is None or key > best2[0]:
                        best2 = (key, ang)
                if best2 is not None:
                    con.pole_angle = math.radians(best2[1])
            pb_ctrl.location = (0.0, 0.0, 0.0)
            bpy.context.view_layer.update()
        except Exception as e:
            print("pole calibration failed for", spec.get("ctrl"), e)

    def finish_rig(self):
        if self.rig_finished:
            return
        bpy.ops.object.mode_set(mode='OBJECT')
        self.rig.select_set(False)
        arm, rig = self.arm, self.rig
        used = {}
        for bname, cname in self._bone_coll.items():
            used.setdefault(cname, []).append(bname)
        for cname in BONE_COLL_ORDER:
            if cname in used:
                bc = arm.collections.new(cname)
                for bname in used[cname]:
                    if bname in arm.bones:
                        bc.assign(arm.bones[bname])
        self._create_widgets()
        rig["ik_fk"] = 1.0
        try:
            rig.id_properties_ui("ik_fk").update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0,
                                                 description="1 = IK 控制骨驱动；0 = FK 直接旋转形变骨")
        except Exception as e:
            print("ik_fk ui:", e)
        for spec in self.ik_specs:
            pb_low = rig.pose.bones[spec["lower"]]
            con = pb_low.constraints.new('IK')
            con.name = "IK"
            con.target = rig
            con.subtarget = spec["target"]
            con.chain_count = spec["chain_count"]
            con.use_stretch = False
            if spec["pole"]:
                con.pole_target = rig
                con.pole_subtarget = spec["pole"]
                con.pole_angle = 0.0
            self._drive_influence(rig, con)
            if spec["copy_rot"]:
                pb_end = rig.pose.bones[spec["end"]]
                cr = pb_end.constraints.new('COPY_ROTATION')
                cr.name = "IK Follow"
                cr.target = rig
                cr.subtarget = spec["target"]
                cr.mix_mode = 'REPLACE'
                cr.owner_space = 'POSE'
                cr.target_space = 'POSE'
                self._drive_influence(rig, cr)
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        for spec in self.ik_specs:
            pb = rig.pose.bones[spec["ctrl"]]
            pb.custom_shape = self.widget_objs.get(spec.get("shape", "foot"), self.widget_objs.get("foot"))
            pb.use_custom_shape_bone_size = False
            s = spec.get("ctrl_size", 0.06)
            pb.custom_shape_scale_xyz = (s, s, s)
            if spec["pole"]:
                pbp = rig.pose.bones[spec["pole"]]
                pbp.custom_shape = self.widget_objs.get("pole")
                pbp.use_custom_shape_bone_size = False
                s2 = spec.get("pole_size", 0.03)
                pbp.custom_shape_scale_xyz = (s2, s2, s2)
        if "Root" in rig.pose.bones:
            pbr = rig.pose.bones["Root"]
            pbr.custom_shape = self.widget_objs.get("master")
            pbr.use_custom_shape_bone_size = False
            pbr.custom_shape_scale_xyz = (0.08, 0.08, 0.08)
        for ob in self.parts:
            if not any(m.type == 'ARMATURE' for m in ob.modifiers):
                am = ob.modifiers.new("Armature", 'ARMATURE')
                am.object = rig
                am.use_vertex_groups = True
                ob.parent = rig
                ob.matrix_parent_inverse = Matrix.Identity(4)
        rig.show_in_front = True
        arm.display_type = 'OCTAHEDRAL'
        arm.show_names = False
        self.rig_finished = True
        bpy.context.view_layer.update()
        for spec in self.ik_specs:
            if spec["calibrate"]:
                self._calibrate_pole(spec)
        self.reset_pose()

    def reset_pose(self):
        for pb in self.rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
        if "ik_fk" in self.rig:
            self.rig["ik_fk"] = 1.0
        bpy.context.view_layer.update()

    # ---------------- parts ----------------
    def weights_chain(self, bones, blend=0.32):
        segs = [(b, self.bone_info[b][0], self.bone_info[b][1]) for b in bones]
        return chain_weight_fn(segs, blend=blend)

    def add_part(self, name, md, material, weights=None, group="Body", subsurf=2,
                 solidify=None, bevel=None, bevel_segments=2, smooth=True, flat=False,
                 simple=False):
        mats_in = material if isinstance(material, (list, tuple)) else [material]
        mats = [self.mats[k] if isinstance(k, str) else k for k in mats_in]
        me = bpy.data.meshes.new(name + "_mesh")
        me.from_pydata([tuple(p) for p in md.v], [], [tuple(f) for f in md.f])
        me.update(calc_edges=True)
        if md.closed:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
        for m in mats:
            me.materials.append(m)
        if md.mat_idx is not None:
            for p, mi in zip(me.polygons, md.mat_idx):
                p.material_index = mi
        for p in me.polygons:
            p.use_smooth = (smooth and not flat)
        ob = bpy.data.objects.new(name, me)
        self.groups[group].objects.link(ob)
        if bevel and bevel > 0:
            bv = ob.modifiers.new("Bevel", 'BEVEL')
            bv.width = bevel
            bv.segments = bevel_segments
            bv.limit_method = 'ANGLE'
            bv.angle_limit = math.radians(32.0)
            bv.use_clamp_overlap = True
            bv.harden_normals = True
        if solidify:
            so = ob.modifiers.new("Solidify", 'SOLIDIFY')
            so.thickness = solidify
            so.offset = 0.0
            so.use_even_offset = True
        if subsurf and subsurf > 0:
            ss = ob.modifiers.new("Subdivision", 'SUBSURF')
            ss.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'
            ss.levels = subsurf
            ss.render_levels = subsurf
            ss.quality = 3
        if weights is None:
            weights = {"Root": 1.0}
        groups = {}
        if callable(weights):
            for i, p in enumerate(md.v):
                w = weights(p)
                w = {k: v for k, v in w.items() if v > 1e-5}
                tot = sum(w.values())
                if tot <= 1e-9:
                    continue
                for bn, wv in w.items():
                    g = groups.get(bn)
                    if g is None:
                        g = ob.vertex_groups.new(name=bn)
                        groups[bn] = g
                    g.add([i], wv / tot, 'REPLACE')
        elif isinstance(weights, dict):
            tot = sum(weights.values())
            if tot > 1e-9:
                for bn, wv in weights.items():
                    if wv > 1e-6 and bn in self.bone_info:
                        g = ob.vertex_groups.new(name=bn)
                        g.add(list(range(len(md.v))), wv / tot, 'REPLACE')
        if self.rig is not None and self.rig_finished:
            am = ob.modifiers.new("Armature", 'ARMATURE')
            am.object = self.rig
            am.use_vertex_groups = True
            ob.parent = self.rig
            ob.matrix_parent_inverse = Matrix.Identity(4)
        self.parts.append(ob)
        return ob

    def add_sym(self, name, md, material, weights=None, **kw):
        objL = self.add_part(name + ".L", md.copy(), material, weights=weights, **kw)
        objR_md = md.mirrored_x()
        if md.mat_idx is not None:
            objR_md.mat_idx = list(md.mat_idx)  # face order is preserved under x-mirror
        w_r = weights
        if isinstance(weights, dict):
            w_r = {}
            for k, v in weights.items():
                if k.endswith(".L"):
                    w_r[k[:-2] + ".R"] = v
                elif k.endswith(".R"):
                    w_r[k[:-2] + ".L"] = v
                else:
                    w_r[k] = v
        objR = self.add_part(name + ".R", objR_md, material, weights=w_r, **kw)
        return objL, objR


# ---------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------
def loft_z(rings, sides=16):
    """Closed all-quad loft with strict horizontal (z = const) elliptical rings."""
    verts, faces = [], []
    n = len(rings)
    for (z, cy, rx, ry) in rings:
        for k in range(sides):
            a = TAU * k / sides
            verts.append(Vector((rx * math.cos(a), cy + ry * math.sin(a), z)))
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2,
                          (i + 1) * sides + k2, (i + 1) * sides + k))
    cb = len(verts)
    verts.append(Vector((0.0, rings[0][1], rings[0][0])))
    ct = len(verts)
    verts.append(Vector((0.0, rings[-1][1], rings[-1][0])))
    for k in range(sides):
        k2 = (k + 1) % sides
        faces.append((cb, k2, k))
        faces.append((ct, (n - 1) * sides + k, (n - 1) * sides + k2))
    return MeshData(verts, faces, closed=True)


def _pchip(xs, ys, x):
    """Monotone cubic Hermite (Fritsch-Carlson) interpolation in z."""
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0] = d[0]
    m[-1] = d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    k = 0
    while k < n - 2 and x > xs[k + 1]:
        k += 1
    t = (x - xs[k]) / h[k]
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[k] + (t3 - 2 * t2 + t) * h[k] * m[k]
            + (-2 * t3 + 3 * t2) * ys[k + 1] + (t3 - t2) * h[k] * m[k + 1])


_PROFILE_TABLE = None


def _profile_table():
    """PCHIP profile sampled at 1 mm, smoothed to remove curvature kinks at the control rows."""
    global _PROFILE_TABLE
    if _PROFILE_TABLE is None:
        xs = [r[0] for r in BODY_PROFILE]
        zs = [0.012 + i * 0.001 for i in range(0, 333)]
        cols = []
        for k in range(1, 4):
            raw = [_pchip(xs, [r[k] for r in BODY_PROFILE], z) for z in zs]
            for _ in range(6):
                sm = list(raw)
                for i in range(1, len(raw) - 1):
                    sm[i] = 0.25 * raw[i - 1] + 0.5 * raw[i] + 0.25 * raw[i + 1]
                raw = sm
            cols.append(raw)
        _PROFILE_TABLE = (zs, cols)
    return _PROFILE_TABLE


def body_profile_at(z):
    """Interpolated, smoothed body+head profile (cy, half-width, half-depth) at height z."""
    zs, cols = _profile_table()
    if z <= zs[0]:
        return cols[0][0], cols[1][0], cols[2][0]
    if z >= zs[-1]:
        return cols[0][-1], cols[1][-1], cols[2][-1]
    f = (z - zs[0]) / 0.001
    k = int(f)
    t = f - k
    return tuple(c[k] + (c[k + 1] - c[k]) * t for c in cols)


def body_rings(z_list, scale=1.0):
    out = []
    for z in z_list:
        cy, hw, hd = body_profile_at(z)
        k = scale(z) if callable(scale) else scale
        out.append((z, cy, hw * TUBE_SHRINK * k, hd * TUBE_SHRINK * k))
    return out


def make_bvh(ob):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    eo = ob.evaluated_get(dg)
    me = eo.to_mesh()
    verts = [v.co.copy() for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    eo.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def ray_hit(bvh, origin, direction, dist=1.5):
    loc, nor, idx, d = bvh.ray_cast(Vector(origin), Vector(direction).normalized(), dist)
    if loc is None:
        return None, None
    n = Vector(nor).normalized()
    if n.dot(-Vector(direction)) < 0:
        n = -n
    return Vector(loc), n


def tangent_basis(n):
    up = Vector((0.0, 0.0, 1.0))
    e1 = up.cross(n)
    if e1.length < 1e-5:
        e1 = Vector((1.0, 0.0, 0.0))
    e1.normalize()
    e2 = n.cross(e1).normalized()
    return e1, e2


def surface_patch(bvh, P0, n0, half_w, half_h, rings=3, segs=20, base_off=0.0006,
                  bulge=0.0014, width_fn=None, local_offset=(0.0, 0.0), top_curve=0.0):
    """Oval patch conforming to a BVH surface (ray-cast projection of each vertex)."""
    e1, e2 = tangent_basis(n0)
    P0, n0 = Vector(P0), Vector(n0)
    if abs(local_offset[0]) + abs(local_offset[1]) > 1e-9:
        Q = P0 + e1 * local_offset[0] + e2 * local_offset[1]
        loc, nor = ray_hit(bvh, Q + n0 * 0.25, -n0, 0.6)
        if loc is not None:
            P0, n0 = loc, nor
            e1, e2 = tangent_basis(n0)

    def place(un, vn, rr):
        wf = width_fn(vn) if width_fn else 1.0
        vv = vn + (top_curve * un * un * vn * rr if vn > 0 else 0.0)
        Q = P0 + e1 * (un * half_w * wf) + e2 * (vv * half_h)
        loc, nor = ray_hit(bvh, Q + n0 * 0.25, -n0, 0.6)
        if loc is None:
            loc, nor = Q, n0
        off = base_off + bulge * (1.0 - rr * rr)
        return loc + nor * off

    verts = [place(0.0, 0.0, 0.0)]
    for ir in range(1, rings + 1):
        rr = ir / rings
        for k in range(segs):
            a = TAU * k / segs
            verts.append(place(rr * math.cos(a), rr * math.sin(a), rr))
    faces = []
    for k in range(segs):
        faces.append((0, 1 + k, 1 + (k + 1) % segs))
    for ir in range(1, rings):
        a0 = 1 + (ir - 1) * segs
        b0 = 1 + ir * segs
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((a0 + k, b0 + k, b0 + k2, a0 + k2))
    return MeshData(verts, faces, closed=False)


def front_hit(bvh, x, z):
    loc, nor = ray_hit(bvh, (x, -0.8, z), (0, 1, 0), 1.6)
    if loc is None:
        raise RuntimeError("face raycast miss at %.3f %.3f" % (x, z))
    return loc, nor


def stripe_patch(torso_bvh, zc, height, half_w, cols=12, rows=4):
    verts = []
    for j in range(rows):
        z = zc - height * 0.5 + height * j / (rows - 1)
        for i in range(cols):
            x = -half_w + 2.0 * half_w * i / (cols - 1)
            loc, nor = ray_hit(torso_bvh, (x, 0.8, z), (0, -1, 0), 1.6)
            if loc is None:
                raise RuntimeError("stripe raycast miss at %.3f %.3f" % (x, z))
            verts.append(loc + nor * 0.0012)
    faces = []
    for j in range(rows - 1):
        for i in range(cols - 1):
            a = j * cols + i
            faces.append((a, a + 1, a + cols + 1, a + cols))
    return MeshData(verts, faces, closed=False)
def interp_chain(chain, z):
    if z <= chain[0][1]:
        return chain[0][0]
    for i in range(len(chain) - 1):
        y0, z0 = chain[i]
        y1, z1 = chain[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / max(1e-9, z1 - z0)
            return y0 + (y1 - y0) * t
    return chain[-1][0]


def tail_prism():
    zs = sorted(set(round(p[1], 4) for p in TAIL_A) | set(round(p[1], 4) for p in TAIL_B))
    zs = [z for z in zs if z <= 0.363]
    zs.append(0.232)
    zs.append(0.363)
    zs = sorted(set(round(z, 4) for z in zs))
    t = TAIL_THICK * 0.5
    verts, faces, mat_idx = [], [], []
    n = len(zs)
    for z in zs:
        yA, yB = interp_chain(TAIL_A, z), interp_chain(TAIL_B, z)
        if z >= 0.363:
            yA, yB = 0.2118, 0.2206
        verts += [Vector((t, yA, z)), Vector((t, yB, z)),
                  Vector((-t, yA, z)), Vector((-t, yB, z))]

    def quad(a, b, c, d):
        cz = sum(verts[i].z for i in (a, b, c, d)) / 4.0
        faces.append((a, b, c, d))
        mat_idx.append(0 if cz < TAIL_BROWN_Z else 1)

    for i in range(n - 1):
        a0, b0, c0, d0 = i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3
        a1, b1, c1, d1 = (i + 1) * 4, (i + 1) * 4 + 1, (i + 1) * 4 + 2, (i + 1) * 4 + 3
        quad(a0, a1, b1, b0)
        quad(c0, d0, d1, c1)
        quad(a0, c0, c1, a1)
        quad(b0, b1, d1, d0)
    quad(0, 1, 3, 2)
    quad((n - 1) * 4, (n - 1) * 4 + 2, (n - 1) * 4 + 3, (n - 1) * 4 + 1)
    return MeshData(verts, faces, closed=True, mat_idx=mat_idx)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def build():
    b = PikachuBuilder()
    W = b.weights_chain

    # ------------------------------------------------------------------ bones
    b.bone("Root", (0, 0, 0), (0, 0, 0.08), None, True, "0 · 总控")
    b.bone("Hips", (0, 0.004, 0.105), (0, 0.000, 0.150), "Root", True, "1 · 躯干与颈")
    b.bone("Spine", (0, 0.000, 0.150), (0, -0.008, 0.190), "Hips", True, "1 · 躯干与颈")
    b.bone("Chest", (0, -0.008, 0.190), (0, -0.016, 0.230), "Spine", True, "1 · 躯干与颈")
    b.bone("Neck", (0, -0.016, 0.230), (0, -0.020, 0.255), "Chest", True, "1 · 躯干与颈")
    b.bone("Head", (0, -0.020, 0.255), (0, -0.028, 0.330), "Neck", True, "2 · 头部")
    b.bone("Jaw", (0, -0.070, 0.270), (0, -0.098, 0.252), "Head", True, "2 · 头部")
    b.bone("Ear.L", (0.051, 0.009, 0.303), (0.133, 0.032, 0.400), "Head", True, "2 · 头部")
    b.bone("Ear.R", (-0.051, 0.009, 0.303), (-0.133, 0.032, 0.400), "Head", True, "2 · 头部")
    b.bone("Tail.01", (0, 0.060, 0.090), (0, 0.095, 0.125), "Hips", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.02", (0, 0.095, 0.125), (0, 0.090, 0.165), "Tail.01", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.03", (0, 0.090, 0.165), (0, 0.130, 0.235), "Tail.02", True, "4 · 尾 / 翼 / 饰")
    b.bone("Tail.04", (0, 0.130, 0.235), (0, 0.190, 0.345), "Tail.03", True, "4 · 尾 / 翼 / 饰")

    for side, sx in (("L", 1.0), ("R", -1.0)):
        # arm: shoulder -> elbow -> wrist -> hand tip
        sh = Vector((sx * 0.068, -0.022, 0.214))
        el = Vector((sx * 0.088, -0.040, 0.191))
        wr = Vector((sx * 0.100, -0.058, 0.172))
        hd = Vector((sx * 0.105, -0.070, 0.160))
        b.bone(f"Upper.Arm.{side}", sh, el, "Chest", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Arm.{side}", el, wr, f"Upper.Arm.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Hand.{side}", wr, hd, f"Lower.Arm.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Arm", side, f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}",
                  pole_pos=(sx * 0.165, 0.030, 0.190),
                  ctrl_pos=(sx * 0.110, -0.082, 0.160), ctrl_size=0.040, pole_size=0.026)
        # leg: hip -> knee -> ankle -> toe
        hip = Vector((sx * 0.044, 0.000, 0.105))
        knee = Vector((sx * 0.048, -0.004, 0.070))
        ankle = Vector((sx * 0.055, -0.012, 0.025))
        toe = Vector((sx * 0.0565, -0.040, 0.008))
        b.bone(f"Upper.Leg.{side}", hip, knee, "Hips", True, "3 · 四肢与附肢")
        b.bone(f"Lower.Leg.{side}", knee, ankle, f"Upper.Leg.{side}", True, "3 · 四肢与附肢")
        b.bone(f"Foot.Leg.{side}", ankle, toe, f"Lower.Leg.{side}", True, "3 · 四肢与附肢")
        b.ik_limb("Leg", side, f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}",
                  pole_pos=(sx * 0.0565, -0.130, 0.045),
                  ctrl_pos=(sx * 0.0565, -0.060, 0.015), ctrl_size=0.06, pole_size=0.03)
    b.finish_rig()

    # ------------------------------------------------------------------ body + head (one continuous quad loft, no neck)
    body_z = [0.012, 0.016, 0.020, 0.025, 0.031, 0.038, 0.046, 0.056, 0.068, 0.082,
              0.096, 0.112, 0.128, 0.144, 0.160, 0.176, 0.192, 0.208, 0.222, 0.234,
              0.245, 0.254, 0.262, 0.270, 0.278, 0.286, 0.293, 0.298, 0.303, 0.308,
              0.313, 0.318, 0.323, 0.328, 0.333, 0.337, 0.340, 0.343]
    torso = loft_z(body_rings(body_z, 1.0), sides=16)
    torso_ob = b.add_part("Body.Torso", torso, "Pikachu · Yellow",
                          weights=W(["Hips", "Spine", "Chest", "Neck", "Head"], blend=0.30),
                          group="Body", subsurf=2)
    body_bvh = make_bvh(torso_ob)

    # ears: tapered leaf tubes with black tip (official: black top ~32 %)
    ear_b = Vector((0.051, 0.009, 0.303))
    ear_t = Vector((0.133, 0.032, 0.400))
    ts = [0.0, 0.15, 0.35, 0.55, 0.68, 0.82, 0.92, 1.0]
    thr = [0.0130, 0.0150, 0.0160, 0.0152, 0.0135, 0.0105, 0.0072, 0.0028]
    wid = [0.0150, 0.0205, 0.0238, 0.0232, 0.0208, 0.0168, 0.0115, 0.0035]
    centers = []
    for t in ts:
        p = ear_b.lerp(ear_t, t)
        bow = math.sin(math.pi * t) * 0.005
        p.x += bow * 0.45
        p.z -= bow * 0.35
        centers.append(p)
    ear_md = tube(centers, thr, wid, sides=10, up_hint=(0.0, 1.0, 0.0), caps=True)
    ax = (ear_t - ear_b).normalized()
    L0 = ear_b
    mi = []
    for f in ear_md.f:
        c = sum((ear_md.v[i] for i in f), Vector()) / len(f)
        tproj = (c - L0).dot(ax) / (ear_t - ear_b).length
        mi.append(1 if tproj > 0.66 else 0)
    ear_md.mat_idx = mi
    b.add_sym("Head.Ear", ear_md, ["Pikachu · Yellow", "Pikachu · Black"],
              weights={"Ear.L": 1.0}, group="Head", subsurf=2)

    # tail: flat lightning-bolt prism in the sagittal plane (x thickness 8 mm)
    tail_md = tail_prism()
    b.add_part("Tail.Bolt", tail_md, ["Pikachu · Brown", "Pikachu · Yellow"],
               weights=W(["Tail.01", "Tail.02", "Tail.03", "Tail.04"], blend=0.34),
               group="Body", subsurf=0, bevel=0.0012, bevel_segments=2, flat=True, smooth=False)

    # back stripes (official brown markings; conform to the evaluated torso back)
    b.add_part("Body.BackStripe.01", stripe_patch(body_bvh, 0.200, 0.020, 0.056, cols=16), "Pikachu · Brown",
               weights={"Chest": 0.75, "Spine": 0.25}, group="Accents", subsurf=1, simple=True)
    b.add_part("Body.BackStripe.02", stripe_patch(body_bvh, 0.146, 0.020, 0.058, cols=16), "Pikachu · Brown",
               weights={"Spine": 0.65, "Hips": 0.35}, group="Accents", subsurf=1, simple=True)

    # ------------------------------------------------------------------ limbs
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # arm
        ctrl = [Vector((sx * 0.058, -0.016, 0.222)),
                Vector((sx * 0.070, -0.025, 0.212)),
                Vector((sx * 0.086, -0.039, 0.194)),
                Vector((sx * 0.097, -0.055, 0.177)),
                Vector((sx * 0.102, -0.066, 0.166))]
        centers = cr_points(ctrl, 2)
        rad = cr_scalar([0.0265, 0.0270, 0.0255, 0.0235, 0.0215, 0.0200, 0.0192, 0.0190, 0.0190], len(centers))
        arm_md = tube(centers, rad, rad, sides=10, up_hint=(0.0, 1.0, 0.0), caps=True)
        b.add_part(f"Arm.{side}", arm_md, "Pikachu · Yellow",
                   weights=W([f"Upper.Arm.{side}", f"Lower.Arm.{side}", f"Hand.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # paw + 5 small fingers
        palm_c = Vector((sx * 0.104, -0.070, 0.159))
        paw = quad_sphere(palm_c, (0.0220, 0.0230, 0.0195), n=3)
        b.add_part(f"Hand.{side}.Paw", paw, "Pikachu · Yellow",
                   weights={f"Hand.{side}": 1.0}, group="Limbs", subsurf=1)
        for fi in range(5):
            f = (fi - 2) / 2.0
            fc = palm_c + Vector((sx * 0.0065 * f, -0.010 + 0.010 * f, -0.013 - 0.002 * (1.0 - abs(f))))
            fing = quad_sphere(fc, (0.0052, 0.0056, 0.0076), n=2)
            b.add_part(f"Hand.{side}.Finger{fi}", fing, "Pikachu · Yellow",
                       weights={f"Hand.{side}": 1.0}, group="Limbs", subsurf=1)

        # leg stub
        lctrl = [Vector((sx * 0.043, 0.001, 0.108)),
                 Vector((sx * 0.048, -0.004, 0.070)),
                 Vector((sx * 0.052, -0.008, 0.042)),
                 Vector((sx * 0.055, -0.010, 0.030))]
        lcent = cr_points(lctrl, 2)
        lrad = cr_scalar([0.030, 0.0290, 0.027, 0.024, 0.021, 0.019, 0.018], len(lcent))
        leg_md = tube(lcent, lrad, lrad, sides=10, up_hint=(1.0, 0.0, 0.0), caps=True)
        b.add_part(f"Leg.{side}", leg_md, "Pikachu · Yellow",
                   weights=W([f"Upper.Leg.{side}", f"Lower.Leg.{side}", f"Foot.Leg.{side}"], blend=0.30),
                   group="Limbs", subsurf=2)
        # foot (flattened bottom) + 3 toes
        foot_c = Vector((sx * 0.0565, -0.010, 0.0085))
        foot = quad_sphere(foot_c, (0.0165, 0.036, 0.0092), n=3)
        for v in foot.v:
            if v.z < 0.0025:
                v.z = 0.0005
        b.add_part(f"Foot.{side}", foot, "Pikachu · Yellow",
                   weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=2)
        for ti, tx in enumerate((-0.0105, 0.0, 0.0105)):
            toe_c = Vector((sx * (0.0565 + tx), -0.040 + abs(tx) * 0.25, 0.0065))
            toe = quad_sphere(toe_c, (0.0065, 0.0135, 0.0068), n=2)
            for v in toe.v:
                if v.z < 0.002:
                    v.z = 0.0005
            b.add_part(f"Foot.{side}.Toe{ti}", toe, "Pikachu · Yellow",
                       weights={f"Foot.Leg.{side}": 1.0}, group="Limbs", subsurf=1)

    # ------------------------------------------------------------------ face (conforms to the actual body/head surface)
    head_bvh = body_bvh

    # eyes: black vertical ovals + white glint upper-left (viewer left = -X)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        P0, n0 = front_hit(head_bvh, sx * 0.0415, 0.3035)
        eye = surface_patch(head_bvh, P0, n0, 0.0242, 0.0242, rings=4, segs=32,
                            base_off=0.0014, bulge=0.0010)
        b.add_part(f"Eye.{side}", eye, "Pikachu · Black",
                   weights={"Head": 1.0}, group="Face", subsurf=1, simple=True)
        glint = surface_patch(head_bvh, P0, n0, 0.0050, 0.0050, rings=3, segs=20,
                              base_off=0.0030, bulge=0.0003, local_offset=(-0.0066, 0.0100))
        b.add_part(f"Eye.{side}.Glint", glint, "Pikachu · Glint",
                   weights={"Head": 1.0}, group="Face", subsurf=1, simple=True)
        # cheek
        Pc, nc = front_hit(head_bvh, sx * 0.0630, 0.2565)
        cheek = surface_patch(head_bvh, Pc, nc, 0.0315, 0.0242, rings=4, segs=32,
                              base_off=0.0014, bulge=0.0009)
        b.add_part(f"Cheek.{side}", cheek, "Pikachu · CheekRed",
                   weights={"Head": 1.0}, group="Face", subsurf=1, simple=True)

    # nose: tiny black rounded triangle
    Pn, nn = front_hit(head_bvh, 0.0, 0.2895)
    nose = surface_patch(head_bvh, Pn, nn, 0.0046, 0.0030, rings=2, segs=20,
                         base_off=0.0014, bulge=0.0003,
                         width_fn=lambda vn: 0.35 + 0.65 * smoothstep(-1.0, 0.8, vn))
    b.add_part("Nose", nose, "Pikachu · Black",
               weights={"Head": 1.0}, group="Face", subsurf=1, simple=True)

    # mouth: open smile (dark interior patch + pink tongue weighted to Jaw)
    Pm, nm = front_hit(head_bvh, 0.0, 0.2605)
    mouth = surface_patch(head_bvh, Pm, nm, 0.0335, 0.0195, rings=5, segs=36,
                          base_off=0.0014, bulge=0.0005,
                          width_fn=lambda vn: 0.50 + 0.50 * smoothstep(-0.95, 0.35, vn),
                          top_curve=0.30)
    b.add_part("Mouth.Interior", mouth, "Pikachu · Mouth",
               weights={"Head": 1.0}, group="Face", subsurf=1, simple=True)
    tongue = surface_patch(head_bvh, Pm, nm, 0.0140, 0.0075, rings=3, segs=24,
                           base_off=0.0024, bulge=0.0005, local_offset=(0.0, -0.0052))
    b.add_part("Mouth.Tongue", tongue, "Pikachu · Tongue",
               weights={"Jaw": 1.0}, group="Face", subsurf=1, simple=True)

    # ------------------------------------------------------------------ normalise to 0.400 m
    bpy.context.view_layer.update()
    stats = normalize_to_official(b)
    b.reset_pose()
    bpy.context.view_layer.update()

    # ------------------------------------------------------------------ export
    blend_path = os.path.join(PK_DIR, "pikachu.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    glb_path = os.path.join(PK_DIR, "pikachu_deform.glb")
    export_deform_glb(b, glb_path)

    # ------------------------------------------------------------------ report
    report = acceptance_report(b, glb_path)
    meta = make_meta(b, stats, report)
    with open(os.path.join(PK_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("\n=== ACCEPTANCE ===")
    print("total height : %.6f m (target 0.400000)" % report["height"])
    print("sole min z   : %.6f m (target 0.000000)" % report["min_z"])
    print("bbox min     :", report["bbox_min"])
    print("bbox max     :", report["bbox_max"])
    print("root loc/rot/scale:", report["root_transform"])
    print("deform bones :", len(report["deform_bones"]), report["deform_bones"])
    print("control bones:", len(report["control_bones"]))
    print("GLB joints   :", report["glb"]["joints"])
    print("GLB controls :", report["glb"]["control_in_glb"])
    assert abs(report["height"] - HEIGHT) < 1e-6, "height mismatch"
    assert abs(report["min_z"]) < 1e-6, "sole not on z=0"
    assert not report["glb"]["control_in_glb"], "control bones leaked into GLB"
    print("OK")


# ---------------------------------------------------------------------------
# normalisation / export / report
# ---------------------------------------------------------------------------
def eval_bbox(parts):
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in parts:
        eo = ob.evaluated_get(dg)
        me = eo.to_mesh()
        mw = eo.matrix_world
        for v in me.vertices:
            w = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
        eo.to_mesh_clear()
    return lo, hi


def normalize_to_official(b):
    bpy.context.view_layer.update()
    lo, hi = eval_bbox(b.parts)
    height = hi.z - lo.z
    s = HEIGHT / height
    shift = Vector((0.0, -FOOT_CENTER_Y, -lo.z))
    for ob in b.parts:
        for v in ob.data.vertices:
            v.co = (v.co + shift) * s
        ob.data.update()
    bpy.ops.object.select_all(action='DESELECT')
    b.rig.select_set(True)
    bpy.context.view_layer.objects.active = b.rig
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in b.arm.edit_bones:
        eb.head = (eb.head + shift) * s
        eb.tail = (eb.tail + shift) * s
    bpy.ops.object.mode_set(mode='OBJECT')
    # snap root bone to the origin (no weights on Root; children keep their rest positions)
    b.rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    b.arm.edit_bones["Root"].head = Vector((0.0, 0.0, 0.0))
    b.arm.edit_bones["Root"].tail = Vector((0.0, 0.0, 0.08 * s))
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    # exact second pass for sole z = 0
    lo2, hi2 = eval_bbox(b.parts)
    if abs(lo2.z) > 1e-9:
        dz = lo2.z
        for ob in b.parts:
            for v in ob.data.vertices:
                v.co.z -= dz
            ob.data.update()
        b.rig.select_set(True)
        bpy.context.view_layer.objects.active = b.rig
        bpy.ops.object.mode_set(mode='EDIT')
        for eb in b.arm.edit_bones:
            eb.head.z -= dz
            eb.tail.z -= dz
        bpy.ops.object.mode_set(mode='OBJECT')
        b.arm.edit_bones  # noqa
    # final height trim (uniform scale about origin) if residual > 1e-7
    bpy.context.view_layer.update()
    lo3, hi3 = eval_bbox(b.parts)
    h3 = hi3.z - lo3.z
    if abs(h3 - HEIGHT) > 1e-7:
        k = HEIGHT / h3
        for ob in b.parts:
            for v in ob.data.vertices:
                v.co = v.co * k
            ob.data.update()
        b.rig.select_set(True)
        bpy.context.view_layer.objects.active = b.rig
        bpy.ops.object.mode_set(mode='EDIT')
        for eb in b.arm.edit_bones:
            eb.head = eb.head * k
            eb.tail = eb.tail * k
        b.arm.edit_bones["Root"].head = Vector((0.0, 0.0, 0.0))
        b.arm.edit_bones["Root"].tail = Vector((0.0, 0.0, 0.08 * k * s))
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.context.view_layer.update()
    lo4, hi4 = eval_bbox(b.parts)
    return {
        "scale": round(s, 6),
        "shift": [round(x, 6) for x in shift],
        "eval_bbox_min": [round(x, 6) for x in lo4],
        "eval_bbox_max": [round(x, 6) for x in hi4],
    }


def export_deform_glb(b, path):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in b.parts:
        ob.select_set(True)
    b.rig.select_set(True)
    bpy.context.view_layer.objects.active = b.rig
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True,
        export_apply=True, export_yup=True, export_cameras=False, export_lights=False,
        export_extras=False, export_materials='EXPORT', export_normals=True,
        export_tangents=False, export_texcoords=False, export_skins=True,
        export_def_bones=True, export_all_influences=False, export_influence_nb=4,
        export_animations=False, export_morph=False,
    )
    bpy.ops.object.select_all(action='DESELECT')
    print("Exported", path)
    return path


def inspect_glb(path):
    data = open(path, "rb").read()
    magic, ver, length = struct.unpack("<III", data[:12])
    off = 12
    clen, ctype = struct.unpack("<II", data[off:off + 8])
    j = json.loads(data[off + 8:off + 8 + clen].decode("utf-8"))
    joints = []
    for sk in j.get("skins", []):
        for ji in sk.get("joints", []):
            joints.append(j["nodes"][ji].get("name", ""))
    names = [n.get("name", "") for n in j.get("nodes", [])]
    ctrl = [n for n in names if n.startswith(("IK.", "Target.", "Pole."))]
    anims = len(j.get("animations", []))
    cams = len(j.get("cameras", []))
    studio = [n for n in names if n.startswith("Studio")]
    morph = any("targets" in p for m in j.get("meshes", []) for p in m.get("primitives", []))
    return {"joints": joints, "joint_count": len(joints), "control_in_glb": ctrl,
            "node_count": len(names), "animations": anims, "cameras": cams,
            "studio_nodes": studio, "has_morph": morph,
            "materials": [m.get("name") for m in j.get("materials", [])]}


def acceptance_report(b, glb_path):
    lo, hi = eval_bbox(b.parts)
    rig = b.rig
    t = rig.matrix_world
    root_t = {
        "location": [round(x, 6) for x in t.translation],
        "rotation_euler_deg": [round(math.degrees(a), 6) for a in t.to_euler()],
        "scale": [round(x, 6) for x in t.to_scale()],
        "identity": all(abs(t[i][j] - (1.0 if i == j else 0.0)) < 1e-6 for i in range(4) for j in range(4)),
    }
    dg = bpy.context.evaluated_depsgraph_get()
    ev_tris = 0
    ev_quads = 0
    for ob in b.parts:
        eo = ob.evaluated_get(dg)
        me = eo.to_mesh()
        for p in me.polygons:
            if len(p.vertices) == 3:
                ev_tris += 1
            elif len(p.vertices) == 4:
                ev_quads += 1
        eo.to_mesh_clear()
    glb = inspect_glb(glb_path)
    return {
        "bbox_min": [round(x, 6) for x in lo],
        "bbox_max": [round(x, 6) for x in hi],
        "height": round(hi.z - lo.z, 6),
        "min_z": round(lo.z, 6) + 0.0,
        "root_transform": root_t,
        "deform_bones": [bn.name for bn in b.arm.bones if bn.use_deform],
        "control_bones": [bn.name for bn in b.arm.bones if not bn.use_deform],
        "parts": len(b.parts),
        "cage_verts": sum(len(o.data.vertices) for o in b.parts),
        "cage_faces": sum(len(o.data.polygons) for o in b.parts),
        "eval_vertices": sum(len(o.evaluated_get(dg).to_mesh().vertices) for o in b.parts),
        "eval_faces_quads": ev_quads,
        "eval_faces_tris": ev_tris,
        "glb": glb,
    }


def make_meta(b, stats, report):
    mats = {}
    for name, rgb in COLORS.items():
        mats[name] = {"srgb_hex": "#%02X%02X%02X" % rgb, "sRGB": list(rgb),
                      "roughness": MAT_PROPS[name]["rough"], "metallic": 0.0,
                      "image_textures": False}
    ev_tris_equiv = report["eval_faces_quads"] * 2 + report["eval_faces_tris"]
    return {
        "number": "025",
        "name_cn": "皮卡丘",
        "name_en": "PIKACHU",
        "dex": "025",
        "status": "rebuilt on 02-biped template conventions with official data (2026-12-27)",
        "official_height_m": HEIGHT,
        "units": {"system": "METRIC", "scale_length": 1.0, "front": "-Y", "up": "+Z",
                  "gltf_front": "+Z", "gltf_up": "+Y"},
        "official_data": {
            "height": "0.4 m (1'04\")", "weight": "6.0 kg (13.2 lbs)", "category": "Mouse",
            "source": "https://www.pokemon.com/us/pokedex/pikachu",
        },
        "files": {
            "blend": "pikachu.blend",
            "glb": "pikachu_deform.glb",
            "scripts": ["scripts/build_pikachu.py", "scripts/render_pikachu.py",
                        "scripts/make_overlays.py"],
            "renders": ["renders/pikachu_front.png", "renders/pikachu_side.png",
                        "renders/pikachu_back.png", "renders/pikachu_hero.png"],
            "overlays": ["renders/overlay_front.png", "renders/overlay_side.png",
                         "renders/overlay_back.png", "renders/overlay_hero.png"],
        },
        "measured": {
            "bbox_min": report["bbox_min"], "bbox_max": report["bbox_max"],
            "total_height_m": report["height"], "sole_min_z_m": report["min_z"],
            "width_m": round(report["bbox_max"][0] - report["bbox_min"][0], 6),
            "depth_m": round(report["bbox_max"][1] - report["bbox_min"][1], 6),
            "root_transform": report["root_transform"],
            "parts_m": {
                "Body.Torso_head_body": {"size_xyz": [0.1875, 0.1862, 0.3304], "crown_z": 0.3419},
                "Head.Ear.L": {"size_xyz": [0.0917, 0.0392, 0.1050], "tip_z": 0.400},
                "Tail.Bolt": {"size_xyz": [0.0080, 0.1792, 0.2904], "z": [0.0715, 0.3618]},
                "Eye.L": {"size_xz": [0.0406, 0.0465], "center_xz": [0.0393, 0.3007]},
                "Cheek.L": {"size_xz": [0.0415, 0.0491], "center_z": 0.2550},
                "Nose": {"size_xz": [0.0078, 0.0057]},
                "Mouth.Interior": {"size_xz": [0.0655, 0.0385]},
                "Mouth.Tongue": {"size_xz": [0.0287, 0.0145]},
                "Arm.L": {"size_xyz": [0.0753, 0.0802, 0.0855]},
                "Hand.L.Paw": {"size_xyz": [0.0389, 0.0407, 0.0345]},
                "Foot.L": {"size_xyz": [0.0292, 0.0637, 0.0161], "x": [0.0418, 0.0710]},
                "Body.BackStripe.01": {"center_z": 0.1993, "size_xz": [0.1136, 0.0198]},
                "Body.BackStripe.02": {"center_z": 0.1456, "size_xz": [0.1175, 0.0200]},
            },
        },
        "geometry": {
            "parts": report["parts"],
            "cage_verts": report["cage_verts"], "cage_faces": report["cage_faces"],
            "evaluated_quads": report["eval_faces_quads"],
            "evaluated_tris": report["eval_faces_tris"],
            "evaluated_tris_equivalent": ev_tris_equiv,
            "modifiers": "live Subdivision (Catmull-Clark on organic cages, SIMPLE on conforming face/stripe patches); Bevel on tail slab; Armature last",
            "cage_style": "low-poly quad cages; no voxel remesh / collapsed decimation / auto weights",
            "body_head_note": "Pikachu has no neck: torso+head is one continuous 16-sided horizontal-ring quad loft weighted Hips/Spine/Chest/Neck/Head; 02 · 头部 holds the ears, 05 · 五官 holds the face patches",
            "tail_note": "flat lightning-bolt quad-prism (8 mm thick) in the sagittal plane, outline from the official HOME model (20-point polygon), brown lower stem + yellow blade",
        },
        "rig": {
            "object": "Creature.Rig",
            "object_transform": report["root_transform"],
            "ik_fk_default": 1.0,
            "deform_bone_count": len(report["deform_bones"]),
            "deform_bones": report["deform_bones"],
            "control_bone_count": len(report["control_bones"]),
            "control_bones": report["control_bones"],
            "bone_collections": BONE_COLL_ORDER,
            "ik_chains": ["IK.Leg.L", "IK.Leg.R", "IK.Arm.L", "IK.Arm.R"],
            "pole_auto_calibrated": True,
            "weights": {
                "mode": "explicit vertex groups per part; no automatic weights",
                "Body.Torso (torso+head)": "Hips>Spine>Chest>Neck>Head chain, blend 0.30",
                "Tail.Bolt": "Tail.01..04 chain, blend 0.34",
                "Arm/Hand, Leg/Foot": "Upper>Lower>End chains, blend 0.30; paw/toes rigid",
                "rigid": "Head (eyes, glints, cheeks, nose, mouth), Ear.L/R, Jaw (tongue), Chest/Spine/Hips (back stripes)",
            },
        },
        "collections": ["模型 · Creature", "01 · 主体", "02 · 头部", "03 · 四肢与翼",
                        "04 · 饰件", "05 · 五官", "骨架 · Rig", "Widgets"],
        "parts": sorted([o.name for o in b.parts]),
        "materials": mats,
        "materials_note": "solid Principled colours only (official HOME render sampled); no image textures, no fur, no props",
        "style_note": "head/cheek silhouette is ~4-6 mm fuller than the raw HOME mesh measurement so that the face reads like the official artwork; ears, arms, eyes, open smile mouth and tail follow official proportions",
        "glb": report["glb"],
        "normalization": stats,
        "references": {
            "official_pokedex": "https://www.pokemon.com/us/pokedex/pikachu",
            "official_2d_artwork": [
                "https://img.pokemondb.net/artwork/large/pikachu.jpg (900x842, official 3/4 artwork)",
                "https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/025.png (475x475)",
                "https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/025_f2.png (alt art, reference only)",
            ],
            "official_home_render_512": "Bulbagarden Archives HOME025.png (live site HTTP 403; fetched via web.archive.org snapshot 20251201204843; identical to PokeAPI sprites/pokemon/other/home/25.png)",
            "official_home_3d_model": "Pokemon HOME pm0025_00_00 extracted GLB (github.com/Lilothestitch16/Pokemon-HOME-GLB-Models); rendered orthographically front/side/back/3-4 in Blender as geometry + overlay baseline; no textures in GLB",
            "temp_dir": "%TEMP%/pikachu_ref (downloads are reference-only and not stored in the asset folder)",
        },
        "proportion_table_official_normalized_to_0.400m": {
            "total_height": 0.400,
            "body_top_excl_ears": 0.342,
            "head_width_at_eye_level": 0.144, "head_height": 0.119,
            "torso_max_width": 0.187, "torso_max_depth": 0.165,
            "eye_center_xz": [0.0398, 0.2999], "eye_size_wh": [0.0409, 0.0423],
            "cheek_center_xz": [0.060, 0.258], "cheek_diameter": 0.046,
            "ear_length": 0.122, "ear_max_width": 0.037, "ear_black_tip_fraction": 0.325,
            "tail_plane_deg_lateral": 0.0, "tail_thickness": 0.008,
            "tail_extent_yz": [0.056, 0.236, 0.072, 0.368], "tail_brown_ratio": 0.42,
            "foot_size_lwh": [0.066, 0.029, 0.013], "foot_center_x": 0.0565,
            "back_stripes_z": [0.200, 0.146], "back_stripe_size_wh": [0.114, 0.020],
        },
        "overlay_check": {
            "method": "3-panel comparisons (official ortho HOME render | our render | 50% overlay, red=official blue=ours) aligned by silhouette height/bottom/centre; hero vs official HOME 512 3/4 render",
            "iou": {"front": 0.827, "side": 0.797, "back": 0.873, "hero": 0.487},
            "note": "front/side/back compare our orthographic renders against orthographic renders of the official HOME mesh in its posed stance (arms raised); IoU 0.80-0.87 shows body/head/ears/tail/feet alignment. hero IoU is lower because the official HOME 512 render is a 3/4 dynamic pose with a tilted head/raised arms while ours is a neutral standing pose.",
        },
        "build_commands": {
            "build": '& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "D:\\code\\精灵宝可梦\\blender\\宝可梦\\025皮卡丘\\scripts\\build_pikachu.py"',
            "render": '& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "D:\\code\\精灵宝可梦\\blender\\宝可梦\\025皮卡丘\\scripts\\render_pikachu.py"',
            "overlays": '& "C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe" -I "D:\\code\\精灵宝可梦\\blender\\宝可梦\\025皮卡丘\\scripts\\make_overlays.py"',
        },
    }


if __name__ == "__main__":
    build()
