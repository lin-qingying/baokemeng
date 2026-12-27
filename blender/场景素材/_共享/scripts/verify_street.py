#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_street — 校验 08_街道设施：GLB 结构 / 交互节点 / 三角面 / 挂点 / 碰撞 / 贴图 / meta 一致性。

用系统 Python 运行（仅标准库）：
    python verify_street.py
退出码 0 = 全部通过；1 = 存在错误。
"""
import os
import sys
import json
import struct

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STREET_ROOT = os.path.join(SCENE_ROOT, "08_街道设施")

errors = []
warnings = []
rows = []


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
    return {"json": j, "nodes": j.get("nodes", []), "names": [n.get("name", "") for n in j.get("nodes", [])],
            "node_map": {n.get("name"): n for n in j.get("nodes", [])}, "tris": tris, "images": j.get("images", [])}


def check(path, label):
    if not os.path.exists(path):
        err("缺少文件: %s (%s)" % (os.path.relpath(path, SCENE_ROOT), label))
        return False
    return True


def vec_close(a, b, tol=0.02):
    return all(abs(float(a[i]) - float(b[i])) <= tol for i in range(3))


def verify_asset(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    slug = meta["asset"]
    ltype = meta.get("landmark_type", slug)
    print("== 街道设施: %s (%s / landmark_type=%s)" % (meta["name_cn"], slug, ltype))
    check(os.path.join(folder, meta["blend"]), "blend")
    for s in ("preview.png", "lod_sheet.png", "README.md"):
        check(os.path.join(folder, s), s)
    for rel in meta["renders"].get("raw_lods", {}).values():
        check(os.path.join(folder, rel), "raw lod")
    check(os.path.join(folder, meta["renders"]["raw_preview"]), "raw preview")
    for k, tex in meta.get("textures", {}).items():
        for kind, rel in tex.items():
            check(os.path.join(folder, rel), "%s %s" % (k, kind))
    if slug != ltype:
        err("%s: asset slug 与 landmark_type 不一致 (%s != %s)" % (slug, slug, ltype))
    state_nodes = meta.get("state_nodes") or {}
    att_names = [a["name"] for a in meta["attachments"]]
    col_node = meta["collision"]["node"]
    for l in meta["lods"]:
        glb = os.path.join(folder, l["glb"])
        if not check(glb, "glb lod%d" % l["level"]):
            continue
        g = summary(glb)
        names = g["names"]
        lod = l["level"]
        struct = "SM_Structure_LOD%d" % lod
        if struct not in names:
            err("%s 缺少节点 %s" % (l["glb"], struct))
        if col_node not in names:
            err("%s 缺少碰撞节点 %s" % (l["glb"], col_node))
        for an in att_names:
            if an not in names:
                err("%s 缺少挂点 %s" % (l["glb"], an))
        # 交互节点：LOD0 必须是精确名字（运行时 find_child 精确匹配）；LOD1/2 允许 _LOD<n> 后缀
        inode = state_nodes.get("interactive_node")
        if inode:
            hit = inode in names if lod == 0 else any(n == inode or n.startswith(inode + "_") for n in names)
            if not hit:
                err("%s 缺少交互节点 %s（LOD%d）" % (l["glb"], inode, lod))
            child = state_nodes.get("child")
            if child:
                chit = child in names if lod == 0 else any(n == child or n.startswith(child + "_") for n in names)
                if not chit:
                    err("%s 缺少交互子节点 %s（LOD%d）" % (l["glb"], child, lod))
        sm_tris = sum(v for k, v in g["tris"].items() if not k.startswith("COL_"))
        if sm_tris != l["tris"]:
            err("%s 三角面不一致: glb=%d meta=%d" % (l["glb"], sm_tris, l["tris"]))
        if lod == 0 and len(g["images"]) < 3:
            warn("%s 内嵌贴图 %d 张（木/石贴图材质预期 >= 3）" % (l["glb"], len(g["images"])))
        cn = g["node_map"].get(col_node, {})
        tr = cn.get("translation", [0.0, 0.0, 0.0])
        ox, oy, oz = meta["collision"]["offset_m"]
        if not vec_close(tr, [ox, oz, -oy], 0.02):
            err("%s 碰撞节点位置不一致 glb=%s blender=%s" % (l["glb"], [round(v, 2) for v in tr], meta["collision"]["offset_m"]))
        for a in meta["attachments"]:
            n = g["node_map"].get(a["name"])
            if n is None:
                continue
            tr = n.get("translation", [0.0, 0.0, 0.0])
            bx, by, bz = a["position_m"]
            if not vec_close(tr, [bx, bz, -by], 0.02):
                err("%s 挂点 %s 位置不一致 glb=%s blender=%s" % (l["glb"], a["name"], [round(v, 2) for v in tr], a["position_m"]))
            ex = n.get("extras", {})
            if ex.get("role") != a["role"]:
                err("%s 挂点 %s extras.role 不一致" % (l["glb"], a["name"]))
        rows.append((slug, "LOD%d" % lod, sm_tris, os.path.getsize(glb) // 1024, len(att_names) + 1))


def main():
    print("### 08_街道设施")
    count = 0
    for d in sorted(os.listdir(STREET_ROOT)):
        folder = os.path.join(STREET_ROOT, d)
        if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
            verify_asset(folder)
            count += 1
    check(os.path.join(STREET_ROOT, "00_总览.png"), "street overview")
    check(os.path.join(STREET_ROOT, "README.md"), "street README")
    print()
    print("### 汇总")
    print("| 资产 | LOD | 三角面 | GLB(KB) | 节点(挂点+碰撞) |")
    print("|---|---|---|---|---|")
    for r in rows:
        print("| %s | %s | %d | %d | %d |" % r)
    print()
    print("街道设施 %d 套；错误 %d，警告 %d" % (count, len(errors), len(warnings)))
    if errors:
        print("校验未通过：")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("全部校验通过 (ALL PASS)")


if __name__ == "__main__":
    main()
