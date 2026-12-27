shader_type canvas_item;
// 每帧读取菜单层之前已经绘制的游戏画面，包含场景与探索 HUD。
uniform sampler2D game_frame : hint_screen_texture, repeat_disable, filter_linear_mipmap;
void fragment() {
	float lod = clamp(log2(7.0 / (1080.0 * SCREEN_PIXEL_SIZE.y)), 1.0, 4.0);
	vec3 game = textureLod(game_frame, SCREEN_UV, lod).rgb;
	float shade = 0.10 + 0.22 * length(SCREEN_UV - vec2(0.5));
	COLOR = vec4(mix(game, vec3(0.055,0.095,0.082), shade), COLOR.a);
}
