class_name ForestScatter
extends RefCounted
## Places the Wildwood 3D kit on the prototype terrain the way a forest grows:
## species in stands by region, undergrowth round trunks, moss/stones/ferns at
## rock feet, scree under the cliffs, deadwood with mushrooms, grass thick in
## the sun and thin in the shade; then everything to gather (ores, herbs, things
## lying about), each where its HarvestableDefinition says it grows. Everything is
## drawn with chunked MultiMeshes. Amounts are per hectare, so they follow the size
## of the world.

const KIT_DIR: String = "res://assets/source_models/wildwood/"
## Models of single items lying on the ground: family "item:<item id>".
const ITEM_DIR: String = "res://assets/source_models/items/"
const ITEM_PREFIX: String = "item:"
const COVER_STEP: float = 2.0
const CHUNK: float = 32.0
## The world in units of the first one (240 × 240 m), which the amounts below were tuned for.
## Land the shared passes cover (all but the Corrupted Forest's north), in 240 m squares.
const AREA: float = ForestTerrain.SIZE * (ForestTerrain.HALF + ForestTerrain.BOTTOM) / 57600.0
const FOLIAGE_SHADER: Shader = preload("res://assets/shaders/world/foliage.gdshader")
const FOLIAGE_STATIC_SHADER: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
## Set false to give low plants wind too (performance probe).
static var static_small_plants: bool = true
var kit_dir: String = KIT_DIR
## The kit has built things (huts, ruins, fences, reeds...; both kits do): placed by
## their own pass with their own random stream, so the shared layout stays put.
var extras: bool = false
var srng: RandomNumberGenerator = RandomNumberGenerator.new()
## ... and the gatherables theirs.
var grng: RandomNumberGenerator = RandomNumberGenerator.new()
## The ring round the homestead's clearing where the Prologue's things lie (HarvestableDefinition.home_patches).
const HOME_FROM: float = 7.0
const HOME_TO: float = 55.0
var _home_seed: int = 4711
## Built places by name (homestead, farm, ruins, stone ring), for cameras and tests.
var sites: Dictionary = {}
const SURFACE_SHADER: Shader = preload("res://assets/shaders/world/surface.gdshader")
const HOUSE_SHADER: Shader = preload("res://assets/shaders/world/surface_house.gdshader")
const HOUSE_FOLIAGE_SHADER: Shader = preload("res://assets/shaders/world/foliage_house.gdshader")

## Houses: whole while the hero is outside, one sees in only once he is in (HouseView). Ruins, gates, towers and tents
## fade round him as trees do.
const HOUSES: PackedStringArray = ["hut", "hex_hut", "gob_longhut", "croft_house", "croft_barn", "croft_byre", "croft_granary", "croft_henhouse",
	"croft_oast", "croft_shed", "thorpe_house", "thorpe_inn", "thorpe_shop", "thorpe_smithy", "witch_cottage", "witch_tower", "kirk_church",
	"postmill", "mill_house", "patch_house", "patch_shed", "peat_hut", "clay_shed", "quarry_shed", "grave_crypt"]
## ... and what the player builds them of.
const HOUSE_PIECES: PackedStringArray = ["build_wall", "build_half", "build_gable", "build_peak", "build_roof", "build_ridge", "build_pillar", "build_door"]

## Families too small to cast a useful shadow; drawn only near the camera.
const SMALL: Array[String] = ["grass", "grass_tall", "grass_dry", "clover", "ivy", "flowers", "dock", "reeds", "lilypads",
	"mushrooms", "stones", "branch", "blight_caps"]
## Low plants that do not sway (wind measured at ~0.3 ms for all grass: grasses keep it).
const STILL: Array[String] = ["clover", "ivy", "flowers", "dock", "mushrooms", "stones", "branch", "lilypads", "blight_caps"]
## Mid-size plants: drawn far, but no shadow (the cost is in the shadow pass).
const NO_SHADOW: Array[String] = ["fern", "bush", "berry_bush", "dead_bush", "juniper", "sapling",
	"sapling_conifer", "roots", "slab", "mossy_stone"]

var terrain: ForestTerrain
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var n_species: FastNoiseLite
var n_density: FastNoiseLite
var families: Dictionary = {}  # family -> Array[String] of model names
var kinds: Dictionary = {}  # family -> what the catalog calls it (herb, ore, tree …)
var meshes: Dictionary = {}  # name -> Mesh
## [name, small, still] of every model in the order they were first asked for: the first one to ask decides how it is
## shaded, so a kept world (ForestCache) asks for them again in the same order.
var asked: Array[Array] = []
var buckets: Dictionary = {}  # name -> {chunk Vector2i: Array[Transform3D]}, only while the world is made (see pack())
var materials: Dictionary = {}  # source material name -> ShaderMaterial
var grid: Dictionary = {}  # layer -> {cell Vector2i: Array[Vector3(x, z, r)]}
var trees: Array[Vector3] = []  # x, z, crown radius
var glow_spots: Array[Vector3] = []
## Lights of the built places (braziers, crystals, lanterns): {pos, color, energy, range}.
var lamps: Array[Dictionary] = []
## Extra camp fires (x, z): flames, smoke and light from ForestFx.
var fire_spots: Array[Vector2] = []
## ... and the smaller ones of the wild camps.
var small_fires: Array[Vector3] = []
## Fires in ovens, the same way.
## Crafting stations: {id, at, yaw} (StationYard).
var stations: Array[Dictionary] = []
## Wells to draw water from.
var wells: Array[Vector2] = []
## The finds in the woods (ForestWildSites): id, name, at, radius, band, chest, chest_at, found.
var wild_sites: Array[Dictionary] = []
## Where the clusters round each great place stand (ForestLocations._outskirts): place id -> Array[Vector2].
var outskirts: Dictionary = {}
## Built things for the map: x, z, footprint radius.
var built: Array[Vector3] = []
## Solid things the player walks round: x, z, radius (trunks, rocks, stumps, the campfire).
var obstacles: Array[Vector3] = []
var counts: Dictionary = {}
## Trees and rocks that can be felled / mined: {name, family, chunk, index,
## pos (Vector2), obstacle (index in obstacles or -1)}. ForestHarvest reads it.
var harvest_refs: Array[Dictionary] = []
## Where every instance stands, 12 numbers each (the rows of its transform), after pack().
var stock: PackedFloat32Array = []
## name -> {square Vector2i: Vector2i(first instance in the stock, how many)}
var plants: Dictionary = {}
## square Vector2i -> Array of [name, first, how many]
var squares: Dictionary = {}
## MultiMeshInstance3D per key_of(name, square), those shown now (ForestChunks).
var chunk_nodes: Dictionary = {}


func _init(t: ForestTerrain, seed_value: int, dir: String = KIT_DIR) -> void:
	terrain = t
	kit_dir = dir
	rng.seed = seed_value
	srng.seed = seed_value + 99
	n_species = FastNoiseLite.new()
	n_species.seed = seed_value + 10
	n_species.frequency = 0.03
	n_density = FastNoiseLite.new()
	n_density.seed = seed_value + 11
	n_density.frequency = 0.04
	var cat: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(kit_dir + "catalog.json"))
	for name: String in cat:
		var fam: String = name.substr(0, name.rfind("_"))
		kinds[fam] = cat[name]
		if not families.has(fam):
			families[fam] = []
		(families[fam] as Array).append(name)
	extras = families.has("hut")
	grng.seed = seed_value + 333
	_home_seed = seed_value + 4711


# ---------------------------------------------------------------- helpers

func _pick(fam: String) -> String:
	var arr: Array = families[fam]
	return arr[rng.randi() % arr.size()]


func _cell(x: float, z: float, size: float) -> Vector2i:
	return Vector2i(floori(x / size), floori(z / size))


func _free(x: float, z: float, r: float, layers: Array = ["solid"]) -> bool:
	for layer: String in layers:
		if not grid.has(layer):
			continue
		var g: Dictionary = grid[layer]
		var c: Vector2i = _cell(x, z, 8.0)
		for dz: int in range(-1, 2):
			for dx: int in range(-1, 2):
				for q: Vector3 in g.get(c + Vector2i(dx, dz), []):
					if Vector2(x - q.x, z - q.y).length() < r + q.z:
						return false
	return true


func _reserve(x: float, z: float, r: float, layer: String = "solid") -> void:
	if not grid.has(layer):
		grid[layer] = {}
	var g: Dictionary = grid[layer]
	var c: Vector2i = _cell(x, z, 8.0)
	if not g.has(c):
		g[c] = []
	(g[c] as Array).append(Vector3(x, z, r))


## How far north things may be placed now: the first passes keep to the old square, ForestBlight opens the rest.
var _top: float = ForestTerrain.HALF


func _inside(x: float, z: float, margin: float = 1.0) -> bool:
	return absf(x) < terrain.WIDE - margin and z < terrain.BOTTOM - margin and z > margin - _top


## Adds one instance. tilt: 0 = upright, 1 = follow the ground normal.
## Returns [name, chunk, index in that chunk's MultiMesh].
func place(name: String, x: float, z: float, scale: float = 1.0, tilt: float = 0.0, sink: float = 0.0,
		yaw: float = -1.0) -> Array:
	var y: float = terrain.height(x, z)
	var basis: Basis = Basis(Vector3.UP, rng.randf() * TAU if yaw < 0.0 else yaw)
	if tilt > 0.0:
		var n: Vector3 = Vector3.UP.lerp(terrain.normal(x, z), tilt).normalized()
		var axis: Vector3 = Vector3.UP.cross(n)
		if axis.length() > 0.001:
			basis = Basis(axis.normalized(), Vector3.UP.angle_to(n)) * basis
	basis = basis.scaled(Vector3.ONE * scale)
	return _add(name, Transform3D(basis, Vector3(x, y - sink, z)))


