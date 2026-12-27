extends Control
## 探索 HUD（Exploration HUD）：探索状态下常驻，元素直接悬浮在场景上。
## 以 1920×1080 为基准，状态和任务共用左侧起点，菜单与地图共用右上锚点。
## 只负责显示；数据由各游戏系统注入（当前示例数据为 MockGameData）。不同地图共用同一套 HUD，不按地区另写。

const Kit := preload("res://ui/core/ui_kit.gd")
const Anim := preload("res://ui/core/ui_anim.gd")
const StateScript := preload("res://ui/core/ui_state.gd")
const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const UiAssets := preload("res://ui/core/ui_assets.gd")
const PPButton := preload("res://ui/components/pp_button.gd")
const Badge := preload("res://ui/components/pp_icon_badge.gd")
const PlayerStatusScript := preload("res://ui/hud/player_status.gd")
const QuestTrackerScript := preload("res://ui/hud/quest_tracker.gd")
const MinimapScript := preload("res://ui/hud/minimap.gd")
const ControlHintsScript := preload("res://ui/hud/control_hints.gd")
const PromptScript := preload("res://ui/hud/interaction_prompt.gd")
const EmblemScript := preload("res://ui/hud/hud_emblem.gd")

const MENU_CONFIG_PATH := "res://data/ui/menu_config.json"
const MENU_BUTTON_SIZE := Vector2(82, 100)
const MENU_CIRCLE_SIZE := 64.0
const MENU_ICON_RATIO := 0.9
const MENU_LABEL_SIZE := 22
const MENU_ALERT_SIZE := 20.0

var ui = null
var _data = null
var _left: VBoxContainer
var _top_right: HBoxContainer
var _menu_bar: HBoxContainer
var _menu_buttons: Dictionary = {}
var _player_status: Control
var _quest_tracker: Control
var _minimap: Control
var _hints: Control
var _prompt: Control
var _emblem: Control
var _alpha_tween: Tween = null


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build()


func _build() -> void:
	# 左上：玩家状态 + 任务追踪盒
	_left = Kit.vbox(20)
	_left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_left)
	Kit.pin(_left, Control.PRESET_TOP_LEFT, Vector2(24, 26))

	_player_status = PlayerStatusScript.new()
	_player_status.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_left.add_child(_player_status)

	_quest_tracker = QuestTrackerScript.new()
	_quest_tracker.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_left.add_child(_quest_tracker)

	# 右上：菜单图标行 + 圆形小地图，同一顶行（图标在左，小地图贴右缘）
	_top_right = Kit.hbox(8)
	_top_right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_top_right)
	Kit.pin(_top_right, Control.PRESET_TOP_RIGHT, Vector2(21, 16))

	_menu_bar = Kit.hbox(0)
	_menu_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_menu_bar.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	_top_right.add_child(_menu_bar)

	_minimap = MinimapScript.new()
	_minimap.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	_minimap.size_flags_horizontal = Control.SIZE_SHRINK_END
	_top_right.add_child(_minimap)

	# 右下：操作提示胶囊
	_hints = ControlHintsScript.new()
	add_child(_hints)
	Kit.pin(_hints, Control.PRESET_BOTTOM_RIGHT, Vector2(24, 25))

	# 底部居中：场景交互提示（仅在靠近可交互对象时显示）
	_prompt = PromptScript.new()
	add_child(_prompt)
	Kit.pin(_prompt, Control.PRESET_CENTER_BOTTOM, Vector2(0, 112))

	# 左下角：圆形徽标
	_emblem = EmblemScript.new()
	add_child(_emblem)
	Kit.pin(_emblem, Control.PRESET_BOTTOM_LEFT, Vector2(38, 40))

	_build_menu_bar()


