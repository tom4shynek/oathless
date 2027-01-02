class_name GloamLand
extends RefCounted
## Plants and builds the Gloamfields (GloamTerrain) once the forest is finished: the great places and small finds, the
## rocks along the border, fields with their crops and hedges, woods by their kind, orchards, bushes, weeds, what can be
## gathered, the grass. West of the mist's edge the forest's own trees and grass carry on. Draws from streams of its own.

## Tufts bare in the middle, not used here.
const HOLLOW: PackedStringArray = ["foggrass_05", "grass_tall_04", "grass_tall_05"]
## Families drawn only near the camera, without a shadow (ForestScatter.is_small).
const SMALL: Array[String] = ["foggrass", "foggrass_tall", "fieldpebbles", "duckweed", "mosspad", "ivycreep", "inkcap", "ghostcap", "toadstool", "puffball", "fieldblue", "darkpoppy",
	"paleaster", "bogcotton", "sedge", "cowparsley", "foxglove", "dockweed", "thistle", "cattail", "bindweed", "bracketlog", "fairyring", "nettlebed", "burdock", "barley", "furrow",
	"herb_comfrey", "herb_ghostpipe", "herb_henbane", "herb_mandrake", "herb_nettle", "herb_wildgarlic", "herb_wormwood", "herb_yarrow", "fibre_flax", "fibre_hemp",
	"food_barley", "food_cabbage", "food_crabapple", "food_hops", "food_pumpkin", "food_turnip"]
## What grows on a field: families, metres between two of them along a row and between rows ("skip" = how much is missing).
const CROPS: Dictionary = {
	"barley": {"of": ["barley"], "step": Vector2(2.0, 1.7), "skip": 0.06},
	"pumpkins": {"of": ["pumpkinrow"], "step": Vector2(3.6, 3.0), "skip": 0.15, "lone": ["pumpkin", "pumpkinrot", "giantpumpkin"]},
	"cabbages": {"of": ["cabbagerow"], "step": Vector2(3.1, 2.2), "skip": 0.12, "lone": ["cabbagehead"]},
	"stubble": {"of": ["furrow", "furrow", "stook"], "step": Vector2(3.4, 2.7), "skip": 0.35, "lone": ["hayrick", "stook"]},
	"corn": {"of": ["cornrow"], "step": Vector2(3.9, 2.4), "skip": 0.12},
	"turnips": {"of": ["turniprow", "beetrow"], "step": Vector2(3.2, 2.1), "skip": 0.12},
	"dead": {"of": ["deadcrop"], "step": Vector2(3.4, 2.4), "skip": 0.2, "lone": ["strawman_broken"]},
	"hops": {"of": ["hopyard"], "step": Vector2(4.0, 4.2), "skip": 0.1},
	"fallow": {"of": ["furrow", "dockweed", "foggrass_tall"], "step": Vector2(2.4, 2.2), "skip": 0.3, "lone": ["thornbush"]},
	"beans": {"of": ["beanpoles"], "step": Vector2(3.4, 2.8), "skip": 0.15},
}
## Fences of a field by its number: families, metres of one piece.
const FENCES: Array[Array] = [[["hedgerow"], 4.9], [["hedgerow", "hedgerow", "hedgebank"], 4.9], [["yard_fence"], 3.5], [["yard_wall"], 3.0], [["yard_hurdle", "yard_fence"], 3.3]]
const HEDGES: Array[String] = ["hedgerow", "hedgebank", "hedgegap"]
## Radius of a crown and of a trunk.
const CROWN: Dictionary = {"gloamoak": 5.6, "gloamspruce": 2.7, "blackpine": 3.6, "ashtree": 3.6, "alder": 2.4, "yew": 3.4, "deadtree": 1.6, "crabtree": 2.3, "haw": 2.2, "pollard": 2.7, "facetree": 4.0,
	"hollowtree": 2.6, "hangingtree": 5.0, "youngtree": 1.1, "oak": 4.5, "beech": 4.0, "spruce": 3.0, "fir": 3.0, "pine": 3.0, "birch": 2.4}
const TRUNK: Dictionary = {"gloamoak": 0.75, "gloamspruce": 0.42, "blackpine": 0.42, "ashtree": 0.42, "alder": 0.36, "yew": 0.7, "deadtree": 0.42, "crabtree": 0.34, "haw": 0.32, "pollard": 0.55, "facetree": 1.0,
	"hollowtree": 0.95, "hangingtree": 0.7, "youngtree": 0.14, "oak": 0.55, "beech": 0.5, "spruce": 0.42, "fir": 0.42, "pine": 0.38, "birch": 0.3}
## What can be found here as in the forest: harvestable, patches a hectare.
const FROM_THE_FOREST: Dictionary = {"ore_stone": 0.8, "ore_iron": 0.3, "ore_coal": 0.3, "ore_copper": 0.15, "ore_crystal": 0.05, "loose_stone": 0.7, "loose_branch": 0.9, "loose_feather": 0.3, "loose_flint": 0.4,
	"loose_bone": 0.4, "loose_plant_fiber": 0.4, "nightshade": 0.3, "glowcap": 0.35, "greenleaf": 0.5}
