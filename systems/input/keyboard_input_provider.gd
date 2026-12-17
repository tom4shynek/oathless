class_name KeyboardInputProvider
extends InputProvider
## Reads the project's InputMap actions. Bound today: WASD + arrow keys for
## movement, mouse wheel / +/- for zoom, left mouse / J for attack / swing,
## Q, right mouse and R for the three skills, E for interact (picking), Space / pad B for the dodge roll, 1-9 and 0 for the hotbar. Gamepad stick events are bound to the
## same actions, so a controller works through this provider too.

const ACTION_LEFT: StringName = &"move_left"
const ACTION_RIGHT: StringName = &"move_right"
const ACTION_UP: StringName = &"move_up"
const ACTION_DOWN: StringName = &"move_down"
const ACTION_ZOOM_IN: StringName = &"zoom_in"
const ACTION_ZOOM_OUT: StringName = &"zoom_out"

var _zoom_delta: float = 0.0
var _pressed: Dictionary = {}
var _held: Dictionary = {}


func _ready() -> void:
	const DIGITS: Array[Key] = [KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9, KEY_0]
	for i: int in HOTBAR_SLOTS:  # the project's input map names only the first four
		var key: Array[Key] = [DIGITS[i]]
		InputProvider.ensure_action(hotbar_action(i), key)
	const SKILL_KEYS: Array[Key] = [KEY_Q, KEY_NONE, KEY_R]  # the middle one is the right mouse button
	const SKILL_PADS: Array[JoyButton] = [JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_Y, JOY_BUTTON_RIGHT_SHOULDER]
	for i: int in SKILL_SLOTS:
		if InputMap.has_action(skill_action(i)):
			continue
		var keys: Array[Key] = []
		if SKILL_KEYS[i] != KEY_NONE:
			keys.append(SKILL_KEYS[i])
		InputProvider.ensure_action(skill_action(i), keys)
		if SKILL_KEYS[i] == KEY_NONE:
			var mouse: InputEventMouseButton = InputEventMouseButton.new()
			mouse.button_index = MOUSE_BUTTON_RIGHT
			InputMap.action_add_event(skill_action(i), mouse)
		var shoulder: InputEventJoypadButton = InputEventJoypadButton.new()
		shoulder.button_index = SKILL_PADS[i]
		InputMap.action_add_event(skill_action(i), shoulder)
	if not InputMap.has_action(DODGE):
		var space: Array[Key] = [KEY_SPACE]
		InputProvider.ensure_action(DODGE, space)
		var pad: InputEventJoypadButton = InputEventJoypadButton.new()
		pad.button_index = JOY_BUTTON_B
		InputMap.action_add_event(DODGE, pad)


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


## Only a press that began in the world counts, not one on a button of the HUD.
func is_action_held(action: StringName) -> bool:
	if _held.get(action, false) and not Input.is_action_pressed(action):
		_held[action] = false
	return enabled and _held.get(action, false)


func _unhandled_input(event: InputEvent) -> void:
	for action: StringName in _one_shot_actions():
		if event.is_action_pressed(action, false):
			_pressed[action] = true
			_held[action] = true
	if event.is_action_pressed(ACTION_ZOOM_IN):
		_zoom_delta += 1.0
	elif event.is_action_pressed(ACTION_ZOOM_OUT):
		_zoom_delta -= 1.0


func _one_shot_actions() -> Array[StringName]:
	var actions: Array[StringName] = [ATTACK, INTERACT, DODGE]
	for i: int in HOTBAR_SLOTS:
		actions.append(hotbar_action(i))
	for i: int in SKILL_SLOTS:
		actions.append(skill_action(i))
	return actions
