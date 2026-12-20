shader_type spatial;
// A crafting station not built yet (Story): its shape in soft blue light, see-through, with a bright edge
// and slow lines rising through it, as if drawn in the air. The main story's blue (QuestMarker3D).
render_mode blend_add, unshaded, cull_back, depth_draw_never, shadows_disabled;

uniform vec4 tint : source_color = vec4(0.32, 0.62, 1.0, 1.0);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.2);
	float lines = smoothstep(0.82, 1.0, fract(wpos.y * 6.0 - TIME * 0.35));
	float beat = 0.85 + 0.15 * sin(TIME * 2.2);
	ALBEDO = tint.rgb * (0.10 + rim * 0.75 + lines * 0.22) * beat;
}
