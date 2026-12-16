class_name ScriptedInputProvider
extends InputProvider
## Intent set from code. Used by the tests and the screenshot runs; the same pattern
## will serve cutscenes or AI-driven companions later.

var _move: Vector2 = Vector2.ZERO
var _zoom: float = 0.0
var _pressed: Dictionary = {}
var _held: Dictionary = {}


## Simulates one press of a one-shot action (ATTACK, a hotbar key).
func press(action: StringName) -> void:
	_pressed[action] = true


func consume_action(action: StringName) -> bool:
	var was_pressed: bool = _pressed.get(action, false)
	_pressed[action] = false
	return was_pressed and enabled


func hold(action: StringName, on: bool) -> void:
	_held[action] = on


func is_action_held(action: StringName) -> bool:
	return enabled and _held.get(action, false)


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