## Metres between two trees of a kind.
const APART: Dictionary = {"gloamoak": 5.2, "yew": 3.6, "facetree": 5.0, "hollowtree": 4.0, "hangingtree": 5.0, "ashtree": 3.4, "blackpine": 3.2, "youngtree": 1.6, "haw": 2.6}
## Trees of each kind of land (one name more often = more of them).
const TREES: Dictionary = {
	"gloam_spruce": ["gloamspruce", "gloamspruce", "gloamspruce", "gloamspruce", "blackpine", "blackpine", "youngtree", "deadtree"],
	"gloam_oak": ["gloamoak", "gloamoak", "gloamoak", "ashtree", "ashtree", "pollard", "haw", "youngtree"],
	"gloam_yew": ["yew", "yew", "yew", "gloamspruce", "deadtree", "ashtree"],
	"gloam_alder": ["alder", "alder", "alder", "alder", "pollard", "deadtree", "youngtree"],
	"gloam_witch": ["blackpine", "gloamspruce", "deadtree", "deadtree", "yew", "hollowtree", "alder", "blackpine", "gloamspruce", "facetree"],
	"gloam_dead": ["deadtree", "deadtree", "deadtree", "deadtree", "hollowtree", "blackpine"],
	"gloam_thorn": ["haw", "haw", "haw", "crabtree", "deadtree"],
	"gloam_copse": ["ashtree", "ashtree", "gloamoak", "alder", "gloamspruce", "gloamspruce", "haw", "crabtree", "youngtree", "blackpine"],
	"gloam_pasture": ["haw", "haw", "crabtree", "gloamoak", "pollard", "deadtree"],
	"gloam_wet": ["alder", "alder", "pollard"],
	"gloam_edge": ["spruce", "spruce", "spruce", "oak", "beech", "fir", "birch", "gloamspruce", "deadtree"],
}
## Bushes and stands of weeds, and how many tries a hectare.
const BUSHES: Dictionary = {
	"gloam_spruce": [["bracken", "bracken", "bracken", "holly"], 60], "gloam_oak": [["bracken", "bracken", "holly", "elderbush", "nettlebed"], 90], "gloam_yew": [["holly", "holly", "bracken", "thornbush"], 60],
	"gloam_alder": [["nettlebed", "elderbush", "bracken", "sedge"], 110], "gloam_witch": [["thornbush", "thornbush", "bracken", "nettlebed", "elderbush"], 110], "gloam_dead": [["thornbush", "thornbush", "brushpile"], 70],
	"gloam_thorn": [["thornbush", "thornbush", "thornbush", "dogrose", "hedgerow", "hedgebank"], 260], "gloam_copse": [["elderbush", "bracken", "bracken", "dogrose", "thornbush", "nettlebed", "holly"], 90],
	"gloam_pasture": [["thornbush", "dogrose", "nettlebed", "burdock", "fieldrock"], 46], "gloam_edge": [["fern", "fern", "bush", "sapling", "bracken"], 120], "gloam_orchard": [["nettlebed", "dogrose"], 40], "gloam_wet": [["sedge"], 40]}
## Weeds in drifts of one kind.
const DRIFTS: Dictionary = {
	"open": ["cowparsley", "thistle", "dockweed", "foxglove", "fieldblue", "darkpoppy", "paleaster", "fieldblue", "cowparsley", "burdock"],
	"shade": ["ghostcap", "toadstool", "inkcap", "mosspad", "puffball", "bracketlog", "foxglove", "toadstool"], "wet": ["sedge", "bogcotton", "sedge", "bogcotton", "cattail"]}
const GRID: float = 2.0

var s: ForestScatter
var t: ForestTerrain
var e: GloamTerrain
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _built: GloamBuilder
var _wide: int
var _deep: int
var _shade: PackedFloat32Array = []
var _kind: PackedStringArray = []


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain
	e = t.east
	rng.seed = s.srng.seed + 90210


