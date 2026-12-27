# -*- coding: utf-8 -*-
"""宝可梦星球 · 原创 UI 美术资源生成器（全部手绘 SVG，原创设计，不复制任何第三方资产）

用法：
    python tools/make_ui_assets.py
输出：
    assets/ui/icons/menu/*.svg      主菜单 / HUD 菜单栏线性图标（白色，可调色）
    assets/ui/icons/system/*.svg    系统菜单图标（白色）
    assets/ui/icons/categories/*.svg 背包分类图标（墨色）
    assets/ui/icons/map/*.svg       世界地图地点图标（白色）
    assets/ui/icons/elements/*.svg  属性图标（白色，按属性颜色着色）
    assets/ui/icons/items/*.svg     物品彩色图标
    assets/ui/icons/creatures/*.svg 伙伴彩色图标 + 未发现神秘蛋
    assets/ui/avatar/player.svg     玩家头像（原创训练家立绘）
生成后用 Godot 重新导入：Godot --headless --import --path game
"""
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui")


def line_icon(w, h, view, body, stroke="#FFFFFF", sw=3.0, extra=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{view}" '
        f'fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" '
        f'stroke-linejoin="round">{extra}{body}</svg>\n'
    )


def icon48(body, stroke="#FFFFFF", sw=2.5):
    return line_icon(96, 96, "0 0 48 48", body, stroke, sw)


def icon64(body, stroke="#FFFFFF", sw=2.6):
    return line_icon(128, 128, "0 0 64 64", body, stroke, sw)


def icon24(body, stroke="none", sw=0.0):
    # 属性图标以白色实心轮廓接受主题着色，风纹等线性图形在组内独立关闭填充。
    return line_icon(48, 48, "0 0 24 24", body, stroke, sw).replace('fill="none"', 'fill="#ffffff"', 1)


# 白色图标内部细节用「乘色阴影」：白色主形 + 半透明黑阴影/镂空缝隙，保持可被主题色 tint
DARK = '#000000'


def shade(op=0.55, w=2.2, extra=''):
    return f'fill="none" stroke="{DARK}" stroke-opacity="{op}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}'


def color_icon64(body, extra=""):
    return line_icon(128, 128, "0 0 64 64", body, stroke="none", sw=0.0, extra=extra)


def color_icon96(body, extra=""):
    return line_icon(144, 144, "0 0 96 96", body, stroke="none", sw=0.0, extra=extra)


# =====================================================================
# 主菜单 / HUD 菜单栏图标（64 线面结合插画，白色 + 内部阴影/镂空细节）
# 设计：白色主形 + 半透明深色缝隙刻画书脊/包盖/五官/折痕；可被主题色 tint（乘色）
# =====================================================================
MENU = {
    "menu_bestiary": icon64('''
<!-- 封面 + 书页侧边 -->
<rect x="14.5" y="10" width="34" height="44" rx="5.5" fill="#FFFFFF"/>
<rect x="48.5" y="14" width="6" height="36" rx="2.4" fill="#FFFFFF" opacity="0.9"/>
<!-- 书脊折线与页边线 -->
<path d="M20.5 11.5V52.5" fill="none" stroke="#000000" stroke-opacity="0.55" stroke-width="2.2"/>
<path d="M51 20H53M51 25.5H53M51 31H53M51 36.5H53" fill="none" stroke="#000000" stroke-opacity="0.35" stroke-width="1.5"/>
<!-- 书签绸带 -->
<path d="M36.5 5.5H44.5V19.5L40.5 16.2L36.5 19.5Z" fill="#FFFFFF"/>
<path d="M40.5 8V15" fill="none" stroke="#000000" stroke-opacity="0.3" stroke-width="1.4"/>
<!-- 封面徽记：小人偶 -->
<circle cx="30" cy="23.5" r="4.2" fill="#000000" fill-opacity="0.55"/>
<path d="M22.5 42C22.8 34 25.5 30.5 30 30.5C34.5 30.5 37.2 34 37.5 42" fill="none" stroke="#000000" stroke-opacity="0.55" stroke-width="3.4" stroke-linecap="round"/>
<circle cx="41" cy="20" r="1.7" fill="#000000" fill-opacity="0.38"/>
<!-- 页角 -->
<path d="M24 47.5H42" fill="none" stroke="#000000" stroke-opacity="0.26" stroke-width="1.6"/>'''),
    "menu_inventory": icon64('''
<!-- 肩带 -->
<path d="M17 21C12.5 17 13.5 10.5 19.5 11" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>
<path d="M47 21C51.5 17 50.5 10.5 44.5 11" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>
<!-- 提手 -->
<path d="M25 15.5C25 9.5 39 9.5 39 15.5" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>
<!-- 包身 -->
<rect x="13.5" y="18" width="37" height="38" rx="10" fill="#FFFFFF"/>
<!-- 底部暗面 -->
<path d="M15 45C21 51 43 51 49 45V47.5C49 52.5 45 55 40 55H24C19 55 15 52.5 15 47.5Z" fill="#000000" fill-opacity="0.12"/>
<!-- 翻盖 -->
<path d="M13.5 27C14.5 21.5 20 18.5 32 18.5C44 18.5 49.5 21.5 50.5 27V32.5C43 37.5 36 40.5 32 40.5C28 40.5 21 37.5 13.5 32.5Z" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M18 25.5C22 22 42 22 46 25.5" fill="none" stroke="#000000" stroke-opacity="0.22" stroke-width="1.8" stroke-linecap="round"/>
<!-- 搭扣 -->
<rect x="20" y="31.5" width="5.2" height="7" rx="1.7" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="1.8"/>
<rect x="38.8" y="31.5" width="5.2" height="7" rx="1.7" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="1.8"/>
<!-- 前袋 -->
<rect x="20.5" y="39.5" width="23" height="13.5" rx="5.2" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4"/>
<path d="M25 45.5H39" fill="none" stroke="#000000" stroke-opacity="0.4" stroke-width="1.9" stroke-linecap="round"/>
<path d="M32.5 42.5V43.8" fill="none" stroke="#000000" stroke-opacity="0.45" stroke-width="2.2" stroke-linecap="round"/>'''),
    "menu_party": icon64('''
<!-- 右侧小伙伴 -->
<path d="M43 26.5C44.5 20.5 49.5 19 51.2 22.6C52.6 25.8 51.6 30.4 48.8 32.6Z" fill="#FFFFFF"/>
<path d="M52 29C55.5 29.5 57 33 55.6 36C54 39 50.5 38.4 48.6 36.2" fill="#FFFFFF"/>
<circle cx="44.5" cy="37.5" r="10.5" fill="#FFFFFF"/>
<circle cx="41.4" cy="36.6" r="1.9" fill="#000000" fill-opacity="0.62"/>
<circle cx="48.2" cy="36.6" r="1.9" fill="#000000" fill-opacity="0.62"/>
<path d="M42.4 42C44 43.6 46.4 43.6 47.9 42" fill="none" stroke="#000000" stroke-opacity="0.45" stroke-width="1.8" stroke-linecap="round"/>
<!-- 左侧大伙伴：耳朵 -->
<path d="M13.8 27C6.6 21 5.6 10.6 10.4 8.6C15.8 7.8 21.6 16 23 25Z" fill="#FFFFFF"/>
<path d="M32 25.6C33.6 15 40 8.2 45 9.4C48.8 11.6 46 21.6 39.4 28Z" fill="#FFFFFF"/>
<path d="M13.8 21.4C10.8 17.2 10.8 12.4 12.4 11.4C14.6 12.6 16.8 17.2 17.3 21.6Z" fill="#000000" fill-opacity="0.28"/>
<path d="M38.6 22C40.4 17 43 13.4 44.6 13.2C45.4 15.4 43.4 20.4 40.8 23.6Z" fill="#000000" fill-opacity="0.28"/>
<!-- 大伙伴头 -->
<circle cx="25.6" cy="35.4" r="14" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4"/>
<circle cx="20.8" cy="34.6" r="2.1" fill="#000000" fill-opacity="0.62"/>
<circle cx="30.6" cy="34.6" r="2.1" fill="#000000" fill-opacity="0.62"/>
<path d="M23.8 40.4C25.4 42.2 27.6 42.2 29.2 40.4" fill="none" stroke="#000000" stroke-opacity="0.45" stroke-width="1.9" stroke-linecap="round"/>
<circle cx="15.6" cy="39.6" r="1.7" fill="#000000" fill-opacity="0.2"/>
<circle cx="35.4" cy="39.6" r="1.7" fill="#000000" fill-opacity="0.2"/>
<!-- 点缀 -->
<circle cx="56" cy="47.5" r="2.1" fill="#FFFFFF"/>
<circle cx="8.4" cy="46.5" r="1.7" fill="#FFFFFF" opacity="0.9"/>'''),
    "menu_quest": icon64('''
<!-- 任务板 -->
<rect x="14" y="10.5" width="36" height="44.5" rx="6" fill="#FFFFFF"/>
<!-- 纸页 -->
<rect x="19" y="17" width="26" height="33.5" rx="3" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2.3"/>
<!-- 夹子 -->
<rect x="23.8" y="6" width="16.4" height="9.6" rx="3.6" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2.3"/>
<circle cx="32" cy="10.4" r="1.7" fill="#000000" fill-opacity="0.5"/>
<!-- 条目线 -->
<path d="M23.4 24H40.6" fill="none" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4" stroke-linecap="round"/>
<path d="M23.4 30H37.4" fill="none" stroke="#000000" stroke-opacity="0.42" stroke-width="2.2" stroke-linecap="round"/>
<path d="M23.4 36H33.6" fill="none" stroke="#000000" stroke-opacity="0.42" stroke-width="2.2" stroke-linecap="round"/>
<!-- 完成勾 -->
<circle cx="37.8" cy="42.2" r="4.7" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2"/>
<path d="M35.6 42.4L37.2 44L40.2 40.4" fill="none" stroke="#000000" stroke-opacity="0.6" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'''),
    "menu_map": icon64('''
<!-- 折叠地图 -->
<path d="M7 20.5L21.5 14.5L38.5 19L57 12V43.5L42.5 50.5L25.5 46L7 52.5Z" fill="#FFFFFF"/>
<path d="M7 20.5L21.5 14.5V46L7 52.5Z" fill="#000000" fill-opacity="0.14"/>
<path d="M38.5 19L57 12V43.5L42.5 50.5Z" fill="#000000" fill-opacity="0.10"/>
<path d="M21.5 14.5V46" fill="none" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4"/>
<path d="M38.5 19V50" fill="none" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4"/>
<!-- 行进路线 -->
<path d="M11 46.5C14.6 42.5 17 39.6 21 39.6C25 39.6 26 34.6 29.6 33.4" fill="none" stroke="#000000" stroke-opacity="0.4" stroke-width="1.9" stroke-linecap="round" stroke-dasharray="2.6 3.2"/>
<!-- 远山 -->
<path d="M43.4 38L47.4 31.4L50.2 35.8L52.4 33.2L55.4 38" fill="none" stroke="#000000" stroke-opacity="0.35" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
<!-- 定位针 -->
<path d="M31 15.5C26.2 15.5 22.8 19 22.8 23.2C22.8 28.8 31 36.6 31 36.6C31 36.6 39.2 28.8 39.2 23.2C39.2 19 35.8 15.5 31 15.5Z" fill="#FFFFFF" stroke="#000000" stroke-opacity="0.55" stroke-width="2.4"/>
<circle cx="31" cy="23" r="3.2" fill="#000000" fill-opacity="0.55"/>
<!-- 小地点标记 -->
<circle cx="45.4" cy="21.2" r="3.3" fill="#000000" fill-opacity="0.32"/>'''),
    "menu_system": icon64('''
<rect x="10" y="12.5" width="11.5" height="11" rx="3.4" fill="#FFFFFF"/>
<rect x="10" y="26.5" width="11.5" height="11" rx="3.4" fill="#FFFFFF"/>
<rect x="10" y="40.5" width="11.5" height="11" rx="3.4" fill="#FFFFFF"/>
<rect x="26.5" y="12.5" width="27.5" height="11" rx="5.5" fill="#FFFFFF"/>
<rect x="26.5" y="26.5" width="12.5" height="11" rx="3.4" fill="#FFFFFF"/>
<rect x="42.5" y="26.5" width="11.5" height="11" rx="3.4" fill="#FFFFFF"/>
<rect x="26.5" y="40.5" width="27.5" height="11" rx="5.5" fill="#FFFFFF"/>
<path d="M13 21.6H18.6M13 35.6H18.6M13 49.6H18.6M30 21.6H50.4M30 35.6H35.4M45 35.6H50.4M30 49.6H50.4" fill="none" stroke="#000000" stroke-opacity="0.16" stroke-width="1.8" stroke-linecap="round"/>'''),
}

