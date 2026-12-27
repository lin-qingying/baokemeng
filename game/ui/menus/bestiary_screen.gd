extends "res://ui/menus/collection_screen.gd"
## 图鉴：状态与属性取交集。未发现条目仅公开编号和剪影。
const FILTERS := ["all", "seen", "caught"]
const FILTER_KEYS := ["BEST_FILTER_ALL", "BEST_FILTER_SEEN", "BEST_FILTER_CAUGHT"]
var _progress: Label
var _filters := {}
var _filter := "all"
var _element := ""
var _tab_buttons := {}
var detail_title: Label
var detail_desc: Label


func _init() -> void:
	_collection(Vector2(1720, 810), Vector4(32, 28, 30, 18))


## 展开式图鉴。左页的浏览顺序固定，右页独立呈现栖息环境与记录。
func _layout(top: HBoxContainer) -> void:
	var index := Kit.vbox(18)
	index.size_flags_horizontal = SIZE_EXPAND_FILL
	top.add_child(index)
	var heading := Kit.hbox(15)
	heading.custom_minimum_size.y = 65
	index.add_child(heading)
	heading.add_child(Art.sprite("book", 61))
	var title := _label("", 38, GuideTheme.LIGHT, true)
	Kit.set_tr(title, "BEST_TITLE")
	heading.add_child(title)
	heading.add_child(Kit.spacer())
	_progress = _label("", 22, Color("f8de9b"))
	heading.add_child(_progress)
	_tabs = Kit.hbox(8)
	index.add_child(_tabs)
	for i in FILTERS.size():
		var btn := Kit.toggle_button(FILTER_KEYS[i], "GuideSide", Vector2(136, 52))
		btn.set_meta("no_hover_focus", true)
		btn.pressed.connect(select_filter.bind(FILTERS[i]))
		_filters[FILTERS[i]] = btn
		_tabs.add_child(btn)
	_tabs.add_child(Kit.spacer())
	_add_grid(index, 4, "BEST_EMPTY")
	var page := _paper(Vector4.ONE * 10)
	page.custom_minimum_size.x = 704
	top.add_child(page)
	_detail = Kit.vbox(0)
	page.add_child(_detail)


func _on_open() -> void:
	_data = ui.data
	if not _bound:
		_bound = true
		_data.bestiary_changed.connect(_refresh_all)
		ui.input_mgr.device_changed.connect(_device_changed)
		_build_elements()
	_refresh_all()


func _build_elements() -> void:
	for key in GuideTheme.ELEMENTS:
		var btn := PPButton.new()
		btn.name = key
		btn.theme_type_variation = "GuideTab"
		btn.custom_minimum_size = Vector2(52, 52)
		btn.toggle_mode = true
		btn.set_meta("no_hover_focus", true)
		btn.pressed.connect(select_element.bind(key))
		var badge := _element_badge(key, 25)
		btn.add_child(badge)
		Kit.pin(badge, PRESET_CENTER)
		Kit.ignore_mouse_recursive(badge)
		_tabs.add_child(btn)
		_tab_buttons[key] = btn


func _device_changed(_device: String) -> void:
	if is_open_flag:
		_refresh_footer()


func _on_retranslate() -> void:
	if _bound:
		_close_preview()
		_refresh_all()


func _refresh_all() -> void:
	if not is_open_flag:
		return
	var focused_slot := get_viewport().gui_get_focus_owner() in _slots.values() or _expanded
	if _expanded:
		_close_preview()
	var entries: Array = _data.get_bestiary(_filter)
	var counts: Dictionary = _data.bestiary_counts()
	_progress.text = Kit.t("BEST_PROGRESS_FMT") % [counts.seen, counts.total, counts.caught, counts.total]
	for f in _filters:
		_filters[f].set_pressed_no_signal(f == _filter)
	for key in _tab_buttons:
		var btn: Button = _tab_buttons[key]
		btn.set_pressed_no_signal(_element == key)
		var n := 0
		for e in entries:
			if e.status != "unknown" and e.elem_key == key:
				n += 1
		btn.tooltip_text = "%s  ·  %d" % [Kit.t(key), n]
		btn.modulate.a = 1.0 if n > 0 or _element == key else 0.48
	if _element != "":
		entries = entries.filter(func(e): return e.status != "unknown" and e.elem_key == _element)
	_populate(entries, 4, 247, _make_slot)
	_refresh_footer()
	if focused_slot:
		_restore_grid_focus.call_deferred()


