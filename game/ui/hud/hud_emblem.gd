extends Control
## 左下角圆形徽标，与操作提示共用深色底和亮白前景。
## 装饰性标识，不承担交互。

const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")

const DIAMETER := 84.0


func _init() -> void:
	custom_minimum_size = Vector2(DIAMETER, DIAMETER)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	var c := size * 0.5
	var r := minf(size.x, size.y) * 0.5
	draw_circle(c, r, Color(ThemeMgr.color("hud_ink"), 0.76), true, -1, true)
	var dr := r * 0.55
	var band := dr * 0.24
	var chord := sqrt(maxf(0.0, dr * dr - band * band * 0.25))
	draw_circle(c, dr, ThemeMgr.color("hud_white"), true, -1, true)
	# 横带（裁剪在圆内）
	draw_rect(Rect2(c.x - chord, c.y - band * 0.5, chord * 2.0, band), ThemeMgr.color("hud_ink"))
	# 中央圆钮
	draw_circle(c, dr * 0.36, ThemeMgr.color("hud_ink"))
	draw_circle(c, dr * 0.24, Color("f7f4ea"))
