extends PanelContainer
## 追踪当前任务。三行共享文字起点，说明底纹和目标列表跟随翻译后的实际行高。
const Kit := preload("res://ui/core/ui_kit.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const BOX_WIDTH := 398.0
const LEAD_WIDTH := 34.0

var _data = null
var _title_label: Label
var _desc_label: Label
var _detail: PanelContainer
var _objectives: VBoxContainer


func _init() -> void:
	theme_type_variation = "QuestBoxPanel"
	custom_minimum_size.x = BOX_WIDTH
	var col := Kit.vbox(0)
	add_child(col)

	_title_label = Kit.raw_label("", "HudQuestTitle")
	col.add_child(_line(_title_label, "quest_active", 34, 9, 6))

	_detail = Kit.panel("HudQuestDetail")
	col.add_child(_detail)
	_desc_label = Kit.raw_label("", "HudLabel")
	_desc_label.add_theme_font_size_override("font_size", 22)
	_desc_label.add_theme_constant_override("line_spacing", 1)
	# 给说明行留出渐隐区，避免末尾文字落在高亮场景上。
	var detail_line := _line(_desc_label, "quest_pin", 22, 5, 5)
	detail_line.add_theme_constant_override("margin_right", 72)
	_detail.add_child(detail_line)

	_objectives = Kit.vbox(4)
	var inset := Kit.margin(0, 54, 7, 6, 13)
	inset.add_child(_objectives)
	col.add_child(inset)
	Kit.ignore_mouse_recursive(self)


## 图标与第一行文字对齐，长文本换行后保留悬挂缩进。
func _line(label: Label, icon: String, px: int, top: int, bottom: int) -> Control:
	var inset := Kit.margin(0, 10, top, 6, bottom)
	var row := Kit.hbox(10)
	inset.add_child(row)
	var lead := CenterContainer.new()
	lead.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	lead.custom_minimum_size = Vector2(LEAD_WIDTH, 34 if px == 34 else 28)
	lead.add_child(Kit.icon_tex("hud/" + icon, px))
	row.add_child(lead)
	_wrap(label)
	row.add_child(label)
	return inset


func _wrap(label: Label) -> void:
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.size_flags_vertical = Control.SIZE_SHRINK_CENTER


func bind(data) -> void:
	_data = data
	data.quests_changed.connect(_on_quests_changed)
	data.tracked_quest_changed.connect(_on_tracked_changed)
	refresh()


func refresh() -> void:
	if _data == null:
		return
	var q: Dictionary = _data.get_tracked_quest()
	for child in _objectives.get_children():
		_objectives.remove_child(child)
		child.queue_free()
	_detail.visible = not q.is_empty()
	_objectives.get_parent().visible = not q.is_empty()
	if q.is_empty():
		_title_label.text = TranslationServer.translate("HUD_QUEST_NONE")
		_title_label.add_theme_color_override("font_color", ThemeMgr.color("hud_white"))
		return

	_title_label.remove_theme_color_override("font_color")
	_title_label.text = TranslationServer.translate(str(q["title_key"]))
	_desc_label.text = TranslationServer.translate(str(q["desc_key"]))
	for obj in q["objectives"]:
		var cur := int(obj["current"])
		var target := int(obj["target"])
		var done := cur >= target
		var row := Kit.hbox(7)
		row.add_child(Kit.icon_tex("hud/quest_done" if done else "hud/quest_goal", 18))
		var text := Kit.raw_label(TranslationServer.translate(str(obj["text_key"])) + " (%d/%d)" % [cur, target], "HudLabel")
		text.add_theme_font_size_override("font_size", 22)
		_wrap(text)
		if done:
			text.add_theme_color_override("font_color", Color("a9f29b"))
		row.add_child(text)
		Kit.ignore_mouse_recursive(row)
		_objectives.add_child(row)


func tracked_title() -> String:
	return _title_label.text


func _on_quests_changed() -> void:
	refresh()


func _on_tracked_changed(_q: Dictionary) -> void:
	refresh()


func retranslate() -> void:
	refresh()
