class_name StepFx3D
extends Node
## What the player's feet stir up: a little dust where a running foot lands, a
## cloud where he throws himself down and where he comes up again.

const PUFFS: int = 8

var _player: Player3D
var _puffs: Array[CPUParticles3D] = []
var _next: int = 0
var _landing: float = -1.0

static var _mesh: QuadMesh


func setup(player: Player3D) -> void:
	_player = player
	for i: int in PUFFS:
		var p: CPUParticles3D = _puff()
		add_child(p)
		_puffs.append(p)
	player.animator.stepped.connect(_on_stepped)
	player.rolled.connect(func(direction: Vector2) -> void:
		_stir(_player.global_position, -direction, 12, 1.5)
		_landing = _player.roll_time * 0.45)


func _physics_process(delta: float) -> void:
	if _landing > 0.0:
		_landing -= delta
		if _landing <= 0.0:
			_stir(_player.global_position, _player.facing(), 12, 1.35)


func _on_stepped(left: bool) -> void:
	var v: Vector2 = Vector2(_player.velocity.x, _player.velocity.z)
	if v.length() < 3.0 or _player.is_rolling():
		return
	var side: Vector2 = Vector2(v.y, -v.x).normalized() * (0.1 if left else -0.1)
	_stir(_player.global_position + Vector3(side.x, 0.0, side.y), -v.normalized(), 4, 0.75)


func _stir(at: Vector3, away: Vector2, amount: int, size: float) -> void:
	var p: CPUParticles3D = _puffs[_next]
	_next = (_next + 1) % PUFFS
	p.amount = amount
	p.global_position = at + Vector3.UP * 0.07
	p.direction = Vector3(away.x, 0.55, away.y)
	p.scale_amount_min = size * 0.6
	p.scale_amount_max = size
	p.restart()


func _puff() -> CPUParticles3D:
	if _mesh == null:
		_mesh = QuadMesh.new()
		_mesh.size = Vector2(0.42, 0.42)
		var m: StandardMaterial3D = ForestFx._particle_material(ForestFx._dot_texture(Color(1, 1, 1, 0.55), Color(1, 1, 1, 0)), Color(0.5, 0.43, 0.33), 1.0, false)
		m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL  # dust is as bright as the place
		_mesh.material = m
	var p: CPUParticles3D = CPUParticles3D.new()
	p.top_level = true
	p.mesh = _mesh
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	p.emitting = false
	p.one_shot = true
	p.explosiveness = 0.9
	p.lifetime = 0.6
	p.local_coords = false
	p.spread = 50.0
	p.initial_velocity_min = 0.3
	p.initial_velocity_max = 1.1
	p.damping_min = 1.5
	p.damping_max = 2.5
	p.gravity = Vector3(0.0, 0.25, 0.0)
	var grow: Curve = Curve.new()
	grow.add_point(Vector2(0, 0.45))
	grow.add_point(Vector2(1, 1.0))
	p.scale_amount_curve = grow
	var fade: Gradient = Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0.5))
	fade.set_color(1, Color(1, 1, 1, 0.0))
	p.color_ramp = fade
	return p
