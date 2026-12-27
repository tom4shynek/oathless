class_name ForestTerrain
extends RefCounted
## Height field of the 3D forest: rolling ground, a granite plateau with cliffs
## (north-east of the middle), two hills (south-west, far east), a clearing in the middle;
## round them open meadows and small glades, a levelled spot for the goblin
## encampment, and further out the places of WorldPlaces: its levelled clearings,
## ponds, paths and the crag over the cave. The baking runs on all cores.
## Also owns the splat maps that tell the terrain shader where forest floor,
## dirt, moss, gravel, dry grass and mud lie (painted by the scatter pass).

## The first land was a square round the Clearing, x and z within ±HALF; its places still lie there.
const HALF: float = 336.0
## The world now: x from -WIDE to WIDE, z from -TOP (north) to BOTTOM; every side a multiple of 48 m.
const WIDE: float = 528.0
## How far it goes on north of the first square (the Corrupted Forest, ForestBlight), and south of it.
const NORTH: float = 240.0
const SOUTH: float = 240.0
const TOP: float = HALF + NORTH
const BOTTOM: float = HALF + SOUTH
## Width and depth of the world.
const SIZE: float = WIDE * 2.0
const DEEP: float = TOP + BOTTOM
## East of all that lies as much land again, the Gloamfields (`east`, GloamTerrain): the world ends at EAST, SPAN m from its western edge.
const EAST: float = WIDE + SIZE
const SPAN: float = EAST + WIDE
const STEP: float = 0.5
const RES: int = 2113  # vertices from west to east (SIZE / STEP + 1)
const ROWS: int = 2305  # ... and from north to south (DEEP / STEP + 1)
const SPLAT_RES: int = 1056  # 1 m per splat pixel (drawn twice as fine, smoothed)
const SPLAT_ROWS: int = 1152
## The edge of the Corrupted Forest wanders about this z, and never comes farther south than BLIGHT_FROM.
const BLIGHT_EDGE: float = -330.0
const BLIGHT_FROM: float = -240.0
const TAINT_STEP: float = 3.0
const TAINT_RES: int = 353  # SIZE / TAINT_STEP + 1
const TAINT_ROWS: int = 385  # DEEP / TAINT_STEP + 1
## Side of one terrain mesh tile in grid cells (48 m).
const TILE: int = 96

const PLATEAU_C: Vector2 = Vector2(34.0, -36.0)
const PLATEAU_R: float = 34.0
## Two ramps up the plateau's cliff (directions from its middle, radians): from the village's path in the
## south-west and from the cave's path in the east. Each a gentle slope RAMP_HALF wide on either side.
const RAMPS: Array[float] = [2.6, 0.3]
const RAMP_HALF: float = 3.6
const HILL_C: Vector2 = Vector2(-46.0, 42.0)
const HILL_R: float = 42.0
## Every heath hill: x, z, radius.
const HILLS: Array[Vector3] = [Vector3(-46, 42, 42), Vector3(286, -62, 38), Vector3(360, 230, 40), Vector3(-180, 400, 40)]
## The pond by the Clearing (the first of WorldPlaces.PONDS).
const POND_C: Vector2 = Vector2(-20.0, 14.0)
const POND_R: Vector2 = Vector2(12.0, 8.5)
const CLEARING_C: Vector2 = Vector2(4.0, 10.0)
const CLEARING_R: float = 13.0
## The goblin encampment (palisade ring) and where its side path leaves the main path.
const ENCAMP_C: Vector2 = Vector2(100.7, 41.0)
## The farthest the encampment's palisade reaches; the wall itself wanders in and out (`encamp_wall`).
const ENCAMP_R: float = 40.0
## Open meadows: x, z, radius.
const MEADOWS: Array[Vector3] = [Vector3(-84, -8, 22), Vector3(38, 98, 20), Vector3(-28, -98, 17),
	Vector3(96, -48, 20), Vector3(-72, 92, 18), Vector3(34, -206, 20), Vector3(-200, -56, 22), Vector3(206, 30, 20),
	Vector3(96, 222, 16), Vector3(-104, 208, 20), Vector3(-206, -196, 18), Vector3(176, -132, 21), Vector3(-128, 62, 16),
	Vector3(-290, -20, 21), Vector3(-276, -292, 18), Vector3(-60, -306, 18), Vector3(82, -286, 14), Vector3(300, -160, 20), Vector3(292, 158, 20),
	Vector3(170, 292, 19), Vector3(64, 300, 18), Vector3(-74, 286, 21), Vector3(-176, 296, 18), Vector3(-300, 190, 18), Vector3(-250, -100, 17),
	# the new lands
	Vector3(-470, -180, 20), Vector3(-380, -120, 18), Vector3(-490, 40, 18), Vector3(-380, 30, 20), Vector3(-470, 290, 20), Vector3(-370, 390, 18),
	Vector3(-500, 520, 16), Vector3(-370, 520, 18), Vector3(380, -60, 20), Vector3(500, -200, 16), Vector3(500, 40, 18), Vector3(490, 230, 18),
	Vector3(370, 380, 20), Vector3(500, 400, 16), Vector3(360, 540, 16), Vector3(-290, 520, 18), Vector3(-120, 520, 20), Vector3(200, 520, 20),
	Vector3(280, 370, 18), Vector3(-250, 390, 16), Vector3(150, 380, 16), Vector3(20, 390, 18)]
const GLADES: int = 140

