extends SceneTree
## Isolated tests of the 3D world and the walking player (no main scene):
##   godot --headless --path . --script res://tools/tests/test_world3d.gd
## Exit code 0 = all passed.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player3d/player_3d.tscn")

var _passed: int = 0
var _failed: int = 0
var _faced: Array[float] = [0.0]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("WORLD 3D TEST")
	var world: ForestWorld = ForestWorld.new()
	world.skip = "env,fx"
	root.add_child(world)
	_test_world(world)
	_test_expansion(world)
	await _test_player(world)
	await _test_gathering(world)
	await _test_combat(world)
	await _test_stronghold(world)
	await _test_maps(world)
	_test_brightwood(world)
	print("WORLD 3D TEST: %d passed, %d failed" % [_passed, _failed])
	quit(1 if _failed > 0 else 0)


func _test_world(world: ForestWorld) -> void:
	var sp: Vector3 = world.spawn_point()
	_check("spawn is walkable", world.is_walkable(sp.x, sp.z))
	_check("spawn sits on the ground", is_equal_approx(sp.y, world.height_at(sp.x, sp.z)))
	var pond: Vector2 = ForestTerrain.POND_C
	_check("pond centre is not walkable", not world.is_walkable(pond.x, pond.y))
	_check("map edge is not walkable", not world.is_walkable(ForestTerrain.HALF - 0.5, 0.0))
	var steep: int = 0
	for x: int in range(-70, 70, 2):
		for z: int in range(-70, 70, 2):
			if world.terrain.slope(x, z) > world.max_walk_slope:
				steep += 1
	_check("the cliffs block walking somewhere", steep > 0, "%d steep samples" % steep)
	_check("trees and rocks have collision", world.scatter.obstacles.size() > 300, str(world.scatter.obstacles.size()))
	_check("the forest has trees", world.scatter.trees.size() > 300, str(world.scatter.trees.size()))


## The bigger world: meadows and glades, the goblin encampment and its path.
func _test_expansion(world: ForestWorld) -> void:
	var t: ForestTerrain = world.terrain
	_check("the world is 240 m across", is_equal_approx(ForestTerrain.SIZE, 240.0) and t.heights.size() == ForestTerrain.RES * ForestTerrain.RES)
	var outer: int = 0
	for tr: Vector3 in world.scatter.trees:
		if maxf(absf(tr.x), absf(tr.y)) > 85.0:
			outer += 1
	_check("forest grows in the new outer ring", outer > 500, "%d trees beyond 85 m" % outer)
	_check("meadows + glades", t.openings.size() == ForestTerrain.MEADOWS.size() + ForestTerrain.GLADES, str(t.openings.size()))
	var open_ok: bool = true
	for m: Vector3 in ForestTerrain.MEADOWS:
		var inside: int = 0
		for tr: Vector3 in world.scatter.trees:
			if Vector2(tr.x, tr.y).distance_to(Vector2(m.x, m.y)) < m.z * 0.6:
				inside += 1
		open_ok = open_ok and inside <= 4
	_check("meadows are open (a few lone trees at most)", open_ok)
	var c: Vector2 = ForestTerrain.ENCAMP_C
	var counts: Dictionary = world.scatter.counts
	_check("encampment built from the goblin kit", world.scatter.sites.has("encampment")
		and counts.get("gob_palisade", 0) >= 25 and counts.get("gob_gate", 0) == 1 and counts.get("gob_longhut", 0) == 1
		and counts.get("gob_tower", 0) == 2 and counts.get("gob_tent", 0) >= 5 and counts.get("gob_totem", 0) == 2,
		"%d palisade, %d tents" % [counts.get("gob_palisade", 0), counts.get("gob_tent", 0)])
	var no_trees: bool = true
	for tr: Vector3 in world.scatter.trees:
		no_trees = no_trees and Vector2(tr.x, tr.y).distance_to(c) > ForestTerrain.ENCAMP_R - 1.0
	_check("no trees inside the palisade", no_trees)
	_check("a camp fire burns in the encampment", world.scatter.fire_spots.size() == 1)
	var gate: Vector2 = ForestTerrain.encamp_gate()
	var out: Vector2 = (gate - c).normalized()
	var clear: bool = true
	for k: int in 12:
		var q: Vector2 = gate + out * 5.0 - out * k
		for o: Vector3 in world.scatter.obstacles:
			if Vector2(o.x, o.y).distance_to(q) < o.z + 0.4:
				clear = false
	_check("the gate is open: a clear way in", clear)
	var walled: bool = true
	for k: int in 8:  # the palisade blocks everywhere else
		var a: float = out.angle() + PI * 0.25 + k * PI * 1.5 / 7.0
		var q: Vector2 = c + Vector2.from_angle(a) * ForestTerrain.ENCAMP_R
		var hit: bool = false
		for o: Vector3 in world.scatter.obstacles:
			if Vector2(o.x, o.y).distance_to(q) < o.z + 0.35:
				hit = true
		walled = walled and hit
	_check("the palisade blocks the way round the ring", walled)
	_check("the side path leads to the gate", world.terrain.path_dist(gate + out * 4.0) < 2.5)
	_check("encampment ground is level", absf(world.height_at(c.x, c.y) - world.height_at(gate.x, gate.y)) < 1.2)


