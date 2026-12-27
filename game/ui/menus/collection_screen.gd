extends "res://ui/core/ui_screen.gd"
## 共用收藏菜单骨架。筛选、条目和资料由各页面注入，焦点与返回仍由 UIManager 管理。
const Art := preload("res://ui/core/collection_art.gd")
const GuideTheme := preload("res://ui/core/collection_theme.gd")
const PPButton := preload("res://ui/components/pp_button.gd")

var _data
var _bound := false
var _tabs: HBoxContainer
var _footer: HBoxContainer
var _detail: VBoxContainer
var _grid: GridContainer
var _scroll: ScrollContainer
var _empty_label: Label
var _slot_height: float
var _slots := {}
var _rows := {}
var _selected_id := ""
var _expanded := false
var _preview: Control
var _preview_focus: Control


func _collection(panel_size: Vector2, padding: Vector4) -> void:
	GuideTheme.install(self)
	var shade := _make_dimmer(1.0)
	shade.color = Color.WHITE
	obscures_lower_menus = true
	var blur := ShaderMaterial.new()
	blur.shader = preload("res://shaders/menu_world_blur.gdshader")
	shade.material = blur
	_panel = PanelContainer.new()
	_panel.custom_minimum_size = panel_size
	_panel.add_theme_stylebox_override("panel", GuideTheme.style(Color("263430f2"), 32, 3, Color("b7b89f"), padding))
	Art.paper(_panel)
	add_child(_panel)
	Kit.pin(_panel, Control.PRESET_CENTER)
	_panel.draw.connect(_draw_leaves)
	var col := Kit.vbox(10)
	_panel.add_child(col)
	var top := Kit.hbox(24)
	col.add_child(top)
	_layout(top)
	top.size_flags_vertical = SIZE_EXPAND_FILL
	_footer = Kit.hbox(24)
	_footer.alignment = BoxContainer.ALIGNMENT_END
	_footer.custom_minimum_size.y = 38
	col.add_child(_footer)


## 子类分别组织资料页与物品操作区。
func _layout(_top: HBoxContainer) -> void:
	pass


func _add_grid(mid: Control, columns: int, empty_key: String) -> void:
	var tray := _panel_box(GuideTheme.style(Color("18241f77"), 17, 1, Color("ffffff30"), Vector4.ONE * 10))
	tray.size_flags_vertical = SIZE_EXPAND_FILL
	mid.add_child(tray)
	_scroll = Kit.scroll()
	_scroll.follow_focus = true
	_scroll.resized.connect(_fit_rows)
	tray.add_child(_scroll)
	_grid = Kit.grid(columns, 10, 10)
	_grid.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(_grid)
	_empty_label = _label("", 23, GuideTheme.LIGHT)
	_empty_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_empty_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	Kit.set_tr(_empty_label, empty_key)
	tray.add_child(_empty_label)


## 页边藤叶使用面板局部坐标，不覆盖分类按钮的点击区。
func _draw_leaves() -> void:
	for origin: Vector2 in [Vector2(15, _panel.size.y - 16), Vector2(_panel.size.x - 15, 16)]:
		var dx := 1.0 if origin.x < 20 else -1.0
		var ink := Color("94b98988")
		for axis: Vector2 in [Vector2.RIGHT, Vector2.UP]:
			var tip := origin + axis * dx * 70
			_panel.draw_line(origin, tip, ink, 1.4, true)
			for i in range(4):
				var start := origin + axis * dx * (i * 17 + 4)
				var mid := start + axis * dx * 9 + axis.orthogonal() * dx * (4 if i % 2 else -4)
				var d := mid - start
				var n := d.orthogonal() * 0.41
				var points := PackedVector2Array([start, mid-d*0.45+n*0.8, mid+n, mid+d, mid-n, mid-d*0.45-n*0.8])
				_panel.draw_colored_polygon(points, ink)


