extends RefCounted
## Tiny software brush used only by the placeholder-art generator.
## Paints soft, self-shaded blobs, tapered strokes and bark so generated
## sprites read as hand-painted illustration rather than pixel art.
## Light comes from the top-left, matching the in-game lighting.

const LIGHT: Vector3 = Vector3(-0.55, -0.75, 0.65)
const WARM_LIGHT: Color = Color(1.0, 0.95, 0.76)

var image: Image
var width: int
var height: int
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _edge_noise: FastNoiseLite = FastNoiseLite.new()
var _grain: FastNoiseLite = FastNoiseLite.new()
var _light: Vector3 = LIGHT.normalized()


func _init(w: int, h: int, seed_value: int) -> void:
	width = w
	height = h
	image = Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	image.fill(Color(0, 0, 0, 0))
	rng.seed = seed_value
	_edge_noise.seed = seed_value
	_edge_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_edge_noise.frequency = 0.9
	_grain.seed = seed_value + 7
	_grain.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_grain.frequency = 0.08


## Alpha-composites one colour over the pixel at (x, y).
func put(x: int, y: int, c: Color) -> void:
	if x < 0 or y < 0 or x >= width or y >= height or c.a <= 0.003:
		return
	var d: Color = image.get_pixel(x, y)
	var keep: float = d.a * (1.0 - c.a)
	var out_a: float = c.a + keep
	image.set_pixel(x, y, Color(
		(c.r * c.a + d.r * keep) / out_a,
		(c.g * c.a + d.g * keep) / out_a,
		(c.b * c.a + d.b * keep) / out_a,
		out_a))


## A soft, wobbly ellipse shaded like a lit sphere.
## shade: 0 = flat colour, 1 = full light/shadow range.
func blob(center: Vector2, radius: Vector2, base: Color, shade: float = 0.5,
		wobble: float = 0.12, softness: float = 0.18, grain: float = 0.05,
		angle: float = 0.0, opacity: float = 1.0) -> void:
	var reach: float = maxf(radius.x, radius.y) * (1.0 + wobble) + 1.0
	var x0: int = maxi(0, int(floor(center.x - reach)))
	var x1: int = mini(width - 1, int(ceil(center.x + reach)))
	var y0: int = maxi(0, int(floor(center.y - reach)))
	var y1: int = mini(height - 1, int(ceil(center.y + reach)))
	var seed_offset: float = rng.randf_range(0.0, 1000.0)
	var shadow_col: Color = Color(base.r * 0.42, base.g * 0.47, minf(1.0, base.b * 0.62 + 0.05), 1.0)
	var light_col: Color = base.lerp(WARM_LIGHT, 0.4)
	var ca: float = cos(-angle)
	var sa: float = sin(-angle)
	var rmax: float = maxf(radius.x, radius.y)
	for y: int in range(y0, y1 + 1):
		for x: int in range(x0, x1 + 1):
			var p: Vector2 = Vector2(x + 0.5, y + 0.5) - center
			var q: Vector2 = Vector2(p.x * ca - p.y * sa, p.x * sa + p.y * ca) / radius
			var dist: float = q.length()
			if dist > 1.0 + wobble:
				continue
			var ang: float = atan2(q.y, q.x)
			var w: float = 1.0 + wobble * _edge_noise.get_noise_2d(cos(ang) * 1.6 + seed_offset, sin(ang) * 1.6)
			var e: float = dist / w
			if e >= 1.0:
				continue
			var alpha: float = (1.0 - smoothstep(1.0 - softness, 1.0, e)) * opacity
			var ns: Vector2 = p / (rmax * w)
			var nz: float = sqrt(maxf(0.0, 1.0 - ns.length_squared()))
			var lit: float = clampf(Vector3(ns.x, ns.y, nz).normalized().dot(_light), 0.0, 1.0)
			var col: Color = shadow_col.lerp(base, smoothstep(0.05, 0.6, lit))
			col = col.lerp(light_col, smoothstep(0.72, 1.0, lit) * 0.75)
			col = base.lerp(col, shade)
			var g: float = _grain.get_noise_2d(x * 1.0, y * 2.2) * grain
			put(x, y, Color(col.r + g, col.g + g, col.b + g * 0.6, alpha))


