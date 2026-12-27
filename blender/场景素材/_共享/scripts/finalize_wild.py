#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finalize_wild — 02_花草灌木 / 03_岩石山体 预览合成：preview.png / seasons.png（02）/ lod_sheet.png / 类别 00_总览.png。

用系统 Python + Pillow 运行（不依赖 Blender）：
    python finalize_wild.py
"""
import os
import sys
import json
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PLANT_ROOT = os.path.join(SCENE_ROOT, "02_花草灌木")
ROCK_ROOT = os.path.join(SCENE_ROOT, "03_岩石山体")

from finalize_previews import add_caption, sheet, add_caption as _cap, ACCENT

PLANT_ORDER = ["01_灌木_shrub", "02_草丛_grass_clump", "03_花丛_flower_patch"]
ROCK_ORDER = ["01_岩石_rock_small", "02_岩石_rock_flat", "03_巨石_boulder_large"]


def load_meta(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        return json.load(f)


def finalize_plant(folder):
    meta = load_meta(folder)
    renders = os.path.join(folder, "renders")
    raw = Image.open(os.path.join(renders, "raw_preview.png"))
    subtitle = "高 %.2f m · LOD0 %d 面 · %s · 挂点 %d 个" % (
        meta["height_m"], meta["lods"][0]["tris"],
        ("碰撞体 %s r=%.2f" % (meta["collision"]["node"], meta["collision"]["radius_m"])) if meta.get("collision") else "无行走碰撞",
        len(meta["attachments"]))
    add_caption(raw, "%s  %s" % (meta["name_cn"], meta["name_en"]), subtitle).save(os.path.join(folder, "preview.png"), optimize=True)
    print("wrote", os.path.relpath(os.path.join(folder, "preview.png"), SCENE_ROOT))
    cells = []
    for s in ("spring", "summer", "autumn", "winter"):
        sm = meta["seasons"][s]
        im = Image.open(os.path.join(renders, "raw_season_%s.png" % s))
        cells.append((im, sm["label_cn"], "同一网格/相机，仅替换叶片季节材质"))
    sheet(cells, "%s · 四季材质" % meta["name_cn"], "同一网格/同一相机，仅替换季节材质（色相/饱和度/明度/混色）",
          os.path.join(folder, "seasons.png"))
    cells = []
    for l in meta["lods"]:
        im = Image.open(os.path.join(renders, "raw_lod_%d.png" % l["level"]))
        sw = "默认显示" if l["level"] == 0 else "建议 ≈%d m 切换" % l["suggested_switch_m"]
        cells.append((im, "LOD%d · %s tris" % (l["level"], format(l["tris"], ",")), sw))
    sheet(cells, "%s · LOD 对比" % meta["name_cn"], "LOD0 完整叶簇 → LOD1 简化卡片 → LOD2 远景大卡片",
          os.path.join(folder, "lod_sheet.png"))


def finalize_rock(folder):
    meta = load_meta(folder)
    renders = os.path.join(folder, "renders")
    raw = Image.open(os.path.join(renders, "raw_preview.png"))
    subtitle = "尺寸 %.2f×%.2f×%.2f m · LOD0 %d 面 · 碰撞体 COL_Rock r=%.2f m · 挂点 %d 个" % (
        meta["dimensions_m"][0], meta["dimensions_m"][1], meta["dimensions_m"][2], meta["lods"][0]["tris"],
        meta["collision"]["radius_m"], len(meta["attachments"]))
    add_caption(raw, "%s  %s" % (meta["name_cn"], meta["name_en"]), subtitle).save(os.path.join(folder, "preview.png"), optimize=True)
    print("wrote", os.path.relpath(os.path.join(folder, "preview.png"), SCENE_ROOT))
    cells = []
    for l in meta["lods"]:
        im = Image.open(os.path.join(renders, "raw_lod_%d.png" % l["level"]))
        sw = "默认显示" if l["level"] == 0 else "建议 ≈%d m 切换" % l["suggested_switch_m"]
        cells.append((im, "LOD%d · %s tris" % (l["level"], format(l["tris"], ",")), sw))
    sheet(cells, "%s · LOD 对比" % meta["name_cn"], "LOD0 完整岩面 → LOD1 简化 → LOD2 远景轮廓",
          os.path.join(folder, "lod_sheet.png"))


def overview(root, order, title, subtitle, out_name, cap_fn):
    entries = []
    for d in order:
        folder = os.path.join(root, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.exists(mp):
            entries.append((folder, load_meta(folder)))
    if not entries:
        return
    cells = []
    for folder, meta in entries:
        raw = Image.open(os.path.join(folder, "renders", "raw_preview.png")).resize((640, 640), Image.LANCZOS)
        cells.append((raw, "%s  %s" % (meta["name_cn"], meta["name_en"]), cap_fn(meta)))
    sheet(cells, title, subtitle, os.path.join(root, out_name))


def main():
    for d in PLANT_ORDER:
        folder = os.path.join(PLANT_ROOT, d)
        if os.path.exists(os.path.join(folder, "meta.json")):
            finalize_plant(folder)
    for d in ROCK_ORDER:
        folder = os.path.join(ROCK_ROOT, d)
        if os.path.exists(os.path.join(folder, "meta.json")):
            finalize_rock(folder)
    overview(PLANT_ROOT, PLANT_ORDER, "02_花草灌木 · 场景资产库",
             "灌木 / 草丛 / 花丛 · 叶簇卡片 + 透明图集 · 四季材质 · 风动顶点色 · LOD0-2 · 碰撞体与交互挂点",
             "00_总览.png",
             lambda m: "高 %.2f m · LOD0/1/2 = %d / %d / %d 面" % (
                 m["height_m"], m["lods"][0]["tris"], m["lods"][1]["tris"], m["lods"][2]["tris"]))
    overview(ROCK_ROOT, ROCK_ORDER, "03_岩石山体 · 场景资产库",
             "小岩石 / 扁平岩石 / 巨石 · 形态噪波网格 · PBR 贴图 · LOD0-2 · COL_Rock · 采掘 / 休憩 / 躲藏挂点",
             "00_总览.png",
             lambda m: "%.2f×%.2f×%.2f m · LOD0/1/2 = %d / %d / %d 面" % (
                 m["dimensions_m"][0], m["dimensions_m"][1], m["dimensions_m"][2],
                 m["lods"][0]["tris"], m["lods"][1]["tris"], m["lods"][2]["tris"]))


if __name__ == "__main__":
    main()
