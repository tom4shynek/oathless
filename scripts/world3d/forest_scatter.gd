class_name ForestScatter
extends RefCounted
## Places the Wildwood 3D kit on the prototype terrain the way a forest grows:
## species in stands by region, undergrowth round trunks, moss/stones/ferns at
## rock feet, scree under the cliffs, deadwood with mushrooms, grass thick in
## the sun and thin in the shade. Everything is drawn with chunked MultiMeshes.

const KIT_DIR: String = "res://assets/source_models/wildwood_3d/"
const CHUNK: float = 32.0
const FOLIAGE_SHADER: Shader = preload("res://assets/shaders/world3d/foliage.gdshader")
const FOLIAGE_STATIC_SHADER: Shader = preload("res://assets/shaders/world3d/foliage_static.gdshader")
## Set false to give low plants wind too (performance probe).
static var static_small_plants: bool = true
var kit_dir: String = KIT_DIR
## The kit has built things (huts, ruins, fences, reeds...; both kits do): placed by
## their own pass with their own random stream, so the shared layout stays put.
var extras: bool = false
var srng: RandomNumberGenerator = RandomNumberGenerator.new()
## Built places by name (homestead, farm, ruins, stone ring), for cameras and tests.
var sites: Dictionary = {}
const SURFACE_SHADER: Shader = preload("res://assets/shaders/world3d/surface.gdshader")

## Families too small to cast a useful shadow; drawn only near the camera.
const SMALL: Array[String] = ["grass", "grass_tall", "grass_dry", "clover", "ivy", "flowers", "dock", "reeds", "lilypads",
	"mushrooms", "stones", "branch"]
## Low plants that do not sway (wind measured at ~0.3 ms for all grass: grasses keep it).
const STILL: Array[String] = ["clover", "ivy", "flowers", "dock", "mushrooms", "stones", "branch", "lilypads",
	"paving"]
## Mid-size plants: drawn far, but no shadow (the cost is in the shadow pass).
const NO_SHADOW: Array[String] = ["fern", "bush", "berry_bush", "dead_bush", "juniper", "sapling",
	"sapling_conifer", "roots", "slab", "mossy_stone"]

var terrain: ForestTerrain
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var n_species: FastNoiseLite
var n_density: FastNoiseLite
var families: Dictionary = {}  # family -> Array[String] of model names
var meshes: Dictionary = {}  # name -> Mesh
var buckets: Dictionary = {}  # name -> {chunk Vector2i: Array[Transform3D]}
var materials: Dictionary = {}  # source material name -> ShaderMaterial
var grid: Dictionary = {}  # layer -> {cell Vector2i: Array[Vector3(x, z, r)]}
var trees: Array[Vector3] = []  # x, z, crown radius
var glow_spots: Array[Vector3] = []
## Extra camp fires (x, z): flames, smoke and light from ForestFx.
var fire_spots: Array[Vector2] = []
## Built things for the map: x, z, footprint radius.
var built: Array[Vector3] = []
## Solid things the player walks round: x, z, radius (trunks, rocks, stumps, the campfire).
var obstacles: Array[Vector3] = []
var counts: Dictionary = {}
## Trees and rocks that can be felled / mined: {name, family, chunk, index,
## pos (Vector2), obstacle (index in obstacles or -1)}. ForestHarvest reads it.
var harvest_refs: Array[Dictionary] = []
## MultiMeshInstance3D per "name|cx|cz" (filled by build_nodes).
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
		if not families.has(fam):
			families[fam] = []
		(families[fam] as Array).append(name)
	extras = families.has("hut")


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


