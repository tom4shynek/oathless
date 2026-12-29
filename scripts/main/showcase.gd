class_name Showcase
extends Node
## Screenshots of a scripted visit to the whole world (`-- --shots=/abs/dir`):
## walking, felling, picking, a fight, every place with its creatures and the
## maps; then quits. `--only=places,maps` takes some parts only (walk, gather,
## fight, places, wild, maps, ui, chests, finds, craft, skills, bow, boss, grove, blight, lands, stag, build; perf = no pictures, prints frame costs with the
## creatures and without).

const PARTS: PackedStringArray = ["walk", "gather", "fight", "places", "wild", "maps", "ui", "chests", "finds", "craft", "skills", "bow", "boss", "grove", "blight", "lands", "stag", "enchant", "enchant_all", "enchanting", "lively", "lively_life", "build", "build_kit", "quests", "quests_live", "map_looks", "map_zoom", "quest_marks", "waystone", "waystone_travel", "ramps", "map_quests", "map_people", "glade_heal", "prologue", "prologue_start", "loose_looks", "hares", "wolf_waves", "sheep_count", "bush_looks", "half_kit", "build_grid", "enemy_levels", "encampment", "chapter1", "chapter2", "home_ores", "mines", "quest_lists", "carried", "story_leads", "mooncaps", "one_trip", "journal", "journal_variants", "ui_variants", "cards", "cosmetics", "cosmetics_worn", "cosmetics_journal", "wonders", "wonders_near", "settings", "journal_photos", "houses", "hero"]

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


## The goblin encampment, twice as wide with a wall that wanders: from above, the gate, inside among its bands, on the map.
func _encampment() -> void:
	var c: Vector2 = ForestTerrain.ENCAMP_C
	var gate: Vector2 = ForestTerrain.encamp_gate()
	var out: Vector2 = (gate - c).normalized()
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	await _go(gate + out * 30.0, 30.0)
	await _physics(30)
	await _view("encamp_above", c + out * 62.0 + out.orthogonal() * 30.0, 55.0, _ground3(c, 0.0))
	await _view("encamp_above_back", c - out * 60.0 - out.orthogonal() * 25.0, 50.0, _ground3(c, 0.0))
	await _view("encamp_gate", gate + out * 16.0 + out.orthogonal() * 4.0, 4.0, _ground3(gate - out * 6.0, 2.0))
	await _view("encamp_inside", c + out * 18.0 - out.orthogonal() * 8.0, 3.5, _ground3(c - out * 10.0, 1.5))
	var count: int = 0
	for e: Enemy3D in main.enemies.enemies():
		if Vector2(e.global_position.x, e.global_position.z).distance_to(c) < ForestTerrain.ENCAMP_R:
			count += 1
	print("goblins in the encampment: %d" % count)
	main.enemies.process_mode = Node.PROCESS_MODE_INHERIT
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	map.set_open(true)
	map.view.view_size = 160.0
	map.view.view_center = c
	await _frames(20)
	await _save("encamp_map")
	map.set_open(false)


## The ore near home: the nearest iron and copper outcrops to the clearing, close and from a little off.
func _home_ores() -> void:
	for id: String in ["ore_iron", "ore_copper"]:
		var best: Vector2 = Vector2.INF
		for t: Dictionary in world.harvest.targets:
			var p: Vector2 = t["pos"]
			if (t["def"] as HarvestableDefinition).id == id and p.distance_to(ForestTerrain.CLEARING_C) < best.distance_to(ForestTerrain.CLEARING_C):
				best = p
		if best == Vector2.INF:
			continue
		print("%s nearest %.0f m from the clearing" % [id, best.distance_to(ForestTerrain.CLEARING_C)])
		var from: Vector2 = best + (ForestTerrain.CLEARING_C - best).normalized() * 3.2
		await _go(from, 20.0)
		await _physics(10)
		await _view(id + "_close", from, 1.6, _ground3(best, 0.4))
		await _view(id + "_off", best + (ForestTerrain.CLEARING_C - best).normalized() * 9.0, 2.4, _ground3(best, 0.5))


## The mooncaps nearest to home, from the game's camera; and the map opened again as near as it was left.
func _mooncaps() -> void:
	var caps: Array[Vector2] = []
	for t: Dictionary in world.harvest.targets:
		if (t["def"] as HarvestableDefinition).id == "mooncap":
			caps.append(t["pos"])
	caps.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_to(ForestTerrain.CLEARING_C) < b.distance_to(ForestTerrain.CLEARING_C))
	for i: int in 3:
		await _go(caps[i * 3] + Vector2(1.2, 1.2), 12.0)
		await _frames(20)
		await _save("mooncap_%d" % i)
	var map: WorldMap = main.world_map
	map.set_open(true)
	map.zoom_by(0.3)
	map.set_open(false)
	await _frames(20)
	map.set_open(true)
	await _frames(30)
	await _save("mooncap_map_again")
	map.set_open(false)


## The three mines round home: each from above, from the game's camera among its guards, and all three on the map.
func _mines() -> void:
	player.health.invulnerable = true
	for id: String in ["copper_mine", "iron_mine", "coal_mine"]:
		var c: Vector2 = WorldPlaces.centre(id)
		main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
		await _go(c + Vector2(0, 17), 22.0)
		await _physics(10)
		await _view(id + "_above", c + Vector2(9, 30), 19.0, _ground3(c + Vector2(0, -3), 0.0))
		await _view(id + "_low", c + Vector2(-4, 13), 3.2, _ground3(c + Vector2(0, -8), 2.0))
		main.enemies.process_mode = Node.PROCESS_MODE_INHERIT
		await _physics(30)
		await _save(id + "_game")
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	map.set_open(true)
	await _frames(20)
	await _save("mines_map")
	map.set_open(false)


## The main story's Chapter I in the world: the furnace, the burnt farm, Grimble by the back way, a war totem,
## the Company's banner in the chief's hut, the Waystone to tune.
func _chapter1() -> void:
	var qw: QuestWorld3D = main.quests
	var log: QuestLog = qw.log
	var sites: Dictionary = world.scatter.sites
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.story.enabled = true
	main.story.built.clear()
	for id: String in ["campfire", "workbench", "builder_bench"]:
		main.story.built[id] = true
	var show: Callable = func(qid: String, steps: Array, shot: String, from: Vector2, up: float, height: float) -> void:
		for id: String in log.quests.keys():
			log.quests.erase(id)
		log.quests[qid] = {"state": "active", "steps": steps, "choice": ""}
		qw._refresh_all()
		var key: String = "%s|%d" % [qid, steps.find(0)]
		var at: Vector2 = qw.things[key]["pos"] if qw.things.has(key) else from
		await _go(at + Vector2(0.0, 12.0), 20.0)
		await _physics(10)
		var dir: Vector2 = (from - at).normalized() if from != at else Vector2(0.0, 1.0)
		await _view(shot, at + dir * up, height, _ground3(at, 0.8))
	await show.call("story_furnace", [0, 0, 0], "ch1_furnace", sites["homestead"] + Vector2(-14.0, 10.0), 7.0, 3.0)
	if main.stations.station("furnace") == null:
		main.stations.stand_in_yard(["furnace"])
	var furnace: CraftingStation3D = main.stations.station("furnace")
	await _view("ch1_furnace", furnace.ground() + Vector2(4.0, 5.0), 2.6, _ground3(furnace.ground(), 0.8))
	for k: int in [0, 1, 3]:
		var steps: Array = [1, 1, 6, 1]
		steps[k] = 0
		for j: int in range(k + 1, 4):
			steps[j] = 0
		await show.call("story_burnt", steps, "ch1_burnt_%d" % k, sites["farm_fields"] + Vector2(-14.0, 8.0), 7.5, 3.2)
	for id: String in log.quests.keys():
		log.quests.erase(id)
	qw._refresh_all()
	await _go(sites["encampment_back_out"] + Vector2(0.0, 10.0), 20.0)
	await _physics(10)
	var g: NpcActor3D = qw.actors["grimble"]
	var gp: Vector2 = Vector2(g.global_position.x, g.global_position.z)
	await _view("ch1_grimble", gp + (sites["encampment_backway"] - gp).normalized() * 9.0 + Vector2(2.0, 0.0), 2.4, _ground3(gp, 0.8))
	await _view("ch1_back_way", sites["encampment_backway"] - (gp - sites["encampment_backway"]).normalized() * 6.0, 2.2, _ground3(gp, 1.0))
	await show.call("story_chief", [0, 0, 0, 0, 0], "ch1_totem", ForestTerrain.ENCAMP_C, 7.0, 2.6)
	await show.call("story_chief", [1, 1, 1, 1, 0], "ch1_banner", ForestTerrain.ENCAMP_C, 6.0, 2.0)
	await show.call("story_waystone", [0], "ch1_waystone", sites["homestead"], 7.0, 2.4)
	for id: String in log.quests.keys():
		log.quests.erase(id)
	qw._refresh_all()
	main.story.enabled = false
	main.enemies.process_mode = Node.PROCESS_MODE_INHERIT


## The main story's Chapter II in the world: a grave of the Company, a page of the chronicle, the oath stones, the White
## Stag called to Green Hollow, the watch fire, the Lantern Man, the old camp and its past, Garrick Vane, the Oath, the beacon.
func _chapter2() -> void:
	var qw: QuestWorld3D = main.quests
	var log: QuestLog = qw.log
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.story.enabled = true
	var show: Callable = func(qid: String, step: int, shot: String, side: Vector2, far: float, height: float) -> Vector2:
		for id: String in log.quests.keys():
			log.quests.erase(id)
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		var steps: Array = []
		for i: int in q.objectives.size():
			steps.append(int(q.objectives[i].get("count", 1)) if i < step else 0)
		log.quests[qid] = {"state": "active", "steps": steps, "choice": ""}
		qw._refresh_all()
		var key: String = "%s|%d" % [qid, step]
		var at: Vector2 = qw.things[key]["pos"]
		await _go(at + side.normalized() * 9.0, 20.0)
		for e: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):  # nobody in the way of the picture
			if (e as Enemy3D).ground().distance_to(at) < 30.0:
				(e as Node3D).visible = false
				(e as Node).process_mode = Node.PROCESS_MODE_DISABLED
		await _physics(10)
		await _view(shot, at + side.normalized() * far, height, _ground3(at, 0.8))
		return at
	await show.call("story_roll_call", 0, "ch2_grave", Vector2(0.4, 1.0), 5.0, 2.2)
	await show.call("story_pages", 0, "ch2_page", Vector2(0.3, 1.0), 3.4, 2.0)
	await show.call("story_pages", 1, "ch2_book", Vector2(0.3, 1.0), 3.4, 2.0)
	for k: int in 3:
		await show.call("story_stones", k, "ch2_stone_%d" % (k + 1), Vector2(0.25, 1.0), 5.0, 1.9)
	await show.call("story_scroll", 1, "ch2_scroll", Vector2(0.2, 1.0), 3.6, 2.1)
	await show.call("story_shame", 0, "ch2_colours", Vector2(0.0, 1.0), 8.0, 2.6)
	await show.call("story_shame", 1, "ch2_beacon", Vector2(0.0, 1.0), 8.0, 2.6)
	# Vane among his men.
	var den: Vector2 = QuestDefinition.spot(world, "cutthroat_camp")
	await _go(den + Vector2(0.0, 12.0), 20.0)
	await _physics(6)
	for e: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):
		if (e as Enemy3D).definition.id == "bandit_captain":
			var v: Enemy3D = e as Enemy3D
			v.set_physics_process(false)
			v.visible = true
			v.rotation.y = 0.35
			var vp: Vector2 = v.ground()
			await _view("ch2_vane", vp + Vector2(1.6, 4.4), 1.9, _ground3(vp, 1.35))
			await _view("ch2_vane_back", vp + Vector2(-2.0, -4.0), 2.2, _ground3(vp, 1.2))
	# The night at the Field of Crows and the past of the camp.
	await show.call("story_lantern", 0, "ch2_watch_fire", Vector2(1.0, 0.6), 6.0, 2.4)
	var fire_at: Vector2 = qw.things["story_lantern|0"]["pos"]
	log.quests["story_camp"] = {"state": "active", "steps": [1, 1, 1, 1], "choice": ""}
	qw._refresh_all()
	var camp: Vector2 = QuestDefinition.spot(world, "company_camp")
	await _go(camp + Vector2(0.0, 13.0), 20.0)
	await _view("ch2_camp_day", camp + Vector2(1.0, 13.0), 4.5, _ground3(camp, 0.6))
	log.quests.erase("story_camp")
	log.quests["story_lantern"] = {"state": "active", "steps": [1, 0], "choice": ""}
	main.clock.skip_to_night()
	qw._refresh_all()
	await _go(fire_at + Vector2(4.0, 6.0), 20.0)
	await _view("ch2_fire_lit", fire_at + Vector2(3.0, 5.0), 2.2, _ground3(fire_at, 0.8))
	qw._refresh_all()
	var man: NpcActor3D = qw.actors["lantern_man"]
	var mp: Vector2 = Vector2(man.global_position.x, man.global_position.z)
	await _go(mp + Vector2(3.0, 6.0), 20.0)
	await _view("ch2_lantern_man", mp + Vector2(1.5, 5.0), 2.0, _ground3(mp, 1.2))
	for k: int in [1, 2, 3]:
		var at: Vector2 = await show.call("story_camp", k, "ch2_camp_%d" % k, Vector2(0.2, 1.0), 9.0, 3.4)
		qw._use({"thing": "story_camp|%d" % k})
		await _physics(int(CompanyVision.FADE * 60.0) + 40)
		await _view("ch2_vision_%d" % k, at + Vector2(0.8, 6.4), 2.3, _ground3(at, 1.4))
	for id: String in log.quests.keys():
		log.quests.erase(id)
	qw._refresh_all()
	main.clock.time = 0.1
	main.story.enabled = false
	main.enemies.process_mode = Node.PROCESS_MODE_INHERIT


## The White Stag: it comes and is told of, its mark on the minimap, up close, running, and what it leaves.
func _stag() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):
		(n as Node3D).visible = false
	var meadow: Vector2 = Vector2(-150, 190)
	for k: int in 4000:  # an open meadow, for the pictures
		var q: Vector2 = Vector2(randf_range(-400, 400), randf_range(-250, 450))
		if world.terrain.opening_mask(q) > 0.85 and world.terrain.opening_mask(q + Vector2(0, 12)) > 0.85 and world.is_walkable(q.x, q.y) and WorldPlaces.at(q, 20.0) == "":
			meadow = q
			break
	var white: SpiritStag3D = main.stag
	await _go(meadow + Vector2(0, 40.0), 30.0)
	white.rest = 0.0
	white.appear_now()
	var stag: Enemy3D = white.stag()
	stag.global_position = Vector3(meadow.x, world.height_at(meadow.x, meadow.y), meadow.y)
	stag.home = stag.global_position
	await _physics(40)
	await _save("stag_told")
	await _go(meadow + Vector2(-1.0, 10.0), 28.0)
	await _physics(10)
	await _save("stag_near")
	await _low("stag_low", meadow + Vector2(-2.0, 7.5), 1.5, meadow + Vector2(0, 0.2), 1.2)
	player.global_position = Vector3(meadow.x - 0.5, world.height_at(meadow.x, meadow.y + 5.0), meadow.y + 5.0)
	camera.distance = 18.0
	camera.snap()
	for i: int in 40:
		await get_tree().physics_frame
	await _save("stag_runs")
	var hit: HitInfo = HitInfo.new()
	hit.damage = 999
	hit.source_position = player_ground()
	stag.receive_hit(hit)
	var by: Vector2 = stag.ground()
	player.global_position = Vector3(by.x, world.height_at(by.x, by.y + 14.0), by.y + 14.0)
	await _physics(220)
	var stone: Node3D = null
	for n: Node in get_tree().get_nodes_in_group(ResourceDrop3D.GROUP):
		if (n as ResourceDrop3D).item.id == "enchanting_stone":
			stone = n as Node3D
	if stone:
		var sg: Vector2 = Vector2(stone.global_position.x, stone.global_position.z)
		await _low("stag_stone_ground", sg + Vector2(0.5, 1.2), 2.4, sg, 0.1)
	await _go(by + Vector2(0, 2.8), 10.0)
	await _physics(30)
	await _save("stag_fallen")
	await _physics(160)
	await _save("stag_stone")