func _add(name: String, t: Transform3D) -> Array:
	var x: float = t.origin.x
	var z: float = t.origin.z
	if not buckets.has(name):
		buckets[name] = {}
	var b: Dictionary = buckets[name]
	var c: Vector2i = _cell(x, z, CHUNK)
	if not b.has(c):
		b[c] = []
	(b[c] as Array).append(t)
	var fam: String = name.substr(0, name.rfind("_"))
	counts[fam] = counts.get(fam, 0) + 1
	return [name, c, (b[c] as Array).size() - 1]


## Remembers a placed instance as harvestable (see harvest_refs).
func _harvestable(ref: Array, x: float, z: float, obstacle: int) -> void:
	var name: String = ref[0]
	harvest_refs.append({"name": name, "family": name.substr(0, name.rfind("_")), "chunk": ref[1],
		"index": ref[2], "pos": Vector2(x, z), "obstacle": obstacle})


# ---------------------------------------------------------------- world rules

## Which part of the forest a point is in.
func region(x: float, z: float) -> String:
	var p: Vector2 = Vector2(x, z)
	if terrain.plateau_mask(p) > 0.5:
		return "plateau"
	if terrain.on_hill(p, 0.85):
		return "hill"
	if terrain.pond_dist(p) < 2.2:
		return "wet"
	if terrain.opening_mask(p) > 0.5:
		return "meadow"
	if terrain.taint(p) > 0.5:
		return "blightwood"
	for wood: Dictionary in WorldPlaces.WOODS:
		var rad: float = wood["radius"]
		if p.distance_to(wood["at"]) < rad + n_species.get_noise_2d(x, z) * rad * 0.25:
			return wood["kind"]
	return "mixed"


func density(x: float, z: float) -> float:
	var p: Vector2 = Vector2(x, z)
	var d: float = 0.4 + 0.6 * smoothstep(-0.3, 0.3, n_density.get_noise_2d(x, z))
	d *= smoothstep(0.9, 1.45, p.distance_to(terrain.CLEARING_C) / terrain.CLEARING_R
		+ n_density.get_noise_2d(z, x) * 0.25)
	d *= smoothstep(2.5, 5.5, terrain.path_dist(p))
	d *= smoothstep(1.25, 1.7, terrain.pond_dist(p))
	d *= 1.0 - smoothstep(0.18, 0.3, terrain.slope(x, z))  # no trees on the cliff faces
	d *= 1.0 - terrain.opening_mask(p)
	d *= 1.0 - terrain.place_mask(p)
	match region(x, z):
		"hill":
			d *= 0.55
		"mire", "blight":
			d *= 0.6
		"blightwood":
			d = minf(1.0, d * 1.15)
		"pinewood":
			d *= 0.8
		"deadfall":
			d *= 0.42
		"darkspruce":
			d = minf(1.0, d * 1.3 + 0.15 * (1.0 - terrain.place_mask(p)) * (1.0 - terrain.opening_mask(p)) * smoothstep(2.5, 5.5, terrain.path_dist(p)))
	return d


## [family, spacing radius, scale range] for a tree here.
func tree_for(x: float, z: float) -> Array:
	var s: float = n_species.get_noise_2d(x, z) * 0.5 + 0.5
	var roll: float = rng.randf()
	match region(x, z):
		"plateau":
			if roll < 0.08:
				return ["snag", 2.0]
			if roll < 0.16:
				return ["twisted", 3.5]
			return ["pine" if s < 0.45 else ("spruce" if s < 0.75 else "fir"), 3.2]
		"hill":
			if roll < 0.35:
				return ["birch", 2.6]
			if roll < 0.45:
				return ["twisted", 3.5]
			return ["pine", 3.4]
		"wet":
			if roll < 0.55:
				return ["birch", 2.4]
			if roll < 0.7:
				return ["snag", 2.0]
			return ["oak", 5.0]
		"meadow":
			return ["birch", 3.0] if roll < 0.4 else ["oak", 6.0]
		"autumn":
			if roll < 0.2:
				return ["birch", 2.4]
			return ["autumn" if s > 0.3 else "beech", 4.6]
		"wolfwood":
			if roll < 0.1:
				return ["snag", 2.0]
			return ["fir" if s > 0.5 else "pine", 3.0]
		"blight":
			if roll < 0.45:
				return ["twisted", 3.2]
			return ["snag", 2.2] if roll < 0.8 else ["spruce", 3.4]
		"mire":
			if roll < 0.4:
				return ["twisted", 3.4]
			return ["snag", 2.2] if roll < 0.65 else ["birch", 2.6]
		"birchwood":
			return ["birch", 2.4] if roll < 0.85 else ["oak", 5.0]
		"oldwood":
			return ["oak" if s > 0.5 else "beech", 5.2] if roll < 0.85 else ["twisted", 3.6]
		"pinewood":  # tall straight pines far apart, a hall of red trunks
			return ["pine", 4.6, rng.randf_range(1.15, 1.4)] if roll < 0.92 else ["snag", 2.4]
		"fernwood":  # beeches over a sea of ferns
			return ["beech", 5.0] if roll < 0.7 else (["oak", 5.4] if roll < 0.92 else ["birch", 2.6])
		"deadfall":  # what the storm left standing, and the young ones in the light it let in
			if roll < 0.3:
				return ["snag", 2.2]
			return ["birch", 2.2, rng.randf_range(0.6, 0.85)] if roll < 0.75 else ["spruce", 2.8, rng.randf_range(0.55, 0.8)]
		"darkspruce":  # close dark spruces, hardly any light under them
			return ["spruce", 2.4, rng.randf_range(1.0, 1.25)] if roll < 0.8 else (["fir", 2.6] if roll < 0.95 else ["snag", 2.0])
	if roll < 0.03:
		return ["snag", 2.0]
	if s < 0.28:
		return ["birch", 2.4]
	if s < 0.55:
		return ["spruce" if roll < 0.6 else "fir", 3.2]
	return ["oak" if n_density.get_noise_2d(z * 0.5, x * 0.5) > 0.0 else "beech", 4.8]


# ---------------------------------------------------------------- passes

## Called as `await progress.call(part 0 .. 1, words)` between the passes, so that a loading screen can be
## drawn. Not set = everything in one go (tests, tools). The forest is the same either way.
var progress: Callable


func _tell(part: float, words: String = "") -> void:
	if progress.is_valid():
		await progress.call(part, words)


## ForestTerrain.parallel(), telling how far it is from `from` to `to`.
func _on_all_cores(row: Callable, rows: int, from: float, to: float) -> void:
	if not progress.is_valid():
		ForestTerrain.parallel(row, rows)
		return
	var id: int = WorkerThreadPool.add_group_task(row, rows, -1, true)
	while not WorkerThreadPool.is_group_task_completed(id):
		await _tell(lerpf(from, to, float(WorkerThreadPool.get_group_processed_element_count(id)) / rows))
	WorkerThreadPool.wait_for_group_task_completion(id)


func run() -> void:
	var t0: Array[int] = [Time.get_ticks_msec()]
	var times: PackedStringArray = []
	var lap: Callable = func(label: String) -> void:
		times.append("%s %d" % [label, Time.get_ticks_msec() - t0[0]])
		t0[0] = Time.get_ticks_msec()
	_campfire()
	if extras:
		await _tell(0.0, "Raising old walls")
		ForestSettlement.new(self).build()
		await _tell(0.05)
		ForestLocations.new(self).build()
		ForestLandmarks.new(self).build()
		await _tell(0.1)
		ForestWildSites.new(self).build()
		ForestLocations.new(self).build_north()
		ForestLocations.new(self).build_late()
	await _bake_cover_grid()
	lap.call("built")
	await _tell(0.24, "Growing the forest")
	_rocks()
	lap.call("rocks")
	_old_trees()
	await _tell(0.28)
	_forest()
	_meadows()
	lap.call("forest")
	await _tell(0.4)
	_undergrowth()
	await _tell(0.45)
	_deadwood()
	_windfall()
	_pond_shore()
	_stream_banks()
	_path_details()
	lap.call("under")
	if extras:
		ForestSettlement.new(self).details()
	_gatherables()
	lap.call("gather")
	if extras:
		await _tell(0.46, "Letting the blight in")
		ForestBlight.new(self).build()
		lap.call("blight")
	await _tell(0.48, "Sowing the grass")
	await _ground_cover()
	lap.call("cover")
	if extras:
		_open_ground()
		_move_roads()
		StationYard.new(self).build()
	await _tell(0.84, "Treading the paths")
	terrain.tread_paths()
	terrain.tread_streams()
	await _on_all_cores(terrain.paint_row, ForestTerrain.SPLAT_ROWS, 0.86, 1.0)
	lap.call("splat")
	if OS.is_debug_build() and OS.get_cmdline_user_args().has("--timings"):
		print("Scatter ms: ", ", ".join(times))


func _campfire() -> void:
	var c: Vector2 = terrain.CLEARING_C + Vector2(1.5, 1.0)
	for i: int in 9:
		var a: float = TAU * i / 9.0
		place(_pick("stones"), c.x + cos(a) * 0.9, c.y + sin(a) * 0.9, 0.55, 1.0, 0.05)
	for i: int in 3:
		var a: float = TAU * i / 3.0 + 0.4
		place(_pick("branch"), c.x + cos(a) * 0.25, c.y + sin(a) * 0.25, 0.45, 0.0, 0.0, a)
	place("log_02", c.x + 2.6, c.y - 0.4, 0.5, 1.0, 0.05, PI * 0.5)
	place("log_04", c.x - 2.3, c.y + 1.2, 0.5, 1.0, 0.05, 0.3)
	_reserve(c.x, c.y, 3.4)
	_reserve(c.x, c.y, 4.0, "under")
	obstacles.append(Vector3(c.x, c.y, 1.1))
	terrain.paint(c, 3.2, terrain.CH_DIRT, 0.9, 0.3)
	terrain.paint(c, 1.4, terrain.CH_GRAVEL, 0.8, 0.5)