func build() -> void:
	var streams: Array[RandomNumberGenerator] = [s.rng, s.srng, s.grng]
	var seeds: Array[int] = []
	var states: Array[int] = []
	for r: RandomNumberGenerator in streams:
		seeds.append(r.seed)
		states.append(r.state)
	s._east = ForestTerrain.EAST
	var since: Array[int] = [Time.get_ticks_msec()]
	var times: PackedStringArray = []
	var lap: Callable = func(what: String) -> void:
		times.append("%s %d" % [what, Time.get_ticks_msec() - since[0]])
		since[0] = Time.get_ticks_msec()
	s.grng.seed = rng.seed + 5
	s.rng.seed = rng.seed + 6
	_built = GloamBuilder.new(s)
	_ways_in()
	lap.call("waysin")
	_built.build_places()
	lap.call("buildplaces")
	await s._tell(1.0, "Raising crooked roofs")
	GloamSites.new(s).build()
	lap.call("sites")
	_border()
	lap.call("border")
	_fields()
	lap.call("fields")
	_bake_grid()
	lap.call("bakegrid")
	await s._tell(1.0, "Planting the shadowed woods")
	_orchards()
	lap.call("orchards")
	_trees()
	lap.call("trees")
	_bushes()
	lap.call("bushes")
	_shores()
	lap.call("shores")
	_drifts()
	lap.call("drifts")
	_gatherables()
	lap.call("gatherables")
	await s._tell(1.0, "Sowing barley that never ripens")
	_cover()
	lap.call("cover")
	e.tread()
	lap.call("tread")
	ForestTerrain.parallel(e.paint_row, GloamTerrain.DEEP)
	lap.call("parallel")
	for i: int in streams.size():
		streams[i].seed = seeds[i]
		streams[i].state = states[i]
	if OS.is_debug_build() and OS.get_cmdline_user_args().has("--timings"):
		print("Gloamfields ms: ", ", ".join(times))


# ---------------------------------------------------------------- helpers

func _pick(fam: String) -> String:
	var names: Array = _full(fam)
	return names[rng.randi() % names.size()]


## The tufts of a family without those that are bare in the middle: scattered thinly they would look like rings on the ground.
func _full(fam: String) -> Array:
	var names: Array = (s.families[fam] as Array).filter(func(n: String) -> bool: return n not in HOLLOW)
	return names if not names.is_empty() else s.families[fam]


func _put(fam: String, p: Vector2, scale: float = 1.0, tilt: float = 0.0, sink: float = 0.0, yaw: float = -1.0) -> Array:
	return s.place(_pick(fam), p.x, p.y, scale, tilt, sink, rng.randf() * TAU if yaw < 0.0 else yaw)


## A tree with its trunk to bump into, its crown and what it gives when felled.
static func plant_tree(sc: ForestScatter, name: String, p: Vector2, scale: float, yaw: float) -> void:
	stand_tree(sc, sc.place(name, p.x, p.y, scale, 0.0, 0.1, yaw), name, p, scale)


## ... one that is placed already (`ref`).
static func stand_tree(sc: ForestScatter, ref: Array, name: String, p: Vector2, scale: float) -> void:
	var fam: String = name.substr(0, name.rfind("_"))
	sc._reserve(p.x, p.y, float(APART.get(fam, 2.8)) * 0.5, "tree")
	sc._reserve(p.x, p.y, 0.7)
	var crown: float = CROWN.get(fam, 2.6) * scale
	sc.trees.append(Vector3(p.x, p.y, crown))
	sc.obstacles.append(Vector3(p.x, p.y, TRUNK.get(fam, 0.4) * scale))
	sc._harvestable(ref, p.x, p.y, sc.obstacles.size() - 1)
	sc.terrain.paint(p, crown * 1.05, GloamTerrain.CH_LITTER, 0.7, 0.45)


## Everything that can wait for a spot where nothing stands: rocks and thickets that block the way too.
func _solid(name: String, p: Vector2, scale: float, yaw: float, tilt: float = 0.4) -> void:
	var y: float = 0.15 * scale
	var ref: Array = s.place(name, p.x, p.y, scale, tilt, y, yaw)
	if ForestLocations.BROKEN_UP.has(name.substr(0, name.rfind("_"))):
		_built._gatherable(ref, p, scale, true)
	else:
		_built._block(name, p, yaw, scale)


# ---------------------------------------------------------------- the border

## The three ways through the forest's last trees: trodden, and what grew on them gone.
func _ways_in() -> void:
	var spots: Array[Array] = []
	for road: Array in GloamPlaces.GATE_ROADS:
		for i: int in road.size() - 1:
			var steps: int = ceili((road[i] as Vector2).distance_to(road[i + 1]) / 3.0)
			for k: int in steps:
				var p: Vector2 = (road[i] as Vector2).lerp(road[i + 1], float(k) / steps)
				if p.x < ForestTerrain.WIDE:
					spots.append([p, 3.8, 2.2])
	s._open_ground(spots)


