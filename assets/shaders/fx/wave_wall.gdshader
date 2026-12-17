shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
// A low wall of light running over the ground: brightest at its foot, torn at the top.
uniform vec3 tint : source_color = vec3(1.0, 0.6, 0.3);
uniform float strength = 1.0;
uniform float around = 20.0;  // its length in metres, so that the tears keep their size

void fragment() {
	float up = 1.0 - UV.y * 2.0;  // the side of a cylinder has the upper half of the texture
	float a = UV.x * 6.28318;
	float torn = 0.55 + 0.25 * sin(a * floor(around * 0.9) + TIME * 5.0) * sin(a * floor(around * 0.37) - TIME * 3.0) + 0.2 * sin(a * floor(around * 2.3) - TIME * 9.0);
	float light = pow(max(1.0 - up / max(torn, 0.1), 0.0), 1.6);
	float foot = smoothstep(0.16, 0.0, up);
	ALBEDO = (tint * light * 1.1 + mix(tint, vec3(1.0), 0.5) * foot * 0.7) * strength;
}
