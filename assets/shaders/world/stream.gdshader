shader_type spatial;
// A forest brook: clear and brown-green over its gravel, ripples running downstream
// (UV.y = metres along the bed), light catching on them, a little foam on the stones,
// fading out where it meets the banks.

render_mode blend_mix, depth_draw_always, cull_disabled, diffuse_burley, specular_schlick_ggx, unshaded;

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform vec3 shallow : source_color = vec3(0.34, 0.36, 0.26);
uniform vec3 deep : source_color = vec3(0.025, 0.04, 0.035);
uniform vec3 sky : source_color = vec3(0.58, 0.66, 0.68);
uniform float speed = 0.9;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float ripples(vec2 uv, float t) {
	vec2 q = vec2(uv.x * 2.2, uv.y * 0.9 - t * speed);
	return value_noise(q * 1.6) * 0.55 + value_noise(q * 4.1 + vec2(3.1, -t * 0.6)) * 0.3 + value_noise(q * 9.0) * 0.15;
}

void fragment() {
	float t = TIME;
	vec2 uv = UV;
	float e = 0.05;
	float h0 = ripples(uv, t);
	vec3 n = normalize(vec3((h0 - ripples(uv + vec2(e, 0.0), t)) * 0.9, 1.0, (h0 - ripples(uv + vec2(0.0, e), t)) * 1.6));
	vec3 nv = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	float d_raw = texture(depth_tex, SCREEN_UV).r;
	vec4 under = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d_raw, 1.0);
	under.xyz /= under.w;
	float d = max(VERTEX.z - under.z, 0.0);
	float k = 1.0 - exp(-d * 3.2);
	// Through the water: the bed, browned and darkened with depth.
	vec3 refr = texture(screen_tex, SCREEN_UV + nv.xz * 0.025 * k).rgb;
	vec3 body = mix(refr * vec3(0.62, 0.66, 0.52), deep, k * 0.8);
	// On it: the sky and the crowns, more the flatter it is seen.
	float facing = clamp(dot(normalize(-VERTEX), nv), 0.0, 1.0);
	float fres = 0.08 + 0.92 * pow(1.0 - facing, 5.0);
	vec3 refl = mix(vec3(0.05, 0.065, 0.05), sky * 0.62, smoothstep(0.3, 0.95, value_noise(wpos.xz * 0.12) * 0.7 + 0.3));
	vec3 col = mix(body, refl, clamp(fres * 0.75 + 0.1, 0.0, 0.6));
	// Glints of light on the ripples, and streaks of froth where it runs fast.
	vec3 l = normalize((VIEW_MATRIX * vec4(0.4, 0.75, 0.35, 0.0)).xyz);
	col += pow(max(dot(reflect(normalize(VERTEX), nv), l), 0.0), 90.0) * 0.9;
	float streak = value_noise(vec2(uv.x * 9.0, uv.y * 0.7 - t * speed * 1.3));
	col = mix(col, vec3(0.6, 0.62, 0.56), smoothstep(0.8, 0.93, streak) * 0.16);
	col = mix(col, vec3(0.5, 0.52, 0.46), (1.0 - smoothstep(0.02, 0.09, d)) * 0.2);
	ALBEDO = col;
	float side = 1.0 - smoothstep(0.78, 1.0, abs(uv.x * 2.0 - 1.0));
	ALPHA = clamp(smoothstep(0.0, 0.05, d) * side, 0.0, 1.0);
}
