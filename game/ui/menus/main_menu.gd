extends "res://ui/core/ui_screen.gd"
## 主菜单（Menu UI 入口）：统一的主菜单界面，六个一级入口（图鉴 / 背包 / 队伍 / 任务 / 地图 / 菜单）。
## 入口由 data/ui/menu_config.json 驱动；选择后通过 UIRouter 压入对应界面，返回时回到本界面并恢复焦点。

const Badge := preload("res://ui/components/pp_icon_badge.gd")
const UiAssets := preload("res://ui/core/ui_assets.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const MENU_CONFIG_PATH := "res://data/ui/menu_config.json"
const FALLBACK_ENTRIES := [
	{"id": "bestiary", "icon": "menu/menu_bestiary", "color": "sky", "title_key": "UI_ENTRY_BESTIARY", "desc_key": "UI_ENTRY_BESTIARY_DESC"},
	{"id": "inventory", "icon": "menu/menu_inventory", "color": "primary", "title_key": "UI_ENTRY_INVENTORY", "desc_key": "UI_ENTRY_INVENTORY_DESC"},
	{"id": "party", "icon": "menu/menu_party", "color": "accent_dark", "title_key": "UI_ENTRY_PARTY", "desc_key": "UI_ENTRY_PARTY_DESC"},
	{"id": "quest_log", "icon": "menu/menu_quest", "color": "danger", "title_key": "UI_ENTRY_QUESTS", "desc_key": "UI_ENTRY_QUESTS_DESC"},
	{"id": "world_map", "icon": "menu/menu_map", "color": "primary_dark", "title_key": "UI_ENTRY_MAP", "desc_key": "UI_ENTRY_MAP_DESC"},
	{"id": "system_menu", "icon": "menu/menu_system", "color": "ink", "title_key": "UI_ENTRY_SYSTEM", "desc_key": "UI_ENTRY_SYSTEM_DESC"},
]

var _tiles: Array = []
var _tile_ids: Array = []
var _tile_box: GridContainer


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("UI_MAIN_TITLE", Vector2(1360, 780), [{"input": "Esc / B", "key": "UI_BACK"}], "UI_MAIN_SUBTITLE")

	_tile_box = Kit.grid(3, 20, 20)
	_tile_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_tile_box.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(_tile_box)

	for e in _load_entries():
		_tile_box.add_child(_make_tile(e))

	var footer := Kit.hbox(16)
	footer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	footer.add_child(Kit.keycap_hint("Enter / A", "UI_CONFIRM"))
	footer.add_child(Kit.keycap_hint("Esc / B", "UI_BACK"))
	footer.add_child(Kit.spacer())
	var tag := Kit.label("UI_MODULE_TAG", "SmallLabel")
	tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	footer.add_child(tag)
	body.add_child(footer)


func _load_entries() -> Array:
	var text := FileAccess.get_file_as_string(MENU_CONFIG_PATH)
	if text != "":
		var parsed = JSON.parse_string(text)
		if typeof(parsed) == TYPE_DICTIONARY and parsed.has("entries"):
			return parsed["entries"]
	return FALLBACK_ENTRIES


func _make_tile(e: Dictionary) -> Button:
	var id := str(e.get("id", ""))
	var btn := Button.new()
	btn.theme_type_variation = "TileButton"
	btn.name = "Tile_" + id
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.size_flags_vertical = Control.SIZE_EXPAND_FILL
	btn.custom_minimum_size = Vector2(0, 200)
	btn.set_meta("no_hover_focus", true)
	btn.pressed.connect(_on_tile_pressed.bind(id))

	var m := Kit.margin(18)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	btn.add_child(m)
	var col := Kit.vbox(8)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	m.add_child(col)

	var badge := Badge.new()
	badge.custom_minimum_size = Vector2(62, 62)
	badge.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	badge.glyph = ""
	badge.icon = UiAssets.icon(str(e.get("icon", "menu/menu_bestiary")))
	badge.icon_tint = true
	badge.icon_ratio = 0.58
	badge.text_color = ThemeMgr.color("cream")
	badge.badge_color = ThemeMgr.color(str(e.get("color", "primary")))
	badge.show_ring = true
	badge.ring_color = Color(1, 1, 1, 0.35)
	badge.ring_width = 2.0
	col.add_child(badge)

	var title := Kit.label(str(e.get("title_key", "")), "HeadingLabel", HORIZONTAL_ALIGNMENT_CENTER)
	title.add_theme_font_size_override("font_size", 26)
	col.add_child(title)

	var desc := Kit.label(str(e.get("desc_key", "")), "SmallLabel", HORIZONTAL_ALIGNMENT_CENTER)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(desc)

	_tiles.append(btn)
	_tile_ids.append(id)
	return btn


func _on_tile_pressed(id: String) -> void:
	if ui != null:
		ui.open_ui(StringName(id))


func get_default_focus() -> Control:
	return _tiles[0] if not _tiles.is_empty() else null


func get_tile(id: String) -> Button:
	var idx := _tile_ids.find(id)
	if idx < 0:
		return null
	return _tiles[idx]


func tile_ids() -> Array:
	return _tile_ids
