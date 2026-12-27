extends "res://ui/menus/collection_screen.gd"
## 背包只改变物品的显示顺序，数量、售价和使用结果均由物品系统提供。
const CATEGORY_ORDER := ["all", "recovery", "consumable", "battle", "equipment", "material", "key"]
const CATEGORY_KEYS := {
	"all": "CAT_ALL",
	"recovery": "CAT_RECOVERY",
	"consumable": "CAT_CONSUMABLE",
	"battle": "CAT_BATTLE",
	"equipment": "CAT_EQUIPMENT",
	"material": "CAT_MATERIAL",
	"key": "CAT_KEY",
}
## 原创分类图标（白色线性图标按墨色着色）
const CATEGORY_ICONS := {
	"all": "categories/cat_all",
	"recovery": "categories/cat_recovery",
	"consumable": "categories/cat_consumable",
	"battle": "categories/cat_battle",
	"equipment": "categories/cat_equipment",
	"material": "categories/cat_material",
	"key": "categories/cat_key",
}

var _use_row: HBoxContainer
var _category := "all"
var _list_mode := false
var _sorted := false
var _money_label: Label
var _view_buttons: Array[Button] = []
var use_button: Button


func _init() -> void:
	_collection(Vector2(1720, 768), Vector4(32, 28, 30, 18))


## 浏览区、物品预览共用同一选择。切换显示模式不会改变库存或当前分类。
func _layout(top: HBoxContainer) -> void:
	var store := Kit.vbox(18)
	store.size_flags_horizontal = SIZE_EXPAND_FILL
	top.add_child(store)
	var heading := Kit.hbox(16)
	heading.custom_minimum_size.y = 65
	store.add_child(heading)
	heading.add_child(Kit.icon_tex("hud/menu_inventory", 56))
	var title := _label("", 38, GuideTheme.LIGHT, true)
	Kit.set_tr(title, "INV_TITLE")
	heading.add_child(title)
	heading.add_child(Kit.spacer())
	_tabs = Kit.hbox(10)
	_tabs.size_flags_vertical = SIZE_SHRINK_CENTER
	heading.add_child(_tabs)
	var wallet := _panel_box(GuideTheme.style(Color("151e1ca8"), 24, 0, Color.TRANSPARENT, Vector4(10, 4, 17, 4)))
	wallet.size_flags_vertical = SIZE_SHRINK_CENTER
	heading.add_child(wallet)
	var row := Kit.hbox(12)
	wallet.add_child(row)
	row.add_child(Art.sprite("coin", 37))
	_money_label = _label("", 26, Color("ffe1a2"), true)
	row.add_child(_money_label)

	var categories := Kit.hbox(7)
	store.add_child(categories)
	for cat in CATEGORY_ORDER:
		var btn := Kit.toggle_button(CATEGORY_KEYS[cat], "GuideSide", Vector2(0, 52))
		btn.size_flags_horizontal = SIZE_EXPAND_FILL
		btn.add_theme_font_size_override("font_size", 20)
		btn.pressed.connect(select_category.bind(cat))
		btn.set_meta("no_hover_focus", true)
		categories.add_child(btn)
		_rows[cat] = btn
	_add_grid(store, 5, "INV_EMPTY")
	var page := _paper(Vector4(36, 18, 36, 30))
	page.custom_minimum_size.x = 596
	top.add_child(page)
	_detail = Kit.vbox(14)
	page.add_child(_detail)


func _on_open() -> void:
	_data = ui.data
	if not _bound:
		_bound = true
		_data.items_changed.connect(_on_items_changed)
		_data.money_changed.connect(_on_money_changed)
		ui.input_mgr.device_changed.connect(_device_changed)
	_refresh_all()


func _on_retranslate() -> void:
	if _bound and is_open_flag:
		_close_preview()
		_refresh_all()
		_restore_grid_focus.call_deferred()


func _device_changed(_device: String) -> void:
	if is_open_flag:
		_update_controls()
		_update_use_hint()


func _update_controls() -> void:
	_clear(_tabs)
	_clear(_footer)
	_view_buttons.clear()
	var pad: bool = _data.input_device == "pad"
	_tabs.add_child(Kit.hud_key("L" if pad else "Q", 28))
	var tray := _panel_box(GuideTheme.style(Color("ffffff1c"), 12, 1, Color("ffffff26")))
	_tabs.add_child(tray)
	var row := Kit.hbox(0)
	tray.add_child(row)
	for mode in [false, true]:
		var btn := PPButton.new()
		btn.custom_minimum_size = Vector2(72, 44)
		btn.theme_type_variation = "GuideTab"
		btn.set_meta("no_hover_focus", true)
		btn.toggle_mode = true
		btn.tooltip_text = Kit.t("GUIDE_LIST" if mode else "GUIDE_GRID")
		btn.pressed.connect(set_list_mode.bind(mode))
		row.add_child(btn)
		btn.set_pressed_no_signal(_list_mode == mode)
		_view_buttons.append(btn)
		btn.draw.connect(_draw_mode.bind(btn, mode))
	_tabs.add_child(Kit.hud_key("R" if pad else "E", 28))
	_shortcut("R", "Y", "GUIDE_SORT", toggle_sort)
	_shortcut("F", "X", "GUIDE_DETAILS", _show_details)
	_shortcut("Esc", "B", "UI_BACK", back)


