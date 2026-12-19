// Shared wind for foliage and trunks. Offset in model space: a slow sway that
// grows with height (trunk and crown move together) plus, for leaves, a fast
// small flutter. `inst` = instance origin, so neighbours are out of phase.
// How hard a storm blows (0 calm .. 1 gale), set by the weather (WorldEvents).
global uniform float wind_storm;

vec3 wind_offset(vec3 v, vec3 inst, float time, float calm_strength, vec2 dir, bool leaves, mat4 model) {
	float strength = calm_strength * (1.0 + wind_storm * 2.2);
	time *= 1.0 + wind_storm * 0.6;
	float h = max(v.y, 0.0);
	float phase = dot(inst.xz, vec2(0.13, 0.17));
	float gust = 0.6 + 0.4 * sin(time * 0.35 + inst.x * 0.02 + inst.z * 0.015);
	float sway = sin(time * 1.1 + phase) * 0.6 + sin(time * 2.3 + phase * 1.7) * 0.25;
	float amount = pow(clamp(h / 12.0, 0.0, 1.0), 1.5) * 0.16 * gust * strength;
	// Wind blows in world space: bring the direction into model space
	// (instances are rotated + uniformly scaled, so the transpose will do).
	vec3 wd = normalize(transpose(mat3(model)) * vec3(dir.x, 0.0, dir.y));
	vec3 off = wd * sway * amount;
	if (leaves) {
		float small = clamp(h / 0.5, 0.0, 1.0);
		float f = sin(time * 6.0 + dot(v, vec3(2.3, 1.7, 3.1)) + phase * 3.0);
		off += vec3(f, f * 0.5, -f) * 0.01 * strength * gust;
		// Grass and ferns: their own sway (height tiny for the trunk term).
		off += wd * sin(time * 1.9 + phase * 2.0 + v.x) * 0.03 * small * strength * gust * (1.0 - clamp(h / 3.0, 0.0, 1.0));
	}
	return off;
}
