class_name ForestBlight
extends RefCounted
## Grows the Corrupted Forest: the whole north of the world between the living forest and the Guardian. Black trees with
## green fire in their cracks, thorns, roots and sap; thin at its southern edge, the worse the nearer to the Guardian.
## Elder trees and Forest Bloom hold out in it. The glades are BlightLayouts, put up by ForestLocations; this pass
## runs after all the others, from random streams of its own.

const STEP: float = 1.5
## The farther from the Guardian than this, the less of it.
const WORST: float = 300.0
const ELDERS: int = 18
## The forest is this much wider than the first square was.
const WIDTH: float = ForestTerrain.WIDE / ForestTerrain.HALF
const BLOOMS: int = 36
const GREEN: Color = GuardianLayouts.GREEN

var s: ForestScatter
var t: ForestTerrain
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _guardian: Vector2


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain
	rng.seed = scatter.srng.seed + 4040
	_guardian = WorldPlaces.centre("guardian_hollow")


func build() -> void:
	var shared: RandomNumberGenerator = s.rng
	s.rng = rng
	s._top = t.TOP
	_old_ones()
	_trees()
	_thorns()
	_floor()
	_roadside()
	_gatherables()
	s.rng = shared


## 0 at the edge of the forest, 1 round the Guardian's Hollow.
func _ill(p: Vector2) -> float:
	return clampf(1.0 - p.distance_to(_guardian) / WORST, 0.0, 1.0) * t.taint(p)


func _any() -> Vector2:
	return Vector2(rng.randf_range(-t.WIDE + 4.0, t.WIDE - 4.0), rng.randf_range(-t.TOP + 4.0, t.BLIGHT_FROM))


func _pick(fam: String) -> String:
	return s._pick(fam)


## Nothing stands on the paths, in the glades and in the Guardian's rocks.
func _clear_of_ways(p: Vector2, room: float) -> bool:
	return t.path_dist(p) > 1.8 + room and t.place_mask(p) < 0.1 and s._inside(p.x, p.y, 2.0)


## The elder trees first, the others keep away from them.
func _old_ones() -> void:
	var def: HarvestableDefinition = load("res://data/harvestables/elder_tree.tres") as HarvestableDefinition
	var made: Array[Vector2] = []
	for i: int in 4500:
		if made.size() >= ELDERS:
			break
		var p: Vector2 = _any()
		if t.taint(p) < 0.8 or not _clear_of_ways(p, 5.0) or t.slope(p.x, p.y) > 0.14 or not s._free(p.x, p.y, 7.0, ["tree"]) or not s._free(p.x, p.y, 2.0) \
				or made.any(func(q: Vector2) -> bool: return q.distance_to(p) < 58.0):
			continue
		s._old_tree(def, p, rng)
		made.append(p)


func _trees() -> void:
	var z: float = -t.TOP + 3.0
	while z < t.BLIGHT_FROM:
		var x: float = -t.WIDE + 3.0
		while x < t.WIDE - 3.0:
			var p: Vector2 = Vector2(x + rng.randf_range(-1.0, 1.0), z + rng.randf_range(-1.0, 1.0))
			x += STEP
			var taint: float = t.taint(p)
			# Inside the old square the living trees already stand.
			var old: bool = p.y > -t.HALF + 2.0
			var d: float = s._cover_at(p.x, p.y)
			if d < 0.04 or rng.randf() > minf(1.0, d * 1.1):
				continue
			var roll: float = rng.randf()
			var fam: String = "blightwood"
			var spacing: float = 5.2 * lerpf(1.15, 0.72, d)
			if roll > taint:
				if old:
					continue
				# Bays of the living forest.
				var living: Array = s.tree_for(p.x, p.y)
				fam = living[0]
				spacing = float(living[1]) * lerpf(0.85, 0.52, d)
			elif rng.randf() < 0.34:
				fam = "blight_snag" if rng.randf() < 0.7 else "twisted"
				spacing = 3.2 * lerpf(1.15, 0.72, d)
			if not s._free(p.x, p.y, spacing, ["tree"]) or not s._free(p.x, p.y, 1.5):
				continue
			s._tree(fam, p.x, p.y, spacing, rng.randf_range(0.8, 1.2))
			if fam == "blightwood":
				t.paint(p, 3.4, t.CH_MUD, 0.75, 0.3)
		z += STEP


