class_name ForestLocations
extends RefCounted
## Builds the places of WorldPlaces from LocationLayouts: the objects on the
## levelled ground, the ground's own look, the lamps, and what blocks the way.
## Big irregular things (the cave mouth, gates, colonnades) are walked round by
## their real outline: tools/world/bake_footprints.gd reads it off the models
## into footprints.json (circles at body height, in the model's own space).

const FOOTPRINTS: String = "res://assets/source_models/wildwood/footprints.json"
const GLOAM_FOOTPRINTS: String = "res://assets/source_models/gloam/footprints.json"
## Ground of each place: channel, radius as a share of the clearing, strength.
const GROUND: Dictionary = {
	"wolf_territory": [[ForestTerrain.CH_DIRT, 0.8, 0.6], [ForestTerrain.CH_FLOOR, 1.2, 0.8]],
	"ancient_ruins": [[ForestTerrain.CH_GRAVEL, 1.0, 0.75], [ForestTerrain.CH_MOSS, 1.2, 0.5]],
	"forest_cave": [[ForestTerrain.CH_GRAVEL, 1.2, 0.7], [ForestTerrain.CH_DIRT, 0.9, 0.7]],
	"ancient_forest_shrine": [[ForestTerrain.CH_MUD, 1.0, 0.75], [ForestTerrain.CH_FLOOR, 1.5, 0.9]],
	"bear_territory": [[ForestTerrain.CH_DIRT, 0.7, 0.6], [ForestTerrain.CH_MOSS, 1.1, 0.6]],
	"bandit_hideout": [[ForestTerrain.CH_DIRT, 1.0, 0.8], [ForestTerrain.CH_GRAVEL, 0.35, 0.6]],
	"old_battlefield": [[ForestTerrain.CH_DIRT, 1.0, 0.75], [ForestTerrain.CH_DRY, 1.2, 0.5]],
	"witch_hollow": [[ForestTerrain.CH_MUD, 0.8, 0.7], [ForestTerrain.CH_FLOOR, 1.4, 0.9]],
	"forsaken_hamlet": [[ForestTerrain.CH_DIRT, 1.0, 0.75], [ForestTerrain.CH_GRAVEL, 0.4, 0.6]],
	"blight_gate": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"weeping_pools": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"hollow_giant": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"bone_glade": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"thornheart": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"withered_circle": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"wardens_rest": [[ForestTerrain.CH_MOSS, 1.0, 0.7], [ForestTerrain.CH_FLOOR, 1.3, 0.9]],
	"guardian_hollow": [[ForestTerrain.CH_MUD, 0.9, 0.7], [ForestTerrain.CH_FLOOR, 1.35, 0.9], [ForestTerrain.CH_MOSS, 1.1, 0.5]],
	"ancient_grove": [[ForestTerrain.CH_MOSS, 1.1, 0.9], [ForestTerrain.CH_FLOOR, 0.9, 0.35]],
	"serpent_stones": [[ForestTerrain.CH_GRAVEL, 0.8, 0.65], [ForestTerrain.CH_MOSS, 1.2, 0.7]],
	"copper_mine": [[ForestTerrain.CH_GRAVEL, 1.0, 0.75], [ForestTerrain.CH_DIRT, 0.6, 0.6]],
	"iron_mine": [[ForestTerrain.CH_DIRT, 1.0, 0.8], [ForestTerrain.CH_GRAVEL, 0.5, 0.6]],
	"coal_mine": [[ForestTerrain.CH_MUD, 0.9, 0.7], [ForestTerrain.CH_GRAVEL, 0.6, 0.6], [ForestTerrain.CH_FLOOR, 1.3, 0.8]],
}

## Flat things no grass should grow through: their radius.
const COVERS: Dictionary = {"rune_dial": 1.9, "camp_bedroll": 1.0, "old_walk": 1.5, "hex_ring": 1.9, "dell_ring": 1.9, "war_spears": 1.3}

var s: ForestScatter
var t: ForestTerrain
var _footprints: Dictionary = {}
var _chests: Array[Vector2] = []


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain
	_footprints = JSON.parse_string(FileAccess.get_file_as_string(FOOTPRINTS))
	_footprints.merge(JSON.parse_string(FileAccess.get_file_as_string(GLOAM_FOOTPRINTS)))


## The places of the old square.
func build() -> void:
	_build_side(false)


## ... and those beyond its northern edge.
func build_north() -> void:
	_build_side(true)


## ... and the places added later (WorldPlaces "late": the mines), after the small finds and on random streams that
## are given back as they were, so that nothing else moves for them.
func build_late() -> void:
	var keep: Array[int] = [s.srng.state, s.grng.state]
	for id: String in WorldPlaces.PLACES:
		if WorldPlaces.PLACES[id].get("late", false) and not GloamPlaces.is_ours(id):  # those are GloamBuilder's
			var c: Vector2 = WorldPlaces.centre(id)
			var r: float = WorldPlaces.PLACES[id]["radius"]
			t.flatten(c, r - 2.0, 6.0)
			t.keep_clear(c, r)
			_place(id, c, r)
	s.srng.state = keep[0]
	s.grng.state = keep[1]


