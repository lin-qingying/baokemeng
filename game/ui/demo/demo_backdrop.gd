extends Control
## UI 场景的 2D 示意背景：手绘山道（天空、远山、草地、溪水、小路、树、古石碑、角色）。
## 仅在没有 3D 世界的独立 UI 场景里使用；正式游戏里这一层由 3D 世界场景取代（HUD 完全解耦）。
## 地图坐标与 MockGameData.map / 小地图保持一致（0..100）。

const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const StateScript := preload("res://ui/core/ui_state.gd")

const TREES := [
	Vector2(8, 60), Vector2(14, 73), Vector2(20, 90), Vector2(27, 84), Vector2(35, 76), Vector2(43, 86),
	Vector2(56, 92), Vector2(64, 74), Vector2(60, 60), Vector2(70, 72), Vector2(88, 40), Vector2(90, 31),
	Vector2(64, 43), Vector2(37, 51), Vector2(12, 49), Vector2(95, 74), Vector2(22, 52), Vector2(48, 40),
	Vector2(74, 38), Vector2(88, 78),
]

var _map: Dictionary = {}
var _player_pos := Vector2(50, 44)
var _player_heading := 0.0
var _font_reg: SystemFont = null
var _font_bold: SystemFont = null
var _rng := RandomNumberGenerator.new()
var _tufts: Array = []
var _flowers: Array = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_rng.seed = 20261226
	for i in range(170):
		_tufts.append(Vector2(_rng.randf() * 100.0, _rng.randf() * 100.0))
	for i in range(36):
		_flowers.append({"pos": Vector2(_rng.randf() * 100.0, _rng.randf() * 100.0), "c": _rng.randi_range(0, 2)})


func setup(map_data: Dictionary) -> void:
	_map = map_data
	queue_redraw()


func set_player(pos: Vector2, heading: float) -> void:
	_player_pos = pos
	_player_heading = heading
	queue_redraw()


func _map_rect() -> Rect2:
	return Rect2(size.x * 0.05, size.y * 0.15, size.x * 0.90, size.y * 0.80)


func _to_screen(p: Vector2) -> Vector2:
	return _map_rect().position + Vector2(p.x / 100.0 * _map_rect().size.x, p.y / 100.0 * _map_rect().size.y)


func _unit() -> float:
	return _map_rect().size.x / 100.0


func _ensure_fonts() -> void:
	if _font_reg == null:
		_font_reg = ThemeMgr.font(500)
		_font_bold = ThemeMgr.font(700)


func _draw() -> void:
	_ensure_fonts()
	if size.x <= 0.0 or size.y <= 0.0:
		return
	_draw_sky()
	_draw_sun()
	_draw_hills()
	_draw_ground_texture()
	_draw_water()
	_draw_road()
	_draw_trees()
	_draw_stone()
	_draw_player()


func _draw_sky() -> void:
	var stops := [
		[0.0, Color("a6d2de")],
		[0.30, Color("d6e9dc")],
		[0.44, Color("cfe4c4")],
		[0.52, Color("9fc07f")],
		[0.74, Color("84ad6e")],
		[1.0, Color("6d9a62")],
	]
	var bands := 36
	for i in range(bands):
		var t0 := float(i) / float(bands)
		var t1 := float(i + 1) / float(bands)
		var c := _gradient(stops, t0)
		draw_rect(Rect2(0, size.y * t0, size.x, size.y * (t1 - t0) + 1.0), c)


func _gradient(stops: Array, t: float) -> Color:
	for i in range(stops.size() - 1):
		var a: Array = stops[i]
		var b: Array = stops[i + 1]
		if t >= float(a[0]) and t <= float(b[0]):
			var k := (t - float(a[0])) / maxf(0.0001, float(b[0]) - float(a[0]))
			return (a[1] as Color).lerp(b[1] as Color, k)
	return stops[stops.size() - 1][1]


func _draw_sun() -> void:
	var c := Vector2(size.x * 0.80, size.y * 0.13)
	draw_circle(c, 130.0, Color(1.0, 0.96, 0.80, 0.18))
	draw_circle(c, 86.0, Color(1.0, 0.96, 0.80, 0.30))
	draw_circle(c, 52.0, Color(1.0, 0.97, 0.86, 0.85))


