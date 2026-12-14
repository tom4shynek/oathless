shader_type spatial;
// Dark forest pond: depth-tinted, refractive, rippling normals, soft shore.

render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx;

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform vec3 shallow : source_color = vec3(0.16, 0.2, 0.15);
uniform vec3 deep : source_color = vec3(0.01, 0.025, 0.03);
uniform float murk = 1.6;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float waves(vec2 p, float t) {
	return value_noise(p * 1.3 + vec2(t * 0.25, t * 0.1)) * 0.6 + value_noise(p * 3.1 - vec2(t * 0.2, -t * 0.3)) * 0.4;
}

void fragment() {
	float t = TIME;
	vec2 p = wpos.xz;
	float e = 0.05;
	float h0 = waves(p, t);
	vec3 n = normalize(vec3(h0 - waves(p + vec2(e, 0.0), t), 1.0 / 0.04 * e, h0 - waves(p + vec2(0.0, e), t)));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	float depth = texture(depth_tex, SCREEN_UV).r;
	vec4 upos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	upos.xyz /= upos.w;
	float d = max(VERTEX.z - upos.z, 0.0);
	float k = 1.0 - exp(-d * murk);
	vec3 refr = texture(screen_tex, SCREEN_UV + n.xz * 0.015 * k).rgb;
	vec3 col = mix(refr * shallow * 2.2, deep, k);
	float shore = 1.0 - smoothstep(0.0, 0.35, d);
	ALBEDO = col;
	ROUGHNESS = 0.18;
	SPECULAR = 0.35;
	ALPHA = mix(0.55, 0.96, k) * (1.0 - shore);
}