# =====================================================================
# 系统菜单（48 线面结合，白色）
# =====================================================================
SYSTEM = {
    "sys_character": icon48('''
<circle cx="24" cy="15.5" r="7.5" fill="#FFFFFF" fill-opacity="0.18"/>
<path d="M12 14C14.6 11.6 19.8 11 23.6 12.4" fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="1.8" stroke-linecap="round"/>
<path d="M8 41C8 32 14.5 27.5 24 27.5C33.5 27.5 40 32 40 41"/>
<path d="M17.6 29.6L24 36.4L30.4 29.6" fill="none" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M24 36.4V41" stroke-width="2.4"/>
<circle cx="32.4" cy="36.8" r="2.2" fill="#FFFFFF" stroke="none"/>'''),
    "sys_settings": icon48('''
<path d="M24 7.6L27.2 12.1L32.6 11.4L33.6 16.7L38.6 19L36.8 24L38.6 29L33.6 31.3L32.6 36.6L27.2 35.9L24 40.4L20.8 35.9L15.4 36.6L14.4 31.3L9.4 29L11.2 24L9.4 19L14.4 16.7L15.4 11.4L20.8 12.1Z" fill="#FFFFFF" fill-opacity="0.16"/>
<circle cx="24" cy="24" r="6.2" fill="#FFFFFF"/>
<circle cx="24" cy="24" r="2.6" fill="#000000" fill-opacity="0.55"/>
<path d="M17.4 18.2C19.6 15.6 23.2 14 26.6 14.2" fill="none" stroke="#FFFFFF" stroke-opacity="0.6" stroke-width="1.8" stroke-linecap="round"/>'''),
    "sys_save": icon48('''
<path d="M11.5 7.5H32.5L39.5 14.5V40.5H11.5Z"/>
<path d="M32.5 7.5V14.5H39.5"/>
<rect x="16.5" y="7.5" width="13.5" height="15" rx="2" fill="#FFFFFF" fill-opacity="0.22"/>
<path d="M16.5 7.5V22.5" fill="none" stroke-width="2.2"/>
<path d="M30 7.5V22.5" fill="none" stroke-width="2.2"/>
<rect x="16.5" y="25.5" width="18" height="14" rx="3" fill="#FFFFFF" fill-opacity="0.16"/>
<path d="M24 28.6V36.4M20.6 33.2L24 36.6L27.4 33.2" fill="none" stroke-width="2.4"/>'''),
    "sys_title": icon48('''
<path d="M6.5 24L24 9.5L41.5 24" fill="#FFFFFF" fill-opacity="0.14"/>
<path d="M6.5 24L24 9.5L41.5 24" fill="none"/>
<path d="M11.5 22V40H36.5V22"/>
<rect x="18" y="18.5" width="12" height="4.4" rx="2.2" fill="#FFFFFF" stroke="none"/>
<path d="M20.5 40V31.5C20.5 28.8 27.5 28.8 27.5 31.5V40" fill="none"/>
<path d="M24 9.5V4.5"/>
<path d="M24 4.5H33.5L30.3 7.5L33.5 10.5H24V4.5Z" fill="#FFFFFF" stroke="none"/>'''),
}

