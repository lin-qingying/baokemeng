extends Node2D
## 关都地区 · 一整张连续的大地图
## 地图数据是二进制地图文件 legacy/data/kanto/kanto.kmap（version 2，见 legacy/tools/build_kanto.py）：
##   magic "KMAP" + 版本/图块尺寸/宽高 + 地形层（每格 1 字节地形编号）
##   + 对象层（建筑对象：位置/占地/样式/门位置，不是贴图，运行时才拼成画面）
##   + 区域表 + 路牌表 + 起点
## 没有读图切换：一次读入整张地图，角色一路走过去，镜头全程跟随。
## 图块索引在 legacy/data/kanto/tileset.json。

const TILES_TEX := "res://legacy/assets/tileset.png"
const PLAYER_TEX := "res://legacy/assets/player_sheet.png"
const ATLAS_PATH := "res://legacy/data/kanto/tileset.json"
const KMAP_PATH := "res://legacy/data/kanto/kanto.kmap"
const TILE := 32
const WALK_SPEED := 128.0

# 地形编号 -> 图块（与 build_kanto.py 的 TERRAIN_IDS 一致）
# keys: 固定候选图块；auto: 自动拼接图块族（16 种邻接掩码 × vars 个变体，group 为同类地形编号）
const TERRAIN_SPEC := [
	{"keys": ["grass_a", "grass_b", "grass_c", "grass_d", "grass_e", "grass_f"]},          # 0 草地
	{"auto": "tall", "vars": 2, "group": [1]},                                              # 1 高草
	{"auto": "path", "vars": 2, "group": [2, 13, 14]},                                      # 2 土路
	{"auto": "water", "vars": 1, "group": [3]},                                             # 3 水
	{"keys": ["sand_a", "sand_b"]},                                                         # 4 沙地
	{"keys": ["flower_r", "flower_y", "flower_w"]},                                         # 5 花
	{"auto": "tree", "vars": 2, "group": [6]},                                              # 6 树
	{"keys": ["rock"]}, {"keys": ["fence"]}, {"keys": ["fence_v"]}, {"keys": ["sign"]},     # 7-10
	{"keys": ["cliff"]}, {"keys": ["ledge"]}, {"keys": ["bridge"]}, {"keys": ["gate"]},     # 11-14
	{"auto": "cave_floor", "vars": 1, "group": [15, 17]},                                   # 15 洞窟地面
	{"keys": ["cave_wall"]}, {"keys": ["cave_entrance"]},                                   # 16-17
	{"keys": ["rock_cave"]}, {"keys": ["sign_cave"]},                                       # 18-19
	{"keys": ["roof_red_a", "roof_red_b"]}, {"keys": ["wall"]}, {"keys": ["door"]}, {"keys": ["window"]},  # 20-23
	{"keys": ["roof_lab_a", "roof_lab_b"]}, {"keys": ["lab_wall"]}, {"keys": ["lab_door"]}, {"keys": ["lab_window"]},  # 24-27
	{"keys": ["roof_green_a", "roof_green_b"]}, {"keys": ["roof_gray_a", "roof_gray_b"]},  # 28-29
	{"keys": ["ridge_red_a", "ridge_red_b"]}, {"keys": ["ridge_lab_a", "ridge_lab_b"]},    # 30-31 屋脊
	{"keys": ["ridge_green_a", "ridge_green_b"]}, {"keys": ["ridge_gray_a", "ridge_gray_b"]},  # 32-33
]

# 图块名以这些前缀开头的都不可通行（含自动拼接的 tree_a_0..15 / water_0..15 等）
const SOLID_PREFIX := [
	"tree", "water", "rock", "fence", "sign", "cliff", "ledge", "cave_wall",
	"ridge", "roof", "wall", "lab_wall", "door", "lab_door", "window", "lab_window",
]
const ROOF_STYLES := ["red", "lab", "green", "gray"]

