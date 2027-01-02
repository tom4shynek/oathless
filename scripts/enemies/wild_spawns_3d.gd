class_name WildSpawns3D
extends EnemyBands3D
## The animals and monsters of Wildwood outside the goblin camps: every
## SpawnGroup in data/spawns gets its bands, at its place or in its habitat.

const DIR: String = "res://data/spawns/"
## Who lives in the Gloamfields: placed after all the forest's, each group from a stream of its own.
const GLOAM_DIR: String = "res://data/spawns_gloam/"
## So many of the common folk of a great place there keep each scene round its heart.
const GLOAM_WATCH: int = 5
## Wild bands keep this far from the named places and the encampment.
const PLACE_MARGIN: float = 14.0
## A cleared camp or ruin stays empty this long.
const SITE_RESPAWN: float = 420.0

## Empty = all of DIR.
@export var groups: Array[SpawnGroup] = []
## Group id of each band.
var band_group: PackedStringArray = []
## Bands on the move: band -> metres a second; where each is heading.
var roamers: Dictionary[int, float] = {}
var _heading: Dictionary[int, Vector2] = {}
var _roam_rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _since_roam: float = 0.0
## Bands that travel a given way (WorldEvents: raiders, a hunt): band -> its way, and how far along it is.
var routes: Dictionary[int, PackedVector2Array] = {}
var _route_at: Dictionary[int, int] = {}

## A travelling band came to the end of its way (it stays there, a band like any other).
signal arrived(band: int)
## How often the moving bands are moved on.
const ROAM_TICK: float = 0.5


func setup(p_world: ForestWorld, p_player: Player3D, goblins: EnemyCamps3D = null) -> void:
	_begin(p_world, p_player)
	var _only_some: bool = not groups.is_empty()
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
			var band: int = _add_band(p, g.members, g.spread, g.respawn_time)
			band_group.append(g.id)
			if g.roam > 0.0:
				roamers[band] = g.roam
	_rng = shared
	_roam_rng.seed = seed_value + 77
	_at_sites()
	if world.terrain.east != null and not _only_some:
		_settle_gloam()
	for i: int in camps.size():
		spawn_camp(i)
	print("Wildlife: %d bands, %d creatures" % [camps.size(), total()])


static func load_groups(dir: String = DIR) -> Array[SpawnGroup]:
	var out: Array[SpawnGroup] = []
	for file: String in DirAccess.get_files_at(dir):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			out.append(load(dir + f) as SpawnGroup)
	return out


## Who lives at the finds in the woods (WildSiteLayouts "bands"; goblins belong to EnemyCamps3D).
func _at_sites(east: bool = false) -> void:
	for site: Dictionary in world.scatter.wild_sites:
		var band: Array = site["band"]
		if (site["at"].x > ForestTerrain.WIDE) != east or band.is_empty() or band == WildSiteLayouts.GOBLINS:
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
	var free: Array = ((GloamLayouts.LAYOUTS if GloamPlaces.is_ours(g.place) else LocationLayouts.LAYOUTS)[WorldPlaces.original(g.place)]["beings"] as Array).duplicate()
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
	if g.alone:
		return
	# Round the old heart, by every cluster of its outskirts: as many again, without its leaders.
	var common: Array[EnemyDefinition] = []
	for def: EnemyDefinition in g.members:
		if not def.elite:
			common.append(def)
	if common.is_empty():
		common = g.members
	var ours: bool = GloamPlaces.is_ours(g.place)
	for at: Vector2 in world.scatter.outskirts.get(g.place, []):
		_add_band(at, _some_of(common, GLOAM_WATCH) if ours else common, 4.5, g.respawn_time)
		band_group.append(g.id)


func _some_of(all: Array[EnemyDefinition], n: int) -> Array[EnemyDefinition]:
	var out: Array[EnemyDefinition] = []
	for i: int in n:
		out.append(all[_rng.randi() % all.size()])
	return out


# ---------------------------------------------------------------- the Gloamfields