func _panel_box(style: StyleBox) -> PanelContainer:
	var box := PanelContainer.new()
	box.add_theme_stylebox_override("panel", style)
	return box


func _paper(pad: Vector4) -> PanelContainer:
	var box := _panel_box(GuideTheme.style(GuideTheme.PAPER, 18, 3, Color("ddceb4"), pad))
	Art.paper(box)
	box.draw.connect(func():
		var frame := GuideTheme.style(Color.TRANSPARENT, 13, 1, Color("c9af7f99"))
		box.draw_style_box(frame, Rect2(Vector2.ZERO, box.size).grow(-7))
		for x in [13, box.size.x - 13]:
			for y in [13, box.size.y - 13]:
				box.draw_arc(Vector2(x,y), 5, 0, TAU, 16, Color("c9af7f"), 2, true)
	)
	return box


func _label(text: String, px: int, color := GuideTheme.INK, bold := false) -> Label:
	var label := Kit.raw_label(text, "HeadingLabel" if bold else "BodyLabel")
	label.add_theme_font_size_override("font_size", px)
	label.add_theme_color_override("font_color", color)
	label.size_flags_vertical = SIZE_SHRINK_CENTER
	label.mouse_filter = MOUSE_FILTER_IGNORE
	return label


func _paragraph(text: String, px := 23) -> Label:
	var l := _label(text, px)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = SIZE_EXPAND_FILL
	return l


func _pill(text: String, color: Color, icon := "") -> Control:
	var box := _panel_box(GuideTheme.style(color, 18, 0, Color.TRANSPARENT, Vector4(14, 3, 16, 3)))
	box.size_flags_horizontal = SIZE_SHRINK_BEGIN
	box.size_flags_vertical = SIZE_SHRINK_CENTER
	var row := Kit.hbox(7)
	box.add_child(row)
	if icon != "":
		var tex := Kit.icon_tex(icon, 22)
		Art.tint(tex, Color.WHITE)
		row.add_child(tex)
	row.add_child(_label(text, 19, GuideTheme.LIGHT, true))
	return box


func _inside(btn: Button, pad: int) -> HBoxContainer:
	var row := Kit.hbox(11)
	row.mouse_filter = MOUSE_FILTER_IGNORE
	btn.add_child(row)
	Kit.full_rect(row)
	row.offset_left = pad
	row.offset_right = -pad
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	return row


func _clear(parent: Node) -> void:
	for child in parent.get_children():
		parent.remove_child(child)
		child.queue_free()


## 只在筛选或数据变化时重建格子，悬停仅更新当前详情。
func _populate(entries: Array, columns: int, slot_height: float, maker: Callable) -> void:
	_slot_height = slot_height
	_clear(_grid)
	_slots.clear()
	_grid.columns = columns
	_grid.visible = not entries.is_empty()
	_empty_label.visible = entries.is_empty()
	_scroll.scroll_vertical = 0
	for entry in entries:
		var id := str(entry["id"])
		var btn := PPButton.new()
		btn.name = "Entry_" + id
		btn.custom_minimum_size = Vector2(0, slot_height)
		btn.size_flags_horizontal = SIZE_EXPAND_FILL
		btn.focus_entered.connect(_select.bind(id))
		btn.pressed.connect(_select.bind(id))
		Art.paper(btn)
		_grid.add_child(btn)
		_slots[id] = btn
		maker.call(btn, entry)
		for node in btn.get_children():
			Kit.ignore_mouse_recursive(node)
	# 不足一行时保留空列宽度，单个条目与全部视图使用相同卡片比例。
	for i in range(entries.size(), columns):
		_grid.add_child(Kit.spacer())
	_fit_rows()
	if not _slots.has(_selected_id):
		_selected_id = str(entries[0]["id"]) if not entries.is_empty() else ""
	_mark_selection()
	_refresh_detail()


