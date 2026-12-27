#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_textures_rocks — 生成 03_岩石山体 共享贴图（V1.0 明亮自然风格化 3D 皮肤，512² 可平铺）。

输出（03_岩石山体/_共享/textures/）：rock_albedo / rock_normal / rock_rough.png
风格：明亮干净的冷暖灰岩面、柔和手绘感色块、少量浅色裂纹、淡苔藓点缀（不要深灰脏旧噪点）。
"""
import os
import sys

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_textures as gt

OUT_DIR = os.path.join(gt.SCENE_ROOT, "03_岩石山体", "_共享", "textures")


def gen_rock_textures():
    gt.ensure_dir(OUT_DIR)
    size = 512
    rng = np.random.default_rng(606)
    # 大块柔和岩面明暗 + 中等笔触
    broad = gt.fbm(size, 1, 3, rng, fx=4, fy=4)
    med = gt.fbm(size, 1, 3, rng, fx=10, fy=10)
    fine = gt.fbm(size, 1, 2, rng, fx=36, fy=36)
    # 柔和裂纹（稀疏、不脏黑）
    cn = gt.fbm(size, 1, 3, rng, fx=5, fy=5)
    cracks = np.clip(1.0 - np.abs(2.0 * cn - 1.0) * 14.0, 0.0, 1.0) ** 1.6
    h = 0.52 * broad + 0.30 * med + 0.10 * fine - 0.16 * cracks
    h = gt.normalize01(h)
    cool = np.array([0.46, 0.50, 0.57])
    light = np.array([0.76, 0.75, 0.74])
    alb = cool[None, None, :] + (light - cool)[None, None, :] * (h[..., None] ** 1.05)
    # 暖色斑块（手绘感冷暖交替）
    warm = np.clip((gt.fbm(size, 1, 2, rng, fx=3, fy=3) - 0.52) * 2.6, 0.0, 1.0) * 0.16
    alb = alb * (1.0 - warm[..., None]) + np.array([0.84, 0.78, 0.68])[None, None, :] * warm[..., None]
    # 浅苔藓点缀（明亮草绿，仅少量斑块）
    moss = np.clip((gt.fbm(size, 1, 2, rng, fx=4, fy=4) - 0.66) * 3.2, 0.0, 1.0) * 0.55
    alb = alb * (1.0 - moss[..., None]) + np.array([0.40, 0.60, 0.30])[None, None, :] * moss[..., None]
    # 裂纹柔和压暗
    alb = alb * (1.0 - 0.18 * cracks[..., None])
    rough = np.clip(0.80 - 0.08 * h + 0.06 * fine, 0.0, 1.0)
    gt.save_pbr_set(OUT_DIR, "rock", h, alb, rough, normal_strength=3.6)


if __name__ == "__main__":
    print("[rock textures · V1.0 stylized]")
    gen_rock_textures()
