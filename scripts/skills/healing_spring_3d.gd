class_name HealingSpring3D
extends Node3D
## Water that wells up where the player stood and heals him as long as he is in it.

const EVERY: float = 0.5

var _player: Player3D
var _radius: float = 2.6
var _left: float = 8.0
var _rate: float = 1.0  # health a second
var _wait: float = 0.0
var _part: float = 0.0


func setup(player: Player3D, radius: float, lasts: float, rate: float) -> void:
	_player = player
	_radius = radius
	_left = lasts
	_rate = rate


func _ready() -> void:
	_well.call_deferred()


func _physics_process(delta: float) -> void:
	_left -= delta
	_wait -= delta
	if _left <= 0.0 or _wait > 0.0:
		return
	_wait = EVERY
	if _player.is_dead() or _player.ground().distance_to(Vector2(global_position.x, global_position.z)) > _radius:
		return
	_part += _rate * EVERY
	if _part >= 1.0:
		_player.health.heal(floori(_part))
		_part -= floorf(_part)


func _well() -> void:
	var pool: MeshInstance3D = SkillFx.pool(self, _radius, Color(0.12, 0.62, 0.66), _player.world)
	var drops: CPUParticles3D = SkillFx.rising(self, _radius * 0.85, Color(0.45, 1.0, 0.85), 34)
	var light: OmniLight3D = OmniLight3D.new()
	light.light_color = Color(0.4, 0.95, 0.85)
	light.light_energy = 0.0
	light.omni_range = _radius * 2.2
	light.position.y = 1.2
	add_child(light)
	var mat: ShaderMaterial = pool.material_override as ShaderMaterial
	var tw: Tween = create_tween()
	tw.tween_method(func(v: float) -> void:
		mat.set_shader_parameter("grown", v)
		light.light_energy = v * 1.6, 0.0, 1.0, 0.6).set_trans(Tween.TRANS_SINE)
	tw.tween_interval(maxf(_left - 1.4, 0.1))
	tw.tween_callback(func() -> void: drops.emitting = false)
	tw.tween_method(func(v: float) -> void:
		mat.set_shader_parameter("grown", v)
		light.light_energy = v * 1.6, 1.0, 0.0, 0.8)
	tw.tween_interval(1.2)
	tw.tween_callback(queue_free)
