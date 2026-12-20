shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// A small warm twinkle over a thing lying about (LooseGlints): a soft core, now and then a four-pointed flash.

uniform vec3 tint = vec3(1.0, 0.86, 0.55);

varying float phase;

void vertex() {
	phase = fract(sin(float(INSTANCE_ID) * 12.9898) * 43758.5453);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 uv = UV * 2.0 - 1.0;
	float t = TIME * 1.6 + phase * 6.283;
	float r = length(uv);
	float core = exp(-r * r * 26.0);
	float cross = exp(-abs(uv.x) * 30.0) * exp(-abs(uv.y) * 4.0) + exp(-abs(uv.y) * 30.0) * exp(-abs(uv.x) * 4.0);
	float tw = pow(max(sin(t), 0.0), 6.0);
	ALBEDO = tint;
	ALPHA = clamp(core * (0.45 + 0.55 * tw) + cross * 0.55 * tw, 0.0, 1.0);
}
