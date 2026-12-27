shader_type canvas_item;
// 图鉴扉页保留画面上方的圆角，草地向下自然淡入纸张。
uniform vec2 quadrant;
uniform bool vignette;
void fragment(){
	vec2 uv = quadrant * 0.5 + mix(vec2(0.013), vec2(0.487), UV);
	float alpha = COLOR.a;
	vec4 scene = textureLod(TEXTURE, uv, 0.7);
	if (vignette) {
		vec2 p = vec2(abs(UV.x-0.5)*1.8,0.5-UV.y);
		float corner = length(max(p - vec2(0.86,0.46),vec2(0.0)));
		alpha *= 1.0-smoothstep(0.037,0.041,corner);
		alpha *= 1.0-smoothstep(0.76,1.0,UV.y+sin(UV.x*29.0)*0.014);
		scene.rgb = mix(scene.rgb,vec3(0.98,0.94,0.82),0.09);
	}
	COLOR = vec4(scene.rgb,alpha);
}