## A rock and what gathers at its foot.
func _rock(fam: String, x: float, z: float, scale: float) -> void:
	var name: String = _pick(fam)
	var ref: Array = place(name, x, z, scale, 0.6, 0.15 * scale)
	var r: float = {"boulder": 1.0, "boulder_large": 1.8, "rock_tall": 1.1, "rock_cluster": 2.2}.get(fam, 1.0) * scale
	_reserve(x, z, r * 0.8)
	_reserve(x, z, r, "under")
	if r > 0.5:
		obstacles.append(Vector3(x, z, r * 0.75))
	_harvestable(ref, x, z, obstacles.size() - 1 if r > 0.5 else -1)
	terrain.paint(Vector2(x, z), r * 1.6, terrain.CH_MOSS, 0.8, 0.45)
	for k: int in rng.randi_range(1, 3):
		var a: float = rng.randf() * TAU
		var q: Vector2 = Vector2(x, z) + Vector2.from_angle(a) * r * rng.randf_range(1.0, 1.5)
		if rng.randf() < 0.45:
			place(_pick("stones"), q.x, q.y, rng.randf_range(0.7, 1.1), 1.0, 0.02)
		elif rng.randf() < 0.5 and _free(q.x, q.y, 0.6, ["under"]):
			place(_pick("fern"), q.x, q.y, rng.randf_range(0.6, 0.9), 0.5)
			_reserve(q.x, q.y, 0.7, "under")
		else:
			place(_pick("grass_tall"), q.x, q.y, rng.randf_range(0.9, 1.3), 0.8)


## The plateau rim: big rocks walked round the cliff line, at the top edge
## and at the foot, so the cliff reads as broken granite, not a smooth wall.
func _cliff_rocks() -> void:
	var a: float = 0.0
	while a < TAU:
		var dir: Vector2 = Vector2.from_angle(a)
		var rim: float = -1.0
		var r: float = terrain.PLATEAU_R - 12.0
		while r < terrain.PLATEAU_R + 14.0:
			if terrain.plateau_mask(terrain.PLATEAU_C + dir * r) < 0.5:
				rim = r
				break
			r += 0.4
		if rim > 0.0:
			for k: int in 3:
				var off: float = [-2.6, -0.4, 1.8][k] + rng.randf_range(-0.6, 0.6)
				var p: Vector2 = terrain.PLATEAU_C + dir.rotated(rng.randf_range(-0.03, 0.03)) * (rim + off)
				if not _inside(p.x, p.y, 2.0) or rng.randf() < 0.15 or terrain.ramp_weight(p) > 0.0:
					continue
				var fam: String = "rock_tall" if (k == 1 and rng.randf() < 0.5) else "boulder_large"
				var sc: float = rng.randf_range(1.4, 2.4) if k != 2 else rng.randf_range(0.9, 1.6)
				place(_pick(fam), p.x, p.y, sc, 0.0, 0.6 * sc)
				_reserve(p.x, p.y, 1.6 * sc)
				_reserve(p.x, p.y, 2.0 * sc, "under")
				obstacles.append(Vector3(p.x, p.y, 1.3 * sc))
				terrain.paint(p, 3.0 * sc, terrain.CH_GRAVEL, 0.7, 0.4)
				if k == 2 and rng.randf() < 0.6:
					var q: Vector2 = p + dir * rng.randf_range(1.5, 3.5)
					place(_pick(["stones", "boulder"][rng.randi() % 2]), q.x, q.y, rng.randf_range(0.6, 1.0), 0.8, 0.1)
		a += 3.2 / terrain.PLATEAU_R


func _rocks() -> void:
	_cliff_rocks()
	# Cliff: big boulders along the plateau rim and scree below it.
	var placed: int = 0
	for i: int in int(20000 * AREA):
		var x: float = rng.randf_range(-terrain.WIDE + 2.0, terrain.WIDE - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.BOTTOM - 2.0)
		var s: float = terrain.slope(x, z)
		if s < 0.22 or not _inside(x, z, 2.0) or terrain.place_mask(Vector2(x, z)) > 0.5 or terrain.ramp_weight(Vector2(x, z)) > 0.0:
			continue
		if not _free(x, z, 1.4):
			continue
		var roll: float = rng.randf()
		if s > 0.4:
			_rock("boulder_large" if roll < 0.55 else "rock_tall", x, z, rng.randf_range(1.2, 2.2))
		else:
			_rock("boulder" if roll < 0.6 else "rock_cluster", x, z, rng.randf_range(0.8, 1.4))
		placed += 1
		if placed > 275 * AREA:
			break
	# Scattered groups across the forest and on the plateau.
	for i: int in int(160 * AREA):
		var x: float = rng.randf_range(-terrain.WIDE + 4.0, terrain.WIDE - 4.0)
		var z: float = rng.randf_range(-terrain.HALF + 4.0, terrain.BOTTOM - 4.0)
		var p: Vector2 = Vector2(x, z)
		if terrain.path_dist(p) < 4.0 or terrain.pond_dist(p) < 1.4 or p.distance_to(terrain.CLEARING_C) < 9.0 \
				or terrain.place_mask(p) > 0.0:
			continue
		if not _free(x, z, 3.0):
			continue
		var roll: float = rng.randf()
		_rock("rock_cluster" if roll < 0.3 else ("boulder_large" if roll < 0.55 else "boulder"), x, z, rng.randf_range(0.9, 1.4))
		for k: int in rng.randi_range(0, 3):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2.5, 5.0)
			if _free(q.x, q.y, 1.0) and _inside(q.x, q.y):
				_rock("boulder", q.x, q.y, rng.randf_range(0.6, 1.0))
	for i: int in int(360 * AREA):
		var x: float = rng.randf_range(-terrain.WIDE + 2.0, terrain.WIDE - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.BOTTOM - 2.0)
		if terrain.pond_dist(Vector2(x, z)) < 1.2 or terrain.path_dist(Vector2(x, z)) < 2.0 \
				or terrain.place_mask(Vector2(x, z)) > 0.3 or not _free(x, z, 0.8):
			continue
		var fam: String = ["mossy_stone", "slab", "boulder"][rng.randi() % 3]
		if fam == "boulder":
			_rock(fam, x, z, rng.randf_range(0.5, 0.8))
		else:
			place(_pick(fam), x, z, rng.randf_range(0.8, 1.2), 1.0, 0.05)
			_reserve(x, z, 0.6)


func _forest() -> void:
	var step: float = 1.5
	var z: float = -terrain.HALF + 2.0
	while z < terrain.BOTTOM - 2.0:
		var x: float = -terrain.WIDE + 2.0
		while x < terrain.WIDE - 2.0:
			var px: float = x + rng.randf_range(-1.0, 1.0)
			var pz: float = z + rng.randf_range(-1.0, 1.0)
			x += step
			var d: float = _cover_at(px, pz)
			if d < 0.04 or rng.randf() > minf(1.0, d * 1.1):
				continue
			var taint: float = terrain.taint(Vector2(px, pz))
			if taint > 0.0 and rng.randf() < taint:
				continue  # left to ForestBlight
			var pick: Array = tree_for(px, pz)
			var fam: String = pick[0]
			var spacing: float = float(pick[1]) * lerpf(0.85, 0.52, d)
			if not _free(px, pz, spacing, ["tree"]) or not _free(px, pz, 0.8) or terrain.place_mask(Vector2(px, pz)) > 0.5:
				continue  # (the cover grid is coarse: at the edge of a place it still says "forest")
			_tree(fam, px, pz, spacing, float(pick[2]) if pick.size() > 2 else -1.0)
		z += step
	# A few big lone trees in the clearing and on the hill.
	for i: int in 3:
		var p: Vector2 = terrain.CLEARING_C + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(7.0, 11.0)
		if terrain.path_dist(p) > 3.5 and _free(p.x, p.y, 4.0, ["tree", "solid"]):
			_tree("oak", p.x, p.y, 5.0, 1.15)


## The rare giants first, the forest grows round them: every "tree" harvestable that says how many there are
## (patches_per_hectare) and how far out (min_spawn_distance). Drawn from a stream of their own.
func _old_trees() -> void:
	var own: RandomNumberGenerator = RandomNumberGenerator.new()
	own.seed = srng.seed + 777
	for def: HarvestableDefinition in HarvestableDefinition.load_all():
		if def.kind != "tree" or def.patches_per_hectare <= 0.0 or def.families_3d.is_empty():
			continue
		var wanted: int = roundi(def.patches_per_hectare * terrain.SIZE * (terrain.HALF + terrain.BOTTOM) / 10000.0)
		for i: int in wanted * 30:
			if wanted <= 0:
				break
			var p: Vector2 = Vector2(own.randf_range(-terrain.WIDE + 8.0, terrain.WIDE - 8.0), own.randf_range(-terrain.HALF + 8.0, terrain.BOTTOM - 8.0))
			if not _gather_spot(def, p, true) or density(p.x, p.y) < 0.4 or terrain.path_dist(p) < 5.0 or terrain.slope(p.x, p.y) > 0.14 \
					or not _free(p.x, p.y, 7.0, ["tree"]) or not _free(p.x, p.y, 2.0):
				continue
			_old_tree(def, p, own)
			wanted -= 1


func _old_tree(def: HarvestableDefinition, p: Vector2, own: RandomNumberGenerator) -> void:
	var names: Array = families[def.families_3d[0]]
	var scale: float = own.randf_range(def.scale_min, def.scale_max)
	var ref: Array = place(names[own.randi() % names.size()], p.x, p.y, scale, 0.0, 0.12, own.randf() * TAU)
	_reserve(p.x, p.y, 5.5, "tree")
	_reserve(p.x, p.y, 1.6)
	trees.append(Vector3(p.x, p.y, 5.0 * scale))
	obstacles.append(Vector3(p.x, p.y, def.solid_radius * scale))
	_harvestable(ref, p.x, p.y, obstacles.size() - 1)
	terrain.paint(p, 6.0 * scale, terrain.CH_FLOOR, 0.75, 0.5)
	terrain.paint(p, 2.4 * scale, terrain.CH_MOSS, 0.8, 0.4)