## Tapered, curved stroke (grass blades, reeds, stems).
func stroke(start: Vector2, control: Vector2, end: Vector2, width_start: float,
		col_start: Color, col_end: Color, steps: int = 22) -> void:
	for i: int in steps + 1:
		var t: float = float(i) / float(steps)
		var a: Vector2 = start.lerp(control, t)
		var b: Vector2 = control.lerp(end, t)
		var pos: Vector2 = a.lerp(b, t)
		var w: float = lerpf(width_start, 0.6, t)
		blob(pos, Vector2(w, w), col_start.lerp(col_end, t), 0.15, 0.0, 0.5, 0.0)


## Tapered trunk with vertical bark streaks, lit from the left.
func trunk(cx: float, base_y: float, top_y: float, w_bottom: float, w_top: float,
		bark: Color, birch: bool = false) -> void:
	var dark: Color = Color(bark.r * 0.4, bark.g * 0.38, bark.b * 0.42)
	var light: Color = bark.lerp(WARM_LIGHT, 0.3)
	for y: int in range(int(top_y), int(base_y) + 1):
		var t: float = (float(y) - top_y) / maxf(1.0, base_y - top_y)
		var half: float = lerpf(w_top, w_bottom, t * t) * 0.5
		if t > 0.86:
			half += pow((t - 0.86) / 0.14, 2.0) * w_bottom * 0.45
		var sway: float = sin(t * 3.2) * 3.0
		for x: int in range(int(cx - half - 2.0), int(cx + half + 3.0)):
			var u: float = (float(x) - cx - sway) / half
			if absf(u) > 1.05:
				continue
			var lit: float = clampf(0.75 - u * 0.6, 0.0, 1.0)
			var col: Color = dark.lerp(bark, smoothstep(0.0, 0.6, lit)).lerp(light, smoothstep(0.75, 1.1, lit) * 0.6)
			var streak: float = _grain.get_noise_2d(x * 4.0, y * 0.35)
			if birch:
				var band: float = _grain.get_noise_2d(x * 0.8, y * 3.5)
				if band > 0.45:
					col = col.lerp(Color(0.12, 0.11, 0.1), 0.8)
			col = Color(col.r + streak * 0.09, col.g + streak * 0.08, col.b + streak * 0.06)
			var alpha: float = 1.0 - smoothstep(0.85, 1.05, absf(u))
			put(x, y, Color(col.r, col.g, col.b, alpha))


## Darkens pixels near the silhouette edge – a soft illustrated contour.
func edge_darken(amount: float = 0.3, reach: int = 2) -> void:
	var src: Image = image.duplicate() as Image
	for y: int in height:
		for x: int in width:
			var c: Color = src.get_pixel(x, y)
			if c.a < 0.4:
				continue
			var near_edge: bool = false
			for o: Vector2i in [Vector2i(reach, 0), Vector2i(-reach, 0), Vector2i(0, reach), Vector2i(0, -reach)]:
				var nx: int = x + o.x
				var ny: int = y + o.y
				if nx < 0 or ny < 0 or nx >= width or ny >= height or src.get_pixel(nx, ny).a < 0.25:
					near_edge = true
					break
			if near_edge:
				image.set_pixel(x, y, Color(c.r * (1.0 - amount), c.g * (1.0 - amount), c.b * (1.0 - amount) + 0.01, c.a))


## Clears a wedge (e.g. the notch of a lily pad).
func erase_wedge(center: Vector2, from_angle: float, to_angle: float) -> void:
	for y: int in height:
		for x: int in width:
			var ang: float = (Vector2(x + 0.5, y + 0.5) - center).angle()
			if ang >= from_angle and ang <= to_angle:
				image.set_pixel(x, y, Color(0, 0, 0, 0))


func random_in_ellipse(center: Vector2, radius: Vector2) -> Vector2:
	var a: float = rng.randf() * TAU
	var r: float = sqrt(rng.randf())
	return center + Vector2(cos(a) * radius.x, sin(a) * radius.y) * r


func save(path: String) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("Could not save %s (%s)" % [path, error_string(err)])
	else:
		print("  wrote ", path)
