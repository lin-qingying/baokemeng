shader_type canvas_item;
// 圆角矩形裁剪：按控件本地像素坐标（VERTEX）裁掉圆角外的像素（用于圆角方形头像）。

uniform vec2 rect_size = vec2(118.0, 118.0);
uniform float radius = 18.0;

varying vec2 v_pos;

void vertex() {
	v_pos = VERTEX;
}

void fragment() {
	vec2 half_size = rect_size * 0.5;
	vec2 q = abs(v_pos - half_size) - (half_size - vec2(radius));
	float d = length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - radius;
	if (d > 0.0) {
		discard;
	}
}
