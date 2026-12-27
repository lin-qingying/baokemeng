extends Node
## UI 输入管理：统一注册 InputMap 动作、维护 UI 输入阻断、决定探索操作是否生效。
## 输入优先级：模态框 > 当前菜单（焦点） > 交互界面 > HUD 快捷操作 > 探索角色输入。
## 玩家能否移动由 UI 状态统一决定（Gameplay flag），界面脚本不得直接改角色移动。

signal blocked_changed(blocked: bool)
## 当前输入设备切换（"kbd" 键鼠 / "pad" 手柄），HUD 按键提示据此显示对应键名
signal device_changed(device: String)

## 由 UIManager 根据 UI 状态写入：只有 EXPLORATION 状态才为 true
var gameplay_enabled := true
var device := "kbd"
var _blocks: Array[String] = []


func _ready() -> void:
	_register_actions()


func _input(event: InputEvent) -> void:
	if event is InputEventJoypadButton and event.pressed:
		_set_device("pad")
	elif event is InputEventJoypadMotion and absf(event.axis_value) > 0.5:
		_set_device("pad")
	elif event is InputEventKey and event.pressed and not event.echo:
		_set_device("kbd")
	elif event is InputEventMouseButton and event.pressed:
		_set_device("kbd")


func current_device() -> String:
	return device


## 强制指定输入设备（设置界面 / 自测 / 截图用）
func force_device(dev: String) -> void:
	_set_device(dev)


func _set_device(dev: String) -> void:
	if dev != "pad" and dev != "kbd":
		return
	if dev == device:
		return
	device = dev
	device_changed.emit(device)


func _register_actions() -> void:
	# 探索操作
	_ensure_action(&"pp_move_left", [_key(KEY_A), _key(KEY_LEFT), _joy_axis(JOY_AXIS_LEFT_X, -1.0), _joy_btn(JOY_BUTTON_DPAD_LEFT)])
	_ensure_action(&"pp_move_right", [_key(KEY_D), _key(KEY_RIGHT), _joy_axis(JOY_AXIS_LEFT_X, 1.0), _joy_btn(JOY_BUTTON_DPAD_RIGHT)])
	_ensure_action(&"pp_move_up", [_key(KEY_W), _key(KEY_UP), _joy_axis(JOY_AXIS_LEFT_Y, -1.0), _joy_btn(JOY_BUTTON_DPAD_UP)])
	_ensure_action(&"pp_move_down", [_key(KEY_S), _key(KEY_DOWN), _joy_axis(JOY_AXIS_LEFT_Y, 1.0), _joy_btn(JOY_BUTTON_DPAD_DOWN)])
	_ensure_action(&"pp_interact", [_key(KEY_Z), _key(KEY_ENTER), _joy_btn(JOY_BUTTON_A)])
	_ensure_action(&"pp_cancel", [_key(KEY_X), _key(KEY_ESCAPE), _joy_btn(JOY_BUTTON_B)])
	_ensure_action(&"pp_menu", [_key(KEY_TAB), _key(KEY_M), _joy_btn(JOY_BUTTON_Y), _joy_btn(JOY_BUTTON_START)])
	_ensure_action(&"pp_sprint", [_key(KEY_SHIFT), _joy_btn(JOY_BUTTON_RIGHT_SHOULDER)])

	# 让 Godot 内置焦点导航（ui_left/right/up/down/accept/cancel）也支持 WASD；
	# 方向键、十字键、左摇杆与 Enter / Space / 手柄 A、Esc / 手柄 B 为内置默认。
	_add_builtin_key(&"ui_left", KEY_A)
	_add_builtin_key(&"ui_right", KEY_D)
	_add_builtin_key(&"ui_up", KEY_W)
	_add_builtin_key(&"ui_down", KEY_S)


func _key(code: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code
	return e


func _joy_btn(button: JoyButton) -> InputEventJoypadButton:
	var e := InputEventJoypadButton.new()
	e.button_index = button
	return e


func _joy_axis(axis: JoyAxis, value: float) -> InputEventJoypadMotion:
	var e := InputEventJoypadMotion.new()
	e.axis = axis
	e.axis_value = value
	return e


func _ensure_action(action: StringName, events: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.3)
	for ev in events:
		if not InputMap.action_has_event(action, ev):
			InputMap.action_add_event(action, ev)


func _add_builtin_key(action: StringName, code: Key) -> void:
	if not InputMap.has_action(action):
		return
	var ev := _key(code)
	if not InputMap.action_has_event(action, ev):
		InputMap.action_add_event(action, ev)


## UI 输入阻断（模态框 / 对话框 / 过场等叠加使用，可重入）
func push_block(reason: String) -> void:
	if reason in _blocks:
		return
	_blocks.append(reason)
	if _blocks.size() == 1:
		blocked_changed.emit(true)


func pop_block(reason: String) -> void:
	if not (reason in _blocks):
		return
	_blocks.erase(reason)
	if _blocks.is_empty():
		blocked_changed.emit(false)


func is_ui_blocking() -> bool:
	return not _blocks.is_empty()


## 探索角色输入是否允许（状态为 EXPLORATION 且无阻断）
func is_gameplay_input_enabled() -> bool:
	return gameplay_enabled and _blocks.is_empty()
