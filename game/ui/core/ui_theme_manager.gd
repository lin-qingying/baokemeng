extends RefCounted
## 全局 UI 主题（自然幻想风格 Natural Fantasy UI）
## 颜色、字号、字体、圆角与控件样式统一在这里生成 Godot Theme，不散落在各界面脚本里。
## 视觉规范：森林绿 + 浅米色纸质面板 + 天空蓝 / 暖橙辅助色；柔和圆角、细线、淡入缩放动画。

const COLORS := {
	"hud_ink": Color("101119"),
	"hud_white": Color("fffdf7"),
	"hud_gold": Color("ffe294"),
	"primary": Color("4e8061"),
	"primary_dark": Color("3a6349"),
	"primary_soft": Color("e3efe6"),
	"secondary": Color("82b9a0"),
	"accent": Color("e9a85b"),
	"accent_dark": Color("b9783a"),
	"accent_soft": Color("fdf1e0"),
	"background": Color("202b2a"),
	"panel": Color("f4f0e5"),
	"panel_alt": Color("eae4d3"),
	"panel_light": Color("fbf8ef"),
	"line": Color("d8d0bc"),
	"ink": Color("29332f"),
	"ink_soft": Color("5c6b62"),
	"ink_faint": Color("8a968d"),
	"cream": Color("f8f6ee"),
	"danger": Color("d86b61"),
	"success": Color("75b77c"),
	"sky": Color("6fa8c9"),
}

const FONT_FAMILY := [
	"Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans SC",
	"Source Han Sans SC", "WenQuanYi Micro Hei", "sans-serif",
]

## 设计基准 1920x1080 下的字号 / 尺寸规范
const SIZES := {
	"title": 34,
	"heading": 24,
	"body": 20,
	"small": 16,
	"avatar": 64,
	"menu_icon": 48,
	"minimap": 180,
	"button_large": 52,
	"button_normal": 42,
	"radius_panel": 20,
	"radius_card": 14,
	"gap": 16,
}

static var _theme_cache: Theme = null
static var _font_cache: Dictionary = {}


static func color(color_name: String) -> Color:
	if COLORS.has(color_name):
		return COLORS[color_name]
	return COLORS["ink"]


static func font(weight: int) -> SystemFont:
	if _font_cache.has(weight):
		return _font_cache[weight]
	var f := SystemFont.new()
	f.font_names = PackedStringArray(FONT_FAMILY)
	f.font_weight = weight
	_font_cache[weight] = f
	return f


static func sb(bg: Color, radius := 12, border := 0, border_color := Color.TRANSPARENT, pad := Vector4(16, 16, 16, 16), shadow := 0, shadow_alpha := 0.18, shadow_color := Color.BLACK) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.set_corner_radius_all(radius)
	s.anti_aliasing = true
	if border > 0:
		s.set_border_width_all(border)
		s.border_color = border_color
	s.content_margin_left = pad.x
	s.content_margin_top = pad.y
	s.content_margin_right = pad.z
	s.content_margin_bottom = pad.w
	if shadow > 0:
		s.shadow_size = shadow
		s.shadow_offset = Vector2(0, max(2, shadow * 0.35))
		s.shadow_color = Color(shadow_color, shadow_alpha)
	return s


## 左侧信息条只在末端淡出。绘制范围向右延伸，保证最后一列正文仍有足够对比度。
static func hud_fade(tint: Color, fade_start: float, extension: float) -> StyleBoxTexture:
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, fade_start, lerpf(fade_start, 1.0, 0.55), 1.0])
	gradient.colors = PackedColorArray([
		tint, Color(tint, tint.a * 0.91), Color(tint, tint.a * 0.53), Color(tint, 0.0)
	])
	var tex := GradientTexture2D.new()
	tex.width = 256
	tex.height = 2
	tex.gradient = gradient
	var strip := StyleBoxTexture.new()
	strip.texture = tex
	strip.expand_margin_right = extension
	return strip


