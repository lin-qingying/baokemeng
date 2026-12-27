extends "res://ui/core/ui_screen.gd"
## 系统菜单（System Menu）：角色信息 / 设置 / 存档 / 返回标题。
## 角色与设置打开对应功能界面；存档与返回标题将在后续阶段接入（先给出明确提示，不做假功能）。

const PPButton := preload("res://ui/components/pp_button.gd")
const Badge := preload("res://ui/components/pp_icon_badge.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const UiAssets := preload("res://ui/core/ui_assets.gd")

const ENTRIES := [
	{"id": "character", "icon": "system/sys_character", "color": "primary", "title_key": "SYS_CHARACTER", "desc_key": "SYS_CHARACTER_DESC", "action": "open"},
	{"id": "settings", "icon": "system/sys_settings", "color": "sky", "title_key": "SYS_SETTINGS", "desc_key": "SYS_SETTINGS_DESC", "action": "open"},
	{"id": "save", "icon": "system/sys_save", "color": "accent_dark", "title_key": "SYS_SAVE", "desc_key": "SYS_SAVE_DESC", "action": "later"},
	{"id": "title_screen", "icon": "system/sys_title", "color": "ink_soft", "title_key": "SYS_TITLE_SCREEN", "desc_key": "SYS_TITLE_SCREEN_DESC", "action": "later"},
]

var _rows: Array = []


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("SYS_TITLE", Vector2(960, 680), [{"input": "Esc / B", "key": "UI_BACK"}])
	var list := Kit.vbox(12)
	list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(list)
	for e in ENTRIES:
		list.add_child(_make_row(e))
	_build_footer(body, "SYS_HINT")


func _make_row(e: Dictionary) -> Button:
	var id := str(e["id"])
	var btn := PPButton.new()
	btn.name = "Sys_" + id
	btn.theme_type_variation = "RowButton"
	btn.custom_minimum_size = Vector2(0, 88)
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.set_meta("no_hover_focus", true)
	btn.pressed.connect(_on_row_pressed.bind(e))

	var m := Kit.margin(12, 16, 10, 16, 10)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	btn.add_child(m)
	var row := Kit.hbox(14)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.add_child(row)

	var badge := Badge.new()
	badge.custom_minimum_size = Vector2(50, 50)
	badge.radius_mode = "rounded"
	badge.glyph = ""
	badge.icon = UiAssets.icon(str(e["icon"]))
	badge.icon_tint = true
	badge.icon_ratio = 0.56
	badge.text_color = ThemeMgr.color("cream")
	badge.badge_color = ThemeMgr.color(str(e["color"]))
	badge.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(badge)

	var col := Kit.vbox(2)
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(col)
	var title := Kit.label(str(e["title_key"]), "HeadingLabel")
	title.add_theme_font_size_override("font_size", 21)
	col.add_child(title)
	col.add_child(Kit.label(str(e["desc_key"]), "SmallLabel"))

	var chevron := Kit.raw_label("›", "HeadingLabel")
	chevron.add_theme_color_override("font_color", ThemeMgr.color("ink_faint"))
	chevron.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(chevron)

	_rows.append(btn)
	return btn


func _on_row_pressed(e: Dictionary) -> void:
	if str(e["action"]) == "open":
		if ui != null:
			ui.open_ui(StringName(str(e["id"])))
	else:
		if ui != null:
			ui.notify(TranslationServer.translate("SYS_LATER_TOAST"), TranslationServer.translate(str(e["title_key"])), "", 1.8, str(e["icon"]))


func get_default_focus() -> Control:
	return _rows[0] if not _rows.is_empty() else null