func _test_player(world: ForestWorld) -> void:
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	var start: Vector3 = world.spawn_point()
	player.global_position = start
	scripted.set_move_vector(Vector2(0, -1))  # up on screen = north (-z)
	for i: int in 60:
		await physics_frame
	var moved: Vector3 = player.global_position - start
	_check("walks north when told", moved.z < -2.0 and absf(moved.x) < 1.0, str(moved))
	_check("speed is about max_speed", moved.length() < player.max_speed * 1.05, "%.2f m in 1 s" % moved.length())
	_check("stays on the terrain", absf(player.global_position.y - world.height_at(player.global_position.x, player.global_position.z)) < 0.01)
	# Walk at the pond: it must stop on the shore.
	var pond: Vector2 = ForestTerrain.POND_C
	player.global_position = Vector3(pond.x + ForestTerrain.POND_R.x + 4.0, 0.0, pond.y)
	scripted.set_move_vector(Vector2(-1, 0))
	for i: int in 240:
		await physics_frame
	var p: Vector3 = player.global_position
	_check("stops at the pond shore", world.is_walkable(p.x, p.z), str(p))
	# Walk into a tree trunk: collision holds it back.
	var tree: Vector3 = world.scatter.trees[0]
	for t: Vector3 in world.scatter.trees:
		if world.is_walkable(t.x + 3.0, t.y) and world.is_walkable(t.x, t.y):
			tree = t
			break
	player.global_position = Vector3(tree.x + 3.0, world.height_at(tree.x + 3.0, tree.y), tree.y)
	scripted.set_move_vector(Vector2(-1, 0))
	for i: int in 120:
		await physics_frame
	_check("a trunk blocks the way", player.global_position.x > tree.x + 0.2, "x %.2f vs trunk %.2f" % [player.global_position.x, tree.x])
	scripted.set_move_vector(Vector2.ZERO)
	player.queue_free()


