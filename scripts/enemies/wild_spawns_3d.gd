class_name WildSpawns3D
extends EnemyBands3D
## The animals and monsters of Wildwood outside the goblin camps: every
## SpawnGroup in data/spawns gets its bands, at its place or in its habitat.

const DIR: String = "res://data/spawns/"
## Wild bands keep this far from the named places and the encampment.
const PLACE_MARGIN: float = 14.0
## A cleared camp or ruin stays empty this long.
const SITE_RESPAWN: float = 420.0

## Empty = all of DIR.
@export var groups: Array[SpawnGroup] = []
## Group id of each band.
var band_group: PackedStringArray = []


func setup(p_world: ForestWorld, p_player: Player3D, goblins: EnemyCamps3D = null) -> void:
	_begin(p_world, p_player)
	if groups.is_empty():
		groups = load_groups()
	var keep_off: Array[Vector2] = []
	if goblins != null:
		keep_off.assign(goblins.camps)
	keep_off.append_array(_site_centres())
	var shared: RandomNumberGenerator = _rng
	for g: SpawnGroup in groups:
		_rng = shared
		if g.own_stream:
			_rng = RandomNumberGenerator.new()
			_rng.seed = seed_value + hash(g.id)
		if g.place != "":
			_at_place(g)
			continue
		var mine: Array[Vector2] = []
		for i: int in g.bands:
			var p: Vector2 = _find(g, mine, keep_off)
			if p == Vector2.INF:
				push_warning("No room for %s" % g.id)
				break
			mine.append(p)
			keep_off.append(p)
			_add_band(p, g.members, g.spread, g.respawn_time)
			band_group.append(g.id)
	_rng = shared
	_at_sites()
	for i: int in camps.size():
		spawn_camp(i)
	print("Wildlife: %d bands, %d creatures" % [camps.size(), get_child_count()])


static func load_groups() -> Array[SpawnGroup]:
	var out: Array[SpawnGroup] = []
	for file: String in DirAccess.get_files_at(DIR):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			out.append(load(DIR + f) as SpawnGroup)
	return out


## Who lives at the finds in the woods (WildSiteLayouts "bands"; goblins belong to EnemyCamps3D).
func _at_sites() -> void:
	for site: Dictionary in world.scatter.wild_sites:
		var band: Array = site["band"]
		if band.is_empty() or band == WildSiteLayouts.GOBLINS:
			continue
		if world.terrain.taint(site["at"]) > 0.05:
			band = ["blighted_treant"]  # nobody else stays in the Corrupted Forest
		var members: Array[EnemyDefinition] = []
		for id: String in band:
			members.append(load("res://data/enemies/%s.tres" % id) as EnemyDefinition)
		if site.get("grown", false):
			members.append_array(members.duplicate())  # a camp grown twice as big holds twice as many
		site["band_index"] = _add_band(site["at"], members, maxf(3.0, float(site["radius"]) * 0.85), SITE_RESPAWN)
		band_group.append(site["id"])


func _at_place(g: SpawnGroup) -> void:
	var c: Vector2 = WorldPlaces.centre(g.place)
	var free: Array = (LocationLayouts.LAYOUTS[WorldPlaces.original(g.place)]["beings"] as Array).duplicate()
	var ordered: Array[EnemyDefinition] = []
	var later: Array[EnemyDefinition] = []
	var spots: Array = []
	for def: EnemyDefinition in g.members:
		var found: bool = false
		for b: Array in free:
			if b[0] == def.id:
				ordered.append(def)
				var off: Vector2 = WorldPlaces.offset(g.place, Vector2(b[1], b[2]))
				spots.append(Vector3(c.x + off.x, c.y + off.y, deg_to_rad(-b[3] if off.x != float(b[1]) else b[3])))
				free.erase(b)
				found = true
				break
		if not found:
			later.append(def)
	ordered.append_array(later)
	_add_band(c, ordered, g.spread, g.respawn_time, spots)
	band_group.append(g.id)
	# Round the old heart, by every cluster of its outskirts: as many again, without its leaders.
	var common: Array[EnemyDefinition] = []
	for def: EnemyDefinition in g.members:
		if not def.elite:
			common.append(def)
	if common.is_empty():
		common = g.members
	for at: Vector2 in world.scatter.outskirts.get(g.place, []):
		_add_band(at, common, 4.5, g.respawn_time)
		band_group.append(g.id)