## Broken rock all along the ridge, so that it reads as one and nobody looks for a way over it; more of it beside the gates.
func _border() -> void:
	var z: float = -ForestTerrain.TOP + 3.0
	while z < ForestTerrain.BOTTOM - 3.0:
		var x: float = e.ridge_x(z)
		for k: int in 3:
			var p: Vector2 = Vector2(x + [-6.5, 0.5, 7.0][k] + rng.randf_range(-1.6, 1.6), z + rng.randf_range(-1.5, 1.5))
			if e.ridge(p) < 0.12 or e.path_dist(p) < 4.0:
				continue
			var fam: String = ["outcrop", "boulder_large", "fieldrock_large", "outcrop", "rock_cluster", "boulder_large"][rng.randi() % 6]
			_solid(_pick(fam), p, rng.randf_range(1.0, 1.7), rng.randf() * TAU, 0.7)
			t.paint(p, 4.0, GloamTerrain.CH_MOSS, 0.7, 0.4)
		if rng.randf() < 0.5:  # firs in its cracks
			var q: Vector2 = Vector2(x + rng.randf_range(-3.0, 3.0), z)
			if e.ridge(q) > 0.8 and s._free(q.x, q.y, 1.0):
				plant_tree(s, _pick(["spruce", "gloamspruce", "deadtree", "blackpine"][rng.randi() % 4]), q, rng.randf_range(0.6, 0.95), rng.randf() * TAU)
		z += 3.3
	for g: float in GloamPlaces.GATES:
		for side: float in [-1.0, 1.0]:
			for k: int in 5:
				var p: Vector2 = Vector2(e.ridge_x(g) + (k - 2) * 4.2, g + side * rng.randf_range(8.6, 11.0))
				if e.path_dist(p) > 5.0:
					_solid(_pick(["outcrop", "boulder_large"][k % 2]), p, rng.randf_range(1.0, 1.5), rng.randf() * TAU, 0.5)
		var post: Vector2 = Vector2(e.ridge_x(g) + 9.0, g + 5.2)  # a warning to whoever comes from the forest
		_built._set_up([["cross_sign_01", "strawman_03", "cross_cage_01"][GloamPlaces.GATES.find(g)], 0, 0, 0], post)
		_built._set_up([["patch_lantern_03", "patch_lantern_05", "grave_lantern_01"][GloamPlaces.GATES.find(g)], 0, 0, 0], post + Vector2(-1.6, 1.0))


# ---------------------------------------------------------------- fields

func _fields() -> void:
	for f: Dictionary in e.fields:
		var at: Vector2 = f["at"]
		var half: Vector2 = f["half"]
		var yaw: float = f["yaw"]
		var crop: Dictionary = CROPS[f["crop"]]
		var step: Vector2 = crop["step"]
		var y: float = -half.y + step.y * 0.6
		while y < half.y - step.y * 0.4:
			var x: float = -half.x + step.x * 0.6
			while x < half.x - step.x * 0.4:
				var p: Vector2 = at + Vector2(x + rng.randf_range(-0.2, 0.2), y + rng.randf_range(-0.1, 0.1)).rotated(yaw)
				x += step.x
				if rng.randf() < float(crop["skip"]) or not s._free(p.x, p.y, 1.0):
					if crop.has("lone") and rng.randf() < 0.35 and s._free(p.x, p.y, 1.6):
						_built._set_up([_pick(crop["lone"][rng.randi() % (crop["lone"] as Array).size()]), 0, 0, rng.randf() * 360.0], p)
					continue
				var fam: String = crop["of"][rng.randi() % (crop["of"] as Array).size()]
				var turn: float = fposmod(-yaw + (PI if rng.randf() < 0.5 else 0.0) + rng.randf_range(-0.05, 0.05), TAU)
				_put(fam, p, rng.randf_range(0.9, 1.1), 0.8, 0.02, turn)
				if fam not in ["barley", "furrow", "dockweed", "foggrass_tall"]:
					s._reserve(p.x, p.y, 0.7)
			y += step.y
		_fence(at, half + Vector2.ONE * 1.2, yaw, FENCES[f["fence"]])
		if rng.randf() < 0.55:
			var p: Vector2 = at + Vector2(rng.randf_range(-0.6, 0.6) * half.x, rng.randf_range(-0.6, 0.6) * half.y).rotated(yaw)
			_built._set_up([_pick("strawman"), 0, 0, rng.randf_range(-60.0, 60.0)], p)


## Round a field: pieces along its four sides, here and there one missing, and a way in on the side nearest a road.
func _fence(at: Vector2, half: Vector2, yaw: float, kind: Array) -> void:
	var long: float = kind[1]
	var gate: int = 0
	var best: float = INF
	for side: int in 4:
		var mid: Vector2 = at + (Vector2(half.x, 0) if side == 0 else Vector2(0, half.y) if side == 1 else Vector2(-half.x, 0) if side == 2 else Vector2(0, -half.y)).rotated(yaw)
		if t.path_dist(mid) < best:
			best = t.path_dist(mid)
			gate = side
	for side: int in 4:
		var a: Vector2 = Vector2(half.x, -half.y) if side == 0 else Vector2(half.x, half.y) if side == 1 else Vector2(-half.x, half.y) if side == 2 else Vector2(-half.x, -half.y)
		var b: Vector2 = Vector2(half.x, half.y) if side == 0 else Vector2(-half.x, half.y) if side == 1 else Vector2(-half.x, -half.y) if side == 2 else Vector2(half.x, -half.y)
		var n: int = maxi(1, roundi(a.distance_to(b) / long))
		for i: int in n:
			if rng.randf() < 0.14 or side == gate and i == n / 2:
				continue
			var p: Vector2 = at + a.lerp(b, (i + 0.5) / n).rotated(yaw)
			if t.path_dist(p) < 3.4 or t.pond_dist(p) < 1.4 or t.brook_dist(p) < 4.0 or not s._free(p.x, p.y, 1.3):
				continue
			var turn: float = fposmod(-(b - a).angle() - yaw, TAU)
			var fam: String = kind[0][rng.randi() % (kind[0] as Array).size()]
			var name: String = _pick(fam)
			s.place(name, p.x, p.y, rng.randf_range(0.95, 1.05), 0.5, 0.05, turn)
			if fam in HEDGES:
				for k: float in [-1.7, 0.0, 1.7]:
					var q: Vector2 = p + Vector2(k, 0).rotated(-turn)
					s.obstacles.append(Vector3(q.x, q.y, 0.7))
					s._reserve(q.x, q.y, 1.0)
			else:
				_built._block(name, p, turn, 1.0)


