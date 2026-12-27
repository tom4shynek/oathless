class_name GloamTerrain
extends RefCounted
## The land of the Gloamfields, east of ForestTerrain's: rolling farmland on a grid of its own (one point a metre), so the
## forest's stays as it is. ForestTerrain hands every question east of its edge over to here (`ForestTerrain.east`).
## Along the border runs a ridge of rock with three ways through (GloamPlaces.GATES); past it the mist begins (`mist()`),
## its edge in tongues and bays like the blight's. Also the painted ground: eight kinds (CH_*, the first six are what the
## forest calls floor, dirt, moss, gravel, dry and mud, so that whoever paints for the forest paints right here too).

const COLS: int = 1057
const ROWS: int = 1153
const X0: float = GloamPlaces.FROM
const Z0: float = -ForestTerrain.TOP
const RES: int = 1056
const DEEP: int = 1152
## Side of a ground tile (m).
const TILE: int = 48
const FAR: float = 24.0
const POND_FAR: float = 2.6
const KIND_STEP: float = 2.0
const KIND_COLS: int = 529
const KIND_ROWS: int = 577
const KINDS: Array[String] = ["gloam_ridge", "gloam_edge", "gloam_wet", "gloam_field", "gloam_copse", "gloam_pasture", "gloam_spruce", "gloam_oak", "gloam_yew", "gloam_alder",
	"gloam_witch", "gloam_dead", "gloam_orchard", "gloam_thorn"]

const CH_LITTER: int = 0
const CH_TRACK: int = 1
const CH_MOSS: int = 2
const CH_YARD: int = 3
const CH_PLOUGHED: int = 4
const CH_MUD: int = 5
const CH_GRAVE: int = 6
const CH_BOG: int = 7
const CHANNELS: int = 8

## Low hills: x, z, radius, height.
const HILLS: Array[Vector4] = [Vector4(770, -240, 60, 5), Vector4(960, 20, 55, 4.5), Vector4(1190, -200, 60, 6), Vector4(960, 250, 45, 4), Vector4(1370, 40, 50, 5),
	Vector4(1180, 350, 55, 4.5), Vector4(1390, -350, 60, 6), Vector4(760, 420, 50, 4), Vector4(1390, 510, 60, 5), Vector4(970, -440, 55, 5), Vector4(1530, 160, 50, 6), Vector4(1530, -270, 50, 7)]
## Brooks, downhill (their water only ever falls): from water to water or to the edge.
const BROOKS: Array[Array] = [
	[Vector2(966, -96), Vector2(972, -72), Vector2(962, -48), Vector2(974, -20), Vector2(966, 12), Vector2(978, 44), Vector2(966, 80), Vector2(976, 118), Vector2(966, 156), Vector2(976, 196), Vector2(966, 236), Vector2(974, 280), Vector2(966, 322)],
	[Vector2(1388, -52), Vector2(1378, -20), Vector2(1390, 14), Vector2(1378, 50), Vector2(1388, 92), Vector2(1380, 136), Vector2(1390, 180), Vector2(1380, 224), Vector2(1388, 262), Vector2(1384, 286)],
	[Vector2(752, -414), Vector2(796, -410), Vector2(806, -376), Vector2(800, -330), Vector2(812, -286), Vector2(800, -244), Vector2(806, -196), Vector2(794, -156), Vector2(804, -112), Vector2(792, -70), Vector2(800, -24), Vector2(790, 26), Vector2(800, 76), Vector2(790, 120), Vector2(780, 160)],
	[Vector2(1176, 318), Vector2(1168, 356), Vector2(1180, 396), Vector2(1170, 436), Vector2(1182, 470), Vector2(1190, 494)],
]

