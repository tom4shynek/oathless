class_name ForestTerrain
extends RefCounted
## Height field of the 3D forest: rolling ground, a granite plateau with cliffs
## (north-east), a hill (south-west), a pond hollow and a clearing in the middle;
## round them open meadows and small glades, and a levelled spot in the east for
## the goblin encampment, reached by a side path.
## Also owns the splat maps that tell the terrain shader where forest floor,
## dirt, moss, gravel, dry grass and mud lie (painted by the scatter pass).

const SIZE: float = 240.0
const HALF: float = 120.0
const STEP: float = 0.5
const RES: int = 481  # vertices per side (SIZE / STEP + 1)
const SPLAT_RES: int = 480  # 0.5 m per splat pixel

const PLATEAU_C: Vector2 = Vector2(34.0, -36.0)
const PLATEAU_R: float = 34.0
const HILL_C: Vector2 = Vector2(-46.0, 42.0)
const HILL_R: float = 42.0
const POND_C: Vector2 = Vector2(-20.0, 14.0)
const POND_R: Vector2 = Vector2(12.0, 8.5)
const CLEARING_C: Vector2 = Vector2(4.0, 10.0)
const CLEARING_R: float = 13.0
## The goblin encampment (palisade ring) and where its side path leaves the main path.
const ENCAMP_C: Vector2 = Vector2(84.0, 44.0)
const ENCAMP_R: float = 19.0
## Open meadows: x, z, radius.
const MEADOWS: Array[Vector3] = [Vector3(-84, -8, 22), Vector3(38, 98, 20), Vector3(-28, -98, 17),
	Vector3(96, -48, 20), Vector3(-72, 92, 18)]
const GLADES: int = 10

const CH_FLOOR: int = 0
const CH_DIRT: int = 1
const CH_MOSS: int = 2
const CH_GRAVEL: int = 3
const CH_DRY: int = 4
const CH_MUD: int = 5

var n_base: FastNoiseLite
var n_detail: FastNoiseLite
var n_rim: FastNoiseLite
var heights: PackedFloat32Array
var path: PackedVector2Array
## Every path (the main one first, then side paths), for path_dist().
var paths: Array[PackedVector2Array] = []
## Meadows and small glades: x, z, radius.
var openings: Array[Vector3] = []
var water_y: float = 0.0
var splat: Array[PackedFloat32Array] = []


func _init(seed_value: int) -> void:
	n_base = _noise(seed_value, 0.011, 4)
	n_detail = _noise(seed_value + 1, 0.06, 3)
	n_rim = _noise(seed_value + 2, 0.035, 3)
	path = PackedVector2Array([
		Vector2(14, 124), Vector2(12, 102), Vector2(8, 82), Vector2(10, 62), Vector2(4, 44), Vector2(6, 28), Vector2(3, 16),
		Vector2(-4, 4), Vector2(-6, -12), Vector2(2, -30), Vector2(-4, -50), Vector2(-14, -66),
		Vector2(-22, -82), Vector2(-30, -100), Vector2(-34, -124)])
	paths = [path, PackedVector2Array([Vector2(10, 62), Vector2(28, 64), Vector2(46, 58), Vector2(60, 50),
		encamp_gate() + Vector2(-3.0, 0.0)])]
	_pick_openings(seed_value)
	_bake_fields()
	_bake_heights()
	water_y = _pond_level()
	for c: int in 6:
		var arr: PackedFloat32Array = PackedFloat32Array()
		arr.resize(SPLAT_RES * SPLAT_RES)
		arr.fill(0.0)
		splat.append(arr)


static func _noise(s: int, f: float, octaves: int) -> FastNoiseLite:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.seed = s
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = f
	n.fractal_octaves = octaves
	return n


## Distance from a point to the nearest path (exact up to PATH_FIELD_MAX m,
## that value further out): read from a grid baked once.
func path_dist(p: Vector2) -> float:
	return _field(_path_field, p)


