extends "res://ui/core/ui_screen.gd"
## 队伍界面（Party UI）：左侧队伍成员列表，右侧成员详情与编队操作（上移 / 下移）。
## 不执行成长逻辑：等级、HP、经验、技能都来自 Party / Creature 系统（Demo: MockGameData）。

const PPButton := preload("res://ui/components/pp_button.gd")
const Bar := preload("res://ui/components/pp_progress_bar.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

var _data = null
var _bound := false
var _selected_id := ""
var _rows: Dictionary = {}
var _list: VBoxContainer
var _count_label: Label
var _detail_content: VBoxContainer
var _move_up: Button
var _move_down: Button


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("PARTY_TITLE", Vector2(1560, 860), [{"input": "Esc / B", "key": "UI_BACK"}])

	var content := Kit.hbox(20)
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(content)

	# ---- 左侧：成员列表 ----
	var left := Kit.vbox(10)
	left.custom_minimum_size = Vector2(560, 0)
	content.add_child(left)
	_count_label = Kit.fmt_label("PARTY_COUNT_FMT", [0, 0], "SmallBoldLabel")
	left.add_child(_count_label)
	var scroll := Kit.scroll()
	left.add_child(scroll)
	_list = Kit.vbox(10)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_list)

	# ---- 右侧：成员详情 ----
	var detail := Kit.card("Card")
	detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	detail.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(detail)
	var detail_col := Kit.vbox(12)
	detail.add_child(detail_col)
	_detail_content = Kit.vbox(12)
	_detail_content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	detail_col.add_child(_detail_content)
	detail_col.add_child(Kit.separator())
	var actions := Kit.hbox(12)
	actions.mouse_filter = Control.MOUSE_FILTER_IGNORE
	detail_col.add_child(actions)
	_move_up = Kit.button("PARTY_MOVE_UP", "", Vector2(150, 46))
	_move_up.name = "MoveUp"
	_move_up.pressed.connect(_on_move.bind(-1))
	actions.add_child(_move_up)
	_move_down = Kit.button("PARTY_MOVE_DOWN", "", Vector2(150, 46))
	_move_down.name = "MoveDown"
	_move_down.pressed.connect(_on_move.bind(1))
	actions.add_child(_move_down)
	actions.add_child(Kit.spacer())

	_build_footer(body, "PARTY_HINT")


func _on_open() -> void:
	if ui != null:
		_data = ui.data
	if _data != null and not _bound:
		_bound = true
		_data.party_changed.connect(_on_party_changed)
	if _data != null and not _data.party.is_empty():
		var still_there := false
		for m in _data.party:
			if str(m["id"]) == _selected_id:
				still_there = true
		if not still_there:
			_selected_id = str(_data.party[0]["id"])
	_refresh_all()


func _on_retranslate() -> void:
	if _data == null:
		return
	_rebuild_list()
	_refresh_detail()


func get_default_focus() -> Control:
	if _rows.has(_selected_id):
		return _rows[_selected_id]
	if not _rows.is_empty():
		return _rows.values()[0]
	return _move_up


# ---------------------------------------------------------------------
# 数据 → 显示
# ---------------------------------------------------------------------
func _refresh_all() -> void:
	if _data == null:
		return
	Kit.set_tr_fmt(_count_label, "PARTY_COUNT_FMT", [_data.party.size(), _data.PARTY_LIMIT])
	_rebuild_list()
	_refresh_detail()


func _rebuild_list() -> void:
	for ch in _list.get_children():
		_list.remove_child(ch)
		ch.queue_free()
	_rows.clear()
	for i in range(_data.party.size()):
		var m: Dictionary = _data.party[i]
		_list.add_child(_make_row(m, i))