## A field: middle, half its sides, how it is turned, what grows on it (GloamLand.CROPS), its fence.
## {at, half, yaw, crop, fence}
var fields: Array[Dictionary] = []
var heights: PackedFloat32Array = []
var paths: Array[PackedVector2Array] = []
var streams: Array[PackedVector2Array] = []
var stream_levels: Array[PackedFloat32Array] = []
var pond_levels: PackedFloat32Array = []
var fords: Array[Vector2] = []
var splat: Array[PackedFloat32Array] = []

var _path: PackedFloat32Array = []
var _pond: PackedFloat32Array = []
var _brook: PackedFloat32Array = []
var _place: PackedFloat32Array = []
var _mist: PackedFloat32Array = []
var _farm: PackedFloat32Array = []
## How deep litter lies in each of KINDS.
const LITTER: Array[float] = [0.0, 0.6, 0.0, 0.0, 0.45, 0.0, 0.95, 0.7, 0.9, 0.45, 0.85, 0.8, 0.45, 0.75]
var _kind: PackedFloat32Array = []  # index in KINDS, every KIND_STEP m
var _forest: ForestTerrain
var _n_line: FastNoiseLite
var _n_fine: FastNoiseLite
var _n_wood: FastNoiseLite
var _places: Array[Vector3] = []
var _levels: PackedFloat32Array = []


func _init(forest: ForestTerrain, seed_value: int, bare: bool = false) -> void:
	_forest = forest
	_n_line = ForestTerrain._noise(seed_value + 801, 0.0085, 2)
	_n_fine = ForestTerrain._noise(seed_value + 802, 0.03, 3)
	_n_wood = ForestTerrain._noise(seed_value + 803, 0.013, 3)
	for id: String in GloamPlaces.ids():
		var c: Vector2 = WorldPlaces.centre(id)
		_places.append(Vector3(c.x, c.y, WorldPlaces.PLACES[id]["radius"]))
		_levels.append(_forest.n_base.get_noise_2d(c.x, c.y) * 2.4 + _hill(c) * 0.5 + 0.6)
	if bare:
		return
	for b: Array in BROOKS:
		streams.append(_smooth(PackedVector2Array(b)))
	_bake_mist()
	paths = GloamRoads.new(self, seed_value).lay()
	_bake_path()
	_bake_water()
	_bake_places()
	_farm.resize(ROWS * COLS)
	_kind.resize(KIND_ROWS * KIND_COLS)
	ForestTerrain.parallel(_kind_row, KIND_ROWS)
	_lay_fields(seed_value)
	for i: int in _kind.size():
		if _kind[i] > 3.0 and _farm[mini(i / KIND_COLS * 2, ROWS - 1) * COLS + mini(i % KIND_COLS * 2, COLS - 1)] > 0.5:
			_kind[i] = 3.0
	_near_places()
	heights.resize(ROWS * COLS)
	ForestTerrain.parallel(_height_row, ROWS)
	_carve()
	for i: int in GloamPlaces.PONDS.size():
		pond_levels.append(_pond_level(i))
	for c: int in CHANNELS:
		var arr: PackedFloat32Array = []
		arr.resize(DEEP * RES)
		splat.append(arr)


static func _smooth(line: PackedVector2Array) -> PackedVector2Array:
	var out: PackedVector2Array = []
	for i: int in line.size() - 1:
		var a: Vector2 = line[maxi(i - 1, 0)]
		var d: Vector2 = line[mini(i + 2, line.size() - 1)]
		var n: int = maxi(1, int(line[i].distance_to(line[i + 1]) / 5.0))
		for k: int in n:
			out.append(line[i].cubic_interpolate(line[i + 1], a, d, float(k) / n))
	out.append(line[line.size() - 1])
	return out


# ---------------------------------------------------------------- asking

func _read(f: PackedFloat32Array, p: Vector2) -> float:
	var fx: float = clampf(p.x - X0, 0.0, COLS - 1.001)
	var fz: float = clampf(p.y - Z0, 0.0, ROWS - 1.001)
	var ix: int = int(fx)
	var iz: int = int(fz)
	var k: int = iz * COLS + ix
	return lerpf(lerpf(f[k], f[k + 1], fx - ix), lerpf(f[k + COLS], f[k + COLS + 1], fx - ix), fz - iz)


