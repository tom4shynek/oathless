shader_type spatial;
// Dark forest pond: depth-tinted and refractive, with screen-space reflections
// of the banks and trees (a short ray march against the depth buffer, water
// pixels only) and a sky tint where the ray leaves the screen.

render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx, unshaded;

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform vec3 shallow : source_color = vec3(0.16, 0.2, 0.15);
uniform vec3 deep : source_color = vec3(0.012, 0.028, 0.032);
uniform vec3 sky : source_color = vec3(0.42, 0.52, 0.53);
uniform float murk = 1.6;
uniform float reflect_strength = 0.75;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float waves(vec2 p, float t) {
	return value_noise(p * 1.3 + vec2(t * 0.25, t * 0.1)) * 0.6 + value_noise(p * 3.1 - vec2(t * 0.2, -t * 0.3)) * 0.4;
}

vec3 view_pos(vec2 uv, mat4 inv_proj) {
	float d = texture(depth_tex, uv).r;
	vec4 p = inv_proj * vec4(uv * 2.0 - 1.0, d, 1.0);
	return p.xyz / p.w;
}

void fragment() {
	float t = TIME;
	vec2 p = wpos.xz;
	float e = 0.05;
	float h0 = waves(p, t);
	vec3 n = normalize(vec3(h0 - waves(p + vec2(e, 0.0), t), 1.0 / 0.025 * e, h0 - waves(p + vec2(0.0, e), t)));
	vec3 nv = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	// Water depth under this pixel -> colour and shore fade.
	vec3 under = view_pos(SCREEN_UV, INV_PROJECTION_MATRIX);
	float d = max(VERTEX.z - under.z, 0.0);
	float k = 1.0 - exp(-d * murk);
	vec3 refr = texture(screen_tex, SCREEN_UV + nv.xz * 0.012 * k).rgb;
	vec3 body = mix(refr * shallow * 2.2, deep, k);

	// Screen-space reflection.
	vec3 dir = normalize(reflect(normalize(VERTEX), nv));
	vec3 refl = sky * 0.55;
	float hit = 0.0;
	vec3 pos = VERTEX;
	float stp = 0.35;
	for (int i = 0; i < 28; i++) {
		pos += dir * stp;
		stp *= 1.12;
		vec4 c = PROJECTION_MATRIX * vec4(pos, 1.0);
		vec2 uv = c.xy / c.w * 0.5 + 0.5;
		if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
			break;
		}
		float scene_z = view_pos(uv, INV_PROJECTION_MATRIX).z;
		float diff = scene_z - pos.z;  // > 0: the ray is behind the visible surface
		if (diff > 0.0 && diff < 1.5 + stp * 2.0) {
			refl = textureLod(screen_tex, uv, 1.0).rgb;
			// Fade near the screen edges.
			vec2 edge = smoothstep(0.0, 0.08, uv) * smoothstep(0.0, 0.08, 1.0 - uv);
			hit = edge.x * edge.y;
			break;
		}
	}
	// Missed rays see the sky: a soft cloud pattern drifting across it.
	vec3 wdir = (INV_VIEW_MATRIX * vec4(dir, 0.0)).xyz;
	vec2 cuv = wdir.xz / max(wdir.y, 0.15) * 2.0 + vec2(t * 0.02, t * 0.01);
	float cloud = smoothstep(0.35, 0.8, fbm(cuv));
	vec3 sky_col = mix(sky * 0.5, sky * 1.05, cloud);
	refl = mix(sky_col, refl, hit);
	float fres = 0.35 + 0.65 * pow(1.0 - clamp(dot(nv, VIEW), 0.0, 1.0), 4.0);
	vec3 col = mix(body, refl, clamp(fres * reflect_strength, 0.0, 1.0));
	// Sun glint.
	vec3 l = normalize((VIEW_MATRIX * vec4(0.45, 0.55, 0.7, 0.0)).xyz);
	col += vec3(1.0, 0.92, 0.8) * pow(max(dot(reflect(-l, nv), VIEW), 0.0), 220.0) * 0.6;
	float shore = 1.0 - smoothstep(0.0, 0.35, d);
	ALBEDO = col;
	ALPHA = mix(0.6, 0.97, k) * (1.0 - shore);
}