func _settle_gloam() -> void:
	var shared: RandomNumberGenerator = _rng
	_rng = RandomNumberGenerator.new()
	var sites: Array[Vector2] = []
	for site: Dictionary in world.scatter.wild_sites:
		if site["at"].x > ForestTerrain.WIDE and float(site["radius"]) > 3.0:
			sites.append(site["at"])
	var near: Dictionary[Vector2i, Array] = {}  # squares of 32 m: who stands there already
	for p: Vector2 in sites:
		_note(near, p)
	for g: SpawnGroup in load_groups(GLOAM_DIR):
		_rng.seed = seed_value + hash(g.id)
		if g.place != "":
			_at_place(g)
			continue
		var room: float = 1.2
		for def: EnemyDefinition in g.members:
			room = maxf(room, def.body_radius_3d + 0.6)
		var mine: Array[Vector2] = []
		for i: int in g.bands:
			var p: Vector2 = _find_gloam(g, mine, near, room)
			if p == Vector2.INF:
				push_warning("No room for %s" % g.id)
				break
			mine.append(p)
			_note(near, p)
			var band: int = _add_band(p, g.members, g.spread, g.respawn_time)
			band_group.append(g.id)
			if g.roam > 0.0:
				roamers[band] = g.roam
	_rng.seed = seed_value + 5151
	_at_sites(true)
	_rng = shared


func _note(near: Dictionary[Vector2i, Array], p: Vector2) -> void:
	var c: Vector2i = Vector2i((p / 32.0).floor())
	if not near.has(c):
		near[c] = []
	near[c].append(p)


func _find_gloam(g: SpawnGroup, mine: Array[Vector2], near: Dictionary[Vector2i, Array], room: float) -> Vector2:
	var east: GloamTerrain = world.terrain.east
	for t: int in 900:
		var relax: float = 1.0 - t / 1400.0
		var p: Vector2 = _gloam_spot(g.habitats[_rng.randi() % g.habitats.size()], east)
		if p == Vector2.INF or p.x < GloamPlaces.FROM + 14.0 or p.x > ForestTerrain.EAST - 14.0 or absf(p.y) > ForestTerrain.TOP - 14.0:
			continue
		if _too_near(p, mine, g.apart * relax) or WorldPlaces.at(p, PLACE_MARGIN, true) != "" or east.ridge(p) > 0.0:
			continue
		var c: Vector2i = Vector2i((p / 32.0).floor())
		var free: bool = true
		for x: int in 3:
			for z: int in 3:
				var here: Array = near.get(c + Vector2i(x - 1, z - 1), [])
				free = free and not here.any(func(o: Vector2) -> bool: return o.distance_to(p) < 17.0 * relax)
		if free and _open_ground(p, room):
			return p
	return Vector2.INF


## "pasture", "field", "wood", "road", "shore", or a kind of land (GloamTerrain.KINDS).
func _gloam_spot(habitat: String, east: GloamTerrain) -> Vector2:
	match habitat:
		"field":
			var f: Dictionary = east.fields[_rng.randi() % east.fields.size()]
			var half: Vector2 = f["half"]
			return (f["at"] as Vector2) + Vector2(_rng.randf_range(-half.x, half.x), _rng.randf_range(-half.y, half.y)).rotated(f["yaw"])
		"shore":
			var pond: Dictionary = GloamPlaces.PONDS[1 + _rng.randi() % (GloamPlaces.PONDS.size() - 1)]
			return (pond["at"] as Vector2) + Vector2.from_angle(_rng.randf() * TAU) * (pond["size"] as Vector2) * _rng.randf_range(1.3, 1.7)
	var any: Vector2 = GloamPlaces.any_spot(_rng, 14.0)
	var kind: String = east.region(any)
	var path: float = east.path_dist(any)
	var fits: bool = kind == habitat
	match habitat:
		"pasture":
			fits = kind in ["gloam_pasture", "gloam_copse", "gloam_orchard"]
		"wood":
			fits = path > 5.0 and east.density(any) > 0.1
		"road":
			fits = path > 2.5 and path < 7.0
	return any if fits else Vector2.INF


func _find(g: SpawnGroup, mine: Array[Vector2], keep_off: Array[Vector2]) -> Vector2:
	var sp: Vector3 = world.spawn_point()
	var spawn: Vector2 = Vector2(sp.x, sp.z)
	var room: float = 1.2
	for def: EnemyDefinition in g.members:
		room = maxf(room, def.body_radius_3d + 0.6)
	for t: int in 900:
		var p: Vector2 = _candidate(g.habitats[_rng.randi() % g.habitats.size()])
		if g.max_from_spawn < 150.0:  # a group kept close to home looks only round it
			p = spawn + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(g.min_from_spawn, g.max_from_spawn)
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


# ---------------------------------------------------------------- bands on the move

