shader_type spatial;
// The ground of the Gloamfields: eleven soils in one array, height-blended by two splat maps like the forest's ground
// (terrain.gdshader), granite on the steep, and along the border the forest's own grass and floor until the mist begins.

#include "res://assets/shaders/include/noise.gdshaderinc"

uniform sampler2DArray soils : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_floor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D splat_a : filter_linear, repeat_disable; // litter, track, moss, yard
uniform sampler2D splat_b : filter_linear, repeat_disable; // ploughed, mud, grave, bog
uniform sampler2D mist_tex : filter_linear, repeat_disable;
uniform vec2 world_from = vec2(528.0, -576.0);
uniform vec2 world_span = vec2(1056.0, 1152.0);
uniform float tile = 5.0;
uniform float rock_tile = 3.5;

varying vec3 wpos;
varying vec3 wnorm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnorm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

float lum(vec3 c) {
	return dot(c, vec3(0.3, 0.55, 0.15));
}

vec3 soil(float layer, vec2 p, float m, vec2 dx, vec2 dy) {
	vec3 a = textureGrad(soils, vec3(p / tile, layer), dx / tile, dy / tile).rgb;
	vec3 b = textureGrad(soils, vec3(p / (tile * 1.93) + vec2(0.37, 0.61), layer), dx / (tile * 1.93), dy / (tile * 1.93)).rgb;
	return mix(a, b, m);
}

vec3 woods(sampler2D t, vec2 p, float m, vec2 dx, vec2 dy) {
	return mix(textureGrad(t, p / tile, dx / tile, dy / tile).rgb, textureGrad(t, p / (tile * 1.93) + vec2(0.37, 0.61), dx / (tile * 1.93), dy / (tile * 1.93)).rgb, m);
}

vec3 triplanar(sampler2D t, vec3 p, vec3 n, vec3 px, vec3 py) {
	vec3 w = pow(abs(n), vec3(4.0));
	w /= (w.x + w.y + w.z);
	return textureGrad(t, p.zy, px.zy, py.zy).rgb * w.x + textureGrad(t, p.xz, px.xz, py.xz).rgb * w.y + textureGrad(t, p.xy, px.xy, py.xy).rgb * w.z;
}

void fragment() {
	vec2 p = wpos.xz;
	vec2 suv = (p - world_from) / world_span;
	vec4 a = texture(splat_a, suv);
	vec4 b = texture(splat_b, suv);
	float large = fbm(p * 0.03);
	float mid = fbm(p * 0.25 + vec2(13.0, 5.0));
	float m = smoothstep(0.3, 0.7, fbm(p * 0.05 + vec2(3.0, 9.0)));
	float mist = smoothstep(0.3, 0.7, texture(mist_tex, suv).r + (mid - 0.5) * 0.7);
	vec3 dx = dFdx(wpos);
	vec3 dy = dFdy(wpos);

	// What each soil weighs; only the heaviest three or so are ever read.
	float edge = (mid - 0.5) * 0.5;
	float lush = smoothstep(0.42, 0.62, fbm(p * 0.018 + vec2(31.0, 7.0)));
	float h[8];
	h[0] = 0.42;
	h[1] = a.r * 1.15 + edge * 0.8;
	h[2] = a.g * 1.25 + edge * 0.6;
	h[3] = a.b * 1.15 + edge;
	h[4] = a.a * 1.2 + edge * 0.8;
	h[5] = b.r * 1.3 + edge * 0.5;
	h[6] = b.g * 1.3 + edge * 0.5;
	h[7] = max(b.b, b.a) * 1.25 + edge * 0.6;
	float top = 0.0;
	for (int i = 0; i < 8; i++) {
		top = max(top, h[i]);
	}
	vec3 sum = vec3(0.0);
	float total = 0.0;
	for (int i = 0; i < 8; i++) {
		float w = max(h[i] - top + 0.16, 0.0);
		if (w <= 0.0) {
			continue;
		}
		vec3 c;
		if (i == 0) {
			c = mist < 1.0 ? woods(tex_grass, p, m, dx.xz, dy.xz) : vec3(0.0);
			if (mist > 0.0) {
				vec3 g = lush < 1.0 ? soil(1.0, p, m, dx.xz, dy.xz) : vec3(0.0);
				if (lush > 0.0) {
					g = mix(g, soil(large > 0.5 ? 0.0 : 2.0, p, m, dx.xz, dy.xz), lush);
				}
				c = mix(c, g, mist);
			}
		} else if (i == 1) {
			c = mist < 1.0 ? woods(tex_floor, p, m, dx.xz, dy.xz) : vec3(0.0);
			if (mist > 0.0) {
				c = mix(c, soil(3.0, p, m, dx.xz, dy.xz), mist);
			}
		} else {
			float close = i == 4 ? 1.7 : 1.0; // the yard's stones smaller
			c = soil(i == 7 ? (b.b > b.a ? 9.0 : 10.0) : float(i + 2), p * close, m, dx.xz * close, dy.xz * close);
		}
		w *= 0.75 + lum(c);
		sum += c * w;
		total += w;
	}
	vec3 col = sum / total;

	float slope = 1.0 - wnorm.y;
	float rock = smoothstep(0.24, 0.42, slope + (mid - 0.5) * 0.25);
	if (rock > 0.0) {
		vec3 c_rock = triplanar(tex_rock, wpos / rock_tile, wnorm, dx / rock_tile, dy / rock_tile) * vec3(0.70, 0.75, 0.73);
		c_rock = mix(c_rock, soil(5.0, p, m, dx.xz, dy.xz) * 0.9, smoothstep(0.55, 0.75, wnorm.y + (fbm(wpos.xz * 0.4 + wpos.y * 0.3) - 0.5) * 0.5));
		col = mix(col, c_rock, rock);
	}
	col *= 0.85 + 0.3 * large;
	ALBEDO = col;
	ROUGHNESS = mix(0.95, 0.8, rock);
	SPECULAR = 0.25;
	float l = lum(col);
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(dFdx(l), 0.0, dFdy(l), 0.0)).xyz * 2.0);
}
