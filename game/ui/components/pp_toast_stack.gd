extends VBoxContainer
## 通知栈（Notification UI）：短暂提示，淡入停留淡出；最多同时显示 4 条。
## 由 UIManager.notify(title, detail, glyph) 调用。

const Kit := preload("res://ui/core/ui_kit.gd")
const Anim := preload("res://ui/core/ui_anim.gd")
const Badge := preload("res://ui/components/pp_icon_badge.gd")
const UiAssets := preload("res://ui/core/ui_assets.gd")

const MAX_TOASTS := 4


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	alignment = BoxContainer.ALIGNMENT_BEGIN
	add_theme_constant_override("separation", 10)


func push_toast(title: String, detail := "", glyph := "✦", duration := 2.4, icon_rel := "") -> void:
	while get_child_count() >= MAX_TOASTS:
		var old := get_child(0)
		remove_child(old)
		old.queue_free()

	var p := PanelContainer.new()
	p.theme_type_variation = "ToastPanel"
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.modulate.a = 0.0

	var row := Kit.hbox(12)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(row)

	var badge := Badge.new()
	badge.custom_minimum_size = Vector2(42, 42)
	badge.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	if icon_rel != "":
		badge.icon = UiAssets.icon(icon_rel)
		if icon_rel.begins_with("items/") or icon_rel.begins_with("creatures/"):
			# 彩色插画图标：米色圆底，原色绘制
			badge.badge_color = Color("f8f6ee")
			badge.text_color = Color(1, 1, 1, 1)
			badge.icon_tint = false
			badge.icon_ratio = 0.76
		else:
			# 白色线性图标：暖橙圆底，深色着色
			badge.badge_color = Color("e9a85b")
			badge.text_color = Color("202b2a")
			badge.icon_tint = true
			badge.icon_ratio = 0.58
	else:
		badge.glyph = glyph
		badge.badge_color = Color("e9a85b")
		badge.text_color = Color("202b2a")
		badge.font_size = 20
	row.add_child(badge)

	var col := Kit.vbox(2)
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(col)

	var tl := Kit.raw_label(title, "HudLabel")
	tl.add_theme_font_size_override("font_size", 19)
	col.add_child(tl)
	if detail != "":
		var dl := Kit.raw_label(detail, "HudSmallLabel")
		dl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(dl)

	add_child(p)
	Anim.toast_in(p, duration)