func height(x: float, z: float) -> float:
	return _read(heights, Vector2(x, z))


func path_dist(p: Vector2) -> float:
	return _read(_path, p)


func pond_dist(p: Vector2) -> float:
	return _read(_pond, p)


func brook_dist(p: Vector2) -> float:
	return _read(_brook, p)


func place_mask(p: Vector2) -> float:
	return _read(_place, p)


## How deep in the mist: 0 = still the forest, 1 = the Gloamfields.
func mist(p: Vector2) -> float:
	return _read(_mist, p)


## 1 on a field, 0 beside it.
func farm(p: Vector2) -> float:
	return _read(_farm, p)


## Where the ridge runs at this z.
func ridge_x(z: float) -> float:
	return GloamPlaces.RIDGE_X + _n_line.get_noise_2d(z * 0.9, 300.0) * 40.0 + _n_fine.get_noise_2d(z, 77.0) * 9.0 + 14.0 * (1.0 - smoothstep(16.0, 34.0, absf(z - 11.0)))


## 1 on the border's ridge of rock, 0 beside it and in the ways through.
func ridge(p: Vector2) -> float:
	var d: float = absf(p.x - ridge_x(p.y))
	if d > 16.0:
		return 0.0
	var wide: float = 5.2 + 3.2 * _n_fine.get_noise_2d(p.y * 0.7, 900.0) + _n_fine.get_noise_2d(p.x * 2.0, p.y * 2.0) * 1.4
	var up: float = 1.0 - smoothstep(wide, wide + 2.4, d)
	for g: float in GloamPlaces.GATES:
		up *= smoothstep(8.0, 11.0, absf(p.y - g + _n_fine.get_noise_2d(p.x, g) * 3.0))
	return up


## What kind of land a point is in: a kind of GloamPlaces.WOODS, "gloam_wet", "gloam_field", "gloam_ridge", "gloam_edge" (still
## the forest's), "gloam_copse" or "gloam_pasture". Worked out every KIND_STEP metres.
func region(p: Vector2) -> String:
	return KINDS[int(_kind[clampi(roundi((p.y - Z0) / KIND_STEP), 0, KIND_ROWS - 1) * KIND_COLS + clampi(roundi((p.x - X0) / KIND_STEP), 0, KIND_COLS - 1)])]


func _kind_row(z: int) -> void:
	for x: int in KIND_COLS:
		_kind[z * KIND_COLS + x] = _kind_of(Vector2(X0 + x * KIND_STEP, Z0 + z * KIND_STEP))


func _kind_of(p: Vector2) -> int:
	var at: int = mini(int(p.y - Z0), ROWS - 1) * COLS + mini(int(p.x - X0), COLS - 1)
	if p.x < 640.0 and ridge(p) > 0.4:
		return 0
	if _mist[at] < 0.5:
		return 1
	if _pond[at] < 2.0:
		return 2
	if _farm[at] > 0.5:
		return 3
	for w: Dictionary in GloamPlaces.WOODS:
		var rad: float = w["radius"]
		var d: float = p.distance_to(w["at"])
		if d < rad * 1.3 and d < rad + _n_fine.get_noise_2d(p.x, p.y) * rad * 0.35:
			return KINDS.find(w["kind"])
	return 4 if _n_wood.get_noise_2d(p.x, p.y) > 0.13 else 5


# ---------------------------------------------------------------- baking

func _span(lo: float, hi: float, from: float, most: int) -> Array:
	return range(clampi(floori(lo - from), 0, most - 1), clampi(ceili(hi - from), 0, most - 1) + 1)


