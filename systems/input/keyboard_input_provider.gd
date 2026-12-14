class_name KeyboardInputProvider
extends InputProvider
## Reads the project's InputMap actions. Bound today: WASD + arrow keys for
## movement, mouse wheel / +/- for zoom, left mouse / J for attack,
## Space / K for dodge, 1-3 for the hotbar. Gamepad stick events are bound to the
## same actions, so a controller works through this provider too.

const ACTION_LEFT: StringName = &"move_left"
const ACTION_RIGHT: StringName = &"move_right"
const ACTION_UP: StringName = &"move_up"
const ACTION_DOWN: StringName = &"move_down"
const ACTION_ZOOM_IN: StringName = &"zoom_in"
const ACTION_ZOOM_OUT: StringName = &"zoom_out"

var _zoom_delta: float = 0.0
var _pressed: Dictionary = {}


func get_move_vector() -> Vector2:
	if not enabled:
		return Vector2.ZERO
	# get_vector() already clamps diagonals to length 1 (no faster diagonals).
	return Input.get_vector(ACTION_LEFT, ACTION_RIGHT, ACTION_UP, ACTION_DOWN).limit_length(1.0)


func consume_zoom_delta() -> float:
	var delta: float = _zoom_delta
	_zoom_delta = 0.0
	return delta if enabled else 0.0


func consume_action(action: StringName) -> bool:
	var was_pressed: bool = _pressed.get(action, false)
	_pressed[action] = false
	return was_pressed and enabled


func _unhandled_input(event: InputEvent) -> void:
	for action: StringName in _one_shot_actions():
		if event.is_action_pressed(action, false):
			_pressed[action] = true
	if event.is_action_pressed(ACTION_ZOOM_IN):
		_zoom_delta += 1.0
	elif event.is_action_pressed(ACTION_ZOOM_OUT):
		_zoom_delta -= 1.0


func _one_shot_actions() -> Array[StringName]:
	var actions: Array[StringName] = [ATTACK, DODGE, INTERACT, BUILD_ROTATE, BUILD_NEXT, BUILD_PICKUP, CANCEL]
	for i: int in HOTBAR_SLOTS:
		actions.append(hotbar_action(i))
	return actions


func get_pointer_world_position() -> Vector2:
	if not enabled or not is_inside_tree():
		return Vector2.INF
	var viewport: Viewport = get_viewport()
	return viewport.get_canvas_transform().affine_inverse() * viewport.get_mouse_position()