## Brambles in thickets, great roots and ribs of thorn, more of them towards the Guardian.
func _thorns() -> void:
	for i: int in int(1500 * WIDTH):
		var p: Vector2 = _any()
		if rng.randf() > 0.14 + 0.5 * _ill(p) or t.taint(p) < 0.4 or not _clear_of_ways(p, 1.6) or not s._free(p.x, p.y, 2.0, ["solid", "under"]):
			continue
		for k: int in rng.randi_range(1, 3):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * 2.7 * k * 0.5
			if not _clear_of_ways(q, 1.4) or not s._free(q.x, q.y, 1.2):
				continue
			var scale: float = rng.randf_range(0.75, 1.25)
			s.place(_pick("bramble"), q.x, q.y, scale, 0.6)
			s._reserve(q.x, q.y, 1.2 * scale)
			s._reserve(q.x, q.y, 1.9 * scale, "under")
			s.obstacles.append(Vector3(q.x, q.y, 1.05 * scale))
	for i: int in int(620 * WIDTH):
		var p: Vector2 = _any()
		var ill: float = _ill(p)
		if rng.randf() > 0.1 + ill or t.taint(p) < 0.6 or not _clear_of_ways(p, 4.0) or not s._free(p.x, p.y, 3.2, ["solid"]):
			continue
		var rib: bool = rng.randf() < ill * 0.5
		var locations: ForestLocations = ForestLocations.new(s)
		locations._set_up([_pick("boss_rib" if rib else "boss_roots"), p.x, p.y, rng.randf_range(0.0, 360.0), rng.randf_range(0.7, 1.15), -0.3 if rib else 0.0], Vector2.ZERO)


## Boils of sap, their light, caps, rocks and dead bushes.
func _floor() -> void:
	for i: int in int(900 * WIDTH):
		var p: Vector2 = _any()
		if rng.randf() > 0.1 + 0.25 * _ill(p) or t.taint(p) < 0.5 or not _clear_of_ways(p, 1.0) or not s._free(p.x, p.y, 1.6, ["solid", "under"]):
			continue
		_boil(p)
	for tree: Vector3 in s.trees.duplicate():
		var at: Vector2 = Vector2(tree.x, tree.y)
		if t.taint(at) < 0.5:
			if at.y < -t.HALF:
				_living_floor(at, tree.z)
			continue
		for k: int in rng.randi_range(1, 3):
			var q: Vector2 = at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.6, 4.2)
			if not s._inside(q.x, q.y) or t.path_dist(q) < 2.0 or t.place_mask(q) > 0.4 or not s._free(q.x, q.y, 0.8, ["solid", "under"]):
				continue
			var roll: float = rng.randf()
			if roll < 0.26:
				s.place(_pick("blight_caps"), q.x, q.y, rng.randf_range(1.0, 1.9), 0.5)
			elif roll < 0.8:
				s.place(_pick(["dead_bush", "dead_bush", "fern", "roots"][rng.randi() % 4]), q.x, q.y, rng.randf_range(0.8, 1.25), 0.5)
			else:
				s.place(_pick(["log", "branch", "stump_broken"][rng.randi() % 3]), q.x, q.y, rng.randf_range(0.8, 1.1), 0.9, 0.06)
			s._reserve(q.x, q.y, 0.9, "under")
	for i: int in int(210 * WIDTH):
		var p: Vector2 = _any()
		if t.taint(p) > 0.4 and _clear_of_ways(p, 2.5) and s._free(p.x, p.y, 2.4):
			s._rock(["boulder", "boulder_large", "rock_tall", "rock_cluster"][rng.randi() % 4], p.x, p.y, rng.randf_range(0.8, 1.5))


