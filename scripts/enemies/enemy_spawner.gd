class_name EnemySpawner
extends Node2D
## Keeps `count` enemies of one kind alive around itself and respawns the
## fallen ones after a delay. Place it inside the y-sorted Entities layer;
## it y-sorts its children together with everything else.

signal enemy_spawned(enemy: Enemy)
signal enemy_died(enemy: Enemy)

const ENEMY_SCENE: PackedScene = preload("res://scenes/enemies/enemy.tscn")

@export var definition: EnemyDefinition
@export var count: int = 4
## Enemies spawn and wander inside this radius.
@export var radius: float = 250.0
@export var respawn_delay: float = 18.0
@export var spawn_on_ready: bool = true

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _ready() -> void:
	y_sort_enabled = true
	_rng.randomize()
	if spawn_on_ready and definition != null:
		_spawn_initial.call_deferred()


func alive() -> Array[Enemy]:
	var result: Array[Enemy] = []
	for child: Node in get_children():
		var enemy: Enemy = child as Enemy
		if enemy != null and not enemy.is_dead():
			result.append(enemy)
	return result


## Spawns one enemy at a free spot (or at `at` if given). Returns it.
func spawn(at: Vector2 = Vector2.INF) -> Enemy:
	var enemy: Enemy = ENEMY_SCENE.instantiate() as Enemy
	enemy.definition = definition
	enemy.home = global_position
	enemy.home_radius = radius
	enemy.position = (at - global_position) if at != Vector2.INF else _free_spot()
	add_child(enemy)
	enemy.reset_physics_interpolation()
	enemy.died.connect(_on_enemy_died)
	enemy_spawned.emit(enemy)
	return enemy


func _spawn_initial() -> void:
	await get_tree().physics_frame  # world colliders are registered by now
	for i: int in count:
		spawn()


func _free_spot() -> Vector2:
	var space: PhysicsDirectSpaceState2D = get_world_2d().direct_space_state
	var shape: CircleShape2D = CircleShape2D.new()
	shape.radius = 26.0
	var params: PhysicsShapeQueryParameters2D = PhysicsShapeQueryParameters2D.new()
	params.shape = shape
	params.collision_mask = 1 | 4
	var local: Vector2 = Vector2.ZERO
	for attempt: int in 30:
		var angle: float = _rng.randf() * TAU
		local = Vector2(cos(angle), sin(angle) * 0.75) * sqrt(_rng.randf()) * radius * 0.85
		params.transform = Transform2D(0.0, global_position + local)
		if space.intersect_shape(params, 1).is_empty():
			return local
	return local


func _on_enemy_died(enemy: Enemy) -> void:
	enemy_died.emit(enemy)
	if respawn_delay >= 0.0:
		get_tree().create_timer(respawn_delay).timeout.connect(_respawn)


func _respawn() -> void:
	if is_inside_tree() and alive().size() < count:
		spawn()
