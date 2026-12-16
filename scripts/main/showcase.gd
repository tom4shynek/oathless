class_name Showcase
extends Node
## Screenshots of a scripted visit to the whole world (`-- --shots=/abs/dir`):
## walking, felling, picking, a fight, every place with its creatures and the
## maps; then quits. `--only=places,maps` takes some parts only (walk, gather,
## fight, places, wild, maps, ui, chests, finds, craft; perf = no pictures, prints frame costs with the
## creatures and without).

const PARTS: PackedStringArray = ["walk", "gather", "fight", "places", "wild", "maps", "ui", "chests", "finds", "craft"]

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
	(main.hint as Control).visible = false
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


## Each kind of chest shut, opening, and emptied.
func _chests() -> void:
	main.announcer.visible = false
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):  # alone with the treasure
		n.remove_from_group(Enemy3D.AWAKE)
		(n as Node3D).visible = false
	for i: int in main.chests.chests.size():
		var chest: TreasureChest3D = main.chests.chests[i]
		await _go(chest.ground() + Vector2(0.9, chest.definition.half_size.y + 0.7), 9.0)
		await _physics(20)
		await _save("chest_%02d_%s" % [i, chest.definition.id])
		if i in [0, 6, 11, 14]:
			scripted.press(InputProvider.INTERACT)
			await _physics(62)
			await _save("chest_%02d_open" % i)
			await _physics(70)
			await _save("chest_%02d_empty" % i)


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


## The HUD, the backpack with and without armour, tooltips and the talents.
func _ui() -> void:
	main.hint.visible = true
	await _frames(20)
	await _save("hud")
	var window: CharacterWindow = main.character_window
	window.set_open(true)
	await _frames(40)
	await _save("backpack")
	for id: String in ["iron_helmet", "iron_chestplate", "iron_leggings", "iron_boots", "iron_shield", "iron_sword", "guardians_heart", "ring_of_vitality", "ancient_ring", "shaman_wand",
			"druid_robe", "druid_hood", "copper_sword", "raw_meat", "wood", "stone", "spirit_bloom", "crystal_shard", "wolf_pelt", "iron_ore", "glowcap", "spider_silk"]:
		var item: ItemDefinition = load("res://data/items/%s.tres" % id)
		player.inventory.add(item, 1 if item.max_stack == 1 else 7)
	player.inventory.sort()
	for set_id: String in ["hunter", "iron"]:
		for i: int in player.inventory.size():
			var stack: ItemStack = player.inventory.get_slot(i)
			if stack != null and stack.item.equipment != null and (stack.item.id.begins_with(set_id) or not stack.item.equipment.slot in ["head", "chest", "legs", "feet", "shield"]):
				player.equipment.equip_from(i)
		if set_id == "iron":
			window._hold(load("res://data/items/iron_sword.tres"))
		await _frames(30)
		await _save("wearing_%s" % set_id)
	for i: int in player.inventory.size():
		var stack: ItemStack = player.inventory.get_slot(i)
		if stack != null and stack.item.id == "hunter_hood":
			window._on_hovered(window.bag_slot(i), true)
	await _frames(20)
	await _save("tooltip")
	var talents: TalentWindow = main.talent_window
	talents.set_open(true)
	await _frames(30)
	await _save("talents_empty")
	player.progression.refund(24)
	for id: String in ["heavy_hand", "heavy_hand", "heavy_hand", "wide_swing", "wide_swing", "ram", "battle_rhythm", "battle_rhythm", "battle_rhythm", "finisher", "finisher", "thick_skin",
			"oathless_fury", "fleet_foot", "fleet_foot", "storm_touched", "practised_hands", "gatherer", "gatherer"]:
		player.talents.learn(id)
	talents._on_hovered(talents.node_of("shield_wall"), true)
	await _frames(50)
	await _save("talents")
	talents.set_open(false)
	await _frames(20)
	player.health.apply_hit(HitInfo.new(9))
	main.loot_feed.add(load("res://data/items/wood.tres"), 5)
	main.loot_feed.add(load("res://data/items/copper_sword.tres"), 1)
	main.loot_feed.add(load("res://data/items/ancient_ring.tres"), 1)
	player.progression.gain(45, "Show")
	await _frames(16)
	await _save("level_up")
	await _physics(200)
	await _go(_open_side(main.enemies.camps[0], 8.0), 16.0)
	var c: Vector2 = WorldPlaces.centre("wolf_territory")
	await _go(_open_side(c, 7.0), 16.0)
	for i: int in 60:
		player.health.heal(100)
		await _physics(6)
		if main.boss_bar.enemy != null and i > 20:
			break
	scripted.press(InputProvider.ATTACK)
	await _physics(24)
	await _save("boss_bar")


## Average cost of a frame at the spawn, the encampment and the wolves' den.
func _perf() -> void:
	var rid: RID = get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	for spot: Array in [["spawn", Vector2(world.spawn_point().x, world.spawn_point().z)], ["encampment", ForestTerrain.ENCAMP_C + Vector2(0, 5)],
			["wolves", WorldPlaces.centre("wolf_territory") + Vector2(0, 8)], ["cottage", _find_spot("stone_cottage")],
			["bandit camp", _find_spot("bandit_camp")]]:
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


## One of each kind of find in the woods (WildSiteLayouts), with whoever lives there.
func _finds() -> void:
	main.announcer.visible = false
	for id: String in WildSiteLayouts.SITES:
		var radius: float = WildSiteLayouts.SITES[id]["radius"]
		player.health.heal(100)
		await _go(_find_spot(id), clampf(radius * 2.4 + 3.0, 10.0, 20.0))
		await _physics(16)
		await _save("find_%s" % id)


# ---------------------------------------------------------------- helpers

## Free ground in front of the first find of a kind.
func _find_spot(id: String) -> Vector2:
	for site: Dictionary in world.scatter.wild_sites:
		if site["id"] == id:
			return _open_side(site["at"], maxf(1.2, float(site["radius"]) * 0.45))
	return player_ground()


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


## The yard by the homestead and the window of every station, with a few things to work with.
func _craft() -> void:
	var home: Vector2 = world.scatter.sites["homestead"]
	await _go(home + StationYard.MIDDLE, 20.0)
	await _save("yard")
	for id: String in ["wood", "stone", "plant_fiber", "animal_bone", "leather", "copper_ore", "coal", "greenleaf", "raw_meat", "water", "iron_ingot", "spirit_essence"]:
		player.inventory.add(load("res://data/items/%s.tres" % id) as ItemDefinition, 12)
	for station: CraftingStation3D in main.stations.stations:
		main.crafting_window.open_at(station.definition)
		await _frames(25)
		await _save("craft_%s" % station.definition.id)
	main.crafting_window.set_open(false)
	await _frames(15)
