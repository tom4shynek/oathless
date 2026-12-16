shader_type canvas_item;
// Backdrop of a talent picture: a glow of the branch's colour with rays and smoke, dark towards the rim.
uniform vec4 glow : source_color = vec4(1.0, 0.5, 0.2, 1.0);
uniform vec4 deep : source_color = vec4(0.1, 0.04, 0.03, 1.0);
uniform float seed = 0.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7)) + seed) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
	float s = 0.0, a = 0.5;
	for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= 0.5; }
	return s;
}
void fragment() {
	vec2 q = UV - 0.5;
	float r = length(q) * 2.0;
	float smoke = fbm(UV * 4.0 + vec2(seed * 1.7, seed));
	float rays = fbm(vec2(atan(q.y, q.x) * 3.2 + seed, r * 0.7));
	float light = smoothstep(1.05, 0.0, r) * (0.45 + 0.55 * smoke) + smoothstep(0.55, 0.8, rays) * smoothstep(1.0, 0.2, r) * 0.35;
	vec3 c = mix(deep.rgb * (0.55 + 0.6 * smoke), glow.rgb, clamp(light, 0.0, 1.0));
	c += glow.rgb * pow(max(0.0, 1.0 - r), 3.0) * 0.5;
	COLOR = vec4(c, 1.0);
}
