extends "res://ui/core/ui_screen.gd"
## 世界地图（World Map UI）：左侧地区列表 + 中央地图画布 + 右侧地点详情。
## 分层：世界地图 -> 地区地图 -> 地点详情。快速旅行是否可用由 Travel System 判断（Demo: MockGameData.can_travel），
## 地图 UI 不自己决定解锁条件。

const PPButton := preload("res://ui/components/pp_button.gd")
const Badge := preload("res://ui/components/pp_icon_badge.gd")
const Bar := preload("res://ui/components/pp_progress_bar.gd")
const CanvasScript := preload("res://ui/menus/world_map_canvas.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

var _data = null
var _bound := false
var _selected_id := ""
var _rows: Dictionary = {}
var _list: VBoxContainer
var _canvas: Control
var _detail_content: VBoxContainer
var travel_button: Button
var detail_title: Label = null


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("MAP_TITLE", Vector2(1560, 860))

	var content := Kit.hbox(18)
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(content)

	# ---- 左：地区列表 ----
	var left := Kit.vbox(8)
	left.custom_minimum_size = Vector2(270, 0)
	content.add_child(left)
	left.add_child(Kit.label("MAP_REGIONS", "SmallBoldLabel"))
	var scroll := Kit.scroll()
	left.add_child(scroll)
	_list = Kit.vbox(6)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_list)

	# ---- 中：地图画布 + 图例 ----
	var mid := Kit.vbox(10)
	mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(mid)
	_canvas = CanvasScript.new()
	_canvas.node_selected.connect(_on_canvas_selected)
	mid.add_child(_canvas)
	var legend := Kit.hbox(20)
	legend.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mid.add_child(legend)
	legend.add_child(_legend_item("primary", "●", "MAP_LEGEND_PLAYER"))
	legend.add_child(_legend_item("accent", "◆", "MAP_LEGEND_QUEST"))
	legend.add_child(_legend_item("ink_faint", "○", "MAP_LEGEND_LOCKED"))

	# ---- 右：地点详情 ----
	var detail := Kit.card("Card")
	detail.custom_minimum_size = Vector2(372, 0)
	detail.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(detail)
	var detail_col := Kit.vbox(12)
	detail.add_child(detail_col)
	_detail_content = Kit.vbox(10)
	_detail_content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	detail_col.add_child(_detail_content)
	travel_button = Kit.button("MAP_TRAVEL_DO", "PrimaryButton", Vector2(0, 52))
	travel_button.name = "TravelButton"
	travel_button.pressed.connect(_on_travel_pressed)
	detail_col.add_child(travel_button)

	_build_footer(body, "MAP_HINT")


func _legend_item(color_name: String, glyph: String, key: String) -> HBoxContainer:
	var row := Kit.hbox(6)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var badge := Badge.new()
	badge.custom_minimum_size = Vector2(20, 20)
	badge.show_ring = false
	badge.glyph = glyph
	badge.badge_color = ThemeMgr.color(color_name)
	badge.text_color = ThemeMgr.color("cream")
	badge.font_size = 11
	row.add_child(badge)
	var l := Kit.label(key, "SmallLabel")
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(l)
	return row


func _on_open() -> void:
	if ui != null:
		_data = ui.data
	if _data != null and not _bound:
		_bound = true
		_data.region_changed.connect(_on_region_changed)
	if _data != null:
		if _selected_id == "" or _data.get_region(_selected_id).is_empty():
			_selected_id = _data.current_region_id
	_refresh_all()


func _on_retranslate() -> void:
	if _data == null:
		return
	_rebuild_list()
	_canvas.queue_redraw()
	_refresh_detail()


func get_default_focus() -> Control:
	if _rows.has(_selected_id):
		return _rows[_selected_id]
	if not _rows.is_empty():
		return _rows.values()[0]
	return travel_button


# ---------------------------------------------------------------------
# 数据 → 显示
# ---------------------------------------------------------------------
func _refresh_all() -> void:
	if _data == null:
		return
	_canvas.setup(_data.regions, _data.region_links, _data.current_region_id, _selected_id)
	_rebuild_list()
	_refresh_detail()


