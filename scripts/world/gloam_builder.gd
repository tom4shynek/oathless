class_name GloamBuilder
extends ForestLocations
## Builds the great places of the Gloamfields from GloamLayouts: the heart, what fences it in with a gate at each road,
## scenes in rings round it (each a band's ground, ForestScatter.outskirts), loose things between them. A copy is mirrored.


## How much of a soil shows in a great place, so that grass still grows between the houses.
const WORN: Dictionary = {GloamTerrain.CH_TRACK: 0.5, GloamTerrain.CH_YARD: 0.72, GloamTerrain.CH_GRAVE: 0.75}


func build_places() -> void:
	for id: String in GloamPlaces.ids():
		_raise_place(id)


func _raise_place(id: String) -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = hash(id) + s.srng.seed
	var c: Vector2 = WorldPlaces.centre(id)
	var radius: float = WorldPlaces.PLACES[id]["radius"]
	var plan: Dictionary = GloamLayouts.LAYOUTS[WorldPlaces.original(id)]
	var flip: bool = WorldPlaces.PLACES[id].get("flip", false)
	s.sites[id] = c
	for g: Array in plan["ground"]:
		t.paint(c, radius * float(g[1]) + 2.0, g[0], float(g[2]) * float(WORN.get(g[0], 1.0)), 0.35)
	for o: Array in plan["objects"]:
		_heart_piece(o, c, flip)
	_ring(plan, c, radius, r)
	_scenes(id, plan, c, radius, r)
	_loose(plan, c, radius, r, s.outskirts[id])


## A piece of the heart; one that stands in a road's way steps aside, or is left out if there is nowhere to.
func _heart_piece(o: Array, c: Vector2, flip: bool) -> void:
	var off: Vector2 = Vector2(o[1], o[2])
	var reach: float = minf(_reach(o[0], o[4] if o.size() > 4 else 1.0) * 0.85, 7.0) + 1.0
	if off.length() > 9.0:
		var found: bool = false
		for k: int in 13:
			var turn: float = (k + 1) / 2 * 0.09 * (1.0 if k % 2 == 0 else -1.0)
			var q: Vector2 = off.rotated(turn)
			if t.path_dist(c + turned(q, 0.0, flip)) > reach:
				off = q
				found = true
				break
		if not found:
			return
	var one: Array = o.duplicate()
	one[1] = off.x
	one[2] = off.y
	_set_up(one, c, 0.0, flip)


## The fence round it all, open where the roads come in; over them its gate.
func _ring(plan: Dictionary, c: Vector2, radius: float, r: RandomNumberGenerator) -> void:
	var kinds: Array = plan["ring"]
	if kinds.is_empty():
		return
	var at: float = radius - 1.5
	var gates: Array[float] = []
	for road: PackedVector2Array in t.east.paths:
		for i: int in road.size() - 1:
			if (road[i].distance_to(c) - at) * (road[i + 1].distance_to(c) - at) < 0.0:
				var hit: Vector2 = road[i].lerp(road[i + 1], absf(road[i].distance_to(c) - at) / maxf(0.01, absf(road[i].distance_to(c) - at) + absf(road[i + 1].distance_to(c) - at)))
				var a: float = (hit - c).angle()
				if not gates.any(func(g: float) -> bool: return absf(angle_difference(g, a)) * at < 9.0):
					gates.append(a)
	var step: float = plan["step"]
	var gate: String = plan["gate"]
	if gate != "":
		for a: float in gates:
			var model: Array = _resolved([gate], r)
			var p: Vector2 = c + Vector2.from_angle(a) * at
			_open_gate(model[0], p, fposmod(PI * 0.5 - a, TAU))
	var n: int = maxi(8, roundi(TAU * at / step))
	for k: int in n:
		var a: float = TAU * k / n
		if gates.any(func(g: float) -> bool: return absf(angle_difference(g, a)) * at < step * 0.5 + 3.4):
			continue
		if r.randf() > float(plan["share"]):
			continue
		var p: Vector2 = c + Vector2.from_angle(a) * (at + r.randf_range(-0.4, 0.4))
		if t.path_dist(p) < 3.4 or t.pond_dist(p) < 1.2 or t.brook_dist(p) < 3.6 or not s._free(p.x, p.y, 0.8):
			continue
		var one: Array = _resolved([kinds[r.randi() % kinds.size()], 0, 0, rad_to_deg(PI * 0.5 - a)], r)
		_set_up(one, p)
		if s.kinds.get((one[0] as String).substr(0, (one[0] as String).rfind("_")), "") == "bush":
			for q: float in [-1.6, 0.0, 1.6]:
				var b: Vector2 = p + Vector2.from_angle(a + PI * 0.5) * q
				s.obstacles.append(Vector3(b.x, b.y, 0.7))
				s._reserve(b.x, b.y, 0.9)


