#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finalize_public — 给 05_公共建筑 原始渲染加标题/字幕，合成 LOD 对比与 00_总览.png（网格总览）。

用系统 Python + Pillow 运行（不依赖 Blender）：
    python finalize_public.py [--only=pokemon_center,pewter_gym]
"""
import os
import sys
import json
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PUBLIC_ROOT = os.path.join(SCENE_ROOT, "05_公共建筑")

# 复用 04 / 01 的版式风格
from finalize_previews import add_caption, sheet, font, BG, BAR, TITLE, SUB, ACCENT

ROOF_CN = {"hip": "四坡顶", "pyramid": "攒尖顶", "gable": "人字顶", "flat": "平屋顶", "pagoda": "重檐楼阁顶"}


def load_meta(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        return json.load(f)


def finalize_asset(folder):
    meta = load_meta(folder)
    renders = os.path.join(folder, "renders")
    raw = Image.open(os.path.join(renders, "raw_preview.png"))
    title = "%s  %s" % (meta["name_cn"], meta["name_en"])
    rtype = meta["roof"]["type"]
    if rtype == "flat":
        roof_txt = "平屋顶 · 女儿墙 %.2f m" % meta["roof"]["ridge_height_m"]
    else:
        roof_txt = "%s · 脊高 %.2f m" % (ROOF_CN.get(rtype, rtype), meta["roof"]["ridge_height_m"])
    if meta.get("gym"):
        g = meta["gym"]
        subtitle = "%s · 馆主 %s · %s · %s · 檐口 %.2f m · LOD0 %d 面 · 挂点 %d 个" % (
            g["city"], g["leader"], g["type_cn"], g["badge_cn"], meta["eaves_height_m"],
            meta["lods"][0]["tris"], len(meta["attachments"]))
    else:
        subtitle = "占地 %s×%s m · 檐口 %.2f m · %s · LOD0 %d 面 · 挂点 %d 个" % (
            meta["footprint_m"][0], meta["footprint_m"][1], meta["eaves_height_m"],
            roof_txt, meta["lods"][0]["tris"], len(meta["attachments"]))
    add_caption(raw, title, subtitle).save(os.path.join(folder, "preview.png"), optimize=True)
    print("wrote", os.path.relpath(os.path.join(folder, "preview.png"), SCENE_ROOT))

    cells = []
    for l in meta["lods"]:
        im = Image.open(os.path.join(renders, "raw_lod_%d.png" % l["level"]))
        sw = "默认显示" if l["level"] == 0 else "建议 ≈%d m 切换" % l["suggested_switch_m"]
        cells.append((im, "LOD%d · %s tris" % (l["level"], format(l["tris"], ",")), sw))
    sheet(cells, "%s · LOD 对比" % meta["name_cn"],
          "LOD0 完整细节（真开洞立面 / 窗框窗台 / 立体招牌与徽记 / 独立门扇）→ LOD1 简化构件 → LOD2 极简体块",
          os.path.join(folder, "lod_sheet.png"))


def _cell_caption(meta):
    if meta.get("gym"):
        g = meta["gym"]
        return "%s · %s · %s" % (g["type_cn"], g["badge_cn"], g["leader"])
    if meta["roof"]["type"] == "flat":
        return "平屋顶玻璃格天窗 + 设备箱 · LOD0 %s 面" % format(meta["lods"][0]["tris"], ",")
    return "%s · LOD0 %s 面" % (ROOF_CN.get(meta["roof"]["type"], meta["roof"]["type"]), format(meta["lods"][0]["tris"], ","))


def finalize_overview():
    entries = []
    for d in sorted(os.listdir(PUBLIC_ROOT)):
        folder = os.path.join(PUBLIC_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.isdir(folder) and os.path.exists(mp):
            entries.append((folder, load_meta(folder)))
    if not entries:
        return
    cols = 4
    cw = 470
    cap_h = 62
    rows = (len(entries) + cols - 1) // cols
    top_h = 92
    W = cw * cols
    H = top_h + rows * (cw + cap_h)
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.rectangle([0, top_h - 3, W, top_h], fill=ACCENT)
    d.text((int(cw * 0.04), 16), "05_公共建筑 · FRLG 官方建筑复刻", font=font(32, True), fill=TITLE)
    d.text((int(cw * 0.04), 58),
           "上排：宝可梦中心 · 友好商店 · 大木研究所 · 尼比道馆　｜　其余：华蓝 / 枯叶 / 玉虹 / 浅红 / 金黄 / 红莲 / 常磐道馆（FRLG 道馆基底 + 馆徽/属性主题差异化）",
           font=font(17), fill=SUB)
    for i, (folder, meta) in enumerate(entries):
        r_, c_ = divmod(i, cols)
        x = c_ * cw
        y = top_h + r_ * (cw + cap_h)
        raw = Image.open(os.path.join(folder, "renders", "raw_preview.png")).resize((cw, cw), Image.LANCZOS)
        out.paste(raw.convert("RGB"), (x, y))
        d.rectangle([x, y + cw, x + cw, y + cw + 3], fill=ACCENT)
        d.text((x + int(cw * 0.04), y + cw + 8), "%s  %s" % (meta["name_cn"], meta["name_en"]), font=font(20, True), fill=TITLE)
        d.text((x + int(cw * 0.04), y + cw + 36), _cell_caption(meta), font=font(14), fill=SUB)
    path = os.path.join(PUBLIC_ROOT, "00_总览.png")
    out.save(path, optimize=True)
    print("wrote", os.path.relpath(path, SCENE_ROOT), out.size)


def main():
    only = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    for d in sorted(os.listdir(PUBLIC_ROOT)):
        folder = os.path.join(PUBLIC_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.isdir(folder) and os.path.exists(mp):
            if only is None or load_meta(folder)["asset"] in only:
                finalize_asset(folder)
    finalize_overview()


if __name__ == "__main__":
    main()
