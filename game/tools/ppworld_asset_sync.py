#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ppworld_asset_sync — 按 catalog 把 blender/场景素材 的 GLB 同步到 Godot 工程内（res://assets/library）。

用法（系统 Python，仅标准库）：
    python game/tools/ppworld_asset_sync.py                       # 同步 catalog 内全部资产
    python game/tools/ppworld_asset_sync.py --only=oak_lab,house_small,house_two_story
    python game/tools/ppworld_asset_sync.py --category=04_住宅建筑
    python game/tools/ppworld_asset_sync.py --check               # 只检查是否已同步（不复制）

规则：catalog.assets[asset_id].lods[].source_glb（仓库相对）→ <runtime_glb 去掉 res://>（game/assets/library/<分类>/<asset_id>/）。
同步后需运行 Godot 导入（见文件末尾说明）。
"""
import os
import sys
import json
import shutil

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.dirname(GAME_ROOT)
CATALOG_PATH = os.path.join(GAME_ROOT, "data", "assets", "catalog.json")


def rel(path):
    return os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")


def runtime_to_abs(runtime_glb):
    if not runtime_glb.startswith("res://"):
        return None
    return os.path.join(GAME_ROOT, runtime_glb[len("res://"):].replace("/", os.sep))


def main():
    argv = sys.argv[1:]
    check_only = "--check" in argv
    force = "--force" in argv
    only = None
    category = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
        elif a.startswith("--category="):
            category = a.split("=", 1)[1].strip()
    if not os.path.exists(CATALOG_PATH):
        print("[sync] 缺少 catalog：先运行 game/tools/ppworld_asset_catalog.py")
        return 2
    with open(CATALOG_PATH, encoding="utf-8") as f:
        catalog = json.load(f)
    assets = catalog.get("assets", {})
    targets = []
    for aid in sorted(assets.keys()):
        a = assets[aid]
        if only is not None and aid not in only:
            continue
        if category is not None and a.get("category") != category:
            continue
        targets.append(aid)
    if only is not None:
        missing = [x for x in only if x not in assets]
        for m in missing:
            print("  [WARN] catalog 中没有 asset_id:", m)
    copied = skipped = missing_src = 0
    total_bytes = 0
    rows = []
    for aid in targets:
        a = assets[aid]
        for l in a.get("lods", []):
            src = os.path.join(REPO_ROOT, str(l.get("source_glb", "")).replace("/", os.sep))
            dst = runtime_to_abs(str(l.get("runtime_glb", "")))
            if dst is None:
                continue
            if not os.path.exists(src):
                print("  [WARN] 源文件缺失 %s (%s)" % (l.get("source_glb"), aid))
                missing_src += 1
                continue
            same = os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src)
            if check_only:
                if same:
                    skipped += 1
                else:
                    print("  [MISSING] 未同步:", rel(dst))
                continue
            if same and not force:
                skipped += 1
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
            total_bytes += os.path.getsize(dst)
        rows.append((aid, a.get("category"), len(a.get("lods", []))))
    if check_only:
        ok = (skipped == sum(len(assets[x].get("lods", [])) for x in targets) and missing_src == 0)
        print("[sync] check: assets=%d up_to_date=%d missing_src=%d -> %s" % (len(targets), skipped, missing_src, "OK" if ok else "NOT SYNCED"))
        return 0 if ok else 1
    print("[sync] assets=%d  copied=%d  skipped=%d  missing_src=%d  bytes=%.1f MB" % (
        len(targets), copied, skipped, missing_src, total_bytes / 1048576.0))
    for aid, cat, n in rows:
        print("  %-18s %-14s lods=%d" % (aid, cat, n))
    print("[sync] 下一步：运行 Godot 导入（.glb 需要生成 .import 才能被 load）：")
    print('  .tools\\Godot_v4.8-stable_win64_console.exe --headless --path game --import')
    return 0


if __name__ == "__main__":
    sys.exit(main())