## Lone broad trees out in the meadows, a fallen log or a boulder now and then.
func _meadows() -> void:
	for o: Vector3 in terrain.openings:
		var c: Vector2 = Vector2(o.x, o.y)
		var n: int = 1 if o.z < 10.0 else rng.randi_range(2, 3)
		for k: int in n:
			for t: int in 20:
				var p: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, o.z * 0.75)
				if terrain.path_dist(p) < 4.0 or terrain.slope(p.x, p.y) > 0.15 or terrain.place_mask(p) > 0.5 or not _free(p.x, p.y, 6.0, ["tree", "solid"]):
					continue
				var oak: bool = rng.randf() < 0.65
				_tree("oak" if oak else "birch", p.x, p.y, 6.0, rng.randf_range(1.05, 1.3) if oak else 1.1)
				break
		var q: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(o.z * 0.3, o.z * 0.8)
		if _free(q.x, q.y, 2.0) and terrain.path_dist(q) > 3.0:
			if rng.randf() < 0.5:
				place(_pick("log"), q.x, q.y, 1.0, 1.0, 0.08)
			else:
				_rock("boulder", q.x, q.y, rng.randf_range(0.8, 1.2))


func _tree(fam: String, x: float, z: float, spacing: float, scale: float = -1.0) -> void:
	var sc: float = rng.randf_range(0.85, 1.12) if scale < 0.0 else scale
	var ref: Array = place(_pick(fam), x, z, sc, 0.0, 0.1)
	_reserve(x, z, spacing, "tree")
	_reserve(x, z, 0.7)
	var crown: float = {"oak": 4.5, "beech": 4.0, "autumn": 4.0, "spruce": 3.0, "fir": 3.0,
		"pine": 3.0, "birch": 2.4, "twisted": 2.5, "snag": 0.8, "blightwood": 4.2, "blight_snag": 1.2}.get(fam, 3.0) * sc
	trees.append(Vector3(x, z, crown))
	var trunk: float = {"oak": 0.55, "beech": 0.5, "autumn": 0.5, "spruce": 0.42, "fir": 0.42,
		"pine": 0.38, "birch": 0.3, "twisted": 0.4, "snag": 0.38, "blightwood": 0.8, "blight_snag": 0.55}.get(fam, 0.4) * sc
	obstacles.append(Vector3(x, z, trunk))
	_harvestable(ref, x, z, obstacles.size() - 1)
	var conifer: bool = fam in ["spruce", "fir", "pine"]
	terrain.paint(Vector2(x, z), crown * 1.1, terrain.CH_FLOOR, 0.85 if conifer else 0.65, 0.5)
	if fam in ["oak", "beech", "autumn", "spruce"] and rng.randf() < 0.4:
		place(_pick("roots"), x + rng.randf_range(-0.2, 0.2), z + rng.randf_range(-0.2, 0.2), sc * 0.9, 0.5, 0.05)
	if rng.randf() < 0.1:
		var a: float = rng.randf() * TAU
		var mx: float = x + cos(a) * rng.randf_range(0.8, 1.6)
		var mz: float = z + sin(a) * rng.randf_range(0.8, 1.6)
		var name: String = _pick("mushrooms")
		place(name, mx, mz, rng.randf_range(0.9, 1.3), 0.8)
		if name == "mushrooms_04":
			glow_spots.append(Vector3(mx, terrain.height(mx, mz) + 0.3, mz))


func _bush_for(reg: String) -> String:
	var roll: float = rng.randf()
	match reg:
		"plateau":
			return _pick(["juniper", "fern", "sapling_conifer", "dead_bush"][rng.randi() % 4])
		"hill":
			return _pick(["juniper", "bush", "dead_bush", "sapling_conifer"][rng.randi() % 4])
		"wet":
			return _pick("fern") if roll < 0.55 else _pick(["bush", "sapling"][rng.randi() % 2])
		"autumn":
			return _pick(["bush", "berry_bush", "sapling"][rng.randi() % 3]) if roll < 0.5 else _pick("fern")
		"blight", "blightwood":
			return _pick(["dead_bush", "dead_bush", "fern", "stump_broken"][rng.randi() % 4])
		"mire":
			return _pick(["fern", "dead_bush", "reeds", "bush"][rng.randi() % 4])
		"wolfwood":
			return _pick(["fern", "juniper", "sapling_conifer", "dead_bush"][rng.randi() % 4])
		"pinewood":
			return _pick(["juniper", "sapling_conifer", "juniper", "dead_bush"][rng.randi() % 4])
		"fernwood":
			return _pick("fern") if roll < 0.85 else _pick("bush")
		"deadfall":
			return _pick(["sapling", "sapling", "berry_bush", "dead_bush", "stump_broken"][rng.randi() % 5])
		"darkspruce":
			return _pick(["fern", "dead_bush", "mossy_stone", "sapling_conifer"][rng.randi() % 4])
	if roll < 0.5:
		return _pick("fern")
	if roll < 0.62:
		return _pick(["sapling", "sapling_conifer"][rng.randi() % 2])
	return _pick(["bush", "berry_bush"][rng.randi() % 2]) if roll < 0.93 else _pick("dead_bush")


func _undergrowth() -> void:
	for t: Vector3 in trees:
		if rng.randf() > 0.8:
			continue
		var reg: String = region(t.x, t.y)
		for k: int in rng.randi_range(2, 5):
			var q: Vector2 = Vector2(t.x, t.y) + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.2, t.z * 1.2)
			if not _inside(q.x, q.y) or terrain.path_dist(q) < 2.2 or terrain.slope(q.x, q.y) > 0.3:
				continue
			if not _free(q.x, q.y, 0.9, ["solid", "under"]):
				continue
			var name: String = _bush_for(reg)
			place(name, q.x, q.y, rng.randf_range(0.8, 1.2), 0.4)
			_reserve(q.x, q.y, 1.0, "under")
	# Thickets at the forest edge round the clearing and along the path.
	for i: int in int(5600 * AREA):
		var x: float = rng.randf_range(-terrain.WIDE + 2.0, terrain.WIDE - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.BOTTOM - 2.0)
		var p: Vector2 = Vector2(x, z)
		var cd: float = p.distance_to(terrain.CLEARING_C) / terrain.CLEARING_R
		var pd: float = terrain.path_dist(p)
		var om: float = terrain.opening_mask(p)
		var edge: bool = (cd > 0.95 and cd < 1.5) or (pd > 2.6 and pd < 5.0) or (om > 0.08 and om < 0.45)
		if terrain.place_mask(p) > 0.5:
			continue
		if not edge or terrain.pond_dist(p) < 1.3 or not _free(x, z, 1.0, ["solid", "under"]):
			continue
		place(_bush_for(region(x, z)), x, z, rng.randf_range(0.8, 1.2), 0.4)
		_reserve(x, z, 1.1, "under")


func _deadwood() -> void:
	for i: int in int(160 * AREA):
		var x: float = rng.randf_range(-terrain.WIDE + 4.0, terrain.WIDE - 4.0)
		var z: float = rng.randf_range(-terrain.HALF + 4.0, terrain.BOTTOM - 4.0)
		if density(x, z) < 0.3 or not _free(x, z, 2.5, ["solid", "under"]):
			continue
		var is_log: bool = rng.randf() < 0.6
		var name: String = _pick("log") if is_log else _pick(["stump", "stump_broken"][rng.randi() % 2])
		var ref: Array = place(name, x, z, rng.randf_range(0.9, 1.1), 1.0 if is_log else 0.3, 0.08)
		_reserve(x, z, 2.0 if is_log else 0.8)
		obstacles.append(Vector3(x, z, 0.7 if is_log else 0.55))
		_harvestable(ref, x, z, obstacles.size() - 1)
		terrain.paint(Vector2(x, z), 3.2 if is_log else 2.0, terrain.CH_MOSS, 0.7, 0.4)
		if rng.randf() < 0.5:
			var mx: float = x + rng.randf_range(-1.5, 1.5)
			var mz: float = z + rng.randf_range(0.6, 1.2)
			var m: String = _pick("mushrooms")
			place(m, mx, mz, rng.randf_range(1.0, 1.4), 0.8)
			if m == "mushrooms_04":
				glow_spots.append(Vector3(mx, terrain.height(mx, mz) + 0.3, mz))
		for k: int in rng.randi_range(1, 3):
			place(_pick(["fern", "grass_tall", "clover"][rng.randi() % 3]), x + rng.randf_range(-2, 2),
				z + rng.randf_range(-2, 2), rng.randf_range(0.7, 1.1), 0.7)
	for i: int in int(260 * AREA):
		var x: float = rng.randf_range(-terrain.WIDE + 2.0, terrain.WIDE - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.BOTTOM - 2.0)
		if density(x, z) < 0.2 or not _free(x, z, 0.3):
			continue
		place(_pick("branch"), x, z, rng.randf_range(0.8, 1.2), 1.0, 0.02)
	# Teal glowing mushrooms in the darkest damp spots (the forest's own light).
	for i: int in int(400 * AREA):
		if glow_spots.size() >= 16 * AREA:
			break
		var x: float = rng.randf_range(-terrain.WIDE + 10.0, terrain.WIDE - 10.0)
		var z: float = rng.randf_range(-terrain.HALF + 10.0, terrain.BOTTOM - 10.0)
		if density(x, z) < 0.6 or not _free(x, z, 0.5):
			continue
		place("mushrooms_04", x, z, rng.randf_range(1.2, 1.6), 0.8)
		glow_spots.append(Vector3(x, terrain.height(x, z) + 0.3, z))