func _draw_mode(btn: Button, list: bool) -> void:
	var c := btn.size * 0.5
	var color := GuideTheme.INK if btn.button_pressed else GuideTheme.LIGHT
	for y in range(3):
		var point := c + Vector2(-15, y * 9 - 12)
		if list:
			btn.draw_rect(Rect2(point, Vector2(6, 6)), color)
			btn.draw_rect(Rect2(point + Vector2(10, 0), Vector2(21, 6)), color)
		else:
			for x in range(3):
				btn.draw_rect(Rect2(point + Vector2(x * 11, 0), Vector2(8, 7)), color)


func _refresh_all() -> void:
	_on_money_changed(_data.player.money)
	_update_controls()
	_refresh_items()


func _refresh_items() -> void:
	for cat in CATEGORY_ORDER:
		var btn: Button = _rows[cat]
		btn.set_pressed_no_signal(_category == cat)
		btn.tooltip_text = "%s  ·  %d" % [Kit.t(CATEGORY_KEYS[cat]), _data.get_items(cat).size()]
	var entries: Array = _data.get_items(_category).duplicate()
	if _sorted:
		entries.sort_custom(func(a, b): return a.count > b.count if a.count != b.count else a.id < b.id)
	_populate(entries, 1 if _list_mode else 5, 79 if _list_mode else 221, _make_slot)


func _make_slot(btn: Button, it: Dictionary) -> void:
	var count := _label("×%d" % it.count, 21, GuideTheme.INK, true)
	btn.tooltip_text = Kit.t(it.name_key)
	if _list_mode:
		var row := _inside(btn, 18)
		row.add_child(Art.sprite(it.id, 65))
		row.add_child(_label(Kit.t(it.name_key), 22, GuideTheme.INK, true))
		row.add_child(Kit.spacer())
		row.add_child(count)
	else:
		var icon := Art.sprite(it.id, 132)
		btn.add_child(icon)
		Kit.pin(icon, PRESET_CENTER)
		btn.add_child(count)
		Kit.pin(count, PRESET_TOP_RIGHT, Vector2(15, 10))
		count.add_theme_color_override("font_color", GuideTheme.FAINT)
		var name_label := _label(Kit.t(it.name_key), 20, GuideTheme.INK, true)
		btn.add_child(name_label)
		Kit.pin(name_label, PRESET_CENTER_BOTTOM, Vector2(0, 17))


## 围绕物品绘制同心环与星芒，按物品分类使用不同的墨色。
func _draw_medallion(stage: Control, color: Color) -> void:
	var c := stage.size * 0.5
	stage.draw_circle(c, 135, Color(color, 0.08), true, -1, true)
	stage.draw_arc(c, 145, 0, TAU, 128, Color(color, 0.3), 2, true)
	stage.draw_arc(c, 137, 0, TAU, 128, Color(color, 0.23), 1.5, true)
	for i in range(12):
		var direction := Vector2.from_angle(i * TAU / 12.0)
		var p := c + direction * 145
		var d := direction * (13 if i % 3 == 0 else 6)
		var n := d.orthogonal() * 0.48
		stage.draw_colored_polygon(PackedVector2Array([p-d, p-n, p+d, p+n]), Color(color, 0.75))


func _refresh_detail() -> void:
	_clear(_detail)
	_use_row = null
	use_button = null
	if _selected_id == "":
		var empty := _paragraph(Kit.t("INV_DETAIL_EMPTY"))
		empty.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		empty.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		empty.size_flags_vertical = SIZE_EXPAND_FILL
		_detail.add_child(empty)
		return
	var it: Dictionary = _data.get_item(_selected_id)
	var stage := Control.new()
	stage.custom_minimum_size.y = 318
	stage.draw.connect(_draw_medallion.bind(stage, GuideTheme.T.color(it.color)))
	_detail.add_child(stage)
	var icon := Art.sprite(it.id, 238)
	stage.add_child(icon)
	Kit.pin(icon, PRESET_CENTER)
	var header := Kit.hbox(12)
	_detail.add_child(header)
	var title := _label(Kit.t(it.name_key), 33, GuideTheme.INK, true)
	title.size_flags_horizontal = SIZE_EXPAND_FILL
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	header.add_child(title)
	header.add_child(_pill(Kit.t(CATEGORY_KEYS[it.cat]), Color("867043"), CATEGORY_ICONS[it.cat]))
	_detail.add_child(Kit.separator())
	_detail.add_child(_paragraph(Kit.t(it.desc_key), 24))
	_detail.add_child(Kit.spacer(false, true))
	var meta := Kit.hbox(10)
	_detail.add_child(meta)
	meta.add_child(_label(Kit.t("GUIDE_OWNED") % it.count, 22, GuideTheme.INK, true))
	meta.add_child(Kit.spacer())
	if it.sell > 0:
		meta.add_child(Art.sprite("coin", 27))
		meta.add_child(_label(Kit.t("INV_SELL_FMT") % it.sell, 21, GuideTheme.FAINT))
	use_button = PPButton.new()
	use_button.name = "UseButton"
	use_button.theme_type_variation = "GuideUse"
	use_button.custom_minimum_size.y = 62
	use_button.set_meta("no_hover_focus", true)
	use_button.pressed.connect(_on_use_pressed)
	use_button.disabled = not it.usable or it.count <= 0
	if use_button.disabled:
		use_button.modulate.a = 0.65
	_detail.add_child(use_button)
	_use_row = _inside(use_button, 3)
	_update_use_hint()