func _bake_mist() -> void:
	_mist.resize(ROWS * COLS)
	_mist.fill(1.0)
	for z: int in ROWS:
		var wz: float = Z0 + z
		for x: int in int(GloamPlaces.MIST_ALL - X0) + 1:
			var p: Vector2 = Vector2(X0 + x, wz)
			var fine: float = _n_fine.get_noise_2d(p.x, p.y)
			var line: float = 578.0 + _n_line.get_noise_2d(p.y * 1.3, p.x * 0.6) * 62.0 + fine * 26.0
			var width: float = lerpf(4.0, 22.0, smoothstep(-0.3, 0.35, _n_line.get_noise_2d(p.y * 1.7, 1500.0)))
			_mist[z * COLS + x] = smoothstep(-width, width, p.x - line) * smoothstep(528.0, 546.0, p.x)


func _bake_line(f: PackedFloat32Array, line: PackedVector2Array, reach: float) -> void:
	for i: int in line.size() - 1:
		var a: Vector2 = line[i]
		var b: Vector2 = line[i + 1]
		for z: int in _span(minf(a.y, b.y) - reach, maxf(a.y, b.y) + reach, Z0, ROWS):
			for x: int in _span(minf(a.x, b.x) - reach, maxf(a.x, b.x) + reach, X0, COLS):
				var p: Vector2 = Vector2(X0 + x, Z0 + z)
				var d: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))
				if d < f[z * COLS + x]:
					f[z * COLS + x] = d


func _bake_path() -> void:
	_path.resize(ROWS * COLS)
	_path.fill(FAR)
	for road: PackedVector2Array in paths:
		_bake_line(_path, road, FAR)


func _bake_water() -> void:
	_pond.resize(ROWS * COLS)
	_pond.fill(POND_FAR)
	for pond: Dictionary in GloamPlaces.PONDS:
		var c: Vector2 = pond["at"]
		var r: Vector2 = pond["size"]
		for z: int in _span(c.y - r.y * POND_FAR, c.y + r.y * POND_FAR, Z0, ROWS):
			for x: int in _span(c.x - r.x * POND_FAR, c.x + r.x * POND_FAR, X0, COLS):
				_pond[z * COLS + x] = minf(_pond[z * COLS + x], ((Vector2(X0 + x, Z0 + z) - c) / r).length())
	_brook.resize(ROWS * COLS)
	_brook.fill(FAR)
	for bed: PackedVector2Array in streams:
		_bake_line(_brook, bed, FAR)
		for road: PackedVector2Array in paths:
			for i: int in road.size() - 1:
				for k: int in bed.size() - 1:
					var hit: Variant = Geometry2D.segment_intersects_segment(road[i], road[i + 1], bed[k], bed[k + 1])
					if hit != null and pond_dist(hit) > 1.4:
						fords.append(hit)
	for k: int in _brook.size():  # a brook counts as a shore all along, as in the forest
		if _brook[k] < 6.4:
			_pond[k] = minf(_pond[k], 1.0 + _brook[k] / 4.0)


func _bake_places() -> void:
	_place.resize(ROWS * COLS)
	_place.fill(0.0)
	for q: Vector3 in _places:
		_clear(Vector2(q.x, q.y), q.z + 0.5, q.z + 6.0)


func _clear(c: Vector2, full: float, end: float) -> void:
	for z: int in _span(c.y - end, c.y + end, Z0, ROWS):
		for x: int in _span(c.x - end, c.x + end, X0, COLS):
			_place[z * COLS + x] = maxf(_place[z * COLS + x], 1.0 - smoothstep(full, end, Vector2(X0 + x, Z0 + z).distance_to(c)))


func keep_clear(c: Vector2, radius: float) -> void:
	_clear(c, radius * 0.8, radius + 2.0)


