extends Node2D
## 宝可梦星球 · 世界地图场景
## 450×225 图块（16px/格，共 7200×3600 px），由 legacy/data/world_scene.txt 铺设。
## 图块索引表、地区标签、海域标签来自 legacy/data/world_scene_meta.json。

const MAP_PATH := "res://legacy/data/world_scene.txt"
const TILES_TEX := "res://legacy/assets/world_tileset.png"
const META_PATH := "res://legacy/data/world_scene_meta.json"
const TILE := 16

const ZOOM_MIN := 0.2
const ZOOM_MAX := 4.0
const PAN_SPEED := 900.0


class Emblem extends Control:
	## 地区标签左侧的彩色圆形徽记
	var color := Color.WHITE

	func _draw() -> void:
		var c := size * 0.5
		var r: float = min(size.x, size.y) * 0.5
		draw_circle(c, r, color)
		draw_arc(c, r - 0.75, 0.0, TAU, 24, Color(1, 1, 1, 0.9), 1.5, true)
		var d: float = r * 0.46
		draw_colored_polygon(PackedVector2Array([
			c + Vector2(0, -d), c + Vector2(d, 0), c + Vector2(0, d), c + Vector2(-d, 0),
		]), Color(1, 1, 1, 0.95))
		draw_circle(c, r * 0.16, color)


var _layer: TileMapLayer
var _cam: Camera2D
var _hint: Label
var _font: SystemFont
var _tags: Array = []          # [{node: Control, world: Vector2}]
var _map_size := Vector2(450 * 16, 225 * 16)
var _zoom := 0.22
var _target := Vector2.ZERO
var _fit_zoom := 0.22
var _dragging := false


func _ready() -> void:
	_font = SystemFont.new()
	_font.font_names = PackedStringArray([
		"Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC",
		"Noto Sans CJK SC", "SimHei", "sans-serif",
	])
	_font.font_weight = 700
	_build_map()
	_build_camera()
	_build_labels()
	_build_hint()
	_handle_cli()


func _build_map() -> void:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(META_PATH))
	var tiles_map: Dictionary = meta["tiles"]
	var cols := int(meta["tileset_cols"])

	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(0, 1)
	ts.set_physics_layer_collision_mask(0, 0)

	var src := TileSetAtlasSource.new()
	src.texture = load(TILES_TEX)
	src.texture_region_size = Vector2i(TILE, TILE)
	for ch in tiles_map.keys():
		for i in tiles_map[ch]:
			var at := Vector2i(int(i) % cols, int(i) / cols)
			if not src.has_tile(at):
				src.create_tile(at)
	ts.add_source(src, 0)

	for ch in meta["solid"]:
		for i in tiles_map[ch]:
			var at := Vector2i(int(i) % cols, int(i) / cols)
			var td := src.get_tile_data(at, 0)
			td.add_collision_polygon(0)
			td.set_collision_polygon_points(0, 0, PackedVector2Array([
				Vector2(-8, -8), Vector2(8, -8), Vector2(8, 8), Vector2(-8, 8),
			]))

	_layer = TileMapLayer.new()
	_layer.name = "World"
	_layer.tile_set = ts
	_layer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(_layer)

	var lines := FileAccess.get_file_as_string(MAP_PATH).strip_edges().split("\n")
	var height := lines.size()
	var width := 0
	for y in range(height):
		var line: String = lines[y].strip_edges()
		width = max(width, line.length())
		for x in range(line.length()):
			var ch := line[x]
			var list: Array = tiles_map.get(ch, tiles_map["g"])
			var pick: int = int(list[(x * 7 + y * 13) % list.size()])
			_layer.set_cell(Vector2i(x, y), 0, Vector2i(pick % cols, pick / cols), 0)

	_map_size = Vector2(width * TILE, height * TILE)


func _build_camera() -> void:
	var vp := Vector2(1600, 900)
	_fit_zoom = min(vp.x / _map_size.x, vp.y / _map_size.y)
	_zoom = _fit_zoom
	_target = _map_size * 0.5

	_cam = Camera2D.new()
	_cam.name = "Camera"
	_cam.position = _target
	_cam.zoom = Vector2(_zoom, _zoom)
	_cam.limit_left = 0
	_cam.limit_top = 0
	_cam.limit_right = int(_map_size.x)
	_cam.limit_bottom = int(_map_size.y)
	_cam.position_smoothing_enabled = false
	add_child(_cam)
	_cam.make_current()


func _tile_center(tx: float, ty: float) -> Vector2:
	return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


