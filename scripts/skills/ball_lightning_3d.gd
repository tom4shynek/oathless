class_name BallLightning3D
extends Node3D
## A slow globe of lightning: drifts ahead and strikes everyone near it twice a second.

const SPEED: float = 2.6
const EVERY: float = 0.5
const HEIGHT: float = 1.25

var _caster: SkillCaster
var _skill: SkillDefinition
var _weapon: WeaponDefinition
var _radius: float = 3.2
var _left: float = 5.0
var _way: Vector2
var _wait: float = 0.15
var _since: float = 1.0
var _struck: Array[Enemy3D] = []
var _shine: float = 0.0
var _arcs: MeshInstance3D
var _ball: MeshInstance3D
var _light: OmniLight3D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func setup(caster: SkillCaster, skill: SkillDefinition, weapon: WeaponDefinition) -> void:
	_caster = caster
	_skill = skill
	_weapon = weapon
	_radius = skill.radius * caster.player.stats.scale(Stats.SPELL_AREA)
	_left = skill.lasts + caster.player.stats.total(Stats.SPELL_TIME)


func _ready() -> void:
	_rng.randomize()
	_arcs = LightningArc.canvas(self)
	_ball = LightningArc.ball(self, 2.0, 1.7)
	_light = OmniLight3D.new()
	_light.light_color = Color(0.5, 0.72, 1.0)
	_light.omni_range = 8.0
	add_child(_light)


func launch(from: Vector3, way: Vector2) -> void:
	_way = way.normalized()
	global_position = from + Vector3.UP * HEIGHT
	reset_physics_interpolation()


func _physics_process(delta: float) -> void:
	_left -= delta
	if _left <= 0.0:
		LightningHit3D.strike(get_parent(), global_position, null, _caster.player.world, 1.0)
		queue_free()
		return
	var to: Vector3 = global_position + Vector3(_way.x, 0.0, _way.y) * SPEED * delta
	to.y = lerpf(global_position.y, _caster.player.world.height_at(to.x, to.z) + HEIGHT, 0.1)
	global_position = to
	_wait -= delta
	if _wait <= 0.0:
		_wait = EVERY
		_struck = Enemy3D.find_in_arc(get_tree(), Vector2(to.x, to.z), Vector2.ZERO, _radius)
		if not _struck.is_empty():
			_shine = 0.22
		for e: Enemy3D in _struck:
			_caster.deal(e, _weapon, _skill.power, Vector2(to.x, to.z), 0.6)


func _process(delta: float) -> void:
	_since += delta
	_shine = maxf(0.0, _shine - delta)
	_light.light_energy = 2.4 + _rng.randf() * 1.5 + _shine * 14.0
	_ball.scale = Vector3.ONE * (2.0 + 0.2 * sin(Time.get_ticks_msec() * 0.013) + _shine * 3.0) * minf(1.0, _left * 2.0)
	if _since < 0.04:
		return
	_since = 0.0
	var mesh: ImmediateMesh = _arcs.mesh as ImmediateMesh
	mesh.clear_surfaces()
	var eye: Vector3 = LightningArc.eye(self)
	var here: Vector3 = get_global_transform_interpolated().origin
	for k: int in 7:
		var out: Vector3 = Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)).normalized()
		LightningArc.ribbon(mesh, LightningArc.jagged(here + out * 0.25, here + out * _rng.randf_range(0.6, 1.15), 0.25, _rng, 3), eye, 0.07, 1.0, 0.0)
	if _shine > 0.0:
		for e: Enemy3D in _struck:
			if is_instance_valid(e):
				LightningArc.ribbon(mesh, LightningArc.jagged(here, e.global_position + Vector3.UP * e.definition.height_3d * 0.55, 0.14, _rng, 4), eye, 0.16, 1.0, 0.8)