# =====================================================================
# 背包分类（48 线面结合，墨色）
# =====================================================================
CAT_INK = "#5c6b62"
CAT_FILL = "#5c6b62"
CATEGORIES = {
    "cat_all": icon48('''
<rect x="8.5" y="8.5" width="13" height="13" rx="3.6"/>
<rect x="26.5" y="8.5" width="13" height="13" rx="3.6" fill="#5c6b62" fill-opacity="0.22"/>
<rect x="8.5" y="26.5" width="13" height="13" rx="3.6" fill="#5c6b62" fill-opacity="0.22"/>
<rect x="26.5" y="26.5" width="13" height="13" rx="3.6"/>
<path d="M12 13.4H18M12 31.4H18M30 31.4H36" fill="none" stroke-width="2" stroke-linecap="round"/>''', stroke=CAT_INK),
    "cat_recovery": icon48('''
<path d="M24 40.5C11 31.5 8.2 21.6 13.8 16.4C17.8 12.4 22.4 14.4 24 18.6C25.6 14.4 30.2 12.4 34.2 16.4C39.8 21.6 37 31.5 24 40.5Z" fill="#5c6b62" fill-opacity="0.16"/>
<path d="M24 21.6V31.2M19 26.4H29" stroke-width="2.8"/>
<path d="M15.6 21.2C17 18.8 19.2 17.6 21.2 17.8" fill="none" stroke="#5c6b62" stroke-opacity="0.55" stroke-width="1.8" stroke-linecap="round"/>''', stroke=CAT_INK),
    "cat_consumable": icon48('''
<path d="M19.5 8.8H28.5V16L34 24C36.6 27.6 36 35 32 39H16C12 35 11.4 27.6 14 24L20 16Z" fill="#5c6b62" fill-opacity="0.14"/>
<path d="M20.4 5.8H27.6"/>
<path d="M15.4 30.4H32.6"/>
<path d="M17.6 34.2C19.2 35.6 21 36.4 23 36.8" fill="none" stroke="#5c6b62" stroke-opacity="0.5" stroke-width="1.8" stroke-linecap="round"/>
<circle cx="24" cy="24.4" r="2.6" fill="#5c6b62" stroke="none"/>''', stroke=CAT_INK),
    "cat_battle": icon48('''
<path d="M32.6 10.4L37.6 15.4L19 34L14 29Z" fill="#5c6b62" fill-opacity="0.18"/>
<path d="M33 10L38 15L18.6 34.4L13.6 29.4Z"/>
<path d="M11.6 27.4L20.6 36.4"/>
<path d="M8.6 36.2L12.4 32.4" stroke-width="2.8"/>
<circle cx="8.2" cy="39.8" r="2.6" fill="#5c6b62" stroke="none"/>''', stroke=CAT_INK),
    "cat_equipment": icon48('''
<path d="M24 6.6L38.5 11.8V23C38.5 32.2 32.4 38.8 24 41.8C15.6 38.8 9.5 32.2 9.5 23V11.8Z" fill="#5c6b62" fill-opacity="0.12"/>
<path d="M17.2 23.4L21.8 28L31 19"/>
<path d="M14 15.2C17 12.8 20.4 11.4 24 10.8" fill="none" stroke="#5c6b62" stroke-opacity="0.45" stroke-width="1.8" stroke-linecap="round"/>''', stroke=CAT_INK),
    "cat_material": icon48('''
<path d="M11.6 36.4C11.6 20.6 21.8 10.8 38.8 9.8C38.8 26.2 29.2 36.4 11.6 36.4Z" fill="#5c6b62" fill-opacity="0.14"/>
<path d="M11.6 36.4L30 18"/>
<path d="M21.4 26.6V20.6M27.6 20.6V15"/>
<path d="M17.4 32.8C22 29.4 28 24.6 33.6 19.4" fill="none" stroke="#5c6b62" stroke-opacity="0.4" stroke-width="1.7" stroke-linecap="round"/>''', stroke=CAT_INK),
    "cat_key": icon48('''
<circle cx="16" cy="17" r="7.2" fill="#5c6b62" fill-opacity="0.14"/>
<path d="M21.2 22.2L40.4 41.4"/>
<path d="M33.6 34.6L37.8 30.4"/>
<path d="M29.4 30.4L33 26.8"/>
<circle cx="16" cy="17" r="2.4" fill="#5c6b62" stroke="none"/>
<path d="M12.4 13C13.6 11.8 15.2 11.2 16.8 11.2" fill="none" stroke="#5c6b62" stroke-opacity="0.5" stroke-width="1.6" stroke-linecap="round"/>''', stroke=CAT_INK),
}

# =====================================================================
# 世界地图地点图标（48 线面结合，白色）
# =====================================================================
MAP = {
    "map_town": icon48('''
<path d="M6.5 24.5L24 9.5L41.5 24.5" fill="#FFFFFF" fill-opacity="0.16"/>
<path d="M6.5 24.5L24 9.5L41.5 24.5"/>
<path d="M11.5 22V40H36.5V22"/>
<rect x="21" y="29.5" width="6" height="10.5" rx="1.4" fill="#FFFFFF" fill-opacity="0.3"/>
<rect x="15.5" y="24.5" width="6" height="5.5" rx="1.4"/>
<rect x="26.5" y="24.5" width="6" height="5.5" rx="1.4"/>
<path d="M30.5 15V9.5H34V18.4" fill="none"/>'''),
    "map_route": icon48('''
<path d="M9 38.6C19 38.6 15.6 27.4 24 27.4C32.4 27.4 29 15.2 39 12" fill="none" stroke-dasharray="1 0"/>
<path d="M11.4 28.4H18.6" stroke-width="2.8"/>
<path d="M21.8 18.2H28.6" stroke-width="2.8"/>
<circle cx="39" cy="12" r="3.4" fill="#FFFFFF" stroke="none"/>
<path d="M12 34.4C14.6 33.2 16.4 31.8 18 30.2" fill="none" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="1.6" stroke-linecap="round"/>'''),
    "map_forest": icon48('''
<path d="M24 6.5L35.4 21.6H30.4L39.6 35H8.4L17.6 21.6H12.6Z" fill="#FFFFFF" fill-opacity="0.14"/>
<path d="M24 6.5L35.4 21.6H30.4L39.6 35H8.4L17.6 21.6H12.6Z"/>
<path d="M22 35V42.5H26V35"/>
<path d="M24 13V19M24 24V29" fill="none" stroke-width="2" stroke-linecap="round"/>
<path d="M17.6 21.6H30.4" fill="none" stroke="#FFFFFF" stroke-opacity="0.4" stroke-width="1.6"/>'''),
    "map_cave": icon48('''
<path d="M5 39.5L17.4 14.6L24 25.2L30.6 10.6L43 39.5Z" fill="#FFFFFF" fill-opacity="0.14"/>
<path d="M5 39.5L17.4 14.6L24 25.2L30.6 10.6L43 39.5Z"/>
<path d="M18.6 39.5C18.6 31.4 29.4 31.4 29.4 39.5" fill="#FFFFFF" fill-opacity="0.28"/>
<path d="M18.6 39.5C18.6 31.4 29.4 31.4 29.4 39.5"/>
<path d="M12 31L14.6 25.6M35.6 29L38 23.6" fill="none" stroke-width="1.8" stroke-linecap="round"/>'''),
    "map_mystery": icon48('''
<circle cx="24" cy="24" r="16" fill="#FFFFFF" fill-opacity="0.12"/>
<circle cx="24" cy="24" r="16"/>
<path d="M18.6 20C18.6 14.2 29.4 14.2 29.4 20C29.4 24.8 24 24.8 24 29.4" stroke-width="3.4"/>
<circle cx="24" cy="34.6" r="2" fill="#FFFFFF" stroke="none"/>
<path d="M13.4 17.4C15.4 13.4 19.2 10.8 23.4 10" fill="none" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="1.8" stroke-linecap="round"/>'''),
}