## The storm's work in the windfall woods: trunks thrown down across each other, root plates, broken stumps.
func _windfall() -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = rng.seed + 4411
	var fell: float = r.randf() * TAU  # the storm came from one side
	for wood: Dictionary in WorldPlaces.WOODS:
		if wood["kind"] != "deadfall":
			continue
		var c: Vector2 = wood["at"]
		var rad: float = wood["radius"]
		for i: int in int(rad * 3.2):
			var p: Vector2 = c + Vector2.from_angle(r.randf() * TAU) * sqrt(r.randf()) * rad
			if region(p.x, p.y) != "deadfall" or terrain.path_dist(p) < 3.0 or terrain.place_mask(p) > 0.1 \
					or terrain.pond_dist(p) < 1.6 or not _free(p.x, p.y, 2.2, ["solid"]):
				continue
			var roll: float = r.randf()
			var yaw: float = fposmod(fell + r.randf_range(-0.5, 0.5), TAU)
			if roll < 0.55:
				var sc: float = r.randf_range(1.0, 1.5)
				var ref: Array = place(_pick(["log", "giant_log"][0 if r.randf() < 0.85 else 1]), p.x, p.y, sc, 1.0, 0.1, yaw)
				_reserve(p.x, p.y, 2.2 * sc)
				obstacles.append(Vector3(p.x, p.y, 0.7 * sc))
				_harvestable(ref, p.x, p.y, obstacles.size() - 1)
				terrain.paint(p, 3.4, terrain.CH_MOSS, 0.6, 0.4)
			elif roll < 0.75:
				place(_pick("roots"), p.x, p.y, r.randf_range(1.1, 1.5), 1.0, 0.0, fposmod(yaw + PI * 0.5, TAU))
				_reserve(p.x, p.y, 1.4)
				obstacles.append(Vector3(p.x, p.y, 0.9))
			else:
				var ref: Array = place(_pick(["stump_broken", "stump"][r.randi() % 2]), p.x, p.y, r.randf_range(1.0, 1.3), 0.3, 0.06, yaw)
				_reserve(p.x, p.y, 0.9)
				obstacles.append(Vector3(p.x, p.y, 0.55))
				_harvestable(ref, p.x, p.y, obstacles.size() - 1)
	# Black spruce: moss, glowing caps and fallen needles in the dark.
	for wood: Dictionary in WorldPlaces.WOODS:
		if wood["kind"] != "darkspruce":
			continue
		var c: Vector2 = wood["at"]
		var rad: float = wood["radius"]
		for i: int in int(rad * 1.2):
			var p: Vector2 = c + Vector2.from_angle(r.randf() * TAU) * sqrt(r.randf()) * rad
			if region(p.x, p.y) != "darkspruce" or not _free(p.x, p.y, 0.6):
				continue
			terrain.paint(p, r.randf_range(2.5, 5.0), terrain.CH_MOSS, 0.9, 0.4)
			if r.randf() < 0.3:
				place(_pick("mossy_stone"), p.x, p.y, r.randf_range(0.9, 1.5), 1.0, 0.05, r.randf() * TAU)
			elif r.randf() < 0.25:
				place("mushrooms_04", p.x, p.y, r.randf_range(1.1, 1.5), 0.8)
				glow_spots.append(Vector3(p.x, terrain.height(p.x, p.y) + 0.3, p.y))


## Along the brooks: reeds and docks on the banks, stones in the water, ferns, alders' young; stepping stones at the fords.
func _stream_banks() -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = rng.seed + 9917
	for bed: PackedVector2Array in terrain.streams:
		for i: int in range(1, bed.size() - 1):
			var dir: Vector2 = (bed[i + 1] - bed[i - 1]).normalized()
			var side: Vector2 = dir.orthogonal()
			for k: int in 2:
				var off: float = r.randf_range(1.6, 3.4) * (1.0 if k == 0 else -1.0)
				var p: Vector2 = bed[i] + side * off + dir * r.randf_range(-0.9, 0.9)
				if terrain.path_dist(p) < 2.0 or terrain.place_mask(p) > 0.2 or not _inside(p.x, p.y):
					continue
				var roll: float = r.randf()
				if roll < 0.4:
					place(_pick(["reeds", "grass_tall", "dock"][r.randi() % 3]), p.x, p.y, r.randf_range(0.9, 1.4), 0.6)
				elif roll < 0.55 and _free(p.x, p.y, 0.8, ["under"]):
					place(_pick("fern"), p.x, p.y, r.randf_range(0.8, 1.1), 0.5)
					_reserve(p.x, p.y, 0.8, "under")
				elif roll < 0.68:
					place(_pick(["stones", "mossy_stone"][r.randi() % 2]), p.x, p.y, r.randf_range(0.8, 1.3), 1.0, 0.05, r.randf() * TAU)
			if r.randf() < 0.22 and terrain.path_dist(bed[i]) > 3.0:  # a stone in the water
				var q: Vector2 = bed[i] + side * r.randf_range(-0.8, 0.8)
				place(_pick("stones"), q.x, q.y, r.randf_range(0.7, 1.1), 1.0, 0.0, r.randf() * TAU)
	for f: Vector2 in terrain.fords:
		for k: int in range(-2, 3):
			var bed_dir: Vector2 = _bed_direction(f)
			var q: Vector2 = f + bed_dir.orthogonal() * k * 0.85 + bed_dir * r.randf_range(-0.15, 0.15)
			place(_pick("slab"), q.x, q.y, r.randf_range(0.45, 0.6), 0.0, 0.0, r.randf() * TAU)


func _bed_direction(p: Vector2) -> Vector2:
	var best: float = 1e9
	var dir: Vector2 = Vector2.RIGHT
	for bed: PackedVector2Array in terrain.streams:
		for i: int in bed.size() - 1:
			var d: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, bed[i], bed[i + 1]))
			if d < best:
				best = d
				dir = (bed[i + 1] - bed[i]).normalized()
	return dir


func _pond_shore() -> void:
	for pond: Dictionary in WorldPlaces.PONDS:
		var c: Vector2 = pond["at"]
		var r: Vector2 = pond["size"]
		for i: int in int(7.0 * (r.x + r.y)):
			var p: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * r * rng.randf_range(0.95, 1.35)
			var roll: float = rng.randf()
			if roll < 0.55:
				place(_pick(["grass_tall", "dock"][rng.randi() % 2]), p.x, p.y, rng.randf_range(1.0, 1.5), 0.6)
			elif roll < 0.75:
				place(_pick(["stones", "mossy_stone"][rng.randi() % 2]), p.x, p.y, rng.randf_range(0.8, 1.2), 1.0, 0.05)
			elif roll < 0.85 and _free(p.x, p.y, 1.0, ["under"]):
				place(_pick("fern"), p.x, p.y, rng.randf_range(0.7, 1.0), 0.5)
				_reserve(p.x, p.y, 1.0, "under")


func _path_details() -> void:
	for path: PackedVector2Array in terrain.paths.slice(0, WorldPlaces.PATHS.size()):
		for i: int in path.size() - 1:
			var a: Vector2 = path[i]
			var b: Vector2 = path[i + 1]
			var n: Vector2 = (b - a).orthogonal().normalized()
			var t: float = 0.0
			while t < 1.0:
				var on: Vector2 = a.lerp(b, t)
				var roll: float = rng.randf()
				if roll < 0.25:
					var p: Vector2 = on + n * rng.randf_range(-1.4, 1.4)
					place(_pick("stones"), p.x, p.y, rng.randf_range(0.5, 0.9), 1.0, 0.03)
				elif roll < 0.33 and density(on.x + n.x * 6.0, on.y + n.y * 6.0) > 0.3:
					var p: Vector2 = on + n * rng.randf_range(-0.8, 0.8)
					place(_pick("roots"), p.x, p.y, rng.randf_range(0.7, 1.0), 0.8, 0.05)
				for side: float in [-1.0, 1.0]:
					if rng.randf() < 0.85:
						var p: Vector2 = on + n * side * rng.randf_range(1.8, 2.8)
						place(_pick(["grass_tall", "grass"][rng.randi() % 2]), p.x, p.y, rng.randf_range(0.9, 1.3), 0.8)
				t += 1.2 / a.distance_to(b)


## Density and region on a COVER_STEP grid (ground cover asks ~200,000 times).
var _cover_density: PackedFloat32Array
var _cover_region: PackedStringArray
var _cover_res: int = 0
var _cover_rows: int = 0


func _bake_cover_grid() -> void:
	_cover_res = int(terrain.SIZE / COVER_STEP) + 1
	_cover_rows = int(terrain.DEEP / COVER_STEP) + 1
	_cover_density.resize(_cover_rows * _cover_res)
	_cover_region.resize(_cover_rows * _cover_res)
	await _on_all_cores(_cover_row, _cover_rows, 0.18, 0.24)


func _cover_row(z: int) -> void:
	for x: int in _cover_res:
		var wx: float = -terrain.WIDE + x * COVER_STEP
		var wz: float = -terrain.TOP + z * COVER_STEP
		_cover_density[z * _cover_res + x] = density(wx, wz)
		_cover_region[z * _cover_res + x] = region(wx, wz)


func _cover_at(x: float, z: float) -> float:
	var fx: float = clampf((x + terrain.WIDE) / COVER_STEP, 0.0, _cover_res - 1.001)
	var fz: float = clampf((z + terrain.TOP) / COVER_STEP, 0.0, _cover_rows - 1.001)
	var ix: int = int(fx)
	var iz: int = int(fz)
	var k: int = iz * _cover_res + ix
	return lerpf(lerpf(_cover_density[k], _cover_density[k + 1], fx - ix),
		lerpf(_cover_density[k + _cover_res], _cover_density[k + _cover_res + 1], fx - ix), fz - iz)