const DIR_VEC := {
	"down": Vector2i(0, 1), "up": Vector2i(0, -1), "left": Vector2i(-1, 0), "right": Vector2i(1, 0),
}
const DIR_ROW := {"down": 0, "up": 1, "left": 2, "right": 3}

var _atlas: Dictionary = {}
var _lut: Array = []            # 地形编号 -> 图块坐标候选
var _group_flags: Array = []    # 地形编号 -> 同类地形标记表
var _tileset: TileSet
var _layer: TileMapLayer
var _player: CharacterBody2D
var _sprite: Sprite2D
var _cam: Camera2D
var _font: SystemFont
var _name_label: Label
var _msg_panel: PanelContainer
var _msg_label: Label
var _hint: Label

var _map_w := 0
var _map_h := 0
var _areas: Array = []
var _signs: Dictionary = {}
var _cur_area := ""
var _dir := "down"
var _anim_t := 0.0
var _moving := false
var _zoom := 2.0
var _msg_shown := false
var _auto_dir := ""
var _auto_time := 0.0


func _ready() -> void:
	_font = SystemFont.new()
	_font.font_names = PackedStringArray([
		"Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC",
		"Noto Sans CJK SC", "SimHei", "sans-serif",
	])
	_font.font_weight = 700
	_build_tileset()
	_build_player()
	_build_ui()

	var km := _load_kmap()
	if km.is_empty():
		return
	_areas = km["areas"]
	_signs = km["signs"]
	var args := _parse_cli()
	var spawn: Vector2i = km["start"]
	if args.has("spawn"):
		spawn = args["spawn"]
	if args.has("zoom"):
		_zoom = clamp(float(args["zoom"]), 0.5, 6.0)
	_build_world(km["terrain"], int(km["w"]), int(km["h"]), km["objects"])
	_place_player(spawn, args.get("dir", "down"))
	if args.has("walk"):
		var wp: PackedStringArray = String(args["walk"]).split(":")
		_auto_dir = wp[0]
		_auto_time = float(wp[1]) if wp.size() > 1 else 1.0
	if args.has("interact"):
		await get_tree().process_frame
		_interact()
	if args.has("shot"):
		if not args.has("interact"):
			_msg_panel.visible = false
		_hint.visible = false
		if args.has("walk"):
			var wsec: float = float(String(args["walk"]).split(":")[1])
			await get_tree().create_timer(wsec + 0.4).timeout
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(args["shot"])
		get_tree().quit()


# ---------------------------------------------------------------------
# 构建
# ---------------------------------------------------------------------
func _build_tileset() -> void:
	var raw: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ATLAS_PATH))
	_atlas = raw["tiles"]
	var anim: Dictionary = raw.get("animated", {})
	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(0, 1)
	ts.set_physics_layer_collision_mask(0, 0)

	var src := TileSetAtlasSource.new()
	src.texture = load(TILES_TEX)
	src.texture_region_size = Vector2i(TILE, TILE)
	for key in _atlas.keys():
		var at: Array = _atlas[key]
		src.create_tile(Vector2i(int(at[0]), int(at[1])))
	ts.add_source(src, 0)

	for key in _atlas.keys():
		var at: Array = _atlas[key]
		var coords := Vector2i(int(at[0]), int(at[1]))
		for prefix in anim.keys():
			if key.begins_with(String(prefix) + "_"):
				var frames := int(anim[prefix])
				src.set_tile_animation_columns(coords, frames)
				src.set_tile_animation_frames_count(coords, frames)
				for i in range(frames):
					src.set_tile_animation_frame_duration(coords, i, 0.24)
		var td := src.get_tile_data(coords, 0)
		td.y_sort_origin = _y_sort_origin(key)
		if _is_solid(key):
			td.add_collision_polygon(0)
			td.set_collision_polygon_points(0, 0, PackedVector2Array([
				Vector2(-16, -16), Vector2(16, -16), Vector2(16, 16), Vector2(-16, 16),
			]))
	_tileset = ts
	_build_lut()