static func build_theme() -> Theme:
	if _theme_cache != null:
		return _theme_cache
	var th := Theme.new()
	var f_reg := font(500)
	var f_bold := font(700)
	th.default_font = f_reg
	th.default_font_size = int(SIZES["body"])

	_build_labels(th, f_reg, f_bold)
	_build_panels(th)
	_build_buttons(th, f_reg, f_bold)
	_build_misc(th)
	_theme_cache = th
	return th


static func _var(th: Theme, name: String, base: String) -> void:
	th.set_type_variation(name, base)


static func _build_labels(th: Theme, f_reg: SystemFont, f_bold: SystemFont) -> void:
	var ink: Color = COLORS["ink"]
	var soft: Color = COLORS["ink_soft"]
	var cream: Color = COLORS["cream"]
	var outline_col := Color(0.05, 0.085, 0.075, 0.82)
	th.set_font("font", "Label", f_reg)
	th.set_font_size("font_size", "Label", int(SIZES["body"]))
	th.set_color("font_color", "Label", ink)

	_var(th, "TitleLabel", "Label")
	th.set_font("font", "TitleLabel", f_bold)
	th.set_font_size("font_size", "TitleLabel", int(SIZES["title"]))
	th.set_color("font_color", "TitleLabel", ink)

	_var(th, "HeadingLabel", "Label")
	th.set_font("font", "HeadingLabel", f_bold)
	th.set_font_size("font_size", "HeadingLabel", int(SIZES["heading"]))
	th.set_color("font_color", "HeadingLabel", ink)

	_var(th, "BodyLabel", "Label")
	th.set_font("font", "BodyLabel", f_reg)
	th.set_font_size("font_size", "BodyLabel", int(SIZES["body"]))
	th.set_color("font_color", "BodyLabel", ink)

	_var(th, "SmallLabel", "Label")
	th.set_font("font", "SmallLabel", f_reg)
	th.set_font_size("font_size", "SmallLabel", int(SIZES["small"]))
	th.set_color("font_color", "SmallLabel", soft)

	_var(th, "SmallBoldLabel", "Label")
	th.set_font("font", "SmallBoldLabel", f_bold)
	th.set_font_size("font_size", "SmallBoldLabel", int(SIZES["small"]))
	th.set_color("font_color", "SmallBoldLabel", COLORS["primary_dark"])

	_var(th, "AccentLabel", "Label")
	th.set_font("font", "AccentLabel", f_bold)
	th.set_font_size("font_size", "AccentLabel", 18)
	th.set_color("font_color", "AccentLabel", COLORS["accent_dark"])

	# ---- HUD 悬浮文字：白字 + 深色描边，直接叠在场景上也能看清 ----
	_var(th, "HudTitleLabel", "Label")
	th.set_font("font", "HudTitleLabel", f_bold)
	th.set_font_size("font_size", "HudTitleLabel", int(SIZES["heading"]))
	th.set_color("font_color", "HudTitleLabel", COLORS["hud_white"])
	th.set_color("font_outline_color", "HudTitleLabel", outline_col)
	th.set_constant("outline_size", "HudTitleLabel", 3)

	_var(th, "HudLabel", "Label")
	th.set_font("font", "HudLabel", f_reg)
	th.set_font_size("font_size", "HudLabel", int(SIZES["body"]))
	th.set_color("font_color", "HudLabel", COLORS["hud_white"])
	th.set_color("font_outline_color", "HudLabel", outline_col)
	th.set_constant("outline_size", "HudLabel", 2)

	_var(th, "HudSmallLabel", "Label")
	th.set_font("font", "HudSmallLabel", f_reg)
	th.set_font_size("font_size", "HudSmallLabel", int(SIZES["small"]))
	th.set_color("font_color", "HudSmallLabel", Color(cream, 0.92))
	th.set_color("font_outline_color", "HudSmallLabel", outline_col)
	th.set_constant("outline_size", "HudSmallLabel", 4)

	_var(th, "HudAccentLabel", "Label")
	th.set_font("font", "HudAccentLabel", f_bold)
	th.set_font_size("font_size", "HudAccentLabel", int(SIZES["body"]))
	th.set_color("font_color", "HudAccentLabel", COLORS["accent"])
	th.set_color("font_outline_color", "HudAccentLabel", outline_col)
	th.set_constant("outline_size", "HudAccentLabel", 5)

	_var(th, "HudQuestTitle", "Label")
	th.set_font("font", "HudQuestTitle", f_bold)
	th.set_font_size("font_size", "HudQuestTitle", 25)
	th.set_color("font_color", "HudQuestTitle", COLORS["hud_gold"])
	th.set_color("font_outline_color", "HudQuestTitle", outline_col)
	th.set_constant("outline_size", "HudQuestTitle", 2)

	# 右上菜单栏：白色图标 + 白色文字（仅描边，无底框）
	_var(th, "HudIconGlyph", "Label")
	th.set_font("font", "HudIconGlyph", f_bold)
	th.set_font_size("font_size", "HudIconGlyph", 29)
	th.set_color("font_color", "HudIconGlyph", cream)
	th.set_color("font_outline_color", "HudIconGlyph", Color(0.05, 0.085, 0.075, 0.7))
	th.set_constant("outline_size", "HudIconGlyph", 6)

	_var(th, "HudIconText", "Label")
	th.set_font("font", "HudIconText", f_bold)
	th.set_font_size("font_size", "HudIconText", 16)
	th.set_color("font_color", "HudIconText", COLORS["hud_white"])
	th.set_color("font_outline_color", "HudIconText", Color(COLORS["hud_ink"], 0.94))
	th.set_constant("outline_size", "HudIconText", 5)
	th.set_color("font_shadow_color", "HudIconText", Color(COLORS["hud_ink"], 0.67))
	th.set_constant("shadow_offset_x", "HudIconText", 0)
	th.set_constant("shadow_offset_y", "HudIconText", 2)
	th.set_constant("shadow_outline_size", "HudIconText", 3)

	_var(th, "KeycapLabel", "Label")
	th.set_font("font", "KeycapLabel", f_bold)
	th.set_font_size("font_size", "KeycapLabel", 15)
	th.set_color("font_color", "KeycapLabel", ink)

	# 深色胶囊里的浅色按键圆片（A / Z / Y …）
	_var(th, "HudKeyLabel", "Label")
	th.set_font("font", "HudKeyLabel", f_bold)
	th.set_font_size("font_size", "HudKeyLabel", 14)
	th.set_color("font_color", "HudKeyLabel", COLORS["background"])

	_var(th, "HudKeycapLabel", "Label")
	th.set_font("font", "HudKeycapLabel", f_bold)
	th.set_font_size("font_size", "HudKeycapLabel", 15)
	th.set_color("font_color", "HudKeycapLabel", cream)