# =====================================================================
# 属性图标（24 实心白色 + 细节，可被属性颜色着色）
# =====================================================================
ELEMENTS = {
    "elem_grass": icon24('''<path d="M21 3C11 4 4 10 4 20C14 20 21 14 21 3Z"/><path d="M4.5 19.5L16.5 7.5" stroke="#000000" stroke-opacity="0.32" stroke-width="1.6" stroke-linecap="round"/><path d="M11 13.6L13 10.4M13.8 15.6L15.4 12.8" stroke="#000000" stroke-opacity="0.26" stroke-width="1.2" stroke-linecap="round"/>'''),
    "elem_fire": icon24('''<path d="M12.5 2C15 7 19 9.5 19 14.5C19 19 16 22 12 22C8 22 5 19 5 15C5 12 7 10.5 8 8C9 10 10 10.5 11 10.5C11 7 11.5 4.5 12.5 2Z"/><path d="M12 13.4C13.8 15 15 16.4 15 18.2C15 19.8 13.8 21 12 21C10.2 21 9 19.8 9 18.2C9 16.4 10.2 15 12 13.4Z" fill="#000000" fill-opacity="0.22"/>'''),
    "elem_water": icon24('''<path d="M12 2C7.5 8.5 5 12 5 15C5 19 8 22 12 22C16 22 19 19 19 15C19 12 16.5 8.5 12 2Z"/><path d="M8.4 13.2C7.6 15 7.4 16.6 8 18.2" fill="none" stroke="#000000" stroke-opacity="0.22" stroke-width="1.5" stroke-linecap="round"/>'''),
    "elem_wind": icon24('''<g fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8H14C19 8 19 3 15 3"/><path d="M3 12.5H19"/><path d="M3 17H13C17 17 17 21 13 21"/></g>'''),
    "elem_thunder": icon24('''<path d="M14 2L4 14H11L9 22L20 10H13Z"/><path d="M11.6 9.4L8.4 13.4H12.2L11.4 16.8" fill="none" stroke="#000000" stroke-opacity="0.22" stroke-width="1.3" stroke-linejoin="round"/>'''),
    "elem_rock": icon24('''<path d="M2 20L8.5 7L12.5 13L16 5.5L22 20Z"/><path d="M8.5 7.8L9.4 13.4L7 19.4M16 6.6L16.8 11.4L18.6 13.8" fill="none" stroke="#000000" stroke-opacity="0.24" stroke-width="1.4" stroke-linejoin="round"/>'''),
    "elem_normal": icon24('''<path d="M12 2L14.9 8.8L22 9.5L16.5 14.2L18.2 21.2L12 17.5L5.8 21.2L7.5 14.2L2 9.5L9.1 8.8Z"/><circle cx="12" cy="12" r="2.2" fill="#000000" fill-opacity="0.2"/>'''),
}


# =====================================================================
# 物品彩色图标（64）
# =====================================================================
def potion(glass, liquid, accent, label_svg):
    return color_icon64(f'''
<rect x="25" y="7" width="14" height="9" rx="3" fill="#c9a06a" stroke="#6f5230" stroke-width="2.6"/>
<rect x="27" y="15" width="10" height="9" fill="#d7ecf0" stroke="#3a5f6b" stroke-width="2.6"/>
<path d="M27 22H37V31C46 36 49 46 45 52C42 57 22 57 19 52C15 46 18 36 27 31Z" fill="{glass}" stroke="#3a5f6b" stroke-width="2.8" stroke-linejoin="round"/>
<path d="M20.5 44C23 41 41 41 43.5 44C43.5 50 41.5 54 39.5 55.5H24.5C22.5 54 20.5 50 20.5 44Z" fill="{liquid}"/>
<path d="M23 35C24 32.5 26 31 28 30.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" fill="none" opacity="0.8"/>
<rect x="24" y="39.5" width="16" height="14" rx="4" fill="#f8f6ee" opacity="0.96"/>
{label_svg}''')


