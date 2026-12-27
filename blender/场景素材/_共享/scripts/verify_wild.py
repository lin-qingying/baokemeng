#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_wild — 校验 02_花草灌木 / 03_岩石山体：GLB 结构 / 三角面 / alphaMode / 挂点 / 碰撞 / meta 一致性。

用系统 Python 运行（仅标准库）：
    python verify_wild.py
退出码 0 = 全部通过；1 = 存在错误。
"""
import os
import sys
import json
import struct

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PLANT_ROOT = os.path.join(SCENE_ROOT, "02_花草灌木")
ROCK_ROOT = os.path.join(SCENE_ROOT, "03_岩石山体")

errors, warnings, rows = [], [], []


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
    return j


def summary(path):
    j = parse_glb(path)
    tris, attrs = {}, {}
    for m in j.get("meshes", []):
        t = 0
        a = set()
        for pr in m.get("primitives", []):
            if "indices" in pr:
                t += j["accessors"][pr["indices"]]["count"] // 3
            else:
                t += j["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
            a.update(pr["attributes"].keys())
        tris[m.get("name", "")] = t
        attrs[m.get("name", "")] = a
    return {"json": j, "names": [n.get("name", "") for n in j.get("nodes", [])],
            "node_map": {n.get("name"): n for n in j.get("nodes", [])}, "tris": tris, "attrs": attrs,
            "materials": {m.get("name", ""): m for m in j.get("materials", [])}, "images": j.get("images", [])}


def check(path, label):
    if not os.path.exists(path):
        err("缺少文件: %s (%s)" % (os.path.relpath(path, SCENE_ROOT), label))
        return False
    return True


def vec_close(a, b, tol=0.02):
    return all(abs(float(a[i]) - float(b[i])) <= tol for i in range(3))


def verify_asset(folder, kind):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    slug = meta["asset"]
    print("== %s: %s (%s)" % ("花草灌木" if kind == "plant" else "岩石", meta["name_cn"], slug))
    check(os.path.join(folder, meta["blend"]), "blend")
    need = ["preview.png", "lod_sheet.png", "README.md"] + (["seasons.png"] if kind == "plant" else [])
    for s in need:
        check(os.path.join(folder, s), s)
    r = meta["renders"]
    check(os.path.join(folder, r["raw_preview"]), "raw preview")
    for rel in r.get("raw_lods", {}).values():
        check(os.path.join(folder, rel), "raw lod")
    for rel in r.get("raw_seasons", {}).values():
        check(os.path.join(folder, rel), "raw season")
    for t in meta.get("textures", {}).values():
        check(os.path.join(folder, t), "texture")
    att_names = [a["name"] for a in meta["attachments"]]
    sm_name = "SM_Foliage_LOD" if kind == "plant" else "SM_Rock_LOD"
    leaf_mat = meta.get("leaf_material", "")
    col = meta.get("collision")
    for l in meta["lods"]:
        glb = os.path.join(folder, l["glb"])
        if not check(glb, "glb lod%d" % l["level"]):
            continue
        g = summary(glb)
        lod = l["level"]
        if sm_name + str(lod) not in g["names"]:
            err("%s 缺少节点 %s%d" % (l["glb"], sm_name, lod))
        if col:
            if str(col.get("node", "")) not in g["names"]:
                err("%s 缺少碰撞节点 %s" % (l["glb"], col.get("node")))
        for an in att_names:
            if an not in g["names"]:
                err("%s 缺少挂点 %s" % (l["glb"], an))
        sm_tris = sum(v for k, v in g["tris"].items() if k.startswith("SM_"))
        if sm_tris != l["tris"]:
            err("%s 三角面不一致: glb=%d meta=%d" % (l["glb"], sm_tris, l["tris"]))
        if kind == "plant":
            lm = g["materials"].get(leaf_mat)
            if lm is None:
                err("%s 缺少叶片材质 %s" % (l["glb"], leaf_mat))
            else:
                if lm.get("alphaMode") != "MASK":
                    err("%s 叶片材质 alphaMode=%s（应为 MASK）" % (l["glb"], lm.get("alphaMode")))
                if abs(float(lm.get("alphaCutoff", 0)) - 0.5) > 1e-6:
                    err("%s 叶片材质 alphaCutoff 非 0.5" % l["glb"])
                if not lm.get("doubleSided"):
                    err("%s 叶片材质未 doubleSided" % l["glb"])
            fol = sm_name + str(lod)
            if "COLOR_0" not in g["attrs"].get(fol, set()):
                err("%s %s 缺少 COLOR_0" % (l["glb"], fol))
            if len(g["images"]) < 1:
                warn("%s 内嵌贴图 0 张" % l["glb"])
        else:
            if len(g["images"]) < 3:
                warn("%s 内嵌贴图 %d 张（rock PBR 预期 3）" % (l["glb"], len(g["images"])))
        cn = g["node_map"].get(str(col.get("node", "")), {}) if col else {}
        if col:
            tr = cn.get("translation", [0.0, 0.0, 0.0])
            ox, oy, oz = col.get("offset_m", [0, 0, 0])
            if not vec_close(tr, [ox, oz, -oy], 0.02):
                err("%s 碰撞节点位置不一致 glb=%s blender=%s" % (l["glb"], [round(v, 2) for v in tr], col.get("offset_m")))
        for a in meta["attachments"]:
            n = g["node_map"].get(a["name"])
            if n is None:
                continue
            tr = n.get("translation", [0.0, 0.0, 0.0])
            bx, by, bz = a["position_m"]
            if not vec_close(tr, [bx, bz, -by], 0.02):
                err("%s 挂点 %s 位置不一致 glb=%s blender=%s" % (l["glb"], a["name"], [round(v, 2) for v in tr], a["position_m"]))
        rows.append((kind, slug, "LOD%d" % lod, sm_tris, os.path.getsize(glb) // 1024, len(att_names) + (1 if col else 0)))


def main():
    print("### 02_花草灌木")
    pc = 0
    for d in sorted(os.listdir(PLANT_ROOT)):
        folder = os.path.join(PLANT_ROOT, d)
        if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
            verify_asset(folder, "plant")
            pc += 1
    check(os.path.join(PLANT_ROOT, "00_总览.png"), "plants overview")
    check(os.path.join(PLANT_ROOT, "README.md"), "plants README")
    print("### 03_岩石山体")
    rc = 0
    for d in sorted(os.listdir(ROCK_ROOT)):
        folder = os.path.join(ROCK_ROOT, d)
        if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
            verify_asset(folder, "rock")
            rc += 1
    check(os.path.join(ROCK_ROOT, "00_总览.png"), "rocks overview")
    check(os.path.join(ROCK_ROOT, "README.md"), "rocks README")
    print()
    print("### 汇总")
    print("| 类型 | 资产 | LOD | 三角面 | GLB(KB) | 节点(挂点+碰撞) |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print("| %s | %s | %s | %d | %d | %d |" % r)
    print()
    print("花草灌木 %d 套，岩石 %d 套；错误 %d，警告 %d" % (pc, rc, len(errors), len(warnings)))
    if errors:
        print("校验未通过：")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("全部校验通过 (ALL PASS)")


if __name__ == "__main__":
    main()