static func _build_panels(th: Theme) -> void:
	var ink: Color = COLORS["ink"]
	var cream: Color = COLORS["cream"]
	var paper := sb(COLORS["panel"], int(SIZES["radius_panel"]), 0, Color.TRANSPARENT, Vector4(28, 26, 28, 26), 24, 0.22)
	th.set_stylebox("panel", "PanelContainer", paper)

	_var(th, "PaperPanel", "PanelContainer")
	th.set_stylebox("panel", "PaperPanel", paper)

	_var(th, "Card", "PanelContainer")
	th.set_stylebox("panel", "Card", sb(COLORS["panel_light"], int(SIZES["radius_card"]), 1, COLORS["line"], Vector4(18, 16, 18, 16), 6, 0.10))

	_var(th, "QuestPanel", "PanelContainer")
	th.set_stylebox("panel", "QuestPanel", sb(COLORS["panel_light"], 16, 1, COLORS["line"], Vector4(16, 14, 16, 16), 12, 0.20))

	_var(th, "HudPanel", "PanelContainer")
	th.set_stylebox("panel", "HudPanel", sb(Color(COLORS["background"], 0.82), 16, 1, Color(cream, 0.14), Vector4(12, 12, 12, 12), 14, 0.30))

	# 探索 HUD 胶囊共用中性深色底，留白由各行的内容容器管理。
	_var(th, "HudPill", "PanelContainer")
	th.set_stylebox("panel", "HudPill", sb(Color(COLORS["background"], 0.70), 20, 1, Color(cream, 0.12), Vector4(10, 6, 16, 6), 8, 0.24))

	_var(th, "HudHintPill", "PanelContainer")
	th.set_stylebox("panel", "HudHintPill", sb(Color(COLORS["hud_ink"], 0.78), 25, 0, Color.TRANSPARENT, Vector4.ZERO))

	# 小地图下方地区 / 时间胶囊（高 34、圆角 17）
	_var(th, "HudMiniPill", "PanelContainer")
	th.set_stylebox("panel", "HudMiniPill", sb(Color(COLORS["hud_ink"], 0.78), 18, 0, Color.TRANSPARENT, Vector4.ZERO))

	# 底部居中交互提示胶囊
	_var(th, "HudPromptPill", "PanelContainer")
	th.set_stylebox("panel", "HudPromptPill", sb(Color(COLORS["hud_ink"], 0.78), 25, 0, Color.TRANSPARENT, Vector4.ZERO))

	# 左上玩家状态（Lv + HP 条）背后的半透明衬底
	_var(th, "HudStatusStrip", "PanelContainer")
	th.set_stylebox("panel", "HudStatusStrip", hud_fade(Color(COLORS["hud_ink"], 0.76), 0.48, 28.0))

	_var(th, "StripTransparentPanel", "PanelContainer")
	th.set_stylebox("panel", "StripTransparentPanel", sb(Color(1, 1, 1, 0), 0, 0, Color.TRANSPARENT, Vector4(0, 0, 0, 0)))

	# 任务栏底色和说明行的浅色底纹独立渐隐。
	_var(th, "QuestBoxPanel", "PanelContainer")
	th.set_stylebox("panel", "QuestBoxPanel", hud_fade(Color(COLORS["hud_ink"], 0.86), 0.69, 82.0))
	_var(th, "HudQuestDetail", "PanelContainer")
	th.set_stylebox("panel", "HudQuestDetail", hud_fade(Color(1, 1, 1, 0.10), 0.69, 82.0))

	_var(th, "QuestHudPanel", "PanelContainer")
	th.set_stylebox("panel", "QuestHudPanel", sb(Color(COLORS["background"], 0.60), 14, 1, Color(cream, 0.10), Vector4(0, 0, 0, 0), 12, 0.24))

	_var(th, "QuestAccentBar", "Panel")
	var qbar := sb(COLORS["accent"], 0, 0, Color.TRANSPARENT, Vector4(0, 0, 0, 0))
	qbar.corner_radius_top_left = 14
	qbar.corner_radius_bottom_left = 14
	qbar.corner_radius_top_right = 0
	qbar.corner_radius_bottom_right = 0
	th.set_stylebox("panel", "QuestAccentBar", qbar)

	_var(th, "HudKeyPill", "PanelContainer")
	th.set_stylebox("panel", "HudKeyPill", sb(cream, 13, 0, Color.TRANSPARENT, Vector4(9, 1, 9, 1)))

	_var(th, "ToastPanel", "PanelContainer")
	th.set_stylebox("panel", "ToastPanel", sb(Color(COLORS["background"], 0.94), 12, 1, Color(COLORS["accent"], 0.55), Vector4(14, 10, 18, 10), 14, 0.32))

	_var(th, "KeycapPanel", "PanelContainer")
	th.set_stylebox("panel", "KeycapPanel", sb(Color(ink, 0.08), 6, 1, Color(ink, 0.22), Vector4(9, 2, 9, 2)))

	_var(th, "HudKeycapPanel", "PanelContainer")
	th.set_stylebox("panel", "HudKeycapPanel", sb(Color(cream, 0.14), 6, 1, Color(cream, 0.32), Vector4(9, 2, 9, 2)))