func _build_lut() -> void:
	_lut.clear()
	_group_flags.clear()
	for spec in TERRAIN_SPEC:
		if spec.has("keys"):
			var arr: Array = []
			for k in spec["keys"]:
				var at: Array = _atlas[k]
				arr.append(Vector2i(int(at[0]), int(at[1])))
			_lut.append(arr)
			_group_flags.append([])
		else:
			var prefix: String = spec["auto"]
			var nv: int = int(spec["vars"])
			var table: Array = []
			for mask in range(16):
				var row: Array = []
				for v in range(nv):
					var key := ""
					if nv == 1:
						key = "%s_%d" % [prefix, mask]
					else:
						key = "%s_%s_%d" % [prefix, ["a", "b"][v], mask]
					var at2: Array = _atlas[key]
					row.append(Vector2i(int(at2[0]), int(at2[1])))
				table.append(row)
			_lut.append(table)
			var gf: Array = []
			gf.resize(64)
			gf.fill(false)
			for gid in spec["group"]:
				gf[int(gid)] = true
			_group_flags.append(gf)


func _y_sort_origin(key: String) -> int:
	# 让树冠、屋顶、墙按“底部”参与 Y 排序：角色走到它们后面会被遮住
	if key.begins_with("tree_"):
		return 32
	if key.begins_with("ridge_"):
		return 96
	if key.begins_with("roof_"):
		return 64
	if key.begins_with("wall") or key.begins_with("door") or key.begins_with("window") \
			or key.begins_with("lab_"):
		return 32
	if key in ["sign", "sign_cave", "rock", "rock_cave", "fence", "fence_v", "ledge", "cliff"]:
		return 32
	return 0


func _is_solid(key: String) -> bool:
	for p in SOLID_PREFIX:
		if key.begins_with(p):
			return true
	return false


func _build_player() -> void:
	_player = CharacterBody2D.new()
	_player.name = "Player"
	_player.y_sort_enabled = true
	_player.motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(16, 12)
	shape.shape = rect
	shape.position = Vector2(0, 8)
	_player.add_child(shape)

	_sprite = Sprite2D.new()
	_sprite.texture = load(PLAYER_TEX)
	_sprite.hframes = 3
	_sprite.vframes = 4
	_sprite.frame = 0
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_player.add_child(_sprite)

	_cam = Camera2D.new()
	_cam.zoom = Vector2(_zoom, _zoom)
	_cam.position_smoothing_enabled = false
	_player.add_child(_cam)
	add_child(_player)
	_cam.make_current()


