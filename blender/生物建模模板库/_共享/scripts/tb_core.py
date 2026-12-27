# -*- coding: utf-8 -*-
"""tb_core — shared builder for the creature modeling template library.

Art direction: 卡通写实风 (cartoon-realistic), referencing the project's Arceus
model finish (pearl body, jewel emerald, gold trim, satin/gloss PBR, dark navy
studio) and the vivid, iconic creature colour language of Pokémon Emerald —
but in full, refined 3D.

Every template provides:
  * low-poly quad base cages kept editable with live Subdivision modifiers
  * separate named parts (body / head / limbs / accents) weighted to a clean
    game deform skeleton
  * a Blender control rig: IK targets + pole targets + IK/FK switch property
    (`rig["ik_fk"]`, 1 = IK controls, 0 = FK deform bones)
  * a dark-navy studio scene + auto-framed camera for preview renders
  * a deform-only GLB export (`export_def_bones=True`, no controls/studio)
"""
import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Matrix

from tb_shapes import (
    TAU, MeshData, bezier, qbezier, cr_scalar, cr_points, sample_controls,
    rot_from_z, frame_matrix, quad_sphere, append_quad_sphere, tube, blade,
    feather, torus, lathe, gem, gem_bezel, grid_surface, disc, box, cylinder,
    torus_widget, diamond_widget,
)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))


# ---------------------------------------------------------------------------
# Colour + materials
# ---------------------------------------------------------------------------
def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(rgb, a=1.0):
    return (_lin(rgb[0]), _lin(rgb[1]), _lin(rgb[2]), a)


# key -> (sRGB colour, {principled props}); colour is converted to linear below
MATERIAL_SPECS = {
    # pearl / skin
    "珍珠 · Pearl":        ((0.86, 0.86, 0.885), dict(metallic=0.05, rough=0.32, coat=0.25, coat_rough=0.08)),
    "暖白 · Ivory":        ((0.93, 0.89, 0.81), dict(metallic=0.03, rough=0.36, coat=0.20, coat_rough=0.08)),
    "玉青 · Jade":         ((0.10, 0.42, 0.27), dict(metallic=0.10, rough=0.30, coat=0.30, coat_rough=0.08)),
    "翠青 · JadeLight":    ((0.36, 0.69, 0.51), dict(metallic=0.05, rough=0.30, coat=0.30, coat_rough=0.08)),
    "深玉 · JadeDark":     ((0.045, 0.22, 0.16), dict(metallic=0.15, rough=0.28, coat=0.35, coat_rough=0.06)),
    # gemstones & metals
    "翡翠 · Emerald":      ((0.02, 0.42, 0.25), dict(metallic=0.22, rough=0.12, coat=0.60, coat_rough=0.03, ior=1.55)),
    "深翠 · EmeraldDark":  ((0.01, 0.22, 0.15), dict(metallic=0.25, rough=0.16, coat=0.50, coat_rough=0.04)),
    "孔雀石 · Malachite":  ((0.02, 0.30, 0.20), dict(metallic=0.15, rough=0.22, coat=0.45, coat_rough=0.05)),
    "太阳金 · Gold":       ((0.89, 0.64, 0.24), dict(metallic=0.85, rough=0.23, coat=0.20, coat_rough=0.06)),
    "古金 · AntiqueGold":  ((0.62, 0.45, 0.19), dict(metallic=0.80, rough=0.33, coat=0.12, coat_rough=0.08)),
    "墨黑 · Onyx":         ((0.035, 0.035, 0.05), dict(metallic=0.0, rough=0.40, coat=0.15, coat_rough=0.08)),
    "石墨 · Graphite":     ((0.12, 0.13, 0.17), dict(metallic=0.35, rough=0.36, coat=0.12, coat_rough=0.08)),
    "玄武 · Basalt":       ((0.09, 0.10, 0.13), dict(metallic=0.08, rough=0.55, coat=0.08, coat_rough=0.1)),
    "朱红 · Ruby":         ((0.62, 0.035, 0.045), dict(metallic=0.15, rough=0.12, coat=0.60, coat_rough=0.03)),
    "珊瑚 · Coral":        ((0.88, 0.30, 0.24), dict(metallic=0.05, rough=0.35, coat=0.25, coat_rough=0.08)),
    "海蓝 · Sapphire":     ((0.05, 0.17, 0.55), dict(metallic=0.20, rough=0.12, coat=0.60, coat_rough=0.03)),
    "天青 · Azure":        ((0.20, 0.50, 0.78), dict(metallic=0.08, rough=0.30, coat=0.30, coat_rough=0.08)),
    "琥珀 · Topaz":        ((0.93, 0.56, 0.12), dict(metallic=0.15, rough=0.16, coat=0.50, coat_rough=0.04)),
    "翠叶 · Leaf":         ((0.16, 0.50, 0.20), dict(metallic=0.0, rough=0.38, coat=0.20, coat_rough=0.08)),
    "嫩叶 · LeafLight":    ((0.50, 0.72, 0.25), dict(metallic=0.0, rough=0.40, coat=0.20, coat_rough=0.08)),
    # eyes
    "深瞳 · Pupil":        ((0.008, 0.010, 0.014), dict(metallic=0.0, rough=0.12, coat=0.50, coat_rough=0.03)),
    "瞳绿 · Iris Emerald": ((0.03, 0.62, 0.32), dict(metallic=0.10, rough=0.15, coat=0.50, coat_rough=0.03, emis=(0.03, 0.62, 0.32), emis_s=0.25)),
    "瞳金 · Iris Amber":   ((0.96, 0.60, 0.10), dict(metallic=0.10, rough=0.15, coat=0.50, coat_rough=0.03, emis=(0.96, 0.55, 0.10), emis_s=0.20)),
    "瞳蓝 · Iris Azure":   ((0.08, 0.48, 0.86), dict(metallic=0.10, rough=0.15, coat=0.50, coat_rough=0.03, emis=(0.08, 0.45, 0.86), emis_s=0.20)),
    "高光 · Glint":        ((1.0, 0.985, 0.96), dict(metallic=0.0, rough=0.20, coat=0.0, emis=(1.0, 1.0, 1.0), emis_s=1.4)),
    # special
    "碧露 · Slime":        ((0.07, 0.58, 0.38), dict(metallic=0.0, rough=0.10, coat=0.50, coat_rough=0.03, transmission=0.35, ior=1.36)),
    "碧露芯 · SlimeCore":  ((0.55, 0.95, 0.68), dict(metallic=0.0, rough=0.12, coat=0.3, emis=(0.42, 0.95, 0.65), emis_s=1.8)),
    "日辉 · RuneGold":     ((1.0, 0.72, 0.28), dict(metallic=0.2, rough=0.30, emis=(1.0, 0.65, 0.20), emis_s=2.0)),
    "翠光 · RuneEmerald":  ((0.15, 0.95, 0.55), dict(metallic=0.1, rough=0.30, emis=(0.10, 0.90, 0.50), emis_s=2.2)),
}

