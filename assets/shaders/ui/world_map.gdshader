shader_type canvas_item;
// The world as a hand-painted map on old paper: ground colours from the
// terrain's splat maps, hill shading and contour lines from the height field,
// painterly tree crowns, the ponds, built things, a faint survey grid, paper
// grain. Shared by the minimap (circle = true) and the full map (M).

uniform sampler2D height_tex : filter_linear, repeat_disable;
uniform sampler2D splat_a : filter_linear, repeat_disable;   // floor, dirt, moss, gravel
uniform sampler2D splat_b : filter_linear, repeat_disable;   // dry grass, mud
uniform sampler2D canopy_tex : filter_linear, repeat_disable; // r crowns, g built things
// The north-western corner of the world and how far it goes from there.
uniform vec2 world_from = vec2(-336.0, -576.0);
uniform vec2 world_span = vec2(672.0, 912.0);
// How far the blight has got (ForestTerrain.taint_texture()).
uniform sampler2D blight_tex : filter_linear, repeat_disable, hint_default_black;
// Ponds (WorldPlaces.PONDS): centre, half axes; their water levels.
uniform vec4 ponds[6];
uniform float pond_levels[6];
// The encampment's palisade ring, open at the gate.
uniform vec2 encamp_c = vec2(84.0, 44.0);
uniform float encamp_r = 19.0;
uniform vec2 encamp_gate = vec2(-1.0, 0.0);
// What the rect shows: centre (world x, z) and metres across its shorter side.
uniform vec2 view_center = vec2(0.0);
uniform float view_size = 240.0;
uniform vec2 rect_size = vec2(256.0);
uniform bool circle = false;
uniform float contour = 1.5;
uniform float grid = 20.0;
uniform float opacity = 1.0;

const vec3 PAPER = vec3(0.87, 0.81, 0.67);
const vec3 INK = vec3(0.26, 0.19, 0.12);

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
	for (int i = 0; i < 4; i++) {
		v += vnoise(p) * a;
		p *= 2.03;
		a *= 0.5;
	}
	return v;
}

vec2 to_tex(vec2 w) {
	return (w - world_from) / world_span;
}

float height_at(vec2 w) {
	return texture(height_tex, to_tex(w)).r;
}

// Thin anti-aliased line where v crosses whole numbers.
float iso_line(float v, float width) {
	float f = abs(fract(v - 0.5) - 0.5) / max(fwidth(v), 1e-4);
	return 1.0 - clamp(f / width, 0.0, 1.0);
}