func _update_use_hint() -> void:
	if _use_row == null:
		return
	_clear(_use_row)
	if not use_button.disabled:
		var keycap := Kit.hud_key("A" if _data.input_device == "pad" else "Enter", 30)
		keycap.badge_color = GuideTheme.INK
		keycap.text_color = GuideTheme.LIGHT
		_use_row.add_child(keycap)
	_use_row.add_child(_label(Kit.t("INV_DISABLED" if use_button.disabled else "INV_USE"), 25, GuideTheme.INK, true))


func _show_details() -> void:
	if _selected_id == "":
		return
	var it: Dictionary = _data.get_item(_selected_id)
	var col := Kit.vbox(14)
	col.add_child(_label(Kit.t(it.name_key), 32, GuideTheme.INK, true))
	col.add_child(Art.sprite(it.id, 290))
	col.add_child(_paragraph(Kit.t(it.desc_key), 25))
	col.add_child(_label(Kit.t(CATEGORY_KEYS[it.cat]) + "   ·   " + Kit.t("INV_COUNT_FMT") % it.count, 21, GuideTheme.FAINT))
	_show_preview(col)


func select_category(cat: String) -> void:
	if cat in CATEGORY_ORDER:
		_category = cat
		_refresh_items()
		_restore_grid_focus.call_deferred()


func set_list_mode(enabled: bool) -> void:
	_list_mode = enabled
	for i in _view_buttons.size():
		_view_buttons[i].set_pressed_no_signal(i == int(enabled))
		_view_buttons[i].queue_redraw()
	_refresh_items()
	_restore_grid_focus.call_deferred()


func toggle_sort() -> void:
	_sorted = not _sorted
	_refresh_items()
	_restore_grid_focus.call_deferred()
	ui.notify(Kit.t("GUIDE_SORTED" if _sorted else "GUIDE_DEFAULT"))


func _page_input(event: InputEvent) -> bool:
	if _matches(event, KEY_Q, JOY_BUTTON_LEFT_SHOULDER) or _matches(event, KEY_E, JOY_BUTTON_RIGHT_SHOULDER):
		set_list_mode(not _list_mode)
	elif _matches(event, KEY_F, JOY_BUTTON_X):
		_show_details()
	elif _matches(event, KEY_R, JOY_BUTTON_Y):
		toggle_sort()
	elif event.is_action_pressed("ui_accept") and get_viewport().gui_get_focus_owner() in _slots.values():
		if use_button != null and not use_button.disabled:
			_on_use_pressed()
	else:
		return false
	return true


func select_item(id: String) -> void:
	_select(id)


func _on_use_pressed() -> void:
	if _data == null or _selected_id == "":
		return
	var it: Dictionary = _data.get_item(_selected_id)
	var item_name := TranslationServer.translate(str(it.get("name_key", "")))
	var result: Dictionary = _data.use_item(_selected_id)
	if bool(result.get("ok", false)):
		var healed := int(result.get("healed", 0))
		var title: String = TranslationServer.translate("INV_USE_OK_FMT") % [item_name, healed] if healed > 0 else item_name
		if ui != null:
			ui.notify(title, "", "", 2.0, str(it.get("icon", "")))
	else:
		var reason := str(result.get("reason", ""))
		var msg: String = TranslationServer.translate("INV_USE_FULL") if reason == "full" else TranslationServer.translate("INV_USE_FAIL_FMT") % item_name
		if ui != null:
			ui.notify(msg, "", "!", 1.8)


func _on_items_changed() -> void:
	if is_open_flag:
		_close_preview()
		_refresh_items()
		_restore_grid_focus.call_deferred()


func _on_money_changed(money: int) -> void:
	var amount := str(money)
	var i := amount.length() - 3
	while i > 0:
		amount = amount.insert(i, ",")
		i -= 3
	_money_label.text = amount


func focus_selected_slot() -> void:
	_restore_grid_focus()


func item_count() -> int:
	return _slots.size()


func selected_item_id() -> String:
	return _selected_id