func _make_row(m: Dictionary, index: int) -> Button:
	var id := str(m["id"])
	var btn := PPButton.new()
	btn.name = "Member_" + id
	btn.theme_type_variation = "RowButton"
	btn.toggle_mode = true
	btn.button_pressed = id == _selected_id
	btn.custom_minimum_size = Vector2(0, 92)
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.set_meta("no_hover_focus", true)
	btn.pressed.connect(_on_row_pressed.bind(id))
	btn.focus_entered.connect(_on_row_focus.bind(id))

	var m2 := Kit.margin(12, 14, 10, 14, 10)
	m2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m2.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	btn.add_child(m2)
	var row := Kit.hbox(14)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m2.add_child(row)

	row.add_child(Kit.icon_tex(str(m.get("icon", "creatures/cr_mystery")), 58))

	var info := Kit.vbox(4)
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(info)

	var name_row := Kit.hbox(8)
	name_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.add_child(name_row)
	var nm := Kit.raw_label(TranslationServer.translate(str(m["name_key"])), "HeadingLabel")
	nm.add_theme_font_size_override("font_size", 21)
	name_row.add_child(nm)
	if index == 0:
		name_row.add_child(Kit.chip(TranslationServer.translate("PARTY_LEADER"), "accent"))
	var st := str(m.get("status_key", ""))
	if st != "":
		name_row.add_child(Kit.chip(TranslationServer.translate(st), "danger"))

	var sub := Kit.hbox(8)
	sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.add_child(sub)
	var lv := Kit.raw_label(TranslationServer.translate("HUD_LV") % int(m["level"]), "SmallBoldLabel")
	lv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	sub.add_child(lv)
	sub.add_child(Kit.chip(TranslationServer.translate(str(m["elem_key"])), str(m.get("elem_color", "primary")), 14, _data.element_icon(str(m["elem_key"]))))

	var hp_box := Kit.vbox(4)
	hp_box.custom_minimum_size = Vector2(176, 0)
	hp_box.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hp_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(hp_box)
	var bar := Bar.new()
	bar.custom_minimum_size = Vector2(176, 18)
	bar.text_font_size = 12
	bar.set_values(float(m["hp"]), float(m["max_hp"]))
	bar.text = "%d / %d" % [int(m["hp"]), int(m["max_hp"])]
	hp_box.add_child(bar)

	_rows[id] = btn
	return btn


func _refresh_detail() -> void:
	for ch in _detail_content.get_children():
		_detail_content.remove_child(ch)
		ch.queue_free()
	if _data == null or _data.party.is_empty():
		var empty := Kit.label("PARTY_EMPTY", "BodyLabel")
		_detail_content.add_child(empty)
		_move_up.disabled = true
		_move_down.disabled = true
		return
	var m: Dictionary = _data.get_member(_selected_id)
	if m.is_empty():
		m = _data.party[0]
		_selected_id = str(m["id"])
	var idx := _index_of(_selected_id)

	# 头部：徽章 + 名称 + 属性 / 状态
	var top := Kit.hbox(16)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(top)
	var big := Kit.icon_tex(str(m.get("icon", "creatures/cr_mystery")), 108)
	top.add_child(big)
	var head_col := Kit.vbox(6)
	head_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head_col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	head_col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(head_col)
	var name_row := Kit.hbox(10)
	name_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head_col.add_child(name_row)
	var nm := Kit.raw_label(TranslationServer.translate(str(m["name_key"])), "TitleLabel")
	nm.add_theme_font_size_override("font_size", 30)
	name_row.add_child(nm)
	name_row.add_child(Kit.chip(TranslationServer.translate(str(m["elem_key"])), str(m.get("elem_color", "primary")), 15, _data.element_icon(str(m["elem_key"]))))
	if idx == 0:
		name_row.add_child(Kit.chip(TranslationServer.translate("PARTY_LEADER"), "accent", 15))
	var chips := Kit.hbox(10)
	chips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head_col.add_child(chips)
	var lv := Kit.raw_label(TranslationServer.translate("HUD_LV") % int(m["level"]), "AccentLabel")
	lv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	chips.add_child(lv)
	var st := str(m.get("status_key", ""))
	if st != "":
		chips.add_child(Kit.chip(TranslationServer.translate(st), "danger", 15))

	# HP / EXP
	var hp_row := Kit.hbox(10)
	hp_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(hp_row)
	hp_row.add_child(Kit.label("PARTY_HP", "SmallBoldLabel"))
	hp_row.add_child(Kit.spacer())
	var hp_txt := Kit.raw_label("%d / %d" % [int(m["hp"]), int(m["max_hp"])], "SmallBoldLabel")
	hp_row.add_child(hp_txt)
	var hp_bar := Bar.new()
	hp_bar.custom_minimum_size = Vector2(0, 22)
	hp_bar.text_font_size = 14
	hp_bar.set_values(float(m["hp"]), float(m["max_hp"]))
	hp_bar.text = "%d / %d" % [int(m["hp"]), int(m["max_hp"])]
	_detail_content.add_child(hp_bar)

	var exp_row := Kit.hbox(10)
	exp_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(exp_row)
	exp_row.add_child(Kit.label("PARTY_EXP", "SmallBoldLabel"))
	exp_row.add_child(Kit.spacer())
	exp_row.add_child(Kit.raw_label("%d / %d" % [int(m["exp"]), int(m["exp_max"])], "SmallLabel"))
	var exp_bar := Bar.new()
	exp_bar.custom_minimum_size = Vector2(0, 8)
	exp_bar.show_text = false
	exp_bar.smooth = false
	exp_bar.color_by_threshold = false
	exp_bar.fill_color = ThemeMgr.color("accent")
	exp_bar.bg_color = Color(ThemeMgr.color("ink"), 0.12)
	exp_bar.set_values(float(m["exp"]), float(m["exp_max"]))
	_detail_content.add_child(exp_bar)

	_detail_content.add_child(Kit.separator())

	# 特性 / 性格 / 亲密度
	var info_card := Kit.vbox(6)
	info_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(info_card)
	info_card.add_child(Kit.key_value(TranslationServer.translate("PARTY_TRAIT"), TranslationServer.translate(str(m["trait_key"]))))
	info_card.add_child(Kit.key_value(TranslationServer.translate("PARTY_NATURE"), TranslationServer.translate(str(m["nature_key"]))))
	info_card.add_child(Kit.key_value(TranslationServer.translate("PARTY_BOND"), TranslationServer.translate("PARTY_BOND_FMT") % int(m["bond"])))

	_detail_content.add_child(Kit.separator())
	_detail_content.add_child(Kit.label("PARTY_SKILLS", "SmallBoldLabel"))
	var skills_box := Kit.vbox(6)
	skills_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(skills_box)
	for sk in m.get("skills", []):
		var srow := Kit.hbox(10)
		srow.mouse_filter = Control.MOUSE_FILTER_IGNORE
		skills_box.add_child(srow)
		srow.add_child(Kit.chip(TranslationServer.translate(str(sk["elem_key"])), str(sk.get("elem_color", "primary")), 14, _data.element_icon(str(sk["elem_key"]))))
		var sk_name := Kit.raw_label(TranslationServer.translate(str(sk["name_key"])), "BodyLabel")
		sk_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		srow.add_child(sk_name)
		var pw := int(sk.get("power", 0))
		var pw_txt: String = TranslationServer.translate("PARTY_POWER_FMT") % pw if pw > 0 else TranslationServer.translate("PARTY_POWER_NONE")
		var pw_label := Kit.raw_label(pw_txt, "SmallLabel")
		pw_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		srow.add_child(pw_label)

	_move_up.disabled = idx <= 0
	_move_down.disabled = idx >= _data.party.size() - 1


