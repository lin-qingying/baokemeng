extends RefCounted
## UI 基础构建工具：统一创建带主题变体的控件、文字绑定（可运行时切换语言）、锚点布局。
## 所有界面都用这里建控件，禁止散落写死字号、颜色与绝对坐标。

const ThemeMgr := preload("res://ui/core/ui_theme_manager.gd")
const PPButton := preload("res://ui/components/pp_button.gd")
const Badge := preload("res://ui/components/pp_icon_badge.gd")
const UiAssets := preload("res://ui/core/ui_assets.gd")
const CIRCLE_SHADER := preload("res://shaders/ui_circle_mask.gdshader")
const ROUND_RECT_SHADER := preload("res://shaders/ui_round_rect_mask.gdshader")


# ---------------------------------------------------------------------
# 文本与多语言
# ---------------------------------------------------------------------
static func t(key: String) -> String:
	return TranslationServer.translate(key)


static func tf(key: String, args: Array) -> String:
	return TranslationServer.translate(key) % args


static func set_tr(node: Node, key: String) -> void:
	node.set_meta("tr_key", key)
	if node is Label or node is Button:
		node.text = TranslationServer.translate(key)


static func set_tr_fmt(node: Node, key: String, args: Array) -> void:
	node.set_meta("tr_key", key)
	node.set_meta("tr_args", args)
	if node is Label or node is Button:
		node.text = TranslationServer.translate(key) % args


## 语言切换后重新套用所有带 tr_key 的控件文字（递归）
static func apply_tr(root: Node) -> void:
	if root.has_meta("tr_key"):
		var key := str(root.get_meta("tr_key"))
		var txt := TranslationServer.translate(key)
		if root.has_meta("tr_args"):
			var args: Array = root.get_meta("tr_args")
			txt = txt % args
		if root is Label or root is Button:
			root.text = txt
	for ch in root.get_children():
		apply_tr(ch)


