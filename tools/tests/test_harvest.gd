extends SceneTree
## Isolated harvesting tests (no level, no player scene):
##   godot --headless --path . --script res://tools/tests/test_harvest.gd
## Covers ResourceStorage, Harvestable damage, Prop harvesting (trees, rocks),
## drops and pickup. Exit code 0 = all passed.

const PROP_SCENE: PackedScene = preload("res://scenes/world/prop.tscn")
const WOOD: ItemDefinition = preload("res://data/items/wood.tres")
const STONE: ItemDefinition = preload("res://data/items/stone.tres")
const ATTACK_MASK: int = 48  # enemy_hurtbox + harvestable, as PlayerCombat

var _passed: int = 0
var _failed: int = 0
var _world: Node2D


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("HARVEST TEST")
	_world = Node2D.new()
	root.add_child(_world)
	_test_storage()
	_test_damage_multiplier()
	await _test_tree()
	await _test_rock()
	await _test_independent_props()
	print("HARVEST TEST: %d passed, %d failed" % [_passed, _failed])
	quit(1 if _failed > 0 else 0)


func _test_storage() -> void:
	var s: ResourceStorage = ResourceStorage.new()
	root.add_child(s)
	var seen: Array = []
	s.item_added.connect(func(item: ItemDefinition, amount: int, total: int) -> void: seen.append([item.id, amount, total]))
	s.add(WOOD, 3)
	s.add(WOOD, 2)
	s.add(STONE)
	_check("storage counts per item", s.get_amount("wood") == 5 and s.get_amount("stone") == 1)
	_check("storage signals each addition with the new total", seen == [["wood", 3, 3], ["wood", 2, 5], ["stone", 1, 1]])
	_check("remove fails when there is not enough", not s.remove("stone", 2) and s.get_amount("stone") == 1)
	_check("remove takes the amount", s.remove("wood", 4) and s.get_amount("wood") == 1)
	_check("unknown item is 0", s.get_amount("iron_ore") == 0)
	s.queue_free()


func _test_damage_multiplier() -> void:
	var def: HarvestableDefinition = HarvestableDefinition.new()
	def.max_health = 6
	def.damage_multiplier = 2.0
	var h: Harvestable = Harvestable.new()
	root.add_child(h)
	h.setup(def)
	h.take_hit(HitInfo.new(1))
	_check("damage multiplier scales hits", h.health.current == 4, "hp %d" % h.health.current)
	def.damage_multiplier = 0.1
	h.take_hit(HitInfo.new(1))
	_check("every hit does at least 1 damage", h.health.current == 3)
	def.harvestable = false
	_check("non-harvestable ignores hits", not h.take_hit(HitInfo.new(1)) and h.health.current == 3)
	h.queue_free()


func _test_tree() -> void:
	var tree: Prop = _spawn_prop("tree_oak_1", Vector2(0, 0))
	await physics_frame
	await physics_frame
	var hits: int = tree.definition.harvest.max_health
	_check("trees are harvestable", tree.is_harvestable() and hits == 5, "%d hits" % hits)
	var targets: Array[Node] = _swing(Vector2(0, 60), Vector2.UP)
	_check("a swing finds the tree once", targets.count(tree) == 1, "%d targets" % targets.size())
	_check("a swing facing away misses the tree", not _swing(Vector2(0, 70), Vector2.DOWN).has(tree))
	_check("a swing out of reach misses the tree", not _swing(Vector2(0, 220), Vector2.UP).has(tree))
	var harvested: Array[int] = [0]
	tree.harvested.connect(func(_p: Prop, _h: HarvestableDefinition) -> void: harvested[0] += 1)
	for i: int in hits - 1:
		_hit(tree)
	_check("each hit reduces the tree's health", tree.harvest_health() == 1, "hp %d" % tree.harvest_health())
	_check("tree still standing before the last hit", harvested[0] == 0 and _drops().is_empty())
	_hit(tree)
	var drops: Array[ResourceDrop] = _drops()
	_check("tree breaks after enough hits", harvested[0] == 1)
	_check("tree drops 2-4 wood", drops.size() >= 2 and drops.size() <= 4 and drops.all(
		func(d: ResourceDrop) -> bool: return d.item == WOOD), "%d drops" % drops.size())
	_check("tree leaves a non-harvestable stump", is_instance_valid(tree) and tree.definition.display_name.begins_with("Stump")
		and not tree.is_harvestable(), tree.definition.display_name)
	_check("stump ignores further hits", not _hit(tree) and _drops().size() == drops.size())
	await _real_wait(0.6)
	var spread: float = 0.0
	for d: ResourceDrop in drops:
		spread = maxf(spread, d.global_position.distance_to(tree.global_position))
	_check("drops land around the tree", spread > 20.0 and spread < 140.0, "max %.0f px" % spread)
	_check("drops don't sit on one spot", drops.size() < 2 or drops[0].global_position.distance_to(drops[1].global_position) > 8.0)
	var stored: int = await _collect_all(drops, tree.global_position)
	_check("collecting puts all wood into storage", stored == drops.size(), "%d stored" % stored)
	_check("collected drops are removed", drops.all(func(d: Variant) -> bool: return not is_instance_valid(d)) and _drops().is_empty())
	tree.queue_free()