# ---------------------------------------------------------------- woods

func _bake_grid() -> void:
	_wide = int(ForestTerrain.SIZE / GRID) + 1
	_deep = int(ForestTerrain.DEEP / GRID) + 1
	_shade.resize(_wide * _deep)
	_kind.resize(_wide * _deep)
	ForestTerrain.parallel(_grid_row, _deep)


func _grid_row(z: int) -> void:
	for x: int in _wide:
		var p: Vector2 = Vector2(ForestTerrain.WIDE + 0.001 + x * GRID, -ForestTerrain.TOP + z * GRID)
		_shade[z * _wide + x] = e.density(p)
		_kind[z * _wide + x] = e.region(p)


func _cell(p: Vector2) -> int:
	return clampi(roundi((p.y + ForestTerrain.TOP) / GRID), 0, _deep - 1) * _wide + clampi(roundi((p.x - ForestTerrain.WIDE) / GRID), 0, _wide - 1)


func _trees() -> void:
	var step: float = 2.7
	var z: float = -ForestTerrain.TOP + 2.0
	while z < ForestTerrain.BOTTOM - 2.0:
		var x: float = ForestTerrain.WIDE + 0.5
		while x < ForestTerrain.EAST - 2.0:
			var p: Vector2 = Vector2(x + rng.randf_range(-1.3, 1.3), z + rng.randf_range(-1.3, 1.3))
			x += step
			var i: int = _cell(p)
			if rng.randf() > _shade[i] * 0.8 or not TREES.has(_kind[i]):
				continue
			var kinds: Array = TREES[_kind[i]]
			var fam: String = kinds[rng.randi() % kinds.size()]
			if fam in ["facetree", "hollowtree"] and rng.randf() < 0.6:
				fam = "deadtree"
			var apart: float = float(APART.get(fam, 2.8)) * 0.5
			if p.x < ForestTerrain.WIDE + 0.2 or t.path_dist(p) < 2.6 or t.slope(p.x, p.y) > 0.4 or t.place_mask(p) > 0.3 or not s._free(p.x, p.y, apart, ["tree"]) or not s._free(p.x, p.y, 0.9):
				continue
			plant_tree(s, _pick(fam), p, rng.randf_range(0.85, 1.15), rng.randf() * TAU)
			if rng.randf() < 0.12:
				var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.8, 1.5)
				_put(["toadstool", "inkcap", "bracketlog", "ivycreep"][rng.randi() % 4], q, rng.randf_range(1.0, 1.4), 0.7)
		z += step
	# What has fallen down in the woods.
	for k: int in 1500:
		var p: Vector2 = GloamPlaces.any_spot(rng, 6.0)
		var i: int = _cell(p)
		if _shade[i] < 0.15 or t.path_dist(p) < 5.0 or not s._free(p.x, p.y, 2.0, ["solid", "tree"]):
			continue
		var name: String = _pick(["fallentrunk", "fallentrunk", "cutstump", "cutstump", "brushpile", "mossrock", "mossrock", "bogoak" if _kind[i] == "gloam_alder" else "rootplate"][rng.randi() % 8])
		_solid(name, p, rng.randf_range(0.8, 1.1), rng.randf() * TAU, 0.8)


## Crab trees in rows, half of them gone wild.
func _orchards() -> void:
	for w: Dictionary in GloamPlaces.WOODS:
		if w["kind"] != "gloam_orchard":
			continue
		var r: float = w["radius"]
		var turn: float = rng.randf_range(-0.4, 0.4)
		for j: int in range(-7, 8):
			for i: int in range(-7, 8):
				var p: Vector2 = (w["at"] as Vector2) + Vector2(i * 6.0 + rng.randf_range(-0.5, 0.5), j * 6.4 + rng.randf_range(-0.5, 0.5)).rotated(turn)
				if p.distance_to(w["at"]) > r or rng.randf() < 0.14 or e.region(p) != "gloam_orchard" or t.path_dist(p) < 3.4 or t.place_mask(p) > 0.2 or t.pond_dist(p) < 1.4 or t.brook_dist(p) < 4.0 or not s._free(p.x, p.y, 1.8):
					continue
				plant_tree(s, _pick("crabtree"), p, rng.randf_range(0.9, 1.15), rng.randf() * TAU)


