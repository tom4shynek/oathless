class_name EnemyCamps3D
extends Node3D
## Goblin camps in the 3D world. Each camp is a group of `members`
## (EnemyDefinitions) round a spot: the settlement `sites` named here (the
## ruins, the stone ring), one on the far shore of the pond across from the
## homestead (`across_pond`) and `extra_camps` more spots picked in the woods,
## all at least `min_spawn_distance` from the player's spawn. A camp wiped
## out comes back after `respawn_time` seconds, once the player is far away.

signal enemy_spawned(enemy: Enemy3D)
signal enemy_died(enemy: Enemy3D)

const ENEMY_SCENE: PackedScene = preload("res://scenes/enemies3d/enemy_3d.tscn")

@export var members: Array[EnemyDefinition] = []
@export var sites: PackedStringArray = ["ruins", "stone_ring"]
@export var extra_camps: int = 4
## A camp on the pond's far shore, opposite the homestead (the starting hut).
@export var across_pond: bool = true
@export var min_spawn_distance: float = 22.0
@export var respawn_time: float = 120.0
@export var seed_value: int = 4242

var world: ForestWorld
var player: Player3D
## Camp centres (x, z).
var camps: Array[Vector2] = []

var _alive: Dictionary = {}  # camp index -> living count
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


## Picks the camp spots and fills them. Call once the world is built.
func setup(p_world: ForestWorld, p_player: Player3D) -> void:
	world = p_world
	player = p_player
	_rng.seed = seed_value
	var spawn: Vector3 = world.spawn_point()
	var sp: Vector2 = Vector2(spawn.x, spawn.z)
	for site: String in sites:
		if world.scatter.sites.has(site):
			var c: Vector2 = world.scatter.sites[site]
			if c.distance_to(sp) >= min_spawn_distance:
				camps.append(c)
	var fixed: int = camps.size()
	if across_pond:
		var c: Vector2 = _across_pond()
		if c != Vector2.INF:
			camps.append(c)
			fixed += 1
	var tries: int = 0
	while camps.size() < fixed + extra_camps and tries < 600:
		tries += 1
		var c: Vector2 = sp + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(min_spawn_distance + 4.0, 55.0)
		if not _open_ground(c, 2.5):
			continue
		var ok: bool = true
		for o: Vector2 in camps:
			if o.distance_to(c) < 26.0:
				ok = false
		if ok:
			camps.append(c)
	for i: int in camps.size():
		spawn_camp(i)
	print("Goblin camps: %d, %d goblins" % [camps.size(), get_child_count()])


func spawn_camp(index: int) -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	var c: Vector2 = camps[index]
	for def: EnemyDefinition in members:
		var p: Vector2 = c
		for t: int in 20:
			var q: Vector2 = c + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.8, 3.5)
			if _open_ground(q, 0.6):
				p = q
				break
		var e: Enemy3D = ENEMY_SCENE.instantiate() as Enemy3D
		e.definition = def
		e.world = world
		e.target = player
		e.camp = index
		e.name = "%s_%d" % [def.id, index]
		add_child(e)
		e.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
		e.home = e.global_position
		e.died.connect(_on_died)
		out.append(e)
		enemy_spawned.emit(e)
	_alive[index] = out.size()
	return out


func enemies() -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	for n: Node in get_children():
		if n is Enemy3D and not (n as Enemy3D).is_dead():
			out.append(n)
	return out


func _on_died(e: Enemy3D) -> void:
	_alive[e.camp] = int(_alive.get(e.camp, 1)) - 1
	enemy_died.emit(e)
	if int(_alive[e.camp]) <= 0:
		_respawn_later(e.camp)


func _respawn_later(index: int) -> void:
	await get_tree().create_timer(respawn_time).timeout
	while is_inside_tree() and player != null and is_instance_valid(player) \
			and Vector2(player.global_position.x, player.global_position.z).distance_to(camps[index]) < 35.0:
		await get_tree().create_timer(5.0).timeout
	if is_inside_tree():
		spawn_camp(index)


## Open ground on the far shore of the pond, seen from the homestead.
func _across_pond() -> Vector2:
	var from: Vector2 = world.scatter.sites.get("homestead", Vector2(world.spawn_point().x, world.spawn_point().z))
	var dir: Vector2 = from.direction_to(ForestTerrain.POND_C)
	var shore: float = 1.0 / (dir / ForestTerrain.POND_R).length()  # pond radius along dir
	var c: Vector2 = ForestTerrain.POND_C + dir * (shore + 6.0)
	for k: int in 80:
		var q: Vector2 = c + Vector2.from_angle(_rng.randf() * TAU) * (float(k) / 80.0 * 8.0)
		if world.terrain.pond_dist(q) > 1.25 and _open_ground(q, 2.0):
			return q
	return Vector2.INF


## Walkable and clear of trunks, rocks and buildings round `p`.
func _open_ground(p: Vector2, clearance: float) -> bool:
	if not world.is_walkable(p.x, p.y):
		return false
	for o: Vector3 in world.scatter.obstacles:
		if Vector2(o.x, o.y).distance_to(p) < o.z + clearance:
			return false
	return true
