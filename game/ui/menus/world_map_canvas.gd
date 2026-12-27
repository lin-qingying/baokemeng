extends Control
## 世界地图画布：用 2D 地区数据绘制关都地区节点与连接线（Demo 占位数据）。
## 已探索地区正常显示，未探索地区只留模糊轮廓与「？？？」；支持鼠标点击 / 悬停选择地点。

const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

signal node_selected(id: String)

const MAP_EXTENT := Vector2(1000, 620)
const PAD := 28.0

var regions: Array = []
var links: Array = []
var current_id := ""
var selected_id := ""
var hover_id := ""

var _by_id: Dictionary = {}
var _font_reg: SystemFont = null
var _font_bold: SystemFont = null


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	custom_minimum_size = Vector2(480, 420)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	clip_contents = true


func setup(p_regions: Array, p_links: Array, p_current_id: String, p_selected_id: String) -> void:
	regions = p_regions
	links = p_links
	current_id = p_current_id
	selected_id = p_selected_id
	_by_id.clear()
	for r in regions:
		_by_id[str(r["id"])] = r
	queue_redraw()


func set_selected(id: String) -> void:
	selected_id = id
	queue_redraw()


func set_current(id: String) -> void:
	current_id = id
	queue_redraw()


func _scale() -> float:
	var usable := size - Vector2(PAD, PAD) * 2.0
	return minf(usable.x / MAP_EXTENT.x, usable.y / MAP_EXTENT.y)


func _offset() -> Vector2:
	var usable := size - Vector2(PAD, PAD) * 2.0
	var sc := _scale()
	return Vector2(PAD, PAD) + (usable - MAP_EXTENT * sc) * 0.5


func _px(p: Vector2) -> Vector2:
	return _offset() + p * _scale()


func _px_to_map(p: Vector2) -> Vector2:
	return (p - _offset()) / maxf(0.001, _scale())


func _node_at(local: Vector2) -> String:
	var best := ""
	var best_d := 30.0
	for r in regions:
		var c := _px(r["pos"])
		var d := c.distance_to(local)
		if d <= best_d:
			best_d = d
			best = str(r["id"])
	return best


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var id := _node_at(event.position)
		if id != hover_id:
			hover_id = id
			queue_redraw()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var id := _node_at(event.position)
		if id != "":
			node_selected.emit(id)
			accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		if hover_id != "":
			hover_id = ""
			queue_redraw()


func _ensure_fonts() -> void:
	if _font_reg == null:
		_font_reg = ThemeMgr.font(500)
		_font_bold = ThemeMgr.font(700)


func _draw() -> void:
	_ensure_fonts()
	var r := Rect2(Vector2.ZERO, size)

	# 底图：羊皮纸色面板
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("ece6d5")
	bg.set_corner_radius_all(16)
	bg.set_border_width_all(1)
	bg.border_color = ThemeMgr.color("line")
	bg.anti_aliasing = true
	draw_style_box(bg, r)

	# 淡网格点
	var dot := Color(ThemeMgr.color("ink"), 0.07)
	var gx := 100.0
	while gx < MAP_EXTENT.x:
		var gy := 100.0
		while gy < MAP_EXTENT.y:
			draw_circle(_px(Vector2(gx, gy)), 1.6, dot)
			gy += 100.0
		gx += 100.0

	# 连接线
	for pair in links:
		var a: Dictionary = _by_id.get(str(pair[0]), {})
		var b: Dictionary = _by_id.get(str(pair[1]), {})
		if a.is_empty() or b.is_empty():
			continue
		var both_open: bool = bool(a["unlocked"]) and bool(b["unlocked"])
		var col := Color(ThemeMgr.color("accent_dark"), 0.55) if both_open else Color(ThemeMgr.color("ink_faint"), 0.28)
		var pa := _px(a["pos"])
		var pb := _px(b["pos"])
		draw_line(pa, pb, Color(1, 1, 1, 0.5), 8.0, true)
		draw_line(pa, pb, col, 4.5, true)

	# 地区节点
	for reg in regions:
		_draw_region(reg)

	# 选中 / 悬停光圈
	if selected_id != "" and _by_id.has(selected_id):
		var c := _px(_by_id[selected_id]["pos"])
		draw_arc(c, 25.0, 0.0, TAU, 48, ThemeMgr.color("accent"), 3.0, true)
		draw_arc(c, 29.0, 0.0, TAU, 48, Color(ThemeMgr.color("accent"), 0.35), 2.0, true)
	elif hover_id != "" and _by_id.has(hover_id):
		var c2 := _px(_by_id[hover_id]["pos"])
		draw_arc(c2, 23.0, 0.0, TAU, 48, Color(ThemeMgr.color("accent"), 0.6), 2.0, true)


