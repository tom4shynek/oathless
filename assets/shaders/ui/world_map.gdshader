shader_type canvas_item;
// The world as a hand-drawn map: ground colours from the terrain's splat maps,
// hill shading, contour lines or hachures from the height field, the woods
// (painted crowns, stamped tree signs, one soft mass or stipple), the ponds,
// built things, a faint survey grid, paper grain. Shared by the minimap
// (circle = true) and the full map (M). Its look comes from MapLook through the
// uniforms after the world's own.

uniform sampler2D height_tex : filter_linear, repeat_disable;
uniform sampler2D splat_a : filter_linear, repeat_disable;   // floor, dirt, moss, gravel
uniform sampler2D splat_b : filter_linear, repeat_disable;   // dry grass, mud
uniform sampler2D canopy_tex : filter_linear, repeat_disable; // r crowns, g built things
// The north-western corner of the world and how far it goes from there.
uniform vec2 world_from = vec2(-336.0, -576.0);
uniform vec2 world_span = vec2(672.0, 912.0);
// The Gloamfields lie as wide again to the east, painted from their own textures (GloamTerrain).
uniform bool has_east = false;
uniform sampler2D height_east : filter_linear, repeat_disable;
uniform sampler2D splat_a_east : filter_linear, repeat_disable;   // litter, track, moss, yard
uniform sampler2D splat_b_east : filter_linear, repeat_disable;   // ploughed, mud, graves, bog
uniform sampler2D canopy_east : filter_linear, repeat_disable;
// How far the blight has got (ForestTerrain.taint_texture()).
uniform sampler2D blight_tex : filter_linear, repeat_disable, hint_default_black;
// Ponds (WorldPlaces.PONDS): centre, half axes; their water levels.
uniform vec4 ponds[26];
uniform float pond_levels[26];
uniform int pond_count = 1;
// The encampment's palisade ring, open at the gate.
uniform vec2 encamp_c = vec2(100.7, 41.0);
uniform float encamp_r = 40.0;
uniform vec2 encamp_gate = vec2(-1.0, 0.0);
// What the rect shows: centre (world x, z) and metres across its shorter side.
uniform vec2 view_center = vec2(0.0);
uniform float view_size = 240.0;
uniform vec2 rect_size = vec2(256.0);
uniform bool circle = false;
uniform float contour = 1.5;
uniform float grid = 20.0;
uniform float opacity = 1.0;

// The look (MapLook): paper and ink, the ground's colours, and how much of each touch.
uniform vec3 paper : source_color = vec3(0.87, 0.81, 0.67);
uniform vec3 ink : source_color = vec3(0.26, 0.19, 0.12);
uniform vec3 c_grass : source_color = vec3(0.64, 0.68, 0.47);
uniform vec3 c_meadow : source_color = vec3(0.80, 0.72, 0.47);
uniform vec3 c_floor : source_color = vec3(0.50, 0.54, 0.37);
uniform vec3 c_moss : source_color = vec3(0.52, 0.60, 0.38);
uniform vec3 c_rock : source_color = vec3(0.68, 0.65, 0.58);
uniform vec3 c_mud : source_color = vec3(0.50, 0.42, 0.31);
uniform vec3 c_path : source_color = vec3(0.74, 0.59, 0.40);
uniform vec3 c_water : source_color = vec3(0.47, 0.63, 0.62);
uniform vec3 c_deep : source_color = vec3(0.28, 0.44, 0.50);
uniform vec3 c_leaf : source_color = vec3(0.27, 0.37, 0.24);
uniform vec3 c_leaf2 : source_color = vec3(0.34, 0.44, 0.27);
uniform vec3 c_leaf_lit : source_color = vec3(0.50, 0.58, 0.34);
uniform vec3 c_roof : source_color = vec3(0.50, 0.32, 0.22);
// 0 painted crowns, 1 stamped tree signs, 2 woods as one soft mass, 3 stippled.
uniform int tree_mode = 0;
uniform float tree_amt = 0.92;
uniform float shade = 0.32;
uniform float contour_amt = 1.0;
uniform float grid_amt = 0.08;
uniform float cliff_amt = 0.85;
uniform float hatch_hills = 0.0;
uniform float sepia = 0.18;
uniform float saturation = 1.0;
uniform float grain_amt = 0.12;
uniform float vignette = 0.22;
uniform float veins = 0.45;
// Stamped tree signs: about how many pixels apart, and how many of the cells get one.
uniform float sign_px = 16.0;
uniform float sign_density = 1.0;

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

