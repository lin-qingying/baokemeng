extends Control
## 探索小地图：地区标签压住下沿，时钟独立居中。标签随本地化文字扩展。
const Kit := preload("res://ui/core/ui_kit.gd")
const CanvasScript := preload("res://ui/hud/minimap_canvas.gd")

const DIAMETER := CanvasScript.DIAMETER
const TOP_PAD := 7.0
const REGION_PILL_TOP := CanvasScript.VISIBLE_BOTTOM
const PILL_HEIGHT := 36.0
const PILL_GAP := 5.0
const MODULE_HEIGHT := TOP_PAD + REGION_PILL_TOP + PILL_HEIGHT * 2 + PILL_GAP

var _data = null
var _canvas: Control
var _region_label: Label
var _time_label: Label


func _init() -> void:
	custom_minimum_size = Vector2(DIAMETER, MODULE_HEIGHT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()


func _build() -> void:
	_canvas = CanvasScript.new()
	_canvas.position = Vector2(0, TOP_PAD)
	_canvas.size = Vector2(DIAMETER, DIAMETER)
	add_child(_canvas)

	var labels := Kit.vbox(PILL_GAP)
	labels.set_anchors_preset(Control.PRESET_CENTER_TOP)
	labels.grow_horizontal = Control.GROW_DIRECTION_BOTH
	labels.offset_top = TOP_PAD + REGION_PILL_TOP
	labels.offset_bottom = labels.offset_top
	add_child(labels)
	_region_label = _add_pill(labels, "HUD_REGION_ROUTE3", 190, 22)
	_time_label = _add_pill(labels, "HUD_TIME", 116, 20)
	Kit.ignore_mouse_recursive(labels)


func _add_pill(col: VBoxContainer, key: String, width: float, sun_size: float) -> Label:
	var pill := Kit.panel("HudMiniPill")
	pill.custom_minimum_size = Vector2(width, PILL_HEIGHT)
	pill.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	col.add_child(pill)
	var inset := Kit.margin(0, 12, 0, 14, 0)
	pill.add_child(inset)
	var row := Kit.hbox(7)
	inset.add_child(row)
	var sun := SunGlyph.new()
	sun.custom_minimum_size = Vector2.ONE * sun_size
	sun.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(sun)
	var label := Kit.label(key, "HudTitleLabel", HORIZONTAL_ALIGNMENT_CENTER)
	label.add_theme_font_size_override("font_size", 21)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(label)
	return label


func bind(data) -> void:
	_data = data
	_canvas.setup(data.map)
	_canvas.set_player(data.player_pos, data.player_heading)
	data.player_moved.connect(_on_player_moved)
	data.region_changed.connect(_on_region_changed)
	refresh()


func _on_player_moved(pos: Vector2, heading: float) -> void:
	_canvas.set_player(pos, heading)


func _on_region_changed(_region: Dictionary) -> void:
	refresh()


func refresh() -> void:
	if _data == null:
		return
	var r: Dictionary = _data.current_region()
	if not r.is_empty():
		Kit.set_tr(_region_label, str(r.get("name_key", "HUD_REGION_ROUTE3")))
	_time_label.text = TranslationServer.translate("HUD_TIME")


func retranslate() -> void:
	refresh()


## 原创太阳图标（暖橙圆面 + 8 道短光芒），用于地区 / 时间胶囊
class SunGlyph extends Control:
	const RAY_COLOR := Color("f0ad4f")
	const CORE_COLOR := Color("f7c66b")
	const LIGHT_COLOR := Color("ffe3a3")
	const EDGE_COLOR := Color("b9783a")

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c := size * 0.5
		var u := minf(size.x, size.y)
		var r_core := u * 0.27
		var r_in := u * 0.36
		var r_out := u * 0.48
		draw_circle(c, r_core + 1.2, Color(EDGE_COLOR, 0.85))
		draw_circle(c, r_core, CORE_COLOR)
		draw_circle(c - Vector2(u * 0.05, u * 0.06), r_core * 0.62, LIGHT_COLOR)
		for i in range(8):
			var a := TAU * float(i) / 8.0 + 0.2
			var d := Vector2(cos(a), sin(a))
			draw_line(c + d * r_in, c + d * r_out, RAY_COLOR, maxf(1.6, u * 0.085), true)
			draw_circle(c + d * r_out, maxf(0.9, u * 0.045), EDGE_COLOR)
