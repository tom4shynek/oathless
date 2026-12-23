shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, unshaded, shadows_disabled;
// Spirit stuff of the bonus cosmetics (tools/blender/cosmetics.py): see-through, brightest at its edges, with mist
// slowly rising through it. Vertex colour = tint, 1 - UV.y = how solid (glTF turns Blender's V over).

uniform vec3 tint : source_color = vec3(1.0);
uniform float energy = 2.2;
uniform float body = 0.3;
uniform float speed = 0.25;
uniform float plain = 0.0;  // 1 = a model not made for this (a creature): its own colours and UV say nothing

uniform float rich = 1.0;  // > 1 = deeper colour (in the wood, whose light bleaches it)

varying vec3 at;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float mist(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	at = VERTEX;
}

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 1.6);
	float m = mist(at * 14.0 - vec3(0.0, TIME * speed * 14.0, 0.0)) * 0.6 + mist(at * 31.0 - vec3(0.0, TIME * speed * 22.0, 0.0)) * 0.4;
	float a = (body + rim * 0.8) * mix(0.6, 1.25, m) * mix(1.0 - UV.y, 1.0, plain);
	ALBEDO = pow(mix(COLOR.rgb, vec3(1.0), plain) * tint, vec3(rich)) * energy * mix(0.75, 1.3, rim);
	ALPHA = clamp(a, 0.0, 0.95);
}
