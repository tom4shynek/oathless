shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
// Shining water on the ground: ripples run out from the middle, the edge is broken and foams a little.
uniform vec3 tint : source_color = vec3(0.12, 0.62, 0.66);
uniform float grown = 1.0;

float wobble(float a, float t) {
	return 0.045 * sin(a * 5.0 + t * 0.8) + 0.03 * sin(a * 9.0 - t * 1.1) + 0.02 * sin(a * 16.0 + 2.0);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float d = length(p);
	float a = atan(p.y, p.x);
	float edge = (0.88 + wobble(a, TIME)) * grown;
	float body = smoothstep(edge, edge - 0.06, d);
	float ripple = 0.5 + 0.5 * sin(d * 24.0 - TIME * 4.0 + 1.5 * sin(a * 3.0 + TIME));
	ripple = pow(ripple, 6.0) * (1.0 - d * 0.5);
	float foam = smoothstep(edge - 0.12, edge - 0.03, d) * body;
	float caustic = pow(0.5 + 0.5 * sin(p.x * 13.0 + 2.0 * sin(p.y * 9.0 + TIME * 1.3)) * sin(p.y * 12.0 + 2.0 * sin(p.x * 8.0 - TIME)), 4.0);
	ALBEDO = tint * (0.55 + 0.5 * caustic) + vec3(0.55, 1.0, 0.9) * (ripple * 0.35 + foam * 0.5);
	ALPHA = body * (0.5 + 0.2 * ripple + 0.25 * foam) * min(grown * 2.0, 1.0);
}