static func label(key: String, variation := "BodyLabel", align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.theme_type_variation = variation
	l.horizontal_alignment = align
	set_tr(l, key)
	return l


static func raw_label(text: String, variation := "BodyLabel", align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.theme_type_variation = variation
	l.horizontal_alignment = align
	l.text = text
	return l


static func fmt_label(key: String, args: Array, variation := "BodyLabel", align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := raw_label("", variation, align)
	set_tr_fmt(l, key, args)
	return l


# ---------------------------------------------------------------------
# 容器 / 面板
# ---------------------------------------------------------------------
static func panel(variation := "PaperPanel") -> PanelContainer:
	var p := PanelContainer.new()
	p.theme_type_variation = variation
	return p


static func card(variation := "Card") -> PanelContainer:
	return panel(variation)


static func hbox(sep := 12) -> HBoxContainer:
	var b := HBoxContainer.new()
	b.add_theme_constant_override("separation", sep)
	return b


static func vbox(sep := 12) -> VBoxContainer:
	var b := VBoxContainer.new()
	b.add_theme_constant_override("separation", sep)
	return b


static func grid(cols := 4, hsep := 12, vsep := 12) -> GridContainer:
	var g := GridContainer.new()
	g.columns = cols
	g.add_theme_constant_override("h_separation", hsep)
	g.add_theme_constant_override("v_separation", vsep)
	return g


static func margin(all := 16, left := -1, top := -1, right := -1, bottom := -1) -> MarginContainer:
	var m := MarginContainer.new()
	m.add_theme_constant_override("margin_left", left if left >= 0 else all)
	m.add_theme_constant_override("margin_top", top if top >= 0 else all)
	m.add_theme_constant_override("margin_right", right if right >= 0 else all)
	m.add_theme_constant_override("margin_bottom", bottom if bottom >= 0 else all)
	return m


static func spacer(expand_h := true, expand_v := false) -> Control:
	var c := Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if expand_h:
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if expand_v:
		c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c


static func separator() -> HSeparator:
	var s := HSeparator.new()
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return s


static func scroll() -> ScrollContainer:
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return s


static func button(key: String, variation := "", min_size := Vector2.ZERO) -> Button:
	var b := PPButton.new()
	if variation != "":
		b.theme_type_variation = variation
	if min_size != Vector2.ZERO:
		b.custom_minimum_size = min_size
	set_tr(b, key)
	return b


static func raw_button(text: String, variation := "", min_size := Vector2.ZERO) -> Button:
	var b := PPButton.new()
	if variation != "":
		b.theme_type_variation = variation
	if min_size != Vector2.ZERO:
		b.custom_minimum_size = min_size
	b.text = text
	return b


## 分类拨动按钮（toggle + ButtonGroup）
static func toggle_button(key: String, variation := "SideButton", min_size := Vector2.ZERO) -> Button:
	var b := button(key, variation, min_size)
	b.toggle_mode = true
	return b


# ---------------------------------------------------------------------
# 小部件
# ---------------------------------------------------------------------
## 键帽提示：hud_style=false 用于浅色纸质菜单；hud_style=true 用于悬浮在场景上的 HUD（浅色胶囊按键 + 白字描边）
static func keycap(text: String, hud_style := false) -> PanelContainer:
	var p := PanelContainer.new()
	p.theme_type_variation = "HudKeyPill" if hud_style else "KeycapPanel"
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var l := raw_label(text, "HudKeyLabel" if hud_style else "KeycapLabel", HORIZONTAL_ALIGNMENT_CENTER)
	l.add_theme_font_size_override("font_size", 14 if hud_style else 15)
	p.add_child(l)
	return p


static func keycap_hint(input: String, key: String, hud_style := false) -> HBoxContainer:
	var row := hbox(6 if hud_style else 8)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(keycap(input, hud_style))
	var l := label(key, "HudLabel" if hud_style else "SmallLabel")
	if hud_style:
		l.add_theme_font_size_override("font_size", 18)
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(l)
	return row


## 小色块标签（属性 / 状态 / 分类）：文本由调用方翻译后传入；icon_rel 可选（白色线性图标按标签色着色）
static func chip(text: String, color_name := "primary", font_size := 14, icon_rel := "") -> PanelContainer:
	var p := PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var col: Color = ThemeMgr.color(color_name)
	var s := StyleBoxFlat.new()
	s.bg_color = Color(col, 0.14)
	s.set_corner_radius_all(8)
	s.set_border_width_all(1)
	s.border_color = Color(col, 0.5)
	s.content_margin_left = 9
	s.content_margin_right = 10
	s.content_margin_top = 2
	s.content_margin_bottom = 2
	s.anti_aliasing = true
	p.add_theme_stylebox_override("panel", s)
	var tc := col.darkened(0.42) if col.get_luminance() > 0.5 else col
	var l := raw_label(text, "SmallBoldLabel")
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", tc)
	if icon_rel != "":
		var row := hbox(5)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var ic := icon_tex(icon_rel, font_size + 4.0, tc)
		row.add_child(ic)
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(l)
		p.add_child(row)
	else:
		p.add_child(l)
	return p


## 图标控件（原创 SVG，白色线性图标可通过 tint 着色）
static func icon_tex(icon_rel: String, px := 32.0, tint := Color(1, 1, 1, 1)) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = UiAssets.icon(icon_rel)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr.custom_minimum_size = Vector2(px, px)
	tr.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tr.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tr.modulate = tint
	return tr


## 圆形头像（玩家立绘 + 圆形裁剪 shader）
static func avatar_tex(px := 78.0, tex: Texture2D = null, pin_size := Vector2.ZERO) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = tex if tex != null else UiAssets.avatar("player")
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr.custom_minimum_size = Vector2(px, px)
	tr.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tr.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = CIRCLE_SHADER
	mat.set_shader_parameter("rect_size", pin_size if pin_size != Vector2.ZERO else Vector2(px, px))
	tr.material = mat
	tr.resized.connect(func() -> void:
		if is_instance_valid(tr):
			mat.set_shader_parameter("rect_size", tr.size))
	return tr


## 圆角方形头像（HUD 左上）：玩家立绘 + 圆角矩形裁剪 shader + 米色细描边
static func rounded_avatar_tex(px := 118.0, corner_radius := 18.0, border := 3.0) -> Control:
	var holder := PanelContainer.new()
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	holder.custom_minimum_size = Vector2(px, px)
	holder.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	holder.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var s := StyleBoxFlat.new()
	s.bg_color = Color(1, 1, 1, 0)
	s.set_corner_radius_all(int(corner_radius))
	s.set_border_width_all(int(border))
	s.border_color = ThemeMgr.color("cream")
	s.content_margin_left = 0.0
	s.content_margin_top = 0.0
	s.content_margin_right = 0.0
	s.content_margin_bottom = 0.0
	s.anti_aliasing = true
	holder.add_theme_stylebox_override("panel", s)
	var tr := TextureRect.new()
	tr.texture = UiAssets.avatar("player")
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	tr.custom_minimum_size = Vector2(px, px)
	tr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tr.size_flags_vertical = Control.SIZE_EXPAND_FILL
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = ROUND_RECT_SHADER
	mat.set_shader_parameter("rect_size", Vector2(px, px))
	mat.set_shader_parameter("radius", corner_radius)
	tr.material = mat
	tr.resized.connect(func() -> void:
		if is_instance_valid(tr):
			mat.set_shader_parameter("rect_size", tr.size))
	holder.add_child(tr)
	return holder


## 面键为圆形，键盘与肩键按字体实测宽度留白，长键名不缩小字号。
static func hud_key(key_text: String, key_size := 32.0) -> Control:
	var b := Badge.new()
	var face := key_text in ["A", "B", "X", "Y"]
	b.font_size = 21 if key_text.length() == 1 else 17
	var width := ThemeMgr.font(500).get_string_size(key_text, HORIZONTAL_ALIGNMENT_LEFT, -1, b.font_size).x
	b.custom_minimum_size = Vector2(key_size if face else maxf(key_size, ceilf(width) + 14), key_size)
	b.radius_mode = "circle" if face else "rounded"
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	b.show_ring = false
	b.glyph = key_text
	b.badge_color = ThemeMgr.color("hud_white")
	b.text_color = ThemeMgr.color("hud_ink")
	return b


## HUD 按键 + 标签（圆片键 + 白字粗体描边）
static func hud_key_hint(key_text: String, label_key: String, key_size := 32.0, label_size := 23) -> HBoxContainer:
	var row := hbox(10)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(hud_key(key_text, key_size))
	var l := label(label_key, "HudLabel")
	l.add_theme_font_size_override("font_size", label_size)
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(l)
	return row


## 键值信息行（左标签、右数值）
static func key_value(key_label: String, value_text: String) -> HBoxContainer:
	var row := hbox(10)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var k := raw_label(key_label, "SmallLabel")
	k.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	k.custom_minimum_size = Vector2(86, 0)
	row.add_child(k)
	var v := raw_label(value_text, "BodyLabel")
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	row.add_child(v)
	return row


## 让子内容铺满父按钮 / 父控件（不拦截鼠标）
static func fill_content(parent: Control) -> void:
	parent.mouse_filter = Control.MOUSE_FILTER_IGNORE


static func ignore_mouse_recursive(node: Node) -> void:
	if node is Control:
		node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for ch in node.get_children():
		ignore_mouse_recursive(ch)


# ---------------------------------------------------------------------
# 锚点布局（相对屏幕边缘定位，不写死坐标）
# ---------------------------------------------------------------------
static func full_rect(c: Control) -> void:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


static func pin(c: Control, preset: int, margin := Vector2(24, 24)) -> void:
	c.set_anchors_preset(preset)
	match preset:
		Control.PRESET_TOP_LEFT:
			c.offset_left = margin.x
			c.offset_right = margin.x
			c.offset_top = margin.y
			c.offset_bottom = margin.y
			c.grow_horizontal = Control.GROW_DIRECTION_END
			c.grow_vertical = Control.GROW_DIRECTION_END
		Control.PRESET_TOP_RIGHT:
			c.offset_left = -margin.x
			c.offset_right = -margin.x
			c.offset_top = margin.y
			c.offset_bottom = margin.y
			c.grow_horizontal = Control.GROW_DIRECTION_BEGIN
			c.grow_vertical = Control.GROW_DIRECTION_END
		Control.PRESET_BOTTOM_LEFT:
			c.offset_left = margin.x
			c.offset_right = margin.x
			c.offset_top = -margin.y
			c.offset_bottom = -margin.y
			c.grow_horizontal = Control.GROW_DIRECTION_END
			c.grow_vertical = Control.GROW_DIRECTION_BEGIN
		Control.PRESET_BOTTOM_RIGHT:
			c.offset_left = -margin.x
			c.offset_right = -margin.x
			c.offset_top = -margin.y
			c.offset_bottom = -margin.y
			c.grow_horizontal = Control.GROW_DIRECTION_BEGIN
			c.grow_vertical = Control.GROW_DIRECTION_BEGIN
		Control.PRESET_CENTER_BOTTOM:
			c.offset_left = 0.0
			c.offset_right = 0.0
			c.offset_top = -margin.y
			c.offset_bottom = -margin.y
			c.grow_horizontal = Control.GROW_DIRECTION_BOTH
			c.grow_vertical = Control.GROW_DIRECTION_BEGIN
		Control.PRESET_CENTER_TOP:
			c.offset_left = 0.0
			c.offset_right = 0.0
			c.offset_top = margin.y
			c.offset_bottom = margin.y
			c.grow_horizontal = Control.GROW_DIRECTION_BOTH
			c.grow_vertical = Control.GROW_DIRECTION_END
		Control.PRESET_CENTER:
			c.offset_left = 0.0
			c.offset_right = 0.0
			c.offset_top = 0.0
			c.offset_bottom = 0.0
			c.grow_horizontal = Control.GROW_DIRECTION_BOTH
			c.grow_vertical = Control.GROW_DIRECTION_BOTH
