extends Node
## GameUI：UI 框架门面。组装层级 / 状态 / 输入 / 主题 / 路由 / 管理器，并提供给游戏侧调用的统一入口。
## 用法：var ui = GameUIScript.new(); add_child(ui); UiRegistry.install(ui, data)
## 之后：ui.open_ui("inventory") / ui.close_top_ui() / ui.set_locale("en") / ui.notify(...)

signal menu_requested
signal state_changed(previous: int, current: int)

const StateScript := preload("res://ui/core/ui_state.gd")
const LayerScript := preload("res://ui/core/ui_layer_manager.gd")
const InputScript := preload("res://ui/core/ui_input_manager.gd")
const ManagerScript := preload("res://ui/core/ui_manager.gd")
const RouterScript := preload("res://ui/core/ui_router.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const L10n := preload("res://ui/core/ui_l10n.gd")
const Kit := preload("res://ui/core/ui_kit.gd")

var state = null          # UIState（含 current / state_changed）
var layers = null         # UILayerManager
var input_mgr = null      # UIInputManager
var router = null         # UIRouter
var manager = null        # UIManager
var data = null           # 由游戏侧 / UiRegistry 注入的数据门面（MockGameData 或正式系统）
var hud = null            # ExplorationHUD（由 UiRegistry 创建）

var _theme: Theme = null
var _debug_label: Label = null
var _debug_visible := false


func _ready() -> void:
	L10n.ensure_loaded()
	_theme = ThemeMgr.build_theme()

	layers = LayerScript.new()
	layers.name = "Layers"
	add_child(layers)

	state = StateScript.new()
	input_mgr = InputScript.new()
	input_mgr.name = "UIInput"
	add_child(input_mgr)

	router = RouterScript.new()
	manager = ManagerScript.new()
	manager.name = "UIManager"
	add_child(manager)
	manager.setup(self, layers, state, input_mgr, router, StateScript.State.EXPLORATION)

	for key in layers.layer_keys():
		var root: Control = layers.layer(str(key))
		root.theme = _theme

	state.state_changed.connect(_on_state_changed)
	_build_debug()


func _process(_delta: float) -> void:
	if _debug_label != null and _debug_label.visible:
		_debug_label.text = "UI state: %s   stack: %s   fps: %d" % [
			state.state_name(), str(manager.open_stack()), int(Engine.get_frames_per_second())
		]


func _unhandled_input(event: InputEvent) -> void:
	if _debug_label != null and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F3:
		_debug_visible = not _debug_visible
		_debug_label.visible = _debug_visible
		get_viewport().set_input_as_handled()
		return

	# 返回：关闭当前最上层界面（模态 / 菜单优先于探索）
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pp_cancel"):
		if manager.has_open_screens():
			manager.close_top_ui()
			get_viewport().set_input_as_handled()
		return

	# 菜单键：探索状态下请求打开主菜单
	if event.is_action_pressed("pp_menu"):
		if not manager.has_open_screens():
			menu_requested.emit()
			get_viewport().set_input_as_handled()


# ---------------------------------------------------------------------
# 公共 API（UIManager 门面）
# ---------------------------------------------------------------------
func open_ui(id: StringName, params: Dictionary = {}) -> Control:
	return manager.open_ui(id, params)


func close_ui(id: StringName) -> void:
	manager.close_ui(id)


func close_top_ui() -> void:
	manager.close_top_ui()


func replace_ui(old_id: StringName, new_id: StringName, params: Dictionary = {}) -> void:
	manager.replace_ui(old_id, new_id, params)


func close_all_ui() -> void:
	manager.close_all_ui()


func is_ui_open(id: StringName) -> bool:
	return manager.is_ui_open(id)


func has_open_screens() -> bool:
	return manager.has_open_screens()


func top_ui() -> StringName:
	return manager.top_ui()


func open_stack() -> Array:
	return manager.open_stack()


func get_screen(id: StringName) -> Control:
	return manager.get_screen(id)


func register_screen(id: StringName, factory: Callable, layer := "menu", ui_state: int = StateScript.State.MENU, cached := true) -> void:
	manager.register_screen(id, factory, layer, ui_state, cached)


func set_base_state(next: int) -> void:
	manager.set_base_state(next)


func get_state() -> int:
	return state.current


func notify(title: String, detail := "", glyph := "✦", duration := 2.4, icon_rel := "") -> void:
	manager.notify(title, detail, glyph, duration, icon_rel)


func set_locale(locale: String) -> void:
	L10n.set_locale(locale)
	for key in layers.layer_keys():
		Kit.apply_tr(layers.layer(str(key)))
	for scr in manager.instances():
		if scr != null and scr.has_method("retranslate"):
			scr.retranslate()
	if hud != null and hud.has_method("retranslate"):
		hud.retranslate()


func current_locale() -> String:
	return L10n.get_locale()


# ---------------------------------------------------------------------
# 内部
# ---------------------------------------------------------------------
func _on_state_changed(previous: int, current: int) -> void:
	state_changed.emit(previous, current)


func _build_debug() -> void:
	_debug_label = Kit.raw_label("", "HudSmallLabel")
	_debug_label.visible = false
	_debug_label.add_theme_font_size_override("font_size", 14)
	_debug_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var layer: Control = layers.layer("debug")
	if layer != null:
		layer.add_child(_debug_label)
		Kit.pin(_debug_label, Control.PRESET_BOTTOM_LEFT, Vector2(10, 6))
