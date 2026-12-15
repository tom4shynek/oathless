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
	await _test_player(world)
	await _test_gathering(world)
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
	_check("starts with an axe and a pickaxe", player.inventory.has("stone_axe") and player.inventory.has("stone_pickaxe"))
	_check("axe in hand", player.tools.selected_item().id == "stone_axe" and player.held_tool() != null)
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
	scripted.press(InputProvider.hotbar_action(1))
	await physics_frame
	await physics_frame
	_check("2 selects the pickaxe", player.tools.selected_item().id == "stone_pickaxe" and player.held_tool() != null)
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
	_check("brightwood: homesteads built", s.counts.get("hut", 0) == 2, str(s.counts.get("hut", 0)))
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
