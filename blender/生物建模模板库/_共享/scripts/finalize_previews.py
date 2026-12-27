#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Overlay captions on raw renders and compose overview sheets.

Run with any Python that has Pillow:
    python finalize_previews.py [--only=01,02] [--no-overview]
"""
import os
import json
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
LIB_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

FONT_CN_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN_B = "C:/Windows/Fonts/segoeuib.ttf"
FONT_EN = "C:/Windows/Fonts/segoeui.ttf"
GOLD = (232, 191, 112)
PALE = (226, 233, 246)
WHITE = (246, 248, 252)
DIM = (168, 184, 210)


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _text(draw, xy, text, font, fill, shadow=True):
    x, y = xy
    if shadow:
        for dx, dy in ((0, 2), (2, 0), (0, -1)):
            draw.text((x + dx, y + dy), text, font=font, fill=(2, 6, 16, 190))
    draw.text((x, y), text, font=font, fill=fill)


def _caption(img, cn, en, line2, sub, accent=GOLD, title_size=None):
    W, H = img.size
    s = W / 1024.0
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    x = int(54 * s)
    y = int(46 * s)
    f_cn = _font(FONT_CN_B, title_size or int(46 * s))
    f_en = _font(FONT_EN_B, int(16 * s))
    f_sub = _font(FONT_CN, int(17 * s))
    _text(d, (x, y), cn, f_cn, WHITE)
    y2 = y + int((title_size or int(46 * s)) * 1.36)
    _text(d, (x + 2, y2), line2, f_en, accent)
    ly = y2 + int(27 * s)
    d.rectangle([x + 2, ly, x + int(2 + 168 * s), ly + max(2, int(2 * s))], fill=accent + (235,))
    ty = ly + int(15 * s)
    _text(d, (x + 2, ty), f"{sub}  ·  生物建模模板库", f_sub, PALE)
    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return out


def finalize_one(folder):
    meta_path = os.path.join(folder, "meta.json")
    if not os.path.isfile(meta_path):
        return None
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    raw_p = os.path.join(folder, meta.get("raw_preview", "renders/raw_preview.png"))
    raw_r = os.path.join(folder, meta.get("raw_rig", "renders/raw_rig.png"))
    if os.path.isfile(raw_p):
        im = Image.open(raw_p).convert("RGB")
        sub = f"{meta.get('creature_cn','')} · {meta.get('creature_en','')}"
        out = _caption(im, meta["cn"], meta["en"], f"{meta['number']} / {meta['en']}", sub)
        out.save(os.path.join(folder, "preview.png"), optimize=True)
    if os.path.isfile(raw_r):
        im = Image.open(raw_r).convert("RGB")
        sub = f"{meta.get('creature_cn','')} · {meta.get('creature_en','')}"
        out = _caption(im, "IK / FK 姿态测试", meta["en"], f"{meta['number']} / RIG TEST · {meta['en']}", sub)
        out.save(os.path.join(folder, "rig_pose.png"), optimize=True)
    return meta


def make_overview(folders, metas, name="00_总览.png", image_key="preview.png", cols=4, tile=560, gap=18, margin=28):
    paths = []
    for f, m in zip(folders, metas):
        p = os.path.join(f, image_key)
        if os.path.isfile(p):
            paths.append((p, m))
    if not paths:
        return
    rows = (len(paths) + cols - 1) // cols
    W = margin * 2 + cols * tile + (cols - 1) * gap
    H = margin * 2 + rows * tile + (rows - 1) * gap
    sheet = Image.new("RGB", (W, H), (7, 12, 26))
    for i, (p, m) in enumerate(paths):
        im = Image.open(p).convert("RGB").resize((tile, tile), Image.LANCZOS)
        x = margin + (i % cols) * (tile + gap)
        y = margin + (i // cols) * (tile + gap)
        sheet.paste(im, (x, y))
    sheet.save(os.path.join(LIB_ROOT, name), optimize=True)
    print("overview:", name, sheet.size)


def main():
    argv = sys.argv[1:]
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = set(x.strip() for x in a.split("=", 1)[1].split(",") if x.strip())
    folders, metas = [], []
    for name in sorted(os.listdir(LIB_ROOT)):
        folder = os.path.join(LIB_ROOT, name)
        if not os.path.isdir(folder) or not os.path.isfile(os.path.join(folder, "meta.json")):
            continue
        if only is not None and not any(name.startswith(o) or name.endswith(o) for o in only):
            continue
        m = finalize_one(folder)
        if m:
            folders.append(folder)
            metas.append(m)
            print("finalized", name)
    if "--no-overview" not in argv and len(folders) >= 2:
        make_overview(folders, metas, "00_总览.png", "preview.png")
        make_overview(folders, metas, "00_姿态测试总览.png", "rig_pose.png")


if __name__ == "__main__":
    main()