func _bushes() -> void:
	for k: int in 26000:
		var p: Vector2 = Vector2(rng.randf_range(ForestTerrain.WIDE + 1.0, ForestTerrain.EAST - 3.0), rng.randf_range(3.0 - ForestTerrain.TOP, ForestTerrain.BOTTOM - 3.0))
		var kind: String = _kind[_cell(p)]
		if not BUSHES.has(kind) or rng.randf() > float(BUSHES[kind][1]) / 210.0:
			continue
		var fam: String = BUSHES[kind][0][rng.randi() % (BUSHES[kind][0] as Array).size()]
		var many: int = rng.randi_range(2, 4) if fam in ["bracken", "nettlebed", "thornbush", "fern", "sedge"] else 1
		for n: int in many:
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, 2.6 if many > 1 else 0.1)
			if t.path_dist(q) < 2.3 or t.pond_dist(q) < 1.08 or t.brook_dist(q) < 2.6 or t.place_mask(q) > 0.35 or e.farm(q) > 0.1 or t.slope(q.x, q.y) > 0.4 or not s._free(q.x, q.y, 0.9, ["solid", "under"]):
				continue
			if fam in ["thornbush", "elderbush", "dogrose", "holly", "hedgerow", "hedgebank", "brushpile", "fieldrock"]:
				_thicket(fam, q)
			else:
				_put(fam, q, rng.randf_range(0.85, 1.2), 0.7)
				s._reserve(q.x, q.y, 0.7, "under")
	# Heaps of stones the ploughs turned up.
	for k: int in 700:
		var p: Vector2 = GloamPlaces.any_spot(rng, 5.0)
		if _shade[_cell(p)] < 0.3 and t.path_dist(p) > 3.4 and t.pond_dist(p) > 1.2 and t.brook_dist(p) > 4.0 and t.place_mask(p) < 0.1 and e.farm(p) < 0.05 and s._free(p.x, p.y, 1.8, ["solid", "tree"]):
			_solid(_pick(["fieldrock", "fieldrock", "fieldrock", "rockheap", "fieldrock_large", "mossrock"][rng.randi() % 6]), p, rng.randf_range(0.85, 1.3), rng.randf() * TAU, 0.8)


func _thicket(fam: String, p: Vector2) -> void:
	var name: String = _pick(fam)
	var scale: float = rng.randf_range(0.8, 1.15)
	var yaw: float = rng.randf() * TAU
	s.place(name, p.x, p.y, scale, 0.5, 0.05, yaw)
	if fam == "fieldrock":
		_built._block(name, p, yaw, scale)
		return
	var r: float = {"thornbush": 0.8, "elderbush": 0.5, "dogrose": 0.7, "holly": 0.45, "hedgerow": 1.1, "hedgebank": 1.3, "brushpile": 0.9}.get(fam, 0.6) * scale
	s.obstacles.append(Vector3(p.x, p.y, r))
	s._reserve(p.x, p.y, r)
	s._reserve(p.x, p.y, r + 0.5, "under")


# ---------------------------------------------------------------- water, weeds, what can be gathered

func _shores() -> void:
	for pond: Dictionary in GloamPlaces.PONDS:
		var c: Vector2 = pond["at"]
		var r: Vector2 = pond["size"]
		for k: int in int((r.x + r.y) * 7.0):
			var a: float = rng.randf() * TAU
			var p: Vector2 = c + Vector2.from_angle(a) * r * rng.randf_range(0.9, 1.22)
			if sin(a * 3.0 + c.x) < -0.35 or t.path_dist(p) < 2.0:
				continue  # open water to look on
			_put(["cattail", "cattail", "sedge", "sedge", "reeds"][rng.randi() % 5], p, rng.randf_range(0.9, 1.3), 0.0)
		for k: int in int(r.x * 0.9):
			var p: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * r * rng.randf_range(0.3, 0.85)
			var name: String = _pick("duckweed" if rng.randf() < 0.6 else "lilypads")
			var level: float = e.pond_levels[GloamPlaces.PONDS.find(pond)]
			s._add(name, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.9, 1.4)), Vector3(p.x, level + 0.02, p.y)))
	for bed: PackedVector2Array in e.streams:
		for p: Vector2 in bed:
			for k: int in 3:
				var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2.0, 4.2)
				if e.brook_dist(q) > 1.7 and t.path_dist(q) > 2.0:
					_put(["sedge", "cattail", "fieldpebbles", "stones"][rng.randi() % 4], q, rng.randf_range(0.8, 1.2), 0.8)