void fragment() {
	float short_side = min(rect_size.x, rect_size.y);
	vec2 local = (UV - 0.5) * rect_size / short_side;
	vec2 w = view_center + local * view_size;
	vec2 tuv = to_tex(w);
	float m_per_px = view_size / short_side;
	float grain = fbm(w * 0.35) * 0.6 + vnoise(UV * rect_size * 0.5) * 0.4;

	vec3 col;
	bool inside = all(greaterThanEqual(tuv, vec2(0.0))) && all(lessThanEqual(tuv, vec2(1.0)));
	if (!inside) {
		col = PAPER * (0.9 + 0.08 * grain);
	} else {
		vec4 sa = texture(splat_a, tuv);
		vec4 sb = texture(splat_b, tuv);
		float h = height_at(w);
		float e = max(0.6, m_per_px);
		vec2 dh = vec2(height_at(w + vec2(e, 0.0)) - height_at(w - vec2(e, 0.0)),
			height_at(w + vec2(0.0, e)) - height_at(w - vec2(0.0, e))) / (2.0 * e);
		float slope = length(dh);
		// Ground: watercolour washes.
		col = vec3(0.64, 0.68, 0.47);                                  // grass
		col = mix(col, vec3(0.80, 0.72, 0.47), sb.r * 0.85);           // dry meadow grass
		col = mix(col, vec3(0.50, 0.54, 0.37), sa.r * 0.55);           // forest floor
		col = mix(col, vec3(0.52, 0.60, 0.38), sa.b * 0.5);            // moss
		col = mix(col, vec3(0.68, 0.65, 0.58), sa.a * 0.8);            // gravel, rock
		col = mix(col, vec3(0.50, 0.42, 0.31), sb.g * 0.7);            // mud
		col = mix(col, vec3(0.74, 0.59, 0.40), smoothstep(0.35, 0.8, sa.g)); // paths, yards
		// Cliffs: grey rock with hatching.
		float cliff = smoothstep(0.45, 1.1, slope);
		float hatch = step(0.55, fract((w.x + w.y) * 0.9 / max(1.0, m_per_px)));
		col = mix(col, vec3(0.55, 0.53, 0.5) * (0.85 + 0.15 * hatch), cliff * 0.85);
		// Hill shading, light from the north-west.
		col *= clamp(1.0 + (dh.x + dh.y) * 0.32, 0.72, 1.22);
		// Contour lines, every fifth stronger.
		float cl = iso_line(h / contour, 0.9) * 0.22 + iso_line(h / (contour * 5.0), 1.1) * 0.25;
		col = mix(col, INK, cl * (1.0 - cliff * 0.5));
		// The ponds: at most one is near.
		int near = 0;
		for (int i = 1; i < 6; i++) {
			if (length((w - ponds[i].xy) / ponds[i].zw) < length((w - ponds[near].xy) / ponds[near].zw)) {
				near = i;
			}
		}
		vec2 pd = (w - ponds[near].xy) / ponds[near].zw;
		float water_y = pond_levels[near];
		float in_pond = (length(pd) < 1.4 && h < water_y) ? 1.0 : 0.0;
		float depth = clamp((water_y - h) / 1.6, 0.0, 1.0);
		if (in_pond > 0.5) {
			vec3 wat = mix(vec3(0.47, 0.63, 0.62), vec3(0.28, 0.44, 0.5), depth);
			float ripple = iso_line(depth * 6.0 + vnoise(w * 0.4) * 0.6, 0.8) * 0.18;
			col = mix(wat, vec3(0.86, 0.9, 0.86), ripple);
		}
		float shore = 1.0 - smoothstep(0.0, 0.25 + m_per_px * 0.2, abs(h - water_y));
		col = mix(col, vec3(0.2, 0.3, 0.32), shore * step(length(pd), 1.4) * 0.7);
		// The blight: a dark wash over the land, veins of green in it.
		float ill = texture(blight_tex, tuv).r;
		col = mix(col, col * vec3(0.5, 0.58, 0.5), ill);
		col = mix(col, vec3(0.38, 0.66, 0.22), ill * (1.0 - smoothstep(0.0, 0.035, abs(fbm(w * 0.045 + 7.0) - 0.5))) * 0.45);
		// Tree crowns: painted blobs with a lit north-west rim and a dark outline.
		float c0 = texture(canopy_tex, tuv).r;
		float c1 = texture(canopy_tex, to_tex(w + vec2(1.1, 1.1))).r;
		float wob = (fbm(w * 0.6) - 0.5) * 0.35;
		float crown = smoothstep(0.42, 0.58, c0 + wob);
		float lit = clamp((c0 - c1) * 1.6, 0.0, 1.0);
		vec3 leaf = mix(vec3(0.27, 0.37, 0.24), vec3(0.34, 0.44, 0.27), fbm(w * 0.25));
		leaf = mix(leaf, vec3(0.5, 0.58, 0.34), lit * 0.8);
		leaf = mix(leaf, leaf * vec3(0.62, 0.6, 0.66), ill);
		float rim = crown * (1.0 - smoothstep(0.58, 0.78, c0 + wob));
		col = mix(col, leaf, crown * 0.92);
		col = mix(col, vec3(0.16, 0.22, 0.14), rim * 0.55);
		// Built things: ink-outlined roofs.
		float b = texture(canopy_tex, tuv).g;
		float roof = smoothstep(0.45, 0.6, b);
		col = mix(col, vec3(0.5, 0.32, 0.22), roof * 0.9);
		col = mix(col, INK, roof * (1.0 - smoothstep(0.6, 0.8, b)) * 0.8);
		// The palisade: a ring of stakes with the gate open, two gate posts.
		vec2 to_c = w - encamp_c;
		float rd = abs(length(to_c) - encamp_r);
		float gate_arc = acos(clamp(dot(normalize(to_c + vec2(1e-4)), encamp_gate), -1.0, 1.0)) * encamp_r;
		float wall = (1.0 - smoothstep(0.55, 0.55 + 1.2 * m_per_px, rd)) * step(2.7, gate_arc);
		float stakes = 0.8 + 0.2 * step(0.5, fract(atan(to_c.y, to_c.x) * encamp_r / 0.8));
		col = mix(col, vec3(0.38, 0.27, 0.18) * stakes, wall);
		col = mix(col, INK, wall * (1.0 - smoothstep(0.0, 0.5 + m_per_px, abs(rd - 0.55))) * 0.6);
		for (float s = -1.0; s <= 1.0; s += 2.0) {
			vec2 post = encamp_c + encamp_gate * encamp_r + vec2(-encamp_gate.y, encamp_gate.x) * 2.3 * s;
			float pd2 = length(w - post);
			col = mix(col, INK, 1.0 - smoothstep(0.7, 0.7 + 1.2 * m_per_px, pd2));
		}
		// A faint survey grid.
		float gl = max(iso_line(w.x / grid, 0.6), iso_line(w.y / grid, 0.6));
		col = mix(col, INK, gl * 0.08);
		// Map edge.
		float edge = min(min(tuv.x, 1.0 - tuv.x) * world_span.x, min(tuv.y, 1.0 - tuv.y) * world_span.y);
		col = mix(col, INK, (1.0 - smoothstep(0.0, 2.0 * m_per_px, edge)) * 0.6);
	}
	// Paper: grain, a sepia cast, darker towards the edges.
	float lum = dot(col, vec3(0.3, 0.55, 0.15));
	col = mix(col, PAPER * lum * 1.25, 0.18);
	col *= 0.9 + 0.12 * grain;
	float alpha = opacity;
	if (circle) {
		float d = length(UV - 0.5) * 2.0;
		alpha *= 1.0 - smoothstep(0.985, 1.0, d);
		col *= 1.0 - smoothstep(0.7, 1.0, d) * 0.28;
	} else {
		vec2 q = abs(UV - 0.5) * 2.0;
		col *= 1.0 - smoothstep(0.75, 1.0, max(q.x, q.y)) * 0.22;
	}
	COLOR = vec4(col, alpha);
}