func _build_side(north: bool) -> void:
	for id: String in WorldPlaces.PLACES:
		if (WorldPlaces.centre(id).y < -t.HALF) != north or WorldPlaces.PLACES[id].get("late", false):
			continue
		_place(id, WorldPlaces.centre(id), WorldPlaces.PLACES[id]["radius"])


func _place(id: String, c: Vector2, radius: float) -> void:
	var original: String = WorldPlaces.original(id)
	var layout: Dictionary = LocationLayouts.LAYOUTS[original]
	var flip: bool = WorldPlaces.PLACES[id].get("flip", false)
	s.sites[id] = c
	var outskirts: Dictionary = PlaceOutskirts.OUTSKIRTS.get(original, {})
	var worn: float = float(outskirts["heart"]) + 4.0 if not outskirts.is_empty() else radius
	for g: Array in GROUND[original]:
		t.paint(c, worn * float(g[1]) + 3.0, g[0], g[2], 0.45)
	for o: Array in layout["objects"]:
		_set_up(o, c, 0.0, flip)
	for l: Array in layout["lamps"]:
		_lamp(l, c, 0.0, flip)
	if not outskirts.is_empty():
		_outskirts(id, c, radius, outskirts, GROUND[original])


## The clearing round the old heart: clusters (where more of the place's folk will stand) and loose things, never on
## the paths in, the cliffs, the water or each other. Its own random stream for each place.
func _outskirts(id: String, c: Vector2, radius: float, spec: Dictionary, ground: Array) -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = hash(id) + s.srng.seed
	var heart: float = spec["heart"]
	var spots: Array[Vector2] = []
	for chest: Array in WorldChests3D.all_spots():  # the place's own chests keep their ground
		if chest[1] == id:
			_chests.append(c + (chest[2] as Vector2))
	var clusters: Array = spec["clusters"]
	var start: float = r.randf() * TAU
	for k: int in PlaceOutskirts.BANDS:
		var cluster: Array = clusters[k % clusters.size()]
		for attempt: int in 24:
			var a: float = start + TAU * k / PlaceOutskirts.BANDS + r.randf_range(-0.5, 0.5)
			var at: Vector2 = c + Vector2.from_angle(a) * r.randf_range(heart + 4.0, maxf(heart + 5.0, radius - 4.5))
			if not _room_for(at, 4.2, c) or spots.any(func(q: Vector2) -> bool: return q.distance_to(at) < 9.0):
				continue
			var d: Vector2 = (c - at).normalized()
			var turn: float = -atan2(-d.x, d.y)  # +Z of the cluster towards the middle
			for o: Array in cluster:
				var one: Array = _resolved(o, r)
				var p: Vector2 = at + turned(Vector2(one[1], one[2]), turn, false)
				if _room_for(p, _reach(one[0], one[4] if one.size() > 4 else 1.0), c, 0.4):
					_set_up(one, at, turn)
			spots.append(at)
			t.keep_clear(at, 4.6)
			for g: Array in ground:
				t.paint(at, 5.5 * float(g[1]) + 1.0, g[0], g[2] * 0.85, 0.4)
			break
	s.outskirts[id] = spots
	var pool: Array = spec["pool"]
	var weight: float = 0.0
	for e: Array in pool:
		weight += float(e[1])
	var made: int = 0
	var wanted: int = roundi(float(spec["count"]) * 1.4)
	for attempt: int in wanted * 12:
		if made >= wanted:
			break
		var roll: float = r.randf() * weight
		var e: Array = pool[0]
		for q: Array in pool:
			roll -= float(q[1])
			if roll <= 0.0:
				e = q
				break
		var p: Vector2 = c + Vector2.from_angle(r.randf() * TAU) * sqrt(r.randf_range(pow(heart / radius, 2.0), 1.0)) * (radius + 2.0)
		var scale: float = r.randf_range(e[2], e[3])
		var one: Array = _resolved([e[0], 0.0, 0.0, r.randf_range(0.0, 360.0), scale], r)
		if not _room_for(p, _reach(one[0], scale), c, 0.6) or spots.any(func(q: Vector2) -> bool: return q.distance_to(p) < 4.6):
			continue
		_set_up(one, p)
		made += 1


## A family name of the pool or a cluster turned into one of its models.
func _resolved(o: Array, r: RandomNumberGenerator) -> Array:
	var one: Array = o.duplicate()
	var name: String = one[0]
	if not name.substr(name.rfind("_") + 1).is_valid_int():
		var names: Array = s.families.get(name, [])
		one[0] = names[r.randi() % names.size()] if not names.is_empty() else name
	return one


## How far a model reaches from its middle (by its footprint), at a scale.
func _reach(model: String, scale: float) -> float:
	var reach: float = 0.7
	for q: Array in _footprints.get(model, []):
		reach = maxf(reach, Vector2(q[0], q[1]).length() + float(q[2]))
	return reach * scale


