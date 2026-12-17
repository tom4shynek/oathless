shader_type canvas_item;
// The dark behind the skill tree: embers of the warriors left below, the hunters'
// green above, the mages' blue right below. Moves with the board.
uniform vec2 size = vec2(1600.0, 900.0);
uniform vec2 centre;
uniform float zoom = 1.0;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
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
	vec2 w = centre + (UV - 0.5) * size * zoom;
	float r = length(w);
	vec2 d = w / max(r, 1.0);
	float war = max(dot(d, normalize(vec2(-0.86, 0.5))), 0.0);
	float hun = max(dot(d, vec2(0.0, -1.0)), 0.0);
	float mag = max(dot(d, normalize(vec2(0.86, 0.5))), 0.0);
	vec3 c = vec3(0.50, 0.17, 0.06) * pow(war, 2.5) + vec3(0.20, 0.30, 0.07) * pow(hun, 2.5) + vec3(0.07, 0.20, 0.46) * pow(mag, 2.5);
	float n = fbm(w * 0.0026 + fbm(w * 0.0021 + 3.0 + TIME * 0.012) * 1.6);
	vec3 col = vec3(0.028, 0.026, 0.028) + c * (0.12 + 0.95 * pow(n, 2.2)) * smoothstep(100.0, 700.0, r) * (1.0 - smoothstep(1000.0, 1900.0, r) * 0.8);
	col += vec3(0.30, 0.22, 0.10) * exp(-r * r / 70000.0) * 0.7;
	vec2 cell = floor(w / 9.0);
	float s = hash(cell);
	float twinkle = 0.6 + 0.4 * sin(TIME * (0.6 + s * 60.0 - 59.0) + cell.x);
	col += step(0.9965, s) * vec3(0.5, 0.45, 0.35) * (1.0 - smoothstep(0.0, 3.2, length(fract(w / 9.0) * 9.0 - 4.5))) * 0.8 * twinkle;
	vec2 q = abs(UV - 0.5) * 2.0;
	COLOR = vec4(col * (1.0 - 0.45 * smoothstep(0.6, 1.25, length(q))), 1.0);
}
