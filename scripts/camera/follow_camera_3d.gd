class_name FollowCamera3D
extends Camera3D
## Top-down 3D follow camera: fixed yaw and pitch, eases after the target,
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

var _focus: Vector3
var _distance: float


func _ready() -> void:
	_distance = distance
	if target:
		_focus = target.global_position
	_apply()


func _process(delta: float) -> void:
	if input_provider:
		var z: float = input_provider.consume_zoom_delta()
		if z != 0.0:
			distance = clampf(distance - z * zoom_step, distance_min, distance_max)
	if target:
		_focus = _focus.lerp(target.global_position + Vector3(0.0, 0.9, 0.0), 1.0 - exp(-follow_sharpness * delta))
	_distance = lerpf(_distance, distance, 1.0 - exp(-zoom_sharpness * delta))
	_apply()


## Jump straight to the target (after spawning or teleporting).
func snap() -> void:
	if target:
		_focus = target.global_position + Vector3(0.0, 0.9, 0.0)
	_distance = distance
	_apply()


func _apply() -> void:
	var dir: Vector3 = Basis.from_euler(Vector3(-deg_to_rad(pitch), deg_to_rad(yaw), 0.0)) * Vector3(0.0, 0.0, 1.0)
	global_position = _focus + dir * _distance
	look_at(_focus, Vector3.UP)