func _region_at(x: float, z: float) -> String:
	var ix: int = clampi(int(round((x + terrain.WIDE) / COVER_STEP)), 0, _cover_res - 1)
	var iz: int = clampi(int(round((z + terrain.TOP) / COVER_STEP)), 0, _cover_rows - 1)
	return _cover_region[iz * _cover_res + ix]


## Grass thick where the sun reaches, forest floor plants under the trees. Strips one
## chunk deep are sown on all cores, each from its own random stream, then put together.
## Inside one of the mines (WorldPlaces "late"), whose ground is worked bare.
static func _in_mine(p: Vector2) -> bool:
	var id: String = WorldPlaces.at(p, -1.0, true)
	return id != "" and WorldPlaces.PLACES[id].get("late", false)


func _ground_cover() -> void:
	var strips: int = ceili(terrain.BOTTOM / CHUNK) - floori(-terrain.TOP / CHUNK)
	_strips.resize(strips)
	await _on_all_cores(_sow_strip, strips, 0.48, 0.82)
	for strip: Dictionary in _strips:
		for name: String in strip:
			if not buckets.has(name):
				buckets[name] = {}
			var b: Dictionary = buckets[name]
			var n: int = 0
			for c: Vector2i in strip[name]:
				var sown: Array = strip[name][c]
				n += sown.size()
				if b.has(c):
					(b[c] as Array).append_array(sown)
				else:
					b[c] = sown
			var fam: String = name.substr(0, name.rfind("_"))
			counts[fam] = counts.get(fam, 0) + n
	_strips.clear()
	_flower_drifts()


var _strips: Array[Dictionary] = []


func _sow_strip(k: int) -> void:
	var arena: Vector2 = WorldPlaces.centre("guardian_hollow")
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	var first: int = floori(-terrain.TOP / CHUNK) + k
	r.seed = srng.seed + 1000 + first - floori(-terrain.HALF / CHUNK)  # the old square keeps its grass
	var out: Dictionary = {}
	var step: float = 0.55
	var z: float = maxf(first * CHUNK, -terrain.TOP + 1.0) + 0.05
	var z_end: float = minf((first + 1) * CHUNK, terrain.BOTTOM - 1.0)
	while z < z_end:
		var x: float = -terrain.WIDE + 1.0
		while x < terrain.WIDE - 1.0:
			var px: float = x + r.randf_range(-0.3, 0.3)
			var pz: float = clampf(z + r.randf_range(-0.3, 0.3), first * CHUNK, (first + 1) * CHUNK - 0.001)
			x += step
			var shade: float = _cover_at(px, pz)
			if r.randf() > lerpf(0.85, 0.06, shade):
				continue
			var p: Vector2 = Vector2(px, pz)
			if terrain.path_dist(p) < 1.3 or terrain.pond_dist(p) < 1.05 or terrain.slope(px, pz) > 0.35:
				continue
			if terrain.place_mask(p) > 0.6 and r.randf() < (0.94 if _in_mine(p) else 0.7):
				continue  # trampled ground in the camps and ruins; the mines are worked bare
			if p.distance_squared_to(arena) < 196.0 and r.randf() < 0.85:
				continue  # the Guardian's floor
			if not _free(px, pz, 0.15):
				continue
			var fam: String = _cover_family(_region_at(px, pz), shade, r)
			if fam == "":
				continue
			var names: Array = families[fam]
			var name: String = names[r.randi() % names.size()]
			# Grass clumps a bit bigger than the kit's (they read from the game camera).
			var scale: float = r.randf_range(0.85, 1.35) * (1.6 if fam.begins_with("grass") else 1.0)
			var basis: Basis = Basis(Vector3.UP, r.randf() * TAU)
			var n: Vector3 = Vector3.UP.lerp(terrain.normal(px, pz), 0.8).normalized()
			var axis: Vector3 = Vector3.UP.cross(n)
			if axis.length() > 0.001:
				basis = Basis(axis.normalized(), Vector3.UP.angle_to(n)) * basis
			if not out.has(name):
				out[name] = {}
			var c: Vector2i = _cell(px, pz, CHUNK)
			if not out[name].has(c):
				out[name][c] = []
			(out[name][c] as Array).append(Transform3D(basis.scaled(Vector3.ONE * scale), Vector3(px, terrain.height(px, pz), pz)))
		z += step
	_strips[k] = out


func _cover_family(reg: String, shade: float, r: RandomNumberGenerator) -> String:
	var roll: float = r.randf()
	if reg == "blightwood":
		return "" if roll < 0.62 else ("grass_dry" if roll < 0.86 else ("fern" if roll < 0.9 else ("stones" if roll < 0.985 else "blight_caps")))
	if reg == "blight":
		return "" if roll < 0.55 else ("grass_dry" if roll < 0.9 else "stones")
	match reg:
		"pinewood":  # a floor of needles: dry tufts and bare ground
			return "" if roll < 0.5 else ("grass_dry" if roll < 0.9 else "stones")
		"fernwood":
			return "fern" if roll < 0.55 else ["clover", "grass", "ivy"][r.randi() % 3]
		"deadfall":
			return ["grass_tall", "grass_tall", "grass", "grass_dry"][r.randi() % 4] if roll < 0.9 else "flowers"
		"darkspruce":
			return "" if roll < 0.55 else (["ivy", "clover"][r.randi() % 2] if roll < 0.9 else "mushrooms")
	if shade > 0.55:
		return ["clover", "ivy", "grass", "fern"][r.randi() % 4] if roll < 0.8 else "dock"
	match reg:
		"hill", "plateau":
			return "grass_dry" if roll < 0.55 else ["grass", "grass_tall"][r.randi() % 2]
		"meadow":
			return ["grass_tall", "grass", "grass_tall", "grass_dry"][r.randi() % 4] if roll < 0.86 else ("flowers" if roll < 0.96 else "clover")
		"mire":
			return ["grass_tall", "dock", "grass_tall", "grass"][r.randi() % 4]
	return ["grass", "grass_tall", "grass"][r.randi() % 3] if roll < 0.93 else ["dock", "clover"][r.randi() % 2]


func _flower_drifts() -> void:
	# Drifts of flowers through the meadows.
	for o: Vector3 in terrain.openings:
		for i: int in int(o.z * 0.9):
			var p: Vector2 = Vector2(o.x, o.y) + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, o.z * 0.9)
			if terrain.path_dist(p) < 2.0:
				continue
			var kind: String = _pick("flowers")
			for k: int in rng.randi_range(6, 14):
				var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, 2.2)
				if _free(q.x, q.y, 0.15):
					place(kind, q.x, q.y, rng.randf_range(1.0, 1.4), 0.8)
	# Flower patches of one kind each, in the clearing and on the hill.
	for i: int in int(100 * AREA):
		var p: Vector2 = Vector2(rng.randf_range(-terrain.WIDE + 5.0, terrain.WIDE - 5.0), rng.randf_range(-terrain.HALF + 5.0, terrain.BOTTOM - 5.0))
		if density(p.x, p.y) > 0.35 or terrain.place_mask(p) > 0.3 or region(p.x, p.y) == "blight" or terrain.pond_dist(p) < 1.3 or terrain.path_dist(p) < 2.0:
			continue
		var kind: String = _pick("flowers")
		for k: int in rng.randi_range(5, 12):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, 2.5)
			place(kind, q.x, q.y, rng.randf_range(1.0, 1.4), 0.8)


# ---------------------------------------------------------------- gatherables

## Ores, herbs and things lying about, in patches where their definitions say they occur.
func _gatherables() -> void:
	for def: HarvestableDefinition in HarvestableDefinition.load_all():
		if not def.harvestable or def.families_3d.is_empty() or def.kind == "tree" or def.own_stream:
			continue
		for id: String in def.places:
			var c: Vector2 = WorldPlaces.centre(id) if WorldPlaces.PLACES.has(id) else terrain.ENCAMP_C
			var rad: float = WorldPlaces.PLACES[id]["radius"] if WorldPlaces.PLACES.has(id) else terrain.ENCAMP_R
			var made: int = 0
			for i: int in 60 * int(def.places[id]):
				if made >= int(def.places[id]):
					break
				var p: Vector2 = c + Vector2.from_angle(grng.randf() * TAU) * grng.randf_range(rad * 0.45, rad + 9.0)
				if _gather_spot(def, p, false) and _patch(def, p) > 0:
					made += 1
		var wanted: int = roundi(def.patches_per_hectare * terrain.SIZE * (terrain.HALF + terrain.BOTTOM) / 10000.0)
		for i: int in wanted * 40:
			if wanted <= 0:
				break
			var p: Vector2 = Vector2(grng.randf_range(-terrain.WIDE + 5.0, terrain.WIDE - 5.0),
				grng.randf_range(-terrain.HALF + 5.0, terrain.BOTTOM - 5.0))
			if _gather_spot(def, p, true) and _patch(def, p) > 0:
				wanted -= 1
	_home_supplies()
	_own_streams()
	_home_ores()
	_more_plants()


## Clearings made after the forest was laid out: [middle, m without trees, m of trodden ground]. What had grown there is
## taken away at the very end, so that nothing else moves (the Company's old camp, QuestDefinition.SPOTS).
const OPENED: Array[Array] = [[Vector2(-346.0, 184.0), 12.0, 5.0]]


func _open_ground() -> void:
	for o: Array in OPENED:
		var c: Vector2 = o[0]
		_clear(Rect2(c, Vector2.ZERO), func(p: Vector2) -> float: return p.distance_to(c), o[1], o[2])
		terrain.paint(c, float(o[2]) + 2.0, ForestTerrain.CH_DIRT, 0.8, 0.45)


