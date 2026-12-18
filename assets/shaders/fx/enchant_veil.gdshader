shader_type spatial;
// A wide, soft veil of light along a blade (EnchantGlow3D style 5): a strip from the guard to the tip that always turns
// its face to the camera round the weapon's own line (bent with a bow), brightest along the steel and fading far out,
// with streaks of light flowing up it.
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled, world_vertex_coords;

uniform vec3 glow_color : source_color = vec3(0.3, 1.0, 0.85);
uniform float energy = 1.0;
uniform float width = 0.16;
varying float across;  // 1 when the blade lies across the view, 0 when it points at the camera

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	vec3 axis = normalize(NORMAL);  // the way along the weapon here (EnchantGlow3D puts it in NORMAL)
	vec3 to_cam = normalize(CAMERA_POSITION_WORLD - VERTEX);
	vec3 side = normalize(cross(axis, to_cam));
	across = smoothstep(0.15, 0.6, length(cross(axis, to_cam)));
	float v = UV.y;
	float shape = smoothstep(0.0, 0.18, v) * (1.0 - smoothstep(0.7, 1.0, v) * 0.8);
	VERTEX += side * (UV.x - 0.5) * 2.0 * width * (0.35 + 0.65 * shape);
}

void fragment() {
	float x = (UV.x - 0.5) * 2.0;
	float v = UV.y;
	float core = exp(-x * x * 18.0);
	float soft = exp(-x * x * 4.0) * (1.0 - x * x);
	float n = noise(vec2(x * 3.0, v * 7.0 - TIME * 1.4)) * 0.6 + noise(vec2(x * 7.0 + 3.0, v * 15.0 - TIME * 2.3)) * 0.4;
	float ends = smoothstep(0.0, 0.12, v) * (1.0 - smoothstep(0.88, 1.0, v));
	float a = (core * 0.55 + soft * 0.45 * (0.4 + 0.9 * n)) * ends * across;
	ALBEDO = glow_color * energy * a * (0.85 + 0.15 * sin(TIME * 2.1));
}
