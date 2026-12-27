#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_public_buildings — 构建 05_公共建筑（FRLG 官方建筑复刻）。

依据 FireRed/LeafGreen 关都官方城镇地图外观复刻：
  01_宝可梦中心_pokemon_center     红橙方格瓦四坡大屋顶 + 浅蓝白板材墙 + 门口精灵球徽记 + 蓝玻璃自动移门 + “P.C” 红字
  02_友好商店_poke_mart            蓝色方格瓦四坡顶 + 精灵球圆牌 + 蓝玻璃移门 + “SHOP” 红字
  03_大木研究所_oak_lab            平屋顶玻璃格天窗 + 暗红屋顶设备箱 + 淡黄砖墙 + 4 圆舷窗 + 棕框蓝窗 + 绿门
  04_尼比道馆_pewter_gym … 11_常磐道馆_viridian_gym
                                    FRLG 官方道馆基底（金色横纹四坡顶 + 浅蓝白板材墙 + 凸出门廊 + 金色门头 + 馆徽 + GYM 牌 +
                                    蓝色玻璃双开门 + 白色立牌），8 馆按馆徽与属性主题差异化

运行（Blender 5.3 后台）：
    blender -b --factory-startup --python build_public_buildings.py -- --only=pokemon_center
    blender -b --factory-startup --python build_public_buildings.py -- --only=pewter_gym,cerulean_gym
    blender -b --factory-startup --python build_public_buildings.py -- --all [--draft] [--no-render] [--no-glb]