## Tools, felling, mining, drops, pickup.
func _test_gathering(world: ForestWorld) -> void:
	var h: ForestHarvest = world.harvest
	var spilled: Array[int] = [0]
	h.harvested.connect(func(_t: Dictionary, _item: ItemDefinition, amount: int) -> void: spilled[0] += amount)
	_check("trees and rocks are harvestable", h.targets.size() > 400, str(h.targets.size()))
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	await physics_frame
	_check("starts with a sword, a wand, an axe and a pickaxe", player.inventory.has("short_sword")
		and player.inventory.has("storm_wand") and player.inventory.has("stone_axe") and player.inventory.has("stone_pickaxe"))
	_check("sword in hand at the start", player.tools.selected_item().id == "short_sword" and player.held_tool() != null)
	scripted.press(InputProvider.hotbar_action(2))
	await physics_frame
	await physics_frame
	_check("3 selects the axe", player.tools.selected_item().id == "stone_axe" and player.held_tool() != null)
	# Fell a tree.
	var tree: Dictionary = _reachable(world, "tree")
	_check("found a tree to fell", not tree.is_empty())
	if tree.is_empty():
		return
	var swings: int = await _work(world, player, scripted, tree)
	_check("the swing turns the player to the tree", _faced[0] > 0.9, "dot %.2f" % _faced[0])
	_check("the axe fells a tree in 3-5 swings", not tree["alive"] and swings >= 3 and swings <= 5, "%d swings" % swings)
	var o: int = tree["obstacle"]
	_check("a felled tree leaves only a stump to bump into",
		(world.obstacle_shapes[o].shape as CylinderShape3D).radius <= 0.41)
	for i: int in 150:  # the fall
		await physics_frame
	var drops: int = spilled[0]
	_check("wood drops out of the tree", drops >= 3 and drops <= 5, str(drops))
	await _collect_all(player)
	var wood: int = player.inventory.get_amount("wood")
	_check("walking over the drops puts the wood in the inventory", wood == drops and get_nodes_in_group(ResourceDrop3D.GROUP).is_empty(),
		"%d wood of %d" % [wood, drops])
	# Mine a rock with the pickaxe.
	scripted.press(InputProvider.hotbar_action(3))
	await physics_frame
	await physics_frame
	_check("4 selects the pickaxe", player.tools.selected_item().id == "stone_pickaxe" and player.held_tool() != null)
	var rock: Dictionary = _reachable(world, "rock")
	_check("found a rock to mine", not rock.is_empty())
	if rock.is_empty():
		return
	swings = await _work(world, player, scripted, rock)
	var def: HarvestableDefinition = rock["def"]
	_check("the pickaxe breaks a rock", not rock["alive"], "%d swings for %d hp" % [swings, def.max_health])
	for i: int in 60:
		await physics_frame
	drops = spilled[0] - drops
	await _collect_all(player)
	_check("stone goes into the inventory", drops >= def.drop_min and player.inventory.get_amount("stone") == drops,
		"%d stone of %d" % [player.inventory.get_amount("stone"), drops])
	var axe: WeaponDefinition = (load("res://data/items/stone_axe.tres") as ItemDefinition).weapon
	_check("the axe is poor at mining", axe.damage_against("rock") < axe.damage_against("tree"))
	player.queue_free()
	router.queue_free()


const ENEMY_SCENE: PackedScene = preload("res://scenes/enemies3d/enemy_3d.tscn")


