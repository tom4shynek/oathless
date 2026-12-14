class_name Player
extends CharacterBody2D
## Top-down player controller: 8-directional movement with acceleration,
## deceleration and collision. It knows nothing about input devices – it asks
## an InputProvider for intent each physics tick.

## Emitted when the 8-way facing direction changes.
signal facing_changed(facing: Vector2)

@export var input_provider: InputProvider

@export_group("Movement")
## Top speed in pixels per second.
@export var max_speed: float = 280.0
## Speed gained per second while moving.
@export var acceleration: float = 1900.0
## Speed lost per second when there is no input.
@export var deceleration: float = 2400.0
## Acceleration multiplier while reversing direction (snappier turns).
@export var turn_boost: float = 1.5

## Last movement direction snapped to one of 8 directions (unit vector).
var facing: Vector2 = Vector2.DOWN


func _physics_process(delta: float) -> void:
	var intent: Vector2 = Vector2.ZERO
	if input_provider != null:
		intent = input_provider.get_move_vector().limit_length(1.0)
	_apply_movement(intent, delta)
	move_and_slide()
	_update_facing(intent)


func _apply_movement(intent: Vector2, delta: float) -> void:
	var target_velocity: Vector2 = intent * max_speed
	var rate: float = deceleration
	if intent != Vector2.ZERO:
		rate = acceleration
		if velocity.dot(target_velocity) < 0.0:
			rate *= turn_boost
	velocity = velocity.move_toward(target_velocity, rate * delta)


func _update_facing(intent: Vector2) -> void:
	if intent.length_squared() < 0.04:
		return
	var snapped_dir: Vector2 = Vector2.from_angle(snappedf(intent.angle(), PI / 4.0))
	if not snapped_dir.is_equal_approx(facing):
		facing = snapped_dir
		facing_changed.emit(facing)