func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	_since_roam += delta
	if _since_roam < ROAM_TICK or roamers.is_empty():
		return
	var dt: float = _since_roam
	_since_roam = 0.0
	var by_band: Dictionary[int, Array] = {}
	for n: Node in get_children():
		var e: Enemy3D = n as Enemy3D
		if e != null and roamers.has(e.camp) and not e.is_dead():
			if not by_band.has(e.camp):
				by_band[e.camp] = []
			by_band[e.camp].append(e)
	for band: int in roamers:
		var members: Array = by_band.get(band, [])
		if members.is_empty() and not _waiting.has(band):
			continue
		var busy: bool = false
		for e: Enemy3D in members:
			busy = busy or e.state in [Enemy3D.State.CHASE, Enemy3D.State.ATTACK, Enemy3D.State.FLEE, Enemy3D.State.HURT]
		if not busy:
			drift(band, members, roamers[band] * dt)


## A band that comes for a while: spawned at the start of `route` and travelling along it at `speed`
## (m/s; members `hurry` = run to keep up). It never comes back once gone. Returns the band.
func add_travellers(members: Array[EnemyDefinition], route: PackedVector2Array, speed: float, hurry: bool = false, spread: float = 3.0) -> Array[Enemy3D]:
	var band: int = _add_band(route[0], members, spread, 1e12)
	band_group.append("travellers")
	if route.size() > 1:
		routes[band] = route
		_route_at[band] = 1
		roamers[band] = speed
	var out: Array[Enemy3D] = spawn_camp(band, true)
	for e: Enemy3D in out:
		e.hurry = hurry
	return out


## Moves band `band` on by `step` metres towards where it is heading (a new heading when it gets there
## or meets water or a place); those awake keep up with their home, the sleeping and the waiting are carried along.
func drift(band: int, members: Array, step: float) -> void:
	var at: Vector2 = camps[band]
	if routes.has(band):
		var way: PackedVector2Array = routes[band]
		if at.distance_to(way[_route_at[band]]) < maxf(3.0, step * 1.5):
			_route_at[band] += 1
			if _route_at[band] >= way.size():
				routes.erase(band)
				roamers.erase(band)
				for e: Enemy3D in members:
					e.hurry = false
				arrived.emit(band)
				return
		_heading[band] = way[_route_at[band]]
	elif not _heading.has(band) or at.distance_to(_heading[band]) < 4.0:
		_heading[band] = _next_heading(at)
	var next: Vector2 = at + at.direction_to(_heading[band]) * step
	if not routes.has(band) and not _roamable(next):
		_heading[band] = _next_heading(at)
		return
	camps[band] = next
	var move: Vector2 = next - at
	for e: Enemy3D in members:
		e.home = Vector3(e.home.x + move.x, world.height_at(e.home.x + move.x, e.home.z + move.y), e.home.z + move.y)
		if not e.is_in_group(Enemy3D.AWAKE):
			e.position = Vector3(e.home.x, e.home.y, e.home.z)
	for w: Waiting in _waiting.get(band, []):
		w.home = Vector3(w.home.x + move.x, world.height_at(w.home.x + move.x, w.home.z + move.y), w.home.z + move.y)


## Somewhere 50 – 140 m on, where a herd may go.
func _next_heading(from: Vector2) -> Vector2:
	for t: int in 40:
		var q: Vector2 = from + Vector2.from_angle(_roam_rng.randf() * TAU) * _roam_rng.randf_range(50.0, 140.0)
		if _roamable(q) and _roamable(from.lerp(q, 0.5)):
			return q
	return from


func _roamable(p: Vector2) -> bool:
	if p.x > ForestTerrain.WIDE:  # the herds of the Gloamfields stay there
		var east: GloamTerrain = world.terrain.east
		return p.x > GloamPlaces.MIST_ALL - 30.0 and p.x < ForestTerrain.EAST - 20.0 and absf(p.y) < ForestTerrain.TOP - 20.0 and world.is_walkable(p.x, p.y) \
			and east.pond_dist(p) > 1.5 and east.ridge(p) <= 0.0 and WorldPlaces.at(p, PLACE_MARGIN, true) == ""
	return absf(p.x) < ForestTerrain.WIDE - 20.0 and p.y < ForestTerrain.BOTTOM - 20.0 and p.y > -ForestTerrain.TOP + 20.0 \
		and world.is_walkable(p.x, p.y) and world.terrain.pond_dist(p) > 1.5 and world.terrain.taint(p) < 0.02 \
		and WorldPlaces.at(p, PLACE_MARGIN, true) == "" and p.distance_to(ForestTerrain.ENCAMP_C) > ForestTerrain.ENCAMP_R + PLACE_MARGIN
