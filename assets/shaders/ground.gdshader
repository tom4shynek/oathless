shader_type canvas_item;
// Textured forest-floor ground. Works in the Polygon2D's local space, which
// equals world space for the level's Ground node.
//
// Seven tileable terrain textures (tools/blender/wildwood_tex.py) blended by
// two splat maps the level builder bakes from what it placed:
//   splat_a: r forest floor (under canopies), g dirt (paths, camp), b moss
//            (round rocks and logs, damp hollows), a gravel (rocky ground)
//   splat_b: r dry grass, g mud (lake shore), b canopy shade
// Grass is the base. Edges are height-blended with each texture's brightness
// and noise, so transitions look like real ground rather than soft gradients.

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform sampler2D tex_grass : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_grass_dry : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_floor : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_moss : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_dirt : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_mud : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_gravel : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D splat_a : filter_linear;
uniform sampler2D splat_b : filter_linear;
// World rectangle the splat maps cover (x, y, width, height).
uniform vec4 world_rect = vec4(0.0, 0.0, 12800.0, 9600.0);
// World pixels per texture repeat.
uniform float tile_size = 560.0;
uniform vec3 tint : source_color = vec3(1.0);
uniform float shade_strength = 0.45;

varying vec2 local_pos;

void vertex() {
	local_pos = VERTEX;
}

// Two scales of the same texture mixed by large noise: hides tiling.
vec3 sample_t(sampler2D t, vec2 p, float m) {
	vec3 a = texture(t, p / tile_size).rgb;
	vec3 b = texture(t, p / (tile_size * 1.93) + vec2(0.37, 0.61)).rgb;
	return mix(a, b, m);
}

float lum(vec3 c) {
	return dot(c, vec3(0.3, 0.55, 0.15));
}

void fragment() {
	vec2 p = local_pos;
	vec2 suv = (p - world_rect.xy) / world_rect.zw;
	vec4 a = texture(splat_a, suv);
	vec4 b = texture(splat_b, suv);
	float large = fbm(p * 0.0011);
	float mid = fbm(p * 0.006 + vec2(13.0, 5.0));
	float m = smoothstep(0.3, 0.7, fbm(p * 0.0016 + vec2(3.0, 9.0)));

	vec3 c_grass = sample_t(tex_grass, p, m);
	vec3 c_dry = sample_t(tex_grass_dry, p, m);
	vec3 c_floor = sample_t(tex_floor, p, m);
	vec3 c_moss = sample_t(tex_moss, p, m);
	vec3 c_dirt = sample_t(tex_dirt, p, m);
	vec3 c_mud = sample_t(tex_mud, p, m);
	vec3 c_gravel = sample_t(tex_gravel, p, m);

	// Breaks up the splat edges.
	float edge = (mid - 0.5) * 0.5;
	float h_grass = 0.32 + lum(c_grass) * 0.3;
	float h_dry = b.r * 1.1 + edge + lum(c_dry) * 0.3;
	float h_floor = a.r * 1.15 + edge * 0.8 + lum(c_floor) * 0.3;
	float h_moss = a.b * 1.15 + edge + lum(c_moss) * 0.35;
	float h_dirt = a.g * 1.25 + edge * 0.6 + lum(c_dirt) * 0.2;
	float h_mud = b.g * 1.3 + edge * 0.5;
	float h_gravel = a.a * 1.2 + edge + lum(c_gravel) * 0.35;
	float top = max(max(max(h_grass, h_dry), max(h_floor, h_moss)), max(max(h_dirt, h_mud), h_gravel));
	float soft = 0.1;
	float w_grass = max(h_grass - top + soft, 0.0);
	float w_dry = max(h_dry - top + soft, 0.0);
	float w_floor = max(h_floor - top + soft, 0.0);
	float w_moss = max(h_moss - top + soft, 0.0);
	float w_dirt = max(h_dirt - top + soft, 0.0);
	float w_mud = max(h_mud - top + soft, 0.0);
	float w_gravel = max(h_gravel - top + soft, 0.0);
	float total = w_grass + w_dry + w_floor + w_moss + w_dirt + w_mud + w_gravel;
	vec3 col = (c_grass * w_grass + c_dry * w_dry + c_floor * w_floor + c_moss * w_moss
		+ c_dirt * w_dirt + c_mud * w_mud + c_gravel * w_gravel) / total;

	// Big soft light variation and the shade of the canopies above.
	col *= 0.86 + 0.26 * large;
	col *= 1.0 - shade_strength * smoothstep(0.05, 0.9, b.b);
	COLOR = vec4(col * tint, 1.0);
}
