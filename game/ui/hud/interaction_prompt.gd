extends PanelContainer
## 场景交互提示（HUD 底部居中）：深色玻璃胶囊，上方目标名（白色粗体描边），
## 下方按键片 + 标签。只在靠近可交互对象时出现；键名按当前输入设备自动切换。
## 数据来自 Interaction System。

const Kit := preload("res://ui/core/ui_kit.gd")

const KEY_SIZE := 32.0
const LABEL_SIZE := 23

var _data = null
var _target_label: Label
var _actions: HBoxContainer


func _init() -> void:
	theme_type_variation = "HudPromptPill"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_build()


func _build() -> void:
	var m := Kit.margin(0, 24, 11, 24, 12)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(m)
	var col := Kit.vbox(7)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	m.add_child(col)

	_target_label = Kit.raw_label("", "HudTitleLabel", HORIZONTAL_ALIGNMENT_CENTER)
	_target_label.add_theme_font_size_override("font_size", 25)
	col.add_child(_target_label)

	_actions = Kit.hbox(22)
	_actions.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_actions.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_child(_actions)


func bind(data) -> void:
	_data = data
	data.interaction_changed.connect(_on_interaction_changed)
	data.hints_changed.connect(_on_hints_changed)
	refresh()


func refresh() -> void:
	if _data == null:
		return
	var target_key := str(_data.interaction_target_key)
	var actions: Array = _data.interaction_actions
	visible = target_key != ""
	if target_key == "":
		return
	_target_label.text = TranslationServer.translate(target_key)
	for ch in _actions.get_children():
		_actions.remove_child(ch)
		ch.queue_free()
	for a in actions:
		_actions.add_child(Kit.hud_key_hint(_data.hint_key(a), str(a["key"]), KEY_SIZE, LABEL_SIZE))


func _on_interaction_changed(_target_key: String, _actions: Array) -> void:
	refresh()


func _on_hints_changed() -> void:
	refresh()


func retranslate() -> void:
	refresh()
