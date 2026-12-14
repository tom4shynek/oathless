class_name PlayerVisual
extends Node2D
## Plays the player's pre-rendered 8-direction animations.
##
## Sheets come from tools/render (rows = 8 directions, row 0 = right, then
## clockwise in 45° steps like Vector2.angle(); columns = frames).
## Walk frames advance with distance travelled, not time, so the feet never
## slide and accelerating / slowing down blends naturally into idle.

## The sheets drawn; swapped by set_sheets() when the player changes tool.
@export var sheets: CharacterSheets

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
	_show(sheets.idle_sheet, sheets.idle_frames, 0)


## Switch to another sheet set (e.g. holding the axe). Takes effect this frame.
func set_sheets(new_sheets: CharacterSheets) -> void:
	if new_sheets == null or new_sheets == sheets:
		return
	sheets = new_sheets
	_body.texture = null  # force _show() to re-apply frames and pivot


func _process(delta: float) -> void:
	_squash = move_toward(_squash, 0.0, delta * 6.0)
	_body.scale = Vector2(1.0 + _squash * turn_squash, 1.0 - _squash * turn_squash)
	var combat: PlayerCombat = _player.combat
	var s: CharacterSheets = sheets
	if combat != null and combat.is_attacking() and s.attack_sheet != null:
		var frame: int = int(_attack_phase(combat) * s.attack_frames)
		_show(s.attack_sheet, s.attack_frames, mini(frame, s.attack_frames - 1))
		return
	if combat != null and combat.is_dodging() and s.dodge_sheet != null:
		var frame: int = int(combat.dodge_progress() * s.dodge_frames)
		_show(s.dodge_sheet, s.dodge_frames, mini(frame, s.dodge_frames - 1))
		return
	var speed: float = _player.velocity.length()
	var walking: bool = speed > walk_threshold
	if walking != _walking:
		_walking = walking
		_walk_phase = 0.0 if walking else _walk_phase
		_idle_time = 0.0
	if _walking:
		_walk_phase = fmod(_walk_phase + speed * delta / walk_cycle_distance, 1.0)
		_show(s.walk_sheet, s.walk_frames, int(_walk_phase * s.walk_frames) % s.walk_frames)
	else:
		_idle_time += delta
		_show(s.idle_sheet, s.idle_frames, int(_idle_time * idle_fps) % s.idle_frames)


## Maps attack time onto the rendered swing: the sheet's first half is the
## wind-up, the blow lands around 55 %, so windup / active / recovery are
## stretched to line the visible strike up with the actual hit.
func _attack_phase(combat: PlayerCombat) -> float:
	var w: WeaponDefinition = combat.weapon
	var t: float = combat.attack_time()
	if t < w.windup:
		return 0.5 * t / w.windup
	if t < w.windup + w.active:
		return 0.5 + 0.2 * (t - w.windup) / w.active
	return 0.7 + 0.3 * clampf((t - w.windup - w.active) / w.recovery, 0.0, 1.0)


func _show(sheet: Texture2D, frames: int, frame_index: int) -> void:
	if _body.texture != sheet:
		_body.texture = sheet
		_body.hframes = frames
		_body.offset = -sheets.pivot
	_body.frame = _direction * frames + frame_index
	_cast_shadow.copy_from(_body)


func _on_facing_changed(facing: Vector2) -> void:
	_direction = _direction_index(facing)
	_squash = 1.0


## 0 = right, 1 = down-right, 2 = down … 7 = up-right.
static func _direction_index(facing: Vector2) -> int:
	return posmod(roundi(facing.angle() / (PI / 4.0)), 8)
