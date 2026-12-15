class_name Showcase
extends Node
## Screenshots of a scripted visit to the whole world (`-- --shots=/abs/dir`):
## walking, felling, picking, a fight, every place with its creatures and the
## maps; then quits. `--only=places,maps` takes some parts only (walk, gather,
## fight, places, wild, maps; perf = no pictures, prints frame costs with the
## creatures and without).

const PARTS: PackedStringArray = ["walk", "gather", "fight", "places", "wild", "maps"]

var main: Node3D
var dir: String = ""
var player: Player3D
var world: ForestWorld
var camera: FollowCamera3D
var scripted: ScriptedInputProvider
var _saved: int = 0


func setup(p_main: Node3D, p_dir: String) -> void:
	main = p_main
	dir = p_dir


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	player = main.player
	world = main.world
	camera = main.camera
	scripted = ScriptedInputProvider.new()
	(main.get_node("PlayerInput") as InputRouter).add_child(scripted)
	(main.get_node("HUD/Hint") as Label).visible = false
	var parts: PackedStringArray = PARTS
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			parts = a.substr(7).split(",")
	await _frames(50)
	for part: String in parts:
		await call("_" + part)
	print("%d shots saved to %s; %.1f FPS" % [_saved, dir, Engine.get_frames_per_second()])
	get_tree().quit()


func _walk() -> void:
	await _save("spawn")
	for leg: Array in [[Vector2(0, -1), "walk_north"], [Vector2(-1, 0.3), "walk_west"]]:
		scripted.set_move_vector(leg[0])
		await _frames(120)
		await _save(leg[1])
	scripted.set_move_vector(Vector2.ZERO)


## Fells a tree, mines an ore, picks a plant.
func _gather() -> void:
	for spec: Array in [["tree", "", 2], ["rock", "ore_iron", 3], ["rock", "ore_crystal", 3], ["plant", "", 0], ["plant", "spirit_bloom", 0]]:
		var t: Dictionary = _nearest_target(spec[0], spec[1])
		if t.is_empty():
			continue
		var at: Vector2 = t["pos"]
		var side: Vector2 = _open_side(at, float(t["radius"]) + 0.8)
		await _go(side, 11.0)
		scripted.press(InputProvider.hotbar_action(spec[2]))
		await _physics(20)
		await _save("gather_%s" % t["family"])
		for k: int in 14:
			if not t["alive"]:
				break
			player.face(at - side)
			scripted.press(InputProvider.INTERACT if spec[0] == "plant" else InputProvider.ATTACK)
			await _physics(50)
		await _physics(100 if spec[0] == "tree" else 12)
		await _save("gathered_%s" % t["family"])
		await _physics(60)
		await _collect()
	await _save("collected")


## Fights the goblin camp nearest the spawn.
func _fight() -> void:
	var camps: EnemyCamps3D = main.enemies
	var sp: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	var index: int = 0
	for i: int in camps.camps.size():
		if camps.camps[i].distance_to(sp) < camps.camps[index].distance_to(sp):
			index = i
	var camp: Vector2 = camps.camps[index]
	await _go(_open_side(camp, 8.0), 14.0)
	scripted.press(InputProvider.hotbar_action(1))
	await _physics(20)
	await _save("goblin_camp")
	var frame: int = 0
	while frame < 60 * 16 and camps.alive_in(index) > 0:
		frame += 1
		if player.health.current < 8:
			player.health.heal(20)  # keep the camera on the fight
		if frame == 120:
			scripted.press(InputProvider.hotbar_action(0))
		var foes: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), player_ground(), Vector2.ZERO, 30.0)
		if not foes.is_empty():
			var to: Vector2 = foes[0].ground() - player_ground()
			scripted.set_move_vector(to.normalized() if to.length() > 1.6 and frame > 120 else Vector2.ZERO)
			if frame % 30 == 1:
				scripted.press(InputProvider.ATTACK)
		await get_tree().physics_frame
		if frame in [70, 150, 230, 330]:
			await _save("fight_%d" % frame)
	scripted.set_move_vector(Vector2.ZERO)
	await _physics(50)
	await _save("loot")
	await _collect()


## Every place with whoever lives there: from afar, then up close once they come.
func _places() -> void:
	for id: String in WorldPlaces.PLACES:
		var c: Vector2 = WorldPlaces.centre(id)
		await _go(_open_side(c, float(WorldPlaces.PLACES[id]["radius"]) * 0.8), 24.0)
		await _physics(12)
		await _save(id)
		for i: int in 5:
			player.health.heal(100)
			await _physics(22)
			if i in [1, 3]:
				camera.distance = 15.0
				await _save("%s_fight_%d" % [id, i])
	await _go(ForestTerrain.encamp_gate() + (ForestTerrain.encamp_gate() - ForestTerrain.ENCAMP_C).normalized() * 9.0, 26.0)
	await _physics(20)
	await _save("encampment_gate")
	await _go(ForestTerrain.ENCAMP_C + Vector2(0, 5), 34.0)
	await _physics(30)
	await _save("encampment")