func _build_ui() -> void:
	var ui := CanvasLayer.new()
	ui.name = "UI"
	add_child(ui)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)

	# 画面暗角
	var vig := ColorRect.new()
	vig.set_anchors_preset(Control.PRESET_FULL_RECT)
	vig.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = "shader_type canvas_item;\nuniform float strength = 0.30;\nvoid fragment() {\n\tvec2 uv = UV - 0.5;\n\tfloat d = dot(uv, uv);\n\tCOLOR = vec4(0.0, 0.02, 0.06, smoothstep(0.14, 0.5, d) * strength);\n}\n"
	var mat := ShaderMaterial.new()
	mat.shader = sh
	vig.material = mat
	root.add_child(vig)

	# 左上：当前地名
	var name_panel := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.08, 0.16, 0.82)
	sb.set_corner_radius_all(10)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	sb.border_color = Color(1, 1, 1, 0.25)
	sb.set_border_width_all(1)
	name_panel.add_theme_stylebox_override("panel", sb)
	name_panel.position = Vector2(16, 16)
	_name_label = Label.new()
	_name_label.add_theme_font_override("font", _font)
	_name_label.add_theme_font_size_override("font_size", 20)
	_name_label.add_theme_color_override("font_color", Color(1, 1, 1))
	name_panel.add_child(_name_label)
	root.add_child(name_panel)

	_hint = Label.new()
	_hint.text = "方向键 / WASD：移动    Z / 回车：查看路牌    滚轮：缩放"
	_hint.position = Vector2(18, 60)
	_hint.add_theme_font_override("font", _font)
	_hint.add_theme_font_size_override("font_size", 13)
	_hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.72))
	_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
	_hint.add_theme_constant_override("outline_size", 3)
	root.add_child(_hint)

	# 底部：路牌对话框
	_msg_panel = PanelContainer.new()
	var sb2 := StyleBoxFlat.new()
	sb2.bg_color = Color(0.96, 0.94, 0.86, 0.97)
	sb2.set_corner_radius_all(10)
	sb2.content_margin_left = 20
	sb2.content_margin_right = 20
	sb2.content_margin_top = 12
	sb2.content_margin_bottom = 12
	sb2.border_color = Color(0.25, 0.3, 0.4, 1)
	sb2.set_border_width_all(3)
	_msg_panel.add_theme_stylebox_override("panel", sb2)
	_msg_panel.visible = false
	_msg_panel.custom_minimum_size = Vector2(760, 0)
	_msg_label = Label.new()
	_msg_label.add_theme_font_override("font", _font)
	_msg_label.add_theme_font_size_override("font_size", 20)
	_msg_label.add_theme_color_override("font_color", Color(0.12, 0.14, 0.22))
	_msg_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_msg_label.custom_minimum_size = Vector2(720, 0)
	_msg_panel.add_child(_msg_label)
	root.add_child(_msg_panel)


# ---------------------------------------------------------------------
# 读取二进制地图文件 + 铺设整张大地图
# ---------------------------------------------------------------------
func _load_kmap() -> Dictionary:
	var bytes := FileAccess.get_file_as_bytes(KMAP_PATH)
	if bytes.size() < 16:
		push_error("kmap too small")
		return {}
	var magic := bytes.slice(0, 4).get_string_from_utf8()
	if magic != "KMAP":
		push_error("bad kmap magic: " + magic)
		return {}
	var off := 4
	var version := bytes.decode_u16(off); off += 2
	var tile_size := bytes.decode_u16(off); off += 2
	var w := bytes.decode_u16(off); off += 2
	var h := bytes.decode_u16(off); off += 2
	if tile_size != TILE:
		push_error("kmap tile size mismatch: %d" % tile_size)
		return {}
	var terrain := bytes.slice(off, off + w * h); off += w * h

	# 对象层：建筑对象
	var objects: Array = []
	var obj_count := bytes.decode_u16(off); off += 2
	for i in range(obj_count):
		var ox := bytes.decode_u16(off)
		var oy := bytes.decode_u16(off + 2)
		var ow := bytes.decode_u16(off + 4)
		var oh := bytes.decode_u16(off + 6)
		var style := int(bytes[off + 8])
		var door_off := int(bytes[off + 9])
		off += 10
		objects.append({"x": ox, "y": oy, "w": ow, "h": oh, "style": style, "door": door_off})

	var areas: Array = []
	var area_count := bytes.decode_u16(off); off += 2
	for i in range(area_count):
		var x0 := bytes.decode_u16(off)
		var y0 := bytes.decode_u16(off + 2)
		var x1 := bytes.decode_u16(off + 4)
		var y1 := bytes.decode_u16(off + 6)
		off += 8
		var n := int(bytes[off]); off += 1
		var nm := bytes.slice(off, off + n).get_string_from_utf8(); off += n
		areas.append({"name": nm, "rect": [x0, y0, x1, y1]})

	var signs: Dictionary = {}
	var sign_count := bytes.decode_u16(off); off += 2
	for i in range(sign_count):
		var sx := bytes.decode_u16(off)
		var sy := bytes.decode_u16(off + 2)
		off += 4
		var n2 := int(bytes[off]); off += 1
		var txt := bytes.slice(off, off + n2).get_string_from_utf8(); off += n2
		signs["%d,%d" % [sx, sy]] = txt

	var start_x := bytes.decode_u16(off)
	var start_y := bytes.decode_u16(off + 2)
	return {
		"version": version, "w": w, "h": h, "terrain": terrain, "objects": objects,
		"areas": areas, "signs": signs, "start": Vector2i(start_x, start_y),
	}


