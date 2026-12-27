class_name EnemyBands3D
extends Node3D
## Bands of creatures in the world: spawns them round their spots, keeps count
## of the living, brings a wiped-out band back after `respawn_time` once the
## player is far, and puts those far from the player to sleep. What lives where
## is up to EnemyCamps3D (goblins) and WildSpawns3D (everything else).
## With `lazy` those far away are only written down (Waiting: who, where, how strong) and made when the player comes
## near, a little before they would wake; the maps, quests and saves count them all the same.

signal enemy_spawned(enemy: Enemy3D)
signal enemy_died(enemy: Enemy3D)

const ENEMY_SCENE: PackedScene = preload("res://scenes/enemies/enemy_3d.tscn")
## Enemies wake up nearer than this to the player and fall asleep beyond a little more.
const WAKE_DISTANCE: float = 92.0
const SLEEP_MARGIN: float = 8.0
const WAKE_CHECK: float = 0.4
const CELL: float = 6.0
## A band comes back only when the player is farther than this.
const UNSEEN: float = 45.0
## A creature that waits is made nearer than this, one a tick; nearer than WAKE_DISTANCE at once.
const MAKE_DISTANCE: float = 114.0
## In the Gloamfields, where many more live, who is left this far behind is only written down again, a few at a time.
const LEFT_BEHIND: float = 150.0
const PUT_BACK: int = 8
const BANDS: StringName = &"enemy_bands"


## A creature nobody has come near yet.
class Waiting:
	extends RefCounted
	var definition: EnemyDefinition
	var member: int = 0
	var level: int = 0
	var home: Vector3
	var yaw: float = NAN  # NAN = as it likes
	var made: bool = false

	func ground() -> Vector2:
		return Vector2(home.x, home.z)


@export var respawn_time: float = 120.0
@export var seed_value: int = 4242
## Set before setup().
var lazy: bool = false
var _waiting: Dictionary[int, Array] = {}  # band -> Array[Waiting]
var _far_out: Dictionary[int, float] = {}  # band -> how far from its centre the farthest of them waits
var _due: Array[Array] = []  # [band, Waiting] to be made next
var _models: Dictionary[String, Resource] = {}  # of those who wait: loaded with the world, not when they come

var world: ForestWorld
var player: Player3D
## Band centres (x, z); a band on the move (WildSpawns3D) changes its own.
var camps: Array[Vector2] = []
## Where each band first stood: its name in a save.
var origins: Array[Vector2] = []
var _spread: Array[float] = []
var _members: Array = []  # band -> Array[EnemyDefinition]
var _spots: Array = []  # band -> Array[Vector3] (x, z, yaw) for its members, may be shorter
var _respawn: Array[float] = []
var _alive: Dictionary = {}  # band -> living count
var _wait: Dictionary[int, float] = {}  # wiped-out band -> seconds until it comes back
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _since_check: float = 0.0
var _obstacles: Dictionary = {}  # Vector2i -> PackedInt32Array


func _begin(p_world: ForestWorld, p_player: Player3D) -> void:
	world = p_world
	player = p_player
	_rng.seed = seed_value
	add_to_group(BANDS)
	_obstacles.clear()
	for i: int in world.scatter.obstacles.size():
		var o: Vector3 = world.scatter.obstacles[i]
		for x: int in range(floori((o.x - o.z) / CELL), floori((o.x + o.z) / CELL) + 1):
			for z: int in range(floori((o.y - o.z) / CELL), floori((o.y + o.z) / CELL) + 1):
				var key: Vector2i = Vector2i(x, z)
				if not _obstacles.has(key):
					_obstacles[key] = []
				(_obstacles[key] as Array).append(i)


func _add_band(centre: Vector2, members: Array, spread: float, respawn: float = -1.0, spots: Array = []) -> int:
	camps.append(centre)
	origins.append(centre)
	_members.append(members)
	_spread.append(spread)
	_spots.append(spots)
	_respawn.append(respawn if respawn > 0.0 else respawn_time)
	return camps.size() - 1


## Where the finds in the woods stand (other bands keep off them).
func _site_centres() -> Array[Vector2]:
	var out: Array[Vector2] = []
	for site: Dictionary in world.scatter.wild_sites:
		if float(site["radius"]) > 3.0:
			out.append(site["at"])
	return out


