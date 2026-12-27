shader_type canvas_item;
// 剪影与单色标记只使用原图透明度。
uniform vec4 tint : source_color;
void fragment() { COLOR = vec4(tint.rgb, COLOR.a*tint.a); }
