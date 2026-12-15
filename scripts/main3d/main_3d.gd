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
@onready var _fallen: Label = $HUD/Fallen
@onready var enemies: EnemyCamps3D = $Enemies

## Seconds lying fallen before getting up at the spawn.
@export var revive_delay: float = 3.5

## Asset kit of the world ("wildwood", "brightwood"); empty = --kit=... or wildwood.
@export var kit: String = ""

var world: ForestWorld
var player: Player3D
var camera: FollowCamera3D
var minimap: Minimap
var world_map: WorldMap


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
	($HUD/Health as PlayerHealthBar).setup(player.health, $HUD/Vignette)
	player.fell.connect(_on_player_fell)
	enemies.setup(world, player)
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
			_take_shots.call_deferred(a.substr(8))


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


## Screenshots while the player walks a short loop round the clearing, then quit.
func _take_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	_input.add_child(scripted)
	_hint.visible = false
	for i: int in 30:
		await get_tree().process_frame
	_save(dir, "01_spawn")
	if OS.get_cmdline_user_args().has("--world-shots-only"):
		await _world_shots(dir)
		get_tree().quit()
		return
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
	await _combat_shots(dir, scripted)
	await _world_shots(dir)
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


## Walks up to the nearest goblin camp and fights it, with pictures.
func _combat_shots(dir: String, scripted: ScriptedInputProvider) -> void:
	if enemies.camps.is_empty():
		return
	var sp: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	var camp: Vector2 = enemies.camps[0]
	for c: Vector2 in enemies.camps:
		if c.distance_to(sp) < camp.distance_to(sp):
			camp = c
	var at: Vector2 = camp + camp.direction_to(sp) * 9.0
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	scripted.press(InputProvider.hotbar_action(1))  # the wand first
	camera.distance = 15.0
	camera.snap()
	for i: int in 20:
		await get_tree().physics_frame
	_save(dir, "12_goblin_camp_wand_target")
	var bolt_saved: bool = false
	var frame: int = 0
	while frame < 60 * 4:
		frame += 1
		if frame % 40 == 1:
			scripted.press(InputProvider.ATTACK)
		await get_tree().physics_frame
		if not bolt_saved:
			for n: Node in get_children():
				if n is LightningBolt3D and (n as LightningBolt3D)._history.size() >= 5:
					bolt_saved = true
					_save(dir, "12b_lightning")
	scripted.press(InputProvider.hotbar_action(0))
	var fireball_saved: bool = false
	frame = 0
	while frame < 60 * 14 and not enemies.enemies().is_empty():
		frame += 1
		if player.health.current < 8:
			player.health.heal(20)  # keep the camera on the fight
		var foes: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), Vector2(player.global_position.x, player.global_position.z),
			Vector2.ZERO, 30.0)
		if not foes.is_empty() and frame > 90:
			var f: Vector3 = foes[0].global_position
			var to: Vector2 = Vector2(f.x - player.global_position.x, f.z - player.global_position.z)
			scripted.set_move_vector(to.normalized() if to.length() > 1.6 else Vector2.ZERO)
			if to.length() < 2.2 and frame % 20 == 0:
				scripted.press(InputProvider.ATTACK)
		await get_tree().physics_frame
		if frame == 80:
			_save(dir, "13_goblins_charge")
		if frame == 200:
			_save(dir, "14_melee")
		if not fireball_saved:
			for n: Node in enemies.get_children():
				if n is Fireball3D:
					fireball_saved = true
					_save(dir, "15_fireball")
					break
	scripted.set_move_vector(Vector2.ZERO)
	for i: int in 50:
		await get_tree().physics_frame
	_save(dir, "16_loot")
	for d: Node in get_tree().get_nodes_in_group(ResourceDrop3D.GROUP):
		if is_instance_valid(d) and not d.is_queued_for_deletion():
			player.global_position = (d as Node3D).global_position
			for i: int in 25:
				await get_tree().physics_frame
	for i: int in 30:
		await get_tree().physics_frame
	_save(dir, "17_coins_collected")
	# The camp on the far shore of the pond.
	var home: Vector2 = world.scatter.sites.get("homestead", sp)
	for c: Vector2 in enemies.camps:
		if world.terrain.pond_dist(c) < 2.2 and (c - ForestTerrain.POND_C).dot(ForestTerrain.POND_C - home) > 0.0:
			var q: Vector2 = c + c.direction_to(ForestTerrain.POND_C) * 7.0
			player.global_position = Vector3(q.x, world.height_at(q.x, q.y), q.y)
			player.health.heal(20)
			scripted.press(InputProvider.hotbar_action(1))
			camera.distance = 22.0
			camera.snap()
			for i: int in 40:
				await get_tree().physics_frame
			_save(dir, "18_pond_camp")
			break


## A meadow, the goblin encampment (goblins held still) and the maps.
func _world_shots(dir: String) -> void:
	enemies.process_mode = Node.PROCESS_MODE_DISABLED
	player.health.heal(100)
	var m: Vector3 = ForestTerrain.MEADOWS[0]
	_put_player(Vector2(m.x, m.y) + Vector2(4, 6))
	camera.distance = 26.0
	camera.snap()
	await _frames(40)
	_save(dir, "19_meadow")
	var gate: Vector2 = ForestTerrain.encamp_gate()
	var out: Vector2 = (gate - ForestTerrain.ENCAMP_C).normalized()
	_put_player(gate + out * 9.0)
	camera.distance = 26.0
	camera.snap()
	await _frames(40)
	_save(dir, "20_encampment_gate")
	_put_player(ForestTerrain.ENCAMP_C + out * 3.0)
	camera.distance_max = 80.0
	camera.distance = 58.0
	camera.snap()
	await _frames(40)
	_save(dir, "21_encampment")
	_put_player(ForestTerrain.ENCAMP_C - out * 6.0 + out.orthogonal() * 4.0)
	camera.distance = 18.0
	camera.snap()
	await _frames(40)
	_save(dir, "22_encampment_close")
	camera.distance = 24.0
	camera.snap()
	_put_player(Vector2(gate.x, gate.y) + out * 30.0)
	await _frames(30)
	_save(dir, "23_minimap_near_encampment")
	world_map.set_open(true)
	await _frames(20)
	_save(dir, "24_world_map")
	world_map.view.view_size = 70.0
	world_map.view.view_center = ForestTerrain.ENCAMP_C
	await _frames(5)
	_save(dir, "25_world_map_zoom")
	world_map.set_open(false)
	camera.distance_max = 42.0
	enemies.process_mode = Node.PROCESS_MODE_INHERIT


func _put_player(at: Vector2) -> void:
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	player.velocity = Vector3.ZERO


func _frames(n: int) -> void:
	for i: int in n:
		await get_tree().process_frame


func _save(dir: String, name: String) -> void:
	get_viewport().get_texture().get_image().save_png(dir.path_join(name + ".png"))