func _test_combat(world: ForestWorld) -> void:
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		d.queue_free()
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	var sp: Vector3 = world.spawn_point()
	player.global_position = sp
	await physics_frame
	_check("the player has 20 health", player.health.current == 20 and player.health.max_health == 20)
	var warrior_def: EnemyDefinition = load("res://data/enemies/goblin_warrior.tres")
	var shaman_def: EnemyDefinition = load("res://data/enemies/goblin_shaman.tres")
	# A goblin warrior notices the player, runs up and hits.
	var w: Enemy3D = _spawn_enemy(world, warrior_def, player, sp + Vector3(7.0, 0.0, 0.0))
	await physics_frame
	_check("the goblin model and its animations load", w.find_child("AnimationPlayer", true, false) != null
		and (w.find_child("AnimationPlayer", true, false) as AnimationPlayer).has_animation("attack"))
	var t: int = 0
	while player.health.current == 20 and t < 600:
		await physics_frame
		t += 1
	_check("the warrior chases and hits the player", player.health.current == 20 - warrior_def.attack_damage_3d,
		"hp %d after %.1f s" % [player.health.current, t / 60.0])
	# The sword cuts it down; it drops coins.
	var coins: Array[int] = [0]
	w.died.connect(func(_e: Enemy3D) -> void: coins[0] = -1)
	var swings: int = 0
	while not w.is_dead() and swings < 10:
		scripted.press(InputProvider.ATTACK)
		swings += 1
		for i: int in 36:
			await physics_frame
	_check("the sword kills a warrior in 3 blows", w.is_dead() and swings == 3, "%d swings, hp %d" % [swings, w.health.current])
	for i: int in 50:
		await physics_frame
	var dropped: int = player.inventory.get_amount("coin")  # some fly straight in
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		if (d as ResourceDrop3D).item.id == "coin":
			dropped += (d as ResourceDrop3D).amount
	_check("a dead goblin drops coins", dropped >= warrior_def.drop_min and dropped <= warrior_def.drop_max, str(dropped))
	await _collect_all(player)
	_check("the coins go into the inventory", player.inventory.get_amount("coin") == dropped,
		"%d of %d" % [player.inventory.get_amount("coin"), dropped])
	_check("the dead goblin is no longer a target", Enemy3D.find_in_arc(self, Vector2(sp.x, sp.z), Vector2.ZERO, 30.0).is_empty())
	# A shaman keeps its distance and throws fireballs.
	player.global_position = sp
	player.health.reset()
	for i: int in 40:  # past the hit invulnerability
		await physics_frame
	var s: Enemy3D = _spawn_enemy(world, shaman_def, player, sp + Vector3(0.0, 0.0, -9.0))
	var booms: Array[int] = [0, 0]
	child_entered_tree_watch(booms)
	t = 0
	while player.health.current == 20 and t < 900:
		await physics_frame
		t += 1
	_check("the shaman casts a fireball", booms[0] > 0, "%d fireballs" % booms[0])
	_check("a fireball burns the player", player.health.current == 20 - shaman_def.attack_damage_3d,
		"hp %d after %.1f s" % [player.health.current, t / 60.0])
	var d2: float = Vector2(s.global_position.x, s.global_position.z).distance_to(Vector2(player.global_position.x, player.global_position.z))
	_check("the shaman fights from a distance", d2 >= shaman_def.keep_distance_3d - 1.0, "%.1f m" % d2)
	# Rush it: two cuts.
	swings = 0
	while not s.is_dead() and swings < 8:
		var sg: Vector2 = Vector2(s.global_position.x, s.global_position.z)
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		var at: Vector2 = sg + sg.direction_to(me) * 1.1
		player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
		scripted.press(InputProvider.ATTACK)
		swings += 1
		for i: int in 36:
			await physics_frame
	_check("the sword kills a shaman in 2 blows", s.is_dead() and swings == 2, "%d swings" % swings)
	# The storm wand: auto-targets the nearest goblin and throws lightning at it.
	player.global_position = sp
	player.health.reset()
	var far_w: Enemy3D = _spawn_enemy(world, warrior_def, player, sp + Vector3(-12.0, 0.0, 0.0))
	var near_w: Enemy3D = _spawn_enemy(world, warrior_def, player, sp + Vector3(9.0, 0.0, 0.0))
	await physics_frame
	await physics_frame
	_check("the sword marks no target", player.targeting.target == null and not near_w.is_targeted())
	scripted.press(InputProvider.hotbar_action(1))
	for i: int in 3:
		await physics_frame
	_check("2 selects the wand", player.tools.selected_item().id == "storm_wand" and player.held_tool() != null)
	_check("the wand marks the nearest goblin (outline, ring, health bar)", player.targeting.target == near_w
		and near_w.is_targeted() and not far_w.is_targeted() and (near_w.get_node("HealthBar") as Node3D).visible
		and (near_w.get_node("TargetRing") as Node3D).visible)
	var bolts: Array[int] = [0]
	player.gatherer.bolt_fired.connect(func(_b: LightningBolt3D) -> void: bolts[0] += 1)
	var hp0: int = near_w.health.current
	scripted.press(InputProvider.ATTACK)
	for i: int in 70:
		await physics_frame
	_check("a lightning bolt flies and hits the target", bolts[0] == 1 and near_w.health.current == hp0 - 3,
		"%d bolts, hp %d -> %d" % [bolts[0], hp0, near_w.health.current])
	var zaps: int = 1
	while not near_w.is_dead() and zaps < 8:
		scripted.press(InputProvider.ATTACK)
		zaps += 1
		for i: int in 45:
			await physics_frame
		player.health.reset()
	_check("the wand kills a warrior in 4 bolts", near_w.is_dead() and zaps == 4, "%d bolts" % zaps)
	for i: int in 3:
		await physics_frame
	_check("the dead one loses the mark, the next goblin is marked", not near_w.is_targeted()
		and player.targeting.target == far_w and far_w.is_targeted())
	scripted.press(InputProvider.hotbar_action(0))
	for i: int in 3:
		await physics_frame
	_check("back to the sword: the mark goes", player.targeting.target == null and not far_w.is_targeted())
	far_w.queue_free()
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		d.queue_free()
	# Falling and getting up.
	player.health.reset()
	for i: int in 40:
		await physics_frame
	player.receive_hit(HitInfo.new(99, Vector2(sp.x + 1.0, sp.z), 0.0, null))
	_check("at 0 health the player falls", player.is_dead() and player.health.current == 0)
	scripted.set_move_vector(Vector2(1, 0))
	var before: Vector3 = player.global_position
	for i: int in 30:
		await physics_frame
	_check("a fallen player can't move", player.global_position.distance_to(before) < 0.3)
	scripted.set_move_vector(Vector2.ZERO)
	player.revive(sp)
	_check("revive restores full health", not player.is_dead() and player.health.current == 20)
	# Health comes back out of combat.
	player.health.apply_hit(HitInfo.new(5, Vector2.ZERO, 0.0, null))
	for i: int in int((player.regen_delay + player.regen_interval * 2.0 + 0.5) * 60.0):
		await physics_frame
	_check("health regenerates out of combat", player.health.current >= 17 and player.health.current < 20, str(player.health.current))
	# Camps.
	var camps: EnemyCamps3D = EnemyCamps3D.new()
	camps.members = [warrior_def, warrior_def, shaman_def]
	root.add_child(camps)
	camps.setup(world, player)
	var far: bool = true
	for c: Vector2 in camps.camps:
		far = far and c.distance_to(Vector2(sp.x, sp.z)) >= camps.min_spawn_distance
	var home: Vector2 = world.scatter.sites["homestead"]
	var across: bool = false
	for c: Vector2 in camps.camps:
		across = across or (world.terrain.pond_dist(c) < 2.2 and (c - ForestTerrain.POND_C).dot(ForestTerrain.POND_C - home) > 0.0)
	_check("a goblin camp across the pond from the homestead", across)
	_check("goblin camps: 6+ camps away from the spawn, 3 goblins each", camps.camps.size() >= 6 and far
		and camps.enemies().size() == camps.camps.size() * 3, "%d camps, %d goblins" % [camps.camps.size(), camps.enemies().size()])
	await physics_frame
	var calm: bool = true
	for e: Enemy3D in camps.enemies():
		calm = calm and not e.is_hostile()
	_check("camp goblins leave a player at the spawn alone", calm)
	camps.queue_free()
	player.queue_free()
	router.queue_free()