func _build_labels() -> void:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(META_PATH))
	var holder := Node2D.new()
	holder.name = "Labels"
	holder.z_index = 10
	add_child(holder)

	for item in meta["labels"]:
		var tag := PanelContainer.new()
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.04, 0.07, 0.15, 0.80)
		sb.set_corner_radius_all(16)
		sb.content_margin_left = 5
		sb.content_margin_right = 12
		sb.content_margin_top = 3
		sb.content_margin_bottom = 3
		sb.border_color = Color(1, 1, 1, 0.22)
		sb.set_border_width_all(1)
		tag.add_theme_stylebox_override("panel", sb)

		var hb := HBoxContainer.new()
		hb.add_theme_constant_override("separation", 6)
		hb.alignment = BoxContainer.ALIGNMENT_CENTER
		var em := Emblem.new()
		em.color = Color(item["color"])
		em.custom_minimum_size = Vector2(22, 22)
		em.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		hb.add_child(em)
		var lb := Label.new()
		lb.text = item["text"]
		lb.add_theme_font_override("font", _font)
		lb.add_theme_font_size_override("font_size", 18)
		lb.add_theme_color_override("font_color", Color(1, 1, 1))
		lb.add_theme_color_override("font_outline_color", Color(0.02, 0.04, 0.10, 0.9))
		lb.add_theme_constant_override("outline_size", 3)
		hb.add_child(lb)
		tag.add_child(hb)
		holder.add_child(tag)
		_tags.append({"node": tag, "world": _tile_center(float(item["tx"]), float(item["ty"]))})

	for item in meta["seas"]:
		var lb := Label.new()
		lb.text = item["text"]
		lb.add_theme_font_override("font", _font)
		lb.add_theme_font_size_override("font_size", 20)
		lb.add_theme_color_override("font_color", Color(0.90, 0.96, 1.0, 0.92))
		lb.add_theme_color_override("font_outline_color", Color(0.02, 0.07, 0.15, 0.85))
		lb.add_theme_constant_override("outline_size", 5)
		holder.add_child(lb)
		_tags.append({"node": lb, "world": _tile_center(float(item["tx"]), float(item["ty"]))})


func _update_tags() -> void:
	# 标签保持固定屏幕大小：世界坐标定位，缩放取 1/zoom
	var inv := 1.0 / _zoom
	for e in _tags:
		var node: Control = e["node"]
		node.scale = Vector2(inv, inv)
		node.position = e["world"] - node.size * inv * 0.5


func _build_hint() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	_hint = Label.new()
	_hint.text = "方向键 / WASD / 拖拽：移动镜头    滚轮：缩放    F：回到全图"
	_hint.position = Vector2(16, 16)
	_hint.add_theme_font_override("font", _font)
	_hint.add_theme_font_size_override("font_size", 16)
	_hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.75))
	_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
	_hint.add_theme_constant_override("outline_size", 4)
	layer.add_child(_hint)


func _fit_world() -> void:
	_zoom = _fit_zoom
	_cam.zoom = Vector2(_zoom, _zoom)
	_target = _map_size * 0.5
	_cam.position = _target


func _clamp_target() -> void:
	var vp := Vector2(get_viewport_rect().size)
	var half := vp * 0.5 / _zoom
	if _map_size.x <= half.x * 2.0:
		_target.x = _map_size.x * 0.5
	else:
		_target.x = clamp(_target.x, half.x, _map_size.x - half.x)
	if _map_size.y <= half.y * 2.0:
		_target.y = _map_size.y * 0.5
	else:
		_target.y = clamp(_target.y, half.y, _map_size.y - half.y)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_zoom_at(mb.position, 1.15)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_zoom_at(mb.position, 1.0 / 1.15)
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
	elif event is InputEventMouseMotion and _dragging:
		var mm := event as InputEventMouseMotion
		_target -= mm.relative / _zoom
		_clamp_target()
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F:
			_fit_world()


func _zoom_at(screen_pos: Vector2, factor: float) -> void:
	var vp := Vector2(get_viewport_rect().size)
	var new_zoom: float = clamp(_zoom * factor, _fit_zoom, ZOOM_MAX)
	if is_equal_approx(new_zoom, _zoom):
		return
	var world_before := _target + (screen_pos - vp * 0.5) / _zoom
	_zoom = new_zoom
	_cam.zoom = Vector2(_zoom, _zoom)
	_target = world_before - (screen_pos - vp * 0.5) / _zoom
	_clamp_target()


func _process(delta: float) -> void:
	var dir := Vector2.ZERO
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		dir.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		dir.x += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		dir.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		dir.y += 1.0
	if dir != Vector2.ZERO:
		_target += dir.normalized() * (PAN_SPEED / _zoom) * delta
		_clamp_target()
	if _cam != null:
		_cam.position = _cam.position.lerp(_target, 1.0 - exp(-14.0 * delta))
	_update_tags()


func _handle_cli() -> void:
	var args := OS.get_cmdline_user_args()
	var shot := ""
	var cam_pos := ""
	var zoom_arg := ""
	for a in args:
		if a.begins_with("--shot="):
			shot = a.substr(7)
		elif a.begins_with("--cam="):
			cam_pos = a.substr(6)
		elif a.begins_with("--zoom="):
			zoom_arg = a.substr(7)
	if zoom_arg != "":
		_zoom = clamp(float(zoom_arg), ZOOM_MIN, ZOOM_MAX)
		_cam.zoom = Vector2(_zoom, _zoom)
	if cam_pos != "":
		var parts := cam_pos.split(",")
		if parts.size() == 2:
			_target = Vector2((float(parts[0]) + 0.5) * TILE, (float(parts[1]) + 0.5) * TILE)
	_clamp_target()
	_cam.position = _target
	if shot != "":
		if _hint != null:
			_hint.visible = false
		_update_tags()
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(shot)
		get_tree().quit()