func _drifts() -> void:
	for k: int in 3600:
		var p: Vector2 = GloamPlaces.any_spot(rng, 4.0)
		var shade: float = _shade[_cell(p)]
		var wet: bool = t.pond_dist(p) < 1.9 or _kind[_cell(p)] == "gloam_alder"
		if t.path_dist(p) < 1.8 or t.pond_dist(p) < 1.05 or e.farm(p) > 0.2 or t.place_mask(p) > 0.5 and rng.randf() < 0.7 or e.mist(p) < 0.4:
			continue
		var fams: Array = DRIFTS["wet" if wet else "shade" if shade > 0.3 else "open"]
		var name: String = _pick(fams[rng.randi() % fams.size()])
		for n: int in rng.randi_range(3, 9):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.0, 2.6)
			if s._free(q.x, q.y, 0.2) and t.path_dist(q) > 1.4:
				s.place(name, q.x, q.y, rng.randf_range(0.85, 1.25), 0.7, 0.0, rng.randf() * TAU)


func _gatherables() -> void:
	var all: Array[HarvestableDefinition] = HarvestableDefinition.load_all(HarvestableDefinition.GLOAM)
	for id: String in FROM_THE_FOREST:
		var old: HarvestableDefinition = (load(HarvestableDefinition.DIR + id + ".tres") as HarvestableDefinition).duplicate()
		old.regions = []
		old.places = {}
		old.patches_per_hectare = FROM_THE_FOREST[id]
		all.append(old)
	for def: HarvestableDefinition in all:
		if def.kind == "tree" or def.families_3d.is_empty() or not def.harvestable:
			continue
		for id: String in def.places:
			var c: Vector2 = WorldPlaces.centre(id)
			var rad: float = WorldPlaces.PLACES[id]["radius"]
			var made: int = 0
			for i: int in 60 * int(def.places[id]):
				if made >= int(def.places[id]):
					break
				if s._patch(def, c + Vector2.from_angle(s.grng.randf() * TAU) * s.grng.randf_range(rad * 0.5, rad + 8.0)) > 0:
					made += 1
		var wanted: int = roundi(def.patches_per_hectare * ForestTerrain.SIZE * ForestTerrain.DEEP / 10000.0)
		for i: int in wanted * 60:
			if wanted <= 0:
				break
			var p: Vector2 = GloamPlaces.any_spot(s.grng, 5.0)
			if e.farm(p) < 0.3 and s._gather_spot(def, p, true) and s._patch(def, p) > 0:
				wanted -= 1
		if wanted > 0:
			push_warning("No room for %d patches of %s" % [wanted, def.id])


# ---------------------------------------------------------------- grass

var _strips: Array[Dictionary] = []


func _cover() -> void:
	var many: int = int(ForestTerrain.DEEP / ForestScatter.CHUNK)
	_strips.resize(many)
	_mark_taken()
	ForestTerrain.parallel(_sow, many)
	_taken.clear()
	for strip: Dictionary in _strips:
		for name: String in strip:
			if not s.buckets.has(name):
				s.buckets[name] = {}
			var b: Dictionary = s.buckets[name]
			var n: int = 0
			for c: Vector2i in strip[name]:
				n += (strip[name][c] as Array).size()
				if b.has(c):
					(b[c] as Array).append_array(strip[name][c])
				else:
					b[c] = strip[name][c]
			var fam: String = name.substr(0, name.rfind("_"))
			s.counts[fam] = s.counts.get(fam, 0) + n
	_strips.clear()


## Half a metre squares nothing may grow in, because something stands there.
var _taken: PackedByteArray = []
const FINE: int = 2
const REEVE_FLOOR: float = 13.2


func _mark_taken() -> void:
	var wide: int = int(ForestTerrain.SIZE) * FINE
	var deep: int = int(ForestTerrain.DEEP) * FINE
	_taken.resize(wide * deep)
	var solid: Dictionary = s.grid["solid"]
	var floor_at: Vector2 = WorldPlaces.centre("threshing_floor")
	for c: Vector2i in solid:
		if c.x * 8.0 < ForestTerrain.WIDE - 8.0:
			continue
		var here: Array = solid[c]
		if c == Vector2i((floor_at / 8.0).floor()):  # nothing grows on the Reeve's stone floor
			here = here + [Vector3(floor_at.x, floor_at.y, REEVE_FLOOR)]
		for q: Vector3 in here:
			var x: float = (q.x - ForestTerrain.WIDE) * FINE
			var z: float = (q.y + ForestTerrain.TOP) * FINE
			var r: float = (q.z + 0.15) * FINE
			for gz: int in range(maxi(0, int(z - r)), mini(deep - 1, int(z + r)) + 1):
				for gx: int in range(maxi(0, int(x - r)), mini(wide - 1, int(x + r)) + 1):
					if (gx + 0.5 - x) * (gx + 0.5 - x) + (gz + 0.5 - z) * (gz + 0.5 - z) < r * r:
						_taken[gz * wide + gx] = 1