## Level, dry, off the paths and cliffs and free of what stands there already.
func _room_for(p: Vector2, reach: float, middle: Vector2, gap: float = 1.0) -> bool:
	if not s._inside(p.x, p.y, reach + 2.0) or t.slope(p.x, p.y) > 0.16 or t.pond_dist(p) < 1.3 or t.brook_dist(p) < reach + 2.0 or t.crag_mask(p) > 0.05 \
			or t.plateau_mask(p) > 0.05 and t.plateau_mask(middle) < 0.5:
		return false
	if t.path_dist(p) < reach + 1.6 and p.distance_to(middle) > 6.0:
		return false
	if _chests.any(func(q: Vector2) -> bool: return q.distance_to(p) < reach + 1.6):
		return false
	return s._free(p.x, p.y, reach + gap, ["solid", "tree"])


## A layout's offset in a place that is turned by `turn` and maybe mirrored.
static func turned(off: Vector2, turn: float, flip: bool) -> Vector2:
	return Vector2(-off.x if flip else off.x, off.y).rotated(-turn)


## One object of a layout round `c`.
func _set_up(o: Array, c: Vector2, turn: float = 0.0, flip: bool = false, tilt: float = 0.0) -> void:
	var p: Vector2 = c + turned(Vector2(o[1], o[2]), turn, flip)
	var yaw: float = fposmod(deg_to_rad(-o[3] if flip else o[3]) + turn, TAU)
	var scale: float = o[4] if o.size() > 4 else 1.0
	var ref: Array = s.place(o[0], p.x, p.y, scale, tilt, -float(o[5]) if o.size() > 5 else 0.0, yaw)
	var kind: String = s.kinds.get(String(o[0]).substr(0, String(o[0]).rfind("_")), "")
	if s.is_gloam(o[0]):
		_shine(o[0], p, scale)
		if kind == "tree":
			GloamLand.stand_tree(s, ref, o[0], p, scale)
			return
		if String(o[0]).begins_with("ore_") or BROKEN_UP.has(String(o[0]).substr(0, String(o[0]).rfind("_"))):
			kind = "ore"
	if kind == "ore" or kind == "herb":
		_gatherable(ref, p, scale, kind == "ore")
		return
	if String(o[0]).begins_with("elder"):
		s.trees.append(Vector3(p.x, p.y, 4.0 * scale))
		_gatherable(ref, p, scale, true)
		return
	if String(o[0]).begins_with("gob_firepit"):
		s.fire_spots.append(p)
	_block(o[0], p, yaw, scale)


## Field stones and peat of the Gloamfields that a pickaxe takes apart.
const BROKEN_UP: PackedStringArray = ["fieldrock", "mossrock", "rockheap", "peat_stack"]


## Lanterns, candles and fires of the Gloamfields' kit bring their own light (GloamLayouts.LIGHTS, FIRES).
func _shine(model: String, p: Vector2, scale: float) -> void:
	var fam: String = model.substr(0, model.rfind("_"))
	if GloamLayouts.FIRES.has(fam):
		s.small_fires.append(Vector3(p.x, GloamLayouts.FIRES[fam], p.y))
	elif GloamLayouts.LIGHTS.has(fam):
		var l: Array = GloamLayouts.LIGHTS[fam]
		s.lamps.append({"pos": Vector3(p.x, t.height(p.x, p.y) + float(l[0]) * scale, p.y + 0.3), "color": l[1], "energy": l[2], "range": l[3]})


func _lamp(l: Array, c: Vector2, turn: float = 0.0, flip: bool = false) -> void:
	var at: Vector2 = c + turned(Vector2(l[0], l[2]), turn, flip)
	s.lamps.append({"pos": Vector3(at.x, t.height(at.x, at.y) + float(l[1]), at.y), "color": l[3], "energy": l[4], "range": l[5]})


## An ore or herb of the layout can be gathered like any other.
func _gatherable(ref: Array, p: Vector2, scale: float, solid: bool) -> void:
	var radius: float = 0.7 * scale
	s._reserve(p.x, p.y, radius if solid else 0.3)
	if solid:
		s.obstacles.append(Vector3(p.x, p.y, radius))
	s._harvestable(ref, p.x, p.y, s.obstacles.size() - 1 if solid else -1)


## Obstacles and kept-free ground along the object's outline.
func _block(model: String, p: Vector2, yaw: float, scale: float) -> void:
	var circles: Array = _footprints.get(model, [])
	var reach: float = 0.0
	for q: Array in circles:
		var off: Vector3 = Basis(Vector3.UP, yaw) * Vector3(q[0], 0.0, q[1]) * scale
		var at: Vector2 = p + Vector2(off.x, off.z)
		var r: float = float(q[2]) * scale
		s.obstacles.append(Vector3(at.x, at.y, r))
		s._reserve(at.x, at.y, r)
		s._reserve(at.x, at.y, r + 0.4, "under")
		s._reserve(at.x, at.y, r, "tree")
		reach = maxf(reach, Vector2(off.x, off.z).length() + r)
	if reach > 0.0:
		s.built.append(Vector3(p.x, p.y, clampf(reach * 0.75, 0.6, 5.0)))
	else:
		s._reserve(p.x, p.y, COVERS.get(model.substr(0, model.rfind("_")), 0.8))
