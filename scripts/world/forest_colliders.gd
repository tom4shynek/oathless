class_name ForestColliders
extends Node3D
## The cylinders one bumps into: one per ForestScatter.obstacles entry the world was made with (trunks, rocks, ores,
## wall pieces), in one static body per 32 m square. With follow() only the squares round that node are there (nothing
## moves farther out: enemies sleep beyond EnemyBands3D.WAKE_DISTANCE); without it, all of them.

const SQUARE: float = 32.0
## Squares nearer than this are always there (creatures move up to 100 m from the player) ...
const NEAR: float = 118.0
## ... and are taken away beyond this.
const FAR: float = 160.0

## Radius of each obstacle now, by its index in ForestScatter.obstacles (0 = one can walk there).
var radii: PackedFloat32Array = []
var _places: PackedVector3Array = []  # where each cylinder's middle is
var _squares: Dictionary[Vector2i, PackedInt32Array] = {}
var _bodies: Dictionary[Vector2i, StaticBody3D] = {}
var _shapes: Dictionary[int, CollisionShape3D] = {}
var _target: Node3D
var _was: Vector2 = Vector2.INF


func setup(scatter: ForestScatter, terrain: ForestTerrain, streamed: bool) -> void:
	set_physics_process(streamed)
	process_physics_priority = -1000  # before anybody moves
	for i: int in scatter.obstacles.size():
		var o: Vector3 = scatter.obstacles[i]
		radii.append(o.z)
		_places.append(Vector3(o.x, terrain.height(o.x, o.y) + 2.0, o.y))
		var c: Vector2i = Vector2i(floori(o.x / SQUARE), floori(o.y / SQUARE))
		if not _squares.has(c):
			_squares[c] = PackedInt32Array()
		_squares[c].append(i)
	if not streamed:
		for c: Vector2i in _squares:
			_make(c)


func follow(target: Node3D) -> void:
	_target = target
	update()


func _physics_process(_delta: float) -> void:
	update()


func update() -> void:
	if _target == null or not is_instance_valid(_target) or not is_physics_processing():
		return
	var at: Vector2 = Vector2(_target.global_position.x, _target.global_position.z)
	if at.distance_squared_to(_was) < 4.0:
		return
	_was = at
	var half: int = ceili(NEAR / SQUARE)
	var middle: Vector2i = Vector2i(floori(at.x / SQUARE), floori(at.y / SQUARE))
	for z: int in range(middle.y - half, middle.y + half + 1):
		for x: int in range(middle.x - half, middle.x + half + 1):
			var c: Vector2i = Vector2i(x, z)
			if _squares.has(c) and not _bodies.has(c) and ForestChunks.distance_to(c, at) <= NEAR:
				_make(c)
	for c: Vector2i in _bodies.keys():
		if ForestChunks.distance_to(c, at) > FAR:
			for i: int in _squares[c]:
				_shapes.erase(i)
			_bodies[c].queue_free()
			_bodies.erase(c)


## A felled tree leaves a thinner stump, what is gone nothing (0), what grows again its trunk.
func set_radius(i: int, radius: float) -> void:
	if i < 0 or i >= radii.size():
		return
	radii[i] = radius
	var shape: CollisionShape3D = _shapes.get(i, null)
	if shape == null:
		return
	if radius > 0.0:
		(shape.shape as CylinderShape3D).radius = radius
		shape.set_deferred("disabled", false)
	else:
		shape.set_deferred("disabled", true)


## How many are there now.
func count() -> int:
	return _shapes.size()


func _make(c: Vector2i) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	for i: int in _squares[c]:
		var shape: CylinderShape3D = CylinderShape3D.new()
		shape.radius = maxf(radii[i], 0.01)
		shape.height = 8.0
		var cs: CollisionShape3D = CollisionShape3D.new()
		cs.shape = shape
		cs.disabled = radii[i] <= 0.0
		cs.position = _places[i]
		body.add_child(cs)
		_shapes[i] = cs
	_bodies[c] = body
	add_child(body)