func _inside(x: float, z: float, margin: float = 1.0) -> bool:
	var h: float = terrain.HALF - margin
	return absf(x) < h and absf(z) < h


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
	if p.distance_to(terrain.HILL_C) < terrain.HILL_R * 0.85:
		return "hill"
	if terrain.pond_dist(p) < 2.2:
		return "wet"
	if terrain.opening_mask(p) > 0.5:
		return "meadow"
	if p.distance_to(Vector2(-52, -30)) < 22.0 + n_species.get_noise_2d(x, z) * 6.0:
		return "autumn"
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
	d *= 1.0 - terrain.encamp_mask(p)
	if region(x, z) == "hill":
		d *= 0.55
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
	if roll < 0.03:
		return ["snag", 2.0]
	if s < 0.28:
		return ["birch", 2.4]
	if s < 0.55:
		return ["spruce" if roll < 0.6 else "fir", 3.2]
	return ["oak" if n_density.get_noise_2d(z * 0.5, x * 0.5) > 0.0 else "beech", 4.8]


# ---------------------------------------------------------------- passes

func run() -> void:
	var t0: Array[int] = [Time.get_ticks_msec()]
	var times: PackedStringArray = []
	var lap: Callable = func(label: String) -> void:
		times.append("%s %d" % [label, Time.get_ticks_msec() - t0[0]])
		t0[0] = Time.get_ticks_msec()
	_campfire()
	if extras:
		ForestSettlement.new(self).build()
	lap.call("built")
	_rocks()
	lap.call("rocks")
	_forest()
	_meadows()
	lap.call("forest")
	_undergrowth()
	_deadwood()
	_pond_shore()
	_path_details()
	lap.call("under")
	if extras:
		ForestSettlement.new(self).details()
	_ground_cover()
	lap.call("cover")
	terrain.paint_fields()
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
				if not _inside(p.x, p.y, 2.0) or rng.randf() < 0.15:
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
	for i: int in 20000:
		var x: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		var s: float = terrain.slope(x, z)
		if s < 0.22 or not _inside(x, z, 2.0):
			continue
		if not _free(x, z, 1.4):
			continue
		var roll: float = rng.randf()
		if s > 0.4:
			_rock("boulder_large" if roll < 0.55 else "rock_tall", x, z, rng.randf_range(1.2, 2.2))
		else:
			_rock("boulder" if roll < 0.6 else "rock_cluster", x, z, rng.randf_range(0.8, 1.4))
		placed += 1
		if placed > 560:
			break
	# Scattered groups across the forest and on the plateau.
	for i: int in 160:
		var x: float = rng.randf_range(-terrain.HALF + 4.0, terrain.HALF - 4.0)
		var z: float = rng.randf_range(-terrain.HALF + 4.0, terrain.HALF - 4.0)
		var p: Vector2 = Vector2(x, z)
		if terrain.path_dist(p) < 4.0 or terrain.pond_dist(p) < 1.4 or p.distance_to(terrain.CLEARING_C) < 9.0 \
				or terrain.encamp_mask(p) > 0.0:
			continue
		if not _free(x, z, 3.0):
			continue
		var roll: float = rng.randf()
		_rock("rock_cluster" if roll < 0.3 else ("boulder_large" if roll < 0.55 else "boulder"), x, z, rng.randf_range(0.9, 1.4))
		for k: int in rng.randi_range(0, 3):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2.5, 5.0)
			if _free(q.x, q.y, 1.0) and _inside(q.x, q.y):
				_rock("boulder", q.x, q.y, rng.randf_range(0.6, 1.0))
	for i: int in 360:
		var x: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		if terrain.pond_dist(Vector2(x, z)) < 1.2 or terrain.path_dist(Vector2(x, z)) < 2.0 or not _free(x, z, 0.8):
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
	while z < terrain.HALF - 2.0:
		var x: float = -terrain.HALF + 2.0
		while x < terrain.HALF - 2.0:
			var px: float = x + rng.randf_range(-1.0, 1.0)
			var pz: float = z + rng.randf_range(-1.0, 1.0)
			x += step
			var d: float = density(px, pz)
			if d < 0.04 or rng.randf() > minf(1.0, d * 1.1):
				continue
			var pick: Array = tree_for(px, pz)
			var fam: String = pick[0]
			var spacing: float = float(pick[1]) * lerpf(0.85, 0.52, d)
			if not _free(px, pz, spacing, ["tree"]) or not _free(px, pz, 0.8):
				continue
			_tree(fam, px, pz, spacing)
		z += step
	# A few big lone trees in the clearing and on the hill.
	for i: int in 3:
		var p: Vector2 = terrain.CLEARING_C + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(7.0, 11.0)
		if terrain.path_dist(p) > 3.5 and _free(p.x, p.y, 4.0, ["tree", "solid"]):
			_tree("oak", p.x, p.y, 5.0, 1.15)


