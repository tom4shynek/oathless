class_name EnemyCamps3D
extends Node3D
## Goblin camps in the 3D world. Each camp is a group of `members`
## (EnemyDefinitions) round a spot: the settlement `sites` named here (the
## ruins, the stone ring), one on the far shore of the pond across from the
## homestead (`across_pond`) and `extra_camps` more spots picked in the woods,
## all at least `min_spawn_distance` from the player's spawn. The goblin
## encampment (`stronghold_site`) holds `stronghold_groups` bands of
## `stronghold_members` – by the fire, under the towers, among the tents – and
## the `stronghold_boss` by the fire. A camp wiped out comes back after
## `respawn_time` seconds, once the player is far away.

signal enemy_spawned(enemy: Enemy3D)
signal enemy_died(enemy: Enemy3D)

const ENEMY_SCENE: PackedScene = preload("res://scenes/enemies3d/enemy_3d.tscn")

@export var members: Array[EnemyDefinition] = []
@export var sites: PackedStringArray = ["ruins", "stone_ring"]
@export var extra_camps: int = 7
## Farthest a picked woodland camp lies from the spawn.
@export var extra_radius: float = 100.0
## A camp on the pond's far shore, opposite the homestead (the starting hut).
@export var across_pond: bool = true
@export var min_spawn_distance: float = 22.0
@export var respawn_time: float = 120.0
@export var seed_value: int = 4242
@export_group("Stronghold")
## Settlement site of the goblin encampment ("" = none).
@export var stronghold_site: String = "encampment"
@export var stronghold_groups: int = 4
## One band of the encampment (empty = `members`).
@export var stronghold_members: Array[EnemyDefinition] = []
## Spawned with the band by the fire.
@export var stronghold_boss: EnemyDefinition

var world: ForestWorld
var player: Player3D
## Camp centres (x, z).
var camps: Array[Vector2] = []
## Indices into `camps` of the bands inside the encampment.
var stronghold_camps: Array[int] = []
## Bands' spread round their centre, per camp.
var _spread: Array[float] = []
var _members: Array = []  # camp index -> Array[EnemyDefinition]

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
	if across_pond:
		var c: Vector2 = _across_pond()
		if c != Vector2.INF:
			camps.append(c)
	for c: Vector2 in camps:
		_spread.append(3.5)
		_members.append(members)
	var keep_off: Array[Vector2] = camps.duplicate()
	var hold: Vector2 = world.scatter.sites.get(stronghold_site, Vector2.INF) if stronghold_site != "" else Vector2.INF
	if hold != Vector2.INF:
		_add_stronghold(hold)
	var tries: int = 0
	var wanted: int = camps.size() + extra_camps
	while camps.size() < wanted and tries < 1200:
		tries += 1
		var c: Vector2 = sp + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(min_spawn_distance + 4.0, extra_radius)
		if not _open_ground(c, 2.5):
			continue
		var ok: bool = hold == Vector2.INF or c.distance_to(hold) > ForestTerrain.ENCAMP_R + 22.0
		for o: Vector2 in keep_off:
			if o.distance_to(c) < 30.0:
				ok = false
		if ok:
			camps.append(c)
			keep_off.append(c)
			_spread.append(3.5)
			_members.append(members)
	for i: int in camps.size():
		spawn_camp(i)
	print("Goblin camps: %d (%d in the encampment), %d goblins" % [camps.size(), stronghold_camps.size(), get_child_count()])


## Bands inside the encampment: by the fire (with the boss), under each
## watchtower, then among the tents.
func _add_stronghold(centre: Vector2) -> void:
	var sites: Dictionary = world.scatter.sites
	var spots: Array[Vector2] = []
	for key: String in [stronghold_site + "_fire", stronghold_site + "_tower_0", stronghold_site + "_tower_1"]:
		if sites.has(key):
			var q: Vector2 = sites[key]
			spots.append(q + (centre - q).normalized() * (2.5 if key.ends_with("fire") else 3.0))
	var tries: int = 0
	while spots.size() < stronghold_groups and tries < 200:
		tries += 1
		var q: Vector2 = centre + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(5.0, ForestTerrain.ENCAMP_R - 5.0)
		var ok: bool = _open_ground(q, 1.0)
		for o: Vector2 in spots:
			if o.distance_to(q) < 7.0:
				ok = false
		if ok:
			spots.append(q)
	for i: int in mini(spots.size(), stronghold_groups):
		var band: Array[EnemyDefinition] = []
		band.assign(stronghold_members if not stronghold_members.is_empty() else members)
		if i == 0 and stronghold_boss != null:
			band.push_front(stronghold_boss)
		stronghold_camps.append(camps.size())
		camps.append(spots[i])
		_spread.append(2.6)
		_members.append(band)


func spawn_camp(index: int) -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	var c: Vector2 = camps[index]
	var band: Array = _members[index] if index < _members.size() else members
	var spread: float = _spread[index] if index < _spread.size() else 3.5
	for def: EnemyDefinition in band:
		var p: Vector2 = c
		for t: int in 20:
			var q: Vector2 = c + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.8, spread)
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


## Living goblins of camp `index`.
func alive_in(index: int) -> int:
	return int(_alive.get(index, 0))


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