## Enchanting as the player does it: stones dropped on weapons in the backpack, the "+N" on them, the card, the sword in hand.
func _enchanting() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	main.stag.process_mode = Node.PROCESS_MODE_DISABLED
	await _go(Vector2(40, -250), 9.0)
	var inv: Inventory = player.inventory
	for id: String in ["enchanting_stone", "iron_sword", "forestheart_wand", "bear_claw_dagger", "hunting_bow"]:
		var item: ItemDefinition = ItemDefinition.by_id(id)
		inv.add(item, 14 if id == "enchanting_stone" else 1)
	var window: CharacterWindow = main.character_window
	window.set_open(true)
	await _frames(30)
	await _save("enchanting_1_backpack")
	var drops: Dictionary[String, int] = {"iron_sword": 5, "forestheart_wand": 3, "bear_claw_dagger": 1}
	for id: String in drops:
		for k: int in drops[id]:
			window._on_dropped(window.bag_slot(inv.slot_of("enchanting_stone")), window.bag_slot(inv.slot_of(id)))
	await _frames(40)
	await _save("enchanting_2_enchanted")
	window._on_hovered(window.bag_slot(inv.slot_of("iron_sword")), true)
	await _frames(20)
	await _save("enchanting_3_card")
	window._on_hovered(window.bag_slot(inv.slot_of("enchanting_stone")), true)
	await _frames(20)
	await _save("enchanting_4_stone_card")
	window._hold(inv.slot_of("iron_sword"))
	window.tip.hide_card()
	window.set_open(false)
	await _frames(10)
	window._on_dropped.call_deferred(window.bag_slot(inv.slot_of("enchanting_stone")), window.bag_slot(inv.slot_of("iron_sword")))
	await _frames(30)
	await _save("enchanting_5_in_hand")


## PROPOSAL: an enchanted sword (EnchantGlow3D) in the hero's hand, by day and in the dark wood, still and swinging.
func _enchant() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	main.stag.process_mode = Node.PROCESS_MODE_DISABLED
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):
		(n as Node3D).visible = false
	await _go(Vector2(40, -250), 9.0)
	var sign: CanvasLayer = CanvasLayer.new()
	var words: Label = Label.new()
	words.add_theme_font_size_override("font_size", 64)
	words.add_theme_color_override("font_outline_color", Color.BLACK)
	words.add_theme_constant_override("outline_size", 12)
	words.position = Vector2(40, 30)
	sign.add_child(words)
	add_child(sign)
	for level: int in range(0, 10):
		player.hold("res://assets/source_models/weapons/iron_sword.gltf")
		if level > 0:
			EnchantGlow3D.on(player.held_tool(), level, "sword")
		words.text = "+%d" % level if level > 0 else "no enchantment"
		await _physics(40)
		var me: Vector2 = player_ground()
		var f: Vector2 = player.facing()
		var side: Vector2 = Vector2(-f.y, f.x)
		var tip: Vector3 = player.tool_point(0.6)
		var low: Camera3D = Camera3D.new()
		low.fov = 46.0
		add_child(low)
		low.look_at_from_position(tip + Vector3(f.x, 0.0, f.y) * 0.75 + Vector3(side.x, 0.35, side.y) * 0.4, tip)
		low.make_current()
		main.get_node("HUD").visible = false
		await _frames(20)
		await _save("enchant_%d" % level)
		main.get_node("HUD").visible = true
		camera.make_current()
		low.queue_free()
	sign.queue_free()


## Every weapon at no enchantment, +3, +6 and +9, up close in the dark wood (shots named <kind>_<id>_<level>).
func _enchant_all() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	main.stag.process_mode = Node.PROCESS_MODE_DISABLED
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):
		(n as Node3D).visible = false
	await _go(Vector2(40, -250), 9.0)
	var sign: CanvasLayer = CanvasLayer.new()
	var words: Label = Label.new()
	words.add_theme_font_size_override("font_size", 52)
	words.add_theme_color_override("font_outline_color", Color.BLACK)
	words.add_theme_constant_override("outline_size", 12)
	words.position = Vector2(40, 30)
	sign.add_child(words)
	add_child(sign)
	var ids: Array[String] = []
	for file: String in DirAccess.get_files_at("res://data/weapons"):
		if file.ends_with(".tres"):
			ids.append(file.get_basename())
	ids.sort()
	for id: String in ids:
		var w: WeaponDefinition = load("res://data/weapons/%s.tres" % id)
		if w.kind == "tool" or not ResourceLoader.exists(w.model_3d):
			continue
		var name: String = id.capitalize()
		var item_path: String = "res://data/items/%s.tres" % id
		if ResourceLoader.exists(item_path):
			name = (load(item_path) as ItemDefinition).display_name
		for level: int in [0, 3, 6, 9]:
			player.hold(w.model_3d, w.is_bow())
			if level > 0:
				EnchantGlow3D.on(player.held_tool(), level, w.kind)
			words.text = "%s  %s" % [name, "+%d" % level if level > 0 else ""]
			await _physics(12)
			var held: Node3D = player.held_tool()
			var box: AABB = AABB()
			var first: bool = true
			for m: MeshInstance3D in held.find_children("*", "MeshInstance3D", true, false):
				if m.name == "Veil":
					continue
				var b: AABB = m.global_transform * m.mesh.get_aabb()
				box = b if first else box.merge(b)
				first = false
			var mid: Vector3 = box.get_center()
			var f: Vector2 = player.facing()
			var side: Vector2 = Vector2(-f.y, f.x)
			var away: float = box.size.length() * (1.25 if w.is_bow() else 0.85) + 0.35
			var low: Camera3D = Camera3D.new()
			low.fov = 46.0
			add_child(low)
			low.look_at_from_position(mid + (Vector3(f.x, 0.0, f.y) * 0.85 + Vector3(side.x, 0.45, side.y) * 0.5).normalized() * away, mid)
			low.make_current()
			main.get_node("HUD").visible = false
			await _frames(14)
			await _save("%s_%s_%d" % [w.kind, id, level])
			main.get_node("HUD").visible = true
			camera.make_current()
			low.queue_free()
	sign.queue_free()


## The new lands: every great place from high above (its outskirts, its folk), then camps grown bigger.
func _lands() -> void:
	for id: String in WorldPlaces.PLACES:
		if not PlaceOutskirts.OUTSKIRTS.has(WorldPlaces.original(id)):
			continue
		var c: Vector2 = WorldPlaces.centre(id)
		player.health.heal(1000)
		camera.distance_max = 80.0
		await _go(_open_side(c, 4.0), 52.0)
		await _physics(10)
		await _save("land_%s" % id)
	var shown: int = 0
	for site: Dictionary in world.scatter.wild_sites:
		if not site.get("grown", false) or shown >= 8:
			continue
		shown += 1
		player.health.heal(1000)
		await _go(_open_side(site["at"], float(site["radius"]) + 2.0), 34.0)
		await _physics(10)
		await _save("camp_%s_%d" % [site["id"], shown])
	camera.distance_max = 42.0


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
	main.explored.reveal_all()
	map.set_open(true)
	await _frames(20)
	await _save("world_map")
	map.view.view_size = 130.0
	map.view.view_center = ForestTerrain.ENCAMP_C
	await _frames(5)
	await _save("world_map_zoom")
	map.set_open(false)


## The Waystone by the homestead (--waystone=NN for another proposal): beside it, from the game's camera, at night.
func _waystone() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	player.health.invulnerable = true
	var at: Vector2 = world.scatter.sites["waystone"]
	var stone: Vector3 = _ground3(at, 1.3)
	var tag: String = "waystone"
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--waystone="):
			tag += "_" + arg.substr(11)
	var home: Vector2 = world.scatter.sites["homestead"]
	print("WAYSTONE home ", home, " f ", (ForestTerrain.CLEARING_C - home).normalized(), " stone ", at - home)
	await _go(_open_side(at + Vector2(0, -30.0), 2.0), 16.0)
	await _view(tag + "_above", home + Vector2(-2.0, 24.0), 30.0, _ground3(home + Vector2(-2.0, 3.0), 0.0))
	for night: bool in [false, true]:
		if night:
			main.clock.time = main.clock.DEEP - 0.01
			await _physics(200)
		var when: String = "night" if night else "day"
		await _go(_open_side(at + Vector2(0, -30.0), 2.0), 16.0)  # away, so the stone is not cut round the hero
		await _view("%s_%s_1_side" % [tag, when], _clear_eye(at + Vector2(-5.5, 5.0), 0.6), 1.9, stone)
		await _go(_open_side(at, 4.0), 16.0)
		await _physics(40)
		await _save("%s_%s_2_game" % [tag, when])
	await _go(_open_side(at + Vector2(0, -30.0), 2.0), 16.0)
	await _view(tag + "_night_3_yard", _clear_eye(at + Vector2(9.0, 13.0), 0.6), 4.5, _ground3(at + Vector2(-6.0, -4.0), 1.0))


## The full map with quests taken: their gold zones (near and whole), the tooltip on a place, a lair and a quest giver,
## and the legend.
## A proposal: a glade of the Corrupted Forest before and after its seal is lit, in the steps of BlightHealing.
func _glade_heal() -> void:
	_dress()
	main.announcer.visible = false
	var c: Vector2 = WorldPlaces.centre("hollow_giant")
	for e: Enemy3D in main.wild.enemies():
		if e.ground().distance_to(c) < 70.0:
			e.queue_free()
	var heal: BlightHealing = BlightHealing.new(world, c, 50.0)
	for step: String in ["0_before", "1_calm", "2_silver", "3_spring", "4_living"]:
		match step:
			"1_calm": heal.calm()
			"2_silver": heal.silver()
			"3_spring": heal.spring()
			"4_living": heal.living()
		player.health.heal(100)
		await _go(c + Vector2(-6.0, 14.0), 34.0)
		await _physics(90)
		await _save("heal_%s_a_game" % step)
		await _low("heal_%s_b_low" % step, c + Vector2(-14.0, 30.0), 3.0, c, 4.0)
		await _low("heal_%s_c_high" % step, c + Vector2(0.0, 95.0), 70.0, c + Vector2(0.0, -10.0), 0.0)
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	map.set_open(true)
	map.view.view_size = 420.0
	map.view.view_center = map._clamp_center(c)
	await _frames(20)
	await _save("heal_5_map")
	map.set_open(false)


## A quest asking for several things shows them all at once in the tracker; ore points to its mine on the map.
func _quest_lists() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	await _go(home, 24.0)
	main.explored.reveal_all()
	var log: QuestLog = main.quests.log
	log.tracked.clear()
	for id: String in ["tor_ore", "maud_seed"]:
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q == null:
			continue
		var steps: Array = []
		steps.resize(q.objectives.size())
		steps.fill(0)
		log.quests[id] = {"state": "active", "steps": steps, "choice": ""}
		log.tracked.append(id)
	player.inventory.add(ItemDefinition.by_id("iron_ore"), 2)
	log.refresh()
	log.tracking_changed.emit()
	await _physics(10)
	await _save("lists_tracker")
	var map: WorldMap = main.world_map
	map.set_open(true)
	map.view.view_size = 620.0
	map.view.view_center = map._clamp_center(home + Vector2(-60, 0))
	await _frames(20)
	await _save("lists_map")
	map.set_open(false)


## The story leads on: Tor's ingots handed in, the way to Edric in the tracker, the journal and on a map that has never seen him.
func _story_leads() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	await _go(home, 16.0)
	main.story.enabled = true
	var log: QuestLog = main.quests.log
	for q: QuestDefinition in QuestDefinition.load_all().values():
		if q.main and q.area == "Prologue" or q.id in ["story_iron", "story_ore"]:
			log.quests[q.id] = {"state": "done", "steps": [], "choice": ""}
	var ingots: QuestDefinition = QuestDefinition.by_id("story_furnace")
	log.tracked.clear()
	log.quests[ingots.id] = {"state": "ready", "steps": [1, 5, 7], "choice": ""}
	log.tracked.append(ingots.id)
	log.tracking_changed.emit()
	main.quests._refresh_all()
	await _frames(20)
	await _save("leads_return_to_tor")
	main.quests._hand_in(ingots, "")
	main.quests._refresh_all()
	await get_tree().create_timer(5.0).timeout
	await _save("leads_tracker")
	main.journal.set_open(true)
	await _frames(20)
	await _save("leads_journal")
	main.journal.set_open(false)
	log.quests["story_hides"] = {"state": "ready", "steps": [1, 3], "choice": ""}
	log.tracked.append("story_hides")
	log.tracking_changed.emit()
	main.quests._refresh_all()
	var tor: NpcActor3D = main.quests.actors["tor"]
	await _go(Vector2(tor.global_position.x, tor.global_position.z) + Vector2(1.6, 1.2), 12.0)
	await _frames(20)
	await _save("hides_back_to_tor")
	main.quests.begin_talk(tor)
	main.quests._on_answered("story_hides")
	main.quests.talk.finish_line(true)
	await _frames(10)
	await _save("hides_hand_in")
	main.quests._on_answered("bye")
	main.quests.talk.finish_line(true)
	await _frames(10)
	await _save("hides_next_offer")
	main.quests.talk.close()
	for id: String in ["story_hides"]:
		log.quests.erase(id)
	var map: WorldMap = main.world_map
	map.show_at(main.quests.where(QuestDefinition.by_id("story_hides")))
	await _frames(20)
	await _save("leads_map")
	map.set_open(false)
	map.set_open(true)
	await _frames(20)
	await _save("leads_map_whole")
	map.set_open(false)


## One trip to the encampment: Grimble's offers (the story's and his own), the steps in the tracker, the marks on the map.
func _one_trip() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var qw: QuestWorld3D = main.quests
	var log: QuestLog = qw.log
	main.story.enabled = true
	log.quests.clear()
	log.tracked.clear()
	var before: QuestDefinition = QuestDefinition.by_id("story_back_way")
	while before != null:
		log.quests[before.id] = {"state": "done", "steps": [], "choice": ""}
		before = QuestDefinition.by_id(before.after)
	log.quests["grimble_shiny"] = {"state": "done", "steps": [], "choice": ""}
	var g: NpcActor3D = qw.actors["grimble"]
	await _go(Vector2(g.global_position.x, g.global_position.z) + Vector2(1.6, 1.6), 20.0)
	await _physics(40)
	qw.begin_talk(g)
	await _frames(40)
	await _save("trip_1_offers")
	qw._on_answered("story_chief")
	await _frames(40)
	await _save("trip_2_story")
	qw._on_answered("accept")
	log.take(QuestDefinition.by_id("grimble_revenge"))
	log.take(QuestDefinition.by_id("hobb_lucky_coin"))
	log.quests["hobb_wagon"] = {"state": "done", "steps": [], "choice": ""}
	log.take(QuestDefinition.by_id("hobb_lucky_coin"))
	log.touched("war_totem_2")
	await _physics(40)
	await _save("trip_3_tracker")
	var map: WorldMap = main.world_map
	map.show_at(ForestTerrain.ENCAMP_C)
	await _frames(20)
	await _save("trip_4_map")
	map.set_open(false)
	log.quests.clear()
	log.tracked.clear()
	main.story.enabled = false
	main.enemies.process_mode = Node.PROCESS_MODE_INHERIT
	main.wild.process_mode = Node.PROCESS_MODE_INHERIT


## The marks of people and of places, the story's blue and the side quests' gold, on the minimap and the map.
func _map_people() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	await _go(home, 24.0)
	main.explored.reveal_all()
	var log: QuestLog = main.quests.log
	log.tracked.clear()
	for id: String in ["story_colours", "bram_letter", "hobb_delivery", "aldous_banners", "story_furnace"]:  # story: a talk; side: two talks, a place; story: to hand in
		var steps: Array = []
		steps.resize(QuestDefinition.by_id(id).objectives.size())
		steps.fill(0)
		log.quests[id] = {"state": "ready" if id == "story_furnace" else "active", "steps": steps, "choice": ""}
		log.tracked.append(id)
	log.tracking_changed.emit()
	main.quests._refresh_all()
	await _physics(10)
	await _save("people_minimap")
	var maud: NpcActor3D = main.quests.actors["maud"]
	await _go(Vector2(maud.global_position.x, maud.global_position.z) + Vector2(9, 7), 16.0)
	await _save("people_minimap_maud")
	var map: WorldMap = main.world_map
	map.set_open(true)
	await _frames(20)
	await _save("people_map_whole")
	map.view.view_size = 520.0
	map.view.view_center = map._clamp_center(home + Vector2(30, -20))
	await _frames(6)
	await _save("people_map_near")
	map.set_open(false)