static func _button_colors(th: Theme, base: String, normal: Color, hover: Color, pressed: Color, focus: Color, disabled: Color) -> void:
	th.set_color("font_color", base, normal)
	th.set_color("font_hover_color", base, hover)
	th.set_color("font_pressed_color", base, pressed)
	th.set_color("font_hover_pressed_color", base, pressed)
	th.set_color("font_focus_color", base, focus)
	th.set_color("font_disabled_color", base, disabled)


static func _build_buttons(th: Theme, f_reg: SystemFont, f_bold: SystemFont) -> void:
	var ink: Color = COLORS["ink"]
	var paper: Color = COLORS["panel_light"]
	var line: Color = COLORS["line"]
	var accent: Color = COLORS["accent"]
	var cream: Color = COLORS["cream"]
	var primary: Color = COLORS["primary"]
	var pad := Vector4(20, 9, 20, 9)

	# ---- 普通按钮（纸质） ----
	th.set_font("font", "Button", f_reg)
	th.set_font_size("font_size", "Button", int(SIZES["body"]))
	th.set_stylebox("normal", "Button", sb(paper, 12, 1, line, pad, 3, 0.08))
	th.set_stylebox("hover", "Button", sb(Color.WHITE, 12, 1, COLORS["secondary"], pad, 6, 0.14))
	th.set_stylebox("pressed", "Button", sb(COLORS["panel_alt"], 12, 1, COLORS["primary"], pad))
	th.set_stylebox("focus", "Button", sb(Color.WHITE, 12, 2, accent, pad, 10, 0.32, accent))
	th.set_stylebox("disabled", "Button", sb(COLORS["panel_alt"], 12, 1, Color(line, 0.7), pad))
	_button_colors(th, "Button", ink, ink, ink, ink, COLORS["ink_faint"])

	# ---- 主按钮（森林绿） ----
	_var(th, "PrimaryButton", "Button")
	th.set_font("font", "PrimaryButton", f_bold)
	th.set_font_size("font_size", "PrimaryButton", int(SIZES["body"]))
	var ppad := Vector4(24, 10, 24, 10)
	th.set_stylebox("normal", "PrimaryButton", sb(primary, 12, 1, COLORS["primary_dark"], ppad, 6, 0.22, primary))
	th.set_stylebox("hover", "PrimaryButton", sb(Color("5c9372"), 12, 1, primary, ppad, 8, 0.26, primary))
	th.set_stylebox("pressed", "PrimaryButton", sb(COLORS["primary_dark"], 12, 1, COLORS["primary_dark"], ppad))
	th.set_stylebox("focus", "PrimaryButton", sb(primary, 12, 2, accent, ppad, 12, 0.42, accent))
	th.set_stylebox("disabled", "PrimaryButton", sb(COLORS["panel_alt"], 12, 1, Color(line, 0.7), ppad))
	_button_colors(th, "PrimaryButton", cream, cream, Color(cream, 0.94), cream, COLORS["ink_faint"])

	# ---- 幽灵按钮（浅色底上的次要操作） ----
	_var(th, "GhostButton", "Button")
	th.set_font("font", "GhostButton", f_reg)
	th.set_font_size("font_size", "GhostButton", 18)
	var gpad := Vector4(16, 7, 16, 7)
	th.set_stylebox("normal", "GhostButton", sb(Color(1, 1, 1, 0.0), 10, 1, Color(line, 0.9), gpad))
	th.set_stylebox("hover", "GhostButton", sb(Color(1, 1, 1, 0.65), 10, 1, COLORS["secondary"], gpad))
	th.set_stylebox("pressed", "GhostButton", sb(COLORS["panel_alt"], 10, 1, COLORS["primary"], gpad))
	th.set_stylebox("focus", "GhostButton", sb(Color(1, 1, 1, 0.9), 10, 2, accent, gpad, 8, 0.28, accent))
	th.set_stylebox("disabled", "GhostButton", sb(Color(1, 1, 1, 0.0), 10, 1, Color(line, 0.5), gpad))
	_button_colors(th, "GhostButton", COLORS["ink_soft"], ink, ink, ink, COLORS["ink_faint"])

	# ---- 小图标按钮（折叠箭头等） ----
	_var(th, "FlatButton", "Button")
	th.set_font("font", "FlatButton", f_bold)
	th.set_font_size("font_size", "FlatButton", 16)
	var fpad := Vector4(8, 3, 8, 3)
	th.set_stylebox("normal", "FlatButton", sb(Color(1, 1, 1, 0.0), 8, 1, Color(line, 0.0), fpad))
	th.set_stylebox("hover", "FlatButton", sb(Color(ink, 0.08), 8, 1, Color(line, 0.6), fpad))
	th.set_stylebox("pressed", "FlatButton", sb(Color(ink, 0.14), 8, 1, Color(line, 0.6), fpad))
	th.set_stylebox("focus", "FlatButton", sb(Color.WHITE, 8, 2, accent, fpad))
	_button_colors(th, "FlatButton", COLORS["ink_soft"], ink, ink, ink, COLORS["ink_faint"])

	# ---- HUD 按钮（半透明深色） ----
	_var(th, "HudButton", "Button")
	th.set_font("font", "HudButton", f_reg)
	th.set_font_size("font_size", "HudButton", int(SIZES["small"]))
	var hpad := Vector4(8, 8, 8, 8)
	th.set_stylebox("normal", "HudButton", sb(Color(COLORS["background"], 0.80), 14, 1, Color(cream, 0.14), hpad, 8, 0.24))
	th.set_stylebox("hover", "HudButton", sb(Color(0.16, 0.23, 0.21, 0.92), 14, 1, Color(COLORS["secondary"], 0.85), hpad, 10, 0.28))
	th.set_stylebox("pressed", "HudButton", sb(Color(0.12, 0.18, 0.17, 0.96), 14, 1, COLORS["primary"], hpad))
	th.set_stylebox("focus", "HudButton", sb(Color(0.16, 0.23, 0.21, 0.96), 14, 2, accent, hpad, 12, 0.40, accent))
	th.set_stylebox("disabled", "HudButton", sb(Color(COLORS["background"], 0.5), 14, 1, Color(cream, 0.08), hpad))
	_button_colors(th, "HudButton", cream, cream, cream, cream, Color(cream, 0.35))

	# ---- HUD 图标按钮（参考图风格：无底框，仅图标 + 文字，悬停/聚焦时浮出深色圆角底） ----
	_var(th, "HudIconButton", "Button")
	th.set_stylebox("normal", "HudIconButton", sb(Color(1, 1, 1, 0.0), 16, 0, Color.TRANSPARENT, Vector4(4, 6, 4, 6)))
	th.set_stylebox("hover", "HudIconButton", sb(Color(COLORS["background"], 0.34), 30, 1, Color(cream, 0.14), Vector4(4, 6, 4, 6), 8, 0.22))
	th.set_stylebox("pressed", "HudIconButton", sb(Color(COLORS["background"], 0.72), 16, 1, Color(cream, 0.22), Vector4(4, 6, 4, 6)))
	th.set_stylebox("focus", "HudIconButton", sb(Color(COLORS["background"], 0.70), 16, 2, accent, Vector4(4, 6, 4, 6), 10, 0.32, accent))
	_button_colors(th, "HudIconButton", cream, cream, cream, cream, Color(cream, 0.35))

	# ---- 主菜单大磁贴 ----
	_var(th, "TileButton", "Button")
	th.set_stylebox("normal", "TileButton", sb(paper, 18, 1, line, Vector4(24, 22, 24, 22), 4, 0.10))
	th.set_stylebox("hover", "TileButton", sb(Color.WHITE, 18, 1, COLORS["secondary"], Vector4(24, 22, 24, 22), 10, 0.18))
	th.set_stylebox("pressed", "TileButton", sb(COLORS["panel_alt"], 18, 1, COLORS["primary"], Vector4(24, 22, 24, 22)))
	th.set_stylebox("focus", "TileButton", sb(Color.WHITE, 18, 2, accent, Vector4(24, 22, 24, 22), 16, 0.34, accent))
	_button_colors(th, "TileButton", ink, ink, ink, ink, COLORS["ink_faint"])

	# ---- 列表行 ----
	_var(th, "RowButton", "Button")
	th.set_font("font", "RowButton", f_reg)
	th.set_font_size("font_size", "RowButton", 19)
	th.set_stylebox("normal", "RowButton", sb(Color(1, 1, 1, 0.55), 12, 1, Color(line, 0.85), Vector4(14, 10, 14, 10)))
	th.set_stylebox("hover", "RowButton", sb(Color.WHITE, 12, 1, COLORS["secondary"], Vector4(14, 10, 14, 10)))
	th.set_stylebox("pressed", "RowButton", sb(COLORS["primary_soft"], 12, 1, Color(COLORS["primary"], 0.55), Vector4(14, 10, 14, 10)))
	th.set_stylebox("focus", "RowButton", sb(Color.WHITE, 12, 2, accent, Vector4(14, 10, 14, 10), 8, 0.28, accent))
	th.set_stylebox("disabled", "RowButton", sb(Color(1, 1, 1, 0.35), 12, 1, Color(line, 0.6), Vector4(14, 10, 14, 10)))
	_button_colors(th, "RowButton", ink, ink, COLORS["primary_dark"], ink, COLORS["ink_faint"])

	# ---- 左侧分类导航（拨动式） ----
	_var(th, "SideButton", "Button")
	th.set_font("font", "SideButton", f_reg)
	th.set_font_size("font_size", "SideButton", 19)
	var spad := Vector4(16, 10, 16, 10)
	th.set_stylebox("normal", "SideButton", sb(Color(1, 1, 1, 0.0), 10, 1, Color(line, 0.0), spad))
	th.set_stylebox("hover", "SideButton", sb(Color(1, 1, 1, 0.55), 10, 1, Color(line, 0.6), spad))
	th.set_stylebox("pressed", "SideButton", sb(COLORS["primary_soft"], 10, 1, Color(COLORS["primary"], 0.5), spad))
	th.set_stylebox("focus", "SideButton", sb(Color.WHITE, 10, 2, accent, spad, 8, 0.26, accent))
	_button_colors(th, "SideButton", COLORS["ink_soft"], ink, COLORS["primary_dark"], ink, COLORS["ink_faint"])

	# ---- 物品 / 图鉴格子 ----
	_var(th, "SlotButton", "Button")
	th.set_stylebox("normal", "SlotButton", sb(paper, 14, 1, line, Vector4(10, 10, 10, 10), 3, 0.06))
	th.set_stylebox("hover", "SlotButton", sb(Color.WHITE, 14, 1, COLORS["secondary"], Vector4(10, 10, 10, 10), 6, 0.12))
	th.set_stylebox("pressed", "SlotButton", sb(COLORS["primary_soft"], 14, 1, COLORS["primary"], Vector4(10, 10, 10, 10)))
	th.set_stylebox("focus", "SlotButton", sb(Color.WHITE, 14, 2, accent, Vector4(10, 10, 10, 10), 10, 0.30, accent))
	th.set_stylebox("disabled", "SlotButton", sb(COLORS["panel_alt"], 14, 1, Color(line, 0.6), Vector4(10, 10, 10, 10)))
	_button_colors(th, "SlotButton", ink, ink, ink, ink, COLORS["ink_faint"])