## Takes away what grew within `wide` m (small plants: `narrow` m) by `far`, a distance from something that lies in `box`.
func _clear(box: Rect2, far: Callable, wide: float, narrow: float) -> void:
	var gone: Dictionary = {}
	for name: String in buckets:
		var reach: float = narrow if is_small(name.substr(0, name.rfind("_"))) else wide
		var low: Vector2i = _cell(box.position.x - reach, box.position.y - reach, CHUNK)
		var high: Vector2i = _cell(box.end.x + reach, box.end.y + reach, CHUNK)
		for x: int in range(low.x, high.x + 1):
			for y: int in range(low.y, high.y + 1):
				var all: Array = buckets[name].get(Vector2i(x, y), [])
				for i: int in all.size():
					var at: Vector3 = (all[i] as Transform3D).origin
					if far.call(Vector2(at.x, at.z)) < reach:
						all[i] = Transform3D(Basis().scaled(Vector3.ZERO), at)
						gone["%s|%s|%d" % [name, Vector2i(x, y), i]] = true
	harvest_refs = harvest_refs.filter(func(r: Dictionary) -> bool: return not gone.has("%s|%s|%d" % [r["name"], r["chunk"], r["index"]]))
	var near: Rect2 = box.grow(wide)
	for i: int in obstacles.size():
		var at: Vector2 = Vector2(obstacles[i].x, obstacles[i].y)
		if near.has_point(at) and far.call(at) < wide:
			obstacles[i].z = 0.0
	trees = trees.filter(func(tree: Vector3) -> bool: return not near.has_point(Vector2(tree.x, tree.y)) or far.call(Vector2(tree.x, tree.y)) >= wide)


## How far from a moved road's middle no tree or rock stands, and no small plant grows (m).
const ROAD_WIDE: float = 3.4
const ROAD_NARROW: float = 1.5


## Roads laid along another line in the finished forest (WorldPlaces.MOVED): their new stretch is cleared and trodden,
## grass grows over the old one, from a stream of its own.
func _move_roads() -> void:
	for which: Array in WorldPlaces.MOVED:
		var was: PackedVector2Array = terrain.paths[which[0]]
		var gone: PackedVector2Array = was.slice(was.find(which[1]), was.find(which[2]) + 1)
		var fresh: PackedVector2Array = PackedVector2Array([which[1]]) + PackedVector2Array(which[3]) + PackedVector2Array([which[2]])
		var box: Rect2 = Rect2(fresh[0], Vector2.ZERO)
		for p: Vector2 in fresh:
			box = box.expand(p)
		_clear(box, ForestTerrain.line_dist.bind(fresh), ROAD_WIDE, ROAD_NARROW)
		terrain.move_path(which[0], WorldPlaces.moved(which), fresh)
		var r: RandomNumberGenerator = RandomNumberGenerator.new()
		r.seed = _home_seed + 1511
		for i: int in gone.size() - 1:
			var side: Vector2 = (gone[i + 1] - gone[i]).orthogonal().normalized()
			for k: int in int(gone[i].distance_to(gone[i + 1]) * 2.6 / 0.3):  # as thick as _sow_strip
				var p: Vector2 = gone[i].lerp(gone[i + 1], r.randf()) + side * r.randf_range(-1.3, 1.3)
				var shade: float = _cover_at(p.x, p.y)
				if r.randf() > lerpf(0.85, 0.06, shade) or terrain.path_dist(p) < 1.5 or terrain.slope(p.x, p.y) > 0.35 or not _free(p.x, p.y, 0.15):
					continue
				var fam: String = _cover_family(_region_at(p.x, p.y), shade, r)
				if fam != "":
					var names: Array = families[fam]
					place(names[r.randi() % names.size()], p.x, p.y, r.randf_range(0.85, 1.35) * (1.6 if fam.begins_with("grass") else 1.0), 0.8, 0.0, r.randf() * TAU)


## Gatherables added later (HarvestableDefinition.own_stream), each from a stream of its own.
func _own_streams() -> void:
	var keep: int = grng.state
	var seed_was: int = grng.seed
	for def: HarvestableDefinition in HarvestableDefinition.load_all():
		if not def.own_stream or not def.harvestable or def.families_3d.is_empty():
			continue
		grng.seed = _home_seed + hash(def.id)
		var wanted: int = roundi(def.patches_per_hectare * terrain.SIZE * (terrain.HALF + terrain.BOTTOM) / 10000.0)
		for i: int in wanted * 40:
			if wanted <= 0:
				break
			var p: Vector2 = Vector2(grng.randf_range(-terrain.WIDE + 5.0, terrain.WIDE - 5.0),
				grng.randf_range(-terrain.HALF + 5.0, terrain.BOTTOM - 5.0))
			if _gather_spot(def, p, true) and _patch(def, p) > 0:
				wanted -= 1
		var made: int = 0
		for i: int in def.home_patches * 40:  # and round the homestead's clearing
			if made >= def.home_patches:
				break
			var q: Vector2 = terrain.CLEARING_C + Vector2.from_angle(grng.randf() * TAU) * grng.randf_range(HOME_FROM + 6.0, HOME_TO)
			if _inside(q.x, q.y, 4.0) and terrain.pond_dist(q) > 2.0 and _patch(def, q) > 0:
				made += 1
	grng.seed = seed_was
	grng.state = keep


## Outcrops of ore within a walk of the homestead (the main story's Chapter I mines there first): HOME_ORES, between
## HOME_ORE_FROM and HOME_ORE_TO m from the clearing, clear of the built places, from a stream of their own.
const HOME_ORES: Dictionary[String, int] = {"ore_copper": 24, "ore_iron": 20, "ore_coal": 8}
const HOME_ORE_FROM: float = 28.0
const HOME_ORE_TO: float = 130.0


func _home_ores() -> void:
	var keep: int = grng.state
	var seed_was: int = grng.seed
	grng.seed = _home_seed + 977
	for id: String in HOME_ORES:
		var def: HarvestableDefinition = load("res://data/harvestables/%s.tres" % id) as HarvestableDefinition
		if def == null or def.families_3d.is_empty():
			continue
		var made: int = 0
		for i: int in HOME_ORES[id] * 60:
			if made >= HOME_ORES[id]:
				break
			var p: Vector2 = terrain.CLEARING_C + Vector2.from_angle(grng.randf() * TAU) * grng.randf_range(HOME_ORE_FROM, HOME_ORE_TO)
			if not _inside(p.x, p.y, 4.0) or terrain.place_mask(p) > 0.0 or terrain.pond_dist(p) < 2.0 \
					or p.distance_to(terrain.ENCAMP_C) < terrain.encamp_wall(p) + 12.0:
				continue
			var near_site: bool = false
			for s: Vector2 in sites.values():
				near_site = near_site or p.distance_to(s) < 22.0
			if not near_site and _patch(def, p) > 0:
				made += 1
	grng.seed = seed_was
	grng.state = keep


## More patches of what was too rare, added after everything so that the rest keeps its places: id: [in the wild wood,
## in the shade round the homestead (MORE_FROM to MORE_TO m from the clearing)].
const MORE: Dictionary[String, Array] = {"mooncap": [45, 10]}
const MORE_FROM: float = 18.0
const MORE_TO: float = 75.0
const MORE_SHADE: float = 0.3


func _more_plants() -> void:
	var keep: int = grng.state
	var seed_was: int = grng.seed
	grng.seed = _home_seed + 1213
	for id: String in MORE:
		var def: HarvestableDefinition = load("res://data/harvestables/%s.tres" % id) as HarvestableDefinition
		if def == null or def.families_3d.is_empty():
			continue
		var made: int = 0
		for i: int in int(MORE[id][0]) * 60:
			if made >= int(MORE[id][0]):
				break
			var p: Vector2 = Vector2(grng.randf_range(-terrain.WIDE + 5.0, terrain.WIDE - 5.0), grng.randf_range(-terrain.HALF + 5.0, terrain.BOTTOM - 5.0))
			if _gather_spot(def, p, true) and _patch(def, p) > 0:
				made += 1
		made = 0
		for i: int in int(MORE[id][1]) * 60:
			if made >= int(MORE[id][1]):
				break
			var q: Vector2 = terrain.CLEARING_C + Vector2.from_angle(grng.randf() * TAU) * grng.randf_range(MORE_FROM, MORE_TO)
			if _inside(q.x, q.y, 4.0) and terrain.pond_dist(q) > 1.5 and density(q.x, q.y) >= MORE_SHADE and _patch(def, q) > 0:
				made += 1
	grng.seed = seed_was
	grng.state = keep


## Things lying about round the homestead's clearing (HarvestableDefinition.home_patches), from a stream of their own
## so that the rest of the forest keeps its places.
func _home_supplies() -> void:
	var keep: int = grng.state
	var seed_was: int = grng.seed
	grng.seed = _home_seed
	var home: Vector2 = terrain.CLEARING_C
	for def: HarvestableDefinition in HarvestableDefinition.load_all():
		if def.home_patches <= 0 or not def.harvestable or def.families_3d.is_empty() or def.own_stream:
			continue
		var made: int = 0
		for i: int in def.home_patches * 40:
			if made >= def.home_patches:
				break
			# half in the clearing's edge and the yard, half further into the wood round it
			var far: float = HOME_TO if i % 2 == 0 else HOME_TO * 0.5
			var p: Vector2 = home + Vector2.from_angle(grng.randf() * TAU) * grng.randf_range(HOME_FROM, far)
			if _inside(p.x, p.y, 4.0) and terrain.pond_dist(p) > 2.0 and _patch(def, p) > 0:
				made += 1
	grng.seed = seed_was
	grng.state = keep


