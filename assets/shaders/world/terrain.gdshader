shader_type spatial;
// Forest-floor terrain: seven tileable ground textures height-blended by two
// splat maps (painted by the scatter pass), granite with moss on steep slopes
// (triplanar), a fake bump from the texture brightness.

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform sampler2D tex_grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_grass_dry : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_floor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_mud : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_gravel : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D splat_a : filter_linear;
uniform sampler2D splat_b : filter_linear;
// The north-western corner of the world and how far it goes from there.
uniform vec2 world_from = vec2(-336.0, -576.0);
uniform vec2 world_span = vec2(672.0, 912.0);
// How far the blight has got (ForestTerrain.taint_texture()).
uniform sampler2D blight_tex : filter_linear, repeat_disable, hint_default_black;
uniform float tile = 5.0;
uniform float rock_tile = 3.5;
uniform vec3 tint : source_color = vec3(1.0);

varying vec3 wpos;
varying vec3 wnorm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnorm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

// How the ground's textures run across the screen: read inside a branch they have to be told.
struct Run {
	vec2 a_x;
	vec2 a_y;
	vec2 b_x;
	vec2 b_y;
};

vec3 tex2(sampler2D t, vec2 p, float m, Run r) {
	vec3 a = textureGrad(t, p / tile, r.a_x, r.a_y).rgb;
	vec3 b = textureGrad(t, p / (tile * 1.93) + vec2(0.37, 0.61), r.b_x, r.b_y).rgb;
	return mix(a, b, m);
}

float lum(vec3 c) {
	return dot(c, vec3(0.3, 0.55, 0.15));
}

vec3 triplanar(sampler2D t, vec3 p, vec3 n, vec3 px, vec3 py) {
	vec3 w = pow(abs(n), vec3(4.0));
	w /= (w.x + w.y + w.z);
	return textureGrad(t, p.zy / rock_tile, px.zy, py.zy).rgb * w.x + textureGrad(t, p.xz / rock_tile, px.xz, py.xz).rgb * w.y
		+ textureGrad(t, p.xy / rock_tile, px.xy, py.xy).rgb * w.z;
}

void fragment() {
	vec2 p = wpos.xz;
	vec2 suv = (p - world_from) / world_span;
	vec4 a = texture(splat_a, suv);
	vec4 b = texture(splat_b, suv);
	float large = fbm(p * 0.03);
	float mid = fbm(p * 0.25 + vec2(13.0, 5.0));
	float m = smoothstep(0.3, 0.7, fbm(p * 0.05 + vec2(3.0, 9.0)));

	vec3 dx = dFdx(wpos);
	vec3 dy = dFdy(wpos);
	Run run = Run(dx.xz / tile, dy.xz / tile, dx.xz / (tile * 1.93), dy.xz / (tile * 1.93));

	// How high each ground reaches without its texture's own relief (`_0`): the relief only adds, at most its factor.
	// One that can't come within `soft` of the highest even so has no weight at all, so its textures are not read.
	float edge = (mid - 0.5) * 0.5;
	float soft = 0.1;
	float grass_0 = 0.32;
	float dry_0 = b.r * 1.1 + edge;
	float floor_0 = a.r * 1.15 + edge * 0.8;
	float moss_0 = a.b * 1.15 + edge;
	float dirt_0 = a.g * 1.25 + edge * 0.6;
	float h_mud = b.g * 1.3 + edge * 0.5;
	float gravel_0 = a.a * 1.2 + edge;
	float least = max(max(max(grass_0, dry_0), max(floor_0, moss_0)), max(max(dirt_0, h_mud), gravel_0)) - soft - 0.001;

	// Steep ground is bare granite, mossy where it faces up.
	float slope = 1.0 - wnorm.y;
	float rock = smoothstep(0.3, 0.5, slope + (mid - 0.5) * 0.25);

	vec3 c_grass = vec3(0.0);
	vec3 c_dry = vec3(0.0);
	vec3 c_floor = vec3(0.0);
	vec3 c_moss = vec3(0.0);
	vec3 c_dirt = vec3(0.0);
	vec3 c_mud = vec3(0.0);
	vec3 c_gravel = vec3(0.0);
	if (grass_0 + 0.3 > least) {
		c_grass = tex2(tex_grass, p, m, run);
	}
	if (dry_0 + 0.3 > least) {
		c_dry = tex2(tex_grass_dry, p, m, run);
	}
	if (floor_0 + 0.3 > least) {
		c_floor = tex2(tex_floor, p, m, run);
	}
	if (moss_0 + 0.35 > least || rock > 0.0) {
		c_moss = tex2(tex_moss, p, m, run);
	}
	if (dirt_0 + 0.2 > least) {
		c_dirt = tex2(tex_dirt, p, m, run);
	}
	if (h_mud > least) {
		c_mud = tex2(tex_mud, p, m, run);
	}
	if (gravel_0 + 0.35 > least) {
		c_gravel = tex2(tex_gravel, p, m, run);
	}

	float h_grass = grass_0 + lum(c_grass) * 0.3;
	float h_dry = dry_0 + lum(c_dry) * 0.3;
	float h_floor = floor_0 + lum(c_floor) * 0.3;
	float h_moss = moss_0 + lum(c_moss) * 0.35;
	float h_dirt = dirt_0 + lum(c_dirt) * 0.2;
	float h_gravel = gravel_0 + lum(c_gravel) * 0.35;
	float top = max(max(max(h_grass, h_dry), max(h_floor, h_moss)), max(max(h_dirt, h_mud), h_gravel));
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

	if (rock > 0.0) {
		vec3 c_rock = triplanar(tex_rock, wpos, wnorm, dx / rock_tile, dy / rock_tile) * vec3(0.72, 0.75, 0.74);
		float moss_on_rock = smoothstep(0.55, 0.75, wnorm.y + (fbm(wpos.xz * 0.4 + wpos.y * 0.3) - 0.5) * 0.5);
		c_rock = mix(c_rock, c_moss * 0.9, moss_on_rock);
		col = mix(col, c_rock, rock);
	}

	col *= 0.85 + 0.3 * large;
	// Sick ground in the corrupted north.
	float ill = texture(blight_tex, suv).r;
	col = mix(col, mix(vec3(lum(col)), col, 0.55) * vec3(0.80, 0.84, 0.76), ill);
	ALBEDO = col * tint;
	ROUGHNESS = mix(0.95, 0.8, rock);
	SPECULAR = 0.25;
	// Fake bump: brighter texels stand out a little (reads as relief under low sun).
	float l = lum(col);
	vec3 bump = vec3(dFdx(l), 0.0, dFdy(l));
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(bump.x, 0.0, bump.z, 0.0)).xyz * 2.0);
}
