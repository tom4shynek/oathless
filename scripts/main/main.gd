extends Node2D
## Composition root: wires level, player, input and camera together.
## Keeps every other script free of hard-coded references to the others.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player/player.tscn")

var player: Player
var _hit_stop: HitStop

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

	if player.builder != null:
		player.builder.grid = _level.buildings
	_hud.setup(player, _camera)
	_wire_combat_feedback()
	_maybe_start_smoke_test()


## Game feel for landed hits: a freeze-frame and a small camera kick.
func _wire_combat_feedback() -> void:
	_hit_stop = HitStop.new()
	_hit_stop.name = "HitStop"
	add_child(_hit_stop)
	if player.combat != null:
		player.combat.attack_hit.connect(_on_player_attack_hit)


func _on_player_attack_hit(hits: int, weapon: WeaponDefinition) -> void:
	_hit_stop.freeze(weapon.hitstop)
	_camera.shake(5.0 + 2.0 * float(hits))


## Debug builds only: F9 gives 100 wood and 40 stone (testing crafting/building).
func _unhandled_input(event: InputEvent) -> void:
	if OS.is_debug_build() and event.is_action_pressed(&"debug_give_resources") and player.inventory != null:
		player.inventory.add(load("res://data/items/wood.tres") as ItemDefinition, 100)
		player.inventory.add(load("res://data/items/stone.tres") as ItemDefinition, 40)


## `godot --path . -- --autotest [--shots=/abs/dir]` runs the automated check.
func _maybe_start_smoke_test() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if not args.has("--autotest"):
		return
	var test: SmokeTest = SmokeTest.new()
	add_child(test)
	test.run(player, _camera, _level, _input, args)
