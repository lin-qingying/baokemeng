#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finalize_previews — 给场景资产原始渲染加标题/字幕，合成四季对比、LOD 对比与总览图。

用系统 Python + Pillow 运行（不依赖 Blender）：
    python finalize_previews.py [--only=trees|buildings]
"""
import os
import sys
import json
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
TREE_ROOT = os.path.join(SCENE_ROOT, "01_树木")
BUILD_ROOT = os.path.join(SCENE_ROOT, "04_住宅建筑")

BG = (18, 24, 22)
BAR = (16, 21, 20)
TITLE = (245, 243, 236)
SUB = (176, 190, 178)
ACCENT = (132, 196, 138)


def font(size, bold=False):
    cands = []
    if bold:
        cands += [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
    else:
        cands += [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arial.ttf"]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def add_caption(img, title, subtitle, accent=None):
    """在图片底部追加标题栏。"""
    w = img.width
    bar_h = max(74, int(w * 0.105))
    out = Image.new("RGB", (w, img.height + bar_h), BAR)
    out.paste(img.convert("RGB"), (0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle([0, img.height, w, img.height + 4], fill=accent or ACCENT)
    t_size = max(24, int(bar_h * 0.36))
    s_size = max(15, int(bar_h * 0.22))
    d.text((int(w * 0.035), img.height + int(bar_h * 0.12)), title, font=font(t_size, True), fill=TITLE)
    d.text((int(w * 0.035), img.height + int(bar_h * 0.58)), subtitle, font=font(s_size), fill=SUB)
    return out


def sheet(cells, title, subtitle, out_path, accent=None):
    """把若干 (图, 标题, 副标题) 横向拼成带标题栏的对比图。"""
    cw, ch = cells[0][0].size
    n = len(cells)
    cap_h = 58
    top_h = 78
    W = cw * n
    H = top_h + ch + cap_h
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.rectangle([0, top_h - 3, W, top_h], fill=accent or ACCENT)
    d.text((int(cw * 0.03), 16), title, font=font(32, True), fill=TITLE)
    if subtitle:
        tw = d.textlength(title, font=font(32, True))
        d.text((int(cw * 0.03) + int(tw) + 22, 26), subtitle, font=font(19), fill=SUB)
    for i, (im, t, s) in enumerate(cells):
        x = i * cw
        out.paste(im.convert("RGB").resize((cw, ch), Image.LANCZOS), (x, top_h))
        d.text((x + int(cw * 0.05), top_h + ch + 8), t, font=font(22, True), fill=TITLE)
        d.text((x + int(cw * 0.05), top_h + ch + 34), s, font=font(15), fill=SUB)
    out.save(out_path, optimize=True)
    print("wrote", os.path.relpath(out_path, SCENE_ROOT), out.size)


def load_meta(folder):
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        return json.load(f)


def finalize_tree(folder):
    meta = load_meta(folder)
    renders = os.path.join(folder, "renders")
    slug = meta["asset"]
    name_cn = meta["name_cn"]
    name_en = meta["name_en"]
    # 1) 主预览
    raw = Image.open(os.path.join(renders, "raw_preview.png"))
    tris0 = meta["lods"][0]["tris"]
    subtitle = "树高 %.2f m · 树冠半径 %.2f m · LOD0 %d 面 · 碰撞体 COL_Trunk r=%.2f m · 挂点 %d 个" % (
        meta["height_m"], meta["canopy_radius_m"], tris0, meta["collision"]["radius_m"], len(meta["attachments"]))
    add_caption(raw, "%s  %s" % (name_cn, name_en), subtitle).save(os.path.join(folder, "preview.png"), optimize=True)
    print("wrote", os.path.relpath(os.path.join(folder, "preview.png"), SCENE_ROOT))
    # 2) 四季对比
    cells = []
    for s in ("spring", "summer", "autumn", "winter"):
        sm = meta["seasons"][s]
        im = Image.open(os.path.join(renders, "raw_season_%s.png" % s))
        cells.append((im, sm["label_cn"], "atlas %s · 默认" % sm["atlas"].split("/")[-1] if s == meta["base_season"] else "atlas %s" % sm["atlas"].split("/")[-1]))
    sheet(cells, "%s · 四季材质" % name_cn, "同一网格/同一相机，仅替换叶片材质（色相/饱和度/明度/混色）", os.path.join(folder, "seasons.png"))
    # 3) LOD 对比
    cells = []
    for l in meta["lods"]:
        im = Image.open(os.path.join(renders, "raw_lod_%d.png" % l["level"]))
        sw = "默认显示" if l["level"] == 0 else "建议 ≈%d m 切换" % l["suggested_switch_m"]
        cells.append((im, "LOD%d · %s tris" % (l["level"], format(l["tris"], ",")), sw))
    sheet(cells, "%s · LOD 对比" % name_cn, "LOD0 完整枝叶 → LOD1 简化枝干+大卡片 → LOD2 远景剪影", os.path.join(folder, "lod_sheet.png"))


def finalize_trees_overview():
    entries = []
    for d in sorted(os.listdir(TREE_ROOT)):
        folder = os.path.join(TREE_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.isdir(folder) and os.path.exists(mp):
            entries.append((folder, load_meta(folder)))
    if not entries:
        return
    cw = 640
    cells = []
    for folder, meta in entries:
        raw = Image.open(os.path.join(folder, "renders", "raw_preview.png")).resize((cw, cw), Image.LANCZOS)
        cells.append((raw, "%s  %s" % (meta["name_cn"], meta["name_en"]),
                      "高 %.2f m · LOD0/1/2 = %d / %d / %d 面" % (
                          meta["height_m"], meta["lods"][0]["tris"], meta["lods"][1]["tris"], meta["lods"][2]["tris"])))
    out_path = os.path.join(TREE_ROOT, "00_总览.png")
    sheet(cells, "01_树木 · 场景资产库", "分层建模（树干 / 枝干 / 叶簇卡片）· LOD0-2 · 碰撞体 · 交互挂点 · 四季材质 · 风动顶点色", out_path)


def finalize_house(folder):
    meta = load_meta(folder)
    renders = os.path.join(folder, "renders")
    raw = Image.open(os.path.join(renders, "raw_preview.png"))
    subtitle = "占地 %s×%s m · %d 层 · 檐口高 %.2f m · %d 个模块实例 · LOD0 %d 面 · 挂点 %d 个" % (
        meta["footprint_m"][0], meta["footprint_m"][1], meta["floors"], meta["eaves_height_m"],
        meta["module_count"], meta["lods"][0]["tris"], len(meta["attachments"]))
    add_caption(raw, "%s  %s" % (meta["name_cn"], meta["name_en"]), subtitle).save(os.path.join(folder, "preview.png"), optimize=True)
    print("wrote", os.path.relpath(os.path.join(folder, "preview.png"), SCENE_ROOT))
    cells = []
    for l in meta["lods"]:
        im = Image.open(os.path.join(renders, "raw_lod_%d.png" % l["level"]))
        sw = "默认显示" if l["level"] == 0 else "建议 ≈%d m 切换" % l["suggested_switch_m"]
        cells.append((im, "LOD%d · %s tris" % (l["level"], format(l["tris"], ",")), sw))
    sheet(cells, "%s · LOD 对比" % meta["name_cn"], "LOD0 完整细节 → LOD1 简化构件 → LOD2 极简体块", os.path.join(folder, "lod_sheet.png"))


def finalize_buildings_overview():
    mod_dir = os.path.join(BUILD_ROOT, "_模块")
    gal_raw = os.path.join(mod_dir, "renders", "raw_gallery.png")
    if os.path.exists(gal_raw):
        g = Image.open(gal_raw)
        with open(os.path.join(mod_dir, "modules_meta.json"), encoding="utf-8") as f:
            mmeta = json.load(f)
        mods = mmeta["modules"]
        subtitle = "%d 个标准模块 · 墙板 2m 网格 / 墙高 3.0m / 墙厚 0.24m / 地基顶面 z=0.45m · 全部含 GLB / 挂点 / meta" % len(mods)
        add_caption(g, "04_住宅建筑 · 标准模块库", subtitle).save(os.path.join(mod_dir, "00_模块总览.png"), optimize=True)
        print("wrote", os.path.relpath(os.path.join(mod_dir, "00_模块总览.png"), SCENE_ROOT))
    entries = []
    for d in sorted(os.listdir(BUILD_ROOT)):
        folder = os.path.join(BUILD_ROOT, d)
        mp = os.path.join(folder, "meta.json")
        if os.path.isdir(folder) and os.path.exists(mp):
            entries.append((folder, load_meta(folder)))
    if not entries:
        return
    cw = 640
    cells = []
    for folder, meta in entries:
        raw = Image.open(os.path.join(folder, "renders", "raw_preview.png")).resize((cw, cw), Image.LANCZOS)
        cells.append((raw, "%s  %s" % (meta["name_cn"], meta["name_en"]),
                      "占地 %s×%s m · %d 层 · %d 个模块 · LOD0/1/2 = %d / %d / %d 面" % (
                          meta["footprint_m"][0], meta["footprint_m"][1], meta["floors"], meta["module_count"],
                          meta["lods"][0]["tris"], meta["lods"][1]["tris"], meta["lods"][2]["tris"])))
    sheet(cells, "04_住宅建筑 · 组合住宅", "由标准模块拼装（地基 / 墙板 / 角柱 / 屋顶 / 门窗 / 烟囱 / 阳台 / 招牌 / 花箱 / 台阶）", os.path.join(BUILD_ROOT, "00_总览.png"))


def main():
    argv = sys.argv[1:]
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = a.split("=", 1)[1]
    if only in (None, "trees"):
        for d in sorted(os.listdir(TREE_ROOT)):
            folder = os.path.join(TREE_ROOT, d)
            if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
                finalize_tree(folder)
        finalize_trees_overview()
    if only in (None, "buildings"):
        for d in sorted(os.listdir(BUILD_ROOT)):
            folder = os.path.join(BUILD_ROOT, d)
            if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "meta.json")):
                finalize_house(folder)
        finalize_buildings_overview()


if __name__ == "__main__":
    main()
