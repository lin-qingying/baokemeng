#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finalize_street — 08_街道设施 预览合成：每套 preview.png / lod_sheet.png + 类别 00_总览.png（3×2 网格）。

用系统 Python + Pillow 运行（不依赖 Blender）：
    python finalize_street.py [--only=lamp,crate]
"""
import os
import sys
import json
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STREET_ROOT = os.path.join(SCENE_ROOT, "08_街道设施")

from finalize_previews import add_caption, sheet, font, BG, BAR, TITLE, SUB, ACCENT

ORDER = ["01_街灯_lamp", "02_路牌_signpost", "03_木围栏_fence", "04_木箱_crate", "05_花坛_flower_bed", "06_长椅_bench"]
STATE_TXT = {
    "lamp": "交互：Lantern 亮/灭",
    "signpost": "交互：Board 已读/未读",
    "crate": "交互：LidPivot 开盖",
}


def load_meta(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        return json.load(f)


def finalize_asset(folder):
    meta = load_meta(folder)
    renders = os.path.join(folder, "renders")
    raw = Image.open(os.path.join(renders, "raw_preview.png"))
    title = "%s  %s" % (meta["name_cn"], meta["name_en"])
    subtitle = "尺寸 %.2f×%.2f×%.2f m · 碰撞盒 %s %.2f×%.2f×%.2f · LOD0 %d 面 · 挂点 %d 个 · landmark_type=%s" % (
        meta["dimensions_m"][0], meta["dimensions_m"][1], meta["dimensions_m"][2],
        meta["collision"]["node"], meta["collision"]["size_m"][0], meta["collision"]["size_m"][1], meta["collision"]["size_m"][2],
        meta["lods"][0]["tris"], len(meta["attachments"]), meta["landmark_type"])
    add_caption(raw, title, subtitle).save(os.path.join(folder, "preview.png"), optimize=True)
    print("wrote", os.path.relpath(os.path.join(folder, "preview.png"), SCENE_ROOT))
    cells = []
    for l in meta["lods"]:
        im = Image.open(os.path.join(renders, "raw_lod_%d.png" % l["level"]))
        sw = "默认显示" if l["level"] == 0 else "建议 ≈%d m 切换" % l["suggested_switch_m"]
        cells.append((im, "LOD%d · %s tris" % (l["level"], format(l["tris"], ",")), sw))
    sheet(cells, "%s · LOD 对比" % meta["name_cn"], "LOD0 完整细节 → LOD1 简化构件 → LOD2 极简体块",
          os.path.join(folder, "lod_sheet.png"))


def finalize_overview():
    entries = []
    for d in ORDER:
        folder = os.path.join(STREET_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.exists(mp):
            entries.append((folder, load_meta(folder)))
    if not entries:
        return
    cols = 3
    cw = 560
    cap_h = 64
    rows = (len(entries) + cols - 1) // cols
    top_h = 86
    W = cw * cols
    H = top_h + rows * (cw + cap_h)
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.rectangle([0, top_h - 3, W, top_h], fill=ACCENT)
    d.text((int(cw * 0.04), 16), "08_街道设施 · 标准化街道资产", font=font(30, True), fill=TITLE)
    d.text((int(cw * 0.04), 54), "路牌 / 街灯 / 木围栏 / 木箱 / 花坛 / 长椅 · 与运行时 landmarks 契约对齐（资产 slug = landmarks type）",
           font=font(17), fill=SUB)
    for i, (folder, meta) in enumerate(entries):
        r_, c_ = divmod(i, cols)
        x = c_ * cw
        y = top_h + r_ * (cw + cap_h)
        raw = Image.open(os.path.join(folder, "renders", "raw_preview.png")).resize((cw, cw), Image.LANCZOS)
        out.paste(raw.convert("RGB"), (x, y))
        d.rectangle([x, y + cw, x + cw, y + cw + 3], fill=ACCENT)
        d.text((x + int(cw * 0.04), y + cw + 8), "%s  %s" % (meta["name_cn"], meta["name_en"]), font=font(20, True), fill=TITLE)
        cap = "%.2f×%.2f×%.2f m · LOD0 %s 面 · %s" % (
            meta["dimensions_m"][0], meta["dimensions_m"][1], meta["dimensions_m"][2],
            format(meta["lods"][0]["tris"], ","), STATE_TXT.get(meta["landmark_type"], "静态"))
        d.text((x + int(cw * 0.04), y + cw + 36), cap, font=font(14), fill=SUB)
    path = os.path.join(STREET_ROOT, "00_总览.png")
    out.save(path, optimize=True)
    print("wrote", os.path.relpath(path, SCENE_ROOT), out.size)


def main():
    only = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    for d in ORDER:
        folder = os.path.join(STREET_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.exists(mp):
            if only is None or load_meta(folder)["asset"] in only:
                finalize_asset(folder)
    finalize_overview()


if __name__ == "__main__":
    main()
