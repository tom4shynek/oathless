class_name Arrow3D
extends Node3D
## An arrow on its way: steers a little after its target, strikes the first enemy it meets (with the Piercing
## Point the second too) and sticks in trunks and in the ground for a while.

const STUCK: float = 7.0
## How near it must pass (m).
const WIDE: float = 0.35

var hit: HitInfo
var target: Enemy3D
var _player: Player3D
var _item: ItemDefinition
var _far: float = 20.0
var _through: int = 0
var _velocity: Vector3 = Vector3.ZERO
var _gone: float = 0.0
var _met: Array[Enemy3D] = []


func setup(player: Player3D, item: ItemDefinition, p_hit: HitInfo, p_target: Enemy3D, far: float) -> void:
	_player = player
	_item = item
	hit = p_hit
	target = p_target
	_far = far
	_through = 1 if player.stats.has(Stats.PIERCE) else 0
	add_child(model_of(item))
	SkillFx.streak(self, Color(0.45, 0.7, 1.0, 0.55) if hit.charged else Color(0.95, 0.9, 0.8, 0.22))


## The arrow's model turned so that it flies towards +Z.
static func model_of(item: ItemDefinition) -> Node3D:
	var model: Node3D = (load(item.model_3d) as PackedScene).instantiate()
	model.rotation.x = PI / 2.0
	return model


func launch(from: Vector3, at: Vector3, speed: float) -> void:
	global_position = from
	_velocity = (at - from).normalized() * speed
	_point()
	reset_physics_interpolation()


func _point() -> void:
	if _velocity.length() > 0.1:
		global_basis = Basis.looking_at(_velocity, Vector3.UP if absf(_velocity.normalized().y) < 0.98 else Vector3.BACK, true)


func _physics_process(delta: float) -> void:
	if _velocity == Vector3.ZERO:
		return
	var speed: float = _velocity.length()
	if is_instance_valid(target) and not target.is_dead() and not _met.has(target):
		var want: Vector3 = (target.global_position + Vector3.UP * minf(target.definition.height_3d * 0.6, 1.3) - global_position).normalized()
		if want.dot(_velocity / speed) > 0.5:
			_velocity = _velocity.normalized().lerp(want, clampf(delta * 9.0, 0.0, 1.0)).normalized() * speed
	var from: Vector3 = global_position
	var to: Vector3 = from + _velocity * delta
	_gone += speed * delta
	var middle: Vector3 = (from + to) * 0.5
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), Vector2(middle.x, middle.z), Vector2.ZERO, WIDE + speed * delta * 0.5):
		if _met.has(e):
			continue
		_strike(e, from)
		if _through <= 0:
			_end(e.global_position, false)
			return
		_through -= 1
	var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	var wall: Dictionary = get_world_3d().direct_space_state.intersect_ray(ray)
	if not wall.is_empty():
		global_position = (wall["position"] as Vector3) - _velocity.normalized() * 0.22
		_end(from, true)
		return
	global_position = to
	if _gone > _far * 0.75:
		_velocity.y -= 22.0 * delta  # tired, it comes down
	_point()
	var ground: float = _player.world.height_at(to.x, to.z) if _player.world != null else -INF
	if to.y < ground + 0.12:
		global_position.y = ground + 0.16
		_end(to, true)
	elif _gone > _far * 2.0:
		queue_free()


func _strike(e: Enemy3D, from: Vector3) -> void:
	_met.append(e)
	hit.source_position = Vector2(from.x, from.z)
	e.receive_hit(hit if _met.size() == 1 else hit.echo(hit.damage, hit.source_position, hit.knockback))
	var at: Vector3 = e.global_position + Vector3.UP * minf(e.definition.height_3d * 0.6, 1.3)
	SkillFx.sparks(get_parent(), at, Color(0.5, 0.75, 1.0) if hit.charged else Color(0.9, 0.82, 0.7), 14 if hit.charged else 7, 3.0)


## It stays where it stuck for a while; a good fletcher finds some again.
func _end(at: Vector3, stuck: bool) -> void:
	_velocity = Vector3.ZERO
	if stuck:
		SoundPlayer.at("arrow_stuck", global_position)
	if _player.world != null and randf() < _player.stats.total(Stats.FLETCHER):
		var rng: RandomNumberGenerator = RandomNumberGenerator.new()
		rng.randomize()
		var ground: Vector3 = Vector3(at.x, _player.world.height_at(at.x, at.z), at.z)
		ResourceDrop3D.spill(get_parent(), _player.world, _item, 1, ResourceDrop3D.mesh_from(_item.model_3d), _item.model_scale, ground, 1, rng)
		stuck = false
	if not stuck:
		queue_free()
		return
	for n: Node in get_children().slice(1):  # the streak behind it
		n.queue_free()
	var tw: Tween = create_tween()
	tw.tween_interval(STUCK)
	tw.tween_callback(queue_free)