const CH_FLOOR: int = 0
const CH_DIRT: int = 1
const CH_MOSS: int = 2
const CH_GRAVEL: int = 3
const CH_DRY: int = 4
const CH_MUD: int = 5

## The land beyond the eastern edge; null until the forest is laid out (ForestScatter.run), so that nothing in it moves for it.
var east: GloamTerrain
var n_base: FastNoiseLite
var n_detail: FastNoiseLite
var n_rim: FastNoiseLite
var heights: PackedFloat32Array
var path: PackedVector2Array
## Every path (the main one first, then side paths), for path_dist().
var paths: Array[PackedVector2Array] = []
## Meadows and small glades: x, z, radius.
var openings: Array[Vector3] = []
## Water level of each pond (WorldPlaces.PONDS).
var pond_levels: PackedFloat32Array = []
## The brooks (ForestStreams.lines()) and the water level at each of their points.
var streams: Array[PackedVector2Array] = []
var stream_levels: Array[PackedFloat32Array] = []
## Where a brook crosses a path.
var fords: Array[Vector2] = []
var splat: Array[PackedFloat32Array] = []
# WorldPlaces in packed form for the baking: (x, z, radius) and the level of each place, ponds as (x, z, a, b) and depths.
var _places: PackedVector3Array = []
# ... and how far round each the ground is bare: beyond it, out to the radius, a thinner wood stands among its outskirts.
var _bare: PackedFloat32Array = []
var _levels: PackedFloat32Array = []
var _ponds: PackedVector4Array = []
var _depths: PackedFloat32Array = []


## `bare` = without the baking: ForestCache fills in what was worked out before.
func _init(seed_value: int, bare: bool = false) -> void:
	n_base = _noise(seed_value, 0.011, 4)
	n_detail = _noise(seed_value + 1, 0.06, 3)
	n_rim = _noise(seed_value + 2, 0.035, 3)
	paths = WorldPlaces.paths()
	path = paths[0]
	for id: String in WorldPlaces.PLACES:
		if WorldPlaces.PLACES[id].get("late", false):
			continue  # levelled later, as the small finds are (ForestLocations.build_late), so the land round them stays as it was
		var c: Vector2 = WorldPlaces.centre(id)
		_places.append(Vector3(c.x, c.y, WorldPlaces.PLACES[id]["radius"]))
		var outskirts: Dictionary = PlaceOutskirts.OUTSKIRTS.get(WorldPlaces.original(id), {})
		_bare.append(float(outskirts["heart"]) + 3.0 if not outskirts.is_empty() else float(WorldPlaces.PLACES[id]["radius"]))
		var as_high: Vector2 = WorldPlaces.centre(WorldPlaces.PLACES[id].get("level_of", id))
		_levels.append(n_base.get_noise_2d(as_high.x, as_high.y) * 2.4 + 0.4)
	for pond: Dictionary in WorldPlaces.PONDS:
		_ponds.append(Vector4(pond["at"].x, pond["at"].y, pond["size"].x, pond["size"].y))
		_depths.append(pond["depth"])
	if bare:
		return
	streams = ForestStreams.lines()
	fords = ForestStreams.fords(streams, paths)
	_bake_taint(seed_value)
	_pick_openings(seed_value)
	_bake_fields()
	_bake_heights()
	_carve_streams()
	for i: int in WorldPlaces.PONDS.size():
		pond_levels.append(_pond_level(i))
	for c: int in 6:
		var arr: PackedFloat32Array = PackedFloat32Array()
		arr.resize(SPLAT_ROWS * SPLAT_RES)
		arr.fill(0.0)
		splat.append(arr)


static func _noise(s: int, f: float, octaves: int) -> FastNoiseLite:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.seed = s
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = f
	n.fractal_octaves = octaves
	return n


## Runs `row` (one call per row index) on all cores and waits.
static func parallel(row: Callable, rows: int) -> void:
	var id: int = WorkerThreadPool.add_group_task(row, rows, -1, true)
	WorkerThreadPool.wait_for_group_task_completion(id)


## A random point of the land south of the Corrupted Forest's own north (where the shared passes plant), `margin` m in.
static func any_spot(r: RandomNumberGenerator, margin: float) -> Vector2:
	return Vector2(r.randf_range(-WIDE + margin, WIDE - margin), r.randf_range(-HALF + margin, BOTTOM - margin))


## Distance from a point to the nearest path (exact up to PATH_FIELD_MAX m,
## that value further out): read from a grid baked once.
func path_dist(p: Vector2) -> float:
	if p.x > WIDE and east != null:
		return east.path_dist(p)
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
## The place mask in the outskirts of a great place: the wood there grows this much thinner.
const PLACE_THIN: float = 0.62
const POND_FAR: float = 2.6
var _path_field: PackedFloat32Array
var _open_field: PackedFloat32Array
var _pond_field: PackedFloat32Array
var _place_field: PackedFloat32Array
var _brook_field: PackedFloat32Array


