shader_type spatial;
// The piece in the builder's hand before it is placed: see-through, a bright rim and slow bands
// drifting up it; green where it may stand, red where it may not. Also the warm glow over a piece
// about to be taken down.
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix;

uniform vec4 tint : source_color = vec4(0.45, 1.0, 0.55, 1.0);
uniform float strength = 1.0;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float rim = pow(1.0 - clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0), 2.2);
	float bands = smoothstep(0.55, 1.0, sin(world_pos.y * 9.0 - TIME * 3.2) * 0.5 + 0.5);
	float pulse = 0.85 + 0.15 * sin(TIME * 4.0);
	ALBEDO = tint.rgb * (0.55 + 0.9 * rim + 0.25 * bands);
	ALPHA = clamp((0.2 + 0.55 * rim + 0.12 * bands) * pulse * strength, 0.0, 0.9);
}
