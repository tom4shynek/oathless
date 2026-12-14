shader_type spatial;
// Opaque Wildwood surfaces (bark, granite, wood, detail): texture × vertex
// colour. Trunks sway with the same wind as their foliage (wind_strength 0
// for rocks and deadwood).

render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform float roughness = 0.9;
uniform float wind_strength = 0.0;
uniform vec2 wind_dir = vec2(0.8, 0.6);

#include "res://assets/shaders/world3d/wind.gdshaderinc"
#include "res://assets/shaders/world3d/occlusion_fade.gdshaderinc"

void vertex() {
	if (wind_strength > 0.0) {
		vec3 inst = MODEL_MATRIX[3].xyz;
		VERTEX += wind_offset(VERTEX, inst, TIME, wind_strength, wind_dir, false, MODEL_MATRIX);
	}
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (!IN_SHADOW_PASS) {
		occlusion_fade(world_pos, CAMERA_POSITION_WORLD, FRAGCOORD.xy);
	}
	vec4 t = texture(albedo_tex, UV);
	ALBEDO = t.rgb * COLOR.rgb;
	ROUGHNESS = roughness;
	SPECULAR = 0.3;
}