func _map_quests() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	await _go(home, 24.0)
	main.explored.reveal_all()
	var map: WorldMap = main.world_map
	var log: QuestLog = main.quests.log
	for id: String in ["bram_smoke", "grimble_revenge", "aldous_banners"]:
		var q: QuestDefinition = QuestDefinition.by_id(id)
		var steps: Array = []
		steps.resize(q.objectives.size())
		steps.fill(0)
		log.quests[id] = {"state": "active", "steps": steps, "choice": ""}
		if not log.tracked.has(id):
			log.tracked.append(id)
	log.tracking_changed.emit()
	await _physics(10)
	await _save("quests_0_tracker")
	map.set_open(true)
	await _frames(20)
	await _save("quests_1_whole")
	map.view.view_size = 520.0
	map.view.view_center = map._clamp_center(home + Vector2(30, -20))
	await _frames(6)
	await _save("quests_2_near")
	map.set_open(false)
	await _frames(10)
	map.set_open(true)
	await _frames(20)
	map.view.view_size = 360.0
	map.view.view_center = map._clamp_center(home + Vector2(20, -10))
	var mid: Vector2 = home + Vector2(20, -10)
	var lair: Vector2 = Vector2.ZERO
	var best: float = INF
	for site: Dictionary in world.scatter.wild_sites:
		if site.get("grown", false) and MapView.keeper(site) not in ["", "goblin"] and site["name"] != "":
			var d: float = (site["at"] as Vector2).distance_to(mid)
			if d < best:
				best = d
				lair = site["at"]
	var giver: Vector2 = home
	best = INF
	for id: String in main.quests.actors:
		var a: NpcActor3D = main.quests.actors[id]
		var ap: Vector2 = Vector2(a.global_position.x, a.global_position.z)
		if a.visible and a.marker.kind in ["offer", "ready"] and ap.distance_to(mid) < best:
			best = ap.distance_to(mid)
			giver = ap
	for spec: Array in [["ruins", world.scatter.sites["ruins"]], ["lair", lair], ["giver", giver]]:
		map.view.tip_at = map.view.world_to_local(spec[1])
		await _frames(4)
		await _save("quests_tip_" + spec[0])
	map.view.tip_at = Vector2(-1, -1)
	map.set_open(false)


## The Prologue of the main story (Story): a new journey with the story on, Bram before his door with a blue "!",
## the empty yard, the Crafting page, the campfire and the workbench put up, the
## tracker, journal and map in blue, and the wolves coming by night.
func _prologue() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	var story: Story = main.story
	var qw: QuestWorld3D = main.quests
	var log: QuestLog = qw.log
	story.begin()
	for rec: Dictionary in main.base.pieces.duplicate():
		main.base.remove(rec)
	log.tracked.clear()
	main.explored.reveal_all()
	var home: Vector2 = world.scatter.sites["homestead"]
	var bram: NpcActor3D = qw.actors["bram"]
	var bp: Vector2 = Vector2(bram.global_position.x, bram.global_position.z)
	var front: Vector2 = (ForestTerrain.CLEARING_C - home).normalized()
	await _go(Vector2(world.spawn_point().x, world.spawn_point().z), 15.0)
	qw._refresh_all()
	await _frames(10)
	await _save("pro_1_start")
	await _go(bp + Vector2(0, 5.5), 12.0)
	await _frames(10)
	await _save("pro_1b_bram_game")
	await _view("pro_2_bram_door", _clear_eye(bp + front * 6.5 + front.orthogonal() * 2.0, 0.6), 2.2, _ground3(home, 1.6))
	var take: Callable = func(id: String) -> void:
		log.take(QuestDefinition.by_id(id))
	var finish: Callable = func(id: String) -> void:
		log.quests[id] = {"state": "done", "steps": [], "choice": ""}
		log.tracked.erase(id)
	finish.call("story_wake_up")
	finish.call("bram_firewood")
	take.call("story_fire")
	qw._refresh_all()
	await _physics(4)
	var fire: Vector2 = ForestTerrain.CLEARING_C + Vector2(1.5, 1.0)
	await _go(fire + Vector2(0, 5.0), 12.0)
	for item: String in ["stone", "branch", "dry_grass", "plant_fiber"]:
		player.inventory.add(ItemDefinition.by_id(item), 12)
	main.crafting_window.toggle()
	await _frames(20)
	await _save("pro_3_crafting_page")
	main.crafting_window.make()
	main.crafting_window.toggle()
	await _put_up("campfire", fire, 0.0, "pro_4_campfire_placing")
	await _frames(20)
	await _save("pro_5_campfire_built")
	log.hand_in(QuestDefinition.by_id("story_fire"))
	finish.call("story_fire")
	take.call("story_bench")
	qw._refresh_all()
	var yard: Vector2 = home + StationYard.MIDDLE
	await _go(yard, 22.0)
	await _frames(20)
	await _save("pro_6_yard")
	main.crafting.craft(main.crafting.recipe("workbench"))
	await _put_up("workbench", yard + Vector2(0, -3), 20.0)
	await _frames(10)
	await _save("pro_7_yard_bench_built")
	take.call("story_supper")
	finish.call("story_supper")
	main.journal.chosen = QuestDefinition.by_id("story_bench")
	main.journal.set_open(true)
	await _frames(15)
	await _save("pro_8_journal")
	main.journal.set_open(false)
	var map: WorldMap = main.world_map
	map.set_open(true)
	await _frames(15)
	map.view.view_size = 300.0
	map.view.view_center = map._clamp_center(home + Vector2(-10, 0))
	await _frames(8)
	await _save("pro_9_map")
	map.set_open(false)
	finish.call("story_bench")
	finish.call("story_sword")
	take.call("story_wolves")
	main.clock.time = WorldClock.DEEP + 0.01
	await _physics(4)
	log.refresh()
	qw._refresh_all()
	await _go(home + front * 8.0, 18.0)
	for i: int in 120:
		await _physics(30)
		if get_tree().get_nodes_in_group(Enemy3D.GROUP).any(func(e: Node) -> bool:
			return e is Enemy3D and (e as Enemy3D).definition.id == "wolf" and (e as Node3D).global_position.distance_to(player.global_position) < 14.0):
			break
	for i: int in 8:  # they close in
		await _physics(30)
	await _save("pro_10_wolves")
	await _view("pro_11_wolves_low", _clear_eye(home + front * 7.0 + front.orthogonal() * 3.0, 0.5), 2.0, _ground3(home + front * 2.0, 1.0))


## The two ramps up the plateau (ForestTerrain.RAMPS) from their foot and from above, and the well by the cottage.
func _ramps() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await _go(_open_side(world.scatter.sites["homestead"] + Vector2(0, -40.0), 2.0), 16.0)
	var c: Vector2 = ForestTerrain.PLATEAU_C
	var i: int = 0
	for a: float in ForestTerrain.RAMPS:
		i += 1
		var dir: Vector2 = Vector2.from_angle(a)
		var foot: Vector2 = c + dir * (ForestTerrain.PLATEAU_R + 22.0)
		await _view("ramp_%d_foot" % i, _clear_eye(foot + dir.orthogonal() * 4.0, 0.6), 2.2, _ground3(c + dir * (ForestTerrain.PLATEAU_R - 8.0), 1.0))
		await _view("ramp_%d_above" % i, foot + dir * 14.0 + dir.orthogonal() * 10.0, 22.0, _ground3(c + dir * ForestTerrain.PLATEAU_R, 0.0))
		var top: Vector2 = c + dir * (ForestTerrain.PLATEAU_R - 10.0)
		await _go(top, 18.0)
		await _physics(30)
		await _save("ramp_%d_walked_up" % i)
	var well: Vector2 = world.scatter.wells[0]
	await _view("well", _clear_eye(well + Vector2(3.5, 4.0), 0.6), 2.0, _ground3(well, 1.6))


## Home by the Waystone: its sign on the full map (and lit under the mouse), then the journey from far away step by step.
func _waystone_travel() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	player.health.invulnerable = true
	var stone: Vector2 = world.scatter.sites["waystone"]
	var far: Vector2 = stone + Vector2(-140.0, -170.0)
	var best: int = 999
	for i: int in 400:  # the most open walkable spot round there
		var q: Vector2 = stone + Vector2(-140.0, -170.0) + Vector2(fmod(i * 37.0, 80.0) - 40.0, fmod(i * 53.0, 80.0) - 40.0)
		if not world.is_walkable(q.x, q.y):
			continue
		var n: int = 0
		for o: Vector3 in world.scatter.obstacles:
			if absf(o.x - q.x) < 9.0 and absf(o.y - q.y) < 9.0:
				n += 1
		if n < best:
			best = n
			far = q
	await _go(far, 16.0)
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	map.set_open(true)
	await _frames(20)
	await _save("travel_1_map")
	map.view.view_size = 300.0
	map.view.view_center = map._clamp_center(stone + Vector2(-50.0, -70.0))
	map.view.way_hover = true
	await _frames(6)
	await _save("travel_2_map_hover")
	map.view.way_hover = false
	map.set_open(false)
	await _frames(10)
	var travel: WaystoneTravel = main.waystone
	var t0: int = Time.get_ticks_msec()
	travel.travel()
	for at: Array in [[0.5, "3_gather"], [1.3, "4_gather_late"]]:
		while Time.get_ticks_msec() - t0 < int(at[0] * 1000.0):
			await get_tree().process_frame
		await _save("travel_" + at[1])
	while travel.phase != "veil" or travel.veil() < 0.55:
		await get_tree().process_frame
	await _save("travel_5_veil")
	while player.global_position.distance_to(Vector3(stone.x, player.global_position.y, stone.y)) > 6.0:
		await get_tree().process_frame
	await _frames(4)
	await _save("travel_6_arrive")
	await get_tree().create_timer(0.35).timeout
	await _save("travel_7_arrive_late")
	while travel.busy:
		await get_tree().process_frame
	await _frames(30)
	await _save("travel_8_home")


## The quest sign over the first quest giver: near and further off by day and at night, low beside him, then its other kinds.
func _quest_marks() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	player.health.invulnerable = true
	var qw: QuestWorld3D = main.quests
	var giver: NpcActor3D = qw.actors["aldous"]
	var at: Vector2 = Vector2(giver.global_position.x, giver.global_position.z)
	var head: Vector3 = giver.global_position + Vector3(0, 2.3, 0)
	for night: bool in [false, true]:
		if night:
			main.clock.time = main.clock.DEEP - 0.01
			await _physics(200)
		var tag: String = "mark_" + ("night" if night else "day")
		for far: bool in [false, true]:
			await _go(_open_side(at, 9.0 if far else 3.0), 26.0 if far else 15.0)
			player.look_at(Vector3(at.x, player.global_position.y, at.y))
			await _physics(60)
			await _save(tag + ("_2_far" if far else "_1_near"))
		await _view(tag + "_3_low", _open_side(at, 8.0), 1.9, head)
	# the other signs: "?" to hand in, grey "?" waiting, a quest thing
	qw.process_mode = Node.PROCESS_MODE_DISABLED  # so it does not put back its own sign
	var head2: Vector3 = giver.global_position + Vector3(0, 2.6, 0)
	for v: int in 5:
		QuestMarker3D.q_style = v
		giver.marker.kind = "ready"
		await _go(_open_side(at, 3.0), 15.0)
		await _physics(30)
		await _save("mark_q%d_game" % v)
		await _view("mark_q%d_low" % v, _open_side(at, 6.0), 2.4, head2)
	QuestMarker3D.q_style = 0
	for k: String in ["ready", "waiting"]:
		giver.marker.kind = k
		await _go(_open_side(at, 3.0), 15.0)
		await _physics(30)
		await _save("mark_kind_" + k)
	qw.process_mode = Node.PROCESS_MODE_INHERIT


## One MapLook (--look=, painted_tidy if not given) at five steps of zoom round the homestead: what shows when.
func _map_zoom() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await _go(Vector2(world.spawn_point().x, world.spawn_point().z), 24.0)
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	var id: String = "painted_tidy"
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--look="):
			id = arg.substr(7)
	map.use_look(id)
	MapLook.apply(main.minimap.view, id)
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	map.set_open(true)
	await _frames(20)
	var i: int = 0
	for step: Array in [[ForestTerrain.SIZE, Vector2.ZERO], [760.0, Vector2(20, -60)], [520.0, Vector2(30, -50)], [280.0, Vector2(30, -30)], [150.0, Vector2(30, -20)]]:
		i += 1
		map.view.view_size = step[0]
		map.view.view_center = map._clamp_center(Vector2.ZERO if i == 1 else home + step[1])
		await _frames(6)
		await _save("zoom_%d_%dm" % [i, int(step[0])])
	map.set_open(false)
	map.use_look(MapLook.DEFAULT)
	MapLook.apply(main.minimap.view, MapLook.DEFAULT)


## Every MapLook on the full map (whole, half, close) and on the minimap, for choosing one.
func _map_looks() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await _go(Vector2(world.spawn_point().x, world.spawn_point().z), 24.0)
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	var only: String = ""
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--looks="):
			only = arg.substr(8)
	var n: int = 0
	for id: String in MapLook.LOOKS:
		n += 1
		if only != "" and not id in only.split(","):
			continue
		var tag: String = "%s_%s" % [char(64 + n), id]
		map.use_look(id)
		MapLook.apply(main.minimap.view, id)
		await _frames(4)
		await _save("look_%s_4_minimap" % tag)
		map.set_open(true)
		await _frames(20)
		await _save("look_%s_1_whole" % tag)
		map.view.view_size = 460.0
		map.view.view_center = home + Vector2(40, -60)
		await _frames(6)
		await _save("look_%s_2_half" % tag)
		map.view.view_size = 170.0
		map.view.view_center = home + Vector2(30, -20)
		await _frames(6)
		await _save("look_%s_3_close" % tag)
		map.set_open(false)
		await _frames(10)
	map.use_look(MapLook.DEFAULT)
	MapLook.apply(main.minimap.view, MapLook.DEFAULT)


## The HUD, the backpack with and without armour, tooltips and the talents.
func _ui() -> void:
	main.hint.visible = true
	await _frames(20)
	await _save("hud")
	var window: CharacterWindow = main.character_window
	window.set_open(true)
	await _frames(40)
	await _save("backpack")
	for id: String in ["forest_guardian_helm", "forest_guardian_chestplate", "forest_guardian_pants", "forest_guardian_boots", "forest_guardian_gloves", "guardian_shield", "guardian_blade", "shadow_scout_hood", "guardians_heart", "ring_of_vitality", "ancient_ring", "shaman_wand",
			"ancient_druid_robe", "ancient_druid_hood", "copper_sword", "raw_meat", "wood", "stone", "spirit_bloom", "crystal_shard", "wolf_pelt", "iron_ore", "glowcap", "spider_silk"]:
		var item: ItemDefinition = load("res://data/items/%s.tres" % id)
		player.inventory.add(item, 1 if item.max_stack == 1 else 7)
	player.inventory.sort()
	for set_id: String in ["scout_armor", "forest_guardian"]:
		for i: int in player.inventory.size():
			var stack: ItemStack = player.inventory.get_slot(i)
			if stack != null and stack.item.equipment != null and (stack.item.id.begins_with(set_id) or not stack.item.equipment.slot in ["head", "chest", "legs", "feet", "hands", "shield"]):
				player.equipment.equip_from(i)
		if set_id == "forest_guardian":
			window._hold(player.inventory.slot_of("guardian_blade"))
		await _frames(30)
		await _save("wearing_%s" % set_id)
	for i: int in player.inventory.size():
		var stack: ItemStack = player.inventory.get_slot(i)
		if stack != null and stack.item.id == "shadow_scout_hood":
			window._on_hovered(window.bag_slot(i), true)
	await _frames(20)
	await _save("tooltip")
	window.tip.hide_card()
	var meat_at: int = -1
	for i: int in player.inventory.size():
		var stack: ItemStack = player.inventory.get_slot(i)
		if stack != null and stack.item.id == "raw_meat":
			meat_at = i
	if meat_at >= 0:
		window.open_menu(meat_at, window.bag_slot(meat_at).get_global_rect().get_center())
		await _frames(20)
		await _save("item_menu")
		window._on_menu("discard")
		await _frames(20)
		await _save("item_menu_discard")
		window.menu.close()
	var talents: TalentWindow = main.talent_window
	talents.set_open(true)
	await _frames(30)
	await _save("talents_empty")
	player.progression.refund(70)
	for goal: String in ["unseen", "shadowstep", "cold_blood", "dirty_fighting", "riposte", "keen_eye", "hardy"]:
		for id: String in player.talents.way_to(goal):
			while player.talents.learn(id):
				pass
	await _frames(30)
	await _save("talents")
	var death: TalentDefinition = player.talents.get_talent("death_by_inches")
	talents.board.look_at(death.at * 0.8, 0.8, true)
	talents.board._set_hover(death)
	await _frames(20)
	await _save("talents_close")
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
			["bandit camp", _find_spot("bandit_camp")], ["guardian", WorldPlaces.centre("guardian_hollow") + Vector2(0, 6)], ["corrupted forest", WorldPlaces.BLIGHT_PATHS[2][4]], ["thornheart", WorldPlaces.centre("thornheart") + Vector2(0, 6)]]:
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