func _test_rock() -> void:
	var rock: Prop = _spawn_prop("rock_a_1", Vector2(600, 0))
	await physics_frame
	await physics_frame
	var hits: int = rock.definition.harvest.max_health
	_check("rocks have their own health", rock.is_harvestable() and hits == 8, "%d hits" % hits)
	for i: int in hits:
		_hit(rock)
	var drops: Array[ResourceDrop] = _drops()
	_check("rock drops 2-3 stone", drops.size() >= 2 and drops.size() <= 3 and drops.all(
		func(d: ResourceDrop) -> bool: return d.item == STONE), "%d drops" % drops.size())
	await process_frame
	_check("rock disappears (no leftover)", not is_instance_valid(rock))
	await _real_wait(0.6)
	var stored: int = await _collect_all(drops, Vector2(600, 0), "stone")
	_check("stone is collected into storage", stored == drops.size(), "%d stored" % stored)


func _test_independent_props() -> void:
	var a: Prop = _spawn_prop("tree_pine_1", Vector2(0, 600))
	var b: Prop = _spawn_prop("tree_pine_1", Vector2(500, 600))
	await physics_frame
	_hit(a)
	_hit(a)
	_check("same-type props keep their own health", a.harvest_health() == 3 and b.harvest_health() == 5,
		"a %d, b %d" % [a.harvest_health(), b.harvest_health()])
	_check("shared definition is not modified", a.definition.harvest.max_health == 5)
	a.queue_free()
	b.queue_free()
	for d: ResourceDrop in _drops():
		d.queue_free()


# ------------------------------------------------------------------ helpers

func _spawn_prop(id: String, at: Vector2) -> Prop:
	var prop: Prop = PROP_SCENE.instantiate() as Prop
	prop.definition = load("res://data/props/%s.tres" % id) as PropDefinition
	prop.position = at
	_world.add_child(prop)
	return prop


func _swing(origin: Vector2, facing: Vector2) -> Array[Node]:
	var space: PhysicsDirectSpaceState2D = _world.get_world_2d().direct_space_state
	return MeleeQuery.find_targets(space, origin, facing, 84.0, 130.0, ATTACK_MASK)


func _hit(prop: Prop) -> bool:
	return prop.receive_hit(HitInfo.new(1, prop.global_position + Vector2(-40, 30), 0.0, null))


func _drops() -> Array[ResourceDrop]:
	var out: Array[ResourceDrop] = []
	for child: Node in _world.get_children():
		if child is ResourceDrop and not child.is_queued_for_deletion():
			out.append(child as ResourceDrop)
	return out


## Puts a PickupCollector next to the drops and waits until it has them all.
func _collect_all(drops: Array[ResourceDrop], at: Vector2, item_id: String = "wood") -> int:
	if drops.is_empty():
		return 0
	var storage: ResourceStorage = ResourceStorage.new()
	root.add_child(storage)
	var collector: PickupCollector = PickupCollector.new()
	collector.collision_layer = 0
	collector.collision_mask = 64
	collector.storage = storage
	var shape: CollisionShape2D = CollisionShape2D.new()
	var circle: CircleShape2D = CircleShape2D.new()
	circle.radius = 96.0
	shape.shape = circle
	collector.add_child(shape)
	_world.add_child(collector)
	collector.global_position = at
	var end: int = Time.get_ticks_msec() + 3000
	while Time.get_ticks_msec() < end and storage.get_amount(item_id) < drops.size():
		await physics_frame
	var total: int = storage.get_amount(item_id)
	await process_frame
	collector.queue_free()
	storage.queue_free()
	return total


func _real_wait(seconds: float) -> void:
	var end: int = Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		await process_frame


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
	else:
		_failed += 1
	print("  [%s] %s%s" % ["PASS" if ok else "FAIL", label, ("  (" + detail + ")") if detail != "" else ""])