bool is_east(vec2 w) {
	return has_east && w.x > world_from.x + world_span.x;
}

vec2 to_east(vec2 w) {
	return to_tex(w) - vec2(1.0, 0.0);
}

float height_at(vec2 w) {
	return is_east(w) ? textureLod(height_east, to_east(w), 0.0).r : textureLod(height_tex, to_tex(w), 0.0).r;
}

vec4 canopy_at(vec2 w) {
	return is_east(w) ? textureLod(canopy_east, to_east(w), 0.0) : textureLod(canopy_tex, to_tex(w), 0.0);
}

// Thin anti-aliased line where v crosses whole numbers.
float iso_line(float v, float width) {
	float f = abs(fract(v - 0.5) - 0.5) / max(fwidth(v), 1e-4);
	return 1.0 - clamp(f / width, 0.0, 1.0);
}

// Distance to an upright triangle: apex at the origin, half width q.x, height q.y (y down).
float sd_tri(vec2 p, vec2 q) {
	p.x = abs(p.x);
	vec2 a = p - q * clamp(dot(p, q) / dot(q, q), 0.0, 1.0);
	vec2 b = p - q * vec2(clamp(p.x / q.x, 0.0, 1.0), 1.0);
	float s = -sign(q.y);
	vec2 d = min(vec2(dot(a, a), s * (p.x * q.y - p.y * q.x)), vec2(dot(b, b), s * (p.y - q.y)));
	return -sqrt(d.x) * sign(d.y);
}

// How wooded the land is round w, softened over r metres (woods as masses).
float woods(vec2 w, float r) {
	float v = canopy_at(w).r * 0.28;
	for (int i = 0; i < 6; i++) {
		float a = float(i) * 1.0472;
		v += canopy_at(w + vec2(cos(a), sin(a)) * r).r * 0.12;
	}
	return v;
}

// A stamped tree sign in its cell: x = how much is the sign, y = its ink outline, z = its shadow side.
vec3 tree_sign(vec2 w, float m_per_px) {
	float cs = exp2(round(log2(max(m_per_px * sign_px, 2.5))));
	vec3 best = vec3(0.0);
	for (int j = 0; j < 2; j++) {
		// two staggered layers, so the signs overlap like a hand-stamped wood
		vec2 off = j == 0 ? vec2(0.0) : vec2(0.5, 0.5);
		vec2 g = w / cs + off;
		vec2 id = floor(g);
		vec2 f = fract(g) - 0.5;
		vec2 centre = (id + 0.5 - off) * cs;
		float dens = canopy_at(centre).r * 0.5 + woods(centre, cs * 0.35) * 0.5;
		float pick = hash(id + float(j) * 17.0);
		if (dens < 0.4 || pick > (dens - 0.25) * 1.6 * sign_density) {
			continue;
		}
		vec2 jit = (vec2(hash(id + 3.1), hash(id + 7.7)) - 0.5) * 0.24;
		vec2 q = f - jit;
		float d;
		if (hash(id + 11.3) < 0.45) {
			d = sd_tri(q - vec2(0.0, -0.42), vec2(0.27, 0.66));                   // a fir
		} else {
			d = length(q - vec2(0.0, -0.1)) - 0.27;                                // a round crown
			d = min(d, max(abs(q.x) - 0.045, abs(q.y - 0.27) - 0.12));             // its trunk
		}
		float aa = m_per_px / cs;
		float fill = 1.0 - smoothstep(-aa, aa, d);
		float line = 1.0 - smoothstep(aa * 0.6, aa * 1.9, abs(d));
		float dark = fill * smoothstep(-0.05, 0.2, q.x + q.y * 0.3);
		if (fill + line > best.x + best.y) {
			best = vec3(fill, line, dark);
		}
	}
	return best;
}

