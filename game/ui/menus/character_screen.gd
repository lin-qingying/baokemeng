extends "res://ui/core/ui_screen.gd"
## 角色信息界面（Character UI）：玩家立绘、等级、HP、经验、基础属性、装备与角色介绍。
## 3D 角色展示橱窗（SubViewport）留到养成阶段接入。

const Bar := preload("res://ui/components/pp_progress_bar.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

var _content: HBoxContainer


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("CHAR_TITLE", Vector2(1080, 740), [{"input": "Esc / B", "key": "UI_BACK"}])
	_content = Kit.hbox(24)
	_content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(_content)
	_build_footer(body, "", "UI_BACK")


func _on_open() -> void:
	_populate()


func _on_retranslate() -> void:
	_populate()


func _data_ref():
	return ui.data if ui != null else null


func _populate() -> void:
	for ch in _content.get_children():
		_content.remove_child(ch)
		ch.queue_free()
	var data = _data_ref()
	if data == null:
		return
	var p: Dictionary = data.player

	# ---- 左：头像 / 等级 / HP / EXP ----
	var left := Kit.card("Card")
	left.custom_minimum_size = Vector2(360, 0)
	left.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_content.add_child(left)
	var left_col := Kit.vbox(12)
	left_col.alignment = BoxContainer.ALIGNMENT_CENTER
	left.add_child(left_col)

	left_col.add_child(Kit.avatar_tex(140))

	var nm := Kit.raw_label(TranslationServer.translate(str(p["name_key"])), "HeadingLabel", HORIZONTAL_ALIGNMENT_CENTER)
	nm.add_theme_font_size_override("font_size", 28)
	left_col.add_child(nm)
	left_col.add_child(Kit.raw_label(TranslationServer.translate("CHAR_LV_FMT") % int(p["level"]), "AccentLabel", HORIZONTAL_ALIGNMENT_CENTER))

	left_col.add_child(Kit.separator())
	var hp_head := Kit.hbox(8)
	hp_head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	left_col.add_child(hp_head)
	hp_head.add_child(Kit.label("CHAR_HP", "SmallBoldLabel"))
	hp_head.add_child(Kit.spacer())
	hp_head.add_child(Kit.raw_label(TranslationServer.translate("CHAR_HP_FMT") % [int(p["hp"]), int(p["max_hp"])], "SmallBoldLabel"))
	var hp_bar := Bar.new()
	hp_bar.custom_minimum_size = Vector2(0, 22)
	hp_bar.text_font_size = 14
	hp_bar.set_values(float(p["hp"]), float(p["max_hp"]))
	hp_bar.text = "%d / %d" % [int(p["hp"]), int(p["max_hp"])]
	left_col.add_child(hp_bar)

	var exp_head := Kit.hbox(8)
	exp_head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	left_col.add_child(exp_head)
	exp_head.add_child(Kit.label("CHAR_EXP", "SmallBoldLabel"))
	exp_head.add_child(Kit.spacer())
	exp_head.add_child(Kit.raw_label(TranslationServer.translate("CHAR_EXP_FMT") % [int(p["exp"]), int(p["exp_max"])], "SmallLabel"))
	var exp_bar := Bar.new()
	exp_bar.custom_minimum_size = Vector2(0, 10)
	exp_bar.show_text = false
	exp_bar.smooth = false
	exp_bar.color_by_threshold = false
	exp_bar.fill_color = ThemeMgr.color("accent")
	exp_bar.bg_color = Color(ThemeMgr.color("ink"), 0.12)
	exp_bar.set_values(float(p["exp"]), float(p["exp_max"]))
	left_col.add_child(exp_bar)

	# ---- 右：基础属性 / 装备 / 介绍 ----
	var right := Kit.vbox(16)
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_content.add_child(right)

	var stats_card := Kit.card("Card")
	stats_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_child(stats_card)
	var stats_col := Kit.vbox(10)
	stats_card.add_child(stats_col)
	stats_col.add_child(Kit.label("CHAR_STATS", "SmallBoldLabel"))
	var grid := Kit.grid(2, 28, 10)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stats_col.add_child(grid)
	for st in p["stats"]:
		var cell := Kit.vbox(4)
		cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(cell)
		var r := Kit.hbox(8)
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cell.add_child(r)
		var l := Kit.raw_label(TranslationServer.translate(str(st["key"])), "SmallLabel")
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		r.add_child(l)
		r.add_child(Kit.raw_label(str(int(st["value"])), "BodyLabel"))
		var b := Bar.new()
		b.custom_minimum_size = Vector2(0, 8)
		b.show_text = false
		b.smooth = false
		b.color_by_threshold = false
		b.fill_color = ThemeMgr.color("primary")
		b.bg_color = Color(ThemeMgr.color("ink"), 0.12)
		b.set_values(float(st["value"]), 50.0)
		cell.add_child(b)

	var eq_card := Kit.card("Card")
	eq_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_child(eq_card)
	var eq_col := Kit.vbox(8)
	eq_card.add_child(eq_col)
	eq_col.add_child(Kit.label("CHAR_EQUIP", "SmallBoldLabel"))
	for item_id in p.get("equipment", []):
		var it: Dictionary = data.get_item(str(item_id))
		if it.is_empty():
			continue
		var erow := Kit.hbox(12)
		erow.mouse_filter = Control.MOUSE_FILTER_IGNORE
		eq_col.add_child(erow)
		erow.add_child(Kit.icon_tex(str(it.get("icon", "items/item_heal")), 46))
		var ecol := Kit.vbox(1)
		ecol.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		ecol.mouse_filter = Control.MOUSE_FILTER_IGNORE
		erow.add_child(ecol)
		ecol.add_child(Kit.raw_label(TranslationServer.translate(str(it["name_key"])), "BodyLabel"))
		var d := Kit.raw_label(TranslationServer.translate(str(it["desc_key"])), "SmallLabel")
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		ecol.add_child(d)

	var intro_card := Kit.card("Card")
	intro_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	intro_card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(intro_card)
	var intro_col := Kit.vbox(8)
	intro_card.add_child(intro_col)
	intro_col.add_child(Kit.label("CHAR_INTRO", "SmallBoldLabel"))
	var intro := Kit.label("CHAR_INTRO_TEXT", "BodyLabel")
	intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	intro_col.add_child(intro)