## `now` = all of them at once, also when `lazy`.
func spawn_camp(index: int, now: bool = false) -> Array[Enemy3D]:
	var placed: Array[Waiting] = []
	var c: Vector2 = camps[index]
	var spots: Array = _spots[index]
	for k: int in (_members[index] as Array).size():
		var def: EnemyDefinition = _members[index][k]
		var p: Vector2 = c
		if k < spots.size():
			p = _nearest_open(Vector2(spots[k].x, spots[k].y), def.body_radius_3d + 0.15)
		else:
			for t: int in 30:
				var q: Vector2 = c + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.8, _spread[index])
				if _open_ground(q, def.body_radius_3d + 0.25) and _apart(q, def, placed):
					p = q
					break
			if p == c:
				p = _nearest_open(c, def.body_radius_3d + 0.15)
		var w: Waiting = Waiting.new()
		w.definition = def
		w.member = k
		if world != null and world.levels != null:  # as strong as where it lives (never below what it is made for)
			w.level = maxi(def.base_level, world.levels.level_at(p)) + (WorldLevels.ELITE if def.elite else 0)
		w.home = Vector3(p.x, world.height_at(p.x, p.y), p.y)
		if k < spots.size():
			w.yaw = spots[k].z
		placed.append(w)
	_alive[index] = placed.size()
	var out: Array[Enemy3D] = []
	if lazy and not now:
		_waiting[index] = placed
		_far_out[index] = 0.0
		for w: Waiting in placed:
			_far_out[index] = maxf(_far_out[index], w.ground().distance_to(c))
			for path: String in [w.definition.model_3d, w.definition.scene_3d]:
				if path != "" and not _models.has(path) and ResourceLoader.exists(path):
					_models[path] = load(path)
		return out
	for w: Waiting in placed:
		out.append(_make(index, w))
	return out


func _make(index: int, w: Waiting) -> Enemy3D:
	w.made = true
	var def: EnemyDefinition = w.definition
	var scene: PackedScene = ENEMY_SCENE if def.scene_3d == "" else load(def.scene_3d) as PackedScene
	var e: Enemy3D = scene.instantiate() as Enemy3D
	e.definition = def
	e.world = world
	e.target = player
	e.camp = index
	e.member = w.member
	e.level = w.level
	e.name = "%s_%d" % [def.id, index]
	e.position = w.home
	add_child(e)
	if not is_nan(w.yaw):
		(e.get_node("Visual") as Node3D).rotation.y = w.yaw
	e.died.connect(_on_died)
	e.set_awake(_near(e, 0.0))
	enemy_spawned.emit(e)
	return e


## Makes those who wait near the player: within WAKE_DISTANCE at once, the ones beyond in turn (`all`: at once too).
func _call_near(all: bool = false) -> void:
	_due.clear()
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	for band: int in _waiting.keys():
		if camps[band].distance_to(me) > MAKE_DISTANCE + _far_out[band]:
			continue
		var still: Array[Waiting] = []
		for w: Waiting in _waiting[band]:
			if w.made:
				continue
			var d: float = w.ground().distance_to(me)
			if d < WAKE_DISTANCE or (all and d < MAKE_DISTANCE):
				_make(band, w)
				continue
			still.append(w)
			if d < MAKE_DISTANCE:
				_due.append([band, w])
		if still.is_empty():
			_waiting.erase(band)
		else:
			_waiting[band] = still


## Everybody round the player is there: before the picture shows (loading, travel).
func settle() -> void:
	if player != null and is_instance_valid(player):
		_call_near(true)


## Where the nearest of kind `id` waits, INF if none does.
func nearest_waiting(id: String, from: Vector2) -> Vector2:
	var best: Vector2 = Vector2.INF
	for band: int in _waiting:
		for w: Waiting in _waiting[band]:
			if not w.made and w.definition.id == id and (best == Vector2.INF or w.ground().distance_to(from) < best.distance_to(from)):
				best = w.ground()
	return best


## Living members of band `index`.
func alive_in(index: int) -> int:
	return int(_alive.get(index, 0))


## All the living. Makes everybody who still waits: for tests and tools; the game asks for present().
func enemies() -> Array[Enemy3D]:
	for band: int in _waiting.keys():
		for w: Waiting in _waiting[band]:
			if not w.made:
				_make(band, w)
	_waiting.clear()
	return present()


## The living that are in the world now.
func present() -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	for n: Node in get_children():
		if n is Enemy3D and not (n as Enemy3D).is_dead():
			out.append(n)
	return out


func _physics_process(delta: float) -> void:
	_since_check += delta
	if not _due.is_empty():
		var next: Array = _due.pop_front()
		if not (next[1] as Waiting).made:
			_make(next[0], next[1])
	if _since_check < WAKE_CHECK or player == null or not is_instance_valid(player):
		return
	for index: int in _wait.keys():
		_wait[index] -= _since_check
		if _wait[index] <= 0.0 and Vector2(player.global_position.x, player.global_position.z).distance_to(camps[index]) >= UNSEEN:
			_wait.erase(index)
			spawn_camp(index)
	_since_check = 0.0
	if not _waiting.is_empty():
		_call_near()
	var back: int = PUT_BACK
	for n: Node in get_children():
		var e: Enemy3D = n as Enemy3D
		if e != null:
			e.set_awake(_near(e, SLEEP_MARGIN if e.is_in_group(Enemy3D.AWAKE) else 0.0))
			if lazy and back > 0 and e.home.x > ForestTerrain.WIDE and e.visible == false and _may_go(e):
				back -= 1
				_put_back(e)


