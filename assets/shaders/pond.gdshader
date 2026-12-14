shader_type canvas_item;
// Pond: muddy shore, depth gradient, drifting ripples and a soft rim,
// all from an ellipse in the node's local space (centre = origin).

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform vec2 radii = vec2(270.0, 165.0);
uniform vec4 deep_color : source_color = vec4(0.06, 0.20, 0.25, 1.0);
uniform vec4 shallow_color : source_color = vec4(0.20, 0.44, 0.42, 1.0);
uniform vec4 rim_color : source_color = vec4(0.78, 0.88, 0.76, 1.0);
uniform vec4 mud_color : source_color = vec4(0.24, 0.21, 0.13, 1.0);
uniform vec4 sky_tint : source_color = vec4(0.78, 0.9, 0.92, 1.0);

varying vec2 local_pos;

void vertex() {
	local_pos = VERTEX;
}

void fragment() {
	vec2 p = local_pos;
	float d = length(p / radii);
	float e = d + (fbm(p * 0.012) - 0.5) * 0.16;

	float mud_alpha = 1.0 - smoothstep(1.0, 1.22, e);
	vec3 col = mud_color.rgb * (0.85 + 0.3 * fbm(p * 0.05));

	float water = 1.0 - smoothstep(0.965, 1.0, e);
	float depth = 1.0 - smoothstep(0.15, 0.95, e);
	vec3 wcol = mix(shallow_color.rgb, deep_color.rgb, depth);

	float t = TIME;
	float r1 = fbm(p * 0.018 + vec2(t * 0.08, t * 0.05));
	float r2 = fbm(p * 0.03 - vec2(t * 0.06, -t * 0.04));
	float r = r1 * 0.55 + r2 * 0.45;
	float bands = smoothstep(0.54, 0.58, r) - smoothstep(0.58, 0.64, r);
	wcol += bands * 0.09 * sky_tint.rgb;

	// Sky reflection, brighter towards the top-left (light direction).
	float refl = 1.0 - smoothstep(-0.8, 0.6, (p.x / radii.x + p.y / radii.y) * 0.5);
	wcol = mix(wcol, sky_tint.rgb, refl * 0.2 * depth);

	float rim = smoothstep(0.86, 0.97, e) * water;
	wcol = mix(wcol, rim_color.rgb, rim * 0.35);

	col = mix(col, wcol, water);
	COLOR = vec4(col, max(water, mud_alpha * 0.85));
}
