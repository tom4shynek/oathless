class_name GloamSites
extends ForestWildSites
## The small finds of the Gloamfields (GloamSiteLayouts), found room like the forest's: beside roads, in woods, on pastures.

var _mine: PackedVector3Array = []  # x, z, radius
var _ids: PackedStringArray = []
var _roads: Array[PackedVector2Array] = []


func build() -> void:
	rng.seed = s.srng.seed + 17070
	_roads = t.east.paths
	var all: Dictionary = GloamSiteLayouts.SITES
	var ids: Array = all.keys()
	ids.sort_custom(func(a: String, b: String) -> bool: return float(all[a]["radius"]) > float(all[b]["radius"]) if all[a]["radius"] != all[b]["radius"] else a < b)
	for id: String in ids:
		var def: Dictionary = (all[id] as Dictionary).duplicate()
		var grown: bool = float(def["radius"]) >= GROWN_FROM
		if grown:
			def["heart"] = def["radius"]
			def["radius"] = float(def["radius"]) * GROWTH
		for n: int in roundi(float(def["count"]) * 2.0):
			var p: Vector2 = _find(id, def)
			if p == Vector2.INF:
				push_warning("No room for %s %d" % [id, n])
				break
			_raise(id, def, n, p)
			_mine.append(Vector3(p.x, p.y, def["radius"]))
			_ids.append(id)


func _room(id: String, p: Vector2, radius: float) -> float:
	var room: float = 999.0
	for i: int in _mine.size():
		var q: Vector3 = _mine[i]
		var dx: float = absf(q.x - p.x)
		var dz: float = absf(q.y - p.y)
		if dx > 240.0 or dz > 240.0 or maxf(dx, dz) - radius - q.z > room and _ids[i] != id:
			continue
		var d: float = sqrt(dx * dx + dz * dz) - radius - q.z
		room = minf(room, d * 0.35 if _ids[i] == id else d)
	return room


func _candidate(habitat: String, radius: float) -> Vector2:
	var any: Vector2 = GloamPlaces.any_spot(rng, radius + 9.0)
	var path: float = t.path_dist(any)
	match habitat:
		"wood":
			return any if path > radius + 4.0 and t.east.density(any) > 0.1 else Vector2.INF
		"pasture":
			return any if path > radius + 3.0 and t.east.region(any) in ["gloam_pasture", "gloam_copse"] else Vector2.INF
		"road":
			return any if path > radius + 2.0 and path < radius + 6.0 else Vector2.INF
		"verge":
			var road: PackedVector2Array = _roads[3 + rng.randi() % (_roads.size() - 3)]
			var k: int = rng.randi() % (road.size() - 1)
			var by: Vector2 = road[k].lerp(road[k + 1], rng.randf()) + (road[k + 1] - road[k]).orthogonal().normalized() * (3.0 if rng.randf() < 0.5 else -3.0)
			return by if t.path_dist(by) > 2.4 else Vector2.INF
		"shore":
			var pond: Dictionary = GloamPlaces.PONDS[1 + rng.randi() % (GloamPlaces.PONDS.size() - 1)]
			var by: Vector2 = (pond["at"] as Vector2) + Vector2.from_angle(rng.randf() * TAU) * ((pond["size"] as Vector2) + Vector2.ONE * (radius + 1.9))
			return by if t.path_dist(by) > radius + 1.5 else Vector2.INF
	var woods: Array[Dictionary] = GloamPlaces.WOODS.filter(func(w: Dictionary) -> bool: return w["kind"] == habitat)
	var wood: Dictionary = woods[rng.randi() % woods.size()]
	var q: Vector2 = (wood["at"] as Vector2) + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * float(wood["radius"])
	return q if t.path_dist(q) > radius + 2.0 else Vector2.INF


func _fits(p: Vector2, radius: float, steep: float) -> bool:
	if p.x < GloamPlaces.FROM + 20.0 or not s._inside(p.x, p.y, radius + 5.0) or WorldPlaces.at(p, radius + 6.0, true) != "" or t.brook_dist(p) < minf(radius + 3.5, 20.0):
		return false
	var low: float = INF
	var high: float = -INF
	for k: int in 9:
		var q: Vector2 = p if k == 8 else p + Vector2.from_angle(TAU * k / 8.0) * (radius + 1.0)
		if t.slope(q.x, q.y) > steep * 1.3 or t.pond_dist(q) < 1.04 or t.east.farm(q) > 0.02 or t.east.ridge(q) > 0.0:
			return false
		if not s._free(q.x, q.y, 1.2 if k < 8 else minf(radius, 7.0), ["solid", "under", "tree"]):
			return false
		low = minf(low, t.height(q.x, q.y))
		high = maxf(high, t.height(q.x, q.y))
	return high - low < (0.5 + radius * 0.14) * steep / 0.05
