shader_type canvas_item;
// Ground of the wooden panels: dark stained leather with the map's contour lines just showing, darker at the edges.
uniform vec2 size = vec2(800.0, 600.0);
uniform float radius = 10.0;
uniform vec4 ground : source_color = vec4(0.095, 0.075, 0.055, 0.97);
uniform vec4 line : source_color = vec4(0.95, 0.8, 0.5, 1.0);

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void fragment() {
	vec2 p = UV * size;
	float h = noise(p / 260.0) * 0.6 + noise(p / 130.0 + 4.0) * 0.3 + noise(p / 60.0 + 9.0) * 0.1;
	float iso = h * 14.0;
	float contour = 1.0 - smoothstep(0.0, 1.6, abs(fract(iso) - 0.5) / fwidth(iso));
	float grain = hash(floor(p)) * 0.5 + noise(p / 3.0) * 0.5;
	vec2 d = min(p, size - p);
	float edge = smoothstep(0.0, 130.0, min(d.x, d.y));
	vec3 c = ground.rgb * (0.82 + 0.3 * grain) * (0.62 + 0.38 * edge) * (0.9 + 0.35 * h);
	vec2 q = abs(p - size * 0.5) - size * 0.5 + radius;
	float out_by = length(max(q, 0.0)) - radius;  // rounded corners
	COLOR = vec4(c + line.rgb * contour * 0.035, ground.a * (1.0 - smoothstep(-1.0, 0.0, out_by)));
}
