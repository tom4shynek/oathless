class_name PlayerVisual
extends Node2D
## Plays the player's pre-rendered 8-direction animations.
##
## Sheets come from tools/render (rows = 8 directions, row 0 = right, then
## clockwise in 45° steps like Vector2.angle(); columns = frames).
## Walk frames advance with distance travelled, not time, so the feet never
## slide and accelerating / slowing down blends naturally into idle.

@export_group("Sheets")
@export var idle_sheet: Texture2D
@export var idle_frames: int = 8
@export var walk_sheet: Texture2D
@export var walk_frames: int = 10
## Ground contact pixel inside one frame.
@export var pivot: Vector2 = Vector2(61.0, 131.0)

@export_group("Motion")
@export var idle_fps: float = 6.0
## Pixels travelled per full walk cycle (two steps).
@export var walk_cycle_distance: float = 165.0
## Below this speed the idle animation plays.
@export var walk_threshold: float = 30.0
## Brief squash when the direction changes, for a bit of life.
@export var turn_squash: float = 0.05

var _player: Player
var _walking: bool = false
var _walk_phase: float = 0.0
var _idle_time: float = 0.0
var _direction: int = 2
var _squash: float = 0.0

@onready var _body: Sprite2D = $Body
@onready var _cast_shadow: CastShadow = $CastShadow


func _ready() -> void:
	_player = get_parent() as Player
	assert(_player != null, "PlayerVisual must be a child of Player")
	_player.facing_changed.connect(_on_facing_changed)
	_direction = _direction_index(_player.facing)
	_body.centered = false
	_body.vframes = 8
	_show(idle_sheet, idle_frames, 0)


func _process(delta: float) -> void:
	var speed: float = _player.velocity.length()
	var walking: bool = speed > walk_threshold
	if walking != _walking:
		_walking = walking
		_walk_phase = 0.0 if walking else _walk_phase
		_idle_time = 0.0
	if _walking:
		_walk_phase = fmod(_walk_phase + speed * delta / walk_cycle_distance, 1.0)
		_show(walk_sheet, walk_frames, int(_walk_phase * walk_frames) % walk_frames)
	else:
		_idle_time += delta
		_show(idle_sheet, idle_frames, int(_idle_time * idle_fps) % idle_frames)
	_squash = move_toward(_squash, 0.0, delta * 6.0)
	_body.scale = Vector2(1.0 + _squash * turn_squash, 1.0 - _squash * turn_squash)


func _show(sheet: Texture2D, frames: int, frame_index: int) -> void:
	if _body.texture != sheet:
		_body.texture = sheet
		_body.hframes = frames
		_body.offset = -pivot
	_body.frame = _direction * frames + frame_index
	_cast_shadow.copy_from(_body)


func _on_facing_changed(facing: Vector2) -> void:
	_direction = _direction_index(facing)
	_squash = 1.0


## 0 = right, 1 = down-right, 2 = down … 7 = up-right.
static func _direction_index(facing: Vector2) -> int:
	return posmod(roundi(facing.angle() / (PI / 4.0)), 8)
