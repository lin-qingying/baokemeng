extends Button
## 统一按钮组件：鼠标悬停自动聚焦（键鼠 / 手柄混用）、统一焦点外观（由主题提供）。
## 加入场景树前设置 meta：
##   "no_hover_focus" = true → 鼠标悬停不抢焦点（用于屏幕底部等易误触区域）
##   "no_focus" = true       → 永远不进入焦点导航（HUD 快捷按钮，只能用鼠标或菜单键触发）

func _ready() -> void:
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	if has_meta("no_focus"):
		focus_mode = Control.FOCUS_NONE
		return
	if focus_mode == Control.FOCUS_NONE:
		focus_mode = Control.FOCUS_ALL
	if not has_meta("no_hover_focus"):
		mouse_entered.connect(_on_mouse_entered)


func _on_mouse_entered() -> void:
	if disabled or not is_visible_in_tree():
		return
	if focus_mode != Control.FOCUS_ALL:
		return
	if get_viewport().gui_get_focus_owner() == self:
		return
	grab_focus()