"""
import os
import sys
import json
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy
from sa_geo import MeshBuilder
import sa_core as core
from pb_arch import (I, MAT_ORDER, TEXTURE_KEYS, TEX_NAMES, PBR_SPECS, PUBLIC_ROOT, TEX_DIR,
                     make_public_materials, make_collision_material)
from pb_official import (build_pokemon_center, build_poke_mart, build_oak_lab, build_gym)

BUILD_SCRIPT = "blender/场景素材/_共享/scripts/build_public_buildings.py"
ROOF_CN = {"hip": "四坡顶", "pyramid": "攒尖顶", "gable": "人字顶", "flat": "平屋顶", "pagoda": "重檐楼阁顶"}
# V1.0 明亮自然风格化 3D 棚拍 look（仅表现层；几何不变）
STYLIZED_LOOK = {
    "sky_top": (0.24, 0.52, 0.90),
    "sky_horizon": (0.80, 0.90, 0.97),
    "ground_cols": ((0.30, 0.47, 0.22), (0.42, 0.59, 0.28)),
    "sun_energy": 3.3,
    "sun_color": (1.0, 0.96, 0.89),
    "sun_angle_deg": 4.0,
    "fill_color": (0.78, 0.88, 1.0),
    "fill_energy_scale": 0.95,
    "exposure_add": -0.08,
}
ENT_CN = {"double_hinged": "双开木门", "single_hinged": "单开木门", "sliding_glass": "自动玻璃移门"}

GYM_BASE_FEATURES = [
    "FRLG 官方道馆基底：金黄色横纹四坡大屋顶（檐口 5.05 m，脊高 6.30 m，出挑 0.85 m）+ 浅蓝白横向板材墙 + 白色勒脚/角板/檐口线脚",
    "凸出入口门廊：金色门头板 + 奶白边框 + 两侧金色饰带 + 白色门框 + 红色斜纹装饰 + 蓝色玻璃双开门（独立节点，带视窗与黄铜拉手）",
    "门头正中大号圆形馆徽：{badge_cn}；左侧白底红字 “GYM” 牌；左前方白色立牌（红精灵球 + GYM 字）",
    "正面 6 扇 + 侧面各 2 扇 + 背面 3 扇白框蓝玻璃窗（带微光），窗下一排小高窗；灰色铺装前广场 + 两级石台阶",
]


def _gym_spec(key, folder, name_cn, name_en, city, leader, type_cn, badge, badge_cn, theme_line, **kw):
    theme = {"key": key, "city": city, "leader": leader, "type_cn": type_cn, "badge": badge, "badge_cn": badge_cn,
             "plinth_mat": kw.get("plinth_mat", "trim_white"), "portal_mat": kw.get("portal_mat", "siding_white"),
             "corner_mat": kw.get("corner_mat", "trim_white"), "corner_cap": kw.get("corner_cap", "trim_white"),
             "planters": kw.get("planters", False),
             "features": [f.replace("{badge_cn}", badge_cn) for f in GYM_BASE_FEATURES] + [theme_line]}
    return {"folder": folder, "slug": key, "name_cn": name_cn, "name_en": name_en, "builder": build_gym, "gym": theme, "az": -33.0,
            "blurb": theme_line}


SPECS = {
    "pokemon_center": {
        "folder": "01_宝可梦中心_pokemon_center", "slug": "pokemon_center",
        "name_cn": "宝可梦中心", "name_en": "Pokémon Center", "builder": build_pokemon_center, "az": -28.0,
        "blurb": "FRLG 官方宝可梦中心：红橙方格瓦四坡大屋顶 + 浅蓝白板材墙 + 门口大号红白精灵球徽记 + 蓝色玻璃自动感应移门 + “P.C” 红字；门前灰色铺装广场与花坛。",
    },
    "poke_mart": {
        "folder": "02_友好商店_poke_mart", "slug": "poke_mart",
        "name_cn": "友好商店", "name_en": "Poké Mart", "builder": build_poke_mart, "az": -28.0,
        "blurb": "FRLG 官方友好商店：蓝色方格瓦四坡顶 + 浅蓝白板材墙 + 门楣精灵球圆牌 + “SHOP” 红字 + 蓝色玻璃自动移门。",
    },
    "oak_lab": {
        "folder": "03_大木研究所_oak_lab", "slug": "oak_lab",
        "name_cn": "大木研究所", "name_en": "Oak's Lab (Pallet Town)", "builder": build_oak_lab, "az": -30.0,
        "blurb": "FRLG 官方大木研究所：淡柠檬黄砖墙 + 平屋顶蓝灰玻璃格天窗 + 暗红屋顶设备箱 + 檐下 4 个圆舷窗 + 红棕框蓝窗 + 绿色木门。",
    },
    "pewter_gym": _gym_spec("pewter", "04_尼比道馆_pewter_gym", "尼比道馆", "Pewter Gym", "尼比市", "小刚", "岩石", "boulder", "灰色徽章",
                            "岩石主题：浅石灰岩门廊 + 深石角柱与勒脚，门廊两侧摆放花岗岩巨石（尼比道馆 · 小刚 · 岩石 · 灰色徽章）",
                            plinth_mat="stone", portal_mat="stone", corner_mat="stone_dark", corner_cap="stone"),
    "cerulean_gym": _gym_spec("cerulean", "05_华蓝道馆_cerulean_gym", "华蓝道馆", "Cerulean Gym", "华蓝市", "小霞", "水", "cascade", "蓝色徽章",
                              "水主题：门廊两侧两座圆形水池喷泉（蓝色水面 + 喷柱水珠）+ 门廊两侧蓝色波浪竖旗（华蓝道馆 · 小霞 · 水 · 蓝色徽章）"),
    "vermilion_gym": _gym_spec("vermilion", "06_枯叶道馆_vermilion_gym", "枯叶道馆", "Vermilion Gym", "枯叶市", "马志士", "电", "thunder", "橙色徽章",
                               "电主题：勒脚黄黑警示带 + 屋顶两根避雷/引雷针（黄铜球 + 横担）（枯叶道馆 · 马志士 · 电 · 橙色徽章）"),
    "celadon_gym": _gym_spec("celadon", "07_玉虹道馆_celadon_gym", "玉虹道馆", "Celadon Gym", "玉虹市", "莉佳", "草", "rainbow", "彩虹徽章",
                             "草主题：正面窗台木花箱（红/黄/白花）+ 门廊两侧白框花坛（玉虹道馆 · 莉佳 · 草 · 彩虹徽章）",
                             planters=True),
    "fuchsia_gym": _gym_spec("fuchsia", "08_浅红道馆_fuchsia_gym", "浅红道馆", "Fuchsia Gym", "浅红市", "阿桔", "毒 / 忍者", "soul", "粉红徽章",
                             "毒 / 忍者主题：深色木构门廊与角柱 + 门口两盏红色纸灯笼 + 门面两侧黄铜手里剑（浅红道馆 · 阿桔 · 毒 · 粉红徽章）",
                             portal_mat="wood_dark", corner_mat="wood_dark", corner_cap="wood_dark"),
    "saffron_gym": _gym_spec("saffron", "09_金黄道馆_saffron_gym", "金黄道馆", "Saffron Gym", "金黄市", "娜姿", "超能", "marsh", "金色徽章",
                             "超能主题：门廊两侧紫色霓虹灯条 + 屋顶两枚金色浮球尖饰 + 金色馆徽（金黄道馆 · 娜姿 · 超能 · 金色徽章）"),
    "cinnabar_gym": _gym_spec("cinnabar", "10_红莲道馆_cinnabar_gym", "红莲道馆", "Cinnabar Gym", "红莲岛", "夏伯", "火", "volcano", "深红徽章",
                              "火主题：深石勒脚与角柱 + 熔岩发光带（勒脚 / 门廊两侧）+ 门口两座铁质火盆（红莲道馆 · 夏伯 · 火 · 深红徽章）",
                              plinth_mat="stone_dark", portal_mat="stone_dark", corner_mat="stone_dark", corner_cap="stone"),
    "viridian_gym": _gym_spec("viridian", "11_常磐道馆_viridian_gym", "常磐道馆", "Viridian Gym", "常磐市", "坂木", "地面", "earth", "绿色徽章",
                              "地面主题：门口两根土石方柱（白石压顶 + 绿色旗）（常磐道馆 · 坂木 · 地面 · 绿色徽章）",
                              plinth_mat="stone", portal_mat="stone", corner_mat="stone", corner_cap="stone"),
}
ASSET_ORDER = ["pokemon_center", "poke_mart", "oak_lab",
               "pewter_gym", "cerulean_gym", "vermilion_gym", "celadon_gym",
               "fuchsia_gym", "saffron_gym", "cinnabar_gym", "viridian_gym"]


def jsonable(v):
    if isinstance(v, (list, tuple)):
        return [jsonable(x) for x in v]
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    try:
        return float(v)
    except Exception:
        return str(v)


def build_public_asset(slug, draft=False, do_render=True, do_glb=True):
    spec = SPECS[slug]
    if spec.get("gym"):
        theme = spec["gym"]
        builder = lambda lod: build_gym(lod, theme)
    else:
        builder = spec["builder"]
    folder = os.path.join(PUBLIC_ROOT, spec["folder"])
    renders = os.path.join(folder, "renders")
    os.makedirs(renders, exist_ok=True)
    t0 = time.time()
    scene = core.reset_scene()
    col_asset = core.get_collection("ASSET")
    col_col = core.get_collection("COL")
    col_att = core.get_collection("ATT")
    mats = make_public_materials()
    col_mat = make_collision_material()
    mats_list = [mats[k] for k in MAT_ORDER]

    res = {lod: builder(lod) for lod in (0, 1, 2)}
    r0 = res[0]
    lod_objs = {}
    lod_tris = {}
    for lod in (0, 1, 2):
        r = res[lod]
        s_ob = r["structure"].to_object("SM_Structure_LOD%d" % lod, mats_list, col_asset)
        objs = [s_ob]
        tris = {"structure": r["structure"].tri_count()}
        for d in r["doors"]:
            dob = d["mb"].to_object("%s_LOD%d" % (d["name"], lod), mats_list, col_asset)
            dob.location = d["origin"]
            objs.append(dob)
            tris["door_" + d["name"].split("_")[-1].lower()] = d["mb"].tri_count()
        lod_objs[lod] = objs
        lod_tris[lod] = tris

    col_info = r0["collision"]
    col_mb = MeshBuilder()
    col_mb.add_box((0.0, 0.0, 0.0), tuple(col_info["size_m"]), mat=0, tile=1.0)
    col_ob = col_mb.to_object(col_info["node"], [col_mat], col_col)
    col_ob.location = tuple(col_info["offset_m"])

    att_empties = []
    for an, ap, props in r0["attachments"]:
        att_empties.append(core.add_empty(an, ap, col_att, props, size=0.2))

    for lod in (1, 2):
        for ob in lod_objs[lod]:
            ob.hide_render = True
            ob.hide_viewport = True
    col_ob.hide_render = True
    col_ob.hide_viewport = True

    lo, hi = core.object_bounds(lod_objs[0])
    core.build_studio(scene, (lo.x, lo.y, lo.z), (hi.x, hi.y, hi.z), style="town", draft=draft,
                      res=(640 if draft else 1024), samples=(24 if draft else 48),
                      az_deg=spec.get("az", -33.0), el_deg=13.0, lens=50.0, fill=spec.get("fill", 0.86),
                      cam_target=((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, (lo.z + hi.z) * 0.47),
                      look=STYLIZED_LOOK)
    blend = os.path.join(folder, spec["slug"] + ".blend")
    core.save_blend(blend)

    lod_entries = []
    lod_switch = [0, 70, 160]
    for lod in (0, 1, 2):
        entry = {"level": lod, "glb": "%s_lod%d.glb" % (spec["slug"], lod),
                 "tris": sum(lod_tris[lod].values()), "breakdown": lod_tris[lod], "suggested_switch_m": lod_switch[lod]}
        if do_glb:
            glb = os.path.join(folder, entry["glb"])
            core.export_glb(glb, list(lod_objs[lod]) + [col_ob] + att_empties)
        lod_entries.append(entry)

    raw_lods = {lod: "renders/raw_lod_%d.png" % lod for lod in (0, 1, 2)}
    if do_render:
        core.render_to(scene, os.path.join(renders, "raw_preview.png"), res=(640 if draft else 1024), samples=(24 if draft else 48))
        for lod in (0, 1, 2):
            for l2, objs in lod_objs.items():
                for ob in objs:
                    ob.hide_render = (l2 != lod)
            core.render_to(scene, os.path.join(renders, "raw_lod_%d.png" % lod), res=(320 if draft else 448), samples=(8 if draft else 12))
        for l2, objs in lod_objs.items():
            for ob in objs:
                ob.hide_render = (l2 != 0)

    att_meta = []
    for e in att_empties:
        props = {k: jsonable(e[k]) for k in e.keys()}
        att_meta.append({"name": e.name, "role": props.get("role", ""),
                         "position_m": [round(e.location.x, 3), round(e.location.y, 3), round(e.location.z, 3)],
                         "extras": props})

    info = r0["info"]
    meta = {
        "asset": spec["slug"], "name_cn": spec["name_cn"], "name_en": spec["name_en"],
        "category": "05_公共建筑", "kind": "public_building", "version": "3.1",
        "skin": "bright_natural_stylized_v1", "skin_status": "done",
        "reference": "Pokemon FireRed/LeafGreen Kanto official town map",
        "coordinate_system": "blender_z_up_meters",
        "gltf_axis_note": "导出 glTF 为 Y 轴向上：(x, y, z)_blender -> (x, z, -y)_gltf",
        "blend": spec["slug"] + ".blend",
        "footprint_m": info["footprint_m"], "floors": info["floors"], "eaves_height_m": info["eaves_height_m"],
        "dimensions_m": [round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)],
        "roof": info["roof"],
        "lods": lod_entries,
        "collision": col_info,
        "entrance": info["entrance"],
        "attachments": att_meta,
        "materials": [{"key": k, "name": mats[k].name, "type": "textured" if k in TEXTURE_KEYS else "pbr"}
                      for k in MAT_ORDER],
        "textures": {k: {"albedo": "../_共享/textures/%s_albedo.png" % k,
                         "normal": "../_共享/textures/%s_normal.png" % k,
                         "roughness": "../_共享/textures/%s_rough.png" % k}
                     for k in TEXTURE_KEYS},
        "features": info["features"],
        "interaction": info["interaction"],
        "renders": {"preview": "preview.png", "raw_preview": "renders/raw_preview.png",
                    "lod_sheet": "lod_sheet.png", "raw_lods": {str(k): v for k, v in raw_lods.items()}},
        "rebuild": "blender -b --factory-startup --python %s -- --only=%s" % (BUILD_SCRIPT, spec["slug"]),
    }
    if info.get("gym"):
        meta["gym"] = info["gym"]
    core.write_meta(folder, meta)
    write_asset_readme(folder, meta, spec)
    print("PUBLIC BUILDING DONE", slug, "tris:", {k: sum(v.values()) for k, v in lod_tris.items()}, "%.1fs" % (time.time() - t0))
    return meta


def _roof_desc(meta):
    roof = meta["roof"]
    if roof["type"] == "flat":
        extra = "，玻璃格天窗 + 设备箱" if roof.get("skylight") else ""
        return "平屋顶（女儿墙 %.2f m%s）" % (roof["ridge_height_m"], extra)
    return "%s（脊高 %.2f m）" % (ROOF_CN.get(roof["type"], roof["type"]), roof["ridge_height_m"])


def write_asset_readme(folder, meta, spec):
    L = []
    L.append("# %s（%s）" % (spec["name_cn"], spec["name_en"]))
    L.append("")
    L.append(spec["blurb"])
    L.append("")
    L.append("![preview](preview.png)")
    L.append("")
    L.append("## 规格")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|---|---|")
    L.append("| 占地 | %s × %s m，檐口高 %.2f m |" % (meta["footprint_m"][0], meta["footprint_m"][1], meta["eaves_height_m"]))
    L.append("| 整体尺寸（含屋顶/门廊/台阶，米） | %.2f × %.2f × %.2f |" % tuple(meta["dimensions_m"]))
    L.append("| 屋顶 | %s |" % _roof_desc(meta))
    if meta.get("gym"):
        g = meta["gym"]
        L.append("| 道馆 | %s · 馆主 %s · 属性 %s · 馆徽 %s |" % (g["city"], g["leader"], g["type_cn"], g["badge_cn"]))
    L.append("| 入口 | %s，洞口 %.1f × %.1f m |" % (ENT_CN.get(meta["entrance"]["type"], meta["entrance"]["type"]), meta["entrance"]["opening_m"][0], meta["entrance"]["opening_m"][1]))
    L.append("| 碰撞体 | `%s` 盒 %.2f × %.2f × %.2f m |" % (meta["collision"]["node"], *meta["collision"]["size_m"]))
    L.append("")
    L.append("## 建筑要点")
    L.append("")
    for f in meta["features"]:
        L.append("- %s" % f)
    L.append("")
    L.append("## LOD")
    L.append("")
    L.append("| LOD | GLB | 三角面 | 建议切换距离 | 构成 |")
    L.append("|---|---|---|---|---|")
    lod_desc = {
        0: "完整建筑：真开洞立面 + 窗框/窗台/过梁/窗台花箱 + 3D 文字招牌 + 全部装饰构件 + 独立门扇",
        1: "简化建筑：保留洞口、窗框玻璃、窗台、角板、腰线檐口、门廊/门套/招牌底板/徽记与主要装饰，去掉细条与小物件",
        2: "极简体块：墙体盒 + 屋面坡板 + 门/窗色块 + 徽记/门廊/天窗等主要体量，无独立门扇",
    }
    for l in meta["lods"]:
        L.append("| LOD%d | `%s` | %d | %s | %s |" % (
            l["level"], l["glb"], l["tris"], ("0 m（默认）" if l["level"] == 0 else "≈%d m" % l["suggested_switch_m"]), lod_desc[l["level"]]))
    L.append("")
    L.append("每个 LOD GLB 都包含 `%s` 与全部 `ATT_*` 挂点；LOD2 不含独立门扇节点，门以平面色块并入结构体。" % meta["collision"]["node"])
    L.append("")
    L.append("## 节点结构")
    L.append("")
    L.append("- `SM_Structure_LOD0/1/2`：墙体（真开洞）、窗、门框/门廊、台基与台阶、前广场、屋面与屋顶构件、文字招牌与徽记等")
    leaf_lines = []
    for lf in meta["entrance"]["leaves"]:
        if "hinge_anchor" in lf:
            leaf_lines.append("`%s`（对象原点在 `%s`，%s 铰链，绕 Z 旋转 %+.0f° 开门）" % (
                lf["node"], lf["hinge_anchor"], "左侧" if lf["hinge_side"] == "left" else "右侧", lf["open_angle_signed_deg"]))
        else:
            leaf_lines.append("`%s`（对象原点在 `%s`，沿 X 轴向 %s 滑动 %.2f m）" % (
                lf["node"], lf["origin_anchor"], "左(-X)" if lf["slide_direction"] < 0 else "右(+X)", lf["slide_distance_m"]))
    L.append("- 门扇（LOD0/1 独立节点）：" + "；".join(leaf_lines))
    L.append("- `%s`：碰撞代理盒（节点原点在盒中心）" % meta["collision"]["node"])
    L.append("- `ATT_*`：交互挂点（见下表）")
    L.append("")
    L.append("## 交互挂点")
    L.append("")
    L.append("| 节点 | 角色 | 位置（Blender Z-up，米） | 说明 |")
    L.append("|---|---|---|---|")
    for a in meta["attachments"]:
        ex = a["extras"]
        desc = ex.get("sign_kind", "") or ex.get("name_cn", "") or ""
        if a["role"] == "door_hinge":
            desc = "铰链，%s，%+.0f°" % (ex.get("hinge_side", ""), ex.get("open_angle_signed_deg", 0.0))
        elif a["role"] == "door_slide":
            desc = "滑动方向 %+d，行程 %.2f m，auto=%s" % (int(ex.get("slide_direction", 0)), ex.get("slide_distance_m", 0.0), ex.get("auto"))
        elif a["role"] == "window_interact":
            desc = "窗 %d" % ex.get("index", 0)
        L.append("| `%s` | %s | (%.2f, %.2f, %.2f) | %s |" % (a["name"], a["role"], a["position_m"][0], a["position_m"][1], a["position_m"][2], desc))
    L.append("")
    L.append("## 材质与贴图")
    L.append("")
    L.append("| 材质 | 说明 | 贴图（`../_共享/textures/`，512² 可平铺） |")
    L.append("|---|---|---|")
    tex_rows = [
        ("M_RoofRedGrid", "宝可梦中心红橙方格瓦屋顶", "`roof_red_grid_*`"),
        ("M_RoofBlueGrid", "友好商店蓝色方格瓦屋顶", "`roof_blue_grid_*`"),
        ("M_RoofGoldRibbed", "道馆金色横纹屋顶", "`roof_gold_ribbed_*`"),
        ("M_SidingWhite", "P.C / 道馆 / 商店浅蓝白横向板材墙", "`siding_white_*`"),
        ("M_BrickYellow", "大木研究所淡柠檬黄砖墙", "`brick_yellow_*`"),
        ("M_Paving", "前广场灰色铺装地砖", "`paving_*`"),
        ("M_Stone / M_StoneDark / M_WoodDark / M_Brick", "台基、石灯笼、巨石、木构、砖饰（主题装饰）", "`stone_*` / `stone_dark_*` / `wood_dark_*` / `brick_*`"),
        ("M_GlassGlow / M_GlassSky / M_DoorBlue / M_DoorGreen / M_Brass / M_TrimWhite / M_AccentRed / M_IronDark / M_LampGlow / M_Lava / M_NeonViolet / M_Water", "玻璃/门窗/黄铜/线脚/红色字与饰条/铁件/自发光/熔岩/霓虹/水面", "—"),
    ]
    for mn, desc, tx in tex_rows:
        L.append("| `%s` | %s | %s |" % (mn, desc, tx))
    L.append("")
    L.append("## LOD 对比")
    L.append("")
    L.append("![lod](lod_sheet.png)")
    L.append("")
    L.append("## 重建")
    L.append("")
    L.append("```powershell")
    L.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_public_buildings.py" -- --only=%s' % spec["slug"])
    L.append("```")
    L.append("")
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("Wrote", os.path.join(folder, "README.md"))


def write_category_readme():
    metas = []
    for slug in ASSET_ORDER:
        spec = SPECS[slug]
        mp = os.path.join(PUBLIC_ROOT, spec["folder"], "meta.json")
        if os.path.exists(mp):
            with open(mp, encoding="utf-8") as f:
                metas.append((spec, json.load(f)))
    if not metas:
        return
    L = []
    L.append("# 05_公共建筑")
    L.append("")
    L.append("按 **Pokémon FireRed/LeafGreen（火红/叶绿）关都官方城镇地图** 外观复刻的公共建筑资产库：")
    L.append("宝可梦中心、友好商店、大木研究所，以及关都八大道馆（FRLG 官方道馆基底 + 各馆馆徽/属性主题差异化）。")
    L.append("")
    L.append("![总览](00_总览.png)")
    L.append("")
    L.append("## 资产清单")
    L.append("")
    L.append("| 目录 | 建筑 | 占地 | 檐口高 | 屋顶 | 入口 | LOD0/1/2 三角面 | 挂点 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for spec, meta in metas:
        ent_cn = ENT_CN.get(meta["entrance"]["type"], meta["entrance"]["type"])
        name = meta["name_cn"]
        if meta.get("gym"):
            g = meta["gym"]
            name += "（%s · %s）" % (g["badge_cn"], g["type_cn"])
        L.append("| [`%s`](%s/README.md) | %s %s | %s×%s m | %.2f m | %s | %s | %s | %d |" % (
            spec["folder"], spec["folder"], name, meta["name_en"],
            meta["footprint_m"][0], meta["footprint_m"][1], meta["eaves_height_m"],
            _roof_desc(meta), ent_cn,
            " / ".join(format(l["tris"], ",") for l in meta["lods"]), len(meta["attachments"])))
    L.append("")
    L.append("## 复刻依据（FRLG 官方外观要点）")
    L.append("")
    L.append("- **宝可梦中心**：红橙色方格瓦四坡大屋顶（约占建筑高度一半）+ 浅蓝白横向板材墙 + 门口白底红白精灵球大徽记 + 蓝玻璃自动感应双开门 + 左侧白底红字 “P.C” + 两侧各两扇蓝窗。")
    L.append("- **友好商店**：蓝色方格瓦四坡顶 + 白墙 + 门楣精灵球圆牌 + 左侧 “SHOP” 红字 + 蓝玻璃自动感应双开门。")
    L.append("- **大木研究所**：平屋顶大面积蓝灰玻璃格天窗 + 暗红屋顶设备箱 + 淡柠檬黄砖墙 + 檐下一排 4 个圆舷窗 + 红棕框蓝玻璃大窗 + 正中绿色木门。")
    L.append("- **道馆（FRLG 基底）**：金色横纹四坡屋顶 + 浅蓝白横向板材墙 + 凸出入口门廊（金色门头板 + 圆形馆徽 + 白色门框 + 红色斜纹 + 蓝色玻璃双开门）+ 左侧白底红字 “GYM” + 白色立牌（红精灵球 + GYM）。")
    L.append("- **八馆差异化**：在 FRLG 官方基底上按各馆「官方馆徽」与「属性/馆主主题」加入点缀（岩石巨石 / 水池喷泉 / 避雷针警示带 / 花坛花箱 / 木构红灯笼手里剑 / 霓虹紫光金球 / 熔岩光带火盆 / 土石方柱绿旗），馆徽分别为灰色八角、蓝色水滴、橙色闪电、彩虹同心环、粉红心、金色菱星、深红火焰、绿色地球。")
    L.append("")
    L.append("## 通用约定")
    L.append("")
    L.append("- 原点在地面中心，Blender Z 向上、正面朝 -Y（导出 glTF 为 +Z 正面）；单位米。")
    L.append("- 墙面为真实开洞：窗框/窗台/过梁、门廊/门框、前广场/台阶都是独立几何；招牌 “P.C / SHOP / GYM” 为挤出立体文字。")
    L.append("- 节点前缀：`SM_`（结构体 + 独立门扇）、`COL_`（碰撞代理盒，到檐口高度，节点原点在盒中心）、`ATT_`（交互挂点，带 extras）。")
    L.append("- 每个 LOD 一个 GLB，自包含 `COL_*` + 全部 `ATT_*`；LOD2 无独立门扇，门以平面色块并入 `SM_Structure_LOD2`。")
    L.append("- 共享 PBR 贴图在 `_共享/textures/`（512² 可平铺，albedo / normal / rough），由 `gen_textures_public.py` 生成。")
    L.append("")
    L.append("## 重建")
    L.append("")
    L.append("```powershell")
    L.append('# 1) 生成公共建筑共享贴图（系统 Python + Pillow/numpy）')
    L.append('& "C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe" -I "blender\\场景素材\\_共享\\scripts\\gen_textures_public.py"')
    L.append('')
    L.append('# 2) 构建全部公共建筑（Blender 5.3 后台）')
    L.append('& "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup --python "blender\\场景素材\\_共享\\scripts\\build_public_buildings.py" -- --all')
    L.append('')
    L.append('# 3) 合成预览图与总览')
    L.append('& "C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe" -I "blender\\场景素材\\_共享\\scripts\\finalize_public.py"')
    L.append('')
    L.append('# 4) 校验')
    L.append('& "C:\\Users\\lin17\\AppData\\Local\\Programs\\OfficeAce\\tools\\python\\python.exe" -I "blender\\场景素材\\_共享\\scripts\\verify_public.py"')
    L.append("```")
    L.append("")
    path = os.path.join(PUBLIC_ROOT, "README.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("Wrote", path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in argv
    no_render = "--no-render" in argv
    no_glb = "--no-glb" in argv
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    targets = ASSET_ORDER if (only is None or "--all" in argv) else only
    for slug in targets:
        if slug not in SPECS:
            print("skip unknown:", slug)
            continue
        print("=" * 70)
        print("BUILD PUBLIC", slug, "draft" if draft else "final")
        build_public_asset(slug, draft=draft, do_render=not no_render, do_glb=not no_glb)
    write_category_readme()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