## The fields, along the roads and round the places: rectangles that touch no road, water, wood, place or each other.
func _lay_fields(seed_value: int) -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = seed_value + 8080
	var crops: Array = GloamLand.CROPS.keys()
	for k: int in 9000:
		if fields.size() >= 118:
			break
		var at: Vector2 = GloamPlaces.any_spot(r, 26.0)
		var half: Vector2 = Vector2(r.randf_range(9.0, 21.0), r.randf_range(7.0, 14.0))
		var yaw: float = r.randf_range(-0.5, 0.5) + (PI * 0.5 if r.randf() < 0.4 else 0.0)
		if fields.any(func(f: Dictionary) -> bool: return at.distance_to(f["at"]) < half.length() + (f["half"] as Vector2).length() - 3.0):
			continue
		var ok: bool = true
		for j: int in 25:
			var q: Vector2 = at + Vector2((j % 5 - 2) * 0.5 * (half.x + 3.0), (j / 5 - 2) * 0.5 * (half.y + 3.0)).rotated(yaw)
			if path_dist(q) < 5.0 or _pond_clear(q) or place_mask(q) > 0.0 or mist(q) < 0.9 or region(q).trim_prefix("gloam_") not in ["pasture", "copse"]:
				ok = false
				break
		if not ok:
			continue
		var n: int = fields.size()
		fields.append({"at": at, "half": half, "yaw": yaw, "crop": crops[n % crops.size()], "fence": r.randi() % 5})
		var reach: float = half.length() + 1.0
		for z: int in _span(at.y - reach, at.y + reach, Z0, ROWS):
			for x: int in _span(at.x - reach, at.x + reach, X0, COLS):
				var q: Vector2 = (Vector2(X0 + x, Z0 + z) - at).rotated(-yaw).abs() - half
				_farm[z * COLS + x] = maxf(_farm[z * COLS + x], 1.0 - smoothstep(-0.6, 0.8, maxf(q.x, q.y)))


func _pond_clear(q: Vector2) -> bool:
	return pond_dist(q) < 2.0 or brook_dist(q) < 6.0


func _hill(p: Vector2) -> float:
	var h: float = 0.0
	for q: Vector4 in HILLS:
		var d: float = p.distance_to(Vector2(q.x, q.y)) / q.z
		if d < 1.0:
			h += q.w * (1.0 - smoothstep(0.0, 1.0, d))
	return h


var _near: Array[PackedInt32Array] = []  # the places that reach into each square of 64 m


func _near_places() -> void:
	for k: int in 18 * 20:
		var lo: Vector2 = Vector2(X0 + k % 18 * 64.0, Z0 + k / 18 * 64.0)
		var here: PackedInt32Array = []
		for i: int in _places.size():
			var c: Vector2 = Vector2(_places[i].x, _places[i].y)
			if c.distance_to(c.clamp(lo, lo + Vector2.ONE * 64.0)) < _places[i].z + 14.0:
				here.append(i)
		_near.append(here)


func _height_row(z: int) -> void:
	for x: int in COLS:
		heights[z * COLS + x] = _raw(Vector2(X0 + x, Z0 + z))