func _refresh_footer() -> void:
	_clear(_footer)
	_shortcut("Q E", "L R", "GUIDE_SWITCH", _cycle.bind(1))
	_footer.add_child(Kit.spacer())
	if _selected_id != "":
		var e: Dictionary = _data.get_creature(_selected_id)
		if e.status != "unknown" and e.habitat_key != "":
			_shortcut("H", "X", "GUIDE_HABITAT", _show_habitat)
		_shortcut("Enter", "A", "GUIDE_DETAILS", _show_details)
	_shortcut("Esc", "B", "UI_BACK", back)


func _make_slot(btn: Button, e: Dictionary) -> void:
	var unknown: bool = e.status == "unknown"
	var no_label := _label(Kit.t("BEST_NO_FMT") % e.no, 19, GuideTheme.FAINT, true)
	btn.add_child(no_label)
	Kit.pin(no_label, PRESET_TOP_LEFT, Vector2(16, 12))
	var portrait := Art.sprite(e.id, 175)
	btn.add_child(portrait)
	Kit.pin(portrait, PRESET_CENTER)
	if unknown:
		Art.tint(portrait, Color("88857f"))
		btn.self_modulate = Color("e3e1df")
	else:
		var elem := _element_badge(e.elem_key, 21)
		btn.add_child(elem)
		Kit.pin(elem, PRESET_TOP_RIGHT, Vector2(14, 12))
		if e.status == "caught":
			var check := Kit.icon_tex("hud/quest_done", 19)
			Art.tint(check, Color("76a54c"))
			btn.add_child(check)
			Kit.pin(check, PRESET_BOTTOM_RIGHT, Vector2(15, 17))
	var title := _label(Kit.t("BEST_UNKNOWN_NAME" if unknown else e.name_key), 23, GuideTheme.FAINT if unknown else GuideTheme.INK, true)
	btn.add_child(title)
	Kit.pin(title, PRESET_CENTER_BOTTOM, Vector2(0, 13))


func _element_badge(key: String, px: int) -> Control:
	var badge := _panel_box(GuideTheme.style(GuideTheme.ELEMENTS[key], 20, 0, Color.TRANSPARENT, Vector4.ONE * 5))
	var icon := Kit.icon_tex(_data.element_icon(key), px)
	Art.tint(icon, Color.WHITE)
	badge.add_child(icon)
	return badge


func _refresh_detail() -> void:
	_clear(_detail)
	detail_title = null
	detail_desc = null
	if _selected_id == "":
		var empty := Kit.vbox(18)
		empty.size_flags_vertical = SIZE_EXPAND_FILL
		empty.alignment = BoxContainer.ALIGNMENT_CENTER
		_detail.add_child(empty)
		empty.add_child(Art.sprite("book", 165))
		var reset := Kit.button("GUIDE_RESET", "GuideUse", Vector2(245, 54))
		reset.size_flags_horizontal = SIZE_SHRINK_CENTER
		reset.pressed.connect(select_filter.bind("all"))
		empty.add_child(reset)
		return
	var e: Dictionary = _data.get_creature(_selected_id)
	var unknown: bool = e.status == "unknown"
	var stage := Control.new()
	stage.custom_minimum_size.y = 395
	_detail.add_child(stage)
	if not unknown and e.habitat_key != "":
		var scene := Art.landscape(e.habitat_key, "vignette")
		stage.add_child(scene)
		Kit.full_rect(scene)
	var shadow := TextureRect.new()
	var wash := GradientTexture2D.new()
	wash.fill = GradientTexture2D.FILL_RADIAL
	wash.fill_from = Vector2(0.5, 0.5)
	wash.fill_to = Vector2(1, 0.5)
	wash.gradient = Gradient.new()
	wash.gradient.colors = PackedColorArray([Color("25190099"), Color("25190000")])
	shadow.texture = wash
	shadow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shadow.custom_minimum_size = Vector2(278, 54)
	stage.add_child(shadow)
	Kit.pin(shadow, PRESET_CENTER_BOTTOM, Vector2(0, 35))
	var portrait := Art.sprite(e.id, 308)
	stage.add_child(portrait)
	Kit.pin(portrait, PRESET_CENTER_BOTTOM, Vector2(0, 47))
	if unknown:
		Art.tint(portrait, Color("908b81"))
	var number := _pill(Kit.t("BEST_NO_FMT") % e.no, Color("20322cce"))
	stage.add_child(number)
	Kit.pin(number, PRESET_TOP_LEFT, Vector2(20, 18))

	var inset := Kit.margin(0, 28, 4, 28, 21)
	inset.size_flags_vertical = SIZE_EXPAND_FILL
	_detail.add_child(inset)
	var copy := Kit.vbox(14)
	inset.add_child(copy)
	var header := Kit.hbox(16)
	copy.add_child(header)
	detail_title = _label(Kit.t("BEST_UNKNOWN_NAME" if unknown else e.name_key), 38, GuideTheme.INK, true)
	header.add_child(detail_title)
	if not unknown:
		header.add_child(_pill(Kit.t(e.elem_key), GuideTheme.ELEMENTS[e.elem_key].darkened(0.25), _data.element_icon(e.elem_key)))
	header.add_child(Kit.spacer())
	var status := "BEST_STATUS_" + str(e.status).to_upper()
	header.add_child(_label(Kit.t(status), 22, Color("54743e") if e.status == "caught" else GuideTheme.FAINT, true))
	copy.add_child(Kit.separator())
	detail_desc = _paragraph(Kit.t("BEST_UNKNOWN_DESC" if unknown else e.desc_key), 25)
	detail_desc.add_theme_constant_override("line_spacing", 6)
	copy.add_child(detail_desc)
	copy.add_child(Kit.spacer(false, true))
	var habitat := _panel_box(GuideTheme.style(Color("eadfc9"), 13, 1, Color("d9c7a7"), Vector4(18, 15, 18, 15)))
	copy.add_child(habitat)
	var row := Kit.hbox(13)
	habitat.add_child(row)
	var pin := Kit.icon_tex("hud/quest_pin", 28)
	Art.tint(pin, Color("7f744f"))
	row.add_child(pin)
	row.add_child(_label(Kit.t("BEST_HABITAT"), 21, GuideTheme.FAINT))
	row.add_child(Kit.spacer())
	var location := "BEST_HABITAT_UNKNOWN" if unknown or e.habitat_key == "" else str(e.habitat_key)
	row.add_child(_label(Kit.t(location), 23, GuideTheme.INK, true))


