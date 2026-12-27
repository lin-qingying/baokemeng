extends Control
## 圆形 / 圆角图标徽章：统一绘制字形图标、原创 Texture2D 图标，以及带立体感的按键圆片。

const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

var glyph := "":
	set(v):
		glyph = v
		queue_redraw()
var badge_color := Color("4e8061"):
	set(v):
		badge_color = v
		queue_redraw()
var text_color := Color("f8f6ee"):
	set(v):
		text_color = v
		queue_redraw()
var radius_mode := "circle"  # "circle" | "rounded"
var font_size := 0  # 0 = 按尺寸自动
var show_ring := true
var ring_color := Color(1, 1, 1, 0.22)
var ring_width := 2.0
## 轻微底部投影（按键圆片等需要立体感时开启）
var draw_shadow := false
var shadow_color := Color(0.0, 0.0, 0.0, 0.34)
## 顶部高光弧强度 0..1（0 = 关闭）
var top_highlight := 0.0
## 原创图标（Texture2D）：设置后绘制图标代替字形；icon_tint=true 时按 text_color 着色（适合白色线性图标）
var icon: Texture2D = null:
	set(v):
		icon = v
		queue_redraw()
var icon_tint := true
var icon_ratio := 0.58


func _init() -> void:
	custom_minimum_size = Vector2(48, 48)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func configure(p_glyph: String, p_color_name := "primary", p_mode := "circle") -> void:
	glyph = p_glyph
	badge_color = ThemeMgr.color(p_color_name)
	radius_mode = p_mode
	queue_redraw()


func _radius() -> int:
	var m := minf(size.x, size.y)
	if radius_mode == "circle":
		return int(m * 0.5)
	return int(m * 0.30)


func _draw() -> void:
	var w := size.x
	var h := size.y
	var rad := _radius()
	if draw_shadow:
		var sh := StyleBoxFlat.new()
		sh.bg_color = shadow_color
		sh.set_corner_radius_all(rad)
		sh.anti_aliasing = true
		draw_style_box(sh, Rect2(0.0, 2.0, w, h))
	var sb := StyleBoxFlat.new()
	sb.bg_color = badge_color
	sb.anti_aliasing = true
	sb.set_corner_radius_all(rad)
	draw_style_box(sb, Rect2(Vector2.ZERO, size))
	if top_highlight > 0.0:
		var hi := StyleBoxFlat.new()
		hi.bg_color = Color(1.0, 1.0, 1.0, 0.55 * top_highlight)
		hi.set_corner_radius_all(rad)
		hi.anti_aliasing = true
		draw_style_box(hi, Rect2(1.5, 1.5, w - 3.0, h * 0.44))
		var shade := StyleBoxFlat.new()
		shade.bg_color = Color(0.0, 0.0, 0.0, 0.16 * top_highlight)
		shade.set_corner_radius_all(rad)
		shade.anti_aliasing = true
		draw_style_box(shade, Rect2(1.2, h * 0.60, w - 2.4, h * 0.37))
		# 顶部圆弧高光边
		draw_arc(Vector2(w * 0.5, h * 0.5), minf(w, h) * 0.5 - 1.4, PI * 1.08, PI * 1.92, 28, Color(1, 1, 1, 0.55 * top_highlight), 1.6, true)
	if show_ring and radius_mode == "circle" and ring_width > 0.0:
		var c := size * 0.5
		draw_arc(c, min(w, h) * 0.5 - ring_width * 0.5, 0.0, TAU, 48, ring_color, ring_width, true)
	if icon != null:
		var isz: float = minf(w, h) * icon_ratio
		var dst := Rect2((w - isz) * 0.5, (h - isz) * 0.5, isz, isz)
		draw_texture_rect(icon, dst, false, text_color if icon_tint else Color(1, 1, 1, 1))
	elif glyph != "":
		var font := get_theme_default_font()
		if font == null:
			return
		var fs := font_size if font_size > 0 else int(min(w, h) * 0.46)
		var ts := font.get_string_size(glyph, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
		# 垂直居中基线：baseline = (h + ascent - descent) / 2
		var baseline := (h + font.get_ascent(fs) - font.get_descent(fs)) * 0.5
		var pos := Vector2((w - ts.x) * 0.5, baseline)
		draw_string(font, pos, glyph, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, text_color)
