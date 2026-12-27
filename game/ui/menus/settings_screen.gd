extends "res://ui/core/ui_screen.gd"
## 设置界面（Settings UI）：减少动态效果（立即生效）+ 界面语言切换（立即生效）。
## 音量、按键重绑定与完整设置项（持久化到存档/配置）留到后续阶段。

const L10n := preload("res://ui/core/ui_l10n.gd")

var _motion_btn: Button
var _lang_btn: Button
var _motion_desc: Label


func _init() -> void:
	_build()


func _build() -> void:
	var body := _build_frame("SET_TITLE", Vector2(900, 620), [{"input": "Enter / A", "key": "SET_HINT"}, {"input": "Esc / B", "key": "UI_BACK"}])

	# ---- 减少动态效果 ----
	var card1 := Kit.card("Card")
	card1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(card1)
	var row1 := Kit.hbox(16)
	row1.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card1.add_child(row1)
	var col1 := Kit.vbox(4)
	col1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col1.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row1.add_child(col1)
	var t1 := Kit.label("SET_REDUCE_MOTION", "HeadingLabel")
	t1.add_theme_font_size_override("font_size", 21)
	col1.add_child(t1)
	_motion_desc = Kit.label("SET_REDUCE_MOTION_DESC", "SmallLabel")
	_motion_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col1.add_child(_motion_desc)
	_motion_btn = Kit.button("SET_OFF", "PrimaryButton", Vector2(150, 48))
	_motion_btn.name = "ReduceMotionButton"
	_motion_btn.toggle_mode = true
	_motion_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_motion_btn.toggled.connect(_on_motion_toggled)
	row1.add_child(_motion_btn)

	# ---- 界面语言 ----
	var card2 := Kit.card("Card")
	card2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(card2)
	var row2 := Kit.hbox(16)
	row2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card2.add_child(row2)
	var col2 := Kit.vbox(4)
	col2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row2.add_child(col2)
	var t2 := Kit.label("SET_LANGUAGE", "HeadingLabel")
	t2.add_theme_font_size_override("font_size", 21)
	col2.add_child(t2)
	var d2 := Kit.label("SET_LANGUAGE_DESC", "SmallLabel")
	d2.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col2.add_child(d2)
	_lang_btn = Kit.raw_button("", "", Vector2(150, 48))
	_lang_btn.name = "LanguageButton"
	_lang_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_lang_btn.pressed.connect(_on_lang_pressed)
	row2.add_child(_lang_btn)

	body.add_child(Kit.spacer(false, true))
	var note := Kit.label("SET_NOTE", "SmallLabel")
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.add_child(note)

	_refresh()


func _on_open() -> void:
	_refresh()


func _on_retranslate() -> void:
	_refresh()


func get_default_focus() -> Control:
	return _motion_btn


func _refresh() -> void:
	if _motion_btn != null:
		_motion_btn.set_pressed_no_signal(Anim.reduce_motion)
		_motion_btn.text = TranslationServer.translate("SET_ON" if Anim.reduce_motion else "SET_OFF")
	if _lang_btn != null:
		_lang_btn.text = "简体中文" if _ui_locale() == "zh_CN" else "English"


func _ui_locale() -> String:
	if ui != null and ui.has_method("current_locale"):
		return ui.current_locale()
	return L10n.get_locale()


func _on_motion_toggled(pressed: bool) -> void:
	set_reduce_motion(pressed)


## 减少动态效果（立即生效）
func set_reduce_motion(on: bool) -> void:
	Anim.reduce_motion = on
	_refresh()


func toggle_reduce_motion() -> void:
	set_reduce_motion(not Anim.reduce_motion)


func _on_lang_pressed() -> void:
	toggle_language()


## 界面语言：简体中文 <-> English（立即生效，所有已创建界面一起刷新）
func toggle_language() -> void:
	var next := L10n.next_locale(_ui_locale())
	if ui != null:
		ui.set_locale(next)
	_refresh()


func language_button_text() -> String:
	return _lang_btn.text
