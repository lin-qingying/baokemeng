# -*- coding: utf-8 -*-
"""Build 3-panel overlay comparisons (official ref | our render | 50% overlay) with Pillow.
Usage: python make_overlays.py [ref_dir]
ref_dir defaults to %TEMP%/pikachu_ref ; official ortho renders live in ref_dir/official_renders
and the coloured HOME 512 render in ref_dir/bulbagarden_HOME0025.png (all temporary, not assets)."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PK_DIR = os.path.dirname(HERE)
RENDERS = os.path.join(PK_DIR, "renders")
REF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.environ.get("TEMP", os.environ.get("TMP", ".")), "pikachu_ref")
OFF = os.path.join(REF, "official_renders")

PAIRS = [
    ("front", os.path.join(OFF, "official_front.png"), "pikachu_front.png"),
    ("side", os.path.join(OFF, "official_side_right.png"), "pikachu_side.png"),
    ("back", os.path.join(OFF, "official_back.png"), "pikachu_back.png"),
    ("hero", os.path.join(REF, "bulbagarden_HOME0025.png"), "pikachu_hero.png"),
]


def alpha_mask(im, bg=None, tol=28):
    a = np.array(im.convert("RGB")).astype(int)
    if bg is None:
        bg = a[2, 2]
    d = np.abs(a - np.array(bg)).max(axis=2)
    return (d > tol)


def crop_char(im, mask):
    ys, xs = np.where(mask)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)), (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


def prep(path, height=760, canvas=900, bottom=True):
    im = Image.open(path).convert("RGB")
    bg0 = im.getpixel((2, 2))
    mask = alpha_mask(im, bg0)
    c, box = crop_char(im, mask)
    scale = height / c.height
    w = int(round(c.width * scale))
    c = c.resize((w, height), Image.LANCZOS)
    cm = alpha_mask(c, bg0)
    out = Image.new("RGB", (canvas, canvas), (247, 247, 247))
    x = (canvas - w) // 2
    y = (canvas - height) // 2 if not bottom else canvas - 60 - height
    out.paste(c, (x, y))
    mfull = np.zeros((canvas, canvas), bool)
    mfull[y:y + height, x:x + w] = cm
    return out, mfull


def overlay(a, am, b, bm):
    A = np.array(a).astype(float)
    B = np.array(b).astype(float)
    out = A * 0.5 + B * 0.5
    # outline: official in red, ours in blue
    from PIL import ImageFilter
    ea = np.array(a.convert("L").filter(ImageFilter.FIND_EDGES)) > 24
    eb = np.array(b.convert("L").filter(ImageFilter.FIND_EDGES)) > 24
    out[ea & am] = [230, 40, 40]
    out[eb & bm] = [30, 90, 230]
    out[ea & eb & am & bm] = [40, 40, 40]
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def iou(a, b):
    inter = (a & b).sum()
    uni = (a | b).sum()
    return inter / max(1, uni)


for name, ref_path, our_file in PAIRS:
    if not os.path.exists(ref_path):
        print("missing reference:", ref_path)
        continue
    ref_img, ref_m = prep(ref_path, height=760 if name != "hero" else 700)
    our_path = os.path.join(RENDERS, our_file)
    our_img, our_m = prep(our_path, height=760 if name != "hero" else 700)
    ov = overlay(ref_img, ref_m, our_img, our_m)
    panel = Image.new("RGB", (900 * 3, 900 + 44), (255, 255, 255))
    panel.paste(ref_img, (0, 44))
    panel.paste(our_img, (900, 44))
    panel.paste(ov, (1800, 44))
    d = ImageDraw.Draw(panel)
    d.text((16, 14), f"official reference ({name})", fill=(0, 0, 0))
    d.text((916, 14), "our model (pikachu)", fill=(0, 0, 0))
    d.text((1816, 14), f"overlay  red=official  blue=ours  IoU={iou(ref_m, our_m):.3f}", fill=(0, 0, 0))
    out = os.path.join(RENDERS, f"overlay_{name}.png")
    panel.save(out)
    print("wrote", out, "IoU", round(iou(ref_m, our_m), 3))
