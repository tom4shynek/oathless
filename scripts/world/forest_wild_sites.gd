class_name ForestWildSites
extends ForestLocations
## Scatters the finds of WildSiteLayouts through the woods so that there is always
## something behind the next trees: each copy takes the emptiest fitting spot out of a
## handful of random ones, gets level ground, keeps the trees off and is turned a little
## or mirrored. Has its own random stream. The results stand in ForestScatter.wild_sites,
## where the spawns, the chests and the maps find them.

## Where a kind can stand, besides the woods of WorldPlaces.WOODS by their kind:
## any wood, beside a road, right at its edge, at the water, on a heath hill.
const HABITATS: PackedStringArray = ["wood", "road", "verge", "shore", "hill"]
const TRIES: int = 500
## Fitting spots compared for each copy.
const CHOICE: int = 14
## Free woods between two finds, at least.
const GAP: float = 9.0
const FROM_SPAWN: float = 27.0
## Nobody hostile lives closer than this to the Clearing.
const SAFE: float = 62.0
## Camps and the like from this radius on stand twice as big as their layout (its pieces once more round it), with twice the folk.
const GROWN_FROM: float = 6.0
const GROWTH: float = 1.4
## The world is twice as big as when the counts were written; small finds come yet a little more often.
const MORE: float = 2.0
const MORE_SMALL: float = 2.5

var rng: RandomNumberGenerator = RandomNumberGenerator.new()


func build() -> void:
	rng.seed = s.srng.seed + 7070
	var ids: Array = WildSiteLayouts.SITES.keys()
	ids.sort_custom(func(a: String, b: String) -> bool:  # the big ones first, while there is room
		var ra: float = WildSiteLayouts.SITES[a]["radius"]
		var rb: float = WildSiteLayouts.SITES[b]["radius"]
		return ra > rb if ra != rb else a < b)
	for id: String in ids:
		var def: Dictionary = WildSiteLayouts.SITES[id]
		var grown: bool = float(def["radius"]) >= GROWN_FROM
		if grown:
			def = def.duplicate()
			def["heart"] = def["radius"]
			def["radius"] = float(def["radius"]) * GROWTH
		for n: int in roundi(float(def["count"]) * (MORE if grown else MORE_SMALL)):
			var p: Vector2 = _find(id, def)
			if p == Vector2.INF:
				push_warning("No room for %s %d" % [id, n])
				break
			_raise(id, def, n, p)


func _raise(id: String, def: Dictionary, n: int, p: Vector2) -> void:
	var radius: float = def["radius"]
	var turn: float = rng.randf_range(-0.5, 0.5)
	var flip: bool = rng.randf() < 0.5
	var tilt: float = def.get("tilt", 0.0)
	if radius > 3.0:
		t.flatten(p, radius, 3.5)
	t.keep_clear(p, radius)
	t.keep_clear(p + Vector2(0.0, radius * 0.5 + 2.5), radius * 0.7 + 1.0)  # no crowns between it and the camera
	for g: Array in def["ground"]:
		t.paint(p, radius * float(g[1]) + 1.0, g[0], g[2], 0.4)
	for o: Array in def["objects"]:
		var one: Array = o.duplicate()
		if one[0] is Array:
			one[0] = (o[0] as Array)[n % (o[0] as Array).size()]
		_set_up(one, p, turn, flip, tilt)
	for l: Array in def.get("lamps", []):
		_lamp(l, p, turn, flip)
	for f: Array in def.get("fires", []):
		var at: Vector2 = p + turned(Vector2(f[0], f[1]), turn, flip)
		s.small_fires.append(Vector3(at.x, f[2] if f.size() > 2 else 0.0, at.y))
	if def.has("heart"):
		_grow(def, n, p, turn, flip)
	var bands: Array = def["bands"]
	var chests: Array = def["chests"]
	var band: Array = bands[n % bands.size()]
	if p.distance_to(ForestTerrain.CLEARING_C) < SAFE:
		band = []
	s.wild_sites.append({"id": id, "name": def["name"], "at": p, "radius": radius, "band": band, "chest": chests[n % chests.size()],
		"chest_at": p + turned(def.get("chest_at", Vector2.ZERO), turn, flip), "found": false, "grown": def.has("heart")})


## Round a camp grown bigger: its own pieces once more (not its fire or what stands in its middle), in the ring outside.
func _grow(def: Dictionary, n: int, p: Vector2, turn: float, flip: bool) -> void:
	var heart: float = def["heart"]
	var radius: float = def["radius"]
	var pieces: Array = []
	for o: Array in def["objects"]:
		if Vector2(o[1], o[2]).length() > 2.2 and not String(o[0] if o[0] is String else o[0][0]).begins_with("gob_firepit"):
			pieces.append(o)
	if pieces.is_empty():
		return
	var made: int = 0
	for attempt: int in pieces.size() * 10:
		if made >= pieces.size():
			break
		var o: Array = pieces[(made + attempt) % pieces.size()].duplicate()
		if o[0] is Array:
			o[0] = (o[0] as Array)[(n + made + 1) % (o[0] as Array).size()]
		var at: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(heart * 0.95, radius)
		o[1] = 0.0
		o[2] = 0.0
		o[3] = float(o[3]) + rng.randf_range(-40.0, 40.0) + (180.0 if (at - p).dot(Vector2(0, 1).rotated(-turn)) > 0.0 else 0.0)
		if not _room_for(at, _reach(o[0], o[4] if o.size() > 4 else 1.0), p, 0.5):
			continue
		_set_up(o, at, turn, flip, def.get("tilt", 0.0))
		made += 1


