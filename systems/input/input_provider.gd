class_name InputProvider
extends Node
## Base class for anything that produces player intent: keyboard, gamepad,
## a future on-screen joystick, AI or automated tests.
##
## Gameplay code (Player3D, Gatherer3D, FollowCamera3D) only talks to this API and never reads
## physical devices directly. Adding mobile controls later means adding one
## more InputProvider, not touching movement code.

## One-shot actions (pressed, not held). Gameplay asks consume_action().
const ATTACK: StringName = &"attack"
const INTERACT: StringName = &"interact"
const DODGE: StringName = &"dodge"
## Hotbar slot keys: hotbar_1, hotbar_2, … (see hotbar_action()).
const HOTBAR_SLOTS: int = 10
## Active skills: skill_1 … (see skill_action()).
const SKILL_SLOTS: int = 3

## Disabled providers report no intent.
@export var enabled: bool = true


## Desired movement direction. Length is 0..1 (analog-ready), never above 1.
func get_move_vector() -> Vector2:
	return Vector2.ZERO


## Zoom steps requested since the last call (+ = zoom in). Reading resets it.
func consume_zoom_delta() -> float:
	return 0.0


## True once per press of a one-shot action (ATTACK, a hotbar key). Reading resets it.
func consume_action(_action: StringName) -> bool:
	return false


## Is a one-shot action held down (swinging on while the button is)?
func is_action_held(_action: StringName) -> bool:
	return false


## Action name for hotbar slot `index` (0-based): &"hotbar_1" …
static func hotbar_action(index: int) -> StringName:
	return StringName("hotbar_%d" % (index + 1))


static func skill_action(index: int) -> StringName:
	return StringName("skill_%d" % (index + 1))


## Adds an action with its keys unless the project's input map has it.
static func ensure_action(name: StringName, with_keys: Array[Key]) -> void:
	if name == &"" or InputMap.has_action(name):
		return
	InputMap.add_action(name)
	for code: Key in with_keys:
		var key: InputEventKey = InputEventKey.new()
		key.physical_keycode = code
		InputMap.action_add_event(name, key)
