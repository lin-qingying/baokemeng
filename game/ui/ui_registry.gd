extends RefCounted
## UI 模块注册表：把探索 HUD 与各菜单界面注册进 GameUI 框架。
## 正式接入游戏时，把这里的 Demo 数据门面替换为各游戏系统接口即可，界面本身不依赖具体数据来源。

const StateScript := preload("res://ui/core/ui_state.gd")
const HudScript := preload("res://ui/hud/exploration_hud.gd")
const MainMenuScript := preload("res://ui/menus/main_menu.gd")
const InventoryScript := preload("res://ui/menus/inventory_screen.gd")
const PartyScript := preload("res://ui/menus/party_screen.gd")
const BestiaryScript := preload("res://ui/menus/bestiary_screen.gd")
const QuestLogScript := preload("res://ui/menus/quest_log_screen.gd")
const WorldMapScript := preload("res://ui/menus/world_map_screen.gd")
const SystemMenuScript := preload("res://ui/menus/system_menu.gd")
const CharacterScript := preload("res://ui/menus/character_screen.gd")
const SettingsScript := preload("res://ui/menus/settings_screen.gd")


static func install(ui, data) -> void:
	ui.data = data

	# ---- 探索 HUD（常驻 hud 层，不属于 UIManager 的页面栈） ----
	var hud = HudScript.new()
	hud.name = "ExplorationHUD"
	ui.layers.layer("hud").add_child(hud)
	ui.hud = hud
	hud.bind(data, ui)

	# ---- 菜单页面（menu 层，均为 MENU 状态，缓存复用） ----
	var menu_state: int = StateScript.State.MENU
	ui.register_screen(&"main_menu", func() -> Control: return MainMenuScript.new(), "menu", menu_state)
	ui.register_screen(&"inventory", func() -> Control: return InventoryScript.new(), "menu", menu_state)
	ui.register_screen(&"party", func() -> Control: return PartyScript.new(), "menu", menu_state)
	ui.register_screen(&"bestiary", func() -> Control: return BestiaryScript.new(), "menu", menu_state)
	ui.register_screen(&"quest_log", func() -> Control: return QuestLogScript.new(), "menu", menu_state)
	ui.register_screen(&"world_map", func() -> Control: return WorldMapScript.new(), "menu", menu_state)
	ui.register_screen(&"system_menu", func() -> Control: return SystemMenuScript.new(), "menu", menu_state)
	ui.register_screen(&"character", func() -> Control: return CharacterScript.new(), "menu", menu_state)
	ui.register_screen(&"settings", func() -> Control: return SettingsScript.new(), "menu", menu_state)

	# ---- 输入设备切换 → 数据门面（HUD 按键提示自动换键名） ----
	if data != null and data.has_method("set_input_device"):
		ui.input_mgr.device_changed.connect(data.set_input_device)
		data.set_input_device(ui.input_mgr.current_device())

	# ---- 状态联动 ----
	ui.menu_requested.connect(_on_menu_requested.bind(ui))
	ui.state_changed.connect(hud._on_state_changed_signal)
	hud.apply_state(ui.get_state())


static func _on_menu_requested(ui) -> void:
	if not ui.has_open_screens():
		ui.open_ui(&"main_menu")
