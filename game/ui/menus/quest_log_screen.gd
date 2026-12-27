extends "res://ui/core/ui_screen.gd"
## 任务日志（Quest Log）：主线 / 支线 / 已完成分类；右侧显示任务详情并可切换追踪任务。
## 与探索 HUD 的任务追踪面板共用同一份 Quest 数据（Demo: MockGameData）；任务判定与进度由 Quest System 负责。

const PPButton := preload("res://ui/components/pp_button.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

const FILTERS := ["main", "side", "done"]
const FILTER_KEYS := {"main": "QLOG_FILTER_MAIN", "side": "QLOG_FILTER_SIDE", "done": "QLOG_FILTER_DONE"}
const KIND_KEYS := {"main": "QLOG_KIND_MAIN", "side": "QLOG_KIND_SIDE", "done": "QLOG_KIND_DONE"}
const KIND_COLORS := {"main": "accent_dark", "side": "sky", "done": "success"}

var _data = null
var _bound := false
var _filter := "main"
var _selected_id := ""
var _filter_buttons: Dictionary = {}
var _rows: Dictionary = {}
var _list: VBoxContainer
var _empty_label: Label
var _detail_content: VBoxContainer
var track_button: Button
var detail_title: Label = null


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("QLOG_TITLE", Vector2(1560, 860), [{"input": "Esc / B", "key": "UI_BACK"}])

	var content := Kit.hbox(20)
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(content)

	# ---- 左侧：分类 + 任务列表 ----
	var left := Kit.vbox(10)
	left.custom_minimum_size = Vector2(520, 0)
	content.add_child(left)
	var tabs := Kit.hbox(8)
	tabs.mouse_filter = Control.MOUSE_FILTER_IGNORE
	left.add_child(tabs)
	var group := ButtonGroup.new()
	for f in FILTERS:
		var b := Kit.toggle_button(FILTER_KEYS[f], "SideButton", Vector2(162, 44))
		b.name = "Filter_" + f
		b.button_group = group
		b.pressed.connect(_on_filter_pressed.bind(f))
		tabs.add_child(b)
		_filter_buttons[f] = b
	var scroll := Kit.scroll()
	left.add_child(scroll)
	var list_wrap := Kit.vbox(0)
	list_wrap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list_wrap)
	_empty_label = Kit.label("QLOG_EMPTY", "BodyLabel")
	_empty_label.visible = false
	list_wrap.add_child(_empty_label)
	_list = Kit.vbox(8)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_wrap.add_child(_list)

	# ---- 右侧：任务详情 ----
	var detail := Kit.card("Card")
	detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	detail.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(detail)
	var detail_col := Kit.vbox(12)
	detail.add_child(detail_col)
	_detail_content = Kit.vbox(10)
	_detail_content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	detail_col.add_child(_detail_content)
	track_button = Kit.button("QLOG_TRACK", "PrimaryButton", Vector2(0, 52))
	track_button.name = "TrackButton"
	track_button.pressed.connect(_on_track_pressed)
	detail_col.add_child(track_button)

	_build_footer(body, "QLOG_HINT")


func _on_open() -> void:
	if ui != null:
		_data = ui.data
	if _data != null and not _bound:
		_bound = true
		_data.quests_changed.connect(_on_quests_changed)
		_data.tracked_quest_changed.connect(_on_tracked_changed)
	# 默认定位到追踪中的任务所属分类
	if _data != null and _data.tracked_quest_id != "":
		var tq: Dictionary = _data.get_quest(_data.tracked_quest_id)
		if not tq.is_empty():
			_filter = str(tq["kind"])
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
	return _filter_buttons.get(_filter, null)


# ---------------------------------------------------------------------
# 数据 → 显示
# ---------------------------------------------------------------------
func _refresh_all() -> void:
	if _data == null:
		return
	for f in _filter_buttons:
		_filter_buttons[f].set_pressed_no_signal(f == _filter)
	var list: Array = _data.get_quests(_filter)
	if _selected_id == "" or not _contains(list, _selected_id):
		_selected_id = ""
		for q in list:
			if str(q["id"]) == _data.tracked_quest_id:
				_selected_id = str(q["id"])
				break
		if _selected_id == "" and not list.is_empty():
			_selected_id = str(list[0]["id"])
	_rebuild_list()
	_refresh_detail()


func _contains(list: Array, id: String) -> bool:
	for q in list:
		if str(q["id"]) == id:
			return true
	return false


func _rebuild_list() -> void:
	for ch in _list.get_children():
		_list.remove_child(ch)
		ch.queue_free()
	_rows.clear()
	if _data == null:
		return
	var list: Array = _data.get_quests(_filter)
	_empty_label.visible = list.is_empty()
	_list.visible = not list.is_empty()
	for q in list:
		_list.add_child(_make_row(q))


func _make_row(q: Dictionary) -> Button:
	var id := str(q["id"])
	var kind := str(q["kind"])
	var btn := PPButton.new()
	btn.name = "Quest_" + id
	btn.theme_type_variation = "RowButton"
	btn.toggle_mode = true
	btn.button_pressed = id == _selected_id
	btn.custom_minimum_size = Vector2(0, 72)
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.set_meta("no_hover_focus", true)
	btn.pressed.connect(_on_row_pressed.bind(id))
	btn.focus_entered.connect(_on_row_focus.bind(id))

	var m := Kit.margin(10, 14, 10, 14, 10)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	btn.add_child(m)
	var row := Kit.hbox(10)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.add_child(row)
	row.add_child(Kit.chip(TranslationServer.translate(KIND_KEYS[kind]), KIND_COLORS[kind]))
	var title := Kit.raw_label(TranslationServer.translate(str(q["title_key"])), "BodyLabel")
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	title.clip_text = true
	row.add_child(title)
	if kind != "done" and _data != null and _data.is_quest_tracked(id):
		var tag := Kit.chip(TranslationServer.translate("QLOG_TRACKED"), "primary")
		tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(tag)
	_rows[id] = btn
	return btn