## Asleep, whole, and of a band that stays where it is.
func _may_go(e: Enemy3D) -> bool:
	return e.camp >= 0 and not e.is_dead() and not e.is_targeted() and e.health.current >= e.scaled_health() \
		and e.ground().distance_to(Vector2(player.global_position.x, player.global_position.z)) > LEFT_BEHIND


func _put_back(e: Enemy3D) -> void:
	var w: Waiting = Waiting.new()
	w.definition = e.definition
	w.member = e.member
	w.level = e.level
	w.home = e.home
	w.yaw = e.get_node("Visual").rotation.y
	if not _waiting.has(e.camp):
		_waiting[e.camp] = [] as Array[Waiting]
	_waiting[e.camp].append(w)
	_far_out[e.camp] = maxf(_far_out.get(e.camp, 0.0), w.ground().distance_to(camps[e.camp]))
	remove_child(e)
	e.queue_free()


func _near(e: Enemy3D, margin: float) -> bool:
	return e.ground().distance_to(Vector2(player.global_position.x, player.global_position.z)) < WAKE_DISTANCE + margin


func _on_died(e: Enemy3D) -> void:
	_alive[e.camp] = int(_alive.get(e.camp, 1)) - 1
	enemy_died.emit(e)
	if int(_alive[e.camp]) <= 0:
		_wait[e.camp] = _respawn[e.camp]


func _apart(q: Vector2, def: EnemyDefinition, others: Array[Waiting]) -> bool:
	for e: Waiting in others:
		if e.ground().distance_to(q) < 0.5 + def.body_radius_3d + e.definition.body_radius_3d:
			return false
	return true


## `p` itself or the closest clear spot to it.
func _nearest_open(p: Vector2, clearance: float) -> Vector2:
	for ring: int in 16:
		for k: int in maxi(1, ring * 6):
			var q: Vector2 = p + Vector2.from_angle(TAU * k / maxi(1, ring * 6)) * ring * 0.5
			if _open_ground(q, clearance):
				return q
	return p


## Walkable and clear of trunks, rocks and buildings round `p`.
func _open_ground(p: Vector2, clearance: float) -> bool:
	if not world.is_walkable(p.x, p.y):
		return false
	for x: int in range(floori((p.x - clearance) / CELL), floori((p.x + clearance) / CELL) + 1):
		for z: int in range(floori((p.y - clearance) / CELL), floori((p.y + clearance) / CELL) + 1):
			for i: int in _obstacles.get(Vector2i(x, z), []):
				var o: Vector3 = world.scatter.obstacles[i]
				if Vector2(o.x, o.y).distance_to(p) < o.z + clearance:
					return false
	return true


## Only the bands that have lost somebody: where -> [seconds until it comes back (-1 = some live), who lives].
func save_state() -> Dictionary:
	# Only bands with somebody missing are written; how many live is known, so the (many) whole bands cost next to nothing.
	var out: Dictionary = {}
	var short: Dictionary[int, Array] = {}
	for i: int in camps.size():
		if int(_alive.get(i, 0)) < (_members[i] as Array).size():
			short[i] = []
	if short.is_empty():
		return out
	for n: Node in get_children():
		var e: Enemy3D = n as Enemy3D
		if e != null and short.has(e.camp) and not e.is_dead():
			short[e.camp].append(e.member)
	for i: int in short:
		for w: Waiting in _waiting.get(i, []):
			if not w.made:
				short[i].append(w.member)
	for i: int in short:
		var left: Array = short[i]
		out[SaveGames.spot(origins[i])] = [_wait.get(i, 0.0) if left.is_empty() else -1.0, left]
	return out


## Right after setup: takes away those who were dead.
func load_state(state: Dictionary) -> void:
	for e: Enemy3D in present():
		if _was_dead(e.camp, e.member, state):
			remove_child(e)
			e.queue_free()
	for band: int in _waiting.keys():
		var left: Array[Waiting] = []
		for w: Waiting in _waiting[band]:
			if not w.made and not _was_dead(band, w.member, state):
				left.append(w)
		if left.is_empty():
			_waiting.erase(band)
		else:
			_waiting[band] = left


func _was_dead(band: int, member: int, state: Dictionary) -> bool:
	var saved: Array = state.get(SaveGames.spot(origins[band]), [])
	if saved.size() != 2 or (saved[1] as Array).has(float(member)):
		return false
	_alive[band] = int(_alive[band]) - 1
	if int(_alive[band]) <= 0:
		_wait[band] = maxf(float(saved[0]), 0.0)
	return true


## How many live, near and far.
func total() -> int:
	var n: int = 0
	for band: int in _alive:
		n += int(_alive[band])
	return n