## Exact distance to the nearest path (slow; for baking).
func path_dist_exact(p: Vector2) -> float:
	var best: float = 1e9
	for pl: PackedVector2Array in paths:
		for i: int in pl.size() - 1:
			var q: Vector2 = Geometry2D.get_closest_point_to_segment(p, pl[i], pl[i + 1])
			best = minf(best, p.distance_to(q))
	return best


const PATH_FIELD_MAX: float = 24.0
var _path_field: PackedFloat32Array
var _open_field: PackedFloat32Array


## Path distance and meadow mask on the height grid: only cells near a path /
## an opening are computed, the rest keep the far value.
func _bake_fields() -> void:
	_path_field = PackedFloat32Array()
	_path_field.resize(RES * RES)
	_path_field.fill(PATH_FIELD_MAX)
	_open_field = PackedFloat32Array()
	_open_field.resize(RES * RES)
	_open_field.fill(0.0)
	for pl: PackedVector2Array in paths:
		for i: int in pl.size() - 1:
			var a: Vector2 = pl[i]
			var b: Vector2 = pl[i + 1]
			var lo: Vector2 = Vector2(minf(a.x, b.x), minf(a.y, b.y)) - Vector2.ONE * PATH_FIELD_MAX
			var hi: Vector2 = Vector2(maxf(a.x, b.x), maxf(a.y, b.y)) + Vector2.ONE * PATH_FIELD_MAX
			for z: int in range(_cell(lo.y), _cell(hi.y) + 1):
				for x: int in range(_cell(lo.x), _cell(hi.x) + 1):
					var p: Vector2 = Vector2(-HALF + x * STEP, -HALF + z * STEP)
					var d: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))
					var k: int = z * RES + x
					if d < _path_field[k]:
						_path_field[k] = d
	for o: Vector3 in openings:
		var reach: float = o.z * 1.5
		for z: int in range(_cell(o.y - reach), _cell(o.y + reach) + 1):
			for x: int in range(_cell(o.x - reach), _cell(o.x + reach) + 1):
				var p: Vector2 = Vector2(-HALF + x * STEP, -HALF + z * STEP)
				var d: float = p.distance_to(Vector2(o.x, o.y)) / o.z
				if d >= 1.5:
					continue
				d += n_rim.get_noise_2d(p.x * 1.5, p.y * 1.5) * 0.22
				var k: int = z * RES + x
				_open_field[k] = maxf(_open_field[k], 1.0 - smoothstep(0.75, 1.15, d))


func _cell(v: float) -> int:
	return clampi(int(round((v + HALF) / STEP)), 0, RES - 1)


func _field(f: PackedFloat32Array, p: Vector2) -> float:
	var fx: float = clampf((p.x + HALF) / STEP, 0.0, RES - 1.001)
	var fz: float = clampf((p.y + HALF) / STEP, 0.0, RES - 1.001)
	var ix: int = int(fx)
	var iz: int = int(fz)
	var tx: float = fx - ix
	var tz: float = fz - iz
	var k: int = iz * RES + ix
	return lerpf(lerpf(f[k], f[k + 1], tx), lerpf(f[k + RES], f[k + RES + 1], tx), tz)


## The encampment's gate: on the palisade ring, facing the side path (west).
static func encamp_gate() -> Vector2:
	return ENCAMP_C + Vector2(-1.0, 0.18).normalized() * ENCAMP_R


## The fixed meadows plus GLADES small glades in the woods, away from the
## built places and each other.
func _pick_openings(seed_value: int) -> void:
	openings.assign(MEADOWS)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_value + 7
	var keep_off: Array[Vector3] = [Vector3(CLEARING_C.x, CLEARING_C.y, CLEARING_R + 6.0),
		Vector3(POND_C.x, POND_C.y, 16.0), Vector3(PLATEAU_C.x, PLATEAU_C.y, PLATEAU_R + 4.0),
		Vector3(HILL_C.x, HILL_C.y, HILL_R * 0.7), Vector3(ENCAMP_C.x, ENCAMP_C.y, ENCAMP_R + 10.0)]
	var made: int = 0
	for i: int in 400:
		if made >= GLADES:
			break
		var g: Vector3 = Vector3(rng.randf_range(-HALF + 14.0, HALF - 14.0), rng.randf_range(-HALF + 14.0, HALF - 14.0),
			rng.randf_range(5.0, 9.0))
		var ok: bool = true
		for o: Vector3 in keep_off + openings:
			if Vector2(g.x, g.y).distance_to(Vector2(o.x, o.y)) < g.z + o.z + 6.0:
				ok = false
				break
		if ok:
			openings.append(g)
			made += 1