## Path distance, meadow mask, pond distance and place mask on the height grid: only
## cells near a path, an opening … are computed, the rest keep the far value.
func _bake_fields() -> void:
	_path_field = PackedFloat32Array()
	_path_field.resize(ROWS * RES)
	_path_field.fill(PATH_FIELD_MAX)
	_open_field = PackedFloat32Array()
	_open_field.resize(ROWS * RES)
	_open_field.fill(0.0)
	for pl: PackedVector2Array in paths:
		for i: int in pl.size() - 1:
			var a: Vector2 = pl[i]
			var b: Vector2 = pl[i + 1]
			var lo: Vector2 = Vector2(minf(a.x, b.x), minf(a.y, b.y)) - Vector2.ONE * PATH_FIELD_MAX
			var hi: Vector2 = Vector2(maxf(a.x, b.x), maxf(a.y, b.y)) + Vector2.ONE * PATH_FIELD_MAX
			for z: int in range(_row(lo.y), _row(hi.y) + 1):
				for x: int in range(_cell(lo.x), _cell(hi.x) + 1):
					var p: Vector2 = Vector2(-WIDE + x * STEP, -TOP + z * STEP)
					var d: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))
					var k: int = z * RES + x
					if d < _path_field[k]:
						_path_field[k] = d
	for o: Vector3 in openings:
		var reach: float = o.z * 1.5
		for z: int in range(_row(o.y - reach), _row(o.y + reach) + 1):
			for x: int in range(_cell(o.x - reach), _cell(o.x + reach) + 1):
				var p: Vector2 = Vector2(-WIDE + x * STEP, -TOP + z * STEP)
				var d: float = p.distance_to(Vector2(o.x, o.y)) / o.z
				if d >= 1.5:
					continue
				d += n_rim.get_noise_2d(p.x * 1.5, p.y * 1.5) * 0.22
				var k: int = z * RES + x
				_open_field[k] = maxf(_open_field[k], 1.0 - smoothstep(0.75, 1.15, d))
	_pond_field.resize(ROWS * RES)
	_pond_field.fill(POND_FAR)
	for q: Vector4 in _ponds:
		for z: int in range(_row(q.y - q.w * POND_FAR), _row(q.y + q.w * POND_FAR) + 1):
			for x: int in range(_cell(q.x - q.z * POND_FAR), _cell(q.x + q.z * POND_FAR) + 1):
				var d: float = Vector2((-WIDE + x * STEP - q.x) / q.z, (-TOP + z * STEP - q.y) / q.w).length()
				_pond_field[z * RES + x] = minf(_pond_field[z * RES + x], d)
	# A brook counts as a pond's shore all along (1 in its middle, so it can be waded): nothing grows in it.
	var reach: float = (POND_FAR - 1.0) * 4.0
	_brook_field.resize(ROWS * RES)
	_brook_field.fill(PATH_FIELD_MAX)
	for bed: PackedVector2Array in streams:
		for i: int in bed.size() - 1:
			var a: Vector2 = bed[i]
			var b: Vector2 = bed[i + 1]
			var lo: Vector2 = Vector2(minf(a.x, b.x), minf(a.y, b.y)) - Vector2.ONE * reach
			var hi: Vector2 = Vector2(maxf(a.x, b.x), maxf(a.y, b.y)) + Vector2.ONE * reach
			for z: int in range(_row(lo.y), _row(hi.y) + 1):
				for x: int in range(_cell(lo.x), _cell(hi.x) + 1):
					var p: Vector2 = Vector2(-WIDE + x * STEP, -TOP + z * STEP)
					var d: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))
					_pond_field[z * RES + x] = minf(_pond_field[z * RES + x], 1.0 + d / 4.0)
					_brook_field[z * RES + x] = minf(_brook_field[z * RES + x], d)
	_place_field.resize(ROWS * RES)
	_place_field.fill(0.0)
	for i: int in _places.size():
		var q: Vector3 = _places[i]
		var bare: float = _bare[i]
		for z: int in range(_row(q.y - q.z - 5.0), _row(q.y + q.z + 5.0) + 1):
			for x: int in range(_cell(q.x - q.z - 5.0), _cell(q.x + q.z + 5.0) + 1):
				var d: float = Vector2(-WIDE + x * STEP - q.x, -TOP + z * STEP - q.y).length()
				var v: float = maxf(1.0 - smoothstep(bare + 0.5, bare + 5.0, d), PLACE_THIN * (1.0 - smoothstep(q.z + 0.5, q.z + 5.0, d)))
				_place_field[z * RES + x] = maxf(_place_field[z * RES + x], v)


func _cell(v: float) -> int:
	return clampi(int(round((v + WIDE) / STEP)), 0, RES - 1)


func _row(v: float) -> int:
	return clampi(int(round((v + TOP) / STEP)), 0, ROWS - 1)


func _field(f: PackedFloat32Array, p: Vector2) -> float:
	var fx: float = clampf((p.x + WIDE) / STEP, 0.0, RES - 1.001)
	var fz: float = clampf((p.y + TOP) / STEP, 0.0, ROWS - 1.001)
	var ix: int = int(fx)
	var iz: int = int(fz)
	var tx: float = fx - ix
	var tz: float = fz - iz
	var k: int = iz * RES + ix
	return lerpf(lerpf(f[k], f[k + 1], tx), lerpf(f[k + RES], f[k + RES + 1], tx), tz)


## How far the palisade stands from the encampment's middle in the direction `angle` (no ring drawn with
## compasses: the goblins drove their stakes where the ground let them). The map's shader has the same sum.
static func encamp_r(angle: float) -> float:
	return ENCAMP_R * (0.86 + 0.07 * sin(2.0 * angle + 1.3) + 0.05 * sin(3.0 * angle + 0.4) + 0.04 * sin(5.0 * angle + 2.1) + 0.025 * sin(7.0 * angle + 0.7))


## How far the palisade stands from the middle in the direction of p.
static func encamp_wall(p: Vector2) -> float:
	return encamp_r((p - ENCAMP_C).angle())


