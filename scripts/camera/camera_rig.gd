class_name CameraRig
extends Camera2D
## Smooth follow camera for a top-down world.
##
## - Frame-rate independent exponential follow, run in the physics step and
##   smoothed by physics interpolation (no jitter against the player).
## - Small look-ahead in the direction of travel.
## - Hard cap on lag so the target can never leave the screen.
## - Zoom API usable from wheel/keys now and pinch gestures later.
## - Screen shake (offset only, so follow and limits are unaffected).

@export var target: Node2D
## Source of zoom intent (usually the player's InputRouter).
@export var input_provider: InputProvider

@export_group("Follow")
## Higher = tighter follow. ~7 feels weighty but responsive.
@export var follow_sharpness: float = 7.0
@export var look_ahead_distance: float = 70.0
@export var look_ahead_sharpness: float = 2.5
## Speed at which look-ahead reaches its full distance.
@export var look_ahead_full_speed: float = 280.0
## Maximum distance between camera centre and target.
@export var max_lag: float = 160.0

@export_group("Zoom")
@export var zoom_min: float = 0.6
@export var zoom_max: float = 1.6
@export var zoom_step: float = 0.1
@export var zoom_sharpness: float = 10.0

@export_group("Shake")
## How fast shake fades, per second.
@export var shake_decay: float = 9.0
@export var max_shake: float = 18.0

var _zoom_target: float = 1.0
var _look_ahead: Vector2 = Vector2.ZERO
var _shake: float = 0.0


func _ready() -> void:
	process_callback = Camera2D.CAMERA2D_PROCESS_PHYSICS
	position_smoothing_enabled = false
	_zoom_target = zoom.x
	snap_to_target()


func _physics_process(delta: float) -> void:
	if input_provider != null:
		var zoom_input: float = input_provider.consume_zoom_delta()
		if zoom_input != 0.0:
			zoom_by(zoom_input * zoom_step)
	_update_zoom(delta)
	_update_shake(delta)
	if target == null:
		return
	_update_follow(delta)


## Kick the camera; `strength` is the starting amplitude in pixels.
func shake(strength: float) -> void:
	_shake = minf(maxf(_shake, strength), max_shake)


func _update_shake(delta: float) -> void:
	if _shake <= 0.05:
		_shake = 0.0
		offset = Vector2.ZERO
		return
	offset = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * _shake
	_shake *= exp(-shake_decay * delta)


func _update_follow(delta: float) -> void:
	var target_velocity: Vector2 = Vector2.ZERO
	var body: CharacterBody2D = target as CharacterBody2D
	if body != null:
		target_velocity = body.velocity
	var desired_ahead: Vector2 = (target_velocity / look_ahead_full_speed).limit_length(1.0) * look_ahead_distance
	_look_ahead = _look_ahead.lerp(desired_ahead, 1.0 - exp(-look_ahead_sharpness * delta))
	var desired: Vector2 = target.global_position + _look_ahead
	var next: Vector2 = global_position.lerp(desired, 1.0 - exp(-follow_sharpness * delta))
	var offset_from_target: Vector2 = next - target.global_position
	if offset_from_target.length() > max_lag:
		next = target.global_position + offset_from_target.limit_length(max_lag)
	global_position = next


## Change zoom by a relative amount (+ = closer). Smoothly animated.
func zoom_by(amount: float) -> void:
	set_zoom_level(_zoom_target + amount)


## Set an absolute zoom level (1.0 = default). Clamped to zoom_min..zoom_max.
func set_zoom_level(level: float) -> void:
	_zoom_target = clampf(level, zoom_min, zoom_max)


func get_zoom_level() -> float:
	return zoom.x


## Jump straight to the target (spawn, teleport) without a visible slide.
func snap_to_target() -> void:
	if target == null:
		return
	_look_ahead = Vector2.ZERO
	global_position = target.global_position
	reset_physics_interpolation()


## Keep the view inside the playable world.
func set_world_bounds(bounds: Rect2) -> void:
	limit_left = int(bounds.position.x)
	limit_top = int(bounds.position.y)
	limit_right = int(bounds.end.x)
	limit_bottom = int(bounds.end.y)


func _update_zoom(delta: float) -> void:
	var level: float = lerpf(zoom.x, _zoom_target, 1.0 - exp(-zoom_sharpness * delta))
	if absf(level - _zoom_target) < 0.0005:
		level = _zoom_target
	zoom = Vector2(level, level)