## Puts a thing from the backpack up at `at`, turned `degrees` from facing the camera; `shot` = a picture before the click.
func _put_up(id: String, at: Vector2, degrees: float, shot: String = "") -> void:
	var mode: BuildMode = main.build_mode
	mode.start(ItemDefinition.by_id(id))
	mode.fine = degrees
	mode.aim = Vector3(at.x, 0, at.y)
	await _frames(10)
	if shot != "":
		await _save(shot)
	if not mode.place():
		print("NOT PLACED ", id, " ", mode.fit)
		mode.set_active(false)
	mode.aim = null
	await _frames(25)


## Stations carried: the Crafting page, the recipe at the Workbench, Build in the backpack's menu, turning, taking down, the chest.
func _carried() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	for rec: Dictionary in main.base.pieces.duplicate():
		main.base.remove(rec)
	main.story.enabled = true
	main.story.known = {"furnace": true, "tanning_rack": true} as Dictionary[String, bool]
	var inv: Inventory = player.inventory
	for i: int in range(inv.size() - 1, 13, -1):
		inv.put(i, null)
	for item: Array in [["stone", 60], ["branch", 20], ["dry_grass", 10], ["plant_fiber", 20], ["coal", 20], ["wood", 40], ["iron_ore", 12], ["copper_ore", 18], ["leather", 5]]:
		inv.add(ItemDefinition.by_id(item[0]), item[1])
	var home: Vector2 = world.scatter.sites["homestead"]
	var yard: Vector2 = home + StationYard.MIDDLE
	await _go(yard + Vector2(0, 3), 14.0)
	await _frames(20)
	await _save("car_1_empty_yard")
	main.crafting_window.toggle()
	await _frames(20)
	await _save("car_2_crafting_page")
	main.crafting_window.toggle()
	main.crafting_window.open_at(StationDefinition.load_all()["workbench"])
	main.crafting_window.choose(main.crafting.recipe("furnace"))
	await _frames(20)
	await _save("car_3_workbench")
	main.crafting_window.set_open(false)
	for id: String in ["campfire", "workbench", "furnace", "tanning_rack", "storage_chest"]:
		main.crafting.craft(main.crafting.recipe(id))
	player.tools.bind(8, ItemDefinition.by_id("furnace"))
	main.character_window.set_open(true)
	await _frames(20)
	var slot: int = inv.slot_of("furnace")
	var over: ItemSlot = main.character_window.bag_slot(slot)
	main.character_window.open_menu(slot, over.get_global_rect().get_center())
	await _frames(5)
	await _save("car_4_menu_build")
	main.character_window._on_menu("build")
	await _frames(15)
	await _put_up("furnace", yard + Vector2(-3.2, -2.0), 25.0, "car_5_placing_25")
	await _put_up("workbench", yard + Vector2(0.4, -3.2), -8.0)
	await _put_up("campfire", yard + Vector2(-1.0, 2.0), 0.0)
	await _put_up("tanning_rack", yard + Vector2(3.6, -2.0), 340.0)
	await _put_up("storage_chest", yard + Vector2(3.8, 1.4), 300.0)
	await _frames(40)
	await _save("car_6_yard")
	var chest: Dictionary = main.base.nearest_store(yard + Vector2(3.8, 2.4), 3.0)
	for id: String in ["iron_ore", "copper_ore", "leather"]:
		inv.hand_over(inv.slot_of(id), chest["store"])
	main.storage_window.open_at(chest["def"], chest["store"])
	await _frames(20)
	await _save("car_7_chest")
	main.storage_window.set_open(false)
	player.tools.select(player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	main.build_menu.show_tab("Stations")
	await _frames(10)
	await _save("car_8_hammer_tab")
	main.build_mode.set_dismantling(true)
	main.build_mode.aim = Vector3(yard.x - 3.2, 0, yard.y - 2.0)
	await _frames(10)
	await _save("car_9_take_down")


## The yard by the homestead and the window of every station, with a few things to work with.
func _craft() -> void:
	var home: Vector2 = world.scatter.sites["homestead"]
	await _go(home + StationYard.MIDDLE, 20.0)
	await _save("yard")
	for id: String in ["wood", "stone", "plant_fiber", "animal_bone", "leather", "copper_ore", "coal", "greenleaf", "raw_meat", "water", "iron_ingot", "spirit_essence", "hardwood", "spider_silk", "ancient_bark", "forest_bloom", "primal_essence", "mooncap"]:
		player.inventory.add(load("res://data/items/%s.tres" % id) as ItemDefinition, 12)
	for id: String in ["ironbark_sword", "ancient_druid_robe", "shadow_scout_hood"]:
		player.inventory.add(load("res://data/items/%s.tres" % id) as ItemDefinition, 1)
	for station: CraftingStation3D in main.stations.stations:
		main.crafting_window.open_at(station.definition)
		await _frames(25)
		await _save("craft_%s" % station.definition.id)
	main.crafting_window.set_open(false)
	await _frames(15)


## Each epic set with its weapons against a band: the bow and its two skills, the maul, the staff.
func _bow() -> void:
	player.progression.refund(400)
	for pass_: int in 24:
		for t: TalentDefinition in player.talents.talents:
			while player.talents.learn(t.id):
				pass
	var give: Callable = func(id: String, n: int) -> void: player.inventory.add(load("res://data/items/%s.tres" % id) as ItemDefinition, n)
	for i: int in range(player.inventory.size() - 1, 12, -1):
		player.inventory.put(i, null)
	give.call("iron_arrow", 99)
	var meadow: Vector3 = world.spawn_point()
	var at: Vector2 = _open_side(Vector2(meadow.x + 1.0, meadow.z - 12.0), 5.0)
	#             set, weapon, skill ("" = a plain blow), frames
	for act: Array in [["forest_stalker", "forestheart_bow", "", [18, 25, 31]], ["forest_stalker", "forestheart_bow", "split_shot", [24, 31]], ["forest_stalker", "forestheart_bow", "rain_of_arrows", [70, 120]],
			["forest_guardian", "guardian_maul", "", [16, 24]], ["forestheart_druid", "forestheart_staff", "", [20, 30]]]:
		for id: String in HeroOutfit.SETS[act[0]]:
			give.call("%s_%s" % [act[0], id], 1)
		give.call(act[1], 1)
		for i: int in player.inventory.size():
			var stack: ItemStack = player.inventory.get_slot(i)
			if stack != null and stack.item.id.begins_with(act[0]) and stack.item.equipment != null:
				player.equipment.equip_from(i)
		player.tools.bind(0, load("res://data/items/%s.tres" % act[1]) as ItemDefinition)
		player.tools.select(0)
		await _go(at, 8.5)
		player.prowess.forget()
		player.health.heal(200)
		var band: Array[Enemy3D] = []
		for k: int in 4:
			var e: Enemy3D = (load("res://scenes/enemies/enemy_3d.tscn") as PackedScene).instantiate() as Enemy3D
			e.definition = load("res://data/enemies/%s.tres" % ["forest_goblin", "forest_bandit", "wolf", "forest_skeleton"][k])
			e.world = world
			e.target = player
			main.add_child(e)
			var p: Vector2 = at + Vector2.from_angle(-0.1 + k * 0.5) * (2.0 if act[1] == "guardian_maul" else 4.8)
			e.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
			e.home = e.global_position
			e.health.max_health = 90
			e.health.current = 90
			band.append(e)
		await _physics(14)
		if act[2] == "":
			scripted.press(InputProvider.ATTACK)
		else:
			player.skills.forget_rest()
			player.mana.refill()
			player.skills.put(1, act[2])
			scripted.press(InputProvider.skill_action(1))
		var frame: int = 0
		for f: int in act[3]:
			await _physics(f - frame)
			frame = f
			await _save("%s_%s_%d" % [act[1], act[2], f])
		await _physics(40)
		for e: Enemy3D in band:
			if is_instance_valid(e):
				e.queue_free()
		await _physics(30)


## Every active skill on a band that comes for him in the meadow by the spawn, then the tree with the three places.
func _skills() -> void:
	const FRAMES: Dictionary[String, Array] = {  # when it looks best
		"shield_slam": [20], "bears_challenge": [26], "stone_wall": [24], "whirlwind": [14, 40], "lunge": [7], "war_cry": [24, 80],
		"shadowstep": [10], "fan_of_knives": [19], "smoke": [60], "chain_lightning": [20], "ball_lightning": [70], "storm_nova": [17, 22],
		"entangling_roots": [50], "healing_spring": [100], "falling_star": [52, 66, 72]}
	player.progression.refund(400)
	for pass_: int in 24:
		for t: TalentDefinition in player.talents.talents:
			while player.talents.learn(t.id):
				pass
	for id: String in ["iron_shield", "guardian_iron_chestplate", "guardian_iron_pants", "guardian_iron_boots"]:
		player.inventory.add(load("res://data/items/%s.tres" % id) as ItemDefinition, 1)
		for i: int in player.inventory.size():
			if player.inventory.get_slot(i) != null and player.inventory.get_slot(i).item.id == id:
				player.equipment.equip_from(i)
	var at: Vector2 = _open_side(player_ground() + Vector2(1, 0), 7.0)
	for id: String in FRAMES:
		var belt: SkillBelt = player.skills
		var band: Array[Enemy3D] = []
		await _go(at, 12.0)
		player.prowess.forget()
		player.health.heal(200)
		for k: int in 4:
			var e: Enemy3D = (load("res://scenes/enemies/enemy_3d.tscn") as PackedScene).instantiate() as Enemy3D
			e.definition = load("res://data/enemies/%s.tres" % ["forest_goblin", "forest_bandit", "wolf", "forest_skeleton"][k])
			e.world = world
			e.target = player
			main.add_child(e)
			var p: Vector2 = at + Vector2.from_angle(-2.6 + k * 0.75) * (4.4 if id != "chain_lightning" else 5.5)
			e.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
			e.home = e.global_position
			e.health.max_health = 60
			e.health.current = 60
			band.append(e)
		scripted.press(InputProvider.hotbar_action(0 if id not in ["chain_lightning", "ball_lightning", "storm_nova"] else 1))
		await _physics(46 if id != "lunge" else 8)
		belt.forget_rest()
		player.mana.refill()
		belt.put(0, "war_cry" if id != "war_cry" else "lunge")
		belt.put(2, "storm_nova" if id != "storm_nova" else "ball_lightning")
		belt.put(1, id)
		if id == "storm_nova":
			belt._rest["war_cry"] = 9.0
		scripted.press(InputProvider.skill_action(1))
		var frame: int = 0
		for f: int in FRAMES[id]:
			await _physics(f - frame)
			frame = f
			await _save("%s_%d" % [id, f])
		await _physics(30)
		for e: Enemy3D in band:
			if is_instance_valid(e):
				e.queue_free()
		await _physics(150 if id in ["smoke", "ball_lightning", "healing_spring", "stone_wall", "entangling_roots"] else 20)
		if id in ["entangling_roots", "healing_spring"]:
			await _physics(400)
	var window: TalentWindow = main.talent_window
	window.set_open(true)
	await _frames(40)
	await _save("tree_places")
	window.board._set_hover(player.talents.get_talent("falling_star"))
	await _frames(5)
	await _save("tree_card")
	window.board._set_hover(null)
	window.places.carry(player.talents.get_talent("falling_star"), window.places.slots[2].get_global_rect().get_center() + Vector2(14, 20))
	await _frames(5)
	await _save("tree_drag")
	window.set_open(false)


## The way to the Guardian, the whole fight in pictures and the gate that opens.
func _boss() -> void:
	var hollow: GuardianHollow3D = main.hollow
	var boss: Guardian3D = hollow.guardian
	var c: Vector2 = WorldPlaces.centre(GuardianHollow3D.PLACE)
	_dress()
	main.announcer.visible = false
	await _go(c + Vector2(0, 24), 30.0)
	await _physics(60)
	await _save("boss_way_in")
	await _go(c + Vector2(0, 13.6), 34.0)
	await _physics(40)
	await _save("boss_asleep")
	await _low("boss_portrait", c + Vector2(2.2, 11.5), 2.6, c + Vector2(0, -5), 4.6)
	await _go(c + Vector2(0, 6), 24.0)
	var shots: Dictionary[StringName, int] = {}
	var tick: Array[int] = [0]
	var wanted: Dictionary[int, String] = {}
	boss.attacked.connect(func(_e: Enemy3D) -> void:
		var m: StringName = boss._move_now
		shots[m] = shots.get(m, 0) + 1
		if shots[m] <= 2:
			wanted[tick[0] + int(boss._length() * 60.0 * {&"roar": 0.5, &"slam": 0.42, &"claws": 0.45, &"roots": 0.95}[m])] = "boss_%s_%d" % [m, shots[m]])
	for i: int in 60 * 34:
		tick[0] = i
		if not is_instance_valid(boss) or boss.is_dead():
			break
		player.health.heal(100)
		if i in [60 * 14, 60 * 23]:
			var blow: HitInfo = HitInfo.new(100, player_ground(), 0.0, player)
			boss.receive_hit(blow)
		var to: Vector2 = boss.ground() - player_ground()
		scripted.set_move_vector(to.normalized() if to.length() > 3.4 else Vector2(0.4, 0.5) if to.length() < 2.6 else Vector2.ZERO)
		if i % 34 == 1:
			scripted.press(InputProvider.ATTACK)
		await get_tree().physics_frame
		if wanted.has(i):
			await _save(wanted[i])
	scripted.set_move_vector(Vector2.ZERO)
	if is_instance_valid(boss) and not boss.is_dead():
		boss.receive_hit(HitInfo.new(999, player_ground(), 0.0, player))
	main.announcer.visible = true
	await _physics(100)
	await _save("boss_falls")
	main.announcer.visible = false
	await _physics(120)
	await _save("boss_fallen")
	await _physics(120)
	await _go(c + Vector2(0, -11), 26.0)
	await _physics(120)
	await _save("boss_gate_open")


## Behind the gate: the wardens' chest, shut and opened; then what else the far forest gives.
func _grove() -> void:
	_dress()
	main.announcer.visible = false
	main.hollow.load_state({"fallen": true})
	var c: Vector2 = WorldPlaces.centre("ancient_grove")
	await _go(c + Vector2(0, 4), 34.0)
	await _physics(120)
	await _save("grove")
	await _go(c + Vector2(0.6, -0.4), 17.0)
	await _physics(20)
	await _save("grove_chest")
	await _low("grove_low", c + Vector2(4.5, 7.0), 2.4, c + Vector2(0, -3.6), 1.8)
	scripted.press(InputProvider.INTERACT)
	await _physics(70)
	await _save("grove_chest_opens")
	await _physics(90)
	await _save("grove_chest_open")
	for spec: Array in [["tree", "ironwood", 17.0], ["plant", "mooncap", 11.0], ["plant", "forest_bloom", 11.0], ["tree", "elder", 20.0]]:
		var t: Dictionary = _nearest_target(spec[0], spec[1])
		await _go(_open_side(t["pos"], float(t["radius"]) + 1.6), spec[2])
		await _save("grows_%s_%d" % [spec[1], int(spec[2])])


## The Corrupted Forest: its edge, its roads and glades, and who lives there.
func _blight() -> void:
	_dress()
	main.announcer.visible = false
	var road: Array = WorldPlaces.BLIGHT_PATHS[0]
	await _go(Vector2(141, -252), 30.0)
	await _physics(150)
	await _save("blight_edge")
	# Where the living forest ends, at three spots along the winding edge.
	for x: float in [-250.0, -30.0, 290.0]:
		var z: float = ForestTerrain.BLIGHT_FROM
		while z > -460.0 and world.terrain.taint(Vector2(x, z)) < 0.5:
			z -= 2.0
		await _go(_open_side(Vector2(x, z), 1.0), 34.0)
		await _physics(60)
		await _save("blight_border_%d" % int(x))
	for spec: Array in [["road", (road[5] as Vector2).lerp(road[6], 0.5)], ["road", (WorldPlaces.BLIGHT_PATHS[2][4] as Vector2)], ["road", WorldPlaces.BLIGHT_PATHS[7][2]]]:
		await _go(spec[1], 22.0)
		await _physics(100)
		await _save("blight_road_%d" % int(spec[1].x))
	for id: String in WorldPlaces.PLACES:
		if WorldPlaces.PLACES[id]["icon"] != "blight":
			continue
		var c: Vector2 = WorldPlaces.centre(id)
		player.health.heal(100)
		await _go(_open_side(c, float(WorldPlaces.PLACES[id]["radius"]) * 0.55), 27.0)
		await _physics(40)
		await _save("blight_" + id)
		if id in ["hollow_giant", "thornheart", "weeping_pools"]:
			await _low("blight_low_" + id, c + Vector2(4.0, 17.0), 3.4, c, 3.6)
		for i: int in 3:
			player.health.heal(100)
			scripted.press(InputProvider.ATTACK)
			await _physics(40)
		await _save("blight_fight_" + id)
	for bands: Node3D in [main.wild]:
		for e: Enemy3D in main.wild.enemies():
			if e.definition.id in ["elder_treant", "blighted_treant"] and e.ground().distance_to(WorldPlaces.centre("withered_circle")) < 12.0:
				await _go(e.ground() + Vector2(0, 5.0), 11.0)
				await _save("blight_close_" + e.definition.id)


## A picture from a camera standing low at `from`, without the signs on the screen.
func _low(shot: String, from: Vector2, height: float, to: Vector2, aim: float) -> void:
	var low: Camera3D = Camera3D.new()
	low.fov = 52.0
	low.far = 400.0
	add_child(low)
	low.look_at_from_position(Vector3(from.x, world.height_at(from.x, from.y) + height, from.y), Vector3(to.x, world.height_at(to.x, to.y) + aim, to.y))
	low.make_current()
	main.get_node("HUD").visible = false
	await _frames(20)
	await _save(shot)
	main.get_node("HUD").visible = true
	camera.make_current()
	low.queue_free()


## In the best iron, with the Guardian Blade.
func _dress() -> void:
	for piece: Array in [["head", "helm"], ["storage_chest", "chestplate"], ["legs", "pants"], ["feet", "boots"], ["hands", "gloves"]]:
		player.equipment.remake(piece[0], ItemDefinition.by_id("guardian_iron_" + piece[1]))
	if not player.tools.slots.has(ItemDefinition.by_id("guardian_blade")):
		player.inventory.add(ItemDefinition.by_id("guardian_blade"))
	player.tools.select(player.tools.slots.find(ItemDefinition.by_id("guardian_blade")))


## The living world: brooks and fords, the new woods, the landmarks from afar, herds on the move, birds and
## butterflies, the storm, and the events (raiders, a hunt, a robbed wagon); the map with all of it.
func _lively() -> void:
	var t: ForestTerrain = world.terrain
	player.health.heal(1000)
	player.health.invulnerable = true
	var life: AmbientLife = main.life
	var events: WorldEvents = main.events
	var wild: WildSpawns3D = main.wild
	events.set_process(false)
	# Brooks: from the bank, along the water; a ford with its stepping stones.
	for i: int in [0, 1, 2, 4]:
		var bed: PackedVector2Array = t.streams[i]
		var k: int = bed.size() / 2
		var along: Vector2 = (bed[k + 3] - bed[k - 3]).normalized()
		var eye: Vector2 = _clear_eye(bed[k] - along * 6.0 + along.orthogonal() * 3.0, 3.0)
		await _go(eye + Vector2(0, 30), 20.0)
		await _view("brook_%s" % String(ForestStreams.STREAMS[i]["name"]).to_snake_case(), eye, 2.4, _ground3(bed[k + 5], 0.0))
	if not t.fords.is_empty():
		var f: Vector2 = t.fords[0]
		await _go(f + Vector2(0, 4), 13.0)
		await _save("ford")
	# The new woods, from inside.
	for kind: String in ["pinewood", "fernwood", "deadfall", "darkspruce"]:
		var wood: Dictionary = WorldPlaces.WOODS.filter(func(w: Dictionary) -> bool: return w["kind"] == kind)[1 if kind in ["fernwood", "deadfall"] else 0]
		var c: Vector2 = wood["at"]
		var eye: Vector2 = _clear_eye(c, 3.0, kind)
		var look: Vector2 = eye + (c - eye).normalized().rotated(0.6) * 22.0 if eye.distance_to(c) > 3.0 else eye + Vector2(16, -14)
		await _go(eye + Vector2(0, 30), 18.0)
		await _view("wood_%s" % kind, eye, 1.8, _ground3(look, 3.5))
	# The landmarks, seen from a way off and near.
	for mark: Dictionary in WorldPlaces.LANDMARKS:
		var c: Vector2 = mark["at"]
		var name: String = String(mark["name"]).to_snake_case()
		var far: Vector2 = _clear_eye(c + Vector2(-20, 70), 3.0)
		await _go(far, 24.0)
		await _view("mark_%s" % name, far, 16.0, _ground3(c, 6.0))
		var near: Vector2 = _clear_eye(c + Vector2(6, 22), 2.0)
		await _view("mark_%s_near" % name, near, 1.8, _ground3(c, 6.0))
	# A herd on the move.
	var bands: Array = wild.roamers.keys().filter(func(b: int) -> bool: return wild.band_group[b] == "roaming_deer")
	bands.sort_custom(func(a: int, b: int) -> bool: return t.opening_mask(wild.camps[a]) > t.opening_mask(wild.camps[b]))
	for band: int in bands:
		var c: Vector2 = wild.camps[band]
		await _go(c + Vector2(0, 40), 30.0)
		await _physics(150)
		var herd: Vector3 = Vector3.ZERO
		var n: int = 0
		for e: Enemy3D in wild.enemies():
			if e.camp == band:
				herd += e.global_position
				n += 1
		if n > 0:
			herd /= n
			var eye: Vector2 = _clear_eye(Vector2(herd.x, herd.z) + Vector2(4, 16), 2.0)
			await _view("herd_deer", eye, 1.7, herd + Vector3(0, 0.8, 0))
		break
	await _lively_life()


## The small life and the events.
func _lively_life() -> void:
	var t: ForestTerrain = world.terrain
	player.health.heal(1000)
	player.health.invulnerable = true
	var life: AmbientLife = main.life
	var events: WorldEvents = main.events
	var wild: WildSpawns3D = main.wild
	events.set_process(false)
	# Butterflies in a meadow, birds over it.
	var meadow: Vector2 = Vector2.ZERO
	for o: Vector3 in t.openings:
		var q: Vector2 = Vector2(o.x, o.y)
		if o.z > 14.0 and q.distance_to(ForestTerrain.CLEARING_C) > 80.0 and WorldPlaces.at(q, 15.0) == "" and t.taint(q) < 0.01:
			meadow = q
			break
	await _go(meadow + Vector2(0, 6), 14.0)
	await _frames(120)
	for f: Dictionary in life.flocks:  # the birds the walk startled have flown
		(f["node"] as Node3D).visible = false
	var swarm: Vector3 = (life.get_node("Butterflies") as GPUParticles3D).global_position
	await _view("butterflies", Vector2(swarm.x, swarm.z) + Vector2(0, 6), 1.6, swarm + Vector3(0, -0.3, 0))
	life._crossing(_ground3(meadow, 1.6))
	var flock: Dictionary = life.flocks[life.flocks.size() - 1]
	flock["t"] = float(flock["dur"]) * 0.42
	await _frames(3)
	var node: MultiMeshInstance3D = flock["node"]
	var over: Vector3 = node.global_position + node.multimesh.get_instance_transform(0).origin
	await _view("flock", meadow, 1.6, over)
	player.visible = true
	life._startle(player.global_position, Vector3(0, 0, -1))
	await _frames(20)
	await _save("startled_birds")
	# Crows over the Field of Crows.
	var crows: Vector2 = WorldPlaces.centre("field_of_crows")
	var ceye: Vector2 = _clear_eye(crows + Vector2(0, 34), 2.0)
	await _go(ceye, 30.0)
	await _frames(30)
	await _view("crows", ceye, 1.8, _ground3(crows, 22.0))
	# The storm, in the Fern Dell.
	var dell: Vector2 = WorldPlaces.WOODS.filter(func(w: Dictionary) -> bool: return w["kind"] == "fernwood")[0]["at"]
	var deye: Vector2 = _clear_eye(dell, 3.0, "fernwood")
	await _go(deye, 18.0)
	events.set_storm(1.0)
	await _frames(240)
	await _save("storm")
	await _view("storm_low", deye, 1.8, _ground3(deye + Vector2(10, -16), 3.0))
	events.lightning()
	await _frames(3)
	await _view("storm_lightning", deye, 1.8, _ground3(deye + Vector2(10, -16), 3.0))
	events.set_storm(0.0)
	await _frames(240)
	# The events.
	await _go(Vector2(28, 300), 22.0)
	if events.start("raiders"):
		var band: int = wild.camps.size() - 1
		var way: PackedVector2Array = wild.routes[band]
		await _go(way[mini(24, way.size() - 1)] + Vector2(6, 4), 22.0)  # wait by the road, ahead of them
		for n: int in 3000:
			await get_tree().physics_frame
			if wild.camps[band].distance_to(player_ground()) < 22.0:
				break
		camera.distance = 17.0
		await _frames(10)
		await _save("raiders")
	await _go(meadow + Vector2(0, 30), 30.0)
	if events.start("hunt"):
		var deer_band: int = wild.camps.size() - 2
		for shot: String in ["hunt", "hunt_later"]:
			for n: int in 3000:
				await get_tree().physics_frame
				if (shot == "hunt" and wild.camps[deer_band].distance_to(player_ground()) < 34.0) or (shot != "hunt" and n > 110):
					break
			var d: Vector2 = wild.camps[deer_band]
			await _go(player_ground().lerp(d, 0.5), 20.0)
			await _save(shot)
	await _go(Vector2(-90, 478), 20.0)
	if events.start("wagon"):
		var w: Vector2 = events.wagons[events.wagons.size() - 1]
		await _go(w + Vector2(0, 18), 22.0)
		await _physics(40)
		await _save("wagon")
		await _view("wagon_low", _clear_eye(w + Vector2(-5, 12), 2.0), 1.8, _ground3(w, 1.0))
	player.visible = true
	# All of it on the map.
	var map: WorldMap = main.world_map
	main.explored.reveal_all()
	map.set_open(true)
	await _frames(20)
	await _save("lively_map")
	map.view.view_size = 220.0
	map.view.view_center = Vector2(320, 250)
	await _frames(5)
	await _save("lively_map_zoom")
	map.set_open(false)


func _ground3(p: Vector2, up: float) -> Vector3:
	return Vector3(p.x, world.height_at(p.x, p.y) + up, p.y)


## A walkable spot near `p` with nothing within `room` metres (trunks, rocks), in a wood of `kind` if given.
func _clear_eye(p: Vector2, room: float, kind: String = "") -> Vector2:
	for n: int in 400:
		var q: Vector2 = p + Vector2.from_angle(n * 2.4) * (n * 0.12)
		if not world.is_walkable(q.x, q.y) or (kind != "" and world.scatter.region(q.x, q.y) != kind):
			continue
		var free: bool = true
		for o: Vector3 in world.scatter.obstacles:
			if absf(o.x - q.x) < room + 3.0 and absf(o.y - q.y) < room + 3.0 and Vector2(o.x, o.y).distance_to(q) < o.z + room:
				free = false
				break
		if free:
			return q
	return p


## A picture from `eye` (metres above the ground) towards `at`, without the HUD and the hero.

## Enemies' levels: a row of foes from far below the player (grey) to far above (skull),
## an elite among them, wide and close; then one style in a real fight.
func _enemy_levels() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	player.health.invulnerable = true
	player.progression.level = 8
	var at: Vector2 = ForestTerrain.CLEARING_C + Vector2(0.0, 2.5)  # the open clearing, the fire behind the row
	var row: Array = [["wolf", 3], ["wolf", 6], ["wolf", 8], ["forest_bandit", 11], ["alpha_wolf", 10], ["bear", 14], ["giant_spider", 17]]
	var eye: Vector2 = at + Vector2(0, 9.5)
	for v: int in 1:
		var band: Array[Enemy3D] = []
		for k: int in row.size():
			var e: Enemy3D = (load("res://scenes/enemies/enemy_3d.tscn") as PackedScene).instantiate() as Enemy3D
			e.definition = load("res://data/enemies/%s.tres" % row[k][0])
			e.world = world
			e.target = player
			e.level = row[k][1]
			main.add_child(e)
			var p: Vector2 = at + Vector2((k - (row.size() - 1) * 0.5) * 2.3, 0.0)
			e.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
			e.home = e.global_position
			(e.get_node("Visual") as Node3D).rotation.y = atan2(eye.x - p.x, eye.y - p.y)
			e.process_mode = Node.PROCESS_MODE_DISABLED
			if row[k][0] == "bear":
				e.health.current = roundi(e.health.max_health * 0.6)
			e.marks.show_bar()
			band.append(e)
		band[2].marks.set_targeted(true)
		await _physics(10)
		await _view("lv%d_1_row" % v, eye, 3.2, _ground3(at, 1.3))
		await _view("lv%d_2_close" % v, at + Vector2(4.8, 5.6), 2.2, _ground3(at + Vector2(4.2, 0), 1.5))
		await _view("lv%d_3_grey_even" % v, at + Vector2(-4.8, 5.0), 2.0, _ground3(at + Vector2(-4.6, 0), 1.2))
		for e: Enemy3D in band:
			e.queue_free()
		await _physics(4)
	# the map's tooltips: how strong each place is for a player of level 8
	main.explored.reveal_all()
	var map: WorldMap = main.world_map
	map.set_open(true)
	map.view.view_size = 900.0
	map.view.view_center = map._clamp_center(ForestTerrain.CLEARING_C + Vector2(0, -60))
	await _frames(6)
	for id: String in ["wolf_territory", "old_battlefield", "moonfang_den", "blight_gate"]:
		if id == "moonfang_den":
			map.view.view_center = map._clamp_center(WorldPlaces.centre(id) + Vector2(-200, 0))
		map.view.tip_at = map.view.world_to_local(WorldPlaces.centre(id))
		await _frames(4)
		await _save("lv_map_" + id)
	map.view.tip_at = Vector2(-1, -1)
	map.set_open(false)
	# in a fight: the game's camera, a wolf pack a little above the player
	main.enemies.process_mode = Node.PROCESS_MODE_INHERIT
	await _go(at, 9.0)
	var pack: Array[Enemy3D] = []
	for k: int in 3:
		var e: Enemy3D = (load("res://scenes/enemies/enemy_3d.tscn") as PackedScene).instantiate() as Enemy3D
		e.definition = load("res://data/enemies/%s.tres" % ("alpha_wolf" if k == 1 else "wolf"))
		e.world = world
		e.target = player
		e.level = 9 + k
		main.add_child(e)
		var p: Vector2 = at + Vector2.from_angle(PI * 0.5 + (k - 1) * 0.7) * 5.0
		e.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
		e.home = e.global_position
		e.marks.show_bar()
		pack.append(e)
	await _physics(260)
	for e: Enemy3D in pack:
		if is_instance_valid(e):
			e.marks.show_bar()
	await _save("lv_fight")
	for e: Enemy3D in pack:
		if is_instance_valid(e):
			e.queue_free()


## The Prologue's first steps: Bram's sword in hand after the water, and the branches, stones, fibre and grass round the camp.
func _prologue_start() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var qw: QuestWorld3D = main.quests
	main.story.begin()
	var wake: QuestDefinition = QuestDefinition.by_id("story_wake_up")
	qw.log.quests["story_wake_up"] = {"state": "done", "steps": [], "choice": ""}
	qw._give(0, 0, wake.items)
	qw.log.take(QuestDefinition.by_id("bram_firewood"))
	qw._refresh_all()
	# where the most things lie close together round the camp
	var loose: Array[Vector2] = []
	for t: Dictionary in world.harvest.targets:
		if (t["def"] as HarvestableDefinition).id in ["loose_branch", "loose_stone", "loose_plant_fiber", "loose_dry_grass"] \
				and (t["pos"] as Vector2).distance_to(ForestTerrain.CLEARING_C) < ForestScatter.HOME_TO:
			loose.append(t["pos"])
	var spots: Array[Vector2] = []
	for p: Vector2 in loose:
		var n: int = loose.filter(func(q: Vector2) -> bool: return q.distance_to(p) < 6.0).size()
		if n >= 4 and spots.all(func(q: Vector2) -> bool: return q.distance_to(p) > 15.0):
			spots.append(p)
	print("prologue_start: %d things round the camp, %d rich spots" % [loose.size(), spots.size()])
	await _go(ForestTerrain.CLEARING_C + Vector2(0, 4), 13.0)
	await _frames(20)
	await _save("pro_s1_sword_in_hand")
	for k: int in mini(3, spots.size()):
		await _go(spots[k] + Vector2(0, 2.5), 11.0)
		await _frames(20)
		await _save("pro_s%d_lying_about" % (k + 2))
		await _view("pro_s%d_close" % (k + 2), _clear_eye(spots[k] + Vector2(0, 5.0), 0.6), 2.4, _ground3(spots[k], 0.0))
	await _go(ForestTerrain.CLEARING_C, 40.0)
	await _frames(20)
	await _save("pro_s9_camp_from_above")


## Things lying about by the camp with their twinkles (LooseGlints), by day and by night.
func _loose_looks() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	main.story.begin()
	var best: Vector2 = ForestTerrain.CLEARING_C
	var most: int = 0
	for t: Dictionary in world.harvest.targets_near(ForestTerrain.CLEARING_C, 40.0):
		if (t["def"] as HarvestableDefinition).kind != "loose":
			continue
		var n: int = world.harvest.targets_near(t["pos"], 6.0).filter(func(u: Dictionary) -> bool: return (u["def"] as HarvestableDefinition).kind == "loose").size()
		if n > most:
			most = n
			best = t["pos"]
	await _go(best + Vector2(0, 3.0), 12.0)
	await _frames(30)
	await _save("loose_day")
	main.clock.time = main.clock.DEEP - 0.02
	await _physics(120)
	await _go(best + Vector2(0, 3.0), 12.0)
	await _frames(30)
	await _save("loose_night")


## Where the hares by the camp are (prints them) and how they look from the game's camera.
func _hares() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	var qw: QuestWorld3D = main.quests
	for id: String in ["story_wake_up", "bram_firewood", "story_fire", "story_bench"]:
		qw.log.quests[id] = {"state": "done", "steps": [], "choice": ""}
	qw.log.take(QuestDefinition.by_id("story_supper"))
	qw._refresh_all()
	var sp: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	await _go(sp, 15.0)
	await _physics(240)
	var near: Array = []
	for e: Enemy3D in main.wild.enemies():
		if e.definition.id == "rabbit":
			var p: Vector2 = Vector2(e.global_position.x, e.global_position.z)
			if p.distance_to(sp) < 110.0:
				near.append(e)
				print("hare %.0f m at (%.0f, %.0f) state %d visible %s awake %s home %.0f m" % [p.distance_to(sp), p.x, p.y, e.state, e.is_visible_in_tree(), e.process_mode != Node.PROCESS_MODE_DISABLED,
					Vector2(e.home.x, e.home.z).distance_to(sp)])
	print("hares within 110 m: %d" % near.size())
	near.sort_custom(func(a: Enemy3D, b: Enemy3D) -> bool: return a.global_position.distance_to(player.global_position) < b.global_position.distance_to(player.global_position))
	for k: int in mini(2, near.size()):
		var h: Enemy3D = near[k]
		await _go(Vector2(h.global_position.x, h.global_position.z) + Vector2(0, 7.0), 13.0)
		await _frames(3)
		await _save("hare_%d" % k)
	await _go(sp, 60.0)
	await _frames(10)
	await _save("hares_above")


## Wolves at the Fence played through: the night falls, the waves come (each killed by the showcase), the leader with the last.
func _wolf_waves() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	var story: Story = main.story
	var qw: QuestWorld3D = main.quests
	var log: QuestLog = qw.log
	story.begin()
	for id: String in ["story_wake_up", "bram_firewood", "story_fire", "story_bench", "story_supper", "story_sword"]:
		log.quests[id] = {"state": "done", "steps": [], "choice": ""}
	log.take(QuestDefinition.by_id("story_wolves"))
	var home: Vector2 = world.scatter.sites["homestead"]
	var front: Vector2 = (ForestTerrain.CLEARING_C - home).normalized()
	var q: QuestDefinition = QuestDefinition.by_id("story_wolves")
	await _go(home + Vector2(-220.0, 60.0), 18.0)  # night falls while the player is far off
	main.clock.time = WorldClock.DEEP + 0.01
	for t: int in 20:
		await _physics(60)
	var all_wolves: Array = get_tree().get_nodes_in_group(Enemy3D.GROUP).filter(func(e: Node) -> bool: return e is Enemy3D and (e as Enemy3D).definition.id == "wolf" and (e as Node3D).global_position.distance_to(Vector3(home.x, 0, home.y)) < 60.0)
	print("far off at night: step %d, raids %s, wolves by the homestead %d" % [log.current_step(q), str(qw._raids()), all_wolves.size()])
	await _go(home + front * 40.0, 18.0)  # back at the camp, but not by the yard: they come for him
	await _physics(240)
	var closest: float = 999.0
	for w: Enemy3D in all_wolves:
		if is_instance_valid(w):
			closest = minf(closest, w.global_position.distance_to(player.global_position))
	print("back in camp, %.0f m from the yard: nearest wolf %.1f m" % [(home + front * 40.0).distance_to(Story._yard(home)), closest])
	await _save("wolves_come")
	await _go(home + front * 8.0, 18.0)
	print("wolves: step %d of %d, state %s, raids wanted %s" % [log.current_step(q), q.objectives.size(), log.state(q.id), str(qw._raids())])
	var wave: int = 0
	for t: int in 400:
		await _physics(15)
		var near: Array = get_tree().get_nodes_in_group(Enemy3D.GROUP).filter(func(e: Node) -> bool:
			return e is Enemy3D and not (e as Enemy3D).is_dead() and (e as Enemy3D).definition.id in ["wolf", "alpha_wolf"] and (e as Node3D).global_position.distance_to(player.global_position) < 40.0)
		if near.is_empty():
			continue
		await _physics(150)  # let them come close
		wave += 1
		var kinds: Array = near.map(func(e: Enemy3D) -> String: return "%s lv%d hp%d" % [e.definition.id, e.level, e.health.max_health])
		print("wave %d: %d beasts: %s" % [wave, near.size(), ", ".join(kinds)])
		player.health.reset(player.health.max_health)
		await _save("wave_%d" % wave)
		for e: Enemy3D in near:
			if is_instance_valid(e) and not e.is_dead():
				e.receive_hit(HitInfo.new(1000, Vector2(e.global_position.x, e.global_position.z), 0.0, player))
		print("  killed; quest steps %s, state %s" % [str(log.quests[q.id]["steps"]), log.state(q.id)])
		if log.state(q.id) == "ready" or wave >= 6:
			break
	print("wolves done: %d waves, quest %s" % [wave, log.state(q.id)])


## Seven Sheep: a wolf of the wild killed far from the homestead counts (real bands, real death).
func _sheep_count() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	var log: QuestLog = main.quests.log
	var q: QuestDefinition = QuestDefinition.by_id("maud_sheep")
	log.take(q)
	var home: Vector2 = world.scatter.sites["homestead"]
	var far: Enemy3D = null
	for e: Enemy3D in main.wild.enemies():
		if e.definition.id == "wolf" and Vector2(e.global_position.x, e.global_position.z).distance_to(home) > 150.0:
			far = e
			break
	if far == null:
		print("sheep: no wolf found")
		return
	await _go(Vector2(far.global_position.x, far.global_position.z) + Vector2(0, 8.0), 15.0)
	await _physics(30)
	print("sheep: wolf at %.0f m from home, awake %s" % [Vector2(far.global_position.x, far.global_position.z).distance_to(home), far.process_mode != Node.PROCESS_MODE_DISABLED])
	far.receive_hit(HitInfo.new(1000, Vector2(far.global_position.x, far.global_position.z), 0.0, player))
	await _physics(10)
	print("sheep: steps %s" % str(log.quests[q.id]["steps"]))


## Fibre and dry tussocks (fiber_bush, dry_bush) as they grow in the woods: how many, and the game's camera where they are thick.
func _bush_looks() -> void:
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var count: Dictionary = {}
	for t: Dictionary in world.harvest.targets:
		var id: String = (t["def"] as HarvestableDefinition).id
		count[id] = int(count.get(id, 0)) + 1
	print("bushes: fiber %d, dry %d; trees? %d targets in all" % [count.get("fiber_bush", 0), count.get("dry_bush", 0), world.harvest.targets.size()])
	var home: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	var n: int = 0
	for id: String in ["fiber_bush", "dry_bush"]:
		var best: Vector2 = home
		var bd: float = 1e9
		for t: Dictionary in world.harvest.targets:
			var d: float = (t["pos"] as Vector2).distance_to(home)
			if (t["def"] as HarvestableDefinition).id == id and d < bd and d > 30.0:
				bd = d
				best = t["pos"]
		print("nearest %s %.0f m from home" % [id, bd])
		await _go(best + Vector2(0, 3.0), 14.0)
		await _frames(20)
		n += 1
		await _save("bush_%s" % id)
	await _go(home + Vector2(60.0, 40.0), 40.0)
	await _frames(20)
	await _save("bush_wide")

func _view(shot: String, eye: Vector2, height: float, at: Vector3) -> void:
	var low: Camera3D = Camera3D.new()
	low.fov = 55.0
	low.far = 400.0
	add_child(low)
	low.look_at_from_position(_ground3(eye, height), at)
	low.make_current()
	main.get_node("HUD").visible = false
	player.visible = false
	await _frames(12)
	await _save(shot)
	main.get_node("HUD").visible = true
	player.visible = true
	camera.make_current()
	low.queue_free()


## Building with the hammer: the menu and the ghost, then a cottage put up piece by piece through BuildMode
## (floors, walls, door, furniture, roof, gables), seen from outside, from inside (the roof goes) and at night.
## The side quests (a proposal, not in the game yet): every quest giver at home, the marks, a talk, the tracker, the journal, the maps.
func _quests_live() -> void:
	await ShowcaseQuests.live(self)


func _quests() -> void:
	await ShowcaseQuests.new().run(self)


## The journal with its Collections; journal_photos = the photographs of places in it (written into the assets, only when asked for).
func _journal() -> void:
	await ShowcaseJournal.pages(self)


func _journal_variants() -> void:
	if OS.get_cmdline_user_args().has("--only=journal_variants"):
		await ShowcaseJournal.variants(self)


## Proposals of the other windows (tools/render/ui_variants.gd), only when asked for.
func _ui_variants() -> void:
	if OS.get_cmdline_user_args().has("--only=ui_variants"):
		await load("res://tools/render/ui_variants.gd").new().run(self)


## A bit of the wood felled, its stumps, the stumps dug out, and a hut where it stood.
func _clearing_wood() -> void:
	main.announcer.visible = false
	player.health.invulnerable = true
	var h: ForestHarvest = world.harvest
	var axe: WeaponDefinition = load("res://data/weapons/stone_axe.tres")
	var best: Vector2 = Vector2.ZERO
	var most: int = 0
	for t: Dictionary in h.targets:  # dense flat wood near home
		var p: Vector2 = t["pos"]
		if (t["def"] as HarvestableDefinition).kind != "tree" or p.distance_to(ForestTerrain.CLEARING_C) > 110.0 or p.distance_to(ForestTerrain.CLEARING_C) < 45.0 \
				or world.terrain.slope(p.x, p.y) > 0.08 or world.terrain.path_dist(p) < 14.0 or world.terrain.place_mask(p) > 0.0 or world.terrain.brook_dist(p) < 14.0:
			continue
		var n: int = h.targets_near(p, 9.0).filter(func(u: Dictionary) -> bool: return (u["def"] as HarvestableDefinition).kind == "tree").size()
		if n > most:
			most = n
			best = p
	await _go(best + Vector2(0, 5), 24.0)
	await _frames(40)
	await _save("wood")
	var near: Callable = func(kind: String) -> Array:
		return h.targets_near(best, 11.0).filter(func(u: Dictionary) -> bool: return u["alive"] and (u["def"] as HarvestableDefinition).kind == kind)
	for t: Dictionary in near.call("tree") + near.call("rock"):
		while t["alive"]:
			h.hit(t, axe, player_ground())
	await _physics(330)
	await _save("stumps")
	for t: Dictionary in near.call("stump"):
		while t["alive"]:
			h.hit(t, axe, player_ground())
	await _physics(120)
	await _save("dug_out")
	var c: Vector2i = BaseBuilder.block_of(best)
	var mode: BuildMode = main.build_mode
	for item: String in ["block_wood", "block_thatch"]:
		player.inventory.add(ItemDefinition.by_id(item), 300)
	for i: int in 2:
		for j: int in 2:
			await _put(mode, "floor_boards", BaseBuilder.block_middle(c + Vector2i(i, j)))
	await _frames(30)
	await _save("floors")
	print("pieces: ", main.base.pieces.size(), " of 4, trees felled: ", h.felled.size())


## Mana and stamina by the portrait: full, spent in a fight, too little of both; the card of a spell and his numbers.
func _reserves() -> void:
	main.announcer.visible = false
	player.health.invulnerable = true
	player.progression.refund(400)
	for pass_: int in 24:
		for t: TalentDefinition in player.talents.talents:
			while player.talents.learn(t.id):
				pass
	var belt: SkillBelt = player.skills
	for i: int in 3:
		belt.put(i, ["chain_lightning", "falling_star", "whirlwind"][i])
	await _go(ForestTerrain.ENCAMP_C + Vector2(0, 6), 18.0)
	player.health.heal(1000)
	player.mana.refill()
	await _frames(30)
	await _save("full")
	player.health.invulnerable = false
	player.health.apply_hit(HitInfo.new(player.health.max_health / 3, player_ground(), 0.0))
	player.health.invulnerable = true
	belt.use(1)
	await _physics(60)
	player.roll(Vector2.DOWN)
	await _physics(16)
	await _save("fight")
	await _physics(30)
	belt.forget_rest()
	player.mana.current = 12.0
	player.stamina.current = 9.0
	scripted.press(InputProvider.DODGE)
	belt.use(0)
	await _physics(3)
	await _save("too_little")
	await _go(player_ground() + Vector2(0, 30), 18.0)
	main.character_window.set_open(true)
	await _frames(20)
	await _save("character")
	main.character_window.set_open(false)


## The talk, the storage chest and the build menu.
## How the foes stand out from the forest in play, and what it costs (only when asked for).
func _houses() -> void:
	await ShowcaseHouses.run(self)


func _foe_looks() -> void:
	await ShowcaseFoeLooks.run(self)


func _cards() -> void:
	await ShowcaseCards.run(self)


## The merchant, the wardrobe, looks in the wood.
func _cosmetics() -> void:
	await ShowcaseCosmetics.run(self)


func _cosmetics_worn() -> void:
	await ShowcaseCosmetics.worn(self)


func _cosmetics_journal() -> void:
	await ShowcaseCosmetics.journal(self)


## The glowing things of the finished collections, in a house.
## The pause menu, the four parts of the Settings, and what a frame costs in each quality.
func _settings() -> void:
	main.pause_menu.set_open(true)
	await _wait_drawn()
	await _save("pause")
	main.pause_menu._choose(1)
	var page: SettingsPage = main.settings_window.page
	for i: int in SettingsPage.TABS.size():
		page.open_tab(i)
		await _wait_drawn()
		await _save("settings_" + SettingsPage.TABS[i].to_lower())
	page.listen(&"toggle_journal")
	await _wait_drawn()
	await _save("settings_listening")
	page.hear(GameSettings._event(KEY_L))
	main.settings_window.set_open(false)
	main.pause_menu.set_open(false)
	await _frames(30)
	for q: int in 3:
		GameSettings.put(&"quality", q)
		var ms: Vector2 = await ShowcaseCosmetics._cost(self)
		print("Quality %d: frame CPU and GPU ms %.1f %.1f" % [q, ms.x, ms.y])
		await _save("quality_%d" % q)
	GameSettings.put(&"quality", 1)
	GameSettings.put(&"ui_size", 0.75)
	await _wait_drawn()
	await _save("small_interface")
	GameSettings.reset("Game")
	GameSettings.reset("Controls")


func _wait_drawn() -> void:
	await get_tree().create_timer(0.5).timeout


func _wonders() -> void:
	await ShowcaseWonders.run(self, false)


func _wonders_near() -> void:
	await ShowcaseWonders.run(self, true)


func _journal_photos() -> void:
	if OS.get_cmdline_user_args().has("--only=journal_photos"):
		await ShowcaseJournal.photos(self)


func _build() -> void:
	var mode: BuildMode = main.build_mode
	var base: BaseBuilder = main.base
	for id: String in ["block_wood", "block_stone", "block_timber", "block_slate", "block_turf", "block_willow"]:
		player.inventory.add(ItemDefinition.by_id(id), 120)
	var bench: Vector2 = world.scatter.sites["homestead"] + Vector2(-3.0, 12.6)
	await _go(bench + Vector2(0, 3.0), 14.0)
	await _save("build_bench")
	var corner: Vector2i = _build_spot(mode)
	var mid: Vector2 = BaseBuilder.to_world((Vector2(corner) + Vector2(1.5, 1.0)) * BuildPieceDefinition.CELL)
	await _go(mid + Vector2(0, 4.0), 20.0)
	player.tools.select(player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	await _frames(10)
	main.build_menu.show_tab("Foundations")
	mode.choose(BuildPieceDefinition.by_id("floor_boards"))
	mode.aim = _ground3(BaseBuilder.block_middle(corner), 0.0)
	await _frames(8)
	await _save("build_menu")
	var c: Vector2i = corner
	for i: int in 3:
		for j: int in 2:
			await _put(mode, "floor_boards", BaseBuilder.block_middle(c + Vector2i(i, j)))
	await _save("build_floors")
	mode.choose(BuildPieceDefinition.by_id("floor_boards"))
	mode.aim = _ground3(BaseBuilder.block_middle(c + Vector2i(1, 1)), 0.0)
	await _frames(8)
	await _save("build_ghost_red")
	# Walls round it: the door in the middle of the front, windows beside it, logs at the back and the ends.
	for i: int in 3:
		await _put(mode, "wall_timber_door" if i == 1 else "wall_timber_window", _gw(c, Vector2(i * 3.0 + 1.5, 6.0 - 0.2)))
		await _put(mode, "wall_log_window" if i == 1 else "wall_log", _gw(c, Vector2(i * 3.0 + 1.5, 0.2)))
	for j: int in 2:
		await _put(mode, "wall_log", _gw(c, Vector2(0.2, j * 3.0 + 1.5)))
	await _put(mode, "wall_log_window", _gw(c, Vector2(9.0 - 0.2, 4.5)))
	# Two half walls on the last edge, a narrow window in one.
	await _put(mode, "wall_log_half_window", _gw(c, Vector2(9.0 - 0.2, 0.7)))
	await _put(mode, "wall_log_half", _gw(c, Vector2(9.0 - 0.2, 2.3)))
	await _put(mode, "door_plank", _gw(c, Vector2(4.5, 6.0)))
	main.build_menu.show_tab("Walls")
	mode.choose(BuildPieceDefinition.by_id("wall_log_half"))
	mode.aim = _ground3(_gw(c, Vector2(-0.2, 1.5)), 0.0)
	await _frames(8)
	await _save("build_walls")
	# Inside.
	for thing: Array in [["fireplace", Vector2(1.6, 1.25), 0], ["long_table", Vector2(4.6, 2.6), 0], ["bench", Vector2(4.6, 3.6), 0], ["chair", Vector2(3.0, 2.6), 6],
			["bed", Vector2(7.6, 1.6), 0], ["storage_chest", Vector2(7.7, 4.8), 18], ["rug_woven", Vector2(4.6, 4.6), 0], ["candles", Vector2(1.2, 5.1), 0],
			["barrels", Vector2(10.4, 4.6), 0], ["woodpile", Vector2(-0.9, 1.6), 6], ["lantern_post", Vector2(3.0, 7.2), 0], ["flower_box", Vector2(6.6, 7.0), 0]]:
		await _put(mode, thing[0], _gw(c, thing[1]), thing[2])
	await _put(mode, "wall_torch", _gw(c, Vector2(3.2, 6.0)))
	# The roof: a hipped roof of slates, four corners and two slopes between them; a small turf roof over the door.
	for hip: Array in [[Vector2i(0, 1), 0], [Vector2i(2, 1), 1], [Vector2i(2, 0), 2], [Vector2i(0, 0), 3]]:
		await _put(mode, "roof_slate_corner", BaseBuilder.block_middle(c + hip[0]), hip[1])
	await _put(mode, "roof_slate", BaseBuilder.block_middle(c + Vector2i(1, 1)), 0)
	await _put(mode, "roof_slate", BaseBuilder.block_middle(c + Vector2i(1, 0)), 2)
	await _put(mode, "roof_turf_small", _gw(c, Vector2(4.5, 6.4)), 0)
	# A willow fence of walls of half height in front, beside the path.
	for x: float in [0.8, 7.7]:
		await _put(mode, "wall_willow_short", _gw(c, Vector2(x, 8.8)))
	mode.choose(null)
	mode.aim = null
	player.tools.select(0)
	await _frames(10)
	print("built %d pieces" % base.pieces.size())
	var house: Vector3 = _ground3(mid, 1.6)
	await _view("build_house", mid + Vector2(2.0, 15.0), 5.0, house)
	await _view("build_house_side", mid + Vector2(-12.0, 10.0), 3.0, house)
	await _go(mid + Vector2(0, 5.0), 22.0)
	await _save("build_house_top")
	player.global_position = Vector3(mid.x, world.stand_height(mid.x, mid.y + 1.0), mid.y + 1.0)
	await _physics(10)
	await _frames(10)
	await _save("build_inside")
	# Taking down: the glow over the piece, then it is gone and back in the backpack.
	player.tools.select(player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	await _frames(5)
	mode.set_dismantling(true)
	mode.aim = _ground3(_gw(c, Vector2(7.6, 4.6)), 0.0)
	await _go(mid + Vector2(0, 4.0), 20.0)
	await _frames(8)
	await _save("build_take_down")
	mode.aim = null
	mode.set_dismantling(false)
	player.tools.select(0)


## A flat free place for a house of so many cells near the start.
func _build_spot(mode: BuildMode, wide: int = 3, deep: int = 2) -> Vector2i:
	var snap: BuildSnap = BuildSnap.new(main.base)
	var floor_def: BuildPieceDefinition = BuildPieceDefinition.by_id("floor_boards")
	var start: Vector3 = world.spawn_point()
	for n: int in 3000:
		var q: Vector2 = Vector2(start.x, start.z) + Vector2.from_angle(n * 2.4) * (12.0 + n * 0.1)
		var c: Vector2i = BaseBuilder.block_of(q)
		var good: bool = true
		for i: int in range(-1, wide + 1):
			for j: int in range(0, deep + 1):
				var p: Vector2 = BaseBuilder.block_middle(c + Vector2i(i, j))
				var f: Dictionary = snap.fit(floor_def, _ground3(p, 0.0), [], {}, 0, _ground3(p, 0.0))
				if not f["ok"] or absf((f["pos"] as Vector3).y - world.height_at(p.x, p.y)) > 0.45:
					good = false
					break
			if not good:
				break
		if good:  # and no crown over the roof: no trunk within a few metres of the walls
			var lo: Vector2 = Vector2(c) * BuildPieceDefinition.CELL - Vector2.ONE * 2.5
			var hi: Vector2 = lo + Vector2(wide, deep) * BuildPieceDefinition.CELL + Vector2.ONE * 5.0
			for o: Vector3 in world.scatter.obstacles:
				var og: Vector2 = BaseBuilder.to_grid(Vector2(o.x, o.y))
				if og.x > lo.x and og.x < hi.x and og.y > lo.y and og.y < hi.y and o.z > 0.25:
					good = false
					break
		if good:
			return c
	return BaseBuilder.block_of(Vector2(start.x, start.z))


func _nearest_obstacle(p: Vector2) -> Vector2:
	var best: Vector2 = p
	var bd: float = INF
	for o: Vector3 in world.scatter.obstacles:
		var d: float = Vector2(o.x, o.y).distance_to(p)
		if d < bd and d > 3.0 and d < 8.0 and o.z > 0.3 and absf(o.x - p.x) < 7.0 and o.y < p.y:
			bd = d
			best = Vector2(o.x, o.y)
	return best


## The 1.5 m grid with the hammer: a wattle house 4.5 x 3 m (a whole and a half floor, half walls, a ridge and a narrow
## ridge, peak gables, a half wall across it) and a board house 4.5 x 6 m (two slopes meeting, narrow slopes, gables).
func _build_grid() -> void:
	var mode: BuildMode = main.build_mode
	var base: BaseBuilder = main.base
	var c: Vector2i = _build_spot(mode)
	var mid: Vector2 = _gw(c, Vector2(6.0, 3.0))
	await _go(mid + Vector2(0, 4.0), 20.0)
	player.tools.select(player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	await _frames(10)
	var t: float = BaseBuilder.GRID_YAW
	await _put(mode, "floor_boards", _gw(c, Vector2(1.5, 1.5)))
	await _put(mode, "floor_boards_half", _gw(c, Vector2(3.75, 1.5)), 1)
	for w: Array in [["wall_wattle_door", Vector2(1.5, 2.8)], ["wall_wattle_half", Vector2(3.75, 2.8)], ["wall_wattle", Vector2(1.5, 0.2)], ["wall_wattle_half", Vector2(3.75, 0.2)],
			["wall_wattle", Vector2(0.2, 1.5)], ["wall_wattle_window", Vector2(4.3, 1.5)], ["wall_wattle_half", Vector2(3.02, 0.75)]]:
		await _put(mode, w[0], _gw(c, w[1]))
	await _put(mode, "ridge_thatch", _gw(c, Vector2(1.5, 1.5)))
	await _put(mode, "ridge_thatch_narrow", _gw(c, Vector2(3.75, 1.5)))
	await _put(mode, "gable_wattle_peak", _gw(c, Vector2(-0.2, 1.5)))
	await _put(mode, "gable_wattle_peak", _gw(c, Vector2(4.7, 1.5)))
	var o: float = 6.0
	for j: float in [1.5, 4.5]:
		await _put(mode, "floor_flagstone", _gw(c, Vector2(o + 1.5, j)))
		await _put(mode, "floor_flagstone_half", _gw(c, Vector2(o + 3.75, j)), 1)
		await _put(mode, "wall_boards", _gw(c, Vector2(o + 0.2, j)))
		await _put(mode, "wall_boards_window" if j < 3.0 else "wall_boards", _gw(c, Vector2(o + 4.3, j)))
	for w: Array in [["wall_boards_door", Vector2(o + 1.5, 5.8)], ["wall_boards_half", Vector2(o + 3.75, 5.8)], ["wall_boards_window", Vector2(o + 1.5, 0.2)], ["wall_boards_half", Vector2(o + 3.75, 0.2)]]:
		await _put(mode, w[0], _gw(c, w[1]))
	for r: Array in [[4.5, 0], [1.5, 2]]:
		await _put(mode, "roof_boards", _gw(c, Vector2(o + 1.5, r[0])), r[1])
		await _put(mode, "roof_boards_narrow", _gw(c, Vector2(o + 3.75, r[0])), r[1])
	for x: float in [o - 0.2, o + 4.7]:
		await _put(mode, "gable_boards", _gw(c, Vector2(x, 4.5)), 0, t + PI / 2.0)
		await _put(mode, "gable_boards", _gw(c, Vector2(x, 1.5)), 0, t - PI / 2.0)
	print("built on the 1.5 m grid: %d pieces" % base.pieces.size())
	main.build_menu.show_tab("Walls")
	mode.choose(BuildPieceDefinition.by_id("wall_boards_half"))
	mode.aim = _ground3(_gw(c, Vector2(o + 3.0, 7.6)), 0.0)
	await _frames(8)
	await _save("grid_hammer")
	mode.choose(null)
	mode.aim = null
	player.tools.select(0)
	await _frames(10)
	for v: Array in [["grid_houses", Vector2(6.0, 16.0), 5.0, Vector2(6.0, 3.0), 1.6], ["grid_wattle", Vector2(-4.0, 9.0), 2.6, Vector2(2.25, 1.5), 2.0],
			["grid_boards", Vector2(17.0, 9.0), 2.6, Vector2(o + 2.25, 3.0), 2.0], ["grid_boards_side", Vector2(15.0, -4.0), 3.0, Vector2(o + 2.25, 3.0), 2.0]]:
		var eye: Vector2 = _gw(c, v[1])
		var at: Vector2 = _gw(c, v[3])
		player.global_position = _ground3(eye + (eye - at).normalized() * 4.0, 0.3)
		await _frames(5)
		await _view(v[0], eye, v[2], _ground3(at, v[4]))
	player.global_position = _ground3(_gw(c, Vector2(2.6, 1.5)), 0.3)  # inside the wattle house: the roof goes, the half wall across shows
	await _frames(20)
	await _save("grid_inside")

## One piece through the hammer: chosen, aimed, turned (until it has `yaw`, if given) and placed.
func _put(mode: BuildMode, id: String, at: Vector2, turn: int = 0, yaw: Variant = null) -> void:
	var def: BuildPieceDefinition = BuildPieceDefinition.by_id(id)
	if def == null:
		push_warning("no piece " + id)
		return
	if mode.owned(def) == 0:
		if def.material != null:
			player.inventory.add(def.material, def.cost)
		else:
			player.inventory.add(def.item, 1)
	mode.choose(def)
	mode.aim = _ground3(at, 0.0)
	for t: int in 4:
		mode.turn = turn + t
		mode._refresh()
		if yaw == null or absf(angle_difference(float(mode.fit["yaw"]), float(yaw))) < 0.05:
			break
	if not mode.place():
		push_warning("could not place %s at %s: %s" % [id, at, mode.fit.get("why", "")])
	await _physics(2)


## A point given in metres from the corner of cell `c`, in the grid's frame, as a point of the world.
func _gw(c: Vector2i, v: Vector2) -> Vector2:
	return BaseBuilder.to_world(Vector2(c) * BuildPieceDefinition.CELL + v)


## The second set of building pieces (new shapes and materials, kit models only, not yet in the game): a hamlet put
## together from them in the world, for looking at before they get into the hammer.
var _kit_holder: Node3D
var _kit_origin: Vector2


func _build_kit() -> void:
	_kit_origin = _kit_spot(Vector2(24, 20))
	_kit_holder = Node3D.new()
	world.add_child(_kit_holder)
	_kit_clear(Vector2(-1, -1), Vector2(20, 17))
	_kit_clear(Vector2(-14, -14), Vector2(34, 42), true)
	var o: Vector2 = Vector2.ZERO
	# A: fieldstone cottage, 2 x 2, hipped slate roof of four outer corners, a turf porch over the door.
	var y: float = _kit_floor(o, Vector2i(2, 2), "build_floor_02")
	_kit_walls(o, y, Vector2i(2, 2), "build_wall_field_", {"s0": "03", "s1": "02", "e0": "02", "n1": "02"})
	_kit_hip(o, y + 3.0, "build_roof_slate_03")
	_kit("build_roof_turf_05", o + Vector2(1.5, 6.95), y + 2.4, 0.0)
	# B: long house of boards, 3 x 1, a ridge of shingles ending in a hip at both ends.
	o = Vector2(9, 0)
	y = _kit_floor(o, Vector2i(3, 1), "build_floor_01")
	_kit_walls(o, y, Vector2i(3, 1), "build_wall_boards_", {"s0": "02", "s1": "03", "s2": "02", "n1": "02", "e0": "02"})
	_kit("build_roofs_shingle_06", o + Vector2(7.5, 1.5), y + 3.0, 0.0)
	_kit("build_ridge_shingle_01", o + Vector2(4.5, 1.5), y + 3.0, 0.0)
	_kit("build_roofs_shingle_06", o + Vector2(1.5, 1.5), y + 3.0, PI)
	# C: a blackstone tower, two storeys, a pyramid of shingles.
	o = Vector2(0, 9)
	y = _kit_floor(o, Vector2i(1, 1), "build_floor_03")
	_kit_walls(o, y, Vector2i(1, 1), "build_wall_dark_", {"s0": "03", "e0": "02"})
	_kit_walls(o, y + 3.0, Vector2i(1, 1), "build_wall_dark_", {"s0": "02", "e0": "02", "w0": "02", "n0": "01"})
	_kit("build_roofs_shingle_07", o + Vector2(1.5, 1.5), y + 6.0, 0.0)
	# D: a wattle and daub hut under a thatched pyramid.
	o = Vector2(5, 9)
	y = _kit_floor(o, Vector2i(1, 1), "build_floor_01")
	_kit_walls(o, y, Vector2i(1, 1), "build_wall_wattle_", {"s0": "03", "e0": "02"})
	_kit("build_roofs_thatch_07", o + Vector2(1.5, 1.5), y + 3.0, 0.0)
	# E: a log house, 2 x 2, turf roof on two slopes, log gables at the ends.
	o = Vector2(11, 6)
	y = _kit_floor(o, Vector2i(2, 2), "build_floor_01")
	_kit_walls(o, y, Vector2i(2, 2), "build_wall_log_0", {"s0": "3", "s1": "2", "e1": "2"}, "1")
	for i: int in 2:
		_kit("build_roof_turf_01", o + Vector2(i * 3.0 + 1.5, 4.5), y + 3.0, 0.0)
		_kit("build_roof_turf_01", o + Vector2(i * 3.0 + 1.5, 1.5), y + 3.0, PI)
	for x: float in [0.0, 6.0]:
		_kit("build_gable_log_01", o + Vector2(x, 4.5), y + 3.0, PI / 2.0)
		_kit("build_gable_log_01", o + Vector2(x, 1.5), y + 3.0, -PI / 2.0)
	# A garden wall of half-height fieldstone and a living willow fence; half walls of timber by the tower.
	for i: int in 3:
		_kit("build_wall_field_06", Vector2(i * 3.0 + 1.5, 15.0), _kit_ground(Vector2(i * 3.0 + 1.5, 15.0)), 0.0)
		_kit("build_wall_willow_01", Vector2(9.0 + i * 3.0 + 1.5, 15.0), _kit_ground(Vector2(9.0 + i * 3.0 + 1.5, 15.0)), 0.0)
	_kit("build_wall_willow_04", Vector2(18.0, 13.5), _kit_ground(Vector2(18.0, 13.5)), PI / 2.0)
	_kit("build_half_timber_02", Vector2(3.75, 12.0), _kit_ground(Vector2(3.75, 12.0)), 0.0)
	_kit("build_half_stone_03", Vector2(4.5, 6.0 + 1.5), _kit_ground(Vector2(4.5, 7.5)), 0.0)
	var mid: Vector3 = _ground3(_kw(Vector2(9, 7.5)), 0.0)
	await _go(_kw(Vector2(9, 7.5)), 38.0)
	player.visible = false
	await _frames(30)
	await _save("kit_hamlet")
	player.visible = true
	await _view("kit_hamlet_low", _kw(Vector2(26, 26)), 7.0, mid)
	await _view("kit_hamlet_west", _kw(Vector2(-10, 24)), 6.0, mid)
	await _view("kit_cottage", _kw(Vector2(-8, 10)), 2.5, _ground3(_kw(Vector2(3, 3)), 2.5))
	await _view("kit_longhouse", _kw(Vector2(23, 5)), 3.0, _ground3(_kw(Vector2(13.5, 1.5)), 2.5))
	await _view("kit_tower_hut", _kw(Vector2(1, 24)), 4.0, _ground3(_kw(Vector2(4, 10.5)), 3.0))
	await _view("kit_log_turf", _kw(Vector2(25, 19)), 3.0, _ground3(_kw(Vector2(14, 9)), 2.5))
	await _view("kit_willow", _kw(Vector2(14, 21)), 1.8, _ground3(_kw(Vector2(13.5, 15)), 1.3))
	_kit_holder.queue_free()


## The gables of the new wall materials and the half pieces of the 1.5 m grid, in two houses 4.5 m long.
func _half_kit() -> void:
	_kit_origin = _kit_spot(Vector2(18, 13))
	_kit_holder = Node3D.new()
	world.add_child(_kit_holder)
	_kit_clear(Vector2(-1, -1), Vector2(16, 8))
	_kit_clear(Vector2(-14, -14), Vector2(30, 24), true)
	# A: wattle, 4.5 x 3, a thatched ridge and a narrow ridge, wattle peak gables at the ends.
	var y: float = _kit_floor(Vector2.ZERO, Vector2i(1, 1), "build_floor_01")
	_kit("build_halffloor_01", Vector2(3.75, 1.5), y, PI / 2.0)
	_kit("build_wall_wattle_03", Vector2(1.5, 3.0), y, 0.0)
	_kit("build_wall_wattle_05", Vector2(3.75, 3.0), y, 0.0)
	_kit("build_wall_wattle_01", Vector2(1.5, 0.0), y, PI)
	_kit("build_wall_wattle_05", Vector2(3.75, 0.0), y, PI)
	_kit("build_wall_wattle_02", Vector2(4.5, 1.5), y, PI / 2.0)
	_kit("build_wall_wattle_01", Vector2(0.0, 1.5), y, -PI / 2.0)
	_kit("build_ridge_thatch_01", Vector2(1.5, 1.5), y + 3.0, 0.0)
	_kit("build_halfroof_thatch_03", Vector2(3.75, 1.5), y + 3.0, 0.0)
	_kit("build_gable_wattle_02", Vector2(0.0, 1.5), y + 3.0, -PI / 2.0)
	_kit("build_gable_wattle_02", Vector2(4.5, 1.5), y + 3.0, PI / 2.0)
	# B: boards, 4.5 x 6, two slopes of boards meeting over the middle (a whole and a narrow one on each side), board gables at the ends.
	var o: Vector2 = Vector2(9, 0)
	y = _kit_floor(o, Vector2i(1, 2), "build_floor_02")
	for j: int in 2:
		_kit("build_halffloor_02", o + Vector2(3.75, j * 3.0 + 1.5), y, PI / 2.0)
		_kit("build_wall_boards_02" if j == 0 else "build_wall_boards_01", o + Vector2(4.5, j * 3.0 + 1.5), y, PI / 2.0)
		_kit("build_wall_boards_01", o + Vector2(0.0, j * 3.0 + 1.5), y, -PI / 2.0)
	_kit("build_wall_boards_03", o + Vector2(1.5, 6.0), y, 0.0)
	_kit("build_wall_boards_05", o + Vector2(3.75, 6.0), y, 0.0)
	_kit("build_wall_boards_02", o + Vector2(1.5, 0.0), y, PI)
	_kit("build_wall_boards_05", o + Vector2(3.75, 0.0), y, PI)
	for k: Array in [[4.5, 0.0], [1.5, PI]]:
		_kit("build_roof_boards_01", o + Vector2(1.5, k[0]), y + 3.0, k[1])
		_kit("build_halfroof_boards_01", o + Vector2(3.75, k[0]), y + 3.0, k[1])
	for x: float in [0.0, 4.5]:
		_kit("build_gable_boards_01", o + Vector2(x, 4.5), y + 3.0, PI / 2.0)
		_kit("build_gable_boards_01", o + Vector2(x, 1.5), y + 3.0, -PI / 2.0)
	var mid: Vector3 = _ground3(_kw(Vector2(7, 1.5)), 2.0)
	await _go(_kw(Vector2(7, 9)), 30.0)
	player.visible = false
	await _frames(30)
	await _save("half_kit")
	for v: Array in [["half_kit_front", Vector2(14, 14), 4.5, Vector2(7, 1.5), 2.0], ["half_kit_wattle", Vector2(9, 9), 3.0, Vector2(2.25, 1.5), 2.5],
			["half_kit_wattle_back", Vector2(-7, -9), 3.0, Vector2(2.25, 1.5), 2.5], ["half_kit_boards", Vector2(19, 11), 3.0, Vector2(11.25, 3.0), 2.5],
			["half_kit_boards_back", Vector2(18, -6), 3.5, Vector2(11.25, 3.0), 2.5]]:
		var eye: Vector2 = v[1]
		player.global_position = _ground3(_kw(eye + (eye - (v[3] as Vector2)).normalized() * 4.0), 0.3)  # behind the camera: nothing between them turns see-through
		await _frames(5)
		await _view(v[0], _kw(eye), v[2], _ground3(_kw(v[3]), v[4]))
	player.visible = true
	_kit_holder.queue_free()

## A point given in metres in the grid's frame from the hamlet's corner, in the world.
func _kw(g: Vector2) -> Vector2:
	return BaseBuilder.to_world(_kit_origin + g)


func _kit_ground(g: Vector2) -> float:
	var p: Vector2 = _kw(g)
	return world.height_at(p.x, p.y) - 0.05


func _kit(model: String, g: Vector2, y: float, yaw: float) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = world.scatter.kit_mesh(model)
	var p: Vector2 = _kw(g)
	_kit_holder.add_child(mi)
	mi.global_transform = Transform3D(Basis(Vector3.UP, yaw + BaseBuilder.GRID_YAW), Vector3(p.x, y, p.y))


## Floors over size cells from o; returns their height (over the highest ground under them).
func _kit_floor(o: Vector2, size: Vector2i, model: String) -> float:
	var y: float = -INF
	for i: int in size.x * 3 + 1:
		for j: int in size.y * 3 + 1:
			var p: Vector2 = _kw(o + Vector2(i, j))
			y = maxf(y, world.height_at(p.x, p.y))
	y += 0.06
	for i: int in size.x:
		for j: int in size.y:
			_kit(model, o + Vector2(i * 3.0 + 1.5, j * 3.0 + 1.5), y, 0.0)
	return y


## Walls round a block of cells: plain ("01") unless `kinds` names a side and place: s = +z (front), n = -z, e = +x, w = -x.
func _kit_walls(o: Vector2, y: float, size: Vector2i, family: String, kinds: Dictionary, plain: String = "01") -> void:
	for i: int in size.x:
		_kit(family + kinds.get("s%d" % i, plain), o + Vector2(i * 3.0 + 1.5, size.y * 3.0), y, 0.0)
		_kit(family + kinds.get("n%d" % i, plain), o + Vector2(i * 3.0 + 1.5, 0.0), y, PI)
	for j: int in size.y:
		_kit(family + kinds.get("e%d" % j, plain), o + Vector2(size.x * 3.0, j * 3.0 + 1.5), y, PI / 2.0)
		_kit(family + kinds.get("w%d" % j, plain), o + Vector2(0.0, j * 3.0 + 1.5), y, -PI / 2.0)


## A hipped roof over 2 x 2 cells: four outer corners, each turned so its top looks at the middle.
func _kit_hip(o: Vector2, y: float, model: String) -> void:
	for i: int in 2:
		for j: int in 2:
			var want: Vector2 = Vector2(1.0 - 2.0 * i, 1.0 - 2.0 * j)  # towards the middle, in the grid's frame
			var best: float = 0.0
			var bd: float = -INF
			for k: int in 4:
				var v: Vector3 = Basis(Vector3.UP, k * PI / 2.0) * Vector3(1, 0, -1)
				var d: float = Vector2(v.x, v.z).dot(want)
				if d > bd:
					bd = d
					best = k * PI / 2.0
			_kit(model, o + Vector2(i * 3.0 + 1.5, j * 3.0 + 1.5), y, best)


## A clearing for the hamlet: size metres (grid frame) without trees, the ground no more than a metre and a half uneven.
func _kit_spot(size: Vector2) -> Vector2:
	var start: Vector3 = world.spawn_point()
	for n: int in 4000:
		var q: Vector2 = Vector2(start.x, start.z) + Vector2.from_angle(n * 2.4) * (20.0 + n * 0.12)
		var g: Vector2 = BaseBuilder.to_grid(q)
		var lo: float = INF
		var hi: float = -INF
		var good: bool = true
		for i: int in 7:
			for j: int in 7:
				var p: Vector2 = BaseBuilder.to_world(g + Vector2(size.x * i / 6.0, size.y * j / 6.0))
				var h: float = world.height_at(p.x, p.y)
				lo = minf(lo, h)
				hi = maxf(hi, h)
				if world.terrain.brook_dist(p) < 4.0 or world.terrain.place_mask(p) > 0.15:
					good = false
		if not good or hi - lo > 2.0:
			continue
		if good:  # the trees round it are taken away for the pictures
			print("hamlet at ", BaseBuilder.to_world(g), " after ", n)
			return g
	print("hamlet: no clearing found")
	return BaseBuilder.to_grid(Vector2(start.x, start.z))


## Grass and stones under the hamlet go (only for the pictures).
func _kit_clear(lo: Vector2, hi: Vector2, trees_only: bool = false) -> void:
	for model: String in world.scatter.plants:
		if trees_only and not (world.scatter.kinds.get(model.substr(0, model.rfind("_")), "") in ["tree", "bush"]):
			continue
		for c: Vector2i in world.scatter.plants[model]:
			for i: int in world.scatter.count_in(model, c):
				var at: Vector3 = world.scatter.instance(model, c, i).origin
				var g: Vector2 = BaseBuilder.to_grid(Vector2(at.x, at.z)) - _kit_origin
				if g.x > lo.x and g.x < hi.x and g.y > lo.y and g.y < hi.y:
					world.scatter.hide_instance(model, c, i)


## The hero himself, close, by day on open ground: without armour from all sides and in motion, then in the first and
## third set of each line, in a robe alone, and in his window.
func _hero() -> void:
	var at: Vector2 = _open_side(player_ground(), 0.0)
	await _go(at, 14.0)
	main.enemies.process_mode = Node.PROCESS_MODE_DISABLED
	var away: Vector2 = -player.facing()  # towards the bare path: no grass before the camera
	player.face(away)
	await _physics(60)
	for v: Array in [["front", -24.0, 4.2, 0.95], ["side", 75.0, 4.2, 0.95], ["back", 158.0, 4.2, 0.95], ["close", -20.0, 2.1, 1.35], ["legs", -28.0, 2.1, 0.45]]:
		await _of_hero("hero_" + v[0], v[1], v[2], v[3])
	for step: Array in [["walk", 0.45], ["run", 1.0]]:
		await _go(at, 14.0)
		scripted.set_move_vector(Vector2(0.0, 1.0) * float(step[1]))
		await _physics(16)
		for k: int in 3:
			await _physics(5)
			await _of_hero("hero_%s_%d" % [step[0], k], -60.0, 4.8, 0.95, 1)
		scripted.set_move_vector(Vector2.ZERO)
		await _physics(30)
	for clip: Array in [["slash", 0.5, 12], ["roll", 0.64, 14], ["pick", 0.55, 16]]:
		await _go(at, 14.0)
		player.face(away)
		await _physics(30)
		player.play_action(StringName(clip[0]), clip[1])
		await _physics(clip[2])
		await _of_hero("hero_" + clip[0], 40.0, 4.8, 0.9, 1)
		await _physics(60)
	await _go(at, 14.0)
	player.face(away)
	await _frames(20)
	await _save("hero_as_played")
	for set_id: String in ["iron_armor", "guardian_iron", "scout_armor", "shadow_scout", "druid_armor", "ancient_druid"]:
		for id: String in HeroOutfit.SETS[set_id]:
			var item: ItemDefinition = ItemDefinition.by_id("%s_%s" % [set_id, id])
			player.equipment.remake(item.equipment.slot, item)
		await _physics(20)
		await _of_hero("hero_in_" + set_id, -24.0, 4.2, 0.95)
	for slot: String in ["head", "legs", "feet", "hands"]:  # a body armour only: the rest is his own
		player.equipment.unequip(slot)
	await _physics(20)
	await _of_hero("hero_in_robe_only", -24.0, 4.2, 0.95)
	player.equipment.unequip(ItemDefinition.by_id("ancient_druid_robe").equipment.slot)
	main.character_window.set_open(true)
	await _frames(40)
	await _save("hero_window")
	main.character_window.set_open(false)


## A picture of the hero from `yaw` degrees round his front, `far` metres away, looking at `height` over the ground.
func _of_hero(shot: String, yaw: float, far: float, height: float, wait: int = 14) -> void:
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	cam.far = 400.0
	add_child(cam)
	var to: Vector3 = player.global_position + Vector3(0, height, 0)
	var ahead: Vector2 = player.facing()
	var away: Vector3 = Vector3(ahead.x, 0.12, ahead.y).rotated(Vector3.UP, deg_to_rad(yaw)).normalized()
	cam.look_at_from_position(to + away * far, to)
	cam.make_current()
	main.get_node("HUD").visible = false
	await _frames(wait)
	await _save(shot)
	main.get_node("HUD").visible = true
	camera.make_current()
	cam.queue_free()
