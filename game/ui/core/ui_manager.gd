extends Node
## UIManager：界面生命周期 + 层级 + 焦点恢复 + 状态同步。
## 只做“打开 / 关闭 / 切换 / 查询”，不承担背包、任务、战斗等业务逻辑。
## 公共 API 通过 GameUI 门面暴露：open_ui / close_ui / close_top_ui / replace_ui / is_ui_open / close_all_ui。

const StateScript := preload("res://ui/core/ui_state.gd")
const Kit := preload("res://ui/core/ui_kit.gd")
const ToastStackScript := preload("res://ui/components/pp_toast_stack.gd")

var _facade: Node = null
var _layers = null
var _state_obj = null
var _input = null
var _router = null
var _base_state: int = StateScript.State.EXPLORATION

var _registry: Dictionary = {}   # id -> { factory, layer, state, cached }
var _instances: Dictionary = {}  # id -> Control
var _focus_before: Dictionary = {}  # id -> Control（打开该界面前持有焦点的控件）
var _toasts = null


func setup(facade: Node, layers, state_obj, input_mgr, router, base_state: int) -> void:
	_facade = facade
	_layers = layers
	_state_obj = state_obj
	_input = input_mgr
	_router = router
	_base_state = base_state
	_ensure_toast_stack()


func register_screen(id: StringName, factory: Callable, layer := "menu", ui_state: int = 1, cached := true) -> void:
	_registry[id] = {
		"factory": factory,
		"layer": layer,
		"state": ui_state,
		"cached": cached,
	}


func is_registered(id: StringName) -> bool:
	return _registry.has(id)


# ---------------------------------------------------------------------
# 公共 API
# ---------------------------------------------------------------------
func open_ui(id: StringName, params: Dictionary = {}) -> Control:
	if not _registry.has(id):
		push_error("UIManager: screen not registered: %s" % String(id))
		return null
	var screen := _open_internal(id, params)
	_update_state()
	return screen


func close_ui(id: StringName) -> void:
	if not _router.has(id):
		return
	_close_internal(id)
	_update_state()


func close_top_ui() -> void:
	if _router.is_empty():
		return
	_close_internal(_router.top_id())
	_update_state()


func replace_ui(old_id: StringName, new_id: StringName, params: Dictionary = {}) -> void:
	if not _registry.has(new_id):
		push_error("UIManager: screen not registered: %s" % String(new_id))
		return
	if not _router.has(old_id):
		open_ui(new_id, params)
		return
	var prev_focus = _focus_before.get(old_id, null)
	_close_internal(old_id, false)
	if prev_focus != null:
		_focus_before[new_id] = prev_focus
	_open_internal(new_id, params)
	_update_state()


func close_all_ui() -> void:
	var guard := 0
	while not _router.is_empty() and guard < 64:
		_close_internal(_router.top_id(), false)
		guard += 1
	_update_state()
	if is_inside_tree():
		get_viewport().gui_release_focus()


func is_ui_open(id: StringName) -> bool:
	if not _router.has(id):
		return false
	return _instances.has(id) and bool(_instances[id].is_open_flag)


func has_open_screens() -> bool:
	return not _router.is_empty()


func top_ui() -> StringName:
	return _router.top_id()


func open_stack() -> Array:
	return _router.ids()


func get_screen(id: StringName) -> Control:
	return _instances.get(id, null)


func instances() -> Array:
	return _instances.values()


func set_base_state(next: int) -> void:
	_base_state = next
	_update_state()


func current_state() -> int:
	return _state_obj.current


# ---------------------------------------------------------------------
# 通知（Notification UI）
# ---------------------------------------------------------------------
func notify(title: String, detail := "", glyph := "✦", duration := 2.4, icon_rel := "") -> void:
	_ensure_toast_stack()
	if _toasts != null:
		_toasts.push_toast(title, detail, glyph, duration, icon_rel)


func _ensure_toast_stack() -> void:
	if _toasts != null or _layers == null:
		return
	var layer: Control = _layers.layer("notification")
	if layer == null:
		return
	_toasts = ToastStackScript.new()
	_toasts.name = "ToastStack"
	layer.add_child(_toasts)
	_toasts.custom_minimum_size = Vector2(420, 0)
	Kit.pin(_toasts, Control.PRESET_CENTER_TOP, Vector2(0, 92))


# ---------------------------------------------------------------------
# 内部
# ---------------------------------------------------------------------
func _open_internal(id: StringName, params: Dictionary) -> Control:
	var screen := _get_or_create(id)
	if screen == null:
		return null
	if _router.has(id):
		# 已经打开：提到最前
		_bring_to_front(screen)
		_router.push(id, params)
		return screen
	if not _focus_before.has(id) and is_inside_tree():
		_focus_before[id] = get_viewport().gui_get_focus_owner()
	_router.push(id, params)
	screen.ui_open(params)
	return screen


func _close_internal(id: StringName, do_focus := true) -> void:
	if not _router.has(id):
		return
	var was_top: bool = _router.top_id() == id
	_router.remove(id)
	if _instances.has(id):
		var scr: Control = _instances[id]
		if bool(_registry[id]["cached"]):
			scr.ui_close()
		else:
			_instances.erase(id)
			scr.queue_free()
	var prev = null
	if was_top:
		prev = _focus_before.get(id, null)
		_focus_before.erase(id)
	if do_focus:
		if _router.is_empty():
			if is_inside_tree():
				get_viewport().gui_release_focus()
		else:
			_restore_focus(prev)


func _restore_focus(prev) -> void:
	await get_tree().process_frame
	if _router.is_empty():
		return
	if not is_instance_valid(prev):
		return
	if prev is Control and prev.is_inside_tree() and prev.is_visible_in_tree() and prev.focus_mode != Control.FOCUS_NONE:
		prev.grab_focus()


func _bring_to_front(screen: Control) -> void:
	var parent := screen.get_parent()
	if parent != null:
		parent.move_child(screen, parent.get_child_count() - 1)


func _get_or_create(id: StringName) -> Control:
	if _instances.has(id):
		return _instances[id]
	var meta: Dictionary = _registry[id]
	var factory: Callable = meta["factory"]
	var scr = factory.call()
	if scr == null or not (scr is Control):
		push_error("UIManager: factory for %s did not return a Control" % String(id))
		return null
	scr.screen_id = id
	scr.ui_state = int(meta["state"])
	scr.ui = _facade
	scr.name = "Screen_" + String(id).capitalize()
	# 界面根节点铺满所在层，保证锚点与遮罩相对于整个屏幕工作
	scr.mouse_filter = Control.MOUSE_FILTER_STOP
	scr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scr.visible = false
	var layer: Control = _layers.layer(str(meta["layer"]))
	if layer == null:
		layer = _layers.layer("menu")
	layer.add_child(scr)
	_instances[id] = scr
	return scr


func _update_state() -> void:
	# 按栈顺序恢复可见性，先于下一帧的焦点恢复。被遮住的页面不执行关闭逻辑。
	var stack: Array = _router.ids()
	var covered := false
	for i in range(stack.size() - 1, -1, -1):
		var screen = _instances[stack[i]]
		screen.visible = not covered
		covered = covered or screen.obscures_lower_menus
	var next := _base_state
	if not _router.is_empty():
		var top: StringName = _router.top_id()
		if _registry.has(top):
			next = int(_registry[top]["state"])
	if _input != null:
		_input.gameplay_enabled = StateScript.gameplay_allowed(next)
	if _state_obj != null:
		_state_obj.set_state(next)
