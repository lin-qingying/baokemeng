extends PanelContainer
## 操作提示：按输入设备重建轻量键帽和文字。
## 键名按当前输入设备自动切换（键鼠 / 手柄），由 Input 数据提供，不写死在 HUD 里。
## 条目示例（手柄）：A 互动 / Y 菜单 / R 镜头 / ZL 冲刺。

const Kit := preload("res://ui/core/ui_kit.gd")

const KEY_SIZE := 32.0
const LABEL_SIZE := 23
const KEY_LABEL_GAP := 9
const ENTRY_GAP := 30

var _data = null
var _row: HBoxContainer


func _init() -> void:
	theme_type_variation = "HudHintPill"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()


func _build() -> void:
	var m := Kit.margin(0, 22, 8, 22, 8)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(m)
	_row = Kit.hbox(ENTRY_GAP)
	_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.add_child(_row)


func bind(data) -> void:
	_data = data
	data.hints_changed.connect(_on_hints_changed)
	rebuild()


func rebuild() -> void:
	for ch in _row.get_children():
		_row.remove_child(ch)
		ch.queue_free()
	if _data == null:
		return
	for h in _data.hints:
		var entry := Kit.hud_key_hint(_data.hint_key(h), str(h["key"]), KEY_SIZE, LABEL_SIZE)
		entry.add_theme_constant_override("separation", KEY_LABEL_GAP)
		_row.add_child(entry)


func _on_hints_changed() -> void:
	rebuild()


func retranslate() -> void:
	rebuild()