func _build_world(terrain: PackedByteArray, w: int, h: int, objects: Array) -> void:
	_map_w = w
	_map_h = h
	y_sort_enabled = true
	_layer = TileMapLayer.new()
	_layer.name = "Ground"
	_layer.tile_set = _tileset
	_layer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_layer.y_sort_enabled = true
	add_child(_layer)
	move_child(_layer, 0)

	var t0 := Time.get_ticks_usec()
	for y in range(h):
		var row := y * w
		for x in range(w):
			var tid := int(terrain[row + x])
			var spec: Dictionary = TERRAIN_SPEC[tid]
			var hsh := x * 7 + y * 13
			var coords: Vector2i
			if spec.has("keys"):
				var ks: Array = _lut[tid]
				coords = ks[hsh % ks.size()]
			else:
				var gf: Array = _group_flags[tid]
				var mask := 0
				if y == 0 or gf[int(terrain[row - w + x])]:
					mask |= 1
				if x == w - 1 or gf[int(terrain[row + x + 1])]:
					mask |= 2
				if y == h - 1 or gf[int(terrain[row + w + x])]:
					mask |= 4
				if x == 0 or gf[int(terrain[row + x - 1])]:
					mask |= 8
				var arr: Array = _lut[tid][mask]
				coords = arr[hsh % arr.size()]
			_layer.set_cell(Vector2i(x, y), 0, coords, 0)
	# 对象层：按建筑对象拼出屋顶 / 墙 / 门窗（同一个对象以后也能直接生成 3D 建筑）
	for o in objects:
		_build_building(o)
	var ms := (Time.get_ticks_usec() - t0) / 1000.0
	print("kmap %dx%d (%d tiles, %d buildings) built in %.1f ms" % [w, h, w * h, objects.size(), ms])

	_cam.limit_left = 0
	_cam.limit_top = 0
	_cam.limit_right = w * TILE
	_cam.limit_bottom = h * TILE
	_cam.zoom = Vector2(_zoom, _zoom)


func _set_key(tx: int, ty: int, key: String) -> void:
	var at: Array = _atlas[key]
	_layer.set_cell(Vector2i(tx, ty), 0, Vector2i(int(at[0]), int(at[1])), 0)


func _build_building(o: Dictionary) -> void:
	# 建筑对象: x, y(屋脊行), w, h(=3 行), style, door(门列偏移)
	var sn: String = ROOF_STYLES[int(o["style"])]
	var bx := int(o["x"])
	var by := int(o["y"])
	var bw := int(o["w"])
	var door := int(o["door"])
	var is_lab := sn == "lab"
	for i in range(bw):
		var hsh := (bx + i) * 7 + by * 13
		_set_key(bx + i, by, "ridge_%s_%s" % [sn, ["a", "b"][hsh % 2]])
		_set_key(bx + i, by + 1, "roof_%s_%s" % [sn, ["a", "b"][(hsh + 1) % 2]])
		var key := ""
		if i == door:
			key = "lab_door" if is_lab else "door"
		elif i == 0 or i == bw - 1:
			key = "lab_wall" if is_lab else "wall"
		elif i % 2 == 1:
			key = "lab_window" if is_lab else "window"
		else:
			key = "lab_wall" if is_lab else "wall"
		_set_key(bx + i, by + 2, key)


func _place_player(spawn: Vector2i, direction: String) -> void:
	_dir = direction
	_player.position = _tile_center(spawn.x, spawn.y)
	_player.velocity = Vector2.ZERO
	_anim_t = 0.0
	_moving = false
	_update_sprite()
	_cam.reset_smoothing()
	_update_area(true)


