extends Control
## 玩家状态：立绘前置，等级与状态共享一行，血条压入头像右侧。
## 按 1920×1080 基准固定内部排布（由父级 VBox 的左上角锚点定位），支持其它 16:9 分辨率。
## 只负责显示，不计算生命值与经验值；数据来自 Player System。

const Kit := preload("res://ui/core/ui_kit.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const Bar := preload("res://ui/components/pp_progress_bar.gd")

const UiAssets := preload("res://ui/core/ui_assets.gd")
const BLOCK_SIZE := Vector2(396, 100)
const AVATAR_SIZE := 108.0
const STRIP_RECT := Rect2(4, 22, 378, 78)
const HP_RECT := Rect2(91, 64, 240, 27)

var _data = null
var _lv_label: Label
var _hp_bar: Control
var _status_label: Label


func _init() -> void:
	custom_minimum_size = BLOCK_SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()


func _build() -> void:
	var strip := Kit.panel("HudStatusStrip")
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	strip.position = STRIP_RECT.position
	strip.size = STRIP_RECT.size
	add_child(strip)

	var level_row := Kit.hbox(12)
	level_row.position = Vector2(103, 25)
	level_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(level_row)
	_lv_label = Kit.raw_label("", "HudTitleLabel")
	_lv_label.add_theme_font_size_override("font_size", 27)
	level_row.add_child(_lv_label)

	_status_label = Kit.raw_label("", "HudTitleLabel")
	_status_label.add_theme_font_size_override("font_size", 17)
	_status_label.add_theme_color_override("font_color", ThemeMgr.color("danger"))
	_status_label.visible = false
	_status_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	level_row.add_child(_status_label)

	_hp_bar = Bar.new()
	_hp_bar.custom_minimum_size = HP_RECT.size
	_hp_bar.size = HP_RECT.size
	_hp_bar.position = HP_RECT.position
	_hp_bar.fill_color = Color("67de30")
	_hp_bar.low_color = ThemeMgr.color("danger")
	_hp_bar.mid_color = ThemeMgr.color("accent")
	_hp_bar.bg_color = Color(0.07, 0.11, 0.08, 0.86)
	_hp_bar.show_border = false
	_hp_bar.outer_border_color = Color("151b1b", 0.95)
	_hp_bar.outer_border_width = 2.0
	_hp_bar.gradient_fill = true
	_hp_bar.text_font_size = 21
	_hp_bar.text_color = ThemeMgr.color("hud_white")
	add_child(_hp_bar)

	# 帽沿越过衬底上缘，肩部与衬底底边对齐。
	var portrait := TextureRect.new()
	var mask := ShaderMaterial.new()
	mask.shader = Kit.ROUND_RECT_SHADER
	mask.set_shader_parameter("rect_size", Vector2.ONE * AVATAR_SIZE)
	mask.set_shader_parameter("radius", 14.0)
	portrait.material = mask
	portrait.texture = UiAssets.hud_portrait()
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.size = Vector2.ONE * AVATAR_SIZE
	portrait.position = Vector2(-5, BLOCK_SIZE.y - AVATAR_SIZE)
	portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(portrait)


func bind(data) -> void:
	if _data != null:
		_disconnect_all()
	_data = data
	data.hp_changed.connect(_on_hp_changed)
	data.level_changed.connect(_on_level_changed)
	data.status_changed.connect(_on_status_changed)
	refresh()


func _disconnect_all() -> void:
	for pair in [
		[_data.hp_changed, _on_hp_changed],
		[_data.level_changed, _on_level_changed],
		[_data.status_changed, _on_status_changed],
	]:
		if pair[0].is_connected(pair[1]):
			pair[0].disconnect(pair[1])


func refresh() -> void:
	if _data == null:
		return
	var p: Dictionary = _data.player
	_lv_label.text = TranslationServer.translate("HUD_LV") % int(p["level"])
	_hp_bar.set_values(float(p["hp"]), float(p["max_hp"]))
	_hp_bar.text = TranslationServer.translate("HUD_HP") % [int(p["hp"]), int(p["max_hp"])]
	var st := str(p.get("status_key", ""))
	_status_label.visible = st != ""
	if st != "":
		_status_label.text = TranslationServer.translate("HUD_STATUS_FMT") % TranslationServer.translate(st)
	else:
		_status_label.text = ""


func _on_hp_changed(_cur: int, _max: int) -> void:
	refresh()


func _on_level_changed(_lv: int) -> void:
	refresh()


func _on_status_changed(_st: String) -> void:
	refresh()


func retranslate() -> void:
	refresh()
