class_name PlayerVisual
extends Node2D
## Placeholder animation for the player, fully procedural.
##
## Picks a directional body sprite (down / up / side) from the 8-way facing
## and blends idle <-> walk motion (bob, foot cycle, lean) from the real
## velocity, so transitions are always smooth and the feet never slide.
## Final art will replace this with an AnimationTree; Player stays unchanged.

enum View { DOWN, UP, SIDE }

@export var texture_down: Texture2D
@export var texture_up: Texture2D
@export var texture_side: Texture2D

@export_group("Motion")
## Pixels travelled per full step cycle (two steps).
@export var stride_length: float = 58.0
@export var bob_height: float = 3.5
@export var foot_swing: float = 8.0
@export var foot_lift: float = 4.0
## How quickly the idle/walk blend follows actual speed.
@export var blend_sharpness: float = 10.0
@export var max_lean_degrees: float = 4.0

var _player: Player
var _view: View = View.DOWN
var _walk_blend: float = 0.0
var _phase: float = 0.0
var _time: float = 0.0
var _turn_squash: float = 0.0

@onready var _body: Sprite2D = $Body
@onready var _foot_left: Sprite2D = $FootLeft
@onready var _foot_right: Sprite2D = $FootRight
@onready var _shadow: Sprite2D = $Shadow


func _ready() -> void:
	_player = get_parent() as Player
	assert(_player != null, "PlayerVisual must be a child of Player")
	_player.facing_changed.connect(_on_facing_changed)
	_set_view_from_facing(_player.facing)
	_turn_squash = 0.0


func _process(delta: float) -> void:
	_time += delta
	var speed: float = _player.velocity.length()
	var ratio: float = clampf(speed / maxf(_player.max_speed, 1.0), 0.0, 1.0)
	_walk_blend = lerpf(_walk_blend, ratio, 1.0 - exp(-blend_sharpness * delta))
	_phase = fmod(_phase + speed * delta / stride_length * TAU, TAU)
	_turn_squash = move_toward(_turn_squash, 0.0, delta * 5.0)
	_animate_body()
	_animate_feet()


func _animate_body() -> void:
	var bob: float = absf(sin(_phase)) * bob_height * _walk_blend
	var breathe: float = sin(_time * 2.2) * (1.0 - _walk_blend)
	_body.position.y = -bob
	var stretch: float = 1.0 + breathe * 0.012 - _turn_squash * 0.05
	_body.scale = Vector2(1.0 / stretch, stretch)
	var lean: float = clampf(_player.velocity.x / maxf(_player.max_speed, 1.0), -1.0, 1.0)
	_body.rotation = deg_to_rad(max_lean_degrees) * lean
	_shadow.scale = Vector2(0.44, 0.36) * (1.0 - bob * 0.01)


func _animate_feet() -> void:
	var step: float = sin(_phase) * _walk_blend
	var lift_a: float = maxf(0.0, cos(_phase)) * foot_lift * _walk_blend
	var lift_b: float = maxf(0.0, -cos(_phase)) * foot_lift * _walk_blend
	if _view == View.SIDE:
		var dir: float = -1.0 if _body.flip_h else 1.0
		_foot_left.position = Vector2(step * foot_swing * dir - 3.0 * dir, -4.0 - lift_a)
		_foot_right.position = Vector2(-step * foot_swing * dir + 3.0 * dir, -2.0 - lift_b)
	else:
		_foot_left.position = Vector2(-7.0, -4.0 + step * foot_swing * 0.4 - lift_a)
		_foot_right.position = Vector2(7.0, -4.0 - step * foot_swing * 0.4 - lift_b)


func _on_facing_changed(facing: Vector2) -> void:
	_set_view_from_facing(facing)
	_turn_squash = 1.0


## N -> back view, S -> front view, everything with a horizontal part -> profile.
func _set_view_from_facing(facing: Vector2) -> void:
	if absf(facing.x) < 0.1:
		_view = View.UP if facing.y < 0.0 else View.DOWN
	else:
		_view = View.SIDE
	match _view:
		View.DOWN:
			_body.texture = texture_down
			_body.flip_h = false
		View.UP:
			_body.texture = texture_up
			_body.flip_h = false
		View.SIDE:
			_body.texture = texture_side
			_body.flip_h = facing.x < 0.0
