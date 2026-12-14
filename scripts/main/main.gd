extends Node2D
## Composition root: wires level, player, input and camera together.
## Keeps every other script free of hard-coded references to the others.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player/player.tscn")

var player: Player

@onready var _level: Level = $Level
@onready var _camera: CameraRig = $CameraRig
@onready var _input: InputRouter = $PlayerInput
@onready var _hud: Hud = $HUD


func _ready() -> void:
	player = PLAYER_SCENE.instantiate() as Player
	player.input_provider = _input
	_level.spawn_player(player)

	_camera.target = player
	_camera.input_provider = _input
	_camera.set_world_bounds(_level.world_bounds)
	_camera.snap_to_target()

	_hud.setup(player, _camera)
	_maybe_start_smoke_test()


## `godot --path . -- --autotest [--shots=/abs/dir]` runs the automated check.
func _maybe_start_smoke_test() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if not args.has("--autotest"):
		return
	var test: SmokeTest = SmokeTest.new()
	add_child(test)
	test.run(player, _camera, _level, _input, args)
