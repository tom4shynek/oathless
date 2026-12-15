extends Node3D
## Composition root of the 3D game (the main scene): the forest world, the
## player with keyboard/gamepad input, tools and inventory, the follow camera
## and the HUD (tool hotbar, resource counts). The 2D game is
## still in res://scenes/main/main.tscn (its smoke test: `-- --autotest`,
## which this scene forwards there).

const PLAYER_SCENE: PackedScene = preload("res://scenes/player3d/player_3d.tscn")
const MAIN_2D: String = "res://scenes/main/main.tscn"

@onready var _input: InputRouter = $PlayerInput
@onready var _hint: Label = $HUD/Hint
@onready var _loading: Control = $Loading/Screen

## Asset kit of the world ("wildwood", "brightwood"); empty = --kit=... or wildwood.
@export var kit: String = ""

var world: ForestWorld
var player: Player3D
var camera: FollowCamera3D


func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--autotest"):
		get_tree().change_scene_to_file.call_deferred(MAIN_2D)
		return
	ForestWorld.apply_render_settings(get_viewport(), args.has("--hq"))
	# Building the forest blocks for a few seconds: show the loading screen first.
	_loading.visible = true
	_hint.visible = false
	await get_tree().process_frame
	await get_tree().process_frame
	world = ForestWorld.new()
	world.name = "World"
	world.kit = kit
	add_child(world)
	player = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = _input
	player.world = world
	add_child(player)
	player.global_position = world.spawn_point()
	($HUD/Toolbar as Toolbar).setup(player.tools, player.inventory)
	($HUD/Resources as ResourcePanel).setup(player.inventory)
	camera = FollowCamera3D.new()
	camera.name = "Camera"
	camera.fov = 34.0
	camera.far = 400.0
	camera.target = player
	camera.input_provider = _input
	add_child(camera)
	camera.make_current()
	camera.snap()
	# Let the first frames compile shaders behind the loading screen, then fade it out.
	for i: int in 3:
		await get_tree().process_frame
	_hint.visible = true
	var fade: Tween = create_tween()
	fade.tween_property(_loading, "modulate:a", 0.0, 0.6)
	fade.tween_callback(_loading.hide)
	for a: String in args:
		if a.begins_with("--shots="):
			_take_shots.call_deferred(a.substr(8))


## Screenshots while the player walks a short loop round the clearing, then quit.
func _take_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	_input.add_child(scripted)
	_hint.visible = false
	for i: int in 30:
		await get_tree().process_frame
	_save(dir, "01_spawn")
	var legs: Array = [[Vector2(0, -1), "02_walk_north"], [Vector2(-1, 0.3), "03_walk_west"], [Vector2(-0.6, 1), "04_pond"]]
	for leg: Array in legs:
		scripted.set_move_vector(leg[0])
		for i: int in 150:
			await get_tree().process_frame
		_save(dir, leg[1])
	scripted.set_move_vector(Vector2.ZERO)
	camera.distance = 36.0
	for i: int in 60:
		await get_tree().process_frame
	_save(dir, "05_zoomed_out")
	await _gather_shots(dir, scripted)
	print("Main 3D shots saved to %s; player at %s; %.1f FPS" % [dir, player.global_position, Engine.get_frames_per_second()])
	get_tree().quit()


## Fells the tree nearest the spawn and picks up its wood, with pictures.
func _gather_shots(dir: String, scripted: ScriptedInputProvider) -> void:
	camera.distance = 16.0
	var sp: Vector3 = world.spawn_point()
	var tree: Dictionary = {}
	var bd: float = INF
	for t: Dictionary in world.harvest.targets:
		var p: Vector2 = t["pos"]
		var d: float = p.distance_to(Vector2(sp.x, sp.z))
		if (t["def"] as HarvestableDefinition).kind == "tree" and d < bd and world.is_walkable(p.x + 1.5, p.y):
			tree = t
			bd = d
	if tree.is_empty():
		return
	var tp: Vector2 = tree["pos"]
	var x: float = tp.x + float(tree["radius"]) + 0.9
	player.global_position = Vector3(x, world.height_at(x, tp.y), tp.y)
	camera.snap()
	for i: int in 40:
		await get_tree().process_frame
	_save(dir, "06_at_tree")
	var k: int = 0
	while tree["alive"] and k < 10:
		scripted.press(InputProvider.ATTACK)
		for i: int in 18:
			await get_tree().physics_frame
		if k == 0:
			_save(dir, "07_windup")
		for i: int in 8:
			await get_tree().physics_frame
		if k == 0:
			_save(dir, "08_blow")
		for i: int in 22:
			await get_tree().physics_frame
		k += 1
	for i: int in 50:
		await get_tree().physics_frame
	_save(dir, "09_falling")
	for i: int in 130:
		await get_tree().physics_frame
	_save(dir, "10_wood_on_ground")
	for d: Node in get_tree().get_nodes_in_group(ResourceDrop3D.GROUP):
		if is_instance_valid(d) and not d.is_queued_for_deletion():
			player.global_position = (d as Node3D).global_position
			for i: int in 30:
				await get_tree().physics_frame
	for i: int in 30:
		await get_tree().physics_frame
	_save(dir, "11_collected")


func _save(dir: String, name: String) -> void:
	get_viewport().get_texture().get_image().save_png(dir.path_join(name + ".png"))