## Lone broad trees out in the meadows, a fallen log or a boulder now and then.
func _meadows() -> void:
	for o: Vector3 in terrain.openings:
		var c: Vector2 = Vector2(o.x, o.y)
		var n: int = 1 if o.z < 10.0 else rng.randi_range(2, 3)
		for k: int in n:
			for t: int in 20:
				var p: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, o.z * 0.75)
				if terrain.path_dist(p) < 4.0 or terrain.slope(p.x, p.y) > 0.15 or not _free(p.x, p.y, 6.0, ["tree", "solid"]):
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
		"pine": 3.0, "birch": 2.4, "twisted": 2.5, "snag": 0.8}.get(fam, 3.0) * sc
	trees.append(Vector3(x, z, crown))
	var trunk: float = {"oak": 0.55, "beech": 0.5, "autumn": 0.5, "spruce": 0.42, "fir": 0.42,
		"pine": 0.38, "birch": 0.3, "twisted": 0.4, "snag": 0.38}.get(fam, 0.4) * sc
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
	for i: int in 5600:
		var x: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		var p: Vector2 = Vector2(x, z)
		var cd: float = p.distance_to(terrain.CLEARING_C) / terrain.CLEARING_R
		var pd: float = terrain.path_dist(p)
		var om: float = terrain.opening_mask(p)
		var edge: bool = (cd > 0.95 and cd < 1.5) or (pd > 2.6 and pd < 5.0) or (om > 0.08 and om < 0.45)
		if terrain.encamp_mask(p) > 0.3:
			continue
		if not edge or terrain.pond_dist(p) < 1.3 or not _free(x, z, 1.0, ["solid", "under"]):
			continue
		place(_bush_for(region(x, z)), x, z, rng.randf_range(0.8, 1.2), 0.4)
		_reserve(x, z, 1.1, "under")


func _deadwood() -> void:
	for i: int in 160:
		var x: float = rng.randf_range(-terrain.HALF + 4.0, terrain.HALF - 4.0)
		var z: float = rng.randf_range(-terrain.HALF + 4.0, terrain.HALF - 4.0)
		if density(x, z) < 0.3 or not _free(x, z, 2.5, ["solid", "under"]):
			continue
		var is_log: bool = rng.randf() < 0.6
		var name: String = _pick("log") if is_log else _pick(["stump", "stump_broken"][rng.randi() % 2])
		place(name, x, z, rng.randf_range(0.9, 1.1), 1.0 if is_log else 0.3, 0.08)
		_reserve(x, z, 2.0 if is_log else 0.8)
		obstacles.append(Vector3(x, z, 0.7 if is_log else 0.55))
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
	for i: int in 260:
		var x: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		var z: float = rng.randf_range(-terrain.HALF + 2.0, terrain.HALF - 2.0)
		if density(x, z) < 0.2 or not _free(x, z, 0.3):
			continue
		place(_pick("branch"), x, z, rng.randf_range(0.8, 1.2), 1.0, 0.02)
	# Teal glowing mushrooms in the darkest damp spots (the forest's own light).
	for i: int in 400:
		if glow_spots.size() >= 16:
			break
		var x: float = rng.randf_range(-70, 70)
		var z: float = rng.randf_range(-70, 70)
		if density(x, z) < 0.6 or not _free(x, z, 0.5):
			continue
		place("mushrooms_04", x, z, rng.randf_range(1.2, 1.6), 0.8)
		glow_spots.append(Vector3(x, terrain.height(x, z) + 0.3, z))


