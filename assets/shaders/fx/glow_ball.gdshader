shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// A soft ball of light that always faces the camera; `ring` turns it into a wave lying on the ground.
uniform vec3 tint : source_color = vec3(0.25, 0.5, 1.0);
uniform float strength = 1.0;
uniform bool ring = false;

void vertex() {
	if (!ring) {
		float size = length(MODEL_MATRIX[0].xyz);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, MODEL_MATRIX[3]);
	}
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float light;
	if (ring) {
		light = smoothstep(0.55, 0.9, d) * smoothstep(1.0, 0.92, d);
	} else {
		float out_there = max(1.0 - d, 0.0);
		light = pow(out_there, 2.5) + 2.5 * pow(out_there, 9.0);
	}
	ALBEDO = mix(tint, vec3(0.9, 0.96, 1.0), clamp(light - 0.7, 0.0, 1.0)) * light * strength;
}
