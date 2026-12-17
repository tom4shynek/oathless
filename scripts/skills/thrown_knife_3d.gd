class_name ThrownKnife3D
extends Node3D
## A knife of the Fan of Knives: flies straight, sticks in the first enemy or trunk.

const SPEED: float = 21.0

var caster: SkillCaster
var weapon: WeaponDefinition
var power: float = 1.0
var reach: float = 10.0
var _way: Vector3
var _gone: float = 0.0
var _spin: Node3D


func launch(from: Vector3, way: Vector2) -> void:
	_way = Vector3(way.x, 0.0, way.y).normalized()
	global_position = from
	rotation.y = atan2(_way.x, _way.z)
	_spin = Node3D.new()
	add_child(_spin)
	if ResourceLoader.exists(weapon.model_3d):
		var model: Node3D = (load(weapon.model_3d) as PackedScene).instantiate()
		model.scale = Vector3.ONE * 0.9
		_spin.add_child(model)
	SkillFx.streak(self, Color(0.75, 0.95, 0.55, 0.5))
	reset_physics_interpolation()


func _physics_process(delta: float) -> void:
	if _way == Vector3.ZERO:
		return
	var from: Vector3 = global_position
	var to: Vector3 = from + _way * SPEED * delta
	to.y = lerpf(from.y, caster.player.world.height_at(to.x, to.z) + 1.0, 0.3)
	_gone += SPEED * delta
	_spin.rotation.x += 24.0 * delta
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), Vector2(to.x, to.z), Vector2.ZERO, 0.35):
		caster.deal(e, weapon, power, Vector2(from.x, from.z), 1.0)
		_end(to)
		return
	var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	if not get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
		_end(from)
		return
	global_position = to
	if _gone > reach:
		queue_free()


func _end(at: Vector3) -> void:
	SkillFx.sparks(get_parent(), at, Color(0.9, 0.9, 0.8), 8, 3.0)
	queue_free()
