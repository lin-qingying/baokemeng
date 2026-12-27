shader_type canvas_item;
// 圆形裁剪：按控件本地像素坐标（VERTEX）裁掉圆外的像素，用于圆形小地图等 HUD 元素。
// 注意：不能用 UV —— 对未贴图的 draw_* 图元，UV 是每条绘制命令各自的包围盒，不是整个控件。

uniform vec2 rect_size = vec2(190.0, 190.0);

varying vec2 v_pos;

void vertex() {
	v_pos = VERTEX;
}

void fragment() {
	vec2 d = v_pos - rect_size * 0.5;
	float r = min(rect_size.x, rect_size.y) * 0.5;
	if (length(d) > r) {
		discard;
	}
}
