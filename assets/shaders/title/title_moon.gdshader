shader_type spatial;
render_mode unshaded, fog_disabled, blend_add, shadows_disabled, cull_disabled;
uniform vec3 color : source_color = vec3(1.0);
uniform float energy = 2.0;
uniform bool halo = false;
float h(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.5); }
float n(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = length(q);
	if (halo) {
		ALBEDO = color * energy * pow(max(1.0 - r, 0.0), 2.4);
	} else {
		float seas = n(q * 1.9 + 4.0) * 0.45 + n(q * 4.3 + 9.0) * 0.25 + n(q * 9.0 + 2.0) * 0.16 + n(q * 19.0) * 0.14;
		ALBEDO = color * energy * (1.0 - smoothstep(0.93, 1.0, r)) * (0.42 + 0.58 * smoothstep(0.32, 0.66, seas)) * (0.8 + 0.2 * sqrt(max(1.0 - r * r, 0.0)));
	}
	ALPHA = 1.0;
}