ITEMS = {
    "item_heal": potion("#a9dcd4", "#4e8061", "#4e8061",
        '<path d="M32 43.5V50.5M28.5 47H35.5" stroke="#4e8061" stroke-width="3.2" stroke-linecap="round" fill="none"/>'),
    "item_heal_hi": potion("#f5e2b8", "#e9a85b", "#b9783a",
        '<path d="M32 42.4L33.4 45.7L37 46.1L34.3 48.5L35.1 52L32 50.2L28.9 52L29.7 48.5L27 46.1L30.6 45.7Z" fill="#b9783a"/>'),
    "item_berry": color_icon64('''
<circle cx="32" cy="37" r="17" fill="#e2604f" stroke="#8c3329" stroke-width="2.8"/>
<path d="M20 30C23 24 30 22 37 24" stroke="#f7a894" stroke-width="3" stroke-linecap="round" fill="none" opacity="0.85"/>
<path d="M32 20C30 15 24 12 18 13C20 18 24 22 32 20Z" fill="#6a9c62" stroke="#366a4a" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M32 20C35 15 41 13 46 14C44 19 39 22 32 20Z" fill="#6a9c62" stroke="#366a4a" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M32 20V12" stroke="#6f5230" stroke-width="3.2" stroke-linecap="round"/>
<circle cx="25.5" cy="35" r="2.3" fill="#29332f"/><circle cx="38.5" cy="35" r="2.3" fill="#29332f"/>
<circle cx="26.3" cy="34.2" r="0.8" fill="#FFFFFF"/><circle cx="39.3" cy="34.2" r="0.8" fill="#FFFFFF"/>
<path d="M28.5 42.5C30.5 44.5 33.5 44.5 35.5 42.5" stroke="#7a2a22" stroke-width="2.4" stroke-linecap="round" fill="none"/>'''),
    "item_energy": color_icon64('''
<rect x="21" y="12" width="22" height="42" rx="6" fill="#e9a85b" stroke="#8f5c22" stroke-width="2.8"/>
<rect x="21" y="24" width="22" height="14" fill="#f8f6ee"/>
<path d="M21 24H43M21 38H43" stroke="#8f5c22" stroke-width="2.4"/>
<path d="M34 25.5L27 33.5H32L30 41L38 31.5H33Z" fill="#b9783a"/>
<rect x="25" y="7" width="14" height="7" rx="2.5" fill="#c9c3b3" stroke="#8f5c22" stroke-width="2.4"/>
<path d="M25 17V20" stroke="#f8d9a0" stroke-width="2.4" stroke-linecap="round"/>
<path d="M25 42V49" stroke="#f8d9a0" stroke-width="2.4" stroke-linecap="round" opacity="0.7"/>'''),
    "item_smoke": color_icon64('''
<circle cx="29" cy="38" r="16" fill="#5c6b62" stroke="#2f3a35" stroke-width="2.8"/>
<path d="M19 32C21 27 26 24 31 23.5" stroke="#93a39a" stroke-width="3.2" stroke-linecap="round" fill="none"/>
<rect x="24" y="25" width="10" height="8" rx="2.5" fill="#c9c3b3" stroke="#2f3a35" stroke-width="2"/>
<path d="M38 24C43 20 46 18 45 12" stroke="#c9873f" stroke-width="4" stroke-linecap="round" fill="none"/>
<path d="M48 10L49.5 6M44.5 7L46 4M51 14L54 13.5" stroke="#e9a85b" stroke-width="2.6" stroke-linecap="round"/>
<path d="M20 40C23 44 35 44 38 40" stroke="#3f4a44" stroke-width="2.4" stroke-linecap="round" fill="none" opacity="0.6"/>'''),
    "item_eq_branch": color_icon64('''
<path d="M16 54L44 14" stroke="#7a5228" stroke-width="10" stroke-linecap="round"/>
<path d="M16 54L44 14" stroke="#b5834b" stroke-width="6" stroke-linecap="round"/>
<path d="M17 53L43 16" stroke="#d2a46f" stroke-width="2.2" stroke-linecap="round" opacity="0.8"/>
<path d="M31 32C29 24 32 17 39 13C41 21 39 28 31 32Z" fill="#6a9c62" stroke="#366a4a" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M40 22C46 22 51 26 52 32C46 32 41 29 40 22Z" fill="#7fae6f" stroke="#366a4a" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M35 40L43 47M43 31L50 36" stroke="#e9a85b" stroke-width="3.6" stroke-linecap="round"/>'''),
    "item_eq_cloak": color_icon64('''
<path d="M32 9C22 13 15 26 12 55H52C49 26 42 13 32 9Z" fill="#4e8061" stroke="#2f5a45" stroke-width="2.8" stroke-linejoin="round"/>
<path d="M32 9C26 13 23 20 23 27C28 31 36 31 41 27C41 20 38 13 32 9Z" fill="#6fa182" stroke="#2f5a45" stroke-width="2.6" stroke-linejoin="round"/>
<path d="M32 32V55" stroke="#2f5a45" stroke-width="2.6" stroke-dasharray="1 5" stroke-linecap="round"/>
<circle cx="32" cy="32" r="4" fill="#e9a85b" stroke="#8f5c22" stroke-width="2"/>
<path d="M16 48C20 42 24 39 28 38" stroke="#6fa182" stroke-width="2.6" stroke-linecap="round" fill="none" opacity="0.7"/>'''),
    "item_mat_fang": color_icon64('''
<path d="M15 12C29 9 46 17 48 32C49 42 42 51 34 56C38 45 35 32 22 27C18 25 16 22 15 12Z" fill="#f1e9d2" stroke="#8d7d5c" stroke-width="2.8" stroke-linejoin="round"/>
<path d="M22 20C30 22 37 28 40 36" stroke="#d8cdb0" stroke-width="2.6" stroke-linecap="round" fill="none"/>
<path d="M18 15C24 14 32 16 38 20" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" fill="none" opacity="0.8"/>'''),
    "item_mat_leaf": color_icon64('''
<path d="M10 54C10 30 26 12 55 9C55 38 38 54 10 54Z" fill="#75b77c" stroke="#366a4a" stroke-width="2.8" stroke-linejoin="round"/>
<path d="M10 54L44 20" stroke="#366a4a" stroke-width="2.8" stroke-linecap="round"/>
<path d="M24 40L24 29M33 31L33 20" stroke="#366a4a" stroke-width="2.2" stroke-linecap="round"/>
<path d="M20 42C24 34 31 28 38 25" stroke="#b6e0b4" stroke-width="2.4" stroke-linecap="round" fill="none" opacity="0.8"/>'''),
    "item_key_stone": color_icon64('''
<g stroke="#8f5c22" stroke-linecap="round" fill="none">
<path d="M27 28L52 53" stroke-width="11"/>
<path d="M44 45L51 38" stroke-width="9"/>
<path d="M37 38L43 32" stroke-width="9"/>
<circle cx="21" cy="22" r="13" stroke-width="2.4"/>
</g>
<g stroke="#e0a052" stroke-linecap="round" fill="none">
<path d="M27 28L52 53" stroke-width="5.5"/>
<path d="M44 45L51 38" stroke-width="4.5"/>
<path d="M37 38L43 32" stroke-width="4.5"/>
<circle cx="21" cy="22" r="10.5" stroke-width="5.5"/>
</g>
<path d="M15 18A8 8 0 0 1 21 14" stroke="#f8d9a0" stroke-width="2.4" fill="none" stroke-linecap="round"/>'''),
}


