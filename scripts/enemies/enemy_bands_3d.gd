class_name EnemyBands3D
extends Node3D
## Bands of creatures in the world: spawns them round their spots, keeps count
## of the living, brings a wiped-out band back after `respawn_time` once the
## player is far, and puts those far from the player to sleep. What lives where
## is up to EnemyCamps3D (goblins) and WildSpawns3D (everything else).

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

@export var respawn_time: float = 120.0
@export var seed_value: int = 4242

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


func spawn_camp(index: int) -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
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
				if _open_ground(q, def.body_radius_3d + 0.25) and _apart(q, def, out):
					p = q
					break
			if p == c:
				p = _nearest_open(c, def.body_radius_3d + 0.15)
		var scene: PackedScene = ENEMY_SCENE if def.scene_3d == "" else load(def.scene_3d) as PackedScene
		var e: Enemy3D = scene.instantiate() as Enemy3D
		e.definition = def
		e.world = world
		e.target = player
		e.camp = index
		e.member = k
		if world != null and world.levels != null:  # as strong as where it lives (never below what it is made for)
			e.level = maxi(def.base_level, world.levels.level_at(p)) + (WorldLevels.ELITE if def.elite else 0)
		e.name = "%s_%d" % [def.id, index]
		e.position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
		add_child(e)
		if k < spots.size():
			(e.get_node("Visual") as Node3D).rotation.y = spots[k].z
		e.died.connect(_on_died)
		e.set_awake(_near(e, 0.0))
		out.append(e)
		enemy_spawned.emit(e)
	_alive[index] = out.size()
	return out


## Living members of band `index`.
func alive_in(index: int) -> int:
	return int(_alive.get(index, 0))


func enemies() -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	for n: Node in get_children():
		if n is Enemy3D and not (n as Enemy3D).is_dead():
			out.append(n)
	return out


func _physics_process(delta: float) -> void:
	_since_check += delta
	if _since_check < WAKE_CHECK or player == null or not is_instance_valid(player):
		return
	for index: int in _wait.keys():
		_wait[index] -= _since_check
		if _wait[index] <= 0.0 and Vector2(player.global_position.x, player.global_position.z).distance_to(camps[index]) >= UNSEEN:
			_wait.erase(index)
			spawn_camp(index)
	_since_check = 0.0
	for n: Node in get_children():
		var e: Enemy3D = n as Enemy3D
		if e != null:
			e.set_awake(_near(e, SLEEP_MARGIN if e.is_in_group(Enemy3D.AWAKE) else 0.0))


func _near(e: Enemy3D, margin: float) -> bool:
	return e.ground().distance_to(Vector2(player.global_position.x, player.global_position.z)) < WAKE_DISTANCE + margin


func _on_died(e: Enemy3D) -> void:
	_alive[e.camp] = int(_alive.get(e.camp, 1)) - 1
	enemy_died.emit(e)
	if int(_alive[e.camp]) <= 0:
		_wait[e.camp] = _respawn[e.camp]


func _apart(q: Vector2, def: EnemyDefinition, others: Array[Enemy3D]) -> bool:
	for e: Enemy3D in others:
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
	# Only bands with somebody missing are written; counted first, so the (many) whole bands cost one pass.
	var count: PackedInt32Array = []
	count.resize(camps.size())
	for n: Node in get_children():
		var e: Enemy3D = n as Enemy3D
		if e != null and e.camp >= 0 and not e.is_dead():
			count[e.camp] += 1
	var out: Dictionary = {}
	var short: Dictionary[int, Array] = {}
	for i: int in camps.size():
		if count[i] < (_members[i] as Array).size():
			short[i] = []
	if short.is_empty():
		return out
	for n: Node in get_children():
		var e: Enemy3D = n as Enemy3D
		if e != null and short.has(e.camp) and not e.is_dead():
			short[e.camp].append(e.member)
	for i: int in short:
		var left: Array = short[i]
		out[SaveGames.spot(origins[i])] = [_wait.get(i, 0.0) if left.is_empty() else -1.0, left]
	return out


## Right after setup: takes away those who were dead.
func load_state(state: Dictionary) -> void:
	for e: Enemy3D in enemies():
		var saved: Array = state.get(SaveGames.spot(origins[e.camp]), [])
		if saved.size() == 2 and not (saved[1] as Array).has(float(e.member)):
			_alive[e.camp] = int(_alive[e.camp]) - 1
			if int(_alive[e.camp]) <= 0:
				_wait[e.camp] = maxf(float(saved[0]), 0.0)
			remove_child(e)
			e.queue_free()
