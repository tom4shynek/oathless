shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Living fire on a quad that faces the camera (Fireball3D). Flying: a burning head with a licking tail, stretched
// along `way`. Bursting (`burst` 0..1): a ball of fire that swells, tears into shreds and goes out.
uniform vec3 hot : source_color = vec3(1.0, 0.86, 0.5);
uniform vec3 body : source_color = vec3(1.0, 0.36, 0.05);
uniform vec3 rim : source_color = vec3(0.5, 0.05, 0.01);
uniform vec3 way = vec3(0.0, 0.0, 1.0);
uniform vec2 size = vec2(0.36, 1.9);  // metres: half the width, the length
uniform float burst = -1.0;
uniform float seed = 0.0;
uniform float brightness = 1.5;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fire(vec2 p) {
	return noise(p) * 0.55 + noise(p * 2.1 + 7.3) * 0.3 + noise(p * 4.3 + 3.1) * 0.15;
}

void vertex() {
	vec3 at = MODEL_MATRIX[3].xyz;
	vec2 q = UV * 2.0 - 1.0;
	if (burst < 0.0) {
		vec3 eye = normalize(CAMERA_POSITION_WORLD - at);
		vec3 side = normalize(cross(way, eye) + vec3(0.0001));
		// The head sits on the missile, the rest trails behind.
		at += side * q.x * size.x + way * (size.x - UV.y * size.y);
	} else {
		at += (INV_VIEW_MATRIX[0].xyz * q.x - INV_VIEW_MATRIX[1].xyz * q.y) * size.x;
	}
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	float heat;
	float inner;  // streaks inside, so it never looks flat
	if (burst < 0.0) {
		float t = TIME + seed;
		float along = UV.y * size.y / size.x;  // 1 = the middle of the head, then back along the tail
		float tail = clamp((along - 1.0) / (size.y / size.x - 1.0), 0.0, 1.0);
		float x = UV.x * 2.0 - 1.0;
		x += (noise(vec2(along * 1.3 - t * 9.0, seed)) - 0.5) * 0.7 * tail;
		float n = fire(vec2(x * 2.4 + seed, along * 1.1 - t * 8.0));
		float d = length(vec2(x / mix(0.62, 0.3, tail), min(along - 1.0, 0.0) / 0.62));
		inner = noise(vec2(x * 5.0 + seed, along * 1.6 - t * 11.0));
		heat = (1.2 - d) * (1.0 - tail * 0.75) - (n - 0.25) * mix(1.15, 2.1, tail) - tail * tail * 0.45;
	} else {
		vec2 q = UV * 2.0 - 1.0;
		float n = fire(q * (3.4 - burst * 1.2) + seed + vec2(0.0, burst * 1.5));
		inner = noise(q * 6.0 + seed * 2.0 - vec2(0.0, burst * -3.0));
		heat = (1.05 - length(q) * 1.15) * (1.25 - burst * 0.5) - (n - 0.2) * (1.2 + burst * 1.3) - burst * burst * 0.8;
	}
	float a = smoothstep(0.0, burst < 0.0 ? 0.2 : 0.38, heat);
	heat *= 0.55 + 0.9 * inner;
	vec3 c = mix(rim, body, smoothstep(0.02, 0.2, heat));
	c = mix(c, hot, smoothstep(0.2, 0.65, heat));
	// Premultiplied: hot parts add light, the rim covers a little.
	ALBEDO = c * a * brightness * (0.75 + 0.5 * inner);
	ALPHA = a * 0.8;
}