## 1 inside a meadow or glade, 0 in the woods (soft, ragged edge).
func opening_mask(p: Vector2) -> float:
	return _field(_open_field, p)


## 1 inside the encampment ring, fading out over its cleared margin.
func encamp_mask(p: Vector2) -> float:
	return 1.0 - smoothstep(ENCAMP_R + 1.0, ENCAMP_R + 7.0, p.distance_to(ENCAMP_C))


## 0 inside the plateau rim, 1 outside; the cliff is where it changes.
func plateau_mask(p: Vector2) -> float:
	var d: float = p.distance_to(PLATEAU_C) + n_rim.get_noise_2d(p.x, p.y) * 10.0
	return 1.0 - smoothstep(PLATEAU_R - 2.2, PLATEAU_R + 2.2, d)


func pond_dist(p: Vector2) -> float:
	return ((p - POND_C) / POND_R).length()


func _raw_height(p: Vector2) -> float:
	var h: float = n_base.get_noise_2d(p.x, p.y) * 2.4 + n_detail.get_noise_2d(p.x, p.y) * 0.3
	var hd: float = p.distance_to(HILL_C) / HILL_R
	h += 6.5 * (1.0 - smoothstep(0.0, 1.0, hd)) * (0.85 + 0.15 * n_detail.get_noise_2d(p.y, p.x))
	var top: float = 8.0 + n_base.get_noise_2d(p.x * 2.5, p.y * 2.5) * 1.6
	h += plateau_mask(p) * top
	h -= 2.8 * (1.0 - smoothstep(0.45, 1.3, pond_dist(p)))
	# Clearing a little flatter, path slightly sunk.
	var cd: float = p.distance_to(CLEARING_C) / CLEARING_R
	h = lerpf(h, h * 0.5 + 0.2, 1.0 - smoothstep(0.6, 1.2, cd))
	# Meadows a little gentler; the encampment level ground.
	h = lerpf(h, h * 0.65 + 0.3, opening_mask(p) * 0.6)
	var ed: float = p.distance_to(ENCAMP_C)
	if ed < ENCAMP_R + 14.0:
		var flat: float = n_base.get_noise_2d(ENCAMP_C.x, ENCAMP_C.y) * 2.4 + 0.4
		h = lerpf(h, flat + n_detail.get_noise_2d(p.x, p.y) * 0.12, 1.0 - smoothstep(ENCAMP_R + 2.0, ENCAMP_R + 14.0, ed))
	return h


func _bake_heights() -> void:
	heights.resize(RES * RES)
	for z: int in RES:
		for x: int in RES:
			var p: Vector2 = Vector2(-HALF + x * STEP, -HALF + z * STEP)
			var h: float = _raw_height(p)
			var pd: float = path_dist(p)
			h -= 0.18 * (1.0 - smoothstep(0.6, 2.0, pd))
			heights[z * RES + x] = h


func _pond_level() -> float:
	var low: float = 1e9
	for i: int in 64:
		var a: float = TAU * i / 64.0
		var p: Vector2 = POND_C + Vector2(cos(a) * POND_R.x, sin(a) * POND_R.y) * 1.05
		low = minf(low, height(p.x, p.y))
	return low - 0.15


