shader_type spatial;
// Alpha-tested foliage cards of the Wildwood kit: atlas × vertex colour (tint
// and baked AO), outward crown normals kept on both sides, light through the
// leaves (backlight), wind sway of the whole plant + leaf flutter.

render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform float alpha_cut = 0.45;
uniform vec3 backlight_tint : source_color = vec3(0.45, 0.55, 0.2);
uniform float wind_strength = 1.0;
uniform vec2 wind_dir = vec2(0.8, 0.6);
// Low plants: bend the normal towards world up (lit like the ground) and brighten.
uniform float up_normal = 0.0;
uniform float brightness = 1.0;

#include "res://prototypes/forest_3d/shaders/wind.gdshaderinc"

void vertex() {
	vec3 inst = MODEL_MATRIX[3].xyz;
	VERTEX += wind_offset(VERTEX, inst, TIME, wind_strength, wind_dir, true, MODEL_MATRIX);
}

void fragment() {
	vec4 t = texture(albedo_tex, UV);
	// Godot flips back-face normals; the cards' custom normals point out of the
	// crown on both sides, so undo that.
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	if (up_normal > 0.0) {
		vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
		NORMAL = normalize(mix(NORMAL, up, up_normal));
	}
	ALBEDO = t.rgb * COLOR.rgb * brightness;
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = alpha_cut;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(albedo_tex, 0));
	ROUGHNESS = 0.85;
	SPECULAR = 0.3;
	BACKLIGHT = backlight_tint * COLOR.rgb * 1.5;
}