func _build_menu_bar() -> void:
	for e in _load_menu_entries():
		var id := str(e.get("id", ""))
		if id == "":
			continue
		var btn := PPButton.new()
		btn.name = "HudMenu_" + id
		btn.theme_type_variation = "HudIconButton"
		btn.custom_minimum_size = MENU_BUTTON_SIZE
		btn.focus_mode = Control.FOCUS_NONE
		btn.set_meta("no_focus", true)
		btn.set_meta("no_hover_focus", true)
		btn.pressed.connect(_on_menu_pressed.bind(id))

		var content := Kit.vbox(1)
		content.mouse_filter = Control.MOUSE_FILTER_IGNORE
		content.alignment = BoxContainer.ALIGNMENT_CENTER
		content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		btn.add_child(content)

		# 圆形深底图标 + 右上角红点提醒
		var holder := Control.new()
		holder.custom_minimum_size = Vector2(MENU_CIRCLE_SIZE, MENU_CIRCLE_SIZE)
		holder.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
		content.add_child(holder)

		var circle := Badge.new()
		circle.name = "IconCircle"
		circle.custom_minimum_size = Vector2(MENU_CIRCLE_SIZE, MENU_CIRCLE_SIZE)
		circle.size = Vector2(MENU_CIRCLE_SIZE, MENU_CIRCLE_SIZE)
		circle.show_ring = false
		circle.badge_color = Color(ThemeMgr.color("hud_ink"), 0.76)
		circle.icon = UiAssets.icon(e["hud_icon"])
		circle.icon_tint = false
		circle.icon_ratio = MENU_ICON_RATIO
		holder.add_child(circle)

		# 红点提醒：跟随入口配置
		if bool(e.get("alert", false)):
			var alert := Badge.new()
			alert.name = "Alert"
			alert.custom_minimum_size = Vector2(MENU_ALERT_SIZE, MENU_ALERT_SIZE)
			alert.size = Vector2(MENU_ALERT_SIZE, MENU_ALERT_SIZE)
			alert.position = Vector2(MENU_CIRCLE_SIZE - 17.0, -1.0)
			alert.show_ring = true
			alert.ring_color = Color("7d2922")
			alert.ring_width = 1.2
			alert.glyph = "!"
			alert.badge_color = Color("e84632")
			alert.text_color = Color("f8f6ee")
			alert.font_size = 15
			holder.add_child(alert)

		var title := Kit.label(str(e.get("title_key", "")), "HudIconText", HORIZONTAL_ALIGNMENT_CENTER)
		title.add_theme_font_size_override("font_size", MENU_LABEL_SIZE)
		content.add_child(title)
		# 拉丁文标签按实际字宽扩展点击区，避免相邻入口重叠。
		content.minimum_size_changed.connect(func():
			btn.custom_minimum_size.x = maxf(MENU_BUTTON_SIZE.x, content.get_combined_minimum_size().x + 16.0)
		)

		_menu_bar.add_child(btn)
		_menu_buttons[id] = btn


func _load_menu_entries() -> Array:
	var config := JSON.new()
	var err := config.parse(FileAccess.get_file_as_string(MENU_CONFIG_PATH))
	if err != OK:
		push_error("%s:%d %s" % [MENU_CONFIG_PATH, config.get_error_line(), config.get_error_message()])
		return []
	return config.data["entries"]


func _on_menu_pressed(id: String) -> void:
	if ui != null and ui.input_mgr.is_gameplay_input_enabled():
		ui.open_ui(StringName(id))


# ---------------------------------------------------------------------
# 绑定数据
# ---------------------------------------------------------------------
func bind(data, ui_ref = null) -> void:
	_data = data
	if ui_ref != null:
		ui = ui_ref
	_player_status.bind(data)
	_quest_tracker.bind(data)
	_minimap.bind(data)
	_hints.bind(data)
	_prompt.bind(data)


func retranslate() -> void:
	Kit.apply_tr(self)
	_player_status.retranslate()
	_quest_tracker.retranslate()
	_minimap.retranslate()
	_hints.retranslate()
	_prompt.retranslate()


# ---------------------------------------------------------------------
# 状态策略（不遮挡 3D 场景：探索完整显示；菜单弱化；对话局部隐藏；战斗隐藏）
# ---------------------------------------------------------------------
func _on_state_changed_signal(_previous: int, current: int) -> void:
	apply_state(current)


func apply_state(state: int) -> void:
	var mode: String = StateScript.hud_mode(state)
	if mode == "hidden":
		if _alpha_tween != null and _alpha_tween.is_valid():
			_alpha_tween.kill()
		modulate.a = 0.0
		visible = false
		return
	visible = true
	var target := 1.0
	if mode == "dim":
		target = 0.32
	_set_alpha(target)
	if mode == "partial":
		_quest_tracker.visible = false
		_menu_bar.visible = false
		_minimap.visible = false
		_emblem.visible = false
	else:
		_quest_tracker.visible = true
		_menu_bar.visible = true
		_minimap.visible = true
		_emblem.visible = true


func _set_alpha(target: float) -> void:
	if _alpha_tween != null and _alpha_tween.is_valid():
		_alpha_tween.kill()
	if Anim.reduce_motion or not is_inside_tree():
		modulate.a = target
		return
	_alpha_tween = create_tween()
	_alpha_tween.tween_property(self, "modulate:a", target, 0.15).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


# ---------------------------------------------------------------------
# 供调试 / 自测使用的只读接口
# ---------------------------------------------------------------------
func menu_button_ids() -> Array:
	return _menu_buttons.keys()


func get_menu_button(id: String) -> Button:
	return _menu_buttons.get(id, null)


func quest_tracker_node() -> Control:
	return _quest_tracker


func prompt_node() -> Control:
	return _prompt


func minimap_node() -> Control:
	return _minimap


func emblem_node() -> Control:
	return _emblem
