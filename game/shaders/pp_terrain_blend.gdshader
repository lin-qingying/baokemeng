shader_type spatial;
render_mode cull_disabled;

// PPWorld 地表 4 层混合：R=草 G=土 B=岩石 A=沙
uniform sampler2D weights_tex : filter_linear, repeat_disable;
uniform sampler2D grass_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 grass_tint = vec3(0.62, 0.90, 0.66);
uniform vec3 dirt_tint = vec3(0.88, 0.78, 0.64);
uniform vec3 rock_tint = vec3(0.80, 0.82, 0.86);
uniform vec3 sand_tint = vec3(0.95, 0.88, 0.74);
uniform float uv_scale = 0.34;

varying vec2 world_xz;

void vertex() {
	world_xz = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec4 w = texture(weights_tex, UV);
	vec2 wuv = world_xz * uv_scale;
	vec3 g = texture(grass_tex, wuv).rgb * grass_tint;
	vec3 d = texture(dirt_tex, wuv).rgb * dirt_tint;
	vec3 r = texture(rock_tex, wuv).rgb * rock_tint;
	vec3 s = texture(sand_tex, wuv).rgb * sand_tint;
	ALBEDO = g * w.r + d * w.g + r * w.b + s * w.a;
	ROUGHNESS = 0.92;
	SPECULAR = 0.15;
}
