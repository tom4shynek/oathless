shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// The air behind a blade (SwingArc3D): UV.y from the hand to the point, COLOR.a fades with age.
uniform float strength = 0.34;

void fragment() {
	float edge = smoothstep(0.0, 0.9, UV.y) * smoothstep(1.0, 0.96, UV.y);
	ALBEDO = vec3(0.82, 0.89, 1.0) * COLOR.a * COLOR.a * edge * edge * strength;
}
