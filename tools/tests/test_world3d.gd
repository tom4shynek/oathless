extends SceneTree
## Isolated tests of the 3D world and the walking player (no main scene):
##   godot --headless --path . --script res://tools/tests/test_world3d.gd
## Exit code 0 = all passed.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player3d/player_3d.tscn")

var _passed: int = 0
var _failed: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("WORLD 3D TEST")
	var world: ForestWorld = ForestWorld.new()
	world.skip = "env,fx"
	root.add_child(world)
	_test_world(world)
	await _test_player(world)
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
