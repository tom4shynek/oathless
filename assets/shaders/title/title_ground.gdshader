shader_type spatial;
// Ground of the title scenes: a trodden path (tex_0) through needles (tex_1) with moss (tex_2).
uniform sampler2D tex_0 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_1 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_2 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float path_width = 2.2;

float h(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.5); }
float n(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 p = UV;
	float big = n(p * 0.35) * 0.6 + n(p * 1.3) * 0.4;
	float path = 1.0 - smoothstep(path_width * 0.45, path_width * 1.1, abs(p.x - sin(p.y * 0.25) * 0.5) + (big - 0.5) * 1.6);
	path *= smoothstep(-16.0, -5.0, p.y);
	vec3 c = mix(texture(tex_1, p * 0.23).rgb, texture(tex_2, p * 0.27).rgb, smoothstep(0.42, 0.62, big));
	c = mix(c, texture(tex_0, p * 0.25).rgb, path);
	ALBEDO = c * (0.72 + 0.4 * n(p * 0.8));
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