## Levels the ground round a point (a building site): full inside radius,
## blended out over edge metres. Call before the mesh is built.
func flatten(c: Vector2, radius: float, edge: float = 3.0) -> float:
	var target: float = height(c.x, c.y)
	var reach: float = radius + edge
	var x0: int = maxi(0, int((c.x - reach + HALF) / STEP))
	var x1: int = mini(RES - 1, int((c.x + reach + HALF) / STEP) + 1)
	var z0: int = maxi(0, int((c.y - reach + HALF) / STEP))
	var z1: int = mini(RES - 1, int((c.y + reach + HALF) / STEP) + 1)
	for z: int in range(z0, z1 + 1):
		for x: int in range(x0, x1 + 1):
			var d: float = Vector2(-HALF + x * STEP, -HALF + z * STEP).distance_to(c)
			var w: float = 1.0 - smoothstep(radius, reach, d)
			if w > 0.0:
				heights[z * RES + x] = lerpf(heights[z * RES + x], target, w)
	return target


## Bilinear height at a world point.
func height(x: float, z: float) -> float:
	var fx: float = clampf((x + HALF) / STEP, 0.0, RES - 1.001)
	var fz: float = clampf((z + HALF) / STEP, 0.0, RES - 1.001)
	var ix: int = int(fx)
	var iz: int = int(fz)
	var tx: float = fx - ix
	var tz: float = fz - iz
	var a: float = heights[iz * RES + ix]
	var b: float = heights[iz * RES + ix + 1]
	var c: float = heights[(iz + 1) * RES + ix]
	var d: float = heights[(iz + 1) * RES + ix + 1]
	return lerpf(lerpf(a, b, tx), lerpf(c, d, tx), tz)


func normal(x: float, z: float) -> Vector3:
	var e: float = STEP
	var dx: float = height(x + e, z) - height(x - e, z)
	var dz: float = height(x, z + e) - height(x, z - e)
	return Vector3(-dx, 2.0 * e, -dz).normalized()


## 0 flat .. 1 vertical.
func slope(x: float, z: float) -> float:
	return 1.0 - normal(x, z).y


func build_mesh() -> ArrayMesh:
	var verts: PackedVector3Array = PackedVector3Array()
	var norms: PackedVector3Array = PackedVector3Array()
	var uvs: PackedVector2Array = PackedVector2Array()
	verts.resize(RES * RES)
	norms.resize(RES * RES)
	uvs.resize(RES * RES)
	for z: int in RES:
		for x: int in RES:
			var i: int = z * RES + x
			var wx: float = -HALF + x * STEP
			var wz: float = -HALF + z * STEP
			verts[i] = Vector3(wx, heights[i], wz)
			var l: float = heights[z * RES + maxi(x - 1, 0)]
			var r: float = heights[z * RES + mini(x + 1, RES - 1)]
			var u: float = heights[maxi(z - 1, 0) * RES + x]
			var d: float = heights[mini(z + 1, RES - 1) * RES + x]
			norms[i] = Vector3(l - r, 2.0 * STEP, u - d).normalized()
			uvs[i] = Vector2(wx, wz)
	var idx: PackedInt32Array = PackedInt32Array()
	idx.resize((RES - 1) * (RES - 1) * 6)
	var k: int = 0
	for z: int in RES - 1:
		for x: int in RES - 1:
			var a: int = z * RES + x
			var b: int = a + 1
			var c: int = a + RES
			var d: int = c + 1
			idx[k] = a; idx[k + 1] = b; idx[k + 2] = c
			idx[k + 3] = b; idx[k + 4] = d; idx[k + 5] = c
			k += 6
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# ---------------------------------------------------------------- splat

## Raises a channel inside a soft disc (max blend).
func paint(c: Vector2, radius: float, ch: int, value: float, hard: float = 0.4) -> void:
	var arr: PackedFloat32Array = splat[ch]
	var px: float = SPLAT_RES / SIZE
	var cx: float = (c.x + HALF) * px
	var cy: float = (c.y + HALF) * px
	var r: float = radius * px
	for y: int in range(maxi(0, int(cy - r)), mini(SPLAT_RES - 1, int(cy + r) + 1) + 1):
		for x: int in range(maxi(0, int(cx - r)), mini(SPLAT_RES - 1, int(cx + r) + 1) + 1):
			var d: float = Vector2(x - cx, y - cy).length() / r
			if d >= 1.0:
				continue
			var v: float = value * (1.0 - smoothstep(hard, 1.0, d))
			var i: int = y * SPLAT_RES + x
			if v > arr[i]:
				arr[i] = v