func _raw(p: Vector2) -> float:
	var h: float = _forest.n_base.get_noise_2d(p.x, p.y) * 2.4 + _forest.n_detail.get_noise_2d(p.x, p.y) * 0.3
	var here: float = smoothstep(X0, X0 + 30.0, p.x)
	if here < 1.0:  # carries on from the forest's edge, whatever lies there
		h += (_forest.height_here(X0, p.y) - (_forest.n_base.get_noise_2d(X0, p.y) * 2.4 + _forest.n_detail.get_noise_2d(X0, p.y) * 0.3)) * (1.0 - here)
	h += _hill(p)
	var f: float = farm(p)
	if f > 0.0:  # tilled land is smoother
		h = lerpf(h, _forest.n_base.get_noise_2d(p.x, p.y) * 2.1 + _hill(p) - 0.08, f * 0.8)
	h += ridge(p) * (GloamPlaces.RIDGE_HIGH + _n_fine.get_noise_2d(p.x * 1.6, p.y * 1.6) * 5.0 + _n_line.get_noise_2d(p.y * 2.0, 40.0) * 3.5)
	if _pond[int(p.y - Z0) * COLS + int(p.x - X0)] < 1.4:
		for i: int in GloamPlaces.PONDS.size():
			var pond: Dictionary = GloamPlaces.PONDS[i]
			h -= float(pond["depth"]) * (1.0 - smoothstep(0.45, 1.3, ((p - pond["at"]) / pond["size"]).length()))
	for i: int in _near[int((p.y - Z0) / 64.0) * 18 + int((p.x - X0) / 64.0)]:
		var q: Vector3 = _places[i]
		var d: float = p.distance_to(Vector2(q.x, q.y))
		if d < q.z + 14.0:
			h = lerpf(h, _levels[i] + _forest.n_detail.get_noise_2d(p.x, p.y) * 0.08, 1.0 - smoothstep(q.z, q.z + 14.0, d))
	return h - 0.18 * (1.0 - smoothstep(0.6, 2.2, path_dist(p)))


func _carve() -> void:
	for bed: PackedVector2Array in streams:
		var levels: PackedFloat32Array = []
		var low: float = 1e9
		for p: Vector2 in bed:
			low = minf(low, height(p.x, p.y) - 0.3)
			levels.append(low)
		stream_levels.append(levels)
		for i: int in bed.size() - 1:
			var a: Vector2 = bed[i]
			var b: Vector2 = bed[i + 1]
			var reach: float = 9.0
			for z: int in _span(minf(a.y, b.y) - reach, maxf(a.y, b.y) + reach, Z0, ROWS):
				for x: int in _span(minf(a.x, b.x) - reach, maxf(a.x, b.x) + reach, X0, COLS):
					var p: Vector2 = Vector2(X0 + x, Z0 + z)
					var c: Vector2 = Geometry2D.get_closest_point_to_segment(p, a, b)
					var d: float = p.distance_to(c)
					if d > reach:
						continue
					var level: float = lerpf(levels[i], levels[i + 1], clampf(a.distance_to(c) / maxf(a.distance_to(b), 0.001), 0.0, 1.0))
					var want: float = level - ForestStreams.DEPTH * (1.0 - smoothstep(0.0, 2.0, d)) + maxf(0.0, d - 1.5) * ForestStreams.BANK
					heights[z * COLS + x] = minf(heights[z * COLS + x], want)


func _pond_level(i: int) -> float:
	var pond: Dictionary = GloamPlaces.PONDS[i]
	var low: float = 1e9
	for k: int in 64:
		var p: Vector2 = (pond["at"] as Vector2) + Vector2.from_angle(TAU * k / 64.0) * (pond["size"] as Vector2) * 1.05
		if _brook[int(p.y - Z0) * COLS + int(p.x - X0)] > 5.0:
			low = minf(low, height(p.x, p.y))
	return low - 0.15


func flatten(c: Vector2, radius: float, edge: float) -> float:
	var target: float = height(c.x, c.y)
	for z: int in _span(c.y - radius - edge, c.y + radius + edge, Z0, ROWS):
		for x: int in _span(c.x - radius - edge, c.x + radius + edge, X0, COLS):
			var w: float = 1.0 - smoothstep(radius, radius + edge, Vector2(X0 + x, Z0 + z).distance_to(c))
			if w > 0.0 and x > 0:
				heights[z * COLS + x] = lerpf(heights[z * COLS + x], target, w)
	return target


# ---------------------------------------------------------------- drawing

var _tiles: Array[Array] = []


func build_meshes() -> Array[ArrayMesh]:
	var many: int = (COLS - 1) / TILE * ((ROWS - 1) / TILE)
	_tiles.resize(many)
	ForestTerrain.parallel(_tile, many)
	var out: Array[ArrayMesh] = []
	for arrays: Array in _tiles:
		var mesh: ArrayMesh = ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.append(mesh)
	_tiles.clear()
	return out