## The encampment's gate: on the palisade, facing the side path (west).
static func encamp_gate() -> Vector2:
	var dir: Vector2 = Vector2(-1.0, 0.18).normalized()
	return ENCAMP_C + dir * encamp_r(dir.angle())


## Opens the land in the east: its ground is worked out (GloamLand clears the ways into it).
func open_east(seed_value: int) -> void:
	east = GloamTerrain.new(self, seed_value)


## The fixed meadows plus GLADES small glades in the woods, away from the
## built places and each other.
func _pick_openings(seed_value: int) -> void:
	openings.assign(MEADOWS)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_value + 7
	var keep_off: Array[Vector3] = [Vector3(CLEARING_C.x, CLEARING_C.y, CLEARING_R + 6.0),
		Vector3(PLATEAU_C.x, PLATEAU_C.y, PLATEAU_R + 4.0),
		Vector3(ENCAMP_C.x, ENCAMP_C.y, ENCAMP_R + 10.0)]
	for crag: Vector4 in WorldPlaces.CRAGS:
		keep_off.append(Vector3(crag.x, crag.y, 32.0))
	for hill: Vector3 in HILLS:
		keep_off.append(Vector3(hill.x, hill.y, hill.z * 0.7))
	for pond: Dictionary in WorldPlaces.PONDS:
		keep_off.append(Vector3(pond["at"].x, pond["at"].y, pond["size"].x + 4.0))
	for id: String in WorldPlaces.PLACES:
		var c: Vector2 = WorldPlaces.centre(id)
		if c.y < -HALF or WorldPlaces.PLACES[id].get("late", false):  # the glades lie as before the mines came
			continue
		keep_off.append(Vector3(c.x, c.y, float(WorldPlaces.PLACES[id]["radius"]) + 8.0))
	var made: int = 0
	for i: int in 6400:
		if made >= GLADES:
			break
		var g: Vector3 = Vector3(rng.randf_range(-WIDE + 14.0, WIDE - 14.0), rng.randf_range(-HALF + 14.0, BOTTOM - 14.0),
			rng.randf_range(5.0, 9.0))
		var ok: bool = true
		for o: Vector3 in keep_off + openings:
			if Vector2(g.x, g.y).distance_to(Vector2(o.x, o.y)) < g.z + o.z + 6.0:
				ok = false
				break
		if ok:
			openings.append(g)
			made += 1


## Is the point on one of the heath hills (`share` of its radius)?
static func on_hill(p: Vector2, share: float) -> bool:
	for hill: Vector3 in HILLS:
		if p.distance_to(Vector2(hill.x, hill.y)) < hill.z * share:
			return true
	return false


## 1 inside a meadow or glade, 0 in the woods (soft, ragged edge).
func opening_mask(p: Vector2) -> float:
	if p.x > WIDE and east != null:
		return 0.0
	return _field(_open_field, p)


## 1 inside the encampment ring, fading out over its cleared margin.
func encamp_mask(p: Vector2) -> float:
	var d: float = p.distance_to(ENCAMP_C)
	if d > ENCAMP_R + 8.0:
		return 0.0
	var wall: float = encamp_wall(p)
	return 1.0 - smoothstep(wall + 1.0, wall + 7.0, d)


## Keeps trees, rocks and thickets off a small site (raises the place mask there).
func keep_clear(c: Vector2, radius: float) -> void:
	if c.x > WIDE and east != null:
		east.keep_clear(c, radius)
		return
	for z: int in range(_row(c.y - radius - 3.0), _row(c.y + radius + 3.0) + 1):
		for x: int in range(_cell(c.x - radius - 3.0), _cell(c.x + radius + 3.0) + 1):
			var d: float = Vector2(-WIDE + x * STEP - c.x, -TOP + z * STEP - c.y).length()
			_place_field[z * RES + x] = maxf(_place_field[z * RES + x], 1.0 - smoothstep(radius * 0.8, radius + 2.0, d))


## 1 inside the encampment or the clearing of a place of WorldPlaces, fading out over its margin: no forest there.
func place_mask(p: Vector2) -> float:
	if p.x > WIDE and east != null:
		return east.place_mask(p)
	return maxf(encamp_mask(p), _field(_place_field, p))


## 1 on the plateau (and the crag over the cave), 0 outside; the cliff is where it changes.
func plateau_mask(p: Vector2) -> float:
	if p.distance_to(PLATEAU_C) > PLATEAU_R + 13.0:
		return crag_mask(p)
	var d: float = p.distance_to(PLATEAU_C) + n_rim.get_noise_2d(p.x, p.y) * 10.0
	return maxf(_with_ramp(p, 1.0 - smoothstep(PLATEAU_R - 2.2, PLATEAU_R + 2.2, d)), crag_mask(p))


## 1 in the middle of a ramp up the plateau, fading to 0 a little past its sides.
func ramp_weight(p: Vector2) -> float:
	var q: Vector2 = p - PLATEAU_C
	var w: float = 0.0
	for a: float in RAMPS:
		var dir: Vector2 = Vector2.from_angle(a)
		var along: float = q.dot(dir)
		if along < PLATEAU_R - 16.0 or along > PLATEAU_R + 18.0:
			continue
		w = maxf(w, 1.0 - smoothstep(RAMP_HALF, RAMP_HALF + 2.6, absf(q.cross(dir))))
	return w


