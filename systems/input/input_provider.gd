class_name InputProvider
extends Node
## Base class for anything that produces player intent: keyboard, gamepad,
## a future on-screen joystick, AI or automated tests.
##
## Gameplay code (Player, CameraRig) only talks to this API and never reads
## physical devices directly. Adding mobile controls later means adding one
## more InputProvider, not touching movement code.

## One-shot actions (pressed, not held). Gameplay asks consume_action().
const ATTACK: StringName = &"attack"
const DODGE: StringName = &"dodge"
## Hotbar slot keys: hotbar_1, hotbar_2, … (see hotbar_action()).
const HOTBAR_SLOTS: int = 4
## Use the nearest interactable (crafting table, door).
const INTERACT: StringName = &"interact"
## Building mode: rotate the preview, next piece, cancel.
const BUILD_ROTATE: StringName = &"build_rotate"
const BUILD_NEXT: StringName = &"build_next"
## Building mode: take the piece under the pointer back into the inventory.
const BUILD_PICKUP: StringName = &"build_pickup"
const CANCEL: StringName = &"cancel"

## Disabled providers report no intent.
@export var enabled: bool = true


## Desired movement direction. Length is 0..1 (analog-ready), never above 1.
func get_move_vector() -> Vector2:
	return Vector2.ZERO


## Zoom steps requested since the last call (+ = zoom in). Reading resets it.
func consume_zoom_delta() -> float:
	return 0.0


## True once per press of a one-shot action (ATTACK, DODGE). Reading resets it.
func consume_action(_action: StringName) -> bool:
	return false


## Action name for hotbar slot `index` (0-based): &"hotbar_1" …
static func hotbar_action(index: int) -> StringName:
	return StringName("hotbar_%d" % (index + 1))


## Where the player is pointing, in world coordinates (mouse cursor today,
## a touch later). Vector2.INF = this source has no pointer.
func get_pointer_world_position() -> Vector2:
	return Vector2.INF
