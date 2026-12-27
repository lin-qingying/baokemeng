#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_rocks — 构建 03_岩石山体 模型库（小岩石 / 扁平岩石 / 巨石）。

运行（Blender 5.3 后台）：
    blender -b --factory-startup --python build_rocks.py -- --only=rock_small [--draft] [--no-render] [--no-glb]
    blender -b --factory-startup --python build_rocks.py -- --all

输出到 03_岩石山体/<编号_中文名>_<slug>/：
    <slug>.blend / <slug>_lod0..2.glb / renders/ / preview.png / lod_sheet.png / meta.json / README.md
共享贴图：03_岩石山体/_共享/textures/rock_albedo|normal|rough.png
"""
import os
import sys
import math
import json
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy
from mathutils import Vector
from sa_geo import MeshBuilder
import sa_core as core

ROCK_ROOT = os.path.join(core.SCENE_ROOT, "03_岩石山体")
ROCK_TEX = os.path.join(ROCK_ROOT, "_共享", "textures")

# V1.0 明亮自然风格化 3D 棚拍 look（仅表现层；几何不变）
STYLIZED_LOOK = {
    "sky_top": (0.24, 0.52, 0.90),
    "sky_horizon": (0.80, 0.90, 0.97),
    "ground_cols": ((0.30, 0.47, 0.22), (0.42, 0.59, 0.28)),
    "sun_energy": 3.3,
    "sun_color": (1.0, 0.96, 0.89),
    "sun_angle_deg": 4.0,
    "fill_color": (0.78, 0.88, 1.0),
    "fill_energy_scale": 0.95,
    "exposure_add": -0.08,
}

ROCK_SPECS = {
    "rock_small": {
        "folder": "01_岩石_rock_small", "slug": "rock_small", "name_cn": "小岩石", "name_en": "Small Rock",
        "radii": [0.46, 0.40, 0.52], "seed": 11, "amp": 0.26,
        "collision": {"radius": 0.42, "height": 0.55},
        "attachments": [("ATT_Mine", (0.0, 0.0, 0.25), {"role": "mine", "interact_radius_m": 1.4, "tool": "pickaxe", "drops": "stone"})],
        "blurb": "约 0.6m 高的路边小岩石，20/80/320 面三级 LOD，可采掘（ATT_Mine），带圆柱碰撞体。",
    },
    "rock_flat": {
        "folder": "02_岩石_rock_flat", "slug": "rock_flat", "name_cn": "扁平岩石", "name_en": "Flat Rock",
        "radii": [0.82, 0.68, 0.44], "seed": 23, "amp": 0.20,
        "collision": {"radius": 0.72, "height": 0.46},
        "attachments": [("ATT_Mine", (0.0, 0.0, 0.22), {"role": "mine", "interact_radius_m": 1.5, "tool": "pickaxe", "drops": "stone"}),
                        ("ATT_Sit", (0.0, 0.0, 0.46), {"role": "sit", "seat_height_m": 0.46, "interact_radius_m": 1.4})],
        "blurb": "约 1.6m 宽的扁平岩石，可采掘也可坐下休息（ATT_Sit），带圆柱碰撞体。",
    },
    "boulder_large": {
        "folder": "03_巨石_boulder_large", "slug": "boulder_large", "name_cn": "巨石", "name_en": "Large Boulder",
        "radii": [1.42, 1.22, 1.85], "seed": 37, "amp": 0.28,
        "collision": {"radius": 1.22, "height": 1.9},
        "attachments": [("ATT_Mine", (0.0, 0.0, 0.9), {"role": "mine", "interact_radius_m": 2.4, "tool": "pickaxe", "drops": "stone"}),
                        ("ATT_Hide", (0.0, 0.0, 1.0), {"role": "hide", "radius_m": 1.2})],
        "blurb": "约 2.7m 宽的巨石地标，可采掘（ATT_Mine）与绕后躲藏（ATT_Hide），带圆柱碰撞体。",
    },
}
ROCK_ORDER = ["rock_small", "rock_flat", "boulder_large"]


def shape_noise(d, seed):
    s = seed * 0.731
    return (0.55 * math.sin(2.7 * d.x + 1.3 + s) * math.cos(2.3 * d.y + 0.4 + s * 0.7)
            + 0.30 * math.sin(4.9 * d.z + 2.1 + s * 1.3) * math.cos(3.7 * d.x + 0.8 + s * 0.3)
            + 0.15 * math.sin(7.3 * d.y + 0.2 + s * 1.7))


def icosphere(subdiv):
    t = (1.0 + math.sqrt(5.0)) / 2.0
    raw = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
           (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
           (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    verts = [Vector(p).normalized() for p in raw]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
             (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
             (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
             (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(subdiv):
        cache = {}
        new_faces = []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                m = (verts[a] + verts[b]) * 0.5
                m.normalize()
                verts.append(m)
                cache[key] = len(verts) - 1
            return cache[key]

        for a, b, c in faces:
            ab = mid(a, b)
            bc = mid(b, c)
            ca = mid(c, a)
            new_faces += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        faces = new_faces
    return verts, faces


def build_rock_mesh(radii, seed, amp, subdiv, tile=1.2):
    dirs, faces = icosphere(subdiv)
    rx, ry, rz = radii
    pts = []
    for d in dirs:
        r = 1.0 + amp * shape_noise(d, seed)
        p = Vector((d.x * rx * r, d.y * ry * r, d.z * rz * r))
        if p.z < 0.0:
            p.z = 0.0  # 底部压平贴地
        pts.append(p)
    mb = MeshBuilder()
    center = Vector((0.0, 0.0, rz * 0.42))
    for a, b, c in faces:
        p0, p1, p2 = pts[a], pts[b], pts[c]
        n = (p1 - p0).cross(p2 - p0)
        if n.length < 1e-9:
            continue
        n.normalize()
        centroid = (p0 + p1 + p2) / 3.0
        if n.dot(centroid - center) < 0:
            p1, p2 = p2, p1
            n = -n
        ax = max(range(3), key=lambda i: abs(n[i]))

        def uv_of(p, _ax=ax):
            if _ax == 0:
                return (p.y / tile, p.z / tile)
            if _ax == 1:
                return (p.x / tile, p.z / tile)
            return (p.x / tile, p.y / tile)

        mb.tri(p0, p1, p2, [uv_of(p0), uv_of(p1), uv_of(p2)], mat=0, smooth=False)
    return mb


def make_rock_material():
    return core.make_textured_material(
        "M_Rock", albedo=os.path.join(ROCK_TEX, "rock_albedo.png"),
        normal=os.path.join(ROCK_TEX, "rock_normal.png"), rough=os.path.join(ROCK_TEX, "rock_rough.png"),
        roughness=0.90, normal_strength=1.0)


def write_rock_readme(folder, meta):
    spec = ROCK_SPECS[meta["asset"]]
    lines = []
    lines.append("# %s（%s）" % (spec["name_cn"], spec["name_en"]))
    lines.append("")
    lines.append(spec["blurb"])
    lines.append("")
    lines.append("![preview](preview.png)")
    lines.append("")
    lines.append("## 规格")
    lines.append("")
    lines.append("| 项 | 值 |")
    lines.append("|---|---|")
    lines.append("| 类别 | 03_岩石山体 |")
    lines.append("| 尺寸（X×Y×Z，米） | %.2f × %.2f × %.2f |" % tuple(meta["dimensions_m"]))
    lines.append("| 高度 | %.2f m |" % meta["height_m"])
    lines.append("| 碰撞体 | `COL_Rock` 圆柱 r=%.2f m，h=%.2f m |" % (meta["collision"]["radius_m"], meta["collision"]["height_m"]))
    lines.append("| 贴图 | `../_共享/textures/rock_albedo/normal/rough.png`（512² 可平铺，盒投影 UV） |")
    lines.append("")
    lines.append("## LOD")
    lines.append("")
    lines.append("| LOD | GLB | 三角面 | 建议切换距离 | 构成 |")
    lines.append("|---|---|---|---|---|")
    for l in meta["lods"]:
        lines.append("| LOD%d | `%s` | %d | %s | %s |" % (
            l["level"], l["glb"], l["tris"],
            ("0 m（默认）" if l["level"] == 0 else "≈%d m" % l["suggested_switch_m"]),
            {0: "细分 2 级岩石（平直着色）", 1: "细分 1 级岩石", 2: "20 面八面体级远景剪影"}[l["level"]]))
    lines.append("")
    lines.append("## 交互挂点")
    lines.append("")
    lines.append("| 节点 | 角色 | 位置（Blender Z-up，米） |")
    lines.append("|---|---|---|")
    for a in meta["attachments"]:
        lines.append("| `%s` | %s | (%.2f, %.2f, %.2f) |" % (a["name"], a["role"], a["position_m"][0], a["position_m"][1], a["position_m"][2]))
    lines.append("")
    lines.append("## LOD 对比")
    lines.append("")
    lines.append("![lod](lod_sheet.png)")
    lines.append("")
    lines.append("## 重建")
    lines.append("")
    lines.append("```powershell")
    lines.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_rocks.py" -- --only=%s' % spec["slug"])
    lines.append("```")
    lines.append("")
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote", os.path.join(folder, "README.md"))


def build_rock(slug, draft=False, do_render=True, do_glb=True):
    spec = ROCK_SPECS[slug]
    folder = os.path.join(ROCK_ROOT, spec["folder"])
    renders = os.path.join(folder, "renders")
    os.makedirs(renders, exist_ok=True)
    t0 = time.time()
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_col = core.get_collection("COL")
    col_att = core.get_collection("ATT")
    rock_mat = make_rock_material()
    col_mat = core.make_pbr_material("M_CollisionProxy", base_color=(0.2, 0.8, 0.35), roughness=0.9)

    subdivs = [2, 1, 0]
    lod_objs = {}
    lod_tris = {}
    for lod in (0, 1, 2):
        mb = build_rock_mesh(spec["radii"], spec["seed"], spec["amp"], subdivs[lod])
        ob = mb.to_object("SM_Rock_LOD%d" % lod, [rock_mat], col_asset)
        lod_objs[lod] = [ob]
        lod_tris[lod] = {"rock": mb.tri_count()}

    cmb = MeshBuilder()
    cr = spec["collision"]["radius"]
    ch = spec["collision"]["height"]
    cmb.add_tube([Vector((0, 0, 0)), Vector((0, 0, ch))], [cr, cr * 0.92], sides=8, mat=0,
                 cap_start=True, cap_end=True, smooth=False)
    col_ob = cmb.to_object("COL_Rock", [col_mat], col_col)
    col_ob.hide_render = True
    col_ob.hide_viewport = True

    att_empties = [core.add_empty(n, p, col_att, props) for n, p, props in spec["attachments"]]
    for lod in (1, 2):
        for ob in lod_objs[lod]:
            ob.hide_render = True
            ob.hide_viewport = True

    lo, hi = core.object_bounds(lod_objs[0])
    core.build_studio(scene, (lo.x, lo.y, lo.z), (hi.x, hi.y, hi.z), style="nature", draft=draft,
                      res=(640 if draft else 1024), samples=(24 if draft else 48),
                      az_deg=-32.0, el_deg=15.0, lens=50.0, fill=0.78,
                      cam_target=(0.0, 0.0, (hi.z + lo.z) * 0.5), look=STYLIZED_LOOK)
    core.save_blend(os.path.join(folder, spec["slug"] + ".blend"))

    lod_entries = []
    lod_switch = [0, 40, 110]
    for lod in (0, 1, 2):
        entry = {"level": lod, "glb": "%s_lod%d.glb" % (spec["slug"], lod),
                 "tris": lod_tris[lod]["rock"], "breakdown": lod_tris[lod], "suggested_switch_m": lod_switch[lod]}
        if do_glb:
            core.export_glb(os.path.join(folder, entry["glb"]),
                            list(lod_objs[lod]) + [col_ob] + att_empties)
        lod_entries.append(entry)

    raw_lods = {lod: "renders/raw_lod_%d.png" % lod for lod in (0, 1, 2)}
    if do_render:
        core.render_to(scene, os.path.join(renders, "raw_preview.png"),
                       res=(640 if draft else 1024), samples=(24 if draft else 48))
        for lod in (0, 1, 2):
            for l2, objs in lod_objs.items():
                for ob in objs:
                    ob.hide_render = (l2 != lod)
            core.render_to(scene, os.path.join(renders, "raw_lod_%d.png" % lod),
                           res=(320 if draft else 448), samples=(8 if draft else 12))
        for l2, objs in lod_objs.items():
            for ob in objs:
                ob.hide_render = (l2 != 0)

    def jsonable(v):
        if isinstance(v, (list, tuple)):
            return [jsonable(x) for x in v]
        if isinstance(v, (int, float, str, bool)) or v is None:
            return v
        try:
            return float(v)
        except Exception:
            return str(v)

    att_meta = []
    for e in att_empties:
        props = {k: jsonable(e[k]) for k in e.keys()}
        att_meta.append({"name": e.name, "role": props.get("role", ""),
                         "position_m": [round(e.location.x, 3), round(e.location.y, 3), round(e.location.z, 3)],
                         "extras": props})
    height = round(hi.z, 2)
    meta = {
        "asset": spec["slug"], "name_cn": spec["name_cn"], "name_en": spec["name_en"],
        "category": "03_岩石山体", "kind": "rock", "version": "1.1",
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "coordinate_system": "blender_z_up_meters",
        "gltf_axis_note": "导出 glTF 为 Y 轴向上：(x, y, z)_blender -> (x, z, -y)_gltf",
        "blend": spec["slug"] + ".blend",
        "dimensions_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
        "height_m": height,
        "summary_line": "%s · %.2f × %.2f × %.2f m · LOD0/1/2 = %d / %d / %d 面 · 碰撞体 COL_Rock r=%.2f m" % (
            spec["name_cn"], hi.x - lo.x, hi.y - lo.y, hi.z - lo.z,
            lod_entries[0]["tris"], lod_entries[1]["tris"], lod_entries[2]["tris"], spec["collision"]["radius"]),
        "lods": lod_entries,
        "collision": {"node": "COL_Rock", "shape": "cylinder", "radius_m": spec["collision"]["radius"],
                      "height_m": spec["collision"]["height"], "offset_m": [0.0, 0.0, 0.0]},
        "attachments": att_meta,
        "materials": [{
            "name": "M_Rock", "role": "rock",
            "textures": {"albedo": "../_共享/textures/rock_albedo.png",
                         "normal": "../_共享/textures/rock_normal.png",
                         "roughness": "../_共享/textures/rock_rough.png"},
            "pbr": {"roughness_from_texture": True, "metallic": 0.0, "tile_m": 1.2, "uv_projection": "box"},
        }],
        "textures": {"albedo": "../_共享/textures/rock_albedo.png",
                     "normal": "../_共享/textures/rock_normal.png",
                     "roughness": "../_共享/textures/rock_rough.png"},
        "interaction": {"mine": True, "sit": spec["slug"] == "rock_flat", "hide": spec["slug"] == "boulder_large"},
        "renders": {"preview": "preview.png", "raw_preview": "renders/raw_preview.png",
                    "lod_sheet": "lod_sheet.png", "raw_lods": {str(k): v for k, v in raw_lods.items()}},
        "rebuild": "blender -b --factory-startup --python blender/场景素材/_共享/scripts/build_rocks.py -- --only=%s" % spec["slug"],
    }
    core.write_meta(folder, meta)
    write_rock_readme(folder, meta)
    print("ROCK DONE", slug, "tris:", {k: sum(v.values()) for k, v in lod_tris.items()},
          "height %.2f" % height, "%.1fs" % (time.time() - t0))
    return meta


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in argv
    no_render = "--no-render" in argv
    no_glb = "--no-glb" in argv
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    targets = only if only is not None else (list(ROCK_ORDER) if "--all" in argv else ["rock_small"])
    for slug in targets:
        if slug not in ROCK_SPECS:
            print("unknown rock:", slug)
            continue
        print("=" * 70)
        print("BUILD ROCK", slug, "draft" if draft else "final")
        build_rock(slug, draft=draft, do_render=not no_render, do_glb=not no_glb)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
