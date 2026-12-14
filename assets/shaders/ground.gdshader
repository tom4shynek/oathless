shader_type canvas_item;
// Painterly forest-floor ground. Works in the Polygon2D's local space,
// which equals world space for the level's Ground node.
// Sunlit clearings and a winding dirt path are given as uniforms by the level.

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform vec4 grass_deep : source_color = vec4(0.12, 0.29, 0.18, 1.0);
uniform vec4 grass_mid : source_color = vec4(0.27, 0.55, 0.30, 1.0);
uniform vec4 grass_sun : source_color = vec4(0.52, 0.74, 0.36, 1.0);
uniform vec4 moss_tint : source_color = vec4(0.18, 0.34, 0.2, 1.0);
uniform vec4 dirt_color : source_color = vec4(0.62, 0.47, 0.30, 1.0);

// Up to 6 clearings: xy = centre, z = radius.
uniform vec3 clearings[6];
uniform int clearing_count = 0;
// Path polyline, up to 10 points.
// Polyline(s); a point with x < 0 breaks the line (starts a new branch).
uniform vec2 path_points[16];
uniform int path_count = 0;
uniform float path_width = 64.0;

varying vec2 local_pos;

void vertex() {
	local_pos = VERTEX;
}

float segment_distance(vec2 p, vec2 a, vec2 b) {
	vec2 ab = b - a;
	float t = clamp(dot(p - a, ab) / max(dot(ab, ab), 0.001), 0.0, 1.0);
	return length(p - (a + ab * t));
}

void fragment() {
	vec2 p = local_pos;
	float large = fbm(p * 0.0012);
	float mid = fbm(p * 0.0045 + vec2(31.0, 7.0));
	// Slanted, stretched noise reads like brush strokes.
	float stroke = fbm(vec2(p.x * 0.035 + p.y * 0.012, p.y * 0.09));
	float fine = value_noise(p * 0.25);

	float sun = 0.0;
	for (int i = 0; i < clearing_count; i++) {
		vec3 c = clearings[i];
		float dc = length((p - c.xy) / vec2(1.0, 0.85)) / c.z;
		sun = max(sun, 1.0 - smoothstep(0.55, 1.25, dc + (large - 0.5) * 0.35));
	}

	vec3 col = mix(grass_deep.rgb, grass_mid.rgb, smoothstep(0.25, 0.75, large * 0.6 + sun * 0.6));
	col = mix(col, grass_sun.rgb, smoothstep(0.5, 0.85, mid) * sun * 0.7);
	col = mix(col, moss_tint.rgb, smoothstep(0.55, 0.75, large) * (1.0 - sun) * 0.5);
	col *= 0.88 + 0.22 * stroke;
	col *= 0.97 + 0.06 * fine;

	float pd = 1e6;
	for (int i = 0; i < path_count - 1; i++) {
		if (path_points[i].x < 0.0 || path_points[i + 1].x < 0.0) {
			continue;
		}
		pd = min(pd, segment_distance(p, path_points[i], path_points[i + 1]));
	}
	pd += (mid - 0.5) * 50.0;
	float path_mask = 1.0 - smoothstep(path_width * 0.55, path_width, pd);
	float bare = smoothstep(0.64, 0.7, fbm(p * 0.003 + vec2(71.0, 3.0))) * sun;
	float dirt_mask = max(path_mask, bare * 0.75);
	vec3 dirt = dirt_color.rgb * (0.82 + 0.3 * stroke);
	col = mix(col, dirt, dirt_mask * 0.9);

	col *= mix(0.66, 1.04, sun);
	COLOR = vec4(col, 1.0);
}
