extends Node3D
## Composition root of the 3D game (the main scene): the forest world, the
## player with keyboard/gamepad input, tools and inventory, the follow camera
## and the HUD (tool hotbar, health, picking prompt, resource counts, minimap, the full map).
## `-- --shots=/abs/dir` hands the player over to Showcase for screenshots.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player/player_3d.tscn")

@onready var _input: InputRouter = $PlayerInput
@onready var _hint: Label = $HUD/Hint
@onready var _loading: Control = $Loading/Screen
@onready var _fallen: Label = $HUD/Fallen
@onready var enemies: EnemyCamps3D = $Enemies
@onready var wild: WildSpawns3D = $Wildlife

## Seconds lying fallen before getting up at the spawn.
@export var revive_delay: float = 3.5


var world: ForestWorld
var player: Player3D
var camera: FollowCamera3D
var minimap: Minimap
var world_map: WorldMap


func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	ForestWorld.apply_render_settings(get_viewport(), args.has("--hq"))
	# Building the forest blocks for a few seconds: show the loading screen first.
	_loading.visible = true
	_hint.visible = false
	await get_tree().process_frame
	await get_tree().process_frame
	world = ForestWorld.new()
	world.name = "World"
	add_child(world)
	player = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = _input
	player.world = world
	add_child(player)
	player.global_position = world.spawn_point()
	($HUD/Toolbar as Toolbar).setup(player.tools, player.inventory)
	($HUD/Resources as ResourcePanel).setup(player.inventory)
	($HUD/Health as PlayerHealthBar).setup(player.health, $HUD/Vignette)
	player.fell.connect(_on_player_fell)
	($HUD/Prompt as ForagePrompt).setup(player.get_node("Forager") as Forager3D)
	($HUD/Status as StatusIcons).setup(player.status)
	enemies.setup(world, player)
	wild.setup(world, player, enemies)
	_add_maps()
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
			var tour: Showcase = Showcase.new()
			tour.setup(self, a.substr(8))
			add_child(tour)


## Minimap in the top-right corner (resources list below it) and the full map on M.
func _add_maps() -> void:
	minimap = Minimap.new()
	minimap.name = "Minimap"
	$HUD.add_child(minimap)
	minimap.anchor_left = 1.0
	minimap.anchor_right = 1.0
	minimap.offset_left = -minimap.size.x - 30.0
	minimap.offset_right = -30.0
	minimap.offset_top = 18.0
	minimap.offset_bottom = 18.0 + minimap.size.y
	minimap.setup(world, player, enemies)
	world_map = WorldMap.new()
	world_map.name = "WorldMap"
	add_child(world_map)
	world_map.setup(world, player, enemies)


func _on_player_fell() -> void:
	_fallen.visible = true
	_fallen.modulate.a = 0.0
	var tw: Tween = create_tween()
	tw.tween_property(_fallen, "modulate:a", 1.0, 0.8)
	await get_tree().create_timer(revive_delay).timeout
	_fallen.visible = false
	player.revive(world.spawn_point())
	camera.snap()