## One band of each wild spawn group.
func _wild() -> void:
	var wild: WildSpawns3D = main.wild
	var seen: Array[String] = []
	for i: int in wild.camps.size():
		var id: String = wild.band_group[i]
		if seen.has(id) or wild.groups.any(func(g: SpawnGroup) -> bool: return g.id == id and g.place != ""):
			continue
		seen.append(id)
		player.health.heal(100)
		await _go(_open_side(wild.camps[i], 7.0), 15.0)
		await _physics(14)
		await _save("wild_%s" % id)


func _maps() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await _go(Vector2(world.spawn_point().x, world.spawn_point().z), 24.0)
	var map: WorldMap = main.world_map
	map.set_open(true)
	await _frames(20)
	await _save("world_map")
	map.view.view_size = 130.0
	map.view.view_center = ForestTerrain.ENCAMP_C
	await _frames(5)
	await _save("world_map_zoom")
	map.set_open(false)


## Average cost of a frame at the spawn, the encampment and the wolves' den.
func _perf() -> void:
	var rid: RID = get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	for spot: Array in [["spawn", Vector2(world.spawn_point().x, world.spawn_point().z)], ["encampment", ForestTerrain.ENCAMP_C + Vector2(0, 5)],
			["wolves", WorldPlaces.centre("wolf_territory") + Vector2(0, 8)]]:
		for creatures: bool in [true, false]:
			for bands: Node3D in [main.enemies, main.wild]:
				bands.visible = creatures
				bands.process_mode = Node.PROCESS_MODE_INHERIT if creatures else Node.PROCESS_MODE_DISABLED
			player.health.heal(100)
			await _go(spot[1], 24.0)
			var sum: Vector3 = Vector3.ZERO
			for i: int in 40:
				player.health.heal(100)
				await get_tree().process_frame
				sum += Vector3(RenderingServer.viewport_get_measured_render_time_gpu(rid), RenderingServer.viewport_get_measured_render_time_cpu(rid),
					(Performance.get_monitor(Performance.TIME_PROCESS) + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0)
			print("%s, creatures %s: GPU %.1f ms, render CPU %.1f ms, scripts and physics %.1f ms" % [spot[0], creatures, sum.x / 40.0, sum.y / 40.0, sum.z / 40.0])


# ---------------------------------------------------------------- helpers

func player_ground() -> Vector2:
	return Vector2(player.global_position.x, player.global_position.z)


func _go(at: Vector2, distance: float) -> void:
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	player.velocity = Vector3.ZERO
	camera.distance = distance
	camera.snap()
	await _physics(30)  # sleepers wake up


## A walkable spot `distance` from `c`, best towards the camera (south).
func _open_side(c: Vector2, distance: float) -> Vector2:
	for a: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.3, -2.3, PI]:
		var p: Vector2 = c + Vector2(0, distance).rotated(a)
		var free: bool = world.is_walkable(p.x, p.y)
		for o: Vector3 in world.scatter.obstacles:
			free = free and Vector2(o.x, o.y).distance_to(p) > o.z + 0.4
		if free:
			return p
	return c + Vector2(0, distance)


func _nearest_target(kind: String, family: String) -> Dictionary:
	var best: Dictionary = {}
	var bd: float = INF
	var me: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	for t: Dictionary in world.harvest.targets:
		var d: float = (t["pos"] as Vector2).distance_to(me)
		if t["alive"] and (t["def"] as HarvestableDefinition).kind == kind and (family == "" or t["family"] == family) and d < bd:
			best = t
			bd = d
	return best


func _collect() -> void:
	for d: Node in get_tree().get_nodes_in_group(ResourceDrop3D.GROUP):
		if is_instance_valid(d) and not d.is_queued_for_deletion():
			player.global_position = (d as Node3D).global_position
			await _physics(22)


func _frames(n: int) -> void:
	for i: int in n:
		await get_tree().process_frame


func _physics(n: int) -> void:
	for i: int in n:
		await get_tree().physics_frame


func _save(shot: String) -> void:
	await RenderingServer.frame_post_draw
	_saved += 1
	get_viewport().get_texture().get_image().save_png(dir.path_join("%02d_%s.png" % [_saved, shot]))