func _draw_region(reg: Dictionary) -> void:
	var unlocked: bool = bool(reg["unlocked"])
	var pos := _px(reg["pos"])
	var kind := str(reg["kind"])
	var id := str(reg["id"])
	var fill := ThemeMgr.color("primary")
	match kind:
		"town":
			fill = ThemeMgr.color("accent_dark")
		"route":
			fill = ThemeMgr.color("primary")
		"forest":
			fill = ThemeMgr.color("primary_dark")
		"cave":
			fill = ThemeMgr.color("ink_soft")
	if not unlocked:
		fill = Color(ThemeMgr.color("ink_faint"), 0.45)

	if kind == "town":
		var half := 15.0 if unlocked else 12.0
		var sb := StyleBoxFlat.new()
		sb.bg_color = fill
		sb.set_corner_radius_all(7)
		sb.set_border_width_all(2)
		sb.border_color = Color(1, 1, 1, 0.75) if unlocked else Color(1, 1, 1, 0.3)
		sb.anti_aliasing = true
		draw_style_box(sb, Rect2(pos - Vector2(half, half), Vector2(half * 2.0, half * 2.0)))
		if unlocked:
			var inner := StyleBoxFlat.new()
			inner.bg_color = Color(1, 1, 1, 0.55)
			inner.set_corner_radius_all(2)
			inner.anti_aliasing = true
			draw_style_box(inner, Rect2(pos - Vector2(4, 4), Vector2(8, 8)))
	elif kind == "cave":
		var rad := 12.0 if unlocked else 9.0
		var pts := PackedVector2Array([
			pos + Vector2(0, -rad - 2.0), pos + Vector2(rad + 1.0, rad * 0.7),
			pos + Vector2(-rad - 1.0, rad * 0.7),
		])
		draw_colored_polygon(pts, fill)
		draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[0]]), Color(1, 1, 1, 0.7 if unlocked else 0.3), 2.0, true)
	else:
		var rad := 10.0
		if not unlocked:
			rad = 7.5
		elif kind == "forest":
			rad = 13.0
		draw_circle(pos, rad + 2.0, Color(1, 1, 1, 0.65 if unlocked else 0.25))
		draw_circle(pos, rad, fill)

	# 任务目标标记
	if unlocked and str(reg.get("quest_key", "")) != "":
		var qp := pos + Vector2(14, -14)
		draw_colored_polygon(PackedVector2Array([qp + Vector2(0, -6), qp + Vector2(6, 0), qp + Vector2(0, 6), qp + Vector2(-6, 0)]), ThemeMgr.color("accent"))
		draw_polyline(PackedVector2Array([qp + Vector2(0, -6), qp + Vector2(6, 0), qp + Vector2(0, 6), qp + Vector2(-6, 0), qp + Vector2(0, -6)]), Color(1, 1, 1, 0.9), 1.2, true)

	# 名称标签
	var label_text := TranslationServer.translate("MAP_UNKNOWN_NAME") if not unlocked else TranslationServer.translate(str(reg["name_key"]))
	var fs := 17 if kind == "town" else 15
	var font := _font_bold if kind == "town" else _font_reg
	var ts := font.get_string_size(label_text, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
	var ly := pos.y + (26.0 if kind == "town" else 23.0)
	var col := ThemeMgr.color("ink") if unlocked else Color(ThemeMgr.color("ink_faint"), 0.75)
	draw_string_outline(font, Vector2(pos.x - ts.x * 0.5, ly), label_text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color(1, 1, 1, 0.65))
	draw_string(font, Vector2(pos.x - ts.x * 0.5, ly), label_text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)

	# 当前位置标记
	if id == current_id and unlocked:
		var tag := TranslationServer.translate("MAP_HERE_TAG")
		var tfs := 14
		var tts := _font_bold.get_string_size(tag, HORIZONTAL_ALIGNMENT_CENTER, -1, tfs)
		var ty := pos.y - 24.0
		draw_string_outline(_font_bold, Vector2(pos.x - tts.x * 0.5, ty), tag, HORIZONTAL_ALIGNMENT_LEFT, -1, tfs, 4, Color(1, 1, 1, 0.75))
		draw_string(_font_bold, Vector2(pos.x - tts.x * 0.5, ty), tag, HORIZONTAL_ALIGNMENT_LEFT, -1, tfs, ThemeMgr.color("accent_dark"))
		draw_colored_polygon(PackedVector2Array([pos + Vector2(0, -18), pos + Vector2(6, -26), pos + Vector2(-6, -26)]), ThemeMgr.color("accent_dark"))