## How much of the plateau's height a point has, the ramps laid in: an even slope from 12 m inside the rim to 12 m out.
func _with_ramp(p: Vector2, cliff: float) -> float:
	var w: float = ramp_weight(p)
	if w <= 0.0:
		return cliff
	var slope_: float = clampf((PLATEAU_R + 12.0 - p.distance_to(PLATEAU_C)) / 24.0, 0.0, 1.0)
	slope_ = slope_ * slope_ * (3.0 - 2.0 * slope_) * 0.35 + slope_ * 0.65  # soft at the top and the foot
	return lerpf(cliff, slope_, w)


func crag_mask(p: Vector2) -> float:
	for crag: Vector4 in WorldPlaces.CRAGS:
		var q: Vector2 = (p - Vector2(crag.x, crag.y)) / Vector2(crag.z, crag.w)
		if q.length() < 1.5:
			return 1.0 - smoothstep(0.9, 1.1, q.length() + n_rim.get_noise_2d(p.x, p.y) * 0.14)
	return 0.0


var _taint: PackedFloat32Array = []


## How far the blight has got here: 0 in the living forest, 1 deep in the Corrupted Forest (and in its hollow).
## The Ancient Grove is free of it.
func taint(p: Vector2) -> float:
	if p.y > BLIGHT_FROM or p.x > WIDE and east != null:
		return 0.0
	var fx: float = clampf((p.x + WIDE) / TAINT_STEP, 0.0, TAINT_RES - 1.001)
	var fz: float = clampf((p.y + TOP) / TAINT_STEP, 0.0, TAINT_ROWS - 1.001)
	var k: int = int(fz) * TAINT_RES + int(fx)
	return lerpf(lerpf(_taint[k], _taint[k + 1], fx - int(fx)), lerpf(_taint[k + TAINT_RES], _taint[k + TAINT_RES + 1], fx - int(fx)), fz - int(fz))


## The edge runs in long tongues and bays, here sharp and there fading over many metres, with islets on both sides.
## It goes round the places and waters of the living forest and takes in all of its own.
func _bake_taint(seed_value: int) -> void:
	var broad: FastNoiseLite = _noise(seed_value + 21, 0.0062, 2)
	var small: FastNoiseLite = _noise(seed_value + 22, 0.024, 3)
	var grove: Vector2 = WorldPlaces.centre("ancient_grove")
	var own: Array[Vector3] = []
	var others: Array[Vector3] = []
	for id: String in WorldPlaces.PLACES:
		var c: Vector2 = WorldPlaces.centre(id)
		if c.y < BLIGHT_FROM + 40.0 and not WorldPlaces.PLACES[id].get("late", false):
			(own if WorldPlaces.PLACES[id]["icon"] == "blight" else others).append(Vector3(c.x, c.y, WorldPlaces.PLACES[id]["radius"]))
	for pond: Dictionary in WorldPlaces.PONDS:
		others.append(Vector3(pond["at"].x, pond["at"].y, (pond["size"] as Vector2).x))
	_taint.resize(TAINT_RES * TAINT_ROWS)
	_taint.fill(0.0)
	for z: int in TAINT_ROWS:
		for x: int in TAINT_RES:
			var p: Vector2 = Vector2(-WIDE + x * TAINT_STEP, -TOP + z * TAINT_STEP)
			if p.y > BLIGHT_FROM:
				continue
			var fine: float = small.get_noise_2d(p.x, p.y)
			var line: float = BLIGHT_EDGE + broad.get_noise_2d(p.x, p.y * 0.5) * 155.0 + fine * 50.0
			var width: float = lerpf(5.0, 34.0, smoothstep(-0.3, 0.35, broad.get_noise_2d(p.x * 1.7 + 900.0, p.y)))
			var ill: float = smoothstep(-width, width, line - p.y)
			for o: Vector3 in own:
				ill = maxf(ill, 1.0 - smoothstep(o.z + 4.0, o.z + 24.0, p.distance_to(Vector2(o.x, o.y)) + fine * 26.0))
			for o: Vector3 in others:
				if o.y > -HALF:
					ill *= smoothstep(o.z + 4.0, o.z + 24.0, p.distance_to(Vector2(o.x, o.y)) + fine * 16.0)
			ill *= smoothstep(BLIGHT_FROM, BLIGHT_FROM - 14.0, p.y)
			_taint[z * TAINT_RES + x] = ill * smoothstep(15.0, 20.0, p.distance_to(grove))


## The same for the shaders of the ground and the map, over the whole world.
func taint_texture() -> ImageTexture:
	var bytes: PackedByteArray = []
	bytes.resize(_taint.size())
	for i: int in _taint.size():
		bytes[i] = int(_taint[i] * 255.0)
	return ImageTexture.create_from_image(Image.create_from_data(TAINT_RES, TAINT_ROWS, false, Image.FORMAT_R8, bytes))


## Distance to the nearest pond in its own half axes: below 1 = in the water (POND_FAR = far away).
## Metres to the middle of the nearest brook (exact within the bed's reach, else that or more).
func brook_dist(p: Vector2) -> float:
	if p.x > WIDE and east != null:
		return east.brook_dist(p)
	return _field(_brook_field, p)


func pond_dist(p: Vector2) -> float:
	if p.x > WIDE and east != null:
		return east.pond_dist(p)
	return _field(_pond_field, p)