func _refresh_detail() -> void:
	for ch in _detail_content.get_children():
		_detail_content.remove_child(ch)
		ch.queue_free()
	detail_title = null
	if _data == null or _selected_id == "":
		_detail_content.add_child(Kit.label("QLOG_EMPTY", "SmallLabel"))
		track_button.visible = false
		return
	var q: Dictionary = _data.get_quest(_selected_id)
	if q.is_empty():
		track_button.visible = false
		return
	var kind := str(q["kind"])
	var is_done := kind == "done"
	var tracked: bool = _data.is_quest_tracked(_selected_id)

	var head := Kit.hbox(10)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(head)
	detail_title = Kit.raw_label(TranslationServer.translate(str(q["title_key"])), "HeadingLabel")
	detail_title.name = "DetailTitle"
	detail_title.add_theme_font_size_override("font_size", 28)
	detail_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	detail_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	head.add_child(detail_title)
	var status_chip := Kit.chip(TranslationServer.translate("QLOG_STATUS_DONE" if is_done else "QLOG_STATUS_ACTIVE"), "success" if is_done else "accent", 15)
	status_chip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	head.add_child(status_chip)

	var desc := Kit.raw_label(TranslationServer.translate(str(q["desc_key"])), "BodyLabel")
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_detail_content.add_child(desc)

	_detail_content.add_child(Kit.separator())
	_detail_content.add_child(Kit.key_value(TranslationServer.translate("QLOG_GIVER"), TranslationServer.translate(str(q["giver_key"]))))

	_detail_content.add_child(Kit.separator())
	_detail_content.add_child(Kit.label("QLOG_OBJECTIVES", "SmallBoldLabel"))
	var obj_box := Kit.vbox(6)
	obj_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail_content.add_child(obj_box)
	for obj in q["objectives"]:
		var cur := int(obj["current"])
		var target := int(obj["target"])
		var done := cur >= target
		var orow := Kit.hbox(10)
		orow.mouse_filter = Control.MOUSE_FILTER_IGNORE
		obj_box.add_child(orow)
		var marker := Kit.raw_label("◆" if done else "◇", "BodyLabel")
		marker.add_theme_color_override("font_color", ThemeMgr.color("success") if done else ThemeMgr.color("primary"))
		orow.add_child(marker)
		var txt := Kit.raw_label(TranslationServer.translate(str(obj["text_key"])), "BodyLabel")
		txt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		txt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if done:
			txt.add_theme_color_override("font_color", ThemeMgr.color("ink_soft"))
		orow.add_child(txt)
		var prog := Kit.raw_label("%d / %d" % [cur, target], "SmallBoldLabel")
		prog.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		orow.add_child(prog)

	_detail_content.add_child(Kit.separator())
	_detail_content.add_child(Kit.key_value(TranslationServer.translate("QLOG_REWARD"), TranslationServer.translate(str(q["reward_key"]))))

	# 追踪按钮
	track_button.visible = true
	if is_done:
		track_button.disabled = true
		track_button.text = TranslationServer.translate("QLOG_STATUS_DONE")
	elif tracked:
		track_button.disabled = true
		track_button.text = TranslationServer.translate("QLOG_TRACKED")
	else:
		track_button.disabled = false
		track_button.text = TranslationServer.translate("QLOG_TRACK")


# ---------------------------------------------------------------------
# 交互
# ---------------------------------------------------------------------
func _on_filter_pressed(f: String) -> void:
	select_filter(f)


func select_filter(f: String) -> void:
	if not FILTERS.has(f):
		return
	if _filter == f:
		for key in _filter_buttons:
			_filter_buttons[key].set_pressed_no_signal(key == _filter)
		return
	_filter = f
	_selected_id = ""
	_refresh_all()
	_focus_selected_deferred()


func _on_row_pressed(id: String) -> void:
	select_quest(id)
	_sync_row_pressed()


func _on_row_focus(id: String) -> void:
	if _selected_id != id:
		select_quest(id)


func select_quest(id: String) -> void:
	if _data == null or _data.get_quest(id).is_empty():
		return
	_selected_id = id
	_sync_row_pressed()
	_refresh_detail()


func _sync_row_pressed() -> void:
	for id in _rows:
		_rows[id].set_pressed_no_signal(id == _selected_id)


func _on_track_pressed() -> void:
	track_selected()


func track_selected() -> void:
	if _data == null or _selected_id == "":
		return
	_data.set_tracked_quest(_selected_id)


func _on_quests_changed() -> void:
	if is_open_flag:
		_rebuild_list()
		_refresh_detail()


func _on_tracked_changed(_q: Dictionary) -> void:
	if is_open_flag:
		_rebuild_list()
		_refresh_detail()


func _focus_selected_deferred() -> void:
	focus_selected.call_deferred()


func focus_selected() -> void:
	if not is_open_flag:
		return
	if _rows.has(_selected_id):
		var b: Button = _rows[_selected_id]
		if b.is_visible_in_tree() and b.focus_mode != Control.FOCUS_NONE:
			b.grab_focus()


# ---------------------------------------------------------------------
# 只读接口（调试 / 自测）
# ---------------------------------------------------------------------
func quest_ids() -> Array:
	return _rows.keys()


func selected_quest_id() -> String:
	return _selected_id


func detail_title_text() -> String:
	return detail_title.text if detail_title != null else ""
