shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
// A shell of light round somebody: bright at its rim and where the bands run.
uniform vec3 tint : source_color = vec3(1.0, 0.74, 0.4);
uniform float strength = 1.0;

void fragment() {
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.6);
	float bands = smoothstep(0.93, 1.0, sin(UV.y * 40.0 - TIME * 3.0)) * 0.35;
	float ends = smoothstep(0.0, 0.15, UV.y) * smoothstep(1.0, 0.75, UV.y);
	ALBEDO = tint * (rim * 0.34 + bands * rim * 1.3) * ends * strength;
}