STUDIO_MATS = {
    "Studio · Twilight": dict(base=(0.016, 0.028, 0.075), rough=0.75, metal=0.0, coat=0.0),
    "Studio · Midnight": dict(base=(0.008, 0.013, 0.036), rough=0.40, metal=0.25, coat=0.10),
    "Studio · Porcelain": dict(base=(0.012, 0.022, 0.056), rough=0.46, metal=0.18, coat=0.10),
    "Studio · Brass": dict(base=(0.527, 0.287, 0.080), rough=0.34, metal=0.75, coat=0.12),
    "Widget · Amber": dict(base=(0.9, 0.45, 0.05), rough=0.4, metal=0.0, coat=0.0, emis=(1.0, 0.55, 0.10), emis_s=2.5),
    "Widget · Cyan": dict(base=(0.1, 0.7, 0.9), rough=0.4, metal=0.0, coat=0.0, emis=(0.15, 0.80, 1.0), emis_s=2.5),
}

_MAT_CACHE = {}


def _new_principled(name, color, metallic=0.0, rough=0.5, coat=0.0, coat_rough=0.05,
                    ior=1.45, transmission=0.0, emis=None, emis_s=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = color
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["IOR"].default_value = ior
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = transmission
    if emis is not None:
        b.inputs["Emission Color"].default_value = emis
        b.inputs["Emission Strength"].default_value = emis_s
    m.diffuse_color = color
    return m


def build_materials():
    """Create (or fetch) all palette and studio materials for the current scene."""
    _MAT_CACHE.clear()
    for name, (col, p) in MATERIAL_SPECS.items():
        emis = srgb(p["emis"]) if "emis" in p else None
        _MAT_CACHE[name] = _new_principled(
            name, srgb(col), metallic=p.get("metallic", 0.0), rough=p.get("rough", 0.5),
            coat=p.get("coat", 0.0), coat_rough=p.get("coat_rough", 0.05),
            ior=p.get("ior", 1.45), transmission=p.get("transmission", 0.0),
            emis=emis, emis_s=p.get("emis_s", 0.0), spec=p.get("spec", 0.5),
        )
    for name, p in STUDIO_MATS.items():
        emis = srgb(p["emis"]) if "emis" in p else None
        _MAT_CACHE[name] = _new_principled(
            name, (*p["base"], 1.0), metallic=p.get("metal", 0.0), rough=p.get("rough", 0.5),
            coat=p.get("coat", 0.0), coat_rough=0.05, emis=emis, emis_s=p.get("emis_s", 0.0),
        )
    return _MAT_CACHE


def mat(key):
    if key not in _MAT_CACHE:
        raise KeyError("unknown material: " + key)
    return _MAT_CACHE[key]


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------
def clamp(x, a, b):
    return a if x < a else (b if x > b else x)


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def V(x, y=None, z=None):
    if y is None:
        return Vector(x)
    return Vector((x, y, z))


def mat_from_axes(right, up, out):
    """Right-handed frame with local X=right, Y=up, Z=out."""
    r, u, o = Vector(right).normalized(), Vector(up).normalized(), Vector(out).normalized()
    return Matrix(((r.x, u.x, o.x), (r.y, u.y, o.y), (r.z, u.z, o.z)))


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def chain_weight_fn(segs, blend=0.32):
    """segs = [(bone_name, head Vector, tail Vector), ...] in order."""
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


GROUPS = [
    ("Body", "01 · 主体"),
    ("Head", "02 · 头部"),
    ("Limbs", "03 · 四肢与翼"),
    ("Accents", "04 · 饰件"),
    ("Face", "05 · 五官"),
]

BONE_COLL_ORDER = [
    "0 · 总控",
    "1 · 躯干与颈",
    "2 · 头部",
    "3 · 四肢与附肢",
    "4 · 尾 / 翼 / 饰",
    "5 · IK 控制",
    "6 · 辅助与极向",
]


# ---------------------------------------------------------------------------
# Template builder
# ---------------------------------------------------------------------------
class TemplateBuilder:
    def __init__(self, spec, draft=False):
        self.spec = dict(spec)
        self.number = spec["number"]
        self.cn = spec["cn"]
        self.en = spec["en"]
        self.slug = spec["slug"]
        self.folder_name = f"{self.number}_{self.cn}"
        self.folder = os.path.join(LIB_ROOT, self.folder_name)
        self.renders = os.path.join(self.folder, "renders")
        os.makedirs(self.renders, exist_ok=True)
        self.draft = draft
        self.scale_env = 1.0

        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.unit_settings.system = 'METRIC'
        self.scene.unit_settings.scale_length = 1.0
        self.scene.render.fps = 24
        self.mats = build_materials()

        self.col_creature = bpy.data.collections.new("模型 · Creature")
        self.scene.collection.children.link(self.col_creature)
        self.groups = {}
        for key, label in GROUPS:
            c = bpy.data.collections.new(label)
            self.col_creature.children.link(c)
            self.groups[key] = c
        self.col_rig = bpy.data.collections.new("骨架 · Rig")
        self.scene.collection.children.link(self.col_rig)
        self.col_studio = bpy.data.collections.new("Studio")
        self.scene.collection.children.link(self.col_studio)
        self.col_widgets = bpy.data.collections.new("Widgets")
        self.scene.collection.children.link(self.col_widgets)

        # armature (stay in edit mode while bones are added)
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
        self.rig_finished = False
        self.bbox_min = Vector((1e9, 1e9, 1e9))
        self.bbox_max = Vector((-1e9, -1e9, -1e9))
        self.widget_objs = {}
        self.meta_extra = {}

    # ---------------- bones & rig ----------------
    def bone(self, name, head, tail, parent=None, deform=True, coll="3 · 四肢与附肢", roll=0.0):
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
                ctrl_pos=None, chain_count=2, copy_rot=True, ctrl_size=0.20,
                pole_size=0.11, parent_ctrl="Root", ctrl_name=None, target_name=None,
                pole_name=None, calibrate=True, shape="foot"):
        """Add IK control + target + pole helper bones for a deform chain that
        already exists (upper -> lower -> end)."""
        joint = Vector(joint_pos) if joint_pos is not None else self.bone_info[end][0].copy()
        ctrl = Vector(ctrl_pos) if ctrl_pos is not None else Vector((joint.x, joint.y, 0.02))
        ctrl_name = ctrl_name or f"IK.{limb}.{side}"
        target_name = target_name or f"Target.{limb}.{side}"
        pole_name = pole_name or (f"Pole.{limb}.{side}" if pole_pos is not None else None)
        self.bone(ctrl_name, ctrl, ctrl + Vector((0.0, -0.16, 0.0)), parent=parent_ctrl,
                  deform=False, coll="5 · IK 控制")
        # When the end bone copies the IK control's rotation (hooves / feet / hands),
        # give Target the same rest direction as the end bone so a zero-rotation
        # IK control reproduces the rest pose exactly (and feet stay on the ground).
        if copy_rot:
            _eh, _et = self.bone_info[end]
            _ed = (_et - _eh)
            _elen = max(0.08, _ed.length)
            _ed = _ed.normalized() if _ed.length > 1e-6 else Vector((0.0, -1.0, 0.0))
            _ttail = joint + _ed * _elen
        else:
            _ttail = joint + Vector((0.0, -0.12, 0.0))
        self.bone(target_name, joint, _ttail, parent=ctrl_name,
                  deform=False, coll="6 · 辅助与极向")
        if pole_name is not None:
            ppos = Vector(pole_pos)
            self.bone(pole_name, ppos, ppos + Vector((0.0, 0.0, 0.12)), parent="Root",
                      deform=False, coll="6 · 辅助与极向")
        spec = dict(upper=upper, lower=lower, end=end, ctrl=ctrl_name, target=target_name,
                    pole=pole_name, chain_count=chain_count, copy_rot=copy_rot,
                    ctrl_size=ctrl_size, pole_size=pole_size, calibrate=calibrate and pole_name is not None,
                    shape=shape, joint=joint.copy())
        self.ik_specs.append(spec)
        return spec

    def finish_rig(self):
        if self.rig_finished:
            return
        bpy.ops.object.mode_set(mode='OBJECT')
        self.rig.select_set(False)
        arm = self.arm
        rig = self.rig

        # bone collections
        used = {}
        for bname, cname in self._bone_coll.items():
            used.setdefault(cname, []).append(bname)
        for cname in BONE_COLL_ORDER:
            if cname in used:
                bc = arm.collections.new(cname)
                for bname in used[cname]:
                    if bname in arm.bones:
                        bc.assign(arm.bones[bname])

        # widgets
        self._create_widgets()

        # custom properties + constraints + drivers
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

        # custom shapes on controls
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        for spec in self.ik_specs:
            pb = rig.pose.bones[spec["ctrl"]]
            pb.custom_shape = self.widget_objs.get(spec.get("shape", "foot"), self.widget_objs.get("foot"))
            pb.use_custom_shape_bone_size = False
            s = spec.get("ctrl_size", 0.20)
            pb.custom_shape_scale_xyz = (s, s, s)
            if spec["pole"]:
                pbp = rig.pose.bones[spec["pole"]]
                pbp.custom_shape = self.widget_objs.get("pole")
                pbp.use_custom_shape_bone_size = False
                s2 = spec.get("pole_size", 0.11)
                pbp.custom_shape_scale_xyz = (s2, s2, s2)
        if "Root" in rig.pose.bones:
            pbr = rig.pose.bones["Root"]
            pbr.custom_shape = self.widget_objs.get("master")
            pbr.use_custom_shape_bone_size = False
            pbr.custom_shape_scale_xyz = (0.26, 0.26, 0.26)

        # late binding for any parts added before the rig was finished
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

        # IK rest corrections: calibrate pole angles
        bpy.context.view_layer.update()
        for spec in self.ik_specs:
            if spec["calibrate"]:
                self._calibrate_pole(spec)
        self.reset_pose()

    def _drive_influence(self, rig, constraint):
        try:
            fc = constraint.driver_add("influence")
            drv = fc.driver
            drv.type = 'SCRIPTED'
            var = drv.variables.new()
            var.name = "v"
            t = var.targets[0]
            t.id = rig
            t.data_path = '["ik_fk"]'
            drv.expression = "v"
            for mod in fc.modifiers:
                mod.type = 'GENERATOR'
        except Exception as e:
            print("driver failed:", e)

    def _create_widgets(self):
        wmat_amber = mat("Widget · Amber")
        wmat_cyan = mat("Widget · Cyan")
        specs = {
            "master": (torus_widget(1.0, 0.035, axis=(0, 0, 1), major_seg=24), wmat_amber),
            "body": (torus_widget(0.85, 0.04, axis=(0, 0, 1), major_seg=20), wmat_amber),
            "foot": (MeshData().extend(torus_widget(1.0, 0.045, axis=(0, 0, 1), major_seg=20)), wmat_cyan),
            "pole": (torus_widget(0.7, 0.05, axis=(0, 0, 1), major_seg=14), wmat_cyan),
        }
        # foot widget adds a little arrow notch on the -Y side
        fw = specs["foot"][0]
        fw.extend(box((0.0, -0.95, 0.0), (0.16, 0.42, 0.05)))
        specs["foot"] = (fw, wmat_cyan)
        for name, (md, m) in specs.items():
            me = bpy.data.meshes.new("Widget." + name + "_mesh")
            me.from_pydata([tuple(p) for p in md.v], [], md.f)
            me.update()
            me.materials.append(m)
            ob = bpy.data.objects.new("Widget." + name, me)
            self.col_widgets.objects.link(ob)
            ob.location = (0.0, 0.0, -30.0)
            ob.hide_render = True
            self.widget_objs[name] = ob
        try:
            self.col_widgets.hide_render = True
        except Exception:
            pass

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
            ctrl_name = spec["ctrl"]
            pb_ctrl = rig.pose.bones[ctrl_name]
            B = self._rest_rot_local(ctrl_name)
            # temporarily lift the IK control to force a bend
            lift = max(0.06, min(0.14, (joint - up_head).length * 0.10))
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
                if bend.length < 1e-5:
                    score = -1.0
                else:
                    score = bend.normalized().dot(desired)
                key = (round(score, 4), -abs(ang))
                if best is None or key > best[0]:
                    best = (key, ang)
            if best is not None:
                # refine around the best angle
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

    # ---------------- geometry / parts ----------------
    def weights_chain(self, bones, blend=0.32):
        segs = [(b, self.bone_info[b][0], self.bone_info[b][1]) for b in bones]
        return chain_weight_fn(segs, blend=blend)

    def _mesh_object(self, name, md, mats, collection, smooth=True, hidden=False):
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
            p.use_smooth = smooth
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        if hidden:
            ob.hide_render = True
        return ob

    def add_part(self, name, md, material, weights=None, group="Body", subsurf=2,
                 solidify=None, solidify_offset=0.0, bevel=None, bevel_segments=2,
                 smooth=True, flat=False, recalc=False, thickness_curve=False, subsurf_render=None):
        """Create a live-modifier mesh part, assign skin weights, bind to rig."""
        mats_in = material if isinstance(material, (list, tuple)) else [material]
        mats = [mat(k) if isinstance(k, str) else k for k in mats_in]
        ob = self._mesh_object(name, md, mats, self.groups.get(group, self.col_creature),
                               smooth=(smooth and not flat))
        # modifiers (order: bevel -> solidify -> subsurf -> armature)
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
            so.offset = solidify_offset
            so.use_even_offset = True
        if subsurf and subsurf > 0:
            ss = ob.modifiers.new("Subdivision", 'SUBSURF')
            ss.subdivision_type = 'CATMULL_CLARK'
            ss.levels = subsurf
            ss.render_levels = subsurf if subsurf_render is None else subsurf_render
            ss.quality = 3
        # skin binding
        if weights is None:
            weights = {"Root": 1.0} if "Root" in self.bone_info else {}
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
        # bounds
        if md.v:
            lo, hi = md.bounds()
            for i in range(3):
                self.bbox_min[i] = min(self.bbox_min[i], lo[i])
                self.bbox_max[i] = max(self.bbox_max[i], hi[i])
        self.parts.append(ob)
        return ob

    def add_sym(self, name, md, material, weights=None, weights_r=None, **kw):
        oL = self.add_part(name + ".L", md.copy(), material, weights=weights, **kw)
        md_r = md.mirrored_x()
        w_r = weights_r
        if w_r is None and isinstance(weights, dict):
            w_r = {}
            for k, v in weights.items():
                if k.endswith(".L"):
                    w_r[k[:-2] + ".R"] = v
                elif k.endswith(".R"):
                    w_r[k[:-2] + ".L"] = v
                else:
                    w_r[k] = v
        elif w_r is None and callable(weights):
            w_r = weights
        oR = self.add_part(name + ".R", md_r, material, weights=w_r, **kw)
        return oL, oR

    def add_gem(self, name, center, size, direction, material="翡翠 · Emerald",
                sides=8, table=0.55, crown=0.32, pavilion=0.52, up_hint=(0, 0, 1),
                weights=None, group="Accents", bezel=True, bezel_mat="太阳金 · Gold",
                bezel_minor=0.075, roll=0.0, subsurf=0):
        md = gem(center, size, direction=direction, sides=sides, table=table, crown=crown,
                 pavilion=pavilion, up_hint=up_hint, roll=roll)
        self.add_part(name, md, material, weights=weights, group=group, subsurf=subsurf,
                      flat=True, smooth=False)
        if bezel:
            g = gem_bezel(center, size, direction=direction, up_hint=up_hint,
                          major=1.04, minor=bezel_minor)
            self.add_part(name + ".Bezel", g, bezel_mat, weights=weights, group=group,
                          subsurf=1, smooth=True)

    def add_eye(self, side, center, out_dir, up_dir, size, iris="瞳绿 · Iris Emerald",
                pupil="深瞳 · Pupil", socket="墨黑 · Onyx", glint="高光 · Glint",
                aspect=1.10, iris_ratio=0.72, pupil_ratio=0.42, slit=False, bone="Head",
                group="Face", socket_scale=1.04, tilt=0.0, pupil_tilt=0.0, glint_scale=0.17):
        c = Vector(center)
        out = Vector(out_dir).normalized()
        up = Vector(up_dir)
        up = (up - out * up.dot(out)).normalized()
        right = up.cross(out).normalized()
        up = out.cross(right).normalized()
        if abs(tilt) > 1e-6:
            ct, st = math.cos(tilt), math.sin(tilt)
            right, up = right * ct + up * st, -right * st + up * ct
        M = mat_from_axes(right, up, out)
        w = {bone: 1.0}
        # socket (oval dome)
        sock = quad_sphere(center, (size * socket_scale, size * aspect * socket_scale, size * 0.36), n=3, rot=M)
        self.add_part(f"Eye.{side}.Socket", sock, socket, weights=w, group=group, subsurf=1)
        # iris disc
        def eye_disc(radius, mat_key, name_suffix, offset, dome, xscale=1.0, yscale=1.0, rotation=0.0):
            d = disc((0, 0, 0), radius, normal=(0, 0, 1), rings=2, segs=24, dome=dome)
            if xscale != 1.0 or yscale != 1.0:
                for p in d.v:
                    p.x *= xscale
                    p.y *= yscale
            if abs(rotation) > 1e-6:
                Rz = Matrix.Rotation(rotation, 3, 'Z')
                d.v = [Rz @ p for p in d.v]
            o = c + out * offset
            d.v = [M @ p + o for p in d.v]
            return self.add_part(f"Eye.{side}.{name_suffix}", d, mat_key, weights=w, group=group,
                                 subsurf=1, recalc=False)
        front = size * 0.345
        eye_disc(size * iris_ratio, iris, "Iris", front * 0.94, size * 0.05, rotation=tilt)
        pr = size * pupil_ratio
        eye_disc(pr, pupil, "Pupil", front + 0.006, size * 0.025,
                 xscale=(0.38 if slit else 1.0), yscale=(1.05 if slit else 1.0),
                 rotation=tilt + pupil_tilt)
        # glints (two small spheres)
        for gi, (dx, dy, gr) in enumerate(((-0.30, 0.32, glint_scale), (0.22, -0.26, glint_scale * 0.42))):
            gc = c + right * (size * dx) + up * (size * dy) + out * (front + size * 0.055)
            g = quad_sphere(gc, (size * gr, size * gr, size * gr * 0.7), n=2)
            self.add_part(f"Eye.{side}.Glint{gi}", g, glint, weights=w, group=group, subsurf=1)
        return M

    # ---------------- poses ----------------
    def reset_pose(self):
        for pb in self.rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
        if "ik_fk" in self.rig:
            self.rig["ik_fk"] = 1.0
        bpy.context.view_layer.update()

    def apply_pose(self, pose):
        """pose = {'ik_fk': 1.0, 'bones': {name: {'rot': (rx,ry,rz) deg in parent-frame world axes,
        'loc': (dx,dy,dz) m in parent-frame world axes}}}."""
        self.reset_pose()
        if pose is None:
            return
        self.rig["ik_fk"] = float(pose.get("ik_fk", 1.0))
        for name, spec in pose.get("bones", {}).items():
            if name not in self.rig.pose.bones:
                print("pose: missing bone", name)
                continue
            pb = self.rig.pose.bones[name]
            B = self._rest_rot_local(name)
            rx, ry, rz = spec.get("rot", (0.0, 0.0, 0.0))
            R = (Matrix.Rotation(math.radians(rz), 3, 'Z')
                 @ Matrix.Rotation(math.radians(ry), 3, 'Y')
                 @ Matrix.Rotation(math.radians(rx), 3, 'X'))
            pb.rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()
            loc = spec.get("loc", (0.0, 0.0, 0.0))
            if any(abs(v) > 1e-9 for v in loc):
                pb.location = B.inverted() @ Vector(loc)
        bpy.context.view_layer.update()

    # ---------------- studio ----------------
    def _studio_mesh(self, name, md, mat_key, smooth=True, bevel=None, location=(0, 0, 0)):
        ob = self._mesh_object(name, md, [mat(mat_key)], self.col_studio, smooth=smooth)
        ob.location = location
        if bevel:
            bv = ob.modifiers.new("Bevel", 'BEVEL')
            bv.width = bevel
            bv.segments = 3
            bv.limit_method = 'ANGLE'
            bv.angle_limit = math.radians(35.0)
            bv.use_clamp_overlap = True
            bv.harden_normals = True
        return ob

    def build_studio(self, fill=0.86, az_deg=-25.0, el_deg=9.0, lens=55.0, target_override=None):
        sc = self.scene
        fill = getattr(self, "cam_fill", fill)
        az_deg = getattr(self, "cam_az", az_deg)
        el_deg = getattr(self, "cam_el", el_deg)
        lo, hi = self.bbox_min.copy(), self.bbox_max.copy()
        if lo.x > hi.x:
            lo, hi = Vector((-0.5, -0.5, 0)), Vector((0.5, 0.5, 1.0))
        ext_x = max(abs(lo.x), abs(hi.x), 0.45)
        ext_y = max(abs(lo.y), abs(hi.y), 0.45)
        height = max(hi.z, 0.6)
        phase = self.spec.get("number", "00")
        # dais radius depends on footprint + how high the creature is
        override_r = getattr(self, "stage_radius", None)
        Rd = override_r if override_r is not None else clamp(max(ext_x, ext_y) * 1.05 + 0.25, 0.85, 2.2)
        self.dais_radius = Rd
        self.center = Vector(((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, (lo.z + hi.z) * 0.5))

        # cyclorama (lathe: floor -> curved cove -> wall)
        prof = [(0.0, -0.14), (4.0, -0.14), (8.0, -0.14), (11.5, -0.14)]
        R_cove = 3.2
        for i in range(1, 9):
            a = math.radians(90.0 * i / 8.0)
            prof.append((11.5 + R_cove * math.sin(a), -0.14 + R_cove * (1.0 - math.cos(a))))
        prof.append((11.5 + R_cove, 16.0))
        cyc = lathe(prof, sides=72)
        self._studio_mesh("Studio.Cyclorama", cyc, "Studio · Twilight", smooth=True)

        # plinth / dais / inlay ring
        plinth = lathe([(0, -0.14), (Rd * 1.07, -0.14), (Rd * 1.07, -0.055), (0, -0.055)], sides=64)
        self._studio_mesh("Studio.Plinth", plinth, "Studio · Midnight", smooth=True, bevel=0.015)
        dais = lathe([(0, -0.06), (Rd, -0.06), (Rd, 0.0), (0, 0.0)], sides=64)
        self._studio_mesh("Studio.Dais", dais, "Studio · Porcelain", smooth=True, bevel=0.025)
        ring = torus((0, 0, 0.004), Rd * 0.93, 0.010, minor_seg=6, major_seg=72, r_second=0.004)
        self._studio_mesh("Studio.Inlay", ring, "Studio · Brass", smooth=True)

        # world
        world = bpy.data.worlds.new("Studio.World")
        world.use_nodes = True
        sc.world = world
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.15, 0.20, 0.38, 1.0)
        bg.inputs["Strength"].default_value = 0.42

        # lights (same language as the Arceus reference)
        aim = Vector((0.0, 0.0, max(0.55, 0.48 * height)))
        self.aim_point = aim
        light_defs = [
            ("Studio.Key", (-3.5, -3.7, 5.8), 640.0, (1.0, 0.91, 0.81), 3.6, 'DISK'),
            ("Studio.Fill", (2.9, -3.6, 3.2), 360.0, (0.55, 0.72, 1.0), 1.5, 'DISK'),
            ("Studio.Rim", (1.5, 2.6, 4.1), 850.0, (0.63, 0.82, 1.0), 2.5, 'DISK'),
            ("Studio.Softbox", (-3.0, 1.7, 2.65), 270.0, (1.0, 0.91, 0.75), 1.1, 'DISK'),
            ("Studio.Pool", (1.45, 2.35, 1.85), 520.0, (0.22, 0.51, 1.0), 3.7, 'DISK'),
        ]
        for name, loc, energy, color, size, shape in light_defs:
            ld = bpy.data.lights.new(name, 'AREA')
            ld.energy = energy
            ld.color = color
            ld.shape = shape
            ld.size = size
            ob = bpy.data.objects.new(name, ld)
            self.col_studio.objects.link(ob)
            ob.location = loc
            tgt = aim if name != "Studio.Pool" else Vector((0.8, 6.0, 1.6))
            look_at(ob, tgt)

        # camera auto-fit
        corners = []
        for x in (lo.x, hi.x):
            for y in (lo.y, hi.y):
                for z in (lo.z, hi.z):
                    corners.append(Vector((x, y, z)))
        target = Vector(target_override) if target_override is not None else Vector(
            ((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, (lo.z + hi.z) * 0.5))
        cam_target = getattr(self, "cam_target", None)
        if cam_target is not None:
            target = Vector(cam_target)
        az, el = math.radians(az_deg), math.radians(el_deg)
        off_dir = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
        fwd = -off_dir
        right = fwd.cross(Vector((0, 0, 1))).normalized()
        up = right.cross(fwd).normalized()
        tan_h = 18.0 / lens
        tan_v = 18.0 / lens

        def fits(D):
            cam = target + off_dir * D
            for p in corners:
                rel = p - cam
                depth = rel.dot(fwd)
                if depth <= 0.05:
                    return False
                if abs(rel.dot(right)) > depth * tan_h * fill:
                    return False
                if abs(rel.dot(up)) > depth * tan_v * fill:
                    return False
            return True

        D_lo, D_hi = 0.4, 60.0
        for _ in range(40):
            mid = (D_lo + D_hi) * 0.5
            if fits(mid):
                D_hi = mid
            else:
                D_lo = mid
        D = D_hi
        cd = bpy.data.cameras.new("Studio.Camera")
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.clip_start = 0.05
        cd.clip_end = 100.0
        cam = bpy.data.objects.new("Studio.Camera", cd)
        self.col_studio.objects.link(cam)
        cam.location = target + off_dir * D
        look_at(cam, target)
        sc.camera = cam
        self.cam_dist = D
        self.cam_target = target

        # render settings
        sc.render.engine = 'CYCLES'
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type = 'OPTIX'
            prefs.get_devices()
            for d in prefs.devices:
                d.use = (d.type == 'OPTIX')
            sc.cycles.device = 'GPU'
        except Exception as e:
            print("GPU setup failed:", e)
            sc.cycles.device = 'CPU'
        res = 640 if self.draft else 1024
        sc.render.resolution_x = res
        sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGB'
        sc.render.film_transparent = False
        sc.cycles.samples = 28 if self.draft else 64
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.03 if self.draft else 0.015
        sc.cycles.use_denoising = True
        try:
            sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
        sc.cycles.max_bounces = 6
        sc.cycles.diffuse_bounces = 3
        sc.cycles.glossy_bounces = 4
        sc.cycles.transmission_bounces = 4
        sc.cycles.transparent_max_bounces = 4
        try:
            sc.view_settings.view_transform = 'AgX'
            sc.view_settings.look = 'AgX - Medium High Contrast'
            sc.view_settings.exposure = -0.25
        except Exception:
            pass
        sc.view_settings.gamma = 1.0
        # subtle glow/bloom via compositor for the emerald gems (optional, keeps the look crisp)
        try:
            sc.use_nodes = True
            nt = sc.node_tree
            rl = nt.nodes.get("Render Layers")
            comp = nt.nodes.get("Composite")
            if rl is not None and comp is not None:
                gl = nt.nodes.new("CompositorNodeGlare")
                gl.glare_type = 'FOG_GLOW'
                gl.quality = 'HIGH'
                gl.threshold = 1.2
                gl.size = 7
                gl.mix = -0.85
                nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
                nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
        except Exception as e:
            print("compositor glow skipped:", e)
        return cam

    # ---------------- save / export / render ----------------
    def save_blend(self):
        self.reset_pose()
        self.scene.frame_set(1)
        path = os.path.join(self.folder, self.slug + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        return path

    def export_deform_glb(self):
        """Deform-only game GLB (subdivision applied, IK controls/studio excluded)."""
        path = os.path.join(self.folder, self.slug + "_deform.glb")
        try:
            bpy.ops.object.select_all(action='DESELECT')
            for ob in self.parts:
                ob.select_set(True)
            self.rig.select_set(True)
            bpy.context.view_layer.objects.active = self.rig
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
        except Exception as e:
            print("GLB export failed:", e)
            return None

    def render_to(self, path):
        self.scene.render.filepath = path
        sc = self.scene
        for attempt in range(3):
            try:
                bpy.ops.render.render(write_still=True)
                print("Rendered", path)
                return
            except Exception as e:
                print("render attempt %d failed: %s" % (attempt + 1, e))
                try:
                    bpy.context.view_layer.update()
                except Exception:
                    pass
                if attempt == 1:
                    sc.cycles.device = 'CPU'
                    sc.cycles.samples = min(sc.cycles.samples, 40)
        # last chance: propagate error
        bpy.ops.render.render(write_still=True)

    def finalize(self, preview_pose=None, rig_pose=None, do_render=True, export_glb=True):
        """Build studio, save rest-pose .blend, export deform GLB, render previews."""
        if not self.rig_finished:
            self.finish_rig()
        self.build_studio()
        self.reset_pose()
        self.scene.frame_set(1)
        bpy.ops.object.select_all(action='DESELECT')
        blend_path = self.save_blend()
        glb_path = self.export_deform_glb() if export_glb else None

        raw_preview = os.path.join(self.renders, "raw_preview.png")
        raw_rig = os.path.join(self.renders, "raw_rig.png")
        meta = {
            "number": self.number, "cn": self.cn, "en": self.en, "slug": self.slug,
            "creature_cn": self.spec.get("creature_cn", ""),
            "creature_en": self.spec.get("creature_en", ""),
            "blurb": self.spec.get("blurb", ""),
            "raw_preview": "renders/raw_preview.png", "raw_rig": "renders/raw_rig.png",
            "deform_bones": [b.name for b in self.arm.bones if b.use_deform],
            "control_bones": [b.name for b in self.arm.bones if not b.use_deform],
            "joints": len(self.arm.bones),
            "parts": len(self.parts),
            "cage_verts": sum(len(o.data.vertices) for o in self.parts),
            "cage_faces": sum(len(o.data.polygons) for o in self.parts),
            "ik_chains": [s["ctrl"] for s in self.ik_specs],
            "size_m": [round(self.bbox_max[i] - self.bbox_min[i], 3) for i in range(3)],
            "dais_radius": round(getattr(self, "dais_radius", 1.0), 3),
            "blend": self.slug + ".blend",
            "glb": (self.slug + "_deform.glb") if glb_path else None,
        }
        meta.update(self.meta_extra)
        if do_render:
            self.apply_pose(preview_pose)
            self.render_to(raw_preview)
            self.reset_pose()
            if rig_pose is not None:
                self.apply_pose(rig_pose)
                self.render_to(raw_rig)
                self.reset_pose()
        with open(os.path.join(self.folder, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        return meta