func _tile_center(tx: int, ty: int) -> Vector2:
	return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


# ---------------------------------------------------------------------
# 输入 / 移动
# ---------------------------------------------------------------------
func _parse_cli() -> Dictionary:
	var out := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--spawn="):
			var p := a.substr(8).split(",")
			if p.size() == 2:
				out["spawn"] = Vector2i(int(p[0]), int(p[1]))
		elif a.begins_with("--dir="):
			out["dir"] = a.substr(6)
		elif a.begins_with("--zoom="):
			out["zoom"] = a.substr(7)
		elif a.begins_with("--shot="):
			out["shot"] = a.substr(7)
		elif a == "--interact":
			out["interact"] = true
		elif a.begins_with("--walk="):
			out["walk"] = a.substr(7)
	return out


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom = clamp(_zoom + 0.25, 1.0, 4.0)
			_cam.zoom = Vector2(_zoom, _zoom)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom = clamp(_zoom - 0.25, 1.0, 4.0)
			_cam.zoom = Vector2(_zoom, _zoom)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_Z, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
			_interact()


func _interact() -> void:
	if _msg_shown:
		_hide_message()
		return
	var tile := _player_tile()
	var off: Vector2i = DIR_VEC[_dir]
	var front := Vector2i(tile.x + off.x, tile.y + off.y)
	var key := "%d,%d" % [front.x, front.y]
	if _signs.has(key):
		_show_message(_signs[key])


func _show_message(text: String) -> void:
	_msg_label.text = text
	_msg_panel.visible = true
	_msg_panel.reset_size()
	var vp := get_viewport_rect().size
	_msg_panel.position = Vector2((vp.x - _msg_panel.size.x) * 0.5, vp.y - _msg_panel.size.y - 28)
	_msg_shown = true


func _hide_message() -> void:
	_msg_panel.visible = false
	_msg_shown = false


func _player_tile() -> Vector2i:
	return Vector2i(int(floor(_player.position.x / TILE)), int(floor(_player.position.y / TILE)))


func _update_area(force: bool = false) -> void:
	var t := _player_tile()
	var found := ""
	for a in _areas:
		var r: Array = a["rect"]
		if t.x >= int(r[0]) and t.x <= int(r[2]) and t.y >= int(r[1]) and t.y <= int(r[3]):
			found = a["name"]
			break
	if found != "" and (force or found != _cur_area):
		_cur_area = found
		_name_label.text = found


func _physics_process(delta: float) -> void:
	var dx := 0
	var dy := 0
	if _auto_time > 0.0:
		# 命令行自动行走（用于验证截图）
		_auto_time -= delta
		var av: Vector2i = DIR_VEC[_auto_dir]
		dx = av.x
		dy = av.y
	else:
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
			dx -= 1
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
			dx += 1
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
			dy -= 1
		if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
			dy += 1

	# 四方向移动：同时按两个轴时，保持当前朝向所在轴
	if dx != 0 and dy != 0:
		if _dir == "left" or _dir == "right":
			dy = 0
		else:
			dx = 0

	var dir_vec := Vector2.ZERO
	if dx != 0:
		_dir = "right" if dx > 0 else "left"
		dir_vec.x = dx
	elif dy != 0:
		_dir = "down" if dy > 0 else "up"
		dir_vec.y = dy

	_moving = dir_vec != Vector2.ZERO
	if _moving:
		if _msg_shown:
			_hide_message()
		_player.velocity = dir_vec * WALK_SPEED
		_anim_t += delta * 7.0
		_player.move_and_slide()
		_update_area()
	else:
		_player.velocity = Vector2.ZERO
		_anim_t = 0.0
	_update_sprite()


func _update_sprite() -> void:
	var col := 0
	if _moving:
		col = [1, 0, 2, 0][int(_anim_t) % 4]
	_sprite.frame = int(DIR_ROW[_dir]) * 3 + col
