extends Control
## 圆角进度条（HP / 经验 / 探索度）。只负责显示，不计算业务数值。

const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

var value := 0.0:
	set(v):
		value = v
		queue_redraw()
var max_value := 1.0:
	set(v):
		max_value = maxf(v, 0.0001)
		queue_redraw()
var text := "":
	set(v):
		text = v
		queue_redraw()
var bg_color := Color(0.0, 0.0, 0.0, 0.34)
var fill_color := Color("4e8061")
var low_color := Color("d86b61")
var mid_color := Color("e9a85b")
var color_by_threshold := true
var low_threshold := 0.25
var mid_threshold := 0.5
var show_text := true
var text_color := Color("f8f6ee")
var text_font_size := 15
var smooth := true
var show_border := true
var border_color := Color(0.04, 0.07, 0.06, 0.55)
var border_width := 1.0
var glossy := false
var text_bold := true
## HUD 质感选项：亮色渐变（顶部提亮 / 底部压暗）、内阴影、外描边（如亮绿 HP 条）
var gradient_fill := false
var inner_shadow := false
var outer_border_color := Color(0.0, 0.0, 0.0, 0.0)
var outer_border_width := 0.0

var _shown := 0.0
var _ready_done := false


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(120, 18)


func _ready() -> void:
	_ready_done = true
	if smooth:
		_shown = ratio()
		set_process(true)
	else:
		_shown = ratio()
		set_process(false)


func set_values(v: float, m: float) -> void:
	max_value = m
	value = v
	if not smooth or not _ready_done:
		_shown = ratio()
		queue_redraw()


func ratio() -> float:
	return clampf(value / maxf(0.0001, max_value), 0.0, 1.0)


func _process(delta: float) -> void:
	var target := ratio()
	if absf(_shown - target) <= 0.002:
		if _shown != target:
			_shown = target
			queue_redraw()
		return
	_shown = lerpf(_shown, target, clampf(delta * 10.0, 0.0, 1.0))
	queue_redraw()


## 按胶囊边界插值渐变。进度不足一个左端圆角时只绘制对应圆弓，
## 既保留真实进度，也不会在极低血量时超出轨道边缘。
func _draw_gradient_fill(width: float, tint: Color) -> void:
	var r := size.y * 0.5
	var points := PackedVector2Array()
	var arc := acos(clampf(1.0 - width / r, 0.0, 1.0))
	for i in range(17):
		var angle := PI + arc * (i / 8.0 - 1.0)
		points.append(Vector2(r, r) + Vector2.from_angle(angle) * r)
	if width > r:
		var cap := minf(r, width - r)
		var center := Vector2(width - cap, r)
		# 两侧弧线相接时共用端点。
		var skip := 1 if width <= size.y else 0
		for i in range(skip, 17 - skip):
			var angle := PI * (i / 16.0 - 0.5)
			points.append(center + Vector2.from_angle(angle) * Vector2(cap, r))
	var colors := PackedColorArray()
	for point in points:
		colors.append(tint.lightened(0.39).lerp(tint.darkened(0.18), point.y / size.y))
	draw_polygon(points, colors)
	points.append(points[0])
	colors.append(colors[0])
	draw_polyline_colors(points, colors, 1.0, true)


func _draw() -> void:
	var r := maxf(2.0, size.y * 0.5)
	if outer_border_width > 0.0:
		var outer := StyleBoxFlat.new()
		outer.bg_color = Color(0, 0, 0, 0)
		outer.set_corner_radius_all(int(r + outer_border_width))
		outer.set_border_width_all(int(ceil(outer_border_width)))
		outer.border_color = outer_border_color
		outer.anti_aliasing = true
		var ow := outer_border_width
		draw_style_box(outer, Rect2(-ow, -ow, size.x + ow * 2.0, size.y + ow * 2.0))
	var bg := StyleBoxFlat.new()
	bg.bg_color = bg_color
	bg.set_corner_radius_all(int(r))
	bg.anti_aliasing = true
	draw_style_box(bg, Rect2(Vector2.ZERO, size))

	var shown := clampf(_shown, 0.0, 1.0)
	if shown > 0.001:
		var fw := size.x * shown
		var col := fill_color
		if color_by_threshold:
			var rt := ratio()
			if rt <= low_threshold:
				col = low_color
			elif rt <= mid_threshold:
				col = mid_color
		if gradient_fill:
			_draw_gradient_fill(fw, col)
		else:
			fw = minf(size.x, maxf(size.y, fw))
			var fill := StyleBoxFlat.new()
			fill.bg_color = col
			fill.set_corner_radius_all(int(r))
			fill.anti_aliasing = true
			draw_style_box(fill, Rect2(Vector2.ZERO, Vector2(fw, size.y)))
		if glossy and fw > 10.0:
			var hi := StyleBoxFlat.new()
			hi.bg_color = Color(1, 1, 1, 0.34 if gradient_fill else 0.22)
			hi.set_corner_radius_all(int(maxf(3.0, r * 0.62)))
			hi.anti_aliasing = true
			draw_style_box(hi, Rect2(size.y * 0.24, size.y * 0.13, fw - size.y * 0.48, size.y * 0.32))
		if inner_shadow and fw > 2.0:
			var isn := StyleBoxFlat.new()
			isn.bg_color = Color(0, 0, 0, 0)
			isn.set_corner_radius_all(int(r))
			isn.set_border_width_all(int(maxf(3.0, size.y * 0.11)))
			isn.border_color = Color(0.05, 0.14, 0.06, 0.26)
			isn.anti_aliasing = true
			draw_style_box(isn, Rect2(1.0, 1.0, fw - 2.0, size.y - 2.0))

	if show_border:
		var border := StyleBoxFlat.new()
		border.bg_color = Color(0, 0, 0, 0)
		border.set_corner_radius_all(int(r))
		var bw := int(maxf(1.0, round(border_width)))
		border.set_border_width_all(bw)
		border.border_color = border_color
		border.anti_aliasing = true
		draw_style_box(border, Rect2(Vector2.ZERO, size))

	if show_text and text != "":
		var font: Font = ThemeMgr.font(700) if text_bold else get_theme_default_font()
		if font != null:
			var fs := text_font_size
			var baseline := (size.y + font.get_ascent(fs) - font.get_descent(fs)) * 0.5
			draw_string_outline(font, Vector2(0, baseline), text, HORIZONTAL_ALIGNMENT_CENTER, size.x, fs, 4, Color(0, 0, 0, 0.55))
			draw_string(font, Vector2(0, baseline), text, HORIZONTAL_ALIGNMENT_CENTER, size.x, fs, text_color)