## The encampment's bands and their chieftain.
func _test_stronghold(world: ForestWorld) -> void:
	var router: InputRouter = InputRouter.new()
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	player.global_position = world.spawn_point()
	var camps: EnemyCamps3D = EnemyCamps3D.new()
	var gw: EnemyDefinition = load("res://data/enemies/goblin_warrior.tres")
	var gs: EnemyDefinition = load("res://data/enemies/goblin_shaman.tres")
	var chief_def: EnemyDefinition = load("res://data/enemies/goblin_chief.tres")
	camps.members = [gw, gw, gs]
	camps.stronghold_members = [gw, gw, gs]
	camps.stronghold_boss = chief_def
	root.add_child(camps)
	camps.setup(world, player)
	var in_hold: int = 0
	var chief: Enemy3D = null
	for e: Enemy3D in camps.enemies():
		if camps.stronghold_camps.has(e.camp):
			in_hold += 1
			var p: Vector2 = Vector2(e.global_position.x, e.global_position.z)
			if p.distance_to(ForestTerrain.ENCAMP_C) > ForestTerrain.ENCAMP_R:
				in_hold -= 100
		if e.definition == chief_def:
			chief = e
	_check("encampment: 4 bands, 13 goblins inside the palisade", camps.stronghold_camps.size() == 4 and in_hold == 13, str(in_hold))
	_check("woodland camps spread over the bigger world", camps.camps.size() - camps.stronghold_camps.size() >= 9,
		str(camps.camps.size() - camps.stronghold_camps.size()))
	_check("the chieftain guards the encampment fire", chief != null and camps.stronghold_camps.has(chief.camp)
		and Vector2(chief.global_position.x, chief.global_position.z).distance_to(world.scatter.sites["encampment_fire"]) < 8.0)
	if chief != null:
		var model: Node3D = chief.get_node("Visual").get_child(0)
		_check("the chieftain is a big goblin", is_equal_approx(model.scale.x, 1.4) and chief.health.current == 34)
		var before: Vector3 = chief.global_position
		chief.receive_hit(HitInfo.new(1, Vector2(before.x - 1.0, before.z), 4.0, null))
		for i: int in 10:
			await physics_frame
		var moved: float = Vector2(chief.global_position.x - before.x, chief.global_position.z - before.z).length()
		_check("the chieftain shrugs off most knockback", moved < 0.9, "%.2f m" % moved)
	camps.queue_free()
	player.queue_free()
	router.queue_free()
	await process_frame