# =====================================================================
# 伙伴彩色图标（96）+ 未发现神秘蛋
# =====================================================================
CREATURES = {
    "cr_miao": color_icon96('''
<ellipse cx="48" cy="60" rx="30" ry="26" fill="#a9d49a" stroke="#3f6b4a" stroke-width="3"/>
<ellipse cx="48" cy="68" rx="18" ry="14" fill="#d7ecc8"/>
<path d="M29 40C21 32 22 18 33 12C40 19 39 32 34 40Z" fill="#6fae62" stroke="#3f6b4a" stroke-width="3" stroke-linejoin="round"/>
<path d="M67 40C75 32 74 18 63 12C56 19 57 32 62 40Z" fill="#6fae62" stroke="#3f6b4a" stroke-width="3" stroke-linejoin="round"/>
<path d="M33 20L36 32M63 20L60 32" stroke="#3f6b4a" stroke-width="2" stroke-linecap="round"/>
<path d="M48 36C48 28 51 22 57 17" stroke="#3f6b4a" stroke-width="3" stroke-linecap="round" fill="none"/>
<path d="M57 17C62 12 70 13 72 18C67 22 60 23 57 17Z" fill="#8cc47c" stroke="#3f6b4a" stroke-width="2.6" stroke-linejoin="round"/>
<circle cx="38" cy="58" r="5" fill="#29332f"/><circle cx="58" cy="58" r="5" fill="#29332f"/>
<circle cx="39.6" cy="56.2" r="1.7" fill="#FFFFFF"/><circle cx="59.6" cy="56.2" r="1.7" fill="#FFFFFF"/>
<circle cx="30" cy="67" r="4.5" fill="#f2a7a0" opacity="0.8"/><circle cx="66" cy="67" r="4.5" fill="#f2a7a0" opacity="0.8"/>
<path d="M43 67C45.5 71 50.5 71 53 67" stroke="#29332f" stroke-width="2.8" stroke-linecap="round" fill="none"/>'''),
    "cr_yan": color_icon96('''
<ellipse cx="46" cy="62" rx="28" ry="23" fill="#f0a05a" stroke="#9c5426" stroke-width="3"/>
<path d="M40 76C46 70 54 68 62 70C58 78 48 82 40 76Z" fill="#f8d3a8" opacity="0.85"/>
<path d="M24 46L19 20L40 35Z" fill="#e9853f" stroke="#9c5426" stroke-width="3" stroke-linejoin="round"/>
<path d="M68 46L73 20L52 35Z" fill="#e9853f" stroke="#9c5426" stroke-width="3" stroke-linejoin="round"/>
<path d="M25 40L23 27L34 35Z" fill="#f8d3a8" opacity="0.85"/>
<path d="M67 40L69 27L58 35Z" fill="#f8d3a8" opacity="0.85"/>
<path d="M74 66C84 58 88 44 80 36C82 46 78 52 70 56Z" fill="#e9a85b" stroke="#9c5426" stroke-width="2.8" stroke-linejoin="round"/>
<path d="M78 58C82 52 83 46 81 41C80 48 77 52 73 55Z" fill="#f7d27a"/>
<circle cx="37" cy="60" r="4.8" fill="#29332f"/><circle cx="55" cy="60" r="4.8" fill="#29332f"/>
<circle cx="38.5" cy="58.3" r="1.6" fill="#FFFFFF"/><circle cx="56.5" cy="58.3" r="1.6" fill="#FFFFFF"/>
<path d="M43 68L46 71L49 68" stroke="#7a3f1c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
<circle cx="28" cy="68" r="4" fill="#f2a7a0" opacity="0.8"/><circle cx="63" cy="68" r="4" fill="#f2a7a0" opacity="0.8"/>'''),
    "cr_shui": color_icon96('''
<path d="M48 12C64 32 74 44 74 58C74 72 62 82 48 82C34 82 22 72 22 58C22 44 32 32 48 12Z" fill="#7fb9d6" stroke="#35698a" stroke-width="3" stroke-linejoin="round"/>
<ellipse cx="48" cy="66" rx="16" ry="12" fill="#bfe2ee" opacity="0.9"/>
<path d="M32 44C34 38 38 34 43 31" stroke="#d9f0f7" stroke-width="3.2" stroke-linecap="round" fill="none"/>
<circle cx="60" cy="30" r="6" fill="none" stroke="#bfe2ee" stroke-width="2.8"/><circle cx="70" cy="20" r="4" fill="none" stroke="#bfe2ee" stroke-width="2.6"/>
<circle cx="39" cy="58" r="5" fill="#29332f"/><circle cx="57" cy="58" r="5" fill="#29332f"/>
<circle cx="40.6" cy="56.2" r="1.7" fill="#FFFFFF"/><circle cx="58.6" cy="56.2" r="1.7" fill="#FFFFFF"/>
<path d="M44 67C46 70 50 70 52 67" stroke="#29332f" stroke-width="2.8" stroke-linecap="round" fill="none"/>
<circle cx="31" cy="66" r="4" fill="#f2a7a0" opacity="0.7"/><circle cx="65" cy="66" r="4" fill="#f2a7a0" opacity="0.7"/>'''),
    "cr_feng": color_icon96('''
<ellipse cx="44" cy="60" rx="24" ry="21" fill="#a9d6c2" stroke="#3f6f63" stroke-width="3"/>
<path d="M28 56C20 48 18 36 24 28C30 36 34 46 36 56Z" fill="#7fbfa8" stroke="#3f6f63" stroke-width="2.8" stroke-linejoin="round"/>
<circle cx="52" cy="38" r="15" fill="#c2e5d6" stroke="#3f6f63" stroke-width="3"/>
<path d="M62 42L76 46L62 50Z" fill="#e9a85b" stroke="#9c5426" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M48 24C46 16 49 10 54 6M54 23C55 16 59 12 64 10" stroke="#3f6f63" stroke-width="3" stroke-linecap="round" fill="none"/>
<path d="M36 76L31 88L40 84L45 90L49 78Z" fill="#e9a85b" stroke="#9c5426" stroke-width="2.6" stroke-linejoin="round"/>
<circle cx="55" cy="38" r="4.5" fill="#29332f"/><circle cx="56.4" cy="36.4" r="1.6" fill="#FFFFFF"/>
<path d="M47 62C50 66 55 66 58 62" stroke="#3f6f63" stroke-width="2.8" stroke-linecap="round" fill="none"/>'''),
    "cr_dian": color_icon96('''
<circle cx="48" cy="54" r="28" fill="#f3cf62" stroke="#9c7a24" stroke-width="3"/>
<path d="M25 40L15 14L38 28Z" fill="#f3cf62" stroke="#9c7a24" stroke-width="3" stroke-linejoin="round"/>
<path d="M71 40L81 14L58 28Z" fill="#f3cf62" stroke="#9c7a24" stroke-width="3" stroke-linejoin="round"/>
<path d="M27 31L20 19L33 27Z" fill="#fbe6a8"/>
<path d="M69 31L76 19L63 27Z" fill="#fbe6a8"/>
<path d="M48 26L43 17L50 12L54 18" stroke="#9c7a24" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
<circle cx="38" cy="54" r="5" fill="#29332f"/><circle cx="58" cy="54" r="5" fill="#29332f"/>
<circle cx="39.6" cy="52.2" r="1.7" fill="#FFFFFF"/><circle cx="59.6" cy="52.2" r="1.7" fill="#FFFFFF"/>
<circle cx="28" cy="63" r="4.5" fill="#e2604f" opacity="0.85"/><circle cx="68" cy="63" r="4.5" fill="#e2604f" opacity="0.85"/>
<path d="M43 63C45.5 67 50.5 67 53 63" stroke="#29332f" stroke-width="2.8" stroke-linecap="round" fill="none"/>'''),
    "cr_yanzai": color_icon96('''
<path d="M20 80L14 54L26 34L48 24L70 34L82 54L76 80Z" fill="#a8a397" stroke="#5c5a52" stroke-width="3" stroke-linejoin="round"/>
<path d="M26 34C34 24 62 24 70 34C60 42 36 42 26 34Z" fill="#75a868" stroke="#46684a" stroke-width="2.8" stroke-linejoin="round"/>
<path d="M58 50L64 58L60 66" stroke="#5c5a52" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
<circle cx="38" cy="60" r="5" fill="#29332f"/><circle cx="58" cy="60" r="5" fill="#29332f"/>
<circle cx="39.6" cy="58.2" r="1.7" fill="#FFFFFF"/><circle cx="59.6" cy="58.2" r="1.7" fill="#FFFFFF"/>
<path d="M42 70C45 72.5 51 72.5 54 70" stroke="#3a3934" stroke-width="2.8" stroke-linecap="round" fill="none"/>
<circle cx="29" cy="68" r="4" fill="#c9c3b3" opacity="0.7"/><circle cx="67" cy="68" r="4" fill="#c9c3b3" opacity="0.7"/>'''),
    "cr_lian": color_icon96('''
<circle cx="48" cy="58" r="24" fill="#bfe0ea" stroke="#4d7f96" stroke-width="3"/>
<ellipse cx="48" cy="68" rx="14" ry="10" fill="#e6f3f7" opacity="0.9"/>
<path d="M48 10C43 18 43 26 48 32C53 26 53 18 48 10Z" fill="#f6c3d0" stroke="#c47f95" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M48 32C40 28 32 28 26 32C32 38 42 38 48 32Z" fill="#f8d9e2" stroke="#c47f95" stroke-width="2.4" stroke-linejoin="round"/>
<path d="M48 32C56 28 64 28 70 32C64 38 54 38 48 32Z" fill="#f8d9e2" stroke="#c47f95" stroke-width="2.4" stroke-linejoin="round"/>
<circle cx="48" cy="32" r="5.5" fill="#f7d27a" stroke="#c9873f" stroke-width="2.2"/>
<circle cx="39" cy="58" r="5" fill="#29332f"/><circle cx="57" cy="58" r="5" fill="#29332f"/>
<circle cx="40.6" cy="56.2" r="1.7" fill="#FFFFFF"/><circle cx="58.6" cy="56.2" r="1.7" fill="#FFFFFF"/>
<path d="M44 67C46 70 50 70 52 67" stroke="#29332f" stroke-width="2.8" stroke-linecap="round" fill="none"/>
<circle cx="30" cy="66" r="4" fill="#f2a7a0" opacity="0.75"/><circle cx="66" cy="66" r="4" fill="#f2a7a0" opacity="0.75"/>'''),
    "cr_xing": color_icon96('''
<path d="M30 34L26 18L42 28Z" fill="#55688f" stroke="#2b3554" stroke-width="3" stroke-linejoin="round"/>
<path d="M66 34L70 18L54 28Z" fill="#55688f" stroke="#2b3554" stroke-width="3" stroke-linejoin="round"/>
<path d="M22 64C14 62 12 52 18 46C16 36 26 28 36 32C40 22 56 22 60 32C70 28 80 36 78 46C84 52 82 62 74 64C76 76 64 84 48 84C32 84 20 76 22 64Z" fill="#55688f" stroke="#2b3554" stroke-width="3" stroke-linejoin="round"/>
<path d="M48 31.5L50.5 37.4L56.9 37.9L52 42L53.6 48.2L48 44.8L42.4 48.2L44 42L39.1 37.9L45.5 37.4Z" fill="#f7e7a8" stroke="#b9783a" stroke-width="2"/>
<circle cx="38" cy="58" r="5" fill="#29332f"/><circle cx="58" cy="58" r="5" fill="#29332f"/>
<circle cx="39.6" cy="56.2" r="1.7" fill="#FFFFFF"/><circle cx="59.6" cy="56.2" r="1.7" fill="#FFFFFF"/>
<circle cx="29" cy="66" r="4" fill="#f2a7a0" opacity="0.75"/><circle cx="67" cy="66" r="4" fill="#f2a7a0" opacity="0.75"/>
<path d="M44 67C46 70 50 70 52 67" stroke="#29332f" stroke-width="2.8" stroke-linecap="round" fill="none"/>'''),
    "cr_mystery": color_icon96('''
<path d="M48 12C62 12 72 36 72 52C72 68 62 82 48 82C34 82 24 68 24 52C24 36 34 12 48 12Z" fill="#6d7d77" stroke="#39453f" stroke-width="3"/>
<circle cx="38" cy="66" r="5" fill="#596862"/><circle cx="58" cy="72" r="4" fill="#596862"/><circle cx="62" cy="48" r="4.5" fill="#596862"/>
<path d="M40 42C40 33 56 33 56 42C56 49 48 49 48 56" stroke="#f8f6ee" stroke-width="5.5" stroke-linecap="round" fill="none"/>
<circle cx="48" cy="66" r="3.4" fill="#f8f6ee"/>'''),
}