func get_default_focus() -> Control:
	if _slots.is_empty():
		return _tab_buttons[_element] if _element != "" else _filters[_filter]
	return super.get_default_focus()


func _select(id: String) -> void:
	var before := _selected_id
	super._select(id)
	if before != _selected_id:
		_refresh_footer()


func _show_habitat() -> void:
	var e: Dictionary = _data.get_creature(_selected_id)
	if e.is_empty() or e.status == "unknown" or e.habitat_key == "":
		return
	var col := Kit.vbox(18)
	col.add_child(_label(Kit.t(e.habitat_key), 30, GuideTheme.INK, true))
	var scene := Art.landscape(e.habitat_key, "full")
	scene.custom_minimum_size = Vector2(832, 468)
	col.add_child(scene)
	_show_preview(col)


func _show_details() -> void:
	if _selected_id == "":
		return
	var col := Kit.vbox(14)
	col.add_child(_label(detail_title.text, 32, GuideTheme.INK, true))
	var icon := Art.sprite(_selected_id, 320)
	if _data.get_creature(_selected_id).status == "unknown":
		Art.tint(icon, Color("88857f"))
	col.add_child(icon)
	col.add_child(_paragraph(detail_desc.text, 25))
	_show_preview(col)


func select_filter(f: String) -> void:
	if f in FILTERS:
		_filter = f
		_element = ""
		_refresh_all()
		_restore_grid_focus.call_deferred()


func select_element(key: String) -> void:
	if key == "" or _tab_buttons.has(key):
		_element = "" if key == _element else key
		_refresh_all()
		_restore_grid_focus.call_deferred()


func _cycle(direction: int) -> void:
	select_filter(FILTERS[posmod(FILTERS.find(_filter) + direction, FILTERS.size())])


func _page_input(event: InputEvent) -> bool:
	if _matches(event, KEY_Q, JOY_BUTTON_LEFT_SHOULDER):
		_cycle(-1)
	elif _matches(event, KEY_E, JOY_BUTTON_RIGHT_SHOULDER):
		_cycle(1)
	elif _matches(event, KEY_H, JOY_BUTTON_X):
		_show_habitat()
	elif event.is_action_pressed("ui_accept") and get_viewport().gui_get_focus_owner() in _slots.values():
		_show_details()
	else:
		return false
	return true


func select_entry(id: String) -> void:
	_select(id)


func focus_selected() -> void:
	_restore_grid_focus()


# 只读接口（调试 / 自测）
# ---------------------------------------------------------------------
func entry_count() -> int:
	return _slots.size()


func selected_entry_id() -> String:
	return _selected_id


func detail_name_text() -> String:
	return detail_title.text if detail_title != null else ""


func detail_desc_text() -> String:
	return detail_desc.text if detail_desc != null else ""


func select_filter_for_test(f: String) -> void:
	select_filter(f)
