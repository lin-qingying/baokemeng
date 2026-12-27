#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ppworld_asset_catalog — 扫描 blender/场景素材 资产库，生成地图引擎可用的资产目录 catalog.json。

用法（系统 Python，仅标准库）：
    python game/tools/ppworld_asset_catalog.py
    python game/tools/ppworld_asset_catalog.py --check     # 只校验，不写盘

输出：game/data/assets/catalog.json
  - assets：asset_id → 分类 / LOD0-2 GLB（repo 相对源路径 + 约定运行时路径）/ 碰撞 / 挂点 / 门扇 / 占地 / 皮肤状态
  - modules：04_住宅建筑 标准模块（补充记录，供模块化住宅自由拼装）
  - map_layers：blender 分类目录 → 地图数据层映射
  - placeholders：运行时现存占位资源 → 资产库 asset_id 替换对照

这是“建模/美术资产库”与“地图数据/运行时”之间的绑定层：地图层只写 asset_id，
运行时按 catalog 解析 LOD、COL 碰撞、ATT 挂点与交互。
"""
import os
import sys
import json
import re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.dirname(GAME_ROOT)
SCENE_ROOT = os.path.join(REPO_ROOT, "blender", "场景素材")
OUT_PATH = os.path.join(GAME_ROOT, "data", "assets", "catalog.json")

CATEGORY_RE = re.compile(r"^\d\d_")
SKIP_DIRS = {"_共享", "_模块", "__pycache__"}

# blender 分类目录 → 地图数据层
CATEGORY_LAYERS = {
    "01_树木": {"map_layer": "objects/vegetation", "scatter_kind": "tree", "instanced": True,
                "note": "按 Chunk 的 objects/vegetation/*.veg 实例化；LOD / 碰撞见 catalog"},
    "02_花草灌木": {"map_layer": "objects/vegetation", "scatter_kind": "small", "instanced": True,
                    "note": "灌木 / 草丛 / 花丛；地表覆盖类资产未来并入本类或 10_自然装饰"},
    "03_岩石山体": {"map_layer": "objects/vegetation", "scatter_kind": "rock", "instanced": True,
                    "note": "当前运行时 scatter 表的 kind=rock；建议后续把目录改名/泛化为 objects/scatter"},
    "04_住宅建筑": {"map_layer": "settlements/buildings.json", "scatter_kind": "building", "instanced": False,
                    "note": "普通房屋：模块化资产 + 预组合住宅单元（house_small / house_two_story / house_cottage）"},
    "05_公共建筑": {"map_layer": "settlements/buildings.json", "scatter_kind": "building", "instanced": False,
                    "note": "FRLG 官方公共建筑复刻（宝可梦中心 / 友好商店 / 大木研究所 / 关都八大道馆）；独立设计"},
    "06_特殊地标": {"map_layer": "objects/special_geometry/special_geometry.json", "scatter_kind": "special_geometry", "instanced": False,
                    "note": "独立碰撞与 nav_blocks 的 Special Geometry"},
    "07_桥梁道路": {"map_layer": "infrastructure/roads/roads.json", "scatter_kind": "road_module", "instanced": False,
                    "note": "桥墩 / 桥面 / 栏杆等模块；路面本身由道路系统矢量生成"},
    "08_街道设施": {"map_layer": "objects/landmarks/landmarks.json", "scatter_kind": "landmark", "instanced": False,
                    "note": "路牌 / 路灯 / 长椅 / 围栏等；可由 roads.json 的 decoration_rules 引用 asset_id 展开"},
    "09_室内家具": {"map_layer": "interior_scene", "scatter_kind": "furniture", "instanced": False,
                    "note": "不进地图 Chunk 层，作为建筑内部独立场景资源"},
    "10_自然装饰": {"map_layer": "objects/vegetation", "scatter_kind": "small", "instanced": True,
                    "note": "地表覆盖 / 苔藓 / 落叶等自然装饰，按实例层 scatter 放置"},
    "11_交互物件": {"map_layer": "objects/landmarks/landmarks.json", "scatter_kind": "interactive", "instanced": False,
                    "note": "可交互物件（宝箱 / 告示牌 / 机关），带 ATT_* 挂点"},
}

# 运行时现存占位资源（旧 GLB / 程序化 style / 地标 type）→ 资产库 asset_id
PLACEHOLDERS = {
    "vegetation": {
        "note": "ppworld_build.py VEG_ASSETS（旧 GLB 名）→ 资产库 asset_id；构建时 resolve_region_veg_assets() 把映射写入 vegetation.json 的 asset_id / library_lods，并用资产库碰撞规格；null = 暂无对应资产（fern 仍走旧 GLB）",
        "map": {
            "tree_island_a": "oak", "tree_island_b": "oak", "tree_fir": "fir", "tree_jacaranda": "blossom",
            "fern": None, "shrub_a": "shrub", "grass_clump_a": "grass_clump", "flower_clump": "flower_patch",
            "boulder": "rock_small", "rock_moss": "rock_flat",
        },
    },
    "buildings": {
        "note": "settlements/buildings.json 的 style / resource_id → 资产库 asset_id（新增 asset_id 字段后由 catalog 解析）",
        "map": {
            "building_style_0": "house_small", "building_style_1": "oak_lab", "building_style_2": "house_two_story",
            "building_style_3": None,
        },
    },
    "landmarks": {
        "note": "objects/landmarks/landmarks.json 的 type → 资产库 asset_id（08_街道设施）；无资产库映射的 type 走旧 props GLB / 程序化。运行时 pp_landmarks.gd 解析顺序：spec.model → catalog:asset_id → catalog:placeholders.landmarks[type] → 旧 props GLB（res://assets/models_gl/props/*.glb）→ 程序化部件。",
        "map": {"signpost": "signpost", "lamp": "lamp", "fence": "fence", "crate": "crate", "flower_bed": "flower_bed", "bench": "bench", "well": None, "market_stall": None, "barrel": None, "hay_bale": None, "boat": None},
    },
}

SKIN_DEFAULT = "bright_natural_stylized_v1"
SKIN_STATUS_BY_CAT = {
    "01_树木": "bright_natural_stylized_v1",
    "02_花草灌木": "bright_natural_stylized_v1",
    "03_岩石山体": "bright_natural_stylized_v1",
    "04_住宅建筑": "bright_natural_stylized_v1",
    "05_公共建筑": "bright_natural_stylized_v1",
    "08_街道设施": "bright_natural_stylized_v1",
}


def rel(path):
    return os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")


def compact_doors(meta):
    """从 entrance.leaves 提取运行时需要的门扇节点约定。"""
    ent = meta.get("entrance") or {}
    out = []
    if not ent:
        # 04_住宅建筑：门扇信息在 meta.interaction.door（单扇 SM_Door_LOD0，原点在 ATT_Door_Hinge）
        d = (meta.get("interaction") or {}).get("door") or {}
        if d.get("object") and d.get("hinge_anchor"):
            ang = float(d.get("open_angle_deg", 95.0))
            return {"type": "single_hinged", "opening_m": None, "leaves": [{
                "node": str(d["object"]).replace("_LOD0", ""), "type": "hinged", "anchor": d.get("hinge_anchor"),
                "hinge_side": "left", "open_angle_signed_deg": -ang, "size_m": None,
            }]}
    for lf in ent.get("leaves", []):
        item = {"node": lf.get("node")}
        if "hinge_anchor" in lf:
            item["type"] = "hinged"
            item["anchor"] = lf.get("hinge_anchor")
            item["hinge_m"] = lf.get("hinge_m")
            item["hinge_side"] = lf.get("hinge_side")
            item["open_angle_signed_deg"] = lf.get("open_angle_signed_deg")
        else:
            item["type"] = "slide"
            item["anchor"] = lf.get("origin_anchor")
            item["origin_m"] = lf.get("origin_m")
            item["slide_axis"] = lf.get("slide_axis", "X")
            item["slide_direction"] = lf.get("slide_direction")
            item["slide_distance_m"] = lf.get("slide_distance_m")
        item["size_m"] = lf.get("size_m")
        out.append(item)
    return {"type": ent.get("type"), "opening_m": ent.get("opening_m"), "leaves": out}


def scan_assets():
    assets = {}
    categories = []
    for cat in sorted(os.listdir(SCENE_ROOT)):
        cdir = os.path.join(SCENE_ROOT, cat)
        if not (os.path.isdir(cdir) and CATEGORY_RE.match(cat)):
            continue
        categories.append(cat)
        for folder in sorted(os.listdir(cdir)):
            fdir = os.path.join(cdir, folder)
            if not os.path.isdir(fdir) or folder in SKIP_DIRS or folder.startswith("_"):
                continue
            mp = os.path.join(fdir, "meta.json")
            if not os.path.exists(mp):
                continue
            with open(mp, encoding="utf-8") as f:
                meta = json.load(f)
            asset_id = str(meta.get("asset") or folder.split("_", 2)[-1])
            lods = []
            for l in meta.get("lods", []):
                glb = l.get("glb")
                if not glb:
                    continue
                src = os.path.join(fdir, glb)
                lods.append({
                    "level": int(l.get("level", 0)),
                    "file": glb,
                    "source_glb": rel(src),
                    "runtime_glb": "res://assets/library/%s/%s/%s" % (cat, asset_id, glb),
                    "source_exists": os.path.exists(src),
                    "tris": l.get("tris"),
                    "switch_m": l.get("suggested_switch_m"),
                })
            collision = meta.get("collision") or {}
            atts = []
            for a in meta.get("attachments", []):
                atts.append({
                    "name": a.get("name"), "role": a.get("role", ""),
                    "position_m": a.get("position_m"), "extras": a.get("extras", {}),
                })
            entry = {
                "id": asset_id,
                "name_cn": meta.get("name_cn", ""),
                "name_en": meta.get("name_en", ""),
                "category": cat,
                "kind": meta.get("kind", CATEGORY_LAYERS.get(cat, {}).get("scatter_kind", "unknown")),
                "meta_path": rel(mp),
                "blend": rel(os.path.join(fdir, meta.get("blend", ""))) if meta.get("blend") else None,
                "lods": lods,
                "collision": {
                    "node": collision.get("node"), "shape": collision.get("shape"),
                    "size_m": collision.get("size_m"), "radius_m": collision.get("radius_m"),
                    "height_m": collision.get("height_m"), "offset_m": collision.get("offset_m", [0, 0, 0]),
                    "note": collision.get("note", ""),
                },
                "attachments": atts,
                "footprint_m": meta.get("footprint_m"),
                "dimensions_m": meta.get("dimensions_m"),
                "doors": compact_doors(meta),
                "skin": SKIN_DEFAULT,
                "skin_status": SKIN_STATUS_BY_CAT.get(cat, "not_started"),
                "map_layer": CATEGORY_LAYERS.get(cat, {}).get("map_layer"),
                "scatter_kind": CATEGORY_LAYERS.get(cat, {}).get("scatter_kind"),
                "version": meta.get("version", "1.0"),
            }
            if meta.get("gym"):
                entry["gym"] = meta["gym"]
            if meta.get("modules_used"):
                entry["modules_used"] = meta["modules_used"]
            if meta.get("roof"):
                entry["roof"] = {"type": meta["roof"].get("type"), "ridge_height_m": meta["roof"].get("ridge_height_m")}
            assets[asset_id] = entry
    return categories, assets


def scan_modules():
    idx = os.path.join(SCENE_ROOT, "04_住宅建筑", "_模块", "modules_meta.json")
    if not os.path.exists(idx):
        return []
    with open(idx, encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for m in data.get("modules", []):
        out.append({
            "name": m.get("name"), "name_cn": m.get("name_cn"), "category": m.get("category"),
            "tris": m.get("tris"), "glb": m.get("glb"), "size_m": m.get("size_m"),
            "attachments": [a.get("name") for a in m.get("attachments", [])],
            "runtime_glb": "res://assets/library/04_住宅建筑/_模块/%s" % (m.get("glb") or ""),
        })
    return out


def build_catalog():
    categories, assets = scan_assets()
    modules = scan_modules()
    cat_stats = {}
    for cat in categories:
        items = [a for a in assets.values() if a["category"] == cat]
        cat_stats[cat] = {"assets": len(items), "ids": sorted(a["id"] for a in items)}
    catalog = {
        "format": "PPWorldAssetCatalog",
        "format_version": 1,
        "generated_by": "game/tools/ppworld_asset_catalog.py",
        "source_root": "blender/场景素材",
        "description": "场景资产目录（建模/美术资产库 ↔ 地图数据/运行时的绑定层）：地图层只存 asset_id，运行时按本目录解析 LOD / COL / ATT / 门扇 / 皮肤。",
        "skin_default": SKIN_DEFAULT,
        "runtime_sync": {
            "runtime_root": "res://assets/library",
            "tool": "game/tools/ppworld_asset_sync.py",
            "rule": "运行 ppworld_asset_sync.py 把 source_glb 同步到 <runtime_root>/<category>/<asset_id>/<file>，再执行 Godot --headless --path game --import；运行时 pp_world_data/pp_building 按 asset_id 读本目录的 runtime_glb，缺失的 GLB 自动回退程序化占位。",
            "note": "source_glb 为仓库相对路径，仅供离线工具/同步脚本使用，Godot 运行时不能直接以 res:// 读取 game/ 之外的 blender/。",
        },
        "map_layers": CATEGORY_LAYERS,
        "placeholders": PLACEHOLDERS,
        "categories": cat_stats,
        "assets": assets,
        "modules": modules,
    }
    return catalog


def validate(catalog):
    errs = []
    if catalog["categories"]:
        pass
    for aid, a in catalog["assets"].items():
        if not a["lods"]:
            errs.append("%s: 无 LOD 记录" % aid)
        for l in a["lods"]:
            if not l["source_exists"]:
                errs.append("%s: 缺少 GLB %s" % (aid, l["source_glb"]))
        if not a["collision"].get("node") and a["kind"] not in ("plant", "small"):
            errs.append("%s: 缺少 collision.node" % aid)
    return errs


def main():
    catalog = build_catalog()
    errs = validate(catalog)
    n = len(catalog["assets"])
    print("[catalog] assets=%d modules=%d categories=%d errors=%d" % (n, len(catalog["modules"]), len(catalog["categories"]), len(errs)))
    for cat, st in catalog["categories"].items():
        print("  %s: %d  %s" % (cat, st["assets"], ", ".join(st["ids"])))
    for e in errs:
        print("  [ERROR]", e)
    if "--check" in sys.argv:
        return 1 if errs else 0
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=1)
    print("[catalog] wrote", rel(OUT_PATH), os.path.getsize(OUT_PATH) // 1024, "KB")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
