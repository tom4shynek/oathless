class_name WandCharge3D
extends Node3D
## The wand gathering a spell: small arcs run together at its tip, a light grows,
## and it flashes when the bolt leaves. One per cast, at the tip of what the player holds.

const FLICKER: float = 0.04
const AFTER: float = 0.14

var _player: Player3D
var _length: float = 0.25
var _time: float = 0.0
var _since: float = 1.0
var _released: float = -1.0
var _arcs: MeshInstance3D
var _ball: MeshInstance3D
var _light: OmniLight3D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


## `length` = seconds until the bolt leaves.
func setup(player: Player3D, length: float) -> void:
	_player = player
	_length = maxf(length, 0.05)


func _ready() -> void:
	process_priority = 10  # after the hand has moved
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rng.randomize()
	_arcs = LightningArc.canvas(self)
	_ball = LightningArc.ball(self, 0.2, 0.0)
	_light = OmniLight3D.new()
	_light.light_color = Color(0.5, 0.72, 1.0)
	_light.omni_range = 4.5
	_light.light_energy = 0.0
	add_child(_light)


## The bolt is gone: a flash, then out. `fired` = false when the cast was broken off.
func release(fired: bool = true) -> void:
	if not fired:
		queue_free()
	elif _released < 0.0:
		_released = 0.0


func _process(delta: float) -> void:
	if not is_instance_valid(_player):
		queue_free()
		return
	_time += delta
	_since += delta
	global_position = _player.tool_tip()
	_arcs.global_position = global_position  # they travel with the tip
	var mesh: ImmediateMesh = _arcs.mesh as ImmediateMesh
	if _released >= 0.0:
		_released += delta
		var left: float = maxf(0.0, 1.0 - _released / AFTER)
		mesh.clear_surfaces()
		_ball.scale = Vector3.ONE * lerpf(1.5, 0.9, left)
		(_ball.material_override as ShaderMaterial).set_shader_parameter("strength", 2.4 * left * left)
		_light.light_energy = 3.2 * left
		if _released >= AFTER:
			queue_free()
		return
	var t: float = clampf(_time / _length, 0.0, 1.0)
	_ball.scale = Vector3.ONE * lerpf(0.25, 0.75, t * t)
	(_ball.material_override as ShaderMaterial).set_shader_parameter("strength", (0.3 + 1.1 * t) * _rng.randf_range(0.8, 1.0))
	_light.light_energy = 2.6 * t * _rng.randf_range(0.75, 1.0)
	if _since < FLICKER:
		return
	_since = 0.0
	mesh.clear_surfaces()
	for k: int in 3:
		var out: Vector3 = Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.6, 1), _rng.randf_range(-1, 1)).normalized()
		LightningArc.ribbon(mesh, LightningArc.jagged(Vector3.ZERO, out * lerpf(0.6, 0.28, t), 0.18, _rng, 3), LightningArc.eye(self) - global_position,
			0.045, 0.5 + 0.5 * t, 0.1)