func _pond_shore() -> void:
	var c: Vector2 = terrain.POND_C
	var r: Vector2 = terrain.POND_R
	for i: int in 140:
		var a: float = rng.randf() * TAU
		var k: float = rng.randf_range(0.95, 1.35)
		var p: Vector2 = c + Vector2(cos(a) * r.x, sin(a) * r.y) * k
		var roll: float = rng.randf()
		if roll < 0.55:
			place(_pick(["grass_tall", "dock"][rng.randi() % 2]), p.x, p.y, rng.randf_range(1.0, 1.5), 0.6)
		elif roll < 0.75:
			place(_pick(["stones", "mossy_stone"][rng.randi() % 2]), p.x, p.y, rng.randf_range(0.8, 1.2), 1.0, 0.05)
		elif roll < 0.85 and _free(p.x, p.y, 1.0, ["under"]):
			place(_pick("fern"), p.x, p.y, rng.randf_range(0.7, 1.0), 0.5)
			_reserve(p.x, p.y, 1.0, "under")


func _path_details() -> void:
	var path: PackedVector2Array = terrain.path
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


## Density and region on a 1 m grid (ground cover asks ~200,000 times).
var _cover_density: PackedFloat32Array
var _cover_region: PackedStringArray
var _cover_res: int = 0


func _bake_cover_grid() -> void:
	_cover_res = int(terrain.SIZE) + 1
	_cover_density.resize(_cover_res * _cover_res)
	_cover_region.resize(_cover_res * _cover_res)
	for z: int in _cover_res:
		for x: int in _cover_res:
			var wx: float = -terrain.HALF + x
			var wz: float = -terrain.HALF + z
			_cover_density[z * _cover_res + x] = density(wx, wz)
			_cover_region[z * _cover_res + x] = region(wx, wz)


func _cover_at(x: float, z: float) -> float:
	var fx: float = clampf(x + terrain.HALF, 0.0, _cover_res - 1.001)
	var fz: float = clampf(z + terrain.HALF, 0.0, _cover_res - 1.001)
	var ix: int = int(fx)
	var iz: int = int(fz)
	var k: int = iz * _cover_res + ix
	return lerpf(lerpf(_cover_density[k], _cover_density[k + 1], fx - ix),
		lerpf(_cover_density[k + _cover_res], _cover_density[k + _cover_res + 1], fx - ix), fz - iz)


func _region_at(x: float, z: float) -> String:
	var ix: int = clampi(int(round(x + terrain.HALF)), 0, _cover_res - 1)
	var iz: int = clampi(int(round(z + terrain.HALF)), 0, _cover_res - 1)
	return _cover_region[iz * _cover_res + ix]


func _ground_cover() -> void:
	_bake_cover_grid()
	# Grass thick where the sun reaches, forest floor plants under the trees.
	var step: float = 0.55
	var z: float = -terrain.HALF + 1.0
	while z < terrain.HALF - 1.0:
		var x: float = -terrain.HALF + 1.0
		while x < terrain.HALF - 1.0:
			var px: float = x + rng.randf_range(-0.3, 0.3)
			var pz: float = z + rng.randf_range(-0.3, 0.3)
			x += step
			var p: Vector2 = Vector2(px, pz)
			if terrain.pond_dist(p) < 1.05 or terrain.path_dist(p) < 1.3 or terrain.slope(px, pz) > 0.35:
				continue
			if terrain.encamp_mask(p) > 0.6 and rng.randf() < 0.7:
				continue  # trampled ground in the goblin encampment
			var shade: float = _cover_at(px, pz)
			var reg: String = _region_at(px, pz)
			var chance: float = lerpf(0.85, 0.06, shade)
			if rng.randf() > chance:
				continue
			if not _free(px, pz, 0.15):
				continue
			var name: String
			var roll: float = rng.randf()
			if shade > 0.55:
				name = _pick(["clover", "ivy", "grass", "fern"][rng.randi() % 4]) if roll < 0.8 else _pick("dock")
			elif reg == "hill" or reg == "plateau":
				name = _pick("grass_dry") if roll < 0.55 else _pick(["grass", "grass_tall"][rng.randi() % 2])
			elif reg == "meadow":
				name = _pick(["grass_tall", "grass", "grass_tall", "grass_dry"][rng.randi() % 4]) if roll < 0.86 \
					else _pick("flowers" if roll < 0.96 else "clover")
			else:
				name = _pick(["grass", "grass_tall", "grass"][rng.randi() % 3]) if roll < 0.93 else _pick(["dock", "clover"][rng.randi() % 2])
			# Grass clumps a bit bigger than the kit's (they read from the game camera).
			var big: float = 1.6 if name.begins_with("grass") else 1.0
			place(name, px, pz, rng.randf_range(0.85, 1.35) * big, 0.8)
		z += step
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
	for i: int in 100:
		var p: Vector2 = Vector2(rng.randf_range(-terrain.HALF + 5.0, terrain.HALF - 5.0), rng.randf_range(-terrain.HALF + 5.0, terrain.HALF - 5.0))
		if density(p.x, p.y) > 0.35 or terrain.pond_dist(p) < 1.3 or terrain.path_dist(p) < 2.0:
			continue
		var kind: String = _pick("flowers")
		for k: int in rng.randi_range(5, 12):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, 2.5)
			place(kind, q.x, q.y, rng.randf_range(1.0, 1.4), 0.8)