func _raw_height(p: Vector2) -> float:
	var h: float = n_base.get_noise_2d(p.x, p.y) * 2.4 + n_detail.get_noise_2d(p.x, p.y) * 0.3
	for hill: Vector3 in HILLS:
		var hd: float = p.distance_to(Vector2(hill.x, hill.y)) / hill.z
		if hd < 1.0:
			h += 6.5 * (1.0 - smoothstep(0.0, 1.0, hd)) * (0.85 + 0.15 * n_detail.get_noise_2d(p.y, p.x))
	if p.distance_to(PLATEAU_C) < PLATEAU_R + 13.0:
		var top: float = 8.0 + n_base.get_noise_2d(p.x * 2.5, p.y * 2.5) * 1.6
		h += _with_ramp(p, 1.0 - smoothstep(PLATEAU_R - 2.2, PLATEAU_R + 2.2, p.distance_to(PLATEAU_C) + n_rim.get_noise_2d(p.x, p.y) * 10.0)) * top
	if pond_dist(p) < 1.4:
		for i: int in _ponds.size():
			var q: Vector4 = _ponds[i]
			h -= _depths[i] * (1.0 - smoothstep(0.45, 1.3, Vector2((p.x - q.x) / q.z, (p.y - q.y) / q.w).length()))
	# Clearing a little flatter, path slightly sunk.
	var cd: float = p.distance_to(CLEARING_C) / CLEARING_R
	h = lerpf(h, h * 0.5 + 0.2, 1.0 - smoothstep(0.6, 1.2, cd))
	# Meadows a little gentler; the encampment level ground.
	h = lerpf(h, h * 0.65 + 0.3, opening_mask(p) * 0.6)
	var ed: float = p.distance_to(ENCAMP_C)
	if ed < ENCAMP_R + 14.0:
		var flat: float = n_base.get_noise_2d(ENCAMP_C.x, ENCAMP_C.y) * 2.4 + 0.4
		var wall: float = encamp_wall(p)
		h = lerpf(h, flat + n_detail.get_noise_2d(p.x, p.y) * 0.12, 1.0 - smoothstep(wall + 2.0, wall + 14.0, ed))
	for i: int in _places.size():
		var q: Vector3 = _places[i]
		var d: float = Vector2(p.x - q.x, p.y - q.y).length()
		if d < q.z + 12.0:
			h = lerpf(h, _levels[i] + n_detail.get_noise_2d(p.x, p.y) * 0.05, 1.0 - smoothstep(q.z + 1.0, q.z + 12.0, d))
	var crag: float = crag_mask(p)
	if crag > 0.0:
		h += crag * (7.0 + n_base.get_noise_2d(p.x * 2.5, p.y * 2.5) * 1.6)
	return h


## The shape is worked out every metre; the half metres between are a smooth curve through it.
func _bake_heights() -> void:
	heights.resize(ROWS * RES)
	parallel(_height_row, (ROWS + 1) / 2)
	parallel(_between_row, ROWS / 2)


func _height_row(i: int) -> void:
	var row: int = i * 2 * RES
	for x: int in range(0, RES, 2):
		var p: Vector2 = Vector2(-WIDE + x * STEP, -TOP + i * 2 * STEP)
		heights[row + x] = _raw_height(p) - 0.18 * (1.0 - smoothstep(0.6, 2.0, path_dist(p)))
	for x: int in range(1, RES, 2):
		heights[row + x] = (heights[row + x - 1] + heights[row + x + 1]) * 0.5625 \
			- (heights[row + maxi(x - 3, 0)] + heights[row + mini(x + 3, RES - 1)]) * 0.0625


func _between_row(i: int) -> void:
	var z: int = i * 2 + 1
	var row: int = z * RES
	var far_up: int = maxi(z - 3, 0) * RES
	var far_down: int = mini(z + 3, ROWS - 1) * RES
	for x: int in RES:
		heights[row + x] = (heights[row + x - RES] + heights[row + x + RES]) * 0.5625 - (heights[far_up + x] + heights[far_down + x]) * 0.0625


## Cuts each brook's bed: its water only ever runs down, the bed lies DEPTH under it and the banks
## rise gently from it until they meet the ground.
func _carve_streams() -> void:
	stream_levels.clear()
	for bed: PackedVector2Array in streams:
		var levels: PackedFloat32Array = []
		var low: float = 1e9
		for p: Vector2 in bed:
			low = minf(low, height(p.x, p.y) - 0.3)
			levels.append(low)
		stream_levels.append(levels)
		var reach: float = ForestStreams.REACH
		for i: int in bed.size() - 1:
			var a: Vector2 = bed[i]
			var b: Vector2 = bed[i + 1]
			var lo: Vector2 = Vector2(minf(a.x, b.x), minf(a.y, b.y)) - Vector2.ONE * reach
			var hi: Vector2 = Vector2(maxf(a.x, b.x), maxf(a.y, b.y)) + Vector2.ONE * reach
			for z: int in range(_row(lo.y), _row(hi.y) + 1):
				for x: int in range(_cell(lo.x), _cell(hi.x) + 1):
					var p: Vector2 = Vector2(-WIDE + x * STEP, -TOP + z * STEP)
					var c: Vector2 = Geometry2D.get_closest_point_to_segment(p, a, b)
					var d: float = p.distance_to(c)
					if d > reach:
						continue
					var t: float = clampf(a.distance_to(c) / maxf(a.distance_to(b), 0.001), 0.0, 1.0)
					var level: float = lerpf(levels[i], levels[i + 1], t)
					var want: float = level - ForestStreams.DEPTH * (1.0 - smoothstep(0.0, 1.8, d)) + maxf(0.0, d - 1.5) * ForestStreams.BANK
					var k: int = z * RES + x
					heights[k] = minf(heights[k], want + n_detail.get_noise_2d(p.x * 3.0, p.y * 3.0) * 0.04)


