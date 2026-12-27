# -*- coding: utf-8 -*-
def patch(path, pairs):
    s = open(path, encoding="utf-8").read()
    for old, new in pairs:
        if old not in s:
            print("  [SKIP not found in %s] %r" % (path, old[:60]))
            continue
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8", newline="\n").write(s)
    print("patched", path)

R = "blender/场景素材/"
# ---- 05_资产清单 08 section: dims + skin ----
s = open(R + "00_通用规范/05_资产清单与验收.md", encoding="utf-8").read()
repl = {
 "| `01_街灯_lamp` | 街灯 Street Lamp | `lamp` | 0.72×0.48×2.66 |": "| `01_街灯_lamp` | 街灯 Street Lamp | `lamp` | 0.75×0.36×2.72 |",
 "| `02_路牌_signpost` | 路牌 Signpost | `signpost` | 1.30×0.27×2.08 |": "| `02_路牌_signpost` | 路牌 Signpost | `signpost` | 1.29×0.36×2.08 |",
 "| `03_木围栏_fence` | 木围栏 Wooden Fence | `fence` | 2.06×0.20×1.00 |": "| `03_木围栏_fence` | 木围栏 Wooden Fence | `fence` | 2.06×0.22×1.00 |",
 "| `04_木箱_crate` | 木箱 Wooden Crate | `crate` | 0.86×0.86×0.86 |": "| `04_木箱_crate` | 木箱 Wooden Crate | `crate` | 0.86×0.87×0.88 |",
 "| `05_花坛_flower_bed` | 花坛 Flower Bed | `flower_bed` | 1.92×1.22×0.66 |": "| `05_花坛_flower_bed` | 花坛 Flower Bed | `flower_bed` | 1.84×1.24×0.70 |",
 "| `06_长椅_bench` | 木长椅 Park Bench | `bench` | 1.80×0.62×1.00 |": "| `06_长椅_bench` | 木长椅 Park Bench | `bench` | 1.72×0.55×1.00 |",
}
for k, v in repl.items():
    assert k in s, k
    s = s.replace(k, v, 1)
s = s.replace("碰撞盒尺寸与运行时 `LANDMARK_TYPE_INFO` 一致。待建：垃圾桶、邮筒及 `well / market_stall / barrel / hay_bale / boat`。",
 "碰撞盒尺寸与运行时 `LANDMARK_TYPE_INFO` 一致。**皮肤：`bright_natural_stylized_v1`（V1.0 明亮自然风格化 3D，2026-12-27 完成；贴图来自 05 共享的风格化 wood / wood_dark / stone / stone_dark，棚拍同 05 明亮自然 look）。** 待建：垃圾桶、邮筒及 `well / market_stall / barrel / hay_bale / boat`。")
open(R + "00_通用规范/05_资产清单与验收.md", "w", encoding="utf-8", newline="\n").write(s)
print("patched 05_资产清单")

patch(R + "README.md", [
("见该目录 `README.md` 与 `00_总览.png` | ✅ 首批完成，`verify_street.py` 校验通过；余下设施待建 |",
 "见该目录 `README.md` 与 `00_总览.png` | ✅ 首批完成（皮肤 `bright_natural_stylized_v1`），`verify_street.py` 校验通过；余下设施待建 |"),
("  08_街道设施/                  ✅ 首批 6 套（街灯 / 路牌 / 木围栏 / 木箱 / 花坛 / 长椅），见该目录 README 与 00_总览.png",
 "  08_街道设施/                  ✅ 首批 6 套（街灯 / 路牌 / 木围栏 / 木箱 / 花坛 / 长椅），V1.0 风格化皮肤，见该目录 README 与 00_总览.png"),
])

patch("blender/README.md", [
("首批完成，`verify_street.py` 校验通过（6 套 / 18 个 GLB），已同步到 `game/assets/library/` 并在真新镇 / 1 号道路替换旧 props；余下设施待建 |",
 "首批完成（皮肤 `bright_natural_stylized_v1`，V1.0 明亮自然风格化），`verify_street.py` 校验通过（6 套 / 18 个 GLB），已同步到 `game/assets/library/` 并在真新镇 / 1 号道路替换旧 props；余下设施待建 |"),
])

patch("docs/项目要求与美术基线.md", [
("- 08_街道设施首批资产（2026-12-27）：",
 "- 08_街道设施首批资产（2026-12-27）：皮肤已按 V1.0 明亮自然风格化重做（`skin = bright_natural_stylized_v1`：使用 05 风格化 wood/wood_dark/stone/stone_dark 贴图 + 更新后的明亮 PBR 配色 + 同款明亮自然棚拍 look）；"),
("1. 其余分类皮肤按 V1.0 明亮自然风格化重做：08_街道设施（`pending_v1_restyle`）、04_住宅建筑、01_树木（旧写实贴图）、02/03（WIP）；05 已完成。",
 "1. 其余分类皮肤按 V1.0 明亮自然风格化重做：04_住宅建筑、01_树木（旧写实贴图）、02/03（WIP）；05、08 已完成。"),
])

patch("docs/资产目录与地图接入约定.md", [
("- 同步后运行时按 `skin` + `skin_status` 确认皮肤：05_公共建筑已为 `skin_status = bright_natural_stylized_v1`（V1.0 明亮自然风格化皮肤，2026-12-27 完成；`oak_lab` 已重新同步导入）；08_街道设施、04、01 为 `pending/legacy`，待后续按 V1.0 重做。",
 "- 同步后运行时按 `skin` + `skin_status` 确认皮肤：05_公共建筑、08_街道设施已为 `skin_status = bright_natural_stylized_v1`（V1.0 明亮自然风格化皮肤，2026-12-27 完成并重新同步导入）；04、01 为 `legacy`、02/03 为 `wip`，待后续按 V1.0 重做。"),
("| `skin` / `skin_status` | 默认皮肤 `bright_natural_stylized_v1`；状态：`bright_natural_stylized_v1`（05 已完成）、`pending_v1_restyle`（08 首批，待重做）、`legacy_pbr_pending_v1_restyle`（01/04）、`wip_pending_v1_restyle`（02/03）、`not_started` |",
 "| `skin` / `skin_status` | 默认皮肤 `bright_natural_stylized_v1`；状态：`bright_natural_stylized_v1`（05、08 已完成）、`legacy_pbr_pending_v1_restyle`（01/04）、`wip_pending_v1_restyle`（02/03）、`not_started` |"),
])

p = "C:/Users/lin17/.claude/projects/D--code------/memory/scene-assets-style-direction.md"
s = open(p, encoding="utf-8").read()
old = "**其余分类（08、04、01、02/03）皮肤仍为旧写实/待重做**；08 首批 6 套已接入运行时。"
new = "**08_街道设施首批 6 套皮肤也已按 V1.0 重做（2026-12-27，同款风格化贴图 + 明亮棚拍，skin_status 已更新并同步）；其余分类（04、01、02/03）皮肤仍为旧写实/待重做。**"
assert old in s
s = s.replace(old, new, 1)
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched memory")