# ---------------------------------------------------------------- drawing

func _material(src: Material, small: bool, still: bool) -> Material:
	var key: String = (src.resource_name if src else "none") + ("_small" if small else "") + ("_still" if still else "")
	if materials.has(key):
		return materials[key]
	var m: ShaderMaterial = ShaderMaterial.new()
	var tex: Texture2D = (src as BaseMaterial3D).albedo_texture if src is BaseMaterial3D else null
	if key.contains("foliage"):
		m.shader = FOLIAGE_STATIC_SHADER if (still and static_small_plants) else FOLIAGE_SHADER
		if small:  # low plants: lit like the ground they grow from, a bit brighter
			m.set_shader_parameter("up_normal", 0.65)
			m.set_shader_parameter("brightness", 1.3)
	else:
		m.shader = SURFACE_SHADER
		m.set_shader_parameter("roughness", 0.85 if key.contains("granite") else 0.92)
		m.set_shader_parameter("wind_strength", 1.0 if key.contains("bark") else 0.0)
	m.set_shader_parameter("albedo_tex", tex)
	materials[key] = m
	return m


func _mesh(name: String, small: bool, still: bool) -> Mesh:
	if meshes.has(name):
		return meshes[name]
	var scene: PackedScene = load(kit_dir + name + ".gltf")
	var root: Node = scene.instantiate()
	var mi: MeshInstance3D = _find_mesh(root)
	var mesh: Mesh = mi.mesh
	for i: int in mesh.get_surface_count():
		mesh.surface_set_material(i, _material(mesh.surface_get_material(i), small, still))
	root.free()
	meshes[name] = mesh
	return mesh


func _find_mesh(n: Node) -> MeshInstance3D:
	if n is MeshInstance3D:
		return n
	for c: Node in n.get_children():
		var f: MeshInstance3D = _find_mesh(c)
		if f:
			return f
	return null


## One MultiMeshInstance3D per model and chunk (frustum culling per chunk).
func build_nodes(parent: Node3D) -> int:
	var total: int = 0
	for name: String in buckets:
		var fam: String = name.substr(0, name.rfind("_"))
		var small: bool = fam in SMALL
		var mesh: Mesh = _mesh(name, small, fam in STILL)
		var b: Dictionary = buckets[name]
		for c: Vector2i in b:
			var arr: Array = b[c]
			var mm: MultiMesh = MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = mesh
			mm.instance_count = arr.size()
			for i: int in arr.size():
				mm.set_instance_transform(i, arr[i])
			var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
			node.multimesh = mm
			node.name = "%s_%d_%d" % [name, c.x, c.y]
			chunk_nodes["%s|%d|%d" % [name, c.x, c.y]] = node
			if small:
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				node.visibility_range_end = 70.0
				node.visibility_range_end_margin = 8.0
				node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
			elif fam in NO_SHADOW:
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(node)
			total += arr.size()
	return total
