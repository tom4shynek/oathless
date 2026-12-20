shader_type canvas_item;
// Mist over the parts of the map the player has not seen: slow drifting banks,
// in the thin places the land shows through a little. Lies between the painted
// map (world_map.gdshader) and its marks.

// ExploredMap: how near the player has come, half metres.
uniform sampler2D near_tex : filter_linear, repeat_disable;
// The north-western corner of the world and how far it goes from there.
uniform vec2 world_from = vec2(-336.0, -576.0);
uniform vec2 world_span = vec2(672.0, 912.0);
uniform float sees = 48.0;
// As in world_map.gdshader.
uniform vec2 view_center = vec2(0.0);
uniform float view_size = 672.0;
uniform vec2 rect_size = vec2(900.0);
uniform bool circle = false;
// How much the mist covers where it is thin and where it is thick.
uniform float thin = 0.66;
uniform float thick = 0.92;
// Its colours where thin and thick (MapLook).
uniform vec3 mist_dark : source_color = vec3(0.42, 0.49, 0.47);
uniform vec3 mist_light : source_color = vec3(0.79, 0.81, 0.76);

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) {
		v += vnoise(p) * a;
		p = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p * 2.03;
		a *= 0.5;
	}
	return v;
}

void fragment() {
	vec2 w = view_center + (UV - 0.5) * rect_size / min(rect_size.x, rect_size.y) * view_size;
	float far = texture(near_tex, (w - world_from) / world_span).r * 127.5 - sees;  // metres beyond what he knows
	COLOR = vec4(0.0);
	if (far > -42.0) {
		float drift = TIME * 0.02;
		vec2 q = vec2(fbm(w * 0.011 + drift), fbm(w * 0.011 + vec2(5.2, 1.3) - drift));
		float m = fbm(w * 0.014 + q * 1.3);
		float fine = fbm(w * 0.045 + q * 1.5 - drift);
		float body = smoothstep(0.28, 0.7, m * 0.65 + fine * 0.35);
		vec3 col = mix(mist_dark, mist_light, body);
		float a = smoothstep(-12.0, 26.0, far + (m - 0.5) * 60.0) * mix(thin, thick, body);
		if (circle) {
			float d = length(UV - 0.5) * 2.0;
			a *= 1.0 - smoothstep(0.985, 1.0, d);
			col *= 1.0 - smoothstep(0.7, 1.0, d) * 0.28;
		} else {
			vec2 e = abs(UV - 0.5) * 2.0;
			col *= 1.0 - smoothstep(0.75, 1.0, max(e.x, e.y)) * 0.22;
		}
		COLOR = vec4(col, a);
	}
}
