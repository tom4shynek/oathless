class_name InputProvider
extends Node
## Base class for anything that produces player intent: keyboard, gamepad,
## a future on-screen joystick, AI or automated tests.
##
## Gameplay code (Player, CameraRig) only talks to this API and never reads
## physical devices directly. Adding mobile controls later means adding one
## more InputProvider, not touching movement code.

## Disabled providers report no intent.
@export var enabled: bool = true


## Desired movement direction. Length is 0..1 (analog-ready), never above 1.
func get_move_vector() -> Vector2:
	return Vector2.ZERO


## Zoom steps requested since the last call (+ = zoom in). Reading resets it.
func consume_zoom_delta() -> float:
	return 0.0