## Gravel in the beds, mud on their banks.
func tread_streams() -> void:
	for bed: PackedVector2Array in streams:
		for i: int in bed.size():
			var p: Vector2 = bed[i]
			paint(p, 3.4, CH_MUD, 0.8, 0.4)
			paint(p, 2.1, CH_GRAVEL, 1.0, 0.45)


func _pond_level(i: int) -> float:
	var pond: Dictionary = WorldPlaces.PONDS[i]
	var low: float = 1e9
	for k: int in 64:
		var p: Vector2 = (pond["at"] as Vector2) + Vector2.from_angle(TAU * k / 64.0) * (pond["size"] as Vector2) * 1.05
		low = minf(low, height(p.x, p.y))
	return low - 0.15


## Levels the ground round a point (a building site): full inside radius,
## blended out over edge metres. Call before the mesh is built.
func flatten(c: Vector2, radius: float, edge: float = 3.0) -> float:
	if c.x > WIDE and east != null:
		return east.flatten(c, radius, edge)
	var target: float = height(c.x, c.y)
	var reach: float = radius + edge
	var x0: int = maxi(0, int((c.x - reach + WIDE) / STEP))
	var x1: int = mini(RES - 1, int((c.x + reach + WIDE) / STEP) + 1)
	var z0: int = maxi(0, int((c.y - reach + TOP) / STEP))
	var z1: int = mini(ROWS - 1, int((c.y + reach + TOP) / STEP) + 1)
	for z: int in range(z0, z1 + 1):
		for x: int in range(x0, x1 + 1):
			var d: float = Vector2(-WIDE + x * STEP, -TOP + z * STEP).distance_to(c)
			var w: float = 1.0 - smoothstep(radius, reach, d)
			if w > 0.0:
				heights[z * RES + x] = lerpf(heights[z * RES + x], target, w)
	return target


## Bilinear height at a world point.
func height(x: float, z: float) -> float:
	if x > WIDE and east != null:
		return east.height(x, z)
	return height_here(x, z)


## ... of the forest's own ground.
func height_here(x: float, z: float) -> float:
	var fx: float = clampf((x + WIDE) / STEP, 0.0, RES - 1.001)
	var fz: float = clampf((z + TOP) / STEP, 0.0, ROWS - 1.001)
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


var _tiles: Array[Array] = []


## The ground as square tiles (culled one by one), their arrays made on all cores.
func build_meshes() -> Array[ArrayMesh]:
	var side: int = (RES - 1) / TILE
	var deep: int = (ROWS - 1) / TILE
	_tiles.resize(side * deep)
	parallel(_tile_arrays, side * deep)
	var out: Array[ArrayMesh] = []
	for arrays: Array in _tiles:
		var mesh: ArrayMesh = ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.append(mesh)
	_tiles.clear()
	return out


func _tile_arrays(tile: int) -> void:
	var side: int = (RES - 1) / TILE
	var x0: int = (tile % side) * TILE
	var z0: int = (tile / side) * TILE
	var n: int = TILE + 1
	var verts: PackedVector3Array = PackedVector3Array()
	var norms: PackedVector3Array = PackedVector3Array()
	var uvs: PackedVector2Array = PackedVector2Array()
	verts.resize(n * n)
	norms.resize(n * n)
	uvs.resize(n * n)
	for j: int in n:
		for i: int in n:
			var x: int = x0 + i
			var z: int = z0 + j
			var k: int = j * n + i
			var wx: float = -WIDE + x * STEP
			var wz: float = -TOP + z * STEP
			verts[k] = Vector3(wx, heights[z * RES + x], wz)
			var l: float = heights[z * RES + maxi(x - 1, 0)]
			var r: float = heights[z * RES + mini(x + 1, RES - 1)]
			var u: float = heights[maxi(z - 1, 0) * RES + x]
			var d: float = heights[mini(z + 1, ROWS - 1) * RES + x]
			norms[k] = Vector3(l - r, 2.0 * STEP, u - d).normalized()
			uvs[k] = Vector2(wx, wz)
	var idx: PackedInt32Array = PackedInt32Array()
	idx.resize(TILE * TILE * 6)
	var k: int = 0
	for j: int in TILE:
		for i: int in TILE:
			var a: int = j * n + i
			idx[k] = a; idx[k + 1] = a + 1; idx[k + 2] = a + n
			idx[k + 3] = a + 1; idx[k + 4] = a + n + 1; idx[k + 5] = a + n
			k += 6
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	_tiles[tile] = arrays


# ---------------------------------------------------------------- splat

## Raises a channel inside a soft disc (max blend).
func paint(c: Vector2, radius: float, ch: int, value: float, hard: float = 0.4) -> void:
	if c.x > WIDE and east != null:
		east.paint(c, radius, ch, value, hard)
		return
	var arr: PackedFloat32Array = splat[ch]
	var px: float = SPLAT_RES / SIZE
	var cx: float = (c.x + WIDE) * px
	var cy: float = (c.y + TOP) * px
	var r: float = radius * px
	for y: int in range(maxi(0, int(cy - r)), mini(SPLAT_ROWS - 1, int(cy + r) + 1) + 1):
		for x: int in range(maxi(0, int(cx - r)), mini(SPLAT_RES - 1, int(cx + r) + 1) + 1):
			var d: float = Vector2(x - cx, y - cy).length() / r
			if d >= 1.0:
				continue
			var v: float = value * (1.0 - smoothstep(hard, 1.0, d))
			var i: int = y * SPLAT_RES + x
			if v > arr[i]:
				arr[i] = v