func _find(g: SpawnGroup, mine: Array[Vector2], keep_off: Array[Vector2]) -> Vector2:
	var sp: Vector3 = world.spawn_point()
	var spawn: Vector2 = Vector2(sp.x, sp.z)
	var room: float = 1.2
	for def: EnemyDefinition in g.members:
		room = maxf(room, def.body_radius_3d + 0.6)
	for t: int in 900:
		var p: Vector2 = _candidate(g.habitats[_rng.randi() % g.habitats.size()])
		var d: float = p.distance_to(spawn)
		if d < g.min_from_spawn or d > g.max_from_spawn or WorldPlaces.at(p, PLACE_MARGIN) != "" or (g.habitats[0] != "blightwood" and world.terrain.taint(p) > 0.02) \
				or p.distance_to(ForestTerrain.ENCAMP_C) < ForestTerrain.ENCAMP_R + PLACE_MARGIN:
			continue
		var relax: float = 1.0 - t / 1400.0
		if _too_near(p, mine, g.apart * relax) or _too_near(p, keep_off, 17.0 * relax) or not _open_ground(p, room):
			continue
		return p
	return Vector2.INF


func _candidate(habitat: String) -> Vector2:
	if habitat == "blightwood":
		var far: Vector2 = Vector2(_rng.randf_range(14.0 - ForestTerrain.WIDE, ForestTerrain.WIDE - 14.0), _rng.randf_range(14.0 - ForestTerrain.TOP, -ForestTerrain.HALF))
		return far if world.terrain.path_dist(far) > 3.5 and world.terrain.taint(far) > 0.8 else Vector2.ZERO
	var any: Vector2 = ForestTerrain.any_spot(_rng, 14.0)
	if world.terrain.taint(any) > 0.3:
		return Vector2.ZERO
	match habitat:
		"wood":
			return any if world.terrain.opening_mask(any) < 0.4 and world.terrain.path_dist(any) > 5.0 else Vector2.ZERO
		"meadow":
			var m: Vector3 = ForestTerrain.MEADOWS[_rng.randi() % ForestTerrain.MEADOWS.size()]
			return Vector2(m.x, m.y) + Vector2.from_angle(_rng.randf() * TAU) * sqrt(_rng.randf()) * m.z * 0.8
		"road":
			return any if world.terrain.path_dist(any) > 2.5 and world.terrain.path_dist(any) < 7.0 else Vector2.ZERO
		"water":
			var pond: Dictionary = WorldPlaces.PONDS[_rng.randi() % WorldPlaces.PONDS.size()]
			return (pond["at"] as Vector2) + Vector2.from_angle(_rng.randf() * TAU) * (pond["size"] as Vector2) * _rng.randf_range(1.3, 1.7)
	var woods: Array[Dictionary] = []
	for w: Dictionary in WorldPlaces.WOODS:
		if w["kind"] == habitat:
			woods.append(w)
	if woods.is_empty():
		return Vector2.ZERO
	var w: Dictionary = woods[_rng.randi() % woods.size()]
	var there: Vector2 = (w["at"] as Vector2) + Vector2.from_angle(_rng.randf() * TAU) * sqrt(_rng.randf()) * float(w["radius"])
	return there if world.terrain.taint(there) < 0.3 else Vector2.ZERO


func _too_near(p: Vector2, others: Array[Vector2], distance: float) -> bool:
	for o: Vector2 in others:
		if o.distance_to(p) < distance:
			return true
	return false
