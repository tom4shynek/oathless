class_name FollowCamera3D
extends Camera3D
## Top-down 3D follow camera: fixed yaw and pitch, eases after the target,
## looks a little ahead of where it goes,
## zooms with the InputProvider's zoom intent (positive = closer).

@export var target: Node3D
@export var input_provider: InputProvider
@export var yaw: float = 0.0
@export var pitch: float = 55.0
@export var distance: float = 24.0
@export var distance_min: float = 12.0
@export var distance_max: float = 42.0
@export var zoom_step: float = 3.0
@export var follow_sharpness: float = 7.0
@export var zoom_sharpness: float = 9.0
## Seconds of the target's way it looks ahead.
@export var look_ahead: float = 0.2

## Steps back this much more (a big fight).
var extra: float = 0.0
## Keeps this in sight too: looks this share of the way towards it, LEAN_MAX metres at most.
var also: Node3D
const LEAN: float = 0.45
const LEAN_MAX: float = 5.0
var _focus: Vector3
var _distance: float
var _ahead: Vector3 = Vector3.ZERO
var _last: Vector3


func _ready() -> void:
	# It moves every drawn frame; the target is asked where it is drawn, not where physics has it.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_distance = distance
	if target:
		_focus = target.global_position
		_last = _focus
	_apply()


func _process(delta: float) -> void:
	if input_provider:
		var z: float = input_provider.consume_zoom_delta()
		if z != 0.0:
			distance = clampf(distance - z * zoom_step, distance_min, distance_max)
	if target:
		var at: Vector3 = target.get_global_transform_interpolated().origin
		var way: Vector3 = (at - _last) / maxf(delta, 0.001)
		_last = at
		_ahead = _ahead.lerp((way * Vector3(1.0, 0.0, 1.0)).limit_length(8.0) * look_ahead, 1.0 - exp(-3.0 * delta))
		if also != null and is_instance_valid(also):
			at += ((also.global_position - at) * Vector3(1.0, 0.0, 1.0) * LEAN).limit_length(LEAN_MAX)
		_focus = _focus.lerp(at + _ahead + Vector3(0.0, 0.9, 0.0), 1.0 - exp(-follow_sharpness * delta))
	_distance = lerpf(_distance, distance + extra, 1.0 - exp(-(zoom_sharpness if extra == 0.0 else 2.5) * delta))
	_apply()


## Jump straight to the target (after spawning or teleporting).
func snap() -> void:
	if target:
		target.reset_physics_interpolation()
		_last = target.global_position
		_ahead = Vector3.ZERO
		_focus = target.global_position + Vector3(0.0, 0.9, 0.0)
	_distance = distance + extra
	_apply()


func _apply() -> void:
	var dir: Vector3 = Basis.from_euler(Vector3(-deg_to_rad(pitch), deg_to_rad(yaw), 0.0)) * Vector3(0.0, 0.0, 1.0)
	global_position = _focus + dir * _distance
	look_at(_focus, Vector3.UP)
