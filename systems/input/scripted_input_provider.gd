class_name ScriptedInputProvider
extends InputProvider
## Intent set from code. Used by the automated smoke test; the same pattern
## will serve cutscenes or AI-driven companions later.

var _move: Vector2 = Vector2.ZERO
var _zoom: float = 0.0
var _pressed: Dictionary = {}
var _pointer: Vector2 = Vector2.INF


## Simulates one press of a one-shot action (ATTACK, DODGE).
func press(action: StringName) -> void:
	_pressed[action] = true


func consume_action(action: StringName) -> bool:
	var was_pressed: bool = _pressed.get(action, false)
	_pressed[action] = false
	return was_pressed and enabled


func set_move_vector(direction: Vector2) -> void:
	_move = direction.limit_length(1.0)


func push_zoom(steps: float) -> void:
	_zoom += steps


func get_move_vector() -> Vector2:
	return _move if enabled else Vector2.ZERO


func consume_zoom_delta() -> float:
	var delta: float = _zoom
	_zoom = 0.0
	return delta if enabled else 0.0


## Simulated pointer (world position). Vector2.INF = none (other sources win).
func set_pointer(world_position: Vector2) -> void:
	_pointer = world_position


func get_pointer_world_position() -> Vector2:
	return _pointer if enabled else Vector2.INF
