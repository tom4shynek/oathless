shader_type canvas_item;
// The screen during the Waystone's journey (WaystoneTravel): blue mist closes round the hero like an eye,
// a glowing rim at its edge, and opens again round him by the stone. amount 0 = nothing, 1 = closed.

uniform float amount = 0.0;
uniform vec2 centre = vec2(0.5, 0.5);  // the hero on the screen (UV)
uniform float aspect = 1.777;

const vec3 NIGHT = vec3(0.012, 0.03, 0.07);
const vec3 BLUE = vec3(0.42, 0.74, 1.0);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise(p);
		p *= 2.03;
		a *= 0.5;
	}
	return v;
}

void fragment() {
	vec2 q = (UV - centre) * vec2(aspect, 1.0);
	float r = length(q);
	float t = TIME;
	float open = mix(1.3, -0.15, amount);  // the eye's radius
	float n = fbm(q * 3.0 + vec2(t * 0.25, -t * 0.4)) - 0.5;
	float edge = r + n * 0.35;
	float a = smoothstep(open - 0.08, open + 0.12, edge);
	float rim = exp(-abs(edge - open) * 18.0) * smoothstep(0.0, 0.15, amount) * (1.0 - smoothstep(0.85, 1.0, amount));
	vec3 c = mix(NIGHT, BLUE * 0.18, fbm(q * 5.0 - vec2(0.0, t * 0.5)));
	COLOR = vec4(c * a + BLUE * rim * 1.3, clamp(a + rim * 0.9, 0.0, 1.0));
}