## Minimap, full map (M) and the map data they draw from.
func _test_maps(world: ForestWorld) -> void:
	var data: ForestMapData = world.map_data()
	var canopy: Image = data.canopy.get_image()
	var crowns: int = 0
	var roofs: int = 0
	for y: int in range(0, canopy.get_height(), 4):
		for x: int in range(0, canopy.get_width(), 4):
			var px: Color = canopy.get_pixel(x, y)
			crowns += 1 if px.r > 0.5 else 0
			roofs += 1 if px.g > 0.5 else 0
	_check("map: canopy has tree crowns and buildings", crowns > 300 and roofs > 3, "%d crowns, %d roofs" % [crowns, roofs])
	var ec: Vector2 = ForestTerrain.ENCAMP_C
	_check("map: place names", world.place_name(ec.x, ec.y) == "Goblin Encampment"
		and world.place_name(ForestTerrain.POND_C.x, ForestTerrain.POND_C.y) == "Still Pond"
		and world.place_name(ForestTerrain.MEADOWS[0].x, ForestTerrain.MEADOWS[0].y) == "Meadow")
	var router: InputRouter = InputRouter.new()
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	player.global_position = Vector3(ec.x, world.height_at(ec.x, ec.y), ec.y)
	var hud: CanvasLayer = CanvasLayer.new()
	root.add_child(hud)
	var mini: Minimap = Minimap.new()
	hud.add_child(mini)
	mini.setup(world, player, null)
	for i: int in 40:
		await process_frame
	_check("minimap follows the player", mini.view.view_center.distance_to(ec) < 0.5)
	_check("minimap names the place", mini.place_text() == "Goblin Encampment", mini.place_text())
	var v: MapView = mini.view
	var wp: Vector2 = ec + Vector2(7, -3)
	_check("map view: world <-> screen", v.local_to_world(v.world_to_local(wp)).distance_to(wp) < 0.01
		and v.world_to_local(ec).distance_to(v.size * 0.5) < 0.5)
	var wm: WorldMap = WorldMap.new()
	root.add_child(wm)
	wm.setup(world, player, null)
	_check("M is bound to the map", InputMap.has_action(WorldMap.ACTION))
	var key: InputEventKey = InputEventKey.new()
	key.physical_keycode = KEY_M
	key.pressed = true
	_check("the M key toggles the map", key.is_action_pressed(WorldMap.ACTION))
	wm.toggle()
	await process_frame
	_check("map open: game paused, whole world shown", wm.is_open and paused and is_equal_approx(wm.view.view_size, ForestTerrain.SIZE))
	wm.toggle()
	await process_frame
	_check("map closed: game runs again", not wm.is_open and not paused)
	wm.queue_free()
	hud.queue_free()
	player.queue_free()
	router.queue_free()
	await process_frame


func child_entered_tree_watch(booms: Array[int]) -> void:
	root.child_entered_tree.connect(func(n: Node) -> void:
		if n is Fireball3D:
			booms[0] += 1)


func _spawn_enemy(world: ForestWorld, def: EnemyDefinition, player: Player3D, at: Vector3) -> Enemy3D:
	var e: Enemy3D = ENEMY_SCENE.instantiate() as Enemy3D
	e.definition = def
	e.world = world
	e.target = player
	root.add_child(e)
	e.global_position = Vector3(at.x, world.height_at(at.x, at.z), at.z)
	e.home = e.global_position
	return e


