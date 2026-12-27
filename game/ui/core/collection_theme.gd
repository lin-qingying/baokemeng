extends RefCounted
## 图鉴和背包共用的局部主题。保留全局主题的字体与焦点行为。
const T := preload("res://ui/core/ui_theme_manager.gd")
const INK := Color("37332c")
const FAINT := Color("807766")
const LIGHT := Color("fff8e9")
const GOLD := Color("ffcf60")
const PAPER := Color("f6eddd")
const ELEMENTS := {
	"ELEM_FIRE": Color("e77545"), "ELEM_WATER": Color("55aacf"),
	"ELEM_GRASS": Color("87b448"), "ELEM_THUNDER": Color("eeb535"),
	"ELEM_ROCK": Color("b18b60"), "ELEM_WIND": Color("51b8a3"),
	"ELEM_NORMAL": Color("b69fc2")
}


static func style(color: Color, radius: int, border := 0, edge := Color.TRANSPARENT, pad := Vector4.ZERO) -> StyleBoxFlat:
	return T.sb(color, radius, border, edge, pad)


static func install(node: Control) -> void:
	var theme := Theme.new()
	node.theme = theme
	var paper := style(PAPER, 12, 2, Color("e0d2b9"))
	var on := T.sb(Color("fff4d8"), 12, 5, Color("ffbd2b"), Vector4.ZERO, 10, 0.7, Color("ffc039"))
	var gold := style(GOLD, 13, 2, Color("ffe899"))
	var hover := style(Color("fff7e4"), 12, 3, Color("e8bf6d"))
	var off := style(Color("171f1db0"), 12)
	var clear := style(Color.TRANSPARENT, 10)
	var pale := style(Color("e2d8c6"), 28, 1, Color("cdbfa7"))
	var primary := T.sb(GOLD, 28, 3, Color("ffedaa"), Vector4.ZERO, 5, 0.45, Color("c9891c"))
	var focus := style(Color.TRANSPARENT, 12, 3, Color("ffdf81"))
	var action_focus := style(Color.TRANSPARENT, 28, 3, Color("c58618"))
	for kind in ["GuideSide", "GuideTab", "GuideSlot", "GuideSelected", "GuideUse", "GuideLink"]:
		var sides: bool = kind in ["GuideSide", "GuideTab", "GuideLink"]
		theme.set_type_variation(kind, "Button")
		theme.set_font("font", kind, T.font(500 if sides else 700))
		theme.set_font_size("font_size", kind, 22)
		T._button_colors(theme, kind, LIGHT if sides else INK, LIGHT if sides else INK, INK, LIGHT if sides else INK, FAINT)
		var styles: Array
		match kind:
			"GuideSide":
				styles = [off, style(Color("596452"), 12), gold, focus]
			"GuideTab":
				styles = [clear, style(Color("ffffff22"), 10), paper, focus]
			"GuideSlot":
				styles = [paper, hover, on, focus]
			"GuideSelected":
				styles = [on, on, on, clear]
			"GuideUse":
				styles = [primary, style(Color("ffdf83"), 28, 2, LIGHT), gold, action_focus]
			"GuideLink":
				styles = [clear, style(Color("ffffff20"), 10), clear, focus]
		var states := ["normal", "hover", "pressed", "focus"]
		for i in range(states.size()):
			theme.set_stylebox(states[i], kind, styles[i])
		theme.set_stylebox("hover_pressed", kind, styles[2])
		theme.set_stylebox("disabled", kind, pale)
		theme.set_color("font_hover_pressed_color", kind, INK)
