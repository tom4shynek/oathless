class_name Hud
extends CanvasLayer
## Minimal HUD: a controls hint that fades out, and an F3 debug readout.

@export var hint_duration: float = 7.0

var _player: Player
var _camera: CameraRig

@onready var _hint: Label = $Hint
@onready var _debug: Label = $Debug


func setup(player: Player, camera: CameraRig) -> void:
	_player = player
	_camera = camera


func _ready() -> void:
	_debug.visible = false
	var tween: Tween = create_tween()
	tween.tween_interval(hint_duration)
	tween.tween_property(_hint, "modulate:a", 0.0, 1.5)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"toggle_debug"):
		_debug.visible = not _debug.visible


func _process(_delta: float) -> void:
	if not _debug.visible or _player == null:
		return
	_debug.text = "FPS %d\nposition %s\nspeed %.0f\nfacing %s\nzoom %.2f" % [
		Engine.get_frames_per_second(),
		_player.global_position.round(),
		_player.velocity.length(),
		_player.facing.round(),
		_camera.get_zoom_level(),
	]
