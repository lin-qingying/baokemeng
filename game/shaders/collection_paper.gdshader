shader_type canvas_item;
// 纸面颗粒固定在局部坐标上，缩放动画时随页面移动。
varying vec2 local;
void vertex() { local = VERTEX; }
void fragment() {
	vec3 p = fract(vec3(floor(local).xyx)*vec3(0.1031,0.1030,0.0973));
	p += dot(p,p.yzx+33.33);
	COLOR.rgb += (fract((p.x+p.y)*p.z)-0.5)*0.022 + 0.012*sin(local.y*0.023+local.x*0.011);
}