# =====================================================================
# 玩家头像（原创训练家立绘：柔和明暗、渐变与高光，320×320）
# 人物设定：绿林探险帽 + 暖橙围巾 + 森林绿外套的少年训练家（原创）
# =====================================================================
AVATAR = '''<svg xmlns="http://www.w3.org/2000/svg" width="320" height="320" viewBox="0 0 160 160">
<defs>
<radialGradient id="bg" cx="0.26" cy="0.16" r="1.05">
<stop offset="0" stop-color="#576f64"/><stop offset="0.5" stop-color="#33443f"/><stop offset="1" stop-color="#192422"/>
</radialGradient>
<linearGradient id="skin" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffe4c4"/><stop offset="0.58" stop-color="#f8d2aa"/><stop offset="1" stop-color="#e3a97e"/>
</linearGradient>
<radialGradient id="blush" cx="0.5" cy="0.5" r="0.5">
<stop offset="0" stop-color="#f08d88" stop-opacity="0.72"/><stop offset="1" stop-color="#f08d88" stop-opacity="0"/>
</radialGradient>
<linearGradient id="hair" x1="0.2" y1="0" x2="0.8" y2="1">
<stop offset="0" stop-color="#96643f"/><stop offset="0.48" stop-color="#6e452e"/><stop offset="1" stop-color="#40261a"/>
</linearGradient>
<linearGradient id="hairHi" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#cf9a6e"/><stop offset="1" stop-color="#96643f" stop-opacity="0"/>
</linearGradient>
<linearGradient id="cap" x1="0.15" y1="0" x2="0.75" y2="1">
<stop offset="0" stop-color="#86bf9b"/><stop offset="0.5" stop-color="#4e8061"/><stop offset="1" stop-color="#2b5240"/>
</linearGradient>
<linearGradient id="capCream" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#fdf8e6"/><stop offset="0.7" stop-color="#efe4c4"/><stop offset="1" stop-color="#cdbf9c"/>
</linearGradient>
<linearGradient id="brim" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#3d6d54"/><stop offset="1" stop-color="#1f3f31"/>
</linearGradient>
<linearGradient id="scarf" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#fbcb86"/><stop offset="0.42" stop-color="#eda95b"/><stop offset="1" stop-color="#b47134"/>
</linearGradient>
<linearGradient id="jacket" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#5f9071"/><stop offset="0.55" stop-color="#3f6b52"/><stop offset="1" stop-color="#234131"/>
</linearGradient>
<linearGradient id="strap" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="#d19757"/><stop offset="0.5" stop-color="#a46c36"/><stop offset="1" stop-color="#744821"/>
</linearGradient>
</defs>
<rect width="160" height="160" fill="url(#bg)"/>
<circle cx="34" cy="28" r="46" fill="#d6ecdb" opacity="0.07"/>
<circle cx="126" cy="44" r="24" fill="#d6ecdb" opacity="0.05"/>
<!-- 外套肩部 -->
<path d="M4 160C8 134 26 120 50 113L110 113C134 120 152 134 156 160Z" fill="url(#jacket)"/>
<path d="M4 160C7 140 16 128 31 121C24 134 22 148 22 160Z" fill="#000000" opacity="0.22"/>
<path d="M156 160C153 140 144 128 129 121C136 134 138 148 138 160Z" fill="#000000" opacity="0.30"/>
<path d="M50 113C62 128 98 128 110 113L105 124C93 135 67 135 55 124Z" fill="#000000" opacity="0.22"/>
<path d="M36 132C44 125 54 120 64 118" fill="none" stroke="#86b897" stroke-width="2" stroke-linecap="round" opacity="0.5"/>
<path d="M124 132C116 125 108 120 100 118" fill="none" stroke="#2f5543" stroke-width="2" stroke-linecap="round" opacity="0.6"/>
<!-- 内衬衣领 -->
<path d="M67 112L80 132L93 112L87 107H73Z" fill="#f8f5ea"/>
<path d="M80 132V160" stroke="#c7c0aa" stroke-width="2.4"/>
<path d="M71 114L80 132L74 137L64 120Z" fill="#e9e3d1"/>
<path d="M89 114L80 132L86 137L96 120Z" fill="#d8d1ba"/>
<path d="M80 137V160" stroke="#b9b29c" stroke-width="1.2"/>
<!-- 背包肩带 -->
<path d="M104 117C117 127 124 142 126 160H111C109 145 103 132 94 124Z" fill="url(#strap)"/>
<path d="M107 120C117 129 121 143 122 159" fill="none" stroke="#f4ce97" stroke-width="2" opacity="0.55" stroke-linecap="round"/>
<rect x="108.5" y="138" width="11.5" height="7.5" rx="2.2" fill="#f6e9c2" stroke="#744821" stroke-width="1.6"/>
<path d="M113.5 140V143.5" fill="none" stroke="#744821" stroke-width="1.4" stroke-linecap="round"/>
<!-- 脖颈 -->
<path d="M69 94H91V113C86 119 74 119 69 113Z" fill="#e6ae83"/>
<path d="M70 99C74 107 86 107 90 99V113H70Z" fill="#c88d65" opacity="0.62"/>
<!-- 围巾 -->
<path d="M46 103C58 95 102 95 114 103C118 109 116 118 108 122C94 128 66 128 52 122C44 118 42 109 46 103Z" fill="url(#scarf)"/>
<path d="M48 103C60 96 100 96 112 103C102 106 58 106 48 103Z" fill="#ffe6b8" opacity="0.75"/>
<path d="M50 112C64 119 96 119 110 112" fill="none" stroke="#b47134" stroke-width="2.2" opacity="0.65" stroke-linecap="round"/>
<path d="M53 108C68 113 92 113 107 108" fill="none" stroke="#ffd392" stroke-width="2" opacity="0.5" stroke-linecap="round"/>
<path d="M96 121L110 149C108 153 100 155 96 152L86 127Z" fill="url(#scarf)"/>
<path d="M99 125L107 146" fill="none" stroke="#ffe6b8" stroke-width="2.2" opacity="0.6" stroke-linecap="round"/>
<path d="M96 152C100 155 108 153 110 149L106 142C100 145 95 144 92 141Z" fill="#b47134" opacity="0.8"/>
<path d="M90 126L96 133" fill="none" stroke="#8a5426" stroke-width="2" opacity="0.55" stroke-linecap="round"/>
<!-- 后发与侧发（蓬松短发） -->
<path d="M44 56C36 64 34 78 40 92C42 96 46 99 48 92C46 84 48 74 52 66Z" fill="#4a2d20"/>
<path d="M116 56C124 64 126 78 120 92C118 96 114 99 112 92C114 84 112 74 108 66Z" fill="#3c241a"/>
<path d="M39 74C34 80 33 88 36 95C39 91 42 86 44 80Z" fill="#5a3928"/>
<path d="M121 74C126 80 127 88 124 95C121 91 118 86 116 80Z" fill="#4a2d20"/>
<path d="M44 46C42 54 43 64 46 72C48 62 50 54 54 48Z" fill="#5a3928"/>
<path d="M116 46C118 54 117 64 114 72C112 62 110 54 106 48Z" fill="#4a2d20"/>
<!-- 耳朵 -->
<ellipse cx="49" cy="80" rx="5.6" ry="8" fill="#f1be94"/>
<ellipse cx="111" cy="80" rx="5.6" ry="8" fill="#eab68b"/>
<path d="M47 78C49 82 51 83 53 83M113 78C111 82 109 83 107 83" fill="none" stroke="#c88d65" stroke-width="2" stroke-linecap="round"/>
<!-- 脸 -->
<path d="M51 60C51 42 64 31 80 31C96 31 109 42 109 60C109 82 101 98 80 104C59 98 51 82 51 60Z" fill="url(#skin)"/>
<path d="M95 44C104 54 106 70 101 84C97 94 90 100 82 103C96 96 103 81 101 62C100 54 98 48 95 44Z" fill="#d4946a" opacity="0.42"/>
<path d="M64 94C72 101 88 101 96 94C89 104 71 104 64 94Z" fill="#cf8c62" opacity="0.5"/>
<path d="M56 52C62 46 70 43 78 43C68 46 61 52 57 60Z" fill="#f7cfa8" opacity="0.6"/>
<!-- 眉毛 -->
<path d="M58.5 62.5C63 59.6 70 59.6 75 61.6" fill="none" stroke="#5d3b29" stroke-width="3" stroke-linecap="round"/>
<path d="M85 61.6C90 59.6 97 59.6 101.5 62.5" fill="none" stroke="#5d3b29" stroke-width="3" stroke-linecap="round"/>
<!-- 眼睛 -->
<ellipse cx="67" cy="74" rx="7.4" ry="9" fill="#ffffff"/>
<ellipse cx="93" cy="74" rx="7.4" ry="9" fill="#ffffff"/>
<ellipse cx="67.6" cy="74.8" rx="5.5" ry="7.0" fill="#3a2920"/>
<ellipse cx="92.4" cy="74.8" rx="5.5" ry="7.0" fill="#3a2920"/>
<ellipse cx="67.6" cy="77.2" rx="3.7" ry="4.0" fill="#8a5a32" opacity="0.9"/>
<ellipse cx="92.4" cy="77.2" rx="3.7" ry="4.0" fill="#8a5a32" opacity="0.9"/>
<circle cx="69.3" cy="71.8" r="2.5" fill="#ffffff"/>
<circle cx="94.3" cy="71.8" r="2.5" fill="#ffffff"/>
<circle cx="65.2" cy="77.6" r="1.2" fill="#ffffff" opacity="0.85"/>
<circle cx="90.2" cy="77.6" r="1.2" fill="#ffffff" opacity="0.85"/>
<path d="M59.2 70.6C62 68.2 72 68.2 74.8 70.6" fill="none" stroke="#40271c" stroke-width="2.9" stroke-linecap="round"/>
<path d="M100.8 70.6C98 68.2 88 68.2 85.2 70.6" fill="none" stroke="#40271c" stroke-width="2.9" stroke-linecap="round"/>
<!-- 鼻与嘴 -->
<path d="M79 82.5C80.8 84 82.4 84 83.8 82.8" fill="none" stroke="#c98d63" stroke-width="2.2" stroke-linecap="round"/>
<path d="M73.8 91.6C77 95.4 83 95.4 86.2 91.6" fill="none" stroke="#9d5843" stroke-width="2.8" stroke-linecap="round"/>
<path d="M76.6 94.2C79 96.4 81.4 96.4 84 94.4" fill="none" stroke="#e38d7c" stroke-width="1.8" stroke-linecap="round" opacity="0.85"/>
<!-- 腮红 -->
<ellipse cx="59" cy="86" rx="7.4" ry="4.4" fill="url(#blush)"/>
<ellipse cx="101" cy="86" rx="7.4" ry="4.4" fill="url(#blush)"/>
<!-- 刘海（帽檐下的蓬松发束） -->
<path d="M46 42C47 52 51 60 58 66C56 58 58 50 64 44C66 52 72 59 80 63C82 54 86 46 92 42C94 50 99 57 105 62C104 54 107 47 112 42Z" fill="url(#hair)"/>
<path d="M64 44C68 43 74 43 80 44C72 47 66 52 62 58Z" fill="url(#hairHi)" opacity="0.85"/>
<path d="M86 48C90 50 96 54 100 58" fill="none" stroke="#b9845c" stroke-width="2" stroke-linecap="round" opacity="0.7"/>
<path d="M70 50C72 54 75 57 79 59" fill="none" stroke="#4a2d20" stroke-width="1.6" stroke-linecap="round" opacity="0.6"/>
<path d="M57 48C55 54 55 60 56 65" fill="none" stroke="#4a2d20" stroke-width="1.6" stroke-linecap="round" opacity="0.55"/>
<!-- 探险帽（帽冠 + 奶油前片 + 徽章） -->
<path d="M44 40C44 20 59 6 80 6C101 6 116 20 116 40C104 34 56 34 44 40Z" fill="url(#cap)"/>
<path d="M81 6C93 7.5 105 18 111 36.5C103 38.5 93 39.5 83 39.5C83 28 83 15 81 6Z" fill="url(#capCream)"/>
<path d="M85 11C94 15 101 24 105 35" fill="none" stroke="#d9cdaf" stroke-width="1.6" opacity="0.8"/>
<path d="M54 25C62 15 72 10 84 9C74 13 65 20 59 30Z" fill="#c9ecd4" opacity="0.6"/>
<path d="M46 39C56 34 72 32 84 32" fill="none" stroke="#2a5140" stroke-width="1.8" opacity="0.5"/>
<!-- 帽徽：暖橙叶片 + 白点 -->
<path d="M58 31C57.5 24 63 19.5 70 20C70.5 27 65 32 58 31Z" fill="#f2ae58" stroke="#8f5820" stroke-width="1.7"/>
<path d="M60 29C62.5 25.5 65 23.5 68 22.5" fill="none" stroke="#ffdc9a" stroke-width="1.5" stroke-linecap="round"/>
<circle cx="61.5" cy="28.5" r="2.3" fill="#fff8e6"/>
<!-- 帽檐 -->
<path d="M36 40C52 32 108 32 124 40C131 43 127 53 114 52C98 47.5 62 47.5 46 52C33 53 29 43 36 40Z" fill="url(#brim)"/>
<path d="M37 40C53 33 107 33 123 40C112 41.5 48 41.5 37 40Z" fill="#8cc09b" opacity="0.75"/>
<path d="M46 49.5C62 45.5 98 45.5 114 49.5" fill="none" stroke="#183528" stroke-width="2.2" opacity="0.7" stroke-linecap="round"/>
<!-- 轮廓光 -->
<path d="M47 26C53 16 65 9 78 7" fill="none" stroke="#e4f6e8" stroke-width="2.2" stroke-linecap="round" opacity="0.55"/>
<path d="M119 56C125 66 125 80 120 92" fill="none" stroke="#cfe9d6" stroke-width="2" stroke-linecap="round" opacity="0.28"/>
</svg>
'''


def write(rel, content):
    path = os.path.normpath(os.path.join(ROOT, rel))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    return path


def main():
    groups = [
        ("icons/menu", MENU),
        ("icons/system", SYSTEM),
        ("icons/categories", CATEGORIES),
        ("icons/map", MAP),
        ("icons/elements", ELEMENTS),
        ("icons/items", ITEMS),
        ("icons/creatures", CREATURES),
    ]
    total = 0
    for folder, items in groups:
        for name, svg in items.items():
            write(f"{folder}/{name}.svg", svg)
            total += 1
    write("avatar/player.svg", AVATAR)
    total += 1
    print(f"wrote {total} svg files -> {os.path.normpath(ROOT)}")


if __name__ == "__main__":
    main()