## Does this kind occur here? `wild` = away from the named places too, by region and light.
func _gather_spot(def: HarvestableDefinition, p: Vector2, wild: bool) -> bool:
	if not _inside(p.x, p.y, 4.0):
		return false
	if wild:
		if p.distance_to(terrain.CLEARING_C) < def.min_spawn_distance or terrain.place_mask(p) > 0.2:
			return false
		var water: float = terrain.pond_dist(p)
		if def.near_water and water > 2.0:
			return false
		if not def.regions.is_empty() and not def.regions.has(region(p.x, p.y)) and not (def.near_water and water < 2.0):
			return false
		var shade: float = density(p.x, p.y)
		if shade < def.shade_min or shade > def.shade_max:
			return false
	return true


## One patch of a gatherable round `at`; returns how many found room.
func _patch(def: HarvestableDefinition, at: Vector2) -> int:
	# No models to place (e.g. families_3d lost in an export): a release build would crash on `% 0` below.
	if def.families_3d.is_empty():
		return 0
	var made: int = 0
	for k: int in grng.randi_range(def.patch_min, def.patch_max):
		for t: int in 6:
			var p: Vector2 = at + Vector2.from_angle(grng.randf() * TAU) * sqrt(grng.randf()) * def.patch_radius
			var solid: float = def.solid_radius
			if terrain.path_dist(p) < 1.6 + solid or terrain.pond_dist(p) < 1.06 or terrain.brook_dist(p) < 2.2 or terrain.slope(p.x, p.y) > 0.3 \
					or not _inside(p.x, p.y, 4.0) or not _free(p.x, p.y, maxf(solid * 1.1, 0.25), ["solid", "under"] if solid > 0.0 else ["solid"]):
				continue
			var fam: String = def.families_3d[grng.randi() % def.families_3d.size()]
			var scale: float = grng.randf_range(def.scale_min, def.scale_max)
			var ref: Array = place(_gather_model(fam), p.x, p.y, scale, 0.6, 0.06 * scale if solid > 0.0 else 0.0, grng.randf() * TAU)
			var obstacle: int = -1
			if solid > 0.0:
				_reserve(p.x, p.y, solid * scale)
				_reserve(p.x, p.y, solid * scale + 0.3, "under")
				obstacles.append(Vector3(p.x, p.y, solid * scale * 0.85))
				obstacle = obstacles.size() - 1
				terrain.paint(p, solid * 2.6, terrain.CH_GRAVEL, 0.6, 0.35)
			else:
				_reserve(p.x, p.y, 0.3)
			_harvestable(ref, p.x, p.y, obstacle)
			made += 1
			break
	return made


func _gather_model(fam: String) -> String:
	if fam.begins_with(ITEM_PREFIX):
		return fam + "_01"
	var names: Array = families[fam]
	return names[grng.randi() % names.size()]


# ---------------------------------------------------------------- drawing

func _material(src: Material, small: bool, still: bool, house: bool = false) -> Material:
	var key: String = (src.resource_name if src else "none") + ("_small" if small else "") + ("_still" if still else "") + ("_house" if house else "")
	if materials.has(key):
		return materials[key]
	if key.contains("glow") or key.contains("metal") or key.contains("gloss"):
		return src  # ores, crystals, shining flowers: shaded as they were made
	var m: ShaderMaterial = ShaderMaterial.new()
	var tex: Texture2D = (src as BaseMaterial3D).albedo_texture if src is BaseMaterial3D else null
	if key.contains("foliage"):
		m.shader = HOUSE_FOLIAGE_SHADER if house else FOLIAGE_STATIC_SHADER if (still and static_small_plants) else FOLIAGE_SHADER
		if small:  # low plants: lit like the ground they grow from, a bit brighter
			m.set_shader_parameter("up_normal", 0.65)
			m.set_shader_parameter("brightness", 1.3)
	else:
		m.shader = HOUSE_SHADER if house else SURFACE_SHADER
		m.set_shader_parameter("roughness", 0.85 if key.contains("granite") else 0.92)
		m.set_shader_parameter("wind_strength", 1.0 if key.contains("bark") else 0.0)
	m.set_shader_parameter("albedo_tex", tex)
	materials[key] = m
	return m


func _mesh(name: String, small: bool, still: bool) -> Mesh:
	if meshes.has(name):
		return meshes[name]
	var path: String = kit_dir + name + ".gltf"
	if name.begins_with(ITEM_PREFIX):
		path = ITEM_DIR + name.trim_prefix(ITEM_PREFIX).trim_suffix("_01") + ".gltf"
	var scene: PackedScene = load(path)
	var root: Node = scene.instantiate()
	var mi: MeshInstance3D = _find_mesh(root)
	var mesh: Mesh = mi.mesh
	for i: int in mesh.get_surface_count():
		mesh.surface_set_material(i, _material(mesh.surface_get_material(i), small, still, is_house(name)))
	root.free()
	meshes[name] = mesh
	asked.append([name, small, still])
	return mesh


## Of a house (HOUSES), or a piece of the player's own?
static func is_house(name: String) -> bool:
	if name.begins_with("build_"):
		return not name.begins_with("build_halffloor") and Array(HOUSE_PIECES).any(func(start: String) -> bool: return name.begins_with(start))
	return name.substr(0, name.rfind("_")) in HOUSES


## A model of the kit for things that stand on their own (the Guardian's seal).
func kit_mesh(name: String) -> Mesh:
	return _mesh(name, false, true)


## The mesh of an item lying on the ground (ItemDefinition.model_3d: a kit model or a file), lit like the world.
func item_mesh(item: ItemDefinition) -> Mesh:
	if kinds.has(item.model_3d.substr(0, item.model_3d.rfind("_"))):
		return _mesh(item.model_3d, true, false)
	if not meshes.has(item.model_3d):
		var mesh: Mesh = null
		if item.model_3d != "" and ResourceLoader.exists(item.model_3d):
			var root: Node = (load(item.model_3d) as PackedScene).instantiate()
			mesh = _find_mesh(root).mesh
			root.free()
			if item.model_3d.begins_with(ITEM_DIR):
				for i: int in mesh.get_surface_count():
					mesh.surface_set_material(i, _material(mesh.surface_get_material(i), false, true))
		meshes[item.model_3d] = mesh
	return meshes[item.model_3d]


func _find_mesh(n: Node) -> MeshInstance3D:
	if n is MeshInstance3D:
		return n
	for c: Node in n.get_children():
		var f: MeshInstance3D = _find_mesh(c)
		if f:
			return f
	return null


## Families drawn only near the camera and without a shadow.
func is_small(fam: String) -> bool:
	return fam in SMALL or fam.begins_with(ITEM_PREFIX) or kinds.get(fam, "") == "herb"


# ---------------------------------------------------------------- where everything stands

## Once all is placed: the buckets go into one block of numbers (`stock`, as MultiMeshes take them) with a table of
## contents (`plants`, `squares`). The nodes that draw it are ForestChunks'.
func pack() -> void:
	var total: int = 0
	var names: Array = buckets.keys()
	for name: String in names:
		var where: Dictionary = {}
		for c: Vector2i in buckets[name]:
			var many: int = (buckets[name][c] as Array).size()
			where[c] = Vector2i(total, many)
			total += many
		plants[name] = where
	_packed.resize(names.size())
	ForestTerrain.parallel(_pack_model.bind(names), names.size())  # each model into a block of its own
	stock = PackedFloat32Array()
	for block: PackedFloat32Array in _packed:
		stock.append_array(block)
	_packed.clear()
	buckets.clear()
	_make_squares()


var _packed: Array[PackedFloat32Array] = []


func _pack_model(i: int, names: Array) -> void:
	var block: PackedFloat32Array = PackedFloat32Array()
	for arr: Array in (buckets[names[i]] as Dictionary).values():
		for t: Transform3D in arr:
			block.append_array(_numbers(t))
	_packed[i] = block


static func _numbers(t: Transform3D) -> PackedFloat32Array:
	return PackedFloat32Array([t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x, t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y,
		t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z])


func _make_squares() -> void:
	squares.clear()
	for name: String in plants:
		for c: Vector2i in plants[name]:
			var at: Vector2i = plants[name][c]
			if not squares.has(c):
				squares[c] = []
			(squares[c] as Array).append([name, at.x, at.y])


static func key_of(name: String, c: Vector2i) -> String:
	return "%s|%d|%d" % [name, c.x, c.y]


## How many of a model stand in a square.
func count_in(name: String, c: Vector2i) -> int:
	return (plants[name].get(c, Vector2i.ZERO) as Vector2i).y if plants.has(name) else 0


func instance(name: String, c: Vector2i, i: int) -> Transform3D:
	var k: int = ((plants[name][c] as Vector2i).x + i) * 12
	return Transform3D(Vector3(stock[k], stock[k + 4], stock[k + 8]), Vector3(stock[k + 1], stock[k + 5], stock[k + 9]),
		Vector3(stock[k + 2], stock[k + 6], stock[k + 10]), Vector3(stock[k + 3], stock[k + 7], stock[k + 11]))


## Moves one for good (felled, picked, built over), shown or not.
func set_instance(name: String, c: Vector2i, i: int, t: Transform3D) -> void:
	var k: int = ((plants[name][c] as Vector2i).x + i) * 12
	var numbers: PackedFloat32Array = _numbers(t)
	for n: int in 12:
		stock[k + n] = numbers[n]
	show_instance(name, c, i, t)


## Moves only its picture, if there is one now (it shakes under a blow).
func show_instance(name: String, c: Vector2i, i: int, t: Transform3D) -> void:
	var node: MultiMeshInstance3D = chunk_nodes.get(key_of(name, c), null)
	if node != null:
		node.multimesh.set_instance_transform(i, t)


## Out of sight, at the same place.
func hide_instance(name: String, c: Vector2i, i: int) -> void:
	set_instance(name, c, i, Transform3D(Basis().scaled(Vector3.ZERO), instance(name, c, i).origin))


func buffer(name: String, c: Vector2i) -> PackedFloat32Array:
	var at: Vector2i = plants[name][c]
	return stock.slice(at.x * 12, (at.x + at.y) * 12)
