#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_assets — 校验场景素材库：GLB 结构 / 三角面 / 材质 alphaMode / 挂点 / meta 与文件一致性。

用系统 Python 运行（仅标准库）：
    python verify_assets.py
退出码 0 = 全部通过；1 = 存在错误。
"""
import os
import sys
import json
import struct

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
TREE_ROOT = os.path.join(SCENE_ROOT, "01_树木")
BUILD_ROOT = os.path.join(SCENE_ROOT, "04_住宅建筑")
MODULE_DIR = os.path.join(BUILD_ROOT, "_模块")

errors = []
warnings = []
stats_rows = []


def err(msg):
    errors.append(msg)
    print("  [ERROR]", msg)


def warn(msg):
    warnings.append(msg)
    print("  [WARN ]", msg)


def parse_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError("not glTF")
    off = 12
    j = None
    while off < length:
        clen, ctype = struct.unpack_from("<I4s", data, off)
        cdata = data[off + 8: off + 8 + clen]
        if ctype == b"JSON":
            j = json.loads(cdata.decode("utf-8"))
        off += 8 + clen
    return j, len(data)


def glb_summary(path):
    j, size = parse_glb(path)
    nodes = j.get("nodes", [])
    node_names = [n.get("name", "") for n in nodes]
    tris_by_node = {}
    attrs_by_node = {}
    mat_by_node = {}
    for m in j.get("meshes", []):
        t = 0
        attrs = set()
        mats = set()
        for pr in m.get("primitives", []):
            if "indices" in pr:
                t += j["accessors"][pr["indices"]]["count"] // 3
            else:
                t += j["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
            attrs.update(pr["attributes"].keys())
            if "material" in pr:
                mats.add(j["materials"][pr["material"]].get("name", ""))
        tris_by_node[m.get("name", "")] = t
        attrs_by_node[m.get("name", "")] = attrs
        mat_by_node[m.get("name", "")] = mats
    return {
        "json": j, "size": size, "node_names": node_names, "tris_by_node": tris_by_node,
        "attrs_by_node": attrs_by_node, "mat_by_node": mat_by_node,
        "materials": {m.get("name", ""): m for m in j.get("materials", [])},
        "images": j.get("images", []),
    }


def check_exists(path, label):
    if not os.path.exists(path):
        err("缺少文件: %s (%s)" % (os.path.relpath(path, SCENE_ROOT), label))
        return False
    return True


def verify_tree(folder):
    meta_path = os.path.join(folder, "meta.json")
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    name = meta["name_cn"]
    print("== 树: %s (%s)" % (name, meta["asset"]))
    check_exists(os.path.join(folder, meta["blend"]), "blend")
    for s in ("preview.png", "seasons.png", "lod_sheet.png", "README.md"):
        check_exists(os.path.join(folder, s), s)
    for rel in meta["renders"].get("raw_seasons", {}).values():
        check_exists(os.path.join(folder, rel), "raw season")
    for rel in meta["renders"].get("raw_lods", {}).values():
        check_exists(os.path.join(folder, rel), "raw lod")
    for t in meta.get("textures", {}).values():
        check_exists(os.path.join(folder, t), "texture")
    for s in meta["seasons"].values():
        check_exists(os.path.join(folder, s["atlas"]), "season atlas")

    att_names = [a["name"] for a in meta["attachments"]]
    expected_sm = ["SM_Wood_LOD", "SM_Foliage_LOD"]
    for l in meta["lods"]:
        glb = os.path.join(folder, l["glb"])
        if not check_exists(glb, "glb lod%d" % l["level"]):
            continue
        g = glb_summary(glb)
        names = g["node_names"]
        lod = l["level"]
        for pref in expected_sm:
            if pref + str(lod) not in names:
                err("%s 缺少节点 %s%d" % (l["glb"], pref, lod))
        if "COL_Trunk" not in names:
            err("%s 缺少 COL_Trunk" % l["glb"])
        for an in att_names:
            if an not in names:
                err("%s 缺少挂点节点 %s" % (l["glb"], an))
        # 三角面核对
        sm_tris = sum(v for k, v in g["tris_by_node"].items() if k.startswith("SM_"))
        if sm_tris != l["tris"]:
            err("%s 三角面不一致: glb=%d meta=%d" % (l["glb"], sm_tris, l["tris"]))
        # 叶片材质 alphaMode
        leaf_ok = False
        for mn, m in g["materials"].items():
            if mn.endswith("_Leaf"):
                leaf_ok = True
                if m.get("alphaMode") != "MASK":
                    err("%s 叶片材质 %s alphaMode=%s（应为 MASK）" % (l["glb"], mn, m.get("alphaMode")))
                if abs(float(m.get("alphaCutoff", 0)) - 0.5) > 1e-6:
                    err("%s 叶片材质 %s alphaCutoff 非 0.5" % (l["glb"], mn))
                if not m.get("doubleSided"):
                    err("%s 叶片材质 %s 未 doubleSided" % (l["glb"], mn))
        if not leaf_ok:
            err("%s 未找到叶片材质 (*_Leaf)" % l["glb"])
        # 顶点色
        fol_name = "SM_Foliage_LOD%d" % lod
        wood_name = "SM_Wood_LOD%d" % lod
        if "COLOR_0" not in g["attrs_by_node"].get(fol_name, set()):
            err("%s %s 缺少 COLOR_0" % (l["glb"], fol_name))
        if "COLOR_0" not in g["attrs_by_node"].get(wood_name, set()):
            err("%s %s 缺少 COLOR_0" % (l["glb"], wood_name))
        # 贴图内嵌
        if len(g["images"]) < 2:
            err("%s 内嵌贴图数量不足 (%d)" % (l["glb"], len(g["images"])))
        # 挂点位置核对（glTF Y-up）
        node_map = {n.get("name"): n for n in g["json"].get("nodes", [])}
        for a in meta["attachments"]:
            n = node_map.get(a["name"])
            if n is not None:
                tr = n.get("translation", [0.0, 0.0, 0.0])
                bx, by, bz = a["position_m"]
                if abs(tr[0] - bx) > 0.02 or abs(tr[1] - bz) > 0.02 or abs(tr[2] + by) > 0.02:
                    err("%s 挂点 %s 位置不一致 glb=%s blender=%s" % (l["glb"], a["name"], [round(v, 2) for v in tr], a["position_m"]))
        stats_rows.append(("树", meta["asset"], "LOD%d" % lod, sm_tris, os.path.getsize(glb) // 1024, len(att_names) + 1))


def verify_module(name, m):
    glb = os.path.join(MODULE_DIR, m["glb"])
    blend = os.path.join(MODULE_DIR, m["blend"])
    check_exists(blend, "module blend")
    if not check_exists(glb, "module glb"):
        return
    g = glb_summary(glb)
    node = "SM_%s_LOD0" % name
    if node not in g["node_names"]:
        err("%s 缺少节点 %s" % (m["glb"], node))
    for a in m["attachments"]:
        if a["name"] not in g["node_names"]:
            err("%s 缺少挂点 %s" % (m["glb"], a["name"]))
    t = sum(v for k, v in g["tris_by_node"].items() if k.startswith("SM_"))
    if t != m["tris"]:
        err("%s 三角面不一致: glb=%d meta=%d" % (m["glb"], t, m["tris"]))
    stats_rows.append(("模块", name, "LOD0", t, os.path.getsize(glb) // 1024, len(m["attachments"])))


def verify_house(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    print("== 住宅: %s (%s)" % (meta["name_cn"], meta["asset"]))
    check_exists(os.path.join(folder, meta["blend"]), "blend")
    for s in ("preview.png", "lod_sheet.png", "README.md"):
        check_exists(os.path.join(folder, s), s)
    for rel in meta["renders"].get("raw_lods", {}).values():
        check_exists(os.path.join(folder, rel), "raw lod")
    check_exists(os.path.join(folder, meta["renders"]["raw_preview"]), "raw preview")
    att_names = [a["name"] for a in meta["attachments"]]
    for l in meta["lods"]:
        glb = os.path.join(folder, l["glb"])
        if not check_exists(glb, "glb lod%d" % l["level"]):
            continue
        g = glb_summary(glb)
        names = g["node_names"]
        lod = l["level"]
        if "SM_Structure_LOD%d" % lod not in names:
            err("%s 缺少 SM_Structure_LOD%d" % (l["glb"], lod))
        if "COL_House" not in names:
            err("%s 缺少 COL_House" % l["glb"])
        if lod <= 1:
            if "SM_Door_LOD%d" % lod not in names:
                err("%s 缺少 SM_Door_LOD%d" % (l["glb"], lod))
            if "SM_Windows_LOD%d" % lod not in names:
                err("%s 缺少 SM_Windows_LOD%d" % (l["glb"], lod))
        for an in att_names:
            if an not in names:
                err("%s 缺少挂点节点 %s" % (l["glb"], an))
        sm_tris = sum(v for k, v in g["tris_by_node"].items() if k.startswith("SM_"))
        if sm_tris != l["tris"]:
            err("%s 三角面不一致: glb=%d meta=%d" % (l["glb"], sm_tris, l["tris"]))
        if len(g["images"]) < 6:
            warn("%s 内嵌贴图 %d 张（预期 >= 6）" % (l["glb"], len(g["images"])))
        stats_rows.append(("住宅", meta["asset"], "LOD%d" % lod, sm_tris, os.path.getsize(glb) // 1024, len(att_names) + 1))


def main():
    print("### 01_树木")
    tree_count = 0
    for d in sorted(os.listdir(TREE_ROOT)):
        folder = os.path.join(TREE_ROOT, d)
        if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
            verify_tree(folder)
            tree_count += 1
    if not check_exists(os.path.join(TREE_ROOT, "00_总览.png"), "trees overview"):
        pass
    print("### 04_住宅建筑/_模块")
    idx_path = os.path.join(MODULE_DIR, "modules_meta.json")
    module_names = set()
    if check_exists(idx_path, "modules_meta.json"):
        with open(idx_path, encoding="utf-8") as f:
            idx = json.load(f)
        for m in idx["modules"]:
            module_names.add(m["name"])
            verify_module(m["name"], m)
        check_exists(os.path.join(MODULE_DIR, "00_模块总览.png"), "modules overview")
        check_exists(os.path.join(MODULE_DIR, "renders", "raw_gallery.png"), "raw gallery")
        check_exists(os.path.join(MODULE_DIR, "README.md"), "modules README")
    print("### 04_住宅建筑/组合住宅")
    house_count = 0
    for d in sorted(os.listdir(BUILD_ROOT)):
        folder = os.path.join(BUILD_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.isdir(folder) and os.path.exists(mp):
            with open(mp, encoding="utf-8") as f:
                meta = json.load(f)
            for mod in meta.get("modules_used", {}):
                if mod not in module_names:
                    err("%s 引用了不存在的模块 %s" % (meta["asset"], mod))
            verify_house(folder)
            house_count += 1
    check_exists(os.path.join(BUILD_ROOT, "00_总览.png"), "buildings overview")

    print()
    print("### 汇总")
    print("| 类型 | 资产 | LOD | 三角面 | GLB(KB) | 节点(挂点+碰撞) |")
    print("|---|---|---|---|---|---|")
    for r in stats_rows:
        print("| %s | %s | %s | %d | %d | %d |" % r)
    print()
    print("树 %d 种，模块 %d 个，住宅 %d 套；错误 %d，警告 %d" % (tree_count, len(module_names), house_count, len(errors), len(warnings)))
    if errors:
        print("校验未通过：")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("全部校验通过 (ALL PASS)")


if __name__ == "__main__":
    main()