## A living target of this kind with walkable ground beside it (near the spawn first).
func _reachable(world: ForestWorld, kind: String) -> Dictionary:
	var sp: Vector3 = world.spawn_point()
	var best: Dictionary = {}
	var bd: float = INF
	for t: Dictionary in world.harvest.targets:
		if not t["alive"] or (t["def"] as HarvestableDefinition).kind != kind:
			continue
		var p: Vector2 = t["pos"]
		var d: float = p.distance_to(Vector2(sp.x, sp.z))
		if d < bd and world.is_walkable(p.x + float(t["radius"]) + 1.0, p.y):
			best = t
			bd = d
	return best


## Stands beside the target and swings until it is gone. Returns the swings used.
func _work(world: ForestWorld, player: Player3D, scripted: ScriptedInputProvider, t: Dictionary) -> int:
	var p: Vector2 = t["pos"]
	var x: float = p.x + float(t["radius"]) + 0.9
	player.global_position = Vector3(x, world.height_at(x, p.y), p.y)
	var swings: int = 0
	while t["alive"] and swings < 12:
		scripted.press(InputProvider.ATTACK)
		swings += 1
		for i: int in 60:
			await physics_frame
			if i == 22 and swings == 1:
				var to: Vector2 = (p - Vector2(player.global_position.x, player.global_position.z)).normalized()
				_faced[0] = player.facing().dot(to)
	return swings


## Walks the player onto every drop lying around.
func _collect_all(player: Player3D) -> void:
	for k: int in 3:
		for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
			if not is_instance_valid(d) or d.is_queued_for_deletion():
				continue
			var drop: Node3D = d as Node3D
			player.global_position = Vector3(drop.global_position.x, drop.global_position.y, drop.global_position.z)
			for i: int in 40:
				await physics_frame


## The Brightwood copy: same terrain, its own kit; both kits build the same
## homesteads and ruins.
func _test_brightwood(wild: ForestWorld) -> void:
	_check("default kit is wildwood", wild.kit == "wildwood")
	var wc: Dictionary = wild.scatter.counts
	_check("wildwood: homesteads and ruins built", wc.get("hut", 0) == 2 and wc.get("ruin_wall", 0) >= 4
		and wc.get("standing_stone", 0) >= 6, "%d huts, %d walls" % [wc.get("hut", 0), wc.get("ruin_wall", 0)])
	_check("wildwood: no painterly extras", not wc.has("paving"))
	var wild_ok: bool = true
	for fam: String in wc:
		if not wild.scatter.families.has(fam):
			wild_ok = false
	_check("wildwood: every placed family exists in the kit", wild_ok)
	var t: ForestTerrain = ForestTerrain.new(4242)
	var s: ForestScatter = ForestScatter.new(t, 4242, ForestWorld.KITS["brightwood"][0])
	s.run()
	_check("brightwood: homesteads built (+ the encampment's hut)", s.counts.get("hut", 0) == 3, str(s.counts.get("hut", 0)))
	_check("brightwood: encampment ring of fences without goblin pieces", s.sites.has("encampment")
		and s.counts.get("fence", 0) >= 30 and not s.counts.has("gob_palisade"), str(s.counts.get("fence", 0)))
	_check("brightwood: ruins and stone ring", s.counts.get("ruin_wall", 0) >= 4 and s.counts.get("standing_stone", 0) >= 6,
		"%d walls, %d stones" % [s.counts.get("ruin_wall", 0), s.counts.get("standing_stone", 0)])
	_check("brightwood: tree count close to wildwood's", absf(s.trees.size() - wild.scatter.trees.size()) < wild.scatter.trees.size() * 0.1,
		"%d vs %d" % [s.trees.size(), wild.scatter.trees.size()])
	var models_ok: bool = true
	for fam: String in s.counts:
		if not s.families.has(fam):
			models_ok = false
	_check("brightwood: every placed family exists in the kit", models_ok)


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
	else:
		_failed += 1
	print("  [%s] %s%s" % ["PASS" if ok else "FAIL", label, ("  (" + detail + ")") if detail != "" else ""])
