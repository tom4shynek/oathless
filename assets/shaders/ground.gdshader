shader_type canvas_item;
// Painterly forest-floor ground. Works in the Polygon2D's local space,
// which equals world space for the level's Ground node.

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform vec4 grass_deep : source_color = vec4(0.13, 0.24, 0.12, 1.0);
uniform vec4 grass_mid : source_color = vec4(0.27, 0.43, 0.17, 1.0);
uniform vec4 grass_sun : source_color = vec4(0.55, 0.64, 0.28, 1.0);
uniform vec4 moss_tint : source_color = vec4(0.24, 0.32, 0.11, 1.0);
uniform vec4 dirt_color : source_color = vec4(0.50, 0.39, 0.25, 1.0);

uniform vec2 clearing_center = vec2(1600.0, 1180.0);
uniform float clearing_radius = 720.0;

uniform float path_base_x = 1500.0;
uniform float path_amplitude = 160.0;
uniform float path_frequency = 0.0021;
uniform float path_phase = 0.6;
uniform float path_start_y = 1150.0;
uniform float path_width = 62.0;

varying vec2 local_pos;

void vertex() {
	local_pos = VERTEX;
}

void fragment() {
	vec2 p = local_pos;
	float large = fbm(p * 0.0012);
	float mid = fbm(p * 0.0045 + vec2(31.0, 7.0));
	// Slanted, stretched noise reads like brush strokes.
	float stroke = fbm(vec2(p.x * 0.035 + p.y * 0.012, p.y * 0.09));
	float fine = value_noise(p * 0.25);

	// Sunlit clearing vs. shaded forest floor.
	float dc = length((p - clearing_center) / vec2(1.0, 0.85)) / clearing_radius;
	float sun = 1.0 - smoothstep(0.55, 1.25, dc + (large - 0.5) * 0.35);

	vec3 col = mix(grass_deep.rgb, grass_mid.rgb, smoothstep(0.25, 0.75, large * 0.6 + sun * 0.6));
	col = mix(col, grass_sun.rgb, smoothstep(0.5, 0.85, mid) * sun * 0.75);
	col = mix(col, moss_tint.rgb, smoothstep(0.55, 0.75, large) * (1.0 - sun) * 0.5);
	col *= 0.86 + 0.26 * stroke;
	col *= 0.97 + 0.06 * fine;

	// Winding dirt path leading south out of the clearing.
	float px = path_base_x + path_amplitude * sin(p.y * path_frequency + path_phase);
	float pd = abs(p.x - px) + (mid - 0.5) * 50.0;
	float path_mask = (1.0 - smoothstep(path_width * 0.55, path_width, pd))
		* smoothstep(path_start_y - 150.0, path_start_y + 120.0, p.y);
	// Scattered bare patches inside the clearing.
	float bare = smoothstep(0.64, 0.7, fbm(p * 0.003 + vec2(71.0, 3.0))) * sun;
	float dirt_mask = max(path_mask, bare * 0.8);
	vec3 dirt = dirt_color.rgb * (0.82 + 0.3 * stroke);
	col = mix(col, dirt, dirt_mask * 0.9);

	col *= mix(0.62, 1.05, sun);
	COLOR = vec4(col, 1.0);
}
