shader_type spatial;
// The sign over a quest giver: a plain, bold "!" (kind 0), "?" (kind 1) or diamond (kind 2), coin (kind 3), drawn from
// distance shapes (no font), filled rich gold from light at the top to deep amber at the foot,
// with a thin bright-amber rim and a soft glow round it. Faces the camera, keeps its scale.
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

uniform int kind = 0;
uniform int q_style = 0;  // which "?" (0 = the first, cut ring; 1..4 rounder ones)
uniform vec4 top_col : source_color = vec4(1.0, 0.93, 0.36, 1.0);
uniform vec4 foot_col : source_color = vec4(1.0, 0.56, 0.04, 1.0);
uniform vec4 rim_col : source_color = vec4(0.72, 0.3, 0.0, 1.0);
uniform vec4 glow_col : source_color = vec4(1.0, 0.68, 0.12, 1.0);
uniform float glow = 0.55;
uniform float fade = 1.0;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0, 0, 0), vec4(0, length(MODEL_MATRIX[1].xyz), 0, 0), vec4(0, 0, length(MODEL_MATRIX[2].xyz), 0), vec4(0, 0, 0, 1));
}

float capsule(vec2 p, vec2 a, vec2 b, float ra, float rb) {
	vec2 pa = p - a;
	vec2 ba = b - a;
	float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
	return length(pa - ba * h) - mix(ra, rb, h);
}

float smin(float a, float b, float k) {
	float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
	return mix(b, a, h) - k * h * (1.0 - h);
}

// A ring of radius r and half-thickness w round c, from angle a0 clockwise to a1, with round ends.
float arc(vec2 p, vec2 c, float r, float w, float a0, float a1) {
	vec2 q = p - c;
	float t = mod(a0 - atan(q.y, q.x), 6.2831853);
	if (t <= a0 - a1) {
		return abs(length(q) - r) - w;
	}
	vec2 e0 = c + r * vec2(cos(a0), sin(a0));
	vec2 e1 = c + r * vec2(cos(a1), sin(a1));
	return min(length(p - e0), length(p - e1)) - w;
}

vec2 on_ring(vec2 c, float r, float a) {
	return c + r * vec2(cos(a), sin(a));
}

float question(vec2 p, float dot_) {
	if (q_style == 1) {  // round ends, a short straight stem
		vec2 c = vec2(0.0, 0.42);
		vec2 e = on_ring(c, 0.36, -1.35);
		float hook = arc(p, c, 0.36, 0.17, 3.55, -1.35);
		return min(smin(hook, capsule(p, e, vec2(0.0, -0.32), 0.17, 0.16), 0.08), dot_);
	}
	if (q_style == 2) {  // a ball at the start of the hook, like a written one
		vec2 c = vec2(0.0, 0.42);
		vec2 s0 = on_ring(c, 0.36, 3.4);
		vec2 e = on_ring(c, 0.36, -1.3);
		float hook = min(arc(p, c, 0.36, 0.16, 3.4, -1.3), length(p - s0) - 0.22);
		return min(smin(hook, capsule(p, e, vec2(0.0, -0.32), 0.16, 0.15), 0.08), dot_);
	}
	if (q_style == 3) {  // wide and soft, the stem bending in under it
		vec2 c = vec2(0.0, 0.4);
		vec2 e = on_ring(c, 0.42, -1.0);
		float hook = arc(p, c, 0.42, 0.18, 3.45, -1.0);
		float bend = smin(capsule(p, e, vec2(0.02, -0.04), 0.18, 0.17), capsule(p, vec2(0.02, -0.04), vec2(0.0, -0.32), 0.17, 0.16), 0.06);
		return min(smin(hook, bend, 0.1), dot_);
	}
	if (q_style == 4) {  // three quarters of a circle running straight into the stem
		vec2 c = vec2(0.0, 0.44);
		float hook = arc(p, c, 0.34, 0.18, 3.3, -1.5708);
		return min(smin(hook, capsule(p, vec2(0.0, 0.1), vec2(0.0, -0.32), 0.18, 0.16), 0.08), dot_);
	}
	// 0: a ring without its lower-left quarter, then a short stem down
	vec2 c = vec2(0.0, 0.42);
	float ring = abs(length(p - c) - 0.36) - 0.18;
	float cut = max(p.x - c.x, p.y - c.y);
	float hook = max(ring, -cut);
	float stem = capsule(p, vec2(0.04, 0.1), vec2(0.0, -0.32), 0.18, 0.16);
	return min(min(hook, stem), dot_);
}

float shape(vec2 p) {
	if (kind == 3) {  // a coin: who trades
		return min(abs(length(p) - 0.62) - 0.13, (abs(p.x) + abs(p.y) - 0.3) * 0.7071);
	}
	if (kind == 2) {
		return (abs(p.x) + abs(p.y) - 0.62) * 0.7071;
	}
	float dot_ = length(p - vec2(0.0, -0.76)) - 0.23;
	if (kind == 0) {
		return min(capsule(p, vec2(0.0, 0.78), vec2(0.0, -0.3), 0.29, 0.16), dot_);
	}
	return question(p, dot_);
}

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * vec2(1.0, -1.0) * 1.6;
	float d = shape(p);
	float aa = fwidth(d) * 0.9;
	float inside = 1.0 - smoothstep(-aa, aa, d);
	float k = clamp((p.y + 1.0) / 2.0, 0.0, 1.0);
	vec3 fill = mix(foot_col.rgb, top_col.rgb, smoothstep(0.0, 1.0, k));
	float rim = smoothstep(-0.07, -0.03, d);
	vec3 col = mix(fill, rim_col.rgb, rim * 0.85);
	float halo = glow * exp(-max(d, 0.0) * 4.5) * (1.0 - inside);
	vec2 e = abs(UV * 2.0 - 1.0);
	halo *= 1.0 - smoothstep(0.6, 0.98, max(e.x, e.y));  // no square edge where the quad ends
	ALBEDO = mix(glow_col.rgb, col, inside);
	ALPHA = clamp(inside + halo * 0.6, 0.0, 1.0) * fade;
}