func _sow(k: int) -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = rng.seed + 7000 + k
	var out: Dictionary = {}
	var tufts: Dictionary[String, Array] = {}
	var top: float = -ForestTerrain.TOP + k * ForestScatter.CHUNK
	var x0: float = ForestTerrain.WIDE
	var z0: float = -ForestTerrain.TOP
	var cols: int = GloamTerrain.COLS
	var hs: PackedFloat32Array = e.heights
	var taken_wide: int = int(ForestTerrain.SIZE) * FINE
	var step: float = 0.62
	var z: float = top + 0.05
	while z < top + ForestScatter.CHUNK:
		var x: float = x0 - 0.6
		while x < ForestTerrain.EAST - 1.5:
			var px: float = maxf(x + r.randf() * 0.7 - 0.35, x0 + 0.001)
			var pz: float = clampf(z + r.randf() * 0.7 - 0.35, top, top + ForestScatter.CHUNK - 0.001)
			x += step
			var i: int = int((pz - z0) * 0.5 + 0.5) * _wide + int((px - x0) * 0.5 + 0.5)
			var shade: float = _shade[i]
			if r.randf() > 0.72 - 0.62 * shade or _taken[int((pz - z0) * FINE) * taken_wide + int((px - x0) * FINE)] == 1:
				continue
			var fx: float = px - x0
			var fz: float = pz - z0
			var ix: int = int(fx)
			var iz: int = int(fz)
			var at: int = iz * cols + ix
			if e._path[at] < 1.5 + r.randf() * 0.5 or e._pond[at] < 1.05 or e._brook[at] < 1.8 or e._farm[at] > 0.4 and r.randf() < 0.86 or e._place[at] > 0.6 and r.randf() < 0.7:
				continue
			var dx: float = hs[at + 1] - hs[at]
			var dz: float = hs[at + cols] - hs[at]
			if dx * dx + dz * dz > 0.3:
				continue
			var fam: String = _grass(_kind[i], shade, e._mist[at], px, pz, r)
			if fam == "":
				continue
			if not tufts.has(fam):
				tufts[fam] = _full(fam)
			var names: Array = tufts[fam]
			var name: String = names[r.randi() % names.size()]
			var scale: float = r.randf_range(0.85, 1.35) * (1.25 if fam.begins_with("grass") else 1.0)
			var yaw: float = r.randf() * TAU
			var cs: float = cos(yaw) * scale
			var sn: float = sin(yaw) * scale
			# Leans with the ground (its own up nearly the ground's), without the cost of turning a basis about.
			var up: Vector3 = Vector3(-dx * 0.8, 1.0, -dz * 0.8).normalized()
			var basis: Basis = Basis(Vector3(cs, (dx * cs - dz * sn) * 0.8, -sn), up * scale, Vector3(sn, (dx * sn + dz * cs) * 0.8, cs))
			var c: Vector2i = Vector2i(floori(px / ForestScatter.CHUNK), floori(pz / ForestScatter.CHUNK))
			var by: Dictionary = out.get(name, {})
			if by.is_empty():
				out[name] = by
			if not by.has(c):
				by[c] = []
			var low: float = hs[at] + dx * (fx - ix)
			var high: float = hs[at + cols] + (hs[at + cols + 1] - hs[at + cols]) * (fx - ix)
			(by[c] as Array).append(Transform3D(basis, Vector3(px, low + (high - low) * (fz - iz), pz)))
		z += step
	_strips[k] = out


## The forest's green grass still, with pale tufts of the fog's own in patches; under trees moss, ivy and bare litter.
func _grass(kind: String, shade: float, mist: float, x: float, z: float, r: RandomNumberGenerator) -> String:
	var roll: float = r.randf()
	if mist < 0.5:
		if shade > 0.5:
			return ["clover", "ivy", "grass", "fern"][r.randi() % 4] if roll < 0.75 else ""
		return ["grass", "grass_tall", "grass"][r.randi() % 3]
	match kind:
		"gloam_spruce", "gloam_yew":
			return "" if roll < 0.5 else ["ivycreep", "clover", "grass", "mosspad"][r.randi() % 4] if roll < 0.75 else "grass"
		"gloam_dead":
			return "" if roll < 0.3 else ["foggrass", "grass", "foggrass_tall"][r.randi() % 3]
		"gloam_alder", "gloam_wet":
			return ["foggrass_tall", "grass_tall", "grass", "foggrass"][r.randi() % 4]
	var patch: float = sin(x * 0.13 + sin(z * 0.09) * 2.0) + sin(z * 0.17)
	if patch > 1.2:
		return ["foggrass_tall", "foggrass", "grass_tall"][r.randi() % 3]
	if patch < -0.6:
		return ["grass_tall", "grass_tall", "grass"][r.randi() % 3]
	return ["grass", "grass", "grass_tall", "clover", "foggrass"][r.randi() % 5] if roll < 0.97 else "dock"
