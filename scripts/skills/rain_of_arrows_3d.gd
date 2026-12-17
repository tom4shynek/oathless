class_name RainOfArrows3D
extends Node3D
## Arrows fall on a circle of ground for a while and stay stuck in it until it is over.

const HIGH: float = 10.0
const EVERY: float = 0.045
const FALL: float = 0.26

var _caster: SkillCaster
var _skill: SkillDefinition
var _weapon: WeaponDefinition
var _arrow: ItemDefinition
var _time: float = 0.0
var _next: float = 0.0
var _done: int = 0


func setup(caster: SkillCaster, skill: SkillDefinition, weapon: WeaponDefinition, arrow: ItemDefinition) -> void:
	_caster = caster
	_skill = skill
	_weapon = weapon
	_arrow = arrow


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	(func() -> void: SkillFx.mark(get_parent(), global_position, _skill.radius, Color(0.75, 0.9, 0.45), 0.8)).call_deferred()


func _physics_process(delta: float) -> void:
	_time += delta
	if _time > _skill.lasts + 1.2:
		queue_free()
		return
	if _time > _skill.lasts:
		return
	while _next < _time:
		_next += EVERY
		_fall()
	if _time > FALL and _time - FALL >= _done * _skill.lasts / _skill.count:
		_done += 1
		var here: Vector2 = Vector2(global_position.x, global_position.z)
		for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), here, Vector2.ZERO, _skill.radius):
			_caster.deal(e, _weapon, _skill.power, here, 0.4)


func _fall() -> void:
	var off: Vector2 = Vector2.from_angle(randf() * TAU) * sqrt(randf()) * _skill.radius
	var at: Vector3 = global_position + Vector3(off.x, 0.0, off.y)
	at.y = _caster.player.world.height_at(at.x, at.z) + 0.2
	var arrow: Node3D = Node3D.new()
	arrow.add_child(Arrow3D.model_of(_arrow))
	add_child(arrow)
	var from: Vector3 = at + Vector3(-2.2, HIGH, -1.2)
	arrow.global_position = from
	arrow.global_basis = Basis.looking_at(at - from, Vector3.BACK, true)
	var tw: Tween = arrow.create_tween()
	tw.tween_property(arrow, "global_position", at, FALL)
	tw.tween_callback(func() -> void: SkillFx.dust(get_parent(), at, 0.15, 2))
