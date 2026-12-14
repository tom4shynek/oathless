class_name ScriptedInputProvider
extends InputProvider
## Intent set from code. Used by the automated smoke test; the same pattern
## will serve cutscenes or AI-driven companions later.

var _move: Vector2 = Vector2.ZERO
var _zoom: float = 0.0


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