# ---------------------------------------------------------------------
# 交互
# ---------------------------------------------------------------------
func _index_of(id: String) -> int:
	if _data == null:
		return -1
	for i in range(_data.party.size()):
		if str(_data.party[i]["id"]) == id:
			return i
	return -1


func _on_row_pressed(id: String) -> void:
	select_member(id)
	_sync_row_pressed()


func _on_row_focus(id: String) -> void:
	if _selected_id != id:
		select_member(id)


func select_member(id: String) -> void:
	if _data == null or _data.get_member(id).is_empty():
		return
	if _selected_id == id:
		return
	_selected_id = id
	_sync_row_pressed()
	_refresh_detail()


func _sync_row_pressed() -> void:
	for id in _rows:
		var b: Button = _rows[id]
		b.set_pressed_no_signal(id == _selected_id)


func _on_move(delta: int) -> void:
	move_selected(delta)


## 把当前成员上移 / 下移 delta 位
func move_selected(delta: int) -> void:
	if _data == null or _selected_id == "":
		return
	var idx := _index_of(_selected_id)
	if idx < 0:
		return
	var new_idx: int = _data.move_party_member(idx, delta)
	if new_idx != idx:
		_focus_row_deferred(_selected_id)


func _on_party_changed() -> void:
	if _data == null:
		return
	Kit.set_tr_fmt(_count_label, "PARTY_COUNT_FMT", [_data.party.size(), _data.PARTY_LIMIT])
	_rebuild_list()
	_refresh_detail()
	if _rows.has(_selected_id):
		_focus_row_deferred(_selected_id)


func _focus_row_deferred(id: String) -> void:
	focus_row.call_deferred(id)


func focus_row(id: String) -> void:
	if not is_open_flag:
		return
	if _rows.has(id):
		var b: Button = _rows[id]
		if b.is_visible_in_tree() and b.focus_mode != Control.FOCUS_NONE:
			b.grab_focus()


# ---------------------------------------------------------------------
# 只读接口（调试 / 自测）
# ---------------------------------------------------------------------
func selected_member_id() -> String:
	return _selected_id


func row_ids() -> Array:
	return _rows.keys()


func detail_name_text() -> String:
	for ch in _detail_content.get_children():
		if ch is HBoxContainer:
			for sub in ch.get_children():
				if sub is VBoxContainer:
					for sr in sub.get_children():
						for lbl in sr.get_children():
							if lbl is Label and lbl.theme_type_variation == "TitleLabel":
								return lbl.text
	return ""