## What grows under a tree the blight has not reached yet.
func _living_floor(at: Vector2, crown: float) -> void:
	var reg: String = s.region(at.x, at.y)
	for k: int in rng.randi_range(1, 4):
		var q: Vector2 = at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.2, crown * 1.2)
		if s._inside(q.x, q.y) and t.path_dist(q) > 2.2 and t.place_mask(q) < 0.4 and s._free(q.x, q.y, 0.9, ["solid", "under"]):
			s.place(s._bush_for(reg), q.x, q.y, rng.randf_range(0.8, 1.2), 0.4)
			s._reserve(q.x, q.y, 1.0, "under")


func _boil(p: Vector2) -> void:
	var scale: float = rng.randf_range(0.8, 1.5)
	s.place(_pick("boss_pods"), p.x, p.y, scale, 0.7)
	s._reserve(p.x, p.y, 1.1 * scale)
	s._reserve(p.x, p.y, 1.5 * scale, "under")
	s.obstacles.append(Vector3(p.x, p.y, 0.6 * scale))
	t.paint(p, 2.8 * scale, t.CH_MUD, 0.9, 0.4)
	_light(p, 1.0, rng.randf_range(1.6, 2.4), 6.5)


func _light(p: Vector2, above: float, energy: float, reach: float) -> void:
	s.lamps.append({"pos": Vector3(p.x, t.height(p.x, p.y) + above, p.y), "color": GREEN, "energy": energy, "range": reach})


## Something glows every few steps along the roads, so that they can be followed in the dark.
func _roadside() -> void:
	for road: PackedVector2Array in t.paths.slice(WorldPlaces.PATHS.size(), WorldPlaces.PATHS.size() + WorldPlaces.BLIGHT_PATHS.size()):
		var side: float = 1.0
		for i: int in road.size() - 1:
			var length: float = road[i].distance_to(road[i + 1])
			var n: Vector2 = (road[i + 1] - road[i]).orthogonal() / length
			var along: float = rng.randf_range(2.0, 6.0)
			while along < length:
				var on: Vector2 = road[i].lerp(road[i + 1], along / length)
				s.place(_pick("stones"), on.x + rng.randf_range(-1.3, 1.3), on.y + rng.randf_range(-1.3, 1.3), rng.randf_range(0.5, 0.9), 1.0, 0.03)
				if rng.randf() < 0.4:
					s.place(_pick("roots"), on.x, on.y, rng.randf_range(0.7, 1.0), 0.8, 0.05)
				var p: Vector2 = on + n * side * rng.randf_range(2.9, 3.8)
				if t.taint(p) > 0.3 and t.place_mask(p) < 0.1 and t.path_dist(p) > 2.5 and s._free(p.x, p.y, 1.2):
					if rng.randf() < 0.5:
						_boil(p)
					else:
						for k: int in 3:
							var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * 0.7
							s.place(_pick("blight_caps"), q.x, q.y, rng.randf_range(1.3, 2.2), 0.5)
						_light(p, 0.8, 1.6, 5.5)
					side = -side
				along += rng.randf_range(6.0, 10.0)


## Forest Bloom that has not given in, a few ores and what lies about.
func _gatherables() -> void:
	var blooms: Array[Vector2] = []
	var bloom: HarvestableDefinition = load("res://data/harvestables/forest_bloom.tres") as HarvestableDefinition
	for i: int in 6000:
		if blooms.size() >= BLOOMS:
			break
		var p: Vector2 = _any()
		if t.taint(p) > 0.6 and t.path_dist(p) < 34.0 and t.place_mask(p) < 0.2 \
				and not blooms.any(func(q: Vector2) -> bool: return q.distance_to(p) < 26.0) and s._patch(bloom, p) > 0:
			blooms.append(p)
	for spec: Array in [["ore_iron", 9], ["ore_stone", 8], ["loose_branch", 40], ["loose_stone", 22], ["loose_bone", 18], ["thornweed", 16], ["nightshade", 12]]:
		var def: HarvestableDefinition = load("res://data/harvestables/%s.tres" % spec[0]) as HarvestableDefinition
		var left: int = spec[1]
		for i: int in left * 40:
			if left <= 0:
				break
			var p: Vector2 = _any()
			if t.taint(p) > 0.5 and t.place_mask(p) < 0.2 and s._patch(def, p) > 0:
				left -= 1