func _draw_hills() -> void:
	var hy := size.y * 0.42
	draw_colored_polygon(PackedVector2Array([
		Vector2(0, hy + 40), Vector2(0, hy - 30), Vector2(size.x * 0.16, hy - 86), Vector2(size.x * 0.31, hy - 20),
		Vector2(size.x * 0.46, hy - 110), Vector2(size.x * 0.62, hy - 34), Vector2(size.x * 0.78, hy - 96),
		Vector2(size.x * 0.92, hy - 44), Vector2(size.x, hy - 70), Vector2(size.x, hy + 40),
	]), Color("7ea58c"))
	draw_colored_polygon(PackedVector2Array([
		Vector2(0, hy + 90), Vector2(0, hy + 6), Vector2(size.x * 0.18, hy - 40), Vector2(size.x * 0.34, hy + 10),
		Vector2(size.x * 0.52, hy - 52), Vector2(size.x * 0.70, hy + 4), Vector2(size.x * 0.86, hy - 36),
		Vector2(size.x, hy + 2), Vector2(size.x, hy + 90),
	]), Color("6f9a7b"))
	# 山脚薄雾
	draw_rect(Rect2(0, hy + 10, size.x, size.y * 0.08), Color(0.95, 0.98, 0.94, 0.16))


func _draw_ground_texture() -> void:
	# 草丛细节
	for t in _tufts:
		var p := _to_screen(t)
		if p.y < size.y * 0.47:
			continue
		var col := Color(0.22, 0.40, 0.24, 0.28) if int(t.x * 7.0) % 2 == 0 else Color(0.85, 0.93, 0.78, 0.22)
		draw_line(p, p + Vector2(-3, -7), col, 2.0, true)
		draw_line(p, p + Vector2(0, -9), col, 2.0, true)
		draw_line(p, p + Vector2(3, -7), col, 2.0, true)
	# 小花
	for f in _flowers:
		var p := _to_screen(f["pos"])
		if p.y < size.y * 0.5:
			continue
		var cols := [Color("f4d06f"), Color("f2a7a0"), Color("f8f4e8")]
		draw_circle(p, 3.2, cols[int(f["c"])])


func _draw_water() -> void:
	for w in _map.get("water", []):
		var c := _to_screen(w["pos"])
		var rad := float(w["radius"]) * _unit()
		var pts := PackedVector2Array()
		for i in range(40):
			var a := TAU * float(i) / 40.0
			pts.append(c + Vector2(cos(a) * rad * 1.25, sin(a) * rad * 0.8))
		draw_colored_polygon(pts, Color("8cc2d4"))
		var inner := PackedVector2Array()
		for i in range(40):
			var a := TAU * float(i) / 40.0
			inner.append(c + Vector2(cos(a) * rad * 0.80, sin(a) * rad * 0.46))
		draw_colored_polygon(inner, Color("a9d6e2"))
		# 水波
		for k in range(3):
			var yy := c.y - rad * 0.3 + float(k) * rad * 0.3
			draw_line(Vector2(c.x - rad * 0.45, yy), Vector2(c.x + rad * 0.30, yy), Color(1, 1, 1, 0.45), 2.2, true)
		var closed := pts.duplicate()
		closed.append(pts[0])
		draw_polyline(closed, Color("5f93a6"), 3.0, true)


func _draw_road() -> void:
	for road in _map.get("roads", []):
		var pts: PackedVector2Array = road["pts"]
		var arr := PackedVector2Array()
		for p in pts:
			arr.append(_to_screen(p))
		var is_main := bool(road.get("main", true))
		var w := float(road["width"]) * _unit() * 0.62
		if not is_main:
			w *= 0.7
		draw_polyline(arr, Color(0.36, 0.31, 0.21, 0.55), w + 10.0, true)
		draw_polyline(arr, Color("e2d2a4") if is_main else Color("d3c08f"), w, true)
		draw_polyline(arr, Color("f0e3bb"), maxf(2.0, w * 0.22), true)


func _draw_trees() -> void:
	for tp in TREES:
		var p := _to_screen(tp)
		var s := _unit() * (0.9 + fmod(float(int(tp.x * 13.0 + tp.y * 7.0)), 5.0) * 0.09)
		# 影子
		draw_circle(p + Vector2(s * 0.45, s * 0.72), s * 1.05, Color(0.10, 0.18, 0.12, 0.22))
		# 树干
		draw_rect(Rect2(p.x - s * 0.14, p.y, s * 0.28, s * 1.15), Color("6b4f37"))
		# 树冠
		draw_circle(p + Vector2(0, -s * 0.25), s * 0.95, Color("3f6b4a"))
		draw_circle(p + Vector2(-s * 0.55, s * 0.05), s * 0.66, Color("4a7a53"))
		draw_circle(p + Vector2(s * 0.55, s * 0.02), s * 0.70, Color("4a7a53"))
		draw_circle(p + Vector2(-s * 0.22, -s * 0.62), s * 0.56, Color("6a9c62"))
		draw_circle(p + Vector2(s * 0.30, -s * 0.42), s * 0.44, Color("7fae6f"))
		draw_circle(p + Vector2(-s * 0.34, -s * 0.30), s * 0.26, Color(0.92, 0.97, 0.84, 0.30))