## The fitting spot farthest from everything found so far.
func _find(id: String, def: Dictionary) -> Vector2:
	var best: Vector2 = Vector2.INF
	var best_room: float = -1.0
	var left: int = CHOICE
	var where: Array = def["where"]
	for k: int in TRIES:
		var p: Vector2 = _candidate(where[rng.randi() % where.size()], def["radius"])
		if p == Vector2.INF or not _fits(p, def["radius"], 0.2 if def.has("tilt") else 0.07):
			continue
		var room: float = _room(id, p, def["radius"])
		if room < (GAP if float(def["radius"]) > 1.0 else 6.0):
			continue
		if room > best_room:
			best_room = room
			best = p
		left -= 1
		if left == 0:
			break
	return best


## Distance from the edge of the site to the next built thing; others of its kind count as nearer.
func _room(id: String, p: Vector2, radius: float) -> float:
	var room: float = p.distance_to(ForestTerrain.CLEARING_C) - radius - 4.0
	for site: Dictionary in s.wild_sites:
		var d: float = p.distance_to(site["at"]) - radius - float(site["radius"])
		room = minf(room, d * (0.35 if site["id"] == id else 1.0))
	for key: String in s.sites:
		room = minf(room, p.distance_to(s.sites[key]) - radius - 9.0)
	return room


func _candidate(habitat: String, radius: float) -> Vector2:
	var any: Vector2 = ForestTerrain.any_spot(rng, radius + 9.0)
	var path: float = t.path_dist(any)
	match habitat:
		"wood":
			return any if path > radius + 4.0 else Vector2.INF
		"road":
			return any if path > radius + 2.0 and path < radius + 6.0 else Vector2.INF
		"verge":
			var road: PackedVector2Array = t.paths[rng.randi() % WorldPlaces.PATHS.size()]
			var k: int = rng.randi() % (road.size() - 1)
			var side: Vector2 = (road[k + 1] - road[k]).orthogonal().normalized() * (2.7 if rng.randf() < 0.5 else -2.7)
			var by: Vector2 = road[k].lerp(road[k + 1], rng.randf()) + side
			return by if t.path_dist(by) > 2.2 else Vector2.INF
		"hill":
			var hill: Vector3 = ForestTerrain.HILLS[rng.randi() % ForestTerrain.HILLS.size()]
			return Vector2(hill.x, hill.y) + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * hill.z * 0.8
		"shore":
			var pond: Dictionary = WorldPlaces.PONDS[rng.randi() % WorldPlaces.PONDS.size()]
			var by: Vector2 = (pond["at"] as Vector2) + Vector2.from_angle(rng.randf() * TAU) * ((pond["size"] as Vector2) + Vector2.ONE * (radius + 1.9))
			return by if t.path_dist(by) > radius + 1.5 else Vector2.INF
	var woods: Array[Dictionary] = WorldPlaces.WOODS.filter(func(w: Dictionary) -> bool: return w["kind"] == habitat)
	var wood: Dictionary = woods[rng.randi() % woods.size()]
	var q: Vector2 = (wood["at"] as Vector2) + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * float(wood["radius"])
	return q if t.path_dist(q) > radius + 2.0 else Vector2.INF


## Level enough, dry, not in a meadow, a place or anything already built.
func _fits(p: Vector2, radius: float, steep: float) -> bool:
	if not s._inside(p.x, p.y, radius + 7.0) or p.distance_to(ForestTerrain.CLEARING_C) < FROM_SPAWN \
			or WorldPlaces.at(p, radius + 6.0) != "" or p.distance_to(ForestTerrain.ENCAMP_C) < ForestTerrain.ENCAMP_R + radius + 9.0:
		return false
	if t.brook_dist(p) < minf(radius + 3.5, ForestTerrain.PATH_FIELD_MAX):
		return false
	var low: float = INF
	var high: float = -INF
	for k: int in 9:
		var q: Vector2 = p if k == 8 else p + Vector2.from_angle(TAU * k / 8.0) * (radius + 1.0)
		if t.slope(q.x, q.y) > steep or t.pond_dist(q) < 1.04 or t.brook_dist(q) < 3.5 or t.opening_mask(q) > 0.45:
			return false
		if not s._free(q.x, q.y, 1.2 if k < 8 else minf(radius, 7.0), ["solid", "under", "tree"]):
			return false
		low = minf(low, t.height(q.x, q.y))
		high = maxf(high, t.height(q.x, q.y))
	return high - low < (0.5 + radius * 0.14) * steep / 0.07