## One point a metre; the first column, along the forest, two and exactly at the forest's own heights, so no seam shows.
func _tile(tile: int) -> void:
	var side: int = (COLS - 1) / TILE
	var tx: int = tile % side
	var fine: int = 2 if tx == 0 else 1
	var n: int = TILE * fine + 1
	var step: float = 1.0 / fine
	var from: Vector2 = Vector2(X0 + tx * TILE, Z0 + (tile / side) * TILE)
	var verts: PackedVector3Array = []
	var norms: PackedVector3Array = []
	verts.resize(n * n)
	norms.resize(n * n)
	for j: int in n:
		for i: int in n:
			var x: float = from.x + i * step
			var z: float = from.y + j * step
			var edge: bool = tx == 0 and i == 0
			verts[j * n + i] = Vector3(x, _forest.height_here(x, z) if edge else height(x, z), z)
			norms[j * n + i] = _forest.normal(x, z)
	var idx: PackedInt32Array = []
	idx.resize((n - 1) * (n - 1) * 6)
	var k: int = 0
	for j: int in n - 1:
		for i: int in n - 1:
			var a: int = j * n + i
			idx[k] = a; idx[k + 1] = a + 1; idx[k + 2] = a + n
			idx[k + 3] = a + 1; idx[k + 4] = a + n + 1; idx[k + 5] = a + n
			k += 6
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_INDEX] = idx
	_tiles[tile] = arrays


# ---------------------------------------------------------------- the painted ground

func paint(c: Vector2, radius: float, ch: int, value: float, hard: float) -> void:
	var arr: PackedFloat32Array = splat[ch]
	var cx: float = c.x - X0
	var cy: float = c.y - Z0
	for y: int in range(maxi(0, int(cy - radius)), mini(DEEP - 1, int(cy + radius) + 1) + 1):
		for x: int in range(maxi(0, int(cx - radius)), mini(RES - 1, int(cx + radius) + 1) + 1):
			var d: float = Vector2(x + 0.5 - cx, y + 0.5 - cy).length() / radius
			if d < 1.0:
				arr[y * RES + x] = maxf(arr[y * RES + x], value * (1.0 - smoothstep(hard, 1.0, d)))


func tread() -> void:
	for road: PackedVector2Array in paths:
		for i: int in road.size() - 1:
			var steps: int = int(road[i].distance_to(road[i + 1])) + 1
			for k: int in steps:
				var p: Vector2 = road[i].lerp(road[i + 1], float(k) / steps)
				paint(p, 2.3 + _n_fine.get_noise_2d(p.x * 3.0, p.y * 3.0) * 0.5, CH_TRACK, 1.0, 0.45)
	for bed: PackedVector2Array in streams:
		for p: Vector2 in bed:
			for k: int in 5:
				paint(p + Vector2(k - 2, k % 2), 3.2, CH_MUD, 0.8, 0.4)