func _rebuild_list() -> void:
	for ch in _list.get_children():
		_list.remove_child(ch)
		ch.queue_free()
	_rows.clear()
	if _data == null:
		return
	for reg in _data.regions:
		_list.add_child(_make_row(reg))


func _make_row(reg: Dictionary) -> Button:
	var id := str(reg["id"])
	var unlocked: bool = bool(reg["unlocked"])
	var btn := PPButton.new()
	btn.name = "Region_" + id
	btn.theme_type_variation = "RowButton"
	btn.toggle_mode = true
	btn.button_pressed = id == _selected_id
	btn.custom_minimum_size = Vector2(0, 54)
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.set_meta("no_hover_focus", true)
	btn.pressed.connect(_on_row_pressed.bind(id))
	btn.focus_entered.connect(_on_row_focus.bind(id))

	var m := Kit.margin(8, 12, 7, 12, 7)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	btn.add_child(m)
	var row := Kit.hbox(10)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.add_child(row)

	var icon_rel := "map/map_mystery"
	var col := "ink_faint"
	if unlocked:
		icon_rel = str(reg.get("icon", "map/map_route"))
		match str(reg["kind"]):
			"town":
				col = "accent_dark"
			"route":
				col = "primary"
			"forest":
				col = "primary_dark"
			"cave":
				col = "ink_soft"
	row.add_child(Kit.icon_tex(icon_rel, 28, ThemeMgr.color(col)))

	var nm := Kit.raw_label(_data.region_display_name(id), "BodyLabel")
	nm.add_theme_font_size_override("font_size", 18)
	nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nm.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nm.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	nm.clip_text = true
	if not unlocked:
		nm.add_theme_color_override("font_color", ThemeMgr.color("ink_faint"))
	row.add_child(nm)

	if id == _data.current_region_id:
		var here := Kit.raw_label("●", "SmallBoldLabel")
		here.add_theme_color_override("font_color", ThemeMgr.color("accent_dark"))
		here.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(here)
	elif unlocked and str(reg.get("quest_key", "")) != "":
		var qm := Kit.raw_label("◆", "SmallBoldLabel")
		qm.add_theme_color_override("font_color", ThemeMgr.color("accent_dark"))
		qm.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(qm)

	_rows[id] = btn
	return btn


