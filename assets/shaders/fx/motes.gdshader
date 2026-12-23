shader_type spatial;
render_mode unshaded, shadows_disabled, blend_add, depth_draw_never;
// Little lights that hang about a look and drift a little, each its own way.

uniform vec3 tint : source_color = vec3(1.0);
uniform float energy = 2.4;

varying float pulse;

void vertex() {
	float n = float(INSTANCE_ID);
	float t = TIME * (0.35 + 0.13 * fract(n * 0.618));
	VERTEX += vec3(sin(t + n * 2.4), sin(t * 1.3 + n * 4.1) * 1.3, cos(t * 0.9 + n * 1.7)) * 0.06;
	pulse = 0.55 + 0.45 * sin(TIME * (0.8 + 0.5 * fract(n * 0.37)) + n * 3.0);
}

void fragment() {
	ALBEDO = tint * energy * pulse;
}