## 两排网格按滚动区实际高度均分，更多条目向下滚动；列表使用自身行高。
func _fit_rows() -> void:
	if _grid == null or _grid.columns == 1 or _scroll.size.y <= 0:
		return
	var gap := _grid.get_theme_constant("v_separation")
	var height := maxf(_slot_height, floorf((_scroll.size.y - gap) * 0.5))
	for btn in _slots.values():
		btn.custom_minimum_size.y = height


func _mark_selection() -> void:
	for id in _slots:
		_slots[id].theme_type_variation = "GuideSelected" if id == _selected_id else "GuideSlot"


func _select(id: String) -> void:
	if _slots.has(id) and id != _selected_id:
		_selected_id = id
		_mark_selection()
		_refresh_detail()


func _refresh_detail() -> void:
	pass


func get_default_focus() -> Control:
	if _slots.has(_selected_id):
		return _slots[_selected_id]
	for entry in _rows.values():
		if entry.button_pressed:
			return entry
	return null


func _restore_grid_focus() -> void:
	if is_open_flag and ui.top_ui() == screen_id and not _expanded:
		focus_default()
		# 重建列表后，等滚动条取得新高度再定位，避免保留了选中项却仍显示第一行。
		await get_tree().process_frame
		if is_open_flag and _slots.has(_selected_id) and _slots[_selected_id].has_focus():
			_scroll.ensure_control_visible(_slots[_selected_id])


func _shortcut(kbd: String, pad: String, key: String, action: Callable) -> void:
	var btn := PPButton.new()
	btn.theme_type_variation = "GuideLink"
	btn.set_meta("no_hover_focus", true)
	_footer.add_child(btn)
	var row := _inside(btn, 6)
	for cap in (pad if _data.input_device == "pad" else kbd).split(" "):
		row.add_child(Kit.hud_key(cap, 28))
	row.add_child(_label(Kit.t(key), 22, GuideTheme.LIGHT))
	btn.custom_minimum_size = Vector2(row.get_combined_minimum_size().x + 22, 38)
	btn.pressed.connect(action)


## 大图在同一页面内打开，关闭后回到原先的手柄焦点。
func _show_preview(content: Control) -> void:
	_preview_focus = get_viewport().gui_get_focus_owner()
	_expanded = true
	_panel.hide()
	_preview = _paper(Vector4(34, 26, 34, 26))
	_preview.custom_minimum_size.x = 900
	add_child(_preview)
	Kit.pin(_preview, PRESET_CENTER)
	var col := Kit.vbox(18)
	_preview.add_child(col)
	col.add_child(content)
	var close := Kit.button("GUIDE_CLOSE", "GuideUse", Vector2(240, 50))
	close.size_flags_horizontal = SIZE_SHRINK_CENTER
	close.pressed.connect(_close_preview)
	col.add_child(close)
	close.grab_focus()


func _close_preview() -> void:
	if not _expanded:
		return
	_expanded = false
	remove_child(_preview)
	_preview.queue_free()
	_panel.show()
	if is_open_flag and is_instance_valid(_preview_focus) and _preview_focus.is_visible_in_tree():
		_preview_focus.grab_focus()


func _on_close() -> void:
	_close_preview()


func _input(event: InputEvent) -> void:
	if not is_open_flag or ui.top_ui() != screen_id:
		return
	if _expanded:
		if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pp_cancel"):
			_close_preview()
			get_viewport().set_input_as_handled()
		return
	if event.is_pressed() and not event.is_echo() and _page_input(event):
		# 页面快捷键会提前消费事件，仍需让键位提示跟随实际输入源。
		if event is InputEventJoypadButton:
			ui.input_mgr.force_device("pad")
		elif event is InputEventKey:
			ui.input_mgr.force_device("kbd")
		get_viewport().set_input_as_handled()


func _page_input(_event: InputEvent) -> bool:
	return false


func _matches(event: InputEvent, key: Key, pad: JoyButton) -> bool:
	return (event is InputEventKey and event.keycode == key) or (event is InputEventJoypadButton and event.button_index == pad)