func paint_row(y: int) -> void:
	var litter: PackedFloat32Array = splat[CH_LITTER]
	var bog: PackedFloat32Array = splat[CH_BOG]
	var mud: PackedFloat32Array = splat[CH_MUD]
	var moss: PackedFloat32Array = splat[CH_MOSS]
	var yard: PackedFloat32Array = splat[CH_YARD]
	var tilled: PackedFloat32Array = splat[CH_PLOUGHED]
	for x: int in RES:
		var wx: float = X0 + x + 0.5
		var wz: float = Z0 + y + 0.5
		var i: int = y * RES + x
		var k: int = y * COLS + x
		var fine: float = _n_fine.get_noise_2d(wx, wz)
		var tilt: float = Vector2(heights[k + 1] - heights[k], heights[k + COLS] - heights[k]).length()
		if tilt > 0.4:
			yard[i] = maxf(yard[i], smoothstep(0.4, 0.95, tilt) * 0.7)
		if _pond[k] < 1.9:
			var wet: float = _pond[k] + fine * 0.2
			mud[i] = maxf(mud[i], 1.0 - smoothstep(0.95, 1.12, wet))
			bog[i] = maxf(bog[i], (1.0 - smoothstep(1.15, 1.6, wet)) * 0.9)
		var farmed: float = _farm[k]
		if farmed > 0.0:
			tilled[i] = maxf(tilled[i], farmed * smoothstep(1.5, 3.0, _path[k]))
			if farmed >= 1.0:
				continue
		var kind: int = int(_kind[mini((y + 1) / 2, KIND_ROWS - 1) * KIND_COLS + mini((x + 1) / 2, KIND_COLS - 1)])
		var deep: float = LITTER[kind]
		if deep > 0.0:
			litter[i] = maxf(litter[i], deep * smoothstep(-0.45, 0.1, fine) * (1.0 - _place[k] * 0.6))
			if kind == 9:
				bog[i] = maxf(bog[i], smoothstep(-0.1, 0.25, _n_fine.get_noise_2d(wz, wx)) * 0.8)
		var damp: float = _n_wood.get_noise_2d(wz * 2.0, wx * 2.0)
		if damp > 0.1:
			moss[i] = maxf(moss[i], smoothstep(0.1, 0.35, damp) * (0.35 + 0.5 * litter[i]) * (1.0 - farmed))


var _bytes: PackedByteArray = []


## Two pictures like the forest's (floor, dirt, moss, gravel; dry, mud, grave, bog) and the mist's own: with it in red.
func splat_images() -> Array[Image]:
	var out: Array[Image] = []
	for first: int in [0, 4]:
		_bytes = PackedByteArray()  # its own: the last one is the image's now, and many threads write
		_bytes.resize(DEEP * RES * 4)
		ForestTerrain.parallel(_bytes_row.bind(first), DEEP)
		var img: Image = Image.create_from_data(RES, DEEP, false, Image.FORMAT_RGBA8, _bytes)
		out.append(img)
	_bytes.clear()
	return out


func _bytes_row(y: int, first: int) -> void:
	for i: int in range(y * RES, (y + 1) * RES):
		for c: int in 4:
			_bytes[i * 4 + c] = int(clampf(splat[first + c][i], 0.0, 1.0) * 255.0)


func mist_texture() -> ImageTexture:
	var bytes: PackedByteArray = []
	bytes.resize(_mist.size())
	for i: int in _mist.size():
		bytes[i] = int(_mist[i] * 255.0)
	return ImageTexture.create_from_image(Image.create_from_data(COLS, ROWS, false, Image.FORMAT_R8, bytes))


## How thick the trees may stand, 0 .. 1 (the shade too: what grows in the open and what under trees).
func density(p: Vector2) -> float:
	var kind: String = region(p)
	var d: float = {"gloam_spruce": 0.95, "gloam_oak": 0.5, "gloam_yew": 0.6, "gloam_alder": 0.55, "gloam_witch": 0.55, "gloam_dead": 0.4, "gloam_orchard": 0.0,
		"gloam_thorn": 0.25, "gloam_copse": 0.42, "gloam_pasture": 0.05, "gloam_edge": 0.8, "gloam_wet": 0.2}.get(kind, 0.0)
	if d <= 0.0:
		return 0.0
	d *= 0.55 + 0.45 * smoothstep(-0.3, 0.25, _n_fine.get_noise_2d(p.x + 500.0, p.y))
	d *= smoothstep(2.8, 6.0, path_dist(p)) * smoothstep(1.2, 1.6, pond_dist(p)) * smoothstep(3.0, 5.0, brook_dist(p))
	d *= (1.0 - place_mask(p)) * (1.0 - farm(p)) * (1.0 - ridge(p))
	return d
