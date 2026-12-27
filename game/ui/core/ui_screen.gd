extends Control
## 所有菜单 / 交互界面（HUD 除外）的基类。
## 只负责展示与发起操作请求；业务计算与数据修改交给游戏系统（通过 ui.data / 信号）。
## 生命周期：ui_open() → _on_open() → 淡入弹出动画 → 焦点落在 get_default_focus()
##          ui_close() → _on_close() → 快速淡出 → 隐藏（缓存复用）

const Kit := preload("res://ui/core/ui_kit.gd")
const Anim := preload("res://ui/core/ui_anim.gd")
const StateScript := preload("res://ui/core/ui_state.gd")

var screen_id: StringName = &""
var ui_state: int = StateScript.State.MENU
## 全屏菜单可在保留返回栈的同时隐藏下层菜单，让背景着色器只读取游戏画面。
var obscures_lower_menus := false
var is_open_flag := false
var params: Dictionary = {}
var ui = null  # GameUI 门面（由 UIManager 注入）

var _panel: Control = null
var _dimmer: ColorRect = null
var _close_tween: Tween = null
var _animating_close := false


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	modulate.a = 1.0
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func ui_open(p: Dictionary = {}) -> void:
	if _close_tween != null and _close_tween.is_valid():
		_close_tween.kill()
	_animating_close = false
	params = p
	is_open_flag = true
	visible = true
	modulate.a = 1.0
	_on_open()
	_play_open_anim()
	_focus_default_deferred()


func ui_close() -> void:
	if not is_open_flag:
		return
	is_open_flag = false
	_on_close()
	if _close_tween != null and _close_tween.is_valid():
		_close_tween.kill()
	if Anim.reduce_motion:
		visible = false
		modulate.a = 1.0
		return
	_animating_close = true
	_close_tween = create_tween()
	_close_tween.tween_property(self, "modulate:a", 0.0, 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_close_tween.tween_callback(_finish_close)


func _finish_close() -> void:
	_animating_close = false
	if not is_open_flag:
		visible = false
		modulate.a = 1.0


## 子类：打开时刷新内容
func _on_open() -> void:
	pass


## 子类：关闭时清理
func _on_close() -> void:
	pass


## 子类：默认焦点控件（手柄 / 键盘打开后落在哪里）
func get_default_focus() -> Control:
	return null


## 子类：语言切换后刷新动态文本（静态词条由 Kit.apply_tr 自动处理）
func retranslate() -> void:
	Kit.apply_tr(self)
	_on_retranslate()


func _on_retranslate() -> void:
	pass


func back() -> void:
	if ui != null:
		ui.close_top_ui()


# ---------------------------------------------------------------------
# 常用搭建辅助
# ---------------------------------------------------------------------
func _make_dimmer(alpha := 0.55) -> ColorRect:
	var d := ColorRect.new()
	d.color = Color(0.05, 0.09, 0.08, alpha)
	d.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	d.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(d)
	_dimmer = d
	return d


## 统一页面骨架：半透明遮罩 + 居中纸质面板 + 标题栏 + 底部操作提示
## 返回正文 VBox（expand 填充），供子类继续添加内容。
func _build_frame(title_key: String, panel_size := Vector2(1500, 840), foot_hints: Array = [], subtitle_key := "") -> VBoxContainer:
	_make_dimmer(0.55)
	_panel = Kit.panel("PaperPanel")
	_panel.custom_minimum_size = panel_size
	add_child(_panel)
	Kit.pin(_panel, Control.PRESET_CENTER)
	var body := Kit.vbox(16)
	_panel.add_child(body)

	var header := Kit.hbox(12)
	header.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(header)
	if subtitle_key != "":
		var title_col := Kit.vbox(2)
		title_col.mouse_filter = Control.MOUSE_FILTER_IGNORE
		title_col.add_child(Kit.label(title_key, "TitleLabel"))
		title_col.add_child(Kit.label(subtitle_key, "SmallLabel"))
		header.add_child(title_col)
	else:
		header.add_child(Kit.label(title_key, "TitleLabel"))
	header.add_child(Kit.spacer())
	var hint_row := Kit.hbox(18)
	hint_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hint_row.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	for h in foot_hints:
		hint_row.add_child(Kit.keycap_hint(str(h["input"]), str(h["key"])))
	header.add_child(hint_row)
	body.add_child(Kit.separator())
	return body


## 统一页脚：左侧提示 + 右侧返回键提示
func _build_footer(body: VBoxContainer, left_note_key := "", back_label_key := "UI_BACK") -> HBoxContainer:
	var row := Kit.hbox(16)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if left_note_key != "":
		var note := Kit.label(left_note_key, "SmallLabel")
		note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		note.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(note)
	else:
		row.add_child(Kit.spacer())
	row.size_flags_vertical = Control.SIZE_SHRINK_END
	row.add_child(Kit.keycap_hint("Esc / B", back_label_key))
	body.add_child(row)
	return row


func _play_open_anim() -> void:
	if _dimmer != null:
		Anim.fade_in(_dimmer, 0.18)
	if _panel != null:
		_animate_panel.call_deferred()


func _animate_panel() -> void:
	await get_tree().process_frame
	if not is_open_flag or _panel == null:
		return
	Anim.pop_in(_panel, 0.22)


func _focus_default_deferred() -> void:
	await get_tree().process_frame
	if not is_open_flag:
		return
	focus_default()


func focus_default() -> void:
	var f := get_default_focus()
	if f != null and is_instance_valid(f) and f.is_visible_in_tree() and f.focus_mode != Control.FOCUS_NONE:
		if get_viewport().gui_get_focus_owner() != f:
			f.grab_focus()
