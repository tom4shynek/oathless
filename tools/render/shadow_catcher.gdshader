shader_type spatial;
// Invisible ground that only shows the shadows cast onto it.
render_mode shadow_to_opacity, cull_disabled;

void fragment() {
	ALBEDO = vec3(0.04, 0.07, 0.05);
}
