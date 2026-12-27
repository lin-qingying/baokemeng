extends Control
## 探索小地图。地形与图标共用世界坐标投影，移动时只更新上层方向箭头。
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const CIRCLE_SHADER := preload("res://shaders/ui_circle_mask.gdshader")
const DIAMETER := 202.0
const INSET := 6.0
const ARROW_RADIUS := 18.0
const VISIBLE_BOTTOM := 180.0

var map_data: Dictionary
var player_pos: Vector2
var player_heading: float
var _terrain := Control.new()
var _pointer := Control.new()


func _init() -> void:
	custom_minimum_size = Vector2.ONE * DIAMETER
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for layer in [_terrain, _pointer]:
		layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(layer)
		layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var mask := ShaderMaterial.new()
	mask.shader = CIRCLE_SHADER
	mask.set_shader_parameter("rect_size", custom_minimum_size)
	_terrain.material = mask
	_terrain.draw.connect(_draw_terrain)
	_pointer.draw.connect(_draw_pointer)
	resized.connect(_on_resized)


func _on_resized() -> void:
	_terrain.material.set_shader_parameter("rect_size", size)
	_terrain.queue_redraw()
	_pointer.queue_redraw()


func setup(d: Dictionary) -> void:
	map_data = d
	_terrain.queue_redraw()
	_pointer.queue_redraw()


func set_player(pos: Vector2, heading: float) -> void:
	player_pos = pos
	player_heading = heading
	_pointer.queue_redraw()


func _px(pos: Vector2) -> Vector2:
	var bounds: Rect2 = map_data["bounds"]
	return Vector2.ONE * INSET + (pos - bounds.position) / bounds.size * (size - Vector2.ONE * INSET * 2)


## 只限制指示物的中心位置，保留原方向，地形本身始终按实际坐标绘制。
func _indicator(pos: Vector2, radius: float) -> Vector2:
	var center := size * 0.5
	var limit := minf(center.x, center.y) - INSET - radius
	var offset := (_px(pos) - center).limit_length(limit)
	# 保持方位角不变，将南侧标记沿径向收进地名条上方。
	var south := VISIBLE_BOTTOM - center.y - radius
	if offset.y > south:
		offset *= south / offset.y
	return center + offset


## 同一地块的岸线、林缘使用相同相位，缩放后仍能保持平行的色带。
func _patch(center: Vector2, radius: float, phase: float, tint: Color) -> void:
	var points := PackedVector2Array()
	for i in range(24):
		var angle := TAU * i / 24.0
		var d := 1.0 + 0.13 * cos(3 * angle + phase) + 0.08 * sin(5 * angle - phase)
		points.append(center + Vector2.from_angle(angle) * radius * d)
	_terrain.draw_colored_polygon(points, tint)


func _draw_terrain() -> void:
	if map_data.is_empty():
		return
	var bounds: Rect2 = map_data["bounds"]
	var unit := (size.x - 2 * INSET) / bounds.size.x
	_terrain.draw_rect(Rect2(Vector2.ZERO, size), Color("a1c969"))
	# 成片的树冠色块代替单棵树的纹理，明暗层沿相同的轮廓偏移。
	for p in map_data["trees"]:
		var center := _px(p)
		var r := unit * (6.0 + fmod(p.x + p.y, 5.0))
		_patch(center, r * 1.4, p.x, Color("88b564"))
	for p in map_data["trees"]:
		var center := _px(p)
		var r := unit * (4.0 + fmod(p.x + p.y, 5.0))
		_patch(center, r, p.x, Color("559561"))
		_patch(center - Vector2(1, 3), r * 0.87, p.x, Color("6ba45e"))
	for area in map_data["areas"]:
		var rect: Rect2 = area["rect"]
		_terrain.draw_rect(Rect2(_px(rect.position), _px(rect.end) - _px(rect.position)), Color("b6d575"))
	for lake in map_data["water"]:
		var center := _px(lake["pos"])
		var r := float(lake["radius"]) * unit
		_patch(center, r + 2, 0.0, Color("c6d985"))
		_patch(center, r, 0.0, Color("78c9bf"))
		_patch(center + Vector2(2, -2), r * 0.78, 0.0, Color("52aaa9"))

	# 所有路肩先画，交叉口不会出现横向接缝。
	for edge in [true, false]:
		for road in map_data["roads"]:
			var points := PackedVector2Array()
			for p in road["pts"]:
				points.append(_px(p))
			var width := float(road["width"]) * unit
			var tint := Color("eadd9f") if road["main"] else Color("daca8e")
			_terrain.draw_polyline(points, Color("b4ad6c") if edge else tint, width + (2 if edge else 0), true)
	for rect: Rect2 in map_data["buildings"]:
		var house := Rect2(_px(rect.position), _px(rect.end) - _px(rect.position))
		_terrain.draw_rect(house.grow(1), Color("fff0c2"))
		_terrain.draw_rect(house, Color("cb8652"))

	for marker in map_data["markers"]:
		var c := _indicator(marker["pos"], 8.0)
		match marker["kind"]:
			"quest":
				_draw_diamond(c, 7, Color("ffa42c"))
			"npc":
				_terrain.draw_circle(c, 4.5, Color.WHITE, true, -1, true)
				_terrain.draw_circle(c, 3, ThemeMgr.color("sky"), true, -1, true)
			"landmark":
				_draw_diamond(c, 4, Color("726651"))

	var center := size * 0.5
	var r := minf(center.x, center.y)
	_terrain.draw_arc(center, r - 3, 0, TAU, 128, Color("212126"), 6, true)
	_terrain.draw_arc(center, r - INSET, 0, TAU, 128, Color("f1ecd9"), 1.8, true)


func _draw_pointer() -> void:
	if map_data.is_empty():
		return
	var pp := _indicator(player_pos, ARROW_RADIUS)
	var dir := Vector2.from_angle(player_heading)
	var side := dir.orthogonal()
	var arrow := PackedVector2Array([
		pp + dir * 15, pp - dir * 10 + side * 12, pp - dir * 5, pp - dir * 10 - side * 12
	])
	_pointer.draw_colored_polygon(arrow, Color("f4fcff"))
	_pointer.draw_colored_polygon(PackedVector2Array([
		pp + dir * 8, pp - dir * 6 + side * 7, pp - dir * 2, pp - dir * 6 - side * 7
	]), Color("59b5ed"))
	arrow.append(arrow[0])
	_pointer.draw_polyline(arrow, Color("164d77"), 2.8, true)


func _draw_diamond(c: Vector2, r: float, col: Color) -> void:
	var pts := PackedVector2Array([
		c + Vector2(0, -r), c + Vector2(r, 0), c + Vector2(0, r), c + Vector2(-r, 0),
	])
	_terrain.draw_colored_polygon(pts, col)
	_terrain.draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[3], pts[0]]), Color(1, 1, 1, 0.92), 1.5, true)
