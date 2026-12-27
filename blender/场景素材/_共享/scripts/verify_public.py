#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_public — 校验 05_公共建筑：GLB 结构 / 三角面 / 节点 / 门扇原点 / 挂点 / 贴图 / meta 一致性。

用系统 Python 运行（仅标准库）：
    python verify_public.py
退出码 0 = 全部通过；1 = 存在错误。
"""
import os
import sys
import json
import struct

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PUBLIC_ROOT = os.path.join(SCENE_ROOT, "05_公共建筑")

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
    tris_by_node, mats_by_node, attrs_by_node = {}, {}, {}
    for m in j.get("meshes", []):
        t = 0
        mats = set()
        attrs = set()
        for pr in m.get("primitives", []):
            if "indices" in pr:
                t += j["accessors"][pr["indices"]]["count"] // 3
            else:
                t += j["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
            attrs.update(pr["attributes"].keys())
            if "material" in pr:
                mats.add(j["materials"][pr["material"]].get("name", ""))
        tris_by_node[m.get("name", "")] = t
        mats_by_node[m.get("name", "")] = mats
        attrs_by_node[m.get("name", "")] = attrs
    return {
        "json": j, "size": size,
        "node_names": [n.get("name", "") for n in nodes],
        "node_map": {n.get("name"): n for n in nodes},
        "tris_by_node": tris_by_node, "mats_by_node": mats_by_node, "attrs_by_node": attrs_by_node,
        "materials": {m.get("name", ""): m for m in j.get("materials", [])},
        "images": j.get("images", []),
    }


def check_exists(path, label):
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
    print("== 公共建筑: %s (%s)" % (meta["name_cn"], slug))
    check_exists(os.path.join(folder, meta["blend"]), "blend")
    for s in ("preview.png", "lod_sheet.png", "README.md"):
        check_exists(os.path.join(folder, s), s)
    r = meta["renders"]
    check_exists(os.path.join(folder, r["raw_preview"]), "raw preview")
    for rel in r.get("raw_lods", {}).values():
        check_exists(os.path.join(folder, rel), "raw lod")
    for k, tex in meta.get("textures", {}).items():
        for kind, rel in tex.items():
            check_exists(os.path.join(folder, rel), "%s %s" % (k, kind))
    if len(meta.get("textures", {})) < 4:
        err("%s 贴图引用不足 (%d)" % (slug, len(meta.get("textures", {}))))

    att_names = [a["name"] for a in meta["attachments"]]
    col_node = meta["collision"]["node"]
    leaves = meta["entrance"]["leaves"]
    leaf_nodes = [lf["node"] for lf in leaves]

    for l in meta["lods"]:
        glb_rel = l["glb"]
        glb = os.path.join(folder, glb_rel)
        if not check_exists(glb, "glb lod%d" % l["level"]):
            continue
        g = glb_summary(glb)
        names = g["node_names"]
        lod = l["level"]
        struct = "SM_Structure_LOD%d" % lod
        if struct not in names:
            err("%s 缺少节点 %s" % (glb_rel, struct))
        if col_node not in names:
            err("%s 缺少碰撞体 %s" % (glb_rel, col_node))
        for an in att_names:
            if an not in names:
                err("%s 缺少挂点节点 %s" % (glb_rel, an))
        # 门扇节点：LOD0/1 独立存在，LOD2 不应存在（合并进结构体）
        for ln in leaf_nodes:
            dn = "%s_LOD%d" % (ln, lod)
            if lod <= 1 and dn not in names:
                err("%s 缺少门扇节点 %s" % (glb_rel, dn))
            if lod == 2 and dn in names:
                err("%s LOD2 不应含独立门扇节点 %s" % (glb_rel, dn))
            if lod <= 1 and dn in names and dn in g["tris_by_node"]:
                if g["tris_by_node"][dn] <= 0:
                    err("%s 门扇 %s 无三角面" % (glb_rel, dn))
        # 三角面核对
        sm_tris = sum(v for k, v in g["tris_by_node"].items() if k.startswith("SM_"))
        if sm_tris != l["tris"]:
            err("%s 三角面不一致: glb=%d meta=%d" % (glb_rel, sm_tris, l["tris"]))
        # 贴图内嵌
        if len(g["images"]) < 6:
            warn("%s 内嵌贴图 %d 张（预期 >= 6）" % (glb_rel, len(g["images"])))
        # 碰撞盒节点位置
        cn = g["node_map"].get(col_node, {})
        tr = cn.get("translation", [0.0, 0.0, 0.0])
        ox, oy, oz = meta["collision"]["offset_m"]
        if not vec_close(tr, [ox, oz, -oy], 0.02):
            err("%s 碰撞体节点位置不一致 glb=%s blender=%s" % (glb_rel, [round(v, 2) for v in tr], meta["collision"]["offset_m"]))
        # 挂点位置与 extras
        for a in meta["attachments"]:
            n = g["node_map"].get(a["name"])
            if n is None:
                continue
            tr = n.get("translation", [0.0, 0.0, 0.0])
            bx, by, bz = a["position_m"]
            if not vec_close(tr, [bx, bz, -by], 0.02):
                err("%s 挂点 %s 位置不一致 glb=%s blender=%s" % (glb_rel, a["name"], [round(v, 2) for v in tr], a["position_m"]))
            ex = n.get("extras", {})
            if ex.get("role") != a["role"]:
                err("%s 挂点 %s extras.role=%r 与 meta=%r 不一致" % (glb_rel, a["name"], ex.get("role"), a["role"]))
        # 门扇节点原点
        if lod <= 1:
            for lf in leaves:
                dn = "%s_LOD%d" % (lf["node"], lod)
                n = g["node_map"].get(dn)
                if n is None:
                    continue
                exp = lf.get("hinge_m", lf.get("origin_m"))
                tr = n.get("translation", [0.0, 0.0, 0.0])
                ex, ey, ez = exp
                if not vec_close(tr, [ex, ez, -ey], 0.02):
                    err("%s 门扇节点 %s 原点不一致 glb=%s blender=%s" % (glb_rel, dn, [round(v, 2) for v in tr], exp))
        # 统计
        stats_rows.append((slug, "LOD%d" % lod, sm_tris, os.path.getsize(glb) // 1024, len(att_names) + 1))


def main():
    print("### 05_公共建筑")
    count = 0
    for d in sorted(os.listdir(PUBLIC_ROOT)):
        folder = os.path.join(PUBLIC_ROOT, d)
        if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
            verify_asset(folder)
            count += 1
    check_exists(os.path.join(PUBLIC_ROOT, "00_总览.png"), "public overview")
    check_exists(os.path.join(PUBLIC_ROOT, "README.md"), "public README")

    print()
    print("### 汇总")
    print("| 资产 | LOD | 三角面 | GLB(KB) | 节点(挂点+碰撞) |")
    print("|---|---|---|---|---|")
    for r in stats_rows:
        print("| %s | %s | %d | %d | %d |" % r)
    print()
    print("公共建筑 %d 套；错误 %d，警告 %d" % (count, len(errors), len(warnings)))
    if errors:
        print("校验未通过：")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("全部校验通过 (ALL PASS)")


if __name__ == "__main__":
    main()