static func _build_misc(th: Theme) -> void:
	var line := StyleBoxLine.new()
	line.color = Color(COLORS["line"], 0.9)
	line.thickness = 1
	th.set_stylebox("separator", "HSeparator", line)
	var vline := StyleBoxLine.new()
	vline.color = Color(COLORS["line"], 0.9)
	vline.thickness = 1
	vline.vertical = true
	th.set_stylebox("separator", "VSeparator", vline)
	th.set_constant("separation", "HSeparator", 2)
	th.set_constant("separation", "VSeparator", 2)

	# 滚动条
	var bar_w := Vector4(5, 0, 5, 0)
	th.set_stylebox("scroll", "VScrollBar", sb(Color(0, 0, 0, 0), 5, 0, Color.TRANSPARENT, bar_w))
	th.set_stylebox("grabber", "VScrollBar", sb(Color(COLORS["ink"], 0.24), 5, 0, Color.TRANSPARENT, bar_w))
	th.set_stylebox("grabber_highlight", "VScrollBar", sb(Color(COLORS["ink"], 0.42), 5, 0, Color.TRANSPARENT, bar_w))
	th.set_stylebox("grabber_pressed", "VScrollBar", sb(Color(COLORS["primary"], 0.7), 5, 0, Color.TRANSPARENT, bar_w))
