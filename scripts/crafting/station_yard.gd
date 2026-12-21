class_name StationYard
extends RefCounted
## The yard by the Old Homestead: trodden ground, two lamps, the Waystone. The player's crafting stations are his to
## make and put up anywhere (BuildMode); in journeys without the main story, and in those begun when stations still had
## their places, they stand here in an arc open to the camera (`ForestScatter.stations`, WorldStations3D).
##
## Runs last in ForestScatter: it only takes plants away and adds its own
## things, so nothing else in the world moves.

## Station, offset from the cottage (m), yaw in degrees (0 = front to the camera).
const SPOTS: Array[Array] = [
	["tanning_rack", Vector2(-12.6, -1.6), 22.0], ["workbench", Vector2(-9.2, -3.0), 8.0], ["furnace", Vector2(-5.9, -2.6), -6.0],
	["weapon_station", Vector2(-16.0, -2.0), 30.0], ["armor_station", Vector2(-17.2, 1.9), 52.0],
	["alchemy_table", Vector2(-14.9, 5.6), 48.0], ["enchanting_table", Vector2(-13.0, 9.4), 26.0], ["arcane_station", Vector2(-10.6, 5.6), 8.0],
	["cooking_station", Vector2(-5.4, 8.4), -16.0], ["builder_bench", Vector2(-3.0, 12.6), -8.0],
]
const LAMPS: Array[Array] = [[Vector2(-11.0, -1.4), 60.0], [Vector2(-3.6, 5.2), 200.0]]
const LAMP_LIGHT: Vector3 = Vector3(0.7, 1.9, 0.0)
const CLEARED: PackedStringArray = ["fence", "fern", "sapling", "bush", "juniper", "dead_bush", "berry_bush", "roots"]
const MIDDLE: Vector2 = Vector2(-9.2, 3.2)
## The Waystone (tools/blender/waystone.py) and its blue light: beside the cottage, in front of it on the
## side away from the well (WAY_SPOT: metres along the cottage's front and to its side), moved only as
## far as it must to have ROOM round it; its face to the camera.
## `--waystone=NN` on the command line stands another of the proposals there (for pictures).
const WAYSTONE: String = "waystone_01"
const ROOM: float = 1.9
const WAY_SPOT: Vector2 = Vector2(3.6, 6.4)
const WAYSTONE_LIGHT: Color = Color("#6cb8ff")
## No fence of the cottage runs through the yard.
const YARD_RADIUS: float = 11.5

var s: ForestScatter
var t: ForestTerrain


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain


func build() -> void:
	if not s.sites.has("homestead"):
		return
	var home: Vector2 = s.sites["homestead"]
	var first: int = s.obstacles.size()
	var kinds: Dictionary[String, StationDefinition] = StationDefinition.load_all()
	for spot: Array in SPOTS:
		_stand(kinds[spot[0]], home + spot[1], deg_to_rad(spot[2]), home + MIDDLE)
	var stood: int = s.obstacles.size()
	_clear_fences(home + MIDDLE, YARD_RADIUS)
	# The clearing's old fireplace is bare ground: the campfire is the player's to put up, there or elsewhere.
	var fire: Vector2 = t.CLEARING_C + Vector2(1.5, 1.0)
	_clear(fire, 1.6)
	for i: int in s.obstacles.size():  # nothing burns there by itself: it blocks no more (the others keep their numbers)
		if Vector2(s.obstacles[i].x, s.obstacles[i].y).distance_to(fire) < 0.1:
			s.obstacles[i].z = 0.0
	s.stations.append({"id": "campfire", "at": fire, "yaw": 0.0})
	for lamp: Array in LAMPS:
		var p: Vector2 = home + lamp[0]
		var yaw: float = deg_to_rad(lamp[1])
		_clear(p, 0.4)
		s.place("camp_lamp_01", p.x, p.y, 1.0, 0.0, 0.05, yaw)
		s.obstacles.append(Vector3(p.x, p.y, 0.2))
		var light: Vector3 = Basis(Vector3.UP, yaw) * LAMP_LIGHT
		s.lamps.append({"pos": Vector3(p.x + light.x, t.height(p.x, p.y) + light.y, p.y + light.z), "color": Color("#ffb060"), "energy": 4.0, "range": 8.5})
	_waystone(home)
	for i: int in stood - first:  # the lamps and the Waystone kept clear of them; a station blocks the way only where it is put up
		s.obstacles.remove_at(first)