// The encampment's palisade from its middle in the direction a (ForestTerrain.encamp_r).
float encamp_wall(float a) {
	return encamp_r * (0.86 + 0.07 * sin(2.0 * a + 1.3) + 0.05 * sin(3.0 * a + 0.4) + 0.04 * sin(5.0 * a + 2.1) + 0.025 * sin(7.0 * a + 0.7));
}

void fragment() {
	float short_side = min(rect_size.x, rect_size.y);
	vec2 local = (UV - 0.5) * rect_size / short_side;
	vec2 w = view_center + local * view_size;
	vec2 tuv = to_tex(w);
	float m_per_px = view_size / short_side;
	float grain = fbm(w * 0.35) * 0.6 + vnoise(UV * rect_size * 0.5) * 0.4;

	vec3 col;
	float across = has_east ? 2.0 : 1.0;
	bool inside = all(greaterThanEqual(tuv, vec2(0.0))) && all(lessThanEqual(tuv, vec2(across, 1.0)));
	if (!inside) {
		col = paper * (0.9 + 0.08 * grain);
	} else {
		vec4 sa = textureLod(splat_a, tuv, 0.0);
		vec4 sb = textureLod(splat_b, tuv, 0.0);
		if (is_east(w)) {
			// its soils in the forest's colours: fields and yards as trodden ground, bog and graves as mud
			vec4 ea = textureLod(splat_a_east, to_east(w), 0.0);
			vec4 eb = textureLod(splat_b_east, to_east(w), 0.0);
			sa = vec4(ea.r, max(ea.g, ea.a), ea.b, 0.0);
			sb = vec4(eb.r * 0.8, max(eb.g, max(eb.a, eb.b * 0.6)), 0.0, 0.0);
		}
		float h = height_at(w);
		float e = max(0.6, m_per_px);
		vec2 dh = vec2(height_at(w + vec2(e, 0.0)) - height_at(w - vec2(e, 0.0)),
			height_at(w + vec2(0.0, e)) - height_at(w - vec2(0.0, e))) / (2.0 * e);
		float slope = length(dh);
		// Ground: washes.
		col = c_grass;
		col = mix(col, c_meadow, sb.r * 0.85);                     // dry meadow grass
		col = mix(col, c_floor, sa.r * 0.55);                      // forest floor
		col = mix(col, c_moss, sa.b * 0.5);                        // moss
		col = mix(col, c_rock, sa.a * 0.8);                        // gravel, rock
		col = mix(col, c_mud, sb.g * 0.7);                         // mud
		col = mix(col, c_path, smoothstep(0.35, 0.8, sa.g));       // paths, yards
		// Cliffs: rock with hatching.
		float cliff = smoothstep(0.45, 1.1, slope);
		float hatch = step(0.55, fract((w.x + w.y) * 0.9 / max(1.0, m_per_px)));
		col = mix(col, c_rock * 0.82 * (0.85 + 0.15 * hatch), cliff * cliff_amt);
		// Hill shading, light from the north-west.
		col *= clamp(1.0 + (dh.x + dh.y) * shade, 0.72, 1.22);
		// Hachures: short ink strokes down the slopes, denser where it is steep.
		if (hatch_hills > 0.0) {
			vec2 down = normalize(dh + vec2(1e-5));
			float across = dot(w, vec2(-down.y, down.x)) / max(1.4, m_per_px * 3.2);
			float along = dot(w, down) / max(4.0, m_per_px * 9.0);
			float stroke = (1.0 - smoothstep(0.12, 0.3, abs(fract(across) - 0.5)))
				* step(0.35, fract(along + hash(vec2(floor(across), 3.0))));
			col = mix(col, ink, stroke * smoothstep(0.12, 0.45, slope) * 0.55 * hatch_hills);
		}
		// Contour lines, every fifth stronger.
		float cl = iso_line(h / contour, 0.9) * 0.22 + iso_line(h / (contour * 5.0), 1.1) * 0.25;
		col = mix(col, ink, clamp(cl * (1.0 - cliff * 0.5) * contour_amt, 0.0, 1.0));
		// The ponds: at most one is near.
		int near = 0;
		for (int i = 1; i < 26; i++) {
			if (i < pond_count && length((w - ponds[i].xy) / ponds[i].zw) < length((w - ponds[near].xy) / ponds[near].zw)) {
				near = i;
			}
		}
		vec2 pd = (w - ponds[near].xy) / ponds[near].zw;
		float water_y = pond_levels[near];
		float in_pond = (length(pd) < 1.4 && h < water_y) ? 1.0 : 0.0;
		float depth = clamp((water_y - h) / 1.6, 0.0, 1.0);
		if (in_pond > 0.5) {
			vec3 wat = mix(c_water, c_deep, depth);
			float ripple = iso_line(depth * 6.0 + vnoise(w * 0.4) * 0.6, 0.8) * 0.18;
			col = mix(wat, mix(wat, vec3(1.0), 0.6), ripple);
		}
		float shore = 1.0 - smoothstep(0.0, 0.25 + m_per_px * 0.2, abs(h - water_y));
		col = mix(col, mix(c_deep, ink, 0.5), shore * step(length(pd), 1.4) * 0.7);
		// The blight: a dark wash over the land, veins of green in it.
		// (beyond the forest's edge it gives way to the mist)
		float past = has_east ? smoothstep(-46.0, 6.0, w.x - world_from.x - world_span.x + (fbm(w * 0.05) - 0.5) * 60.0) : 0.0;
		float ill = textureLod(blight_tex, min(tuv, vec2(0.999)), 0.0).r * (1.0 - past);
		col = mix(col, col * vec3(0.5, 0.58, 0.5), ill);
		col = mix(col, vec3(0.38, 0.66, 0.22), ill * (1.0 - smoothstep(0.0, 0.035, abs(fbm(w * 0.045 + 7.0) - 0.5))) * veins);
		// Trees.
		float c0 = canopy_at(w).r;
		vec3 leaf = mix(c_leaf, c_leaf2, fbm(w * 0.25));
		leaf = mix(leaf, leaf * vec3(0.62, 0.6, 0.66), ill);
		if (tree_mode == 0) {
			// painted blobs with a lit north-west rim and a dark outline
			float c1 = canopy_at(w + vec2(1.1, 1.1)).r;
			float wob = (fbm(w * 0.6) - 0.5) * 0.35;
			float crown = smoothstep(0.42, 0.58, c0 + wob);
			float lit = clamp((c0 - c1) * 1.6, 0.0, 1.0);
			vec3 l = mix(leaf, c_leaf_lit, lit * 0.8);
			float rim = crown * (1.0 - smoothstep(0.58, 0.78, c0 + wob));
			col = mix(col, l, crown * tree_amt);
			col = mix(col, leaf * 0.6, rim * 0.55 * tree_amt);
		} else {
			float r = max(5.0, m_per_px * 6.0);
			float mass = woods(w, r) * 0.6 + woods(w, r * 2.0) * 0.4;
			float wob = (fbm(w * 0.05) - 0.5) * 0.16;
			float wood = smoothstep(0.24, 0.36, mass + wob);
			if (tree_mode == 1) {
				// a pale wash under the wood, stamped tree signs on it
				col = mix(col, mix(col, c_leaf_lit, 0.55), wood * 0.6);
				vec3 sg = tree_sign(w, m_per_px);
				vec3 l = mix(c_leaf2, leaf * 0.72, sg.z);
				col = mix(col, l, sg.x * tree_amt);
				col = mix(col, ink, sg.y * 0.7 * tree_amt);
			} else if (tree_mode == 2) {
				// one soft mass, darker inside, a soft dark edge
				float deep = smoothstep(0.42, 0.75, mass);
				vec3 l = mix(c_leaf_lit, leaf, deep);
				l *= 0.94 + 0.12 * fbm(w * 0.12);
				col = mix(col, l, wood * tree_amt);
				float edge = wood * (1.0 - smoothstep(0.36, 0.44, mass + wob));
				col = mix(col, leaf * 0.7, edge * 0.5 * tree_amt);
			} else {
				// stippled: dots, denser in the deep wood
				vec2 cell = floor(UV * rect_size / 3.0);
				float dot_ = step(hash(cell), mass * 0.7) * step(0.5, fract(hash(cell + 9.1) * 3.0));
				col = mix(col, mix(col, c_leaf_lit, 0.5), wood * 0.5);
				col = mix(col, leaf, dot_ * wood * tree_amt);
			}
		}
		// Built things: ink-outlined roofs.
		float b = canopy_at(w).g;
		float roof = smoothstep(0.45, 0.6, b);
		col = mix(col, c_roof, roof * 0.9);
		col = mix(col, ink, roof * (1.0 - smoothstep(0.6, 0.8, b)) * 0.8);
		// The palisade: a ring of stakes with the gate open, two gate posts.
		vec2 to_c = w - encamp_c;
		float wr = encamp_wall(atan(to_c.y, to_c.x));
		float rd = abs(length(to_c) - wr);
		float gate_arc = acos(clamp(dot(normalize(to_c + vec2(1e-4)), encamp_gate), -1.0, 1.0)) * wr;
		float wall = (1.0 - smoothstep(0.55, 0.55 + 1.2 * m_per_px, rd)) * step(2.7, gate_arc);
		float stakes = 0.8 + 0.2 * step(0.5, fract(atan(to_c.y, to_c.x) * encamp_r / 0.8));
		col = mix(col, mix(c_roof, ink, 0.3) * stakes, wall);
		col = mix(col, ink, wall * (1.0 - smoothstep(0.0, 0.5 + m_per_px, abs(rd - 0.55))) * 0.6);
		for (float s = -1.0; s <= 1.0; s += 2.0) {
			vec2 post = encamp_c + encamp_gate * encamp_wall(atan(encamp_gate.y, encamp_gate.x)) + vec2(-encamp_gate.y, encamp_gate.x) * 2.3 * s;
			float pd2 = length(w - post);
			col = mix(col, ink, 1.0 - smoothstep(0.7, 0.7 + 1.2 * m_per_px, pd2));
		}
		// A faint survey grid.
		float gl = max(iso_line(w.x / grid, 0.6), iso_line(w.y / grid, 0.6));
		col = mix(col, ink, gl * grid_amt);
		// Map edge.
		float edge = min(min(tuv.x, across - tuv.x) * world_span.x, min(tuv.y, 1.0 - tuv.y) * world_span.y);
		col = mix(col, ink, (1.0 - smoothstep(0.0, 2.0 * m_per_px, edge)) * 0.6);
	}
	// Paper: saturation, a sepia cast, grain, darker towards the edges.
	float lum = dot(col, vec3(0.3, 0.55, 0.15));
	col = mix(vec3(lum), col, saturation);
	col = mix(col, paper * lum * 1.25, sepia);
	col *= 1.0 - grain_amt * 0.83 + grain_amt * grain;
	float alpha = opacity;
	if (circle) {
		float d = length(UV - 0.5) * 2.0;
		alpha *= 1.0 - smoothstep(0.985, 1.0, d);
		col *= 1.0 - smoothstep(0.7, 1.0, d) * vignette * 1.27;
	} else {
		vec2 q = abs(UV - 0.5) * 2.0;
		col *= 1.0 - smoothstep(0.75, 1.0, max(q.x, q.y)) * vignette;
	}
	COLOR = vec4(col, alpha);
}