## A gate blocks only by its posts: what its footprint has nearer the middle than a man's width is walked through.
func _open_gate(model: String, p: Vector2, yaw: float) -> void:
	s.place(model, p.x, p.y, 1.0, 0.0, 0.0, yaw)
	for q: Array in _footprints.get(model, []):
		if absf(q[0]) < 1.3:
			continue
		var off: Vector3 = Basis(Vector3.UP, yaw) * Vector3(q[0], 0.0, q[1])
		s.obstacles.append(Vector3(p.x + off.x, p.y + off.z, minf(float(q[2]), absf(q[0]) - 0.9)))
		s._reserve(p.x + off.x, p.y + off.z, float(q[2]))


func _scenes(id: String, plan: Dictionary, c: Vector2, radius: float, r: RandomNumberGenerator) -> void:
	var spots: Array[Vector2] = []
	var all: Array = plan["scenes_of"]
	var heart: float = plan["heart"]
	var first: int = r.randi() % maxi(1, all.size())
	for k: int in plan["scenes"]:
		var scene: Array = all[(first + k) % all.size()]
		for attempt: int in 90:
			var at: Vector2 = c + Vector2.from_angle(r.randf() * TAU) * sqrt(r.randf_range(pow(heart + 4.0, 2.0), pow(radius - 6.0, 2.0)))
			var near: float = 11.5 if attempt < 50 else 9.6
			if t.path_dist(at) < 5.4 or t.pond_dist(at) < 1.5 or t.brook_dist(at) < 7.0 or spots.any(func(q: Vector2) -> bool: return q.distance_to(at) < near) or not s._free(at.x, at.y, 3.6):
				continue
			var d: Vector2 = (c - at).normalized()
			var turn: float = -atan2(-d.x, d.y) + r.randf_range(-0.35, 0.35)
			var flip: bool = r.randf() < 0.5
			for o: Array in scene:
				var one: Array = _resolved(o, r)
				var p: Vector2 = at + turned(Vector2(one[1], one[2]), turn, flip)
				if t.path_dist(p) > minf(_reach(one[0], 1.0), 5.0) * 0.7 + 1.4 and s._free(p.x, p.y, 0.5):
					_set_up(one, at, turn, flip)
			spots.append(at)
			t.paint(at, 5.0, GloamTerrain.CH_TRACK, 0.5, 0.3)
			break
	s.outskirts[id] = spots


func _loose(plan: Dictionary, c: Vector2, radius: float, r: RandomNumberGenerator, spots: Array) -> void:
	var pool: Array = plan["pool"]
	var weight: float = 0.0
	for e: Array in pool:
		weight += float(e[1])
	var made: int = 0
	for attempt: int in int(plan["count"]) * 14:
		if made >= int(plan["count"]):
			break
		var roll: float = r.randf() * weight
		var e: Array = pool[0]
		for q: Array in pool:
			roll -= float(q[1])
			if roll <= 0.0:
				e = q
				break
		var p: Vector2 = c + Vector2.from_angle(r.randf() * TAU) * sqrt(r.randf_range(0.09, 1.0)) * (radius - 1.0)
		var scale: float = r.randf_range(e[2], e[3])
		var one: Array = _resolved([e[0], 0.0, 0.0, r.randf_range(0.0, 360.0), scale], r)
		var reach: float = minf(_reach(one[0], scale), 3.0)
		if t.path_dist(p) < reach + 1.5 or t.pond_dist(p) < 1.25 or t.brook_dist(p) < 3.5 or not s._free(p.x, p.y, reach + 0.3, ["solid", "tree"]) or spots.any(func(q: Vector2) -> bool: return q.distance_to(p) < 3.2):
			continue
		_set_up(one, p)
		made += 1