## The stone that takes the player home: cleared ground, a path to the yard, a soft blue light. Its place is `sites["waystone"]`.
func _waystone(home: Vector2) -> void:
	var model: String = WAYSTONE
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--waystone="):
			model = "waystone_" + arg.substr(11)
	var f: Vector2 = (ForestTerrain.CLEARING_C - home).normalized()  # where the cottage looks (ForestSettlement)
	var door: Vector2 = home + f * 3.0
	var p: Vector2 = _open_ground(home + f * WAY_SPOT.x + f.orthogonal() * WAY_SPOT.y)
	var yaw: float = 0.0
	_clear(p, 2.6)
	_clear_fences(p, 3.0)
	s.place(model, p.x, p.y, 1.0, 0.0, 0.05, yaw)
	s.obstacles.append(Vector3(p.x, p.y, 1.3))
	s._reserve(p.x, p.y, 2.2)
	s.sites["waystone"] = p
	t.paint(p, 2.6, t.CH_DIRT, 0.6, 0.4)
	var steps: int = ceili(p.distance_to(door) / 0.8)
	for k: int in steps + 1:
		t.paint(p.lerp(door, float(k) / steps), 1.2, t.CH_DIRT, 0.5, 0.2)
	s.lamps.append({"pos": Vector3(p.x, t.height(p.x, p.y) + 1.6, p.y), "color": WAYSTONE_LIGHT, "energy": 2.2, "range": 7.0})


func _open_ground(near: Vector2) -> Vector2:
	for ring: int in range(0, 16):
		var r: float = ring * 0.6
		var n: int = maxi(1, int(r * 3.0))
		for k: int in n:
			var q: Vector2 = near + Vector2(0, r).rotated(TAU * k / n)
			if t.slope(q.x, q.y) > 0.3 or t.brook_dist(q) < 3.0:
				continue
			var free: bool = true
			for o: Vector3 in s.obstacles:
				if absf(o.x - q.x) < ROOM + 3.0 and absf(o.y - q.y) < ROOM + 3.0 and Vector2(o.x, o.y).distance_to(q) < o.z + ROOM:
					free = false
					break
			if free:
				return q
	return near


func _stand(def: StationDefinition, p: Vector2, yaw: float, middle: Vector2) -> void:
	var side: Vector2 = Vector2(cos(yaw), -sin(yaw))
	_clear(p, def.half_size.x + 0.5)
	_clear(p + Vector2(sin(yaw), cos(yaw)) * (def.half_size.y + 0.6), 1.0)
	s.stations.append({"id": def.id, "at": p, "yaw": yaw})
	# A row of round obstacles as long as the station.
	var r: float = def.half_size.y
	var reach: float = maxf(0.0, def.half_size.x - r)
	var n: int = maxi(1, ceili(reach * 2.0 / r) + 1) if reach > 0.05 else 1
	for k: int in n:
		var q: Vector2 = p + side * (lerpf(-reach, reach, float(k) / (n - 1)) if n > 1 else 0.0)
		s.obstacles.append(Vector3(q.x, q.y, r))
		s._reserve(q.x, q.y, r + 0.2)
	# Trodden ground round it and a path to the middle of the yard.
	t.paint(p, def.half_size.x + 1.7, t.CH_DIRT, 0.85, 0.35)
	var steps: int = ceili(p.distance_to(middle) / 0.8)
	for k: int in steps + 1:
		t.paint(p.lerp(middle, float(k) / steps), 1.5, t.CH_DIRT, 0.7, 0.2)


## Grass, undergrowth and fence posts out of the way; plants to pick are forgotten too.
func _clear(p: Vector2, radius: float) -> void:
	const CHUNK: float = ForestScatter.CHUNK
	var left: Array[Dictionary] = []
	for ref: Dictionary in s.harvest_refs:
		if (ref["pos"] as Vector2).distance_squared_to(p) < radius * radius:
			_hide(s.buckets[ref["name"]][ref["chunk"]], ref["index"])
		else:
			left.append(ref)
	s.harvest_refs = left
	for name: String in s.buckets:
		var family: String = name.substr(0, name.rfind("_"))
		if not ForestScatter.SMALL.has(family) and not CLEARED.has(family):
			continue
		var near: float = radius + (0.7 if family == "fence" else 0.0)
		for x: int in range(floori((p.x - near) / CHUNK), floori((p.x + near) / CHUNK) + 1):
			for z: int in range(floori((p.y - near) / CHUNK), floori((p.y + near) / CHUNK) + 1):
				var at: Array = s.buckets[name].get(Vector2i(x, z), [])
				for i: int in at.size():
					var o: Vector3 = (at[i] as Transform3D).origin
					if Vector2(o.x, o.z).distance_squared_to(p) < near * near:
						_hide(at, i)


func _clear_fences(p: Vector2, radius: float) -> void:
	for name: String in s.buckets:
		if not name.begins_with("fence_"):
			continue
		for at: Array in s.buckets[name].values():
			for i: int in at.size():
				var o: Vector3 = (at[i] as Transform3D).origin
				if Vector2(o.x, o.z).distance_to(p) < radius:
					_hide(at, i)


func _hide(at: Array, index: int) -> void:
	at[index] = Transform3D(Basis().scaled(Vector3.ZERO), (at[index] as Transform3D).origin)