func _draw_stone() -> void:
	var lm: Dictionary = _map.get("landmark", {})
	if lm.is_empty():
		return
	var p := _to_screen(lm["pos"])
	var u := _unit()
	draw_circle(p + Vector2(u * 0.4, u * 0.55), u * 1.15, Color(0.10, 0.18, 0.12, 0.24))
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("b9b3a3")
	sb.set_corner_radius_all(int(u * 0.26))
	sb.set_border_width_all(3)
	sb.border_color = Color("7e796b")
	sb.anti_aliasing = true
	var rect := Rect2(p - Vector2(u * 0.75, u * 1.75), Vector2(u * 1.5, u * 2.4))
	draw_style_box(sb, rect)
	# 符文刻痕
	var rune_col := Color("5c6b62")
	for k in range(3):
		var rx := rect.position.x + rect.size.x * (0.30 + 0.20 * k)
		draw_line(Vector2(rx, rect.position.y + rect.size.y * 0.28), Vector2(rx, rect.position.y + rect.size.y * 0.62), rune_col, 2.4, true)
	draw_line(Vector2(rect.position.x + rect.size.x * 0.30, rect.position.y + rect.size.y * 0.45), Vector2(rect.position.x + rect.size.x * 0.70, rect.position.y + rect.size.y * 0.45), rune_col, 2.4, true)
	# 标签
	if _font_bold != null:
		var txt := TranslationServer.translate("OBJ_ANCIENT_STONE")
		var fs := 17
		var ts := _font_bold.get_string_size(txt, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
		var lp := Vector2(p.x - ts.x * 0.5, rect.position.y - 10.0)
		draw_string_outline(_font_bold, lp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 5, Color(0.12, 0.18, 0.14, 0.65))
		draw_string(_font_bold, lp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color("f8f6ee"))


func _draw_player() -> void:
	var p := _to_screen(_player_pos)
	var u := _unit()
	# 影子 + 光环
	draw_circle(p + Vector2(u * 0.25, u * 0.55), u * 0.95, Color(0.10, 0.18, 0.12, 0.26))
	draw_circle(p, u * 0.86, Color(1, 1, 1, 0.22))
	# 朝向箭头
	var dir := Vector2(cos(_player_heading), sin(_player_heading))
	if dir.length() < 0.01:
		dir = Vector2(0, -1)
	dir = dir.normalized()
	var side := Vector2(-dir.y, dir.x)
	var tip := p + dir * u * 1.55
	var l := p - dir * u * 0.45 + side * u * 0.62
	var r := p - dir * u * 0.45 - side * u * 0.62
	draw_colored_polygon(PackedVector2Array([tip, l, r]), Color("f8f6ee"))
	draw_polyline(PackedVector2Array([tip, l, r, tip]), ThemeMgr.color("primary_dark"), 3.0, true)
	# 身体
	draw_circle(p, u * 0.62, Color("f8f6ee"))
	draw_arc(p, u * 0.62, 0.0, TAU, 32, ThemeMgr.color("primary_dark"), 3.0, true)
	draw_circle(p, u * 0.26, ThemeMgr.color("primary"))
	if _font_reg != null:
		var txt := TranslationServer.translate("HUD_PLAYER_NAME")
		var fs := 14
		var ts := _font_reg.get_string_size(txt, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
		var lp := Vector2(p.x - ts.x * 0.5, p.y - u * 1.05)
		draw_string_outline(_font_reg, lp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color(0.12, 0.18, 0.14, 0.6))
		draw_string(_font_reg, lp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.96, 0.96, 0.92, 0.92))


func _draw_watermark() -> void:
	if _font_bold == null:
		return
	var title := TranslationServer.translate("UI_DEMO_BACKDROP_TITLE")
	var sub := TranslationServer.translate("UI_DEMO_BACKDROP_SUB")
	var fs1 := 22
	var fs2 := 17
	var ts1 := _font_bold.get_string_size(title, HORIZONTAL_ALIGNMENT_CENTER, -1, fs1)
	var ts2 := _font_reg.get_string_size(sub, HORIZONTAL_ALIGNMENT_CENTER, -1, fs2)
	var base_x := size.x * 0.5
	var y1 := 46.0
	draw_string_outline(_font_bold, Vector2(base_x - ts1.x * 0.5, y1), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs1, 4, Color(0.12, 0.2, 0.24, 0.5))
	draw_string(_font_bold, Vector2(base_x - ts1.x * 0.5, y1), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs1, Color(0.96, 0.97, 0.94, 0.95))
	draw_string_outline(_font_reg, Vector2(base_x - ts2.x * 0.5, y1 + 27.0), sub, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2, 3, Color(0.12, 0.2, 0.24, 0.45))
	draw_string(_font_reg, Vector2(base_x - ts2.x * 0.5, y1 + 27.0), sub, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2, Color(0.96, 0.97, 0.94, 0.92))