## Fields that come from the layout: path, pond shore, cliff foot, hill top.
func tread_paths() -> void:
	for pl: PackedVector2Array in paths:
		for i: int in pl.size() - 1:
			var a: Vector2 = pl[i]
			var b: Vector2 = pl[i + 1]
			var steps: int = int(a.distance_to(b) / 0.5) + 1
			for s: int in steps + 1:
				paint(a.lerp(b, float(s) / steps), 1.9 + n_detail.get_noise_2d(a.x + s, b.y) * 0.5, CH_DIRT, 1.0, 0.35)


func paint_row(y: int) -> void:
	var px: float = SIZE / SPLAT_RES
	for x: int in SPLAT_RES:
		var p: Vector2 = Vector2(-WIDE + (x + 0.5) * px, -TOP + (y + 0.5) * px)
		var i: int = y * SPLAT_RES + x
		var pd: float = pond_dist(p) + n_detail.get_noise_2d(p.x * 2.0, p.y * 2.0) * 0.12
		splat[CH_MUD][i] = maxf(splat[CH_MUD][i], 1.0 - smoothstep(0.95, 1.15, pd))
		var s: float = slope(p.x, p.y)
		var pm: float = plateau_mask(p)
		# Scree at the cliff foot and rock debris on the plateau.
		var foot: float = smoothstep(0.05, 0.25, s) * (1.0 - pm * 0.6)
		splat[CH_GRAVEL][i] = maxf(splat[CH_GRAVEL][i], foot * 0.8 + pm * 0.25 * smoothstep(0.3, 0.7, n_detail.get_noise_2d(p.x, p.y) + 0.5))
		var hill: float = 0.0
		for h: Vector3 in HILLS:
			hill = maxf(hill, 1.0 - smoothstep(0.2, 0.75, p.distance_to(Vector2(h.x, h.y)) / h.z))
		splat[CH_DRY][i] = maxf(splat[CH_DRY][i], hill * smoothstep(0.35, 0.65, n_base.get_noise_2d(p.x * 3.0, p.y * 3.0) + 0.5))
		# Meadows: grass going golden in drifts.
		var om: float = opening_mask(p)
		if om > 0.0:
			splat[CH_FLOOR][i] *= 1.0 - om
			splat[CH_DRY][i] = maxf(splat[CH_DRY][i], om * 0.75 * smoothstep(0.4, 0.75, n_detail.get_noise_2d(p.x * 0.8, p.y * 0.8) + 0.5))
		# The blight: no green ground, rot and mud in patches.
		var rot: float = taint(p) * (1.0 - _field(_place_field, p) * 0.5) * smoothstep(1.3, 3.2, path_dist(p))
		if rot > 0.0:
			splat[CH_FLOOR][i] = maxf(splat[CH_FLOOR][i], rot * 0.9)
			splat[CH_MUD][i] = maxf(splat[CH_MUD][i], rot * 0.75 * smoothstep(0.5, 0.75, n_detail.get_noise_2d(p.x * 0.7, p.y * 0.7) + 0.5))
		var damp: float = smoothstep(0.55, 0.8, n_base.get_noise_2d(p.y * 2.0, p.x * 2.0) + 0.5)
		splat[CH_MOSS][i] = maxf(splat[CH_MOSS][i], damp * 0.6 * splat[CH_FLOOR][i])


func splat_textures() -> Array[ImageTexture]:
	var out: Array[ImageTexture] = []
	for img: Image in splat_images():
		out.append(ImageTexture.create_from_image(img))
	return out


## The water level of every pond, the forest's first (GloamPlaces.all_ponds()).
func all_pond_levels() -> PackedFloat32Array:
	return pond_levels + east.pond_levels if east != null else pond_levels


## The forest's two pictures of painted ground, then the Gloamfields' two.
func splat_images() -> Array[Image]:
	var out: Array[Image] = []
	for group: Array in [[CH_FLOOR, CH_DIRT, CH_MOSS, CH_GRAVEL], [CH_DRY, CH_MUD, -1, -1]]:
		_bytes = PackedByteArray()  # its own: the last one is the image's now, and many threads write
		_bytes.resize(SPLAT_ROWS * SPLAT_RES * 4)
		parallel(_bytes_row.bind(group), SPLAT_ROWS)
		var img: Image = Image.create_from_data(SPLAT_RES, SPLAT_ROWS, false, Image.FORMAT_RGBA8, _bytes)
		img.resize(SPLAT_RES * 2, SPLAT_ROWS * 2, Image.INTERPOLATE_CUBIC)
		out.append(img)
	_bytes.clear()
	if east != null:
		out.append_array(east.splat_images())
	return out


var _bytes: PackedByteArray = []


func _bytes_row(y: int, group: Array) -> void:
	for i: int in range(y * SPLAT_RES, (y + 1) * SPLAT_RES):
		for c: int in 4:
			var ch: int = group[c]
			_bytes[i * 4 + c] = int(clampf(splat[ch][i], 0.0, 1.0) * 255.0) if ch >= 0 else 0