## Fields that come from the layout: path, pond shore, cliff foot, hill top.
func paint_fields() -> void:
	for pl: PackedVector2Array in paths:
		for i: int in pl.size() - 1:
			var a: Vector2 = pl[i]
			var b: Vector2 = pl[i + 1]
			var steps: int = int(a.distance_to(b) / 0.5) + 1
			for s: int in steps + 1:
				paint(a.lerp(b, float(s) / steps), 1.9 + n_detail.get_noise_2d(a.x + s, b.y) * 0.5, CH_DIRT, 1.0, 0.35)
	var px: float = SIZE / SPLAT_RES
	for y: int in SPLAT_RES:
		for x: int in SPLAT_RES:
			var p: Vector2 = Vector2(-HALF + (x + 0.5) * px, -HALF + (y + 0.5) * px)
			var i: int = y * SPLAT_RES + x
			var pd: float = pond_dist(p) + n_detail.get_noise_2d(p.x * 2.0, p.y * 2.0) * 0.12
			splat[CH_MUD][i] = maxf(splat[CH_MUD][i], 1.0 - smoothstep(0.95, 1.15, pd))
			var s: float = slope(p.x, p.y)
			var pm: float = plateau_mask(p)
			# Scree at the cliff foot and rock debris on the plateau.
			var foot: float = smoothstep(0.05, 0.25, s) * (1.0 - pm * 0.6)
			splat[CH_GRAVEL][i] = maxf(splat[CH_GRAVEL][i], foot * 0.8 + pm * 0.25 * smoothstep(0.3, 0.7, n_detail.get_noise_2d(p.x, p.y) + 0.5))
			var hill: float = 1.0 - smoothstep(0.2, 0.75, p.distance_to(HILL_C) / HILL_R)
			splat[CH_DRY][i] = maxf(splat[CH_DRY][i], hill * smoothstep(0.35, 0.65, n_base.get_noise_2d(p.x * 3.0, p.y * 3.0) + 0.5))
			# Meadows: grass going golden in drifts.
			var om: float = opening_mask(p)
			if om > 0.0:
				splat[CH_FLOOR][i] *= 1.0 - om
				splat[CH_DRY][i] = maxf(splat[CH_DRY][i], om * 0.75 * smoothstep(0.4, 0.75, n_detail.get_noise_2d(p.x * 0.8, p.y * 0.8) + 0.5))
			var damp: float = smoothstep(0.55, 0.8, n_base.get_noise_2d(p.y * 2.0, p.x * 2.0) + 0.5)
			splat[CH_MOSS][i] = maxf(splat[CH_MOSS][i], damp * 0.6 * splat[CH_FLOOR][i])


func splat_textures() -> Array[ImageTexture]:
	var out: Array[ImageTexture] = []
	for group: Array in [[CH_FLOOR, CH_DIRT, CH_MOSS, CH_GRAVEL], [CH_DRY, CH_MUD, -1, -1]]:
		var bytes: PackedByteArray = PackedByteArray()
		var n: int = SPLAT_RES * SPLAT_RES
		bytes.resize(n * 4)
		for i: int in n:
			for c: int in 4:
				var ch: int = group[c]
				bytes[i * 4 + c] = int(clampf(splat[ch][i], 0.0, 1.0) * 255.0) if ch >= 0 else 0
		var img: Image = Image.create_from_data(SPLAT_RES, SPLAT_RES, false, Image.FORMAT_RGBA8, bytes)
		img.resize(SPLAT_RES / 2, SPLAT_RES / 2, Image.INTERPOLATE_BILINEAR)
		img.resize(SPLAT_RES, SPLAT_RES, Image.INTERPOLATE_CUBIC)
		out.append(ImageTexture.create_from_image(img))
	return out