func _refresh_detail() -> void:
	for ch in _detail_content.get_children():
		_detail_content.remove_child(ch)
		ch.queue_free()
	detail_title = null
	if _data == null or _selected_id == "":
		_detail_content.add_child(Kit.label("MAP_DETAIL_EMPTY", "SmallLabel"))
		travel_button.visible = false
		return
	var reg: Dictionary = _data.get_region(_selected_id)
	if reg.is_empty():
		travel_button.visible = false
		return
	var unlocked: bool = bool(reg["unlocked"])
	var is_here: bool = _selected_id == _data.current_region_id
	var travel: String = _data.can_travel(_selected_id)

	_detail_content.add_child(Kit.label("MAP_DETAIL", "SmallBoldLabel"))
	var head := Kit.hbox(8)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(head)
	detail_title = Kit.raw_label(_data.region_display_name(_selected_id), "HeadingLabel")
	detail_title.name = "DetailTitle"
	detail_title.add_theme_font_size_override("font_size", 26)
	detail_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	detail_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if not unlocked:
		detail_title.add_theme_color_override("font_color", ThemeMgr.color("ink_faint"))
	head.add_child(detail_title)
	if is_here:
		head.add_child(Kit.chip(TranslationServer.translate("MAP_TRAVEL_HERE"), "accent", 14))

	_detail_content.add_child(Kit.separator())

	if not unlocked:
		var locked := Kit.label("MAP_REGION_LOCKED", "BodyLabel")
		locked.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		locked.add_theme_color_override("font_color", ThemeMgr.color("ink_soft"))
		_detail_content.add_child(locked)
	else:
		var intro := Kit.raw_label(TranslationServer.translate(str(reg["intro_key"])), "BodyLabel")
		intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_detail_content.add_child(intro)

	_detail_content.add_child(Kit.separator())
	# 探索进度
	var exp_row := Kit.hbox(8)
	exp_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(exp_row)
	exp_row.add_child(Kit.label("MAP_EXPLORE", "SmallBoldLabel"))
	exp_row.add_child(Kit.spacer())
	exp_row.add_child(Kit.raw_label(TranslationServer.translate("MAP_EXPLORE_FMT") % int(reg["explored"]), "SmallBoldLabel"))
	var bar := Bar.new()
	bar.custom_minimum_size = Vector2(0, 10)
	bar.show_text = false
	bar.smooth = false
	bar.color_by_threshold = false
	bar.fill_color = ThemeMgr.color("primary")
	bar.bg_color = Color(ThemeMgr.color("ink"), 0.12)
	bar.set_values(float(reg["explored"]), 100.0)
	_detail_content.add_child(bar)

	# 任务信息
	var quest_key := str(reg.get("quest_key", ""))
	var quest_text := TranslationServer.translate(quest_key) if (unlocked and quest_key != "") else TranslationServer.translate("MAP_QUEST_NONE")
	_detail_content.add_child(Kit.key_value(TranslationServer.translate("MAP_QUEST"), quest_text))

	_detail_content.add_child(Kit.separator())
	# 快速旅行
	var tr_row := Kit.hbox(8)
	tr_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(tr_row)
	tr_row.add_child(Kit.label("MAP_TRAVEL", "SmallBoldLabel"))
	tr_row.add_child(Kit.spacer())
	var tr_key := "MAP_TRAVEL_HERE" if is_here else ("MAP_TRAVEL_OK" if travel == "ok" else "MAP_TRAVEL_LOCKED")
	tr_row.add_child(Kit.chip(TranslationServer.translate(tr_key), "accent" if travel == "ok" else "ink_faint", 14))

	travel_button.visible = true
	if is_here:
		travel_button.disabled = true
		travel_button.text = TranslationServer.translate("MAP_TRAVEL_HERE")
	elif travel == "ok":
		travel_button.disabled = false
		travel_button.text = TranslationServer.translate("MAP_TRAVEL_DO")
	else:
		travel_button.disabled = true
		travel_button.text = TranslationServer.translate("MAP_TRAVEL_LOCKED")


# ---------------------------------------------------------------------
# 交互
# ---------------------------------------------------------------------
func _on_row_pressed(id: String) -> void:
	select_region(id)
	_sync_rows()


func _on_row_focus(id: String) -> void:
	if _selected_id != id:
		select_region(id)


func _on_canvas_selected(id: String) -> void:
	select_region(id)
	_sync_rows()


func select_region(id: String) -> void:
	if _data == null or _data.get_region(id).is_empty():
		return
	if _selected_id == id:
		return
	_selected_id = id
	_canvas.set_selected(id)
	_sync_rows()
	_refresh_detail()


func _sync_rows() -> void:
	for id in _rows:
		_rows[id].set_pressed_no_signal(id == _selected_id)


func _on_travel_pressed() -> void:
	if _data == null or _selected_id == "":
		return
	var reg: Dictionary = _data.get_region(_selected_id)
	if _data.try_travel(_selected_id):
		var nm := TranslationServer.translate(str(reg["name_key"]))
		if ui != null:
			ui.notify(TranslationServer.translate("MAP_TRAVEL_TOAST_FMT") % nm, "", "", 2.0, "menu/menu_map")
	else:
		if ui != null:
			ui.notify(TranslationServer.translate("MAP_TRAVEL_FAIL"), "", "!", 1.8)


func _on_region_changed(_reg: Dictionary) -> void:
	if is_open_flag and _data != null:
		_canvas.set_current(_data.current_region_id)
		_rebuild_list()
		_refresh_detail()


# ---------------------------------------------------------------------
# 只读接口（调试 / 自测）
# ---------------------------------------------------------------------
func selected_region_id() -> String:
	return _selected_id


func region_rows() -> Array:
	return _rows.keys()


func detail_title_text() -> String:
	return detail_title.text if detail_title != null else ""


func map_canvas() -> Control:
	return _canvas
