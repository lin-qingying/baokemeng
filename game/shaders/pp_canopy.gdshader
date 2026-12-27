shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, blend_mix;

// 树冠代理着色 + 遮挡淡化
// INSTANCE_CUSTOM.x = 1 不透明，0.35 半透明淡化；INSTANCE_CUSTOM.y = 颜色变化因子(0..1)
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 foliage_tint = vec3(0.40, 0.95, 0.55);
uniform float alpha_scissor = 0.42;

varying float v_fade;
varying float v_var;

void vertex() {
	v_fade = INSTANCE_CUSTOM.x;
	if (v_fade <= 0.001) {
		v_fade = 1.0;
	}
	v_var = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec4 t = texture(albedo_tex, UV);
	float lum = dot(t.rgb, vec3(0.299, 0.587, 0.114));
	// foliage_tint 以 sRGB 形式提供，这里转线性空间参与光照
	vec3 tint_lin = pow(foliage_tint, vec3(2.2));
	float vary = 0.80 + 0.40 * v_var;
	ALBEDO = tint_lin * (0.06 + lum * 0.36) * vary;
	ROUGHNESS = 0.9;
	if (v_fade > 0.985) {
		if (t.a < alpha_scissor) {
			discard;
		}
		ALPHA = 1.0;
	} else {
		ALPHA = clamp(t.a * v_fade, 0.0, 1.0);
	}
}
