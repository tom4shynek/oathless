shader_type spatial;
// Clear jelly: bends and tints what is behind or inside it, deeper = greener, bright rim and gloss.
// Vertex colour = colour of the jelly (linear, from Blender).
render_mode cull_back, depth_draw_always;

uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform float refraction : hint_range(0.0, 0.2) = 0.012;
uniform float density : hint_range(0.0, 10.0) = 2.4;
uniform float body_light : hint_range(0.0, 1.0) = 0.22;
uniform float roughness : hint_range(0.0, 1.0) = 0.08;

float scene_distance(vec2 uv, mat4 inv_proj) {
	vec4 p = inv_proj * vec4(uv * 2.0 - 1.0, texture(depth_tex, uv).r, 1.0);
	return -p.z / p.w;
}

void fragment() {
	if (IN_SHADOW_PASS) {
		discard; // light passes through to the bones inside
	}
	vec2 uv = SCREEN_UV - NORMAL.xy * refraction * (1.0 + 1.0 / max(-VERTEX.z, 1.0));
	float behind = scene_distance(uv, INV_PROJECTION_MATRIX) + VERTEX.z;
	if (behind < 0.0) { // something in front of the jelly: do not smear it in
		uv = SCREEN_UV;
		behind = max(scene_distance(uv, INV_PROJECTION_MATRIX) + VERTEX.z, 0.0);
	}
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float thickness = min(behind, 0.2 + 0.75 * facing);
	vec3 hue = pow(COLOR.rgb, vec3(1.35));
	vec3 tint = exp(-(vec3(1.0) - COLOR.rgb) * density * (0.4 + thickness));
	vec3 through = textureLod(screen_tex, uv, 0.6).rgb * tint;
	float milky = 1.0 - exp(-thickness * density * 0.3);
	ALBEDO = hue * body_light * mix(0.45, 1.0, milky);
	EMISSION = through * mix(1.25, 1.0, milky);
	EMISSION += hue * pow(1.0 - facing, 3.0) * 0.1;
	BACKLIGHT = hue * 0.55; // lit through from behind
	ROUGHNESS = roughness;
	SPECULAR = 0.6;
}
