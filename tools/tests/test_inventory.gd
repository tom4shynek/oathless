extends SceneTree
## Isolated inventory + tool tests (no level):
##   godot --headless --path . --script res://tools/tests/test_inventory.gd
## Exit code 0 = all passed.

const WOOD: ItemDefinition = preload("res://data/items/wood.tres")
const STONE: ItemDefinition = preload("res://data/items/stone.tres")
const SWORD: ItemDefinition = preload("res://data/items/short_sword.tres")
const AXE: ItemDefinition = preload("res://data/items/stone_axe.tres")
const PICKAXE: ItemDefinition = preload("res://data/items/stone_pickaxe.tres")
const PROP_SCENE: PackedScene = preload("res://scenes/world/prop.tscn")

var _passed: int = 0
var _failed: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("INVENTORY TEST")
	_test_stacking()
	_test_limits()
	_test_tool_belt()
	_test_tool_damage()
	await _test_full_inventory_pickup()
	print("INVENTORY TEST: %d passed, %d failed" % [_passed, _failed])
	quit(1 if _failed > 0 else 0)


func _inventory(slots: int) -> Inventory:
	var inv: Inventory = Inventory.new()
	inv.slot_count = slots
	root.add_child(inv)
	return inv


func _test_stacking() -> void:
	var inv: Inventory = _inventory(6)
	var changed: Array[int] = []
	inv.slot_changed.connect(func(i: int) -> void: changed.append(i))
	inv.add(WOOD, 3)
	inv.add(WOOD, 4)
	_check("same resource stacks in one slot", inv.get_slot(0).amount == 7 and inv.get_slot(1) == null)
	_check("slot_changed signals the slot", changed == [0, 0])
	inv.add(WOOD, 60)  # max_stack 50
	_check("full stack spills into the next slot", inv.get_slot(0).amount == 50 and inv.get_slot(1).amount == 17,
		"%d + %d" % [inv.get_slot(0).amount, inv.get_slot(1).amount])
	inv.add(STONE, 2)
	_check("other resource takes its own slot", inv.get_slot(2).item == STONE and inv.get_amount("stone") == 2)
	inv.add(AXE)
	inv.add(AXE)
	_check("tools don't stack", inv.get_slot(3).item == AXE and inv.get_slot(4).item == AXE
		and inv.get_slot(3).amount == 1)
	_check("remove takes from stacks and frees empty slots", inv.remove("wood", 20) and inv.get_amount("wood") == 47
		and inv.get_slot(1) == null, "wood %d" % inv.get_amount("wood"))
	inv.add(WOOD, 5)
	_check("new items top up existing stacks first", inv.get_slot(0).amount == 50 and inv.get_slot(1).amount == 2,
		"slot1 %s" % [inv.get_slot(1).amount if inv.get_slot(1) != null else 0])
	inv.queue_free()


func _test_limits() -> void:
	var inv: Inventory = _inventory(2)
	_check("inventory has a fixed number of slots", inv.size() == 2)
	var left: int = inv.add(STONE, 120)
	_check("add returns what didn't fit", left == 20 and inv.get_amount("stone") == 100, "left %d" % left)
	_check("full inventory refuses more", not inv.can_add(STONE) and not inv.can_add(WOOD))
	inv.remove("stone", 1)
	_check("room in a stack accepts the same item only", inv.can_add(STONE) and not inv.can_add(WOOD))
	inv.queue_free()


func _test_tool_belt() -> void:
	var inv: Inventory = _inventory(8)
	inv.add(SWORD)
	inv.add(AXE)
	var belt: ToolBelt = ToolBelt.new()
	belt.slots = [SWORD, PICKAXE, AXE]
	belt.inventory = inv
	var events: Array[int] = []
	belt.tool_changed.connect(func(i: int, _item: ItemDefinition) -> void: events.append(i))
	root.add_child(belt)
	_check("tool belt starts on slot 1", belt.selected == 0 and belt.selected_item() == SWORD)
	_check("selecting an owned tool works", belt.select(2) and belt.selected_item() == AXE and events == [0, 2])
	_check("a tool not in the inventory can't be selected", not belt.select(1) and belt.selected == 2)
	inv.add(PICKAXE)
	_check("…until the player has it", belt.select(1) and belt.selected_item() == PICKAXE)
	belt.queue_free()
	inv.queue_free()


func _test_tool_damage() -> void:
	var tree: HarvestableDefinition = load("res://data/harvestables/tree.tres")
	var rock: HarvestableDefinition = load("res://data/harvestables/rock.tres")
	var hits: Callable = func(item: ItemDefinition, h: HarvestableDefinition) -> int:
		return ceili(float(h.max_health) / float(item.weapon.damage_against(h.kind)))
	_check("axe fells a tree faster than the sword", hits.call(AXE, tree) < hits.call(SWORD, tree),
		"axe %d vs sword %d hits" % [hits.call(AXE, tree), hits.call(SWORD, tree)])
	_check("pickaxe breaks a rock faster than the sword", hits.call(PICKAXE, rock) < hits.call(SWORD, rock),
		"pickaxe %d vs sword %d hits" % [hits.call(PICKAXE, rock), hits.call(SWORD, rock)])
	_check("axe is poor at mining", hits.call(AXE, rock) > hits.call(PICKAXE, rock))
	_check("pickaxe is poor at chopping", hits.call(PICKAXE, tree) > hits.call(AXE, tree))
	_check("sword swings fastest (combat weapon)", SWORD.weapon.total_time() < AXE.weapon.total_time()
		and SWORD.weapon.total_time() < PICKAXE.weapon.total_time())
	# Through the real harvest path (Prop.receive_hit with the weapon in the HitInfo).
	var world: Node2D = Node2D.new()
	root.add_child(world)
	var prop: Prop = PROP_SCENE.instantiate() as Prop
	prop.definition = load("res://data/props/tree_oak_1.tres")
	world.add_child(prop)
	var hit: HitInfo = HitInfo.new(1, Vector2(0, 50))
	hit.weapon = AXE.weapon
	prop.receive_hit(hit)
	_check("an axe hit takes 3 from a tree", prop.harvest_health() == 2, "hp %d" % prop.harvest_health())
	prop.receive_hit(hit)
	_check("tree falls after 2 axe hits", not prop.is_harvestable())
	world.queue_free()


func _test_full_inventory_pickup() -> void:
	var world: Node2D = Node2D.new()
	root.add_child(world)
	var inv: Inventory = _inventory(1)
	inv.add(STONE, 50)  # the only slot is full
	var collector: PickupCollector = PickupCollector.new()
	collector.collision_layer = 0
	collector.collision_mask = 64
	collector.inventory = inv
	var shape: CollisionShape2D = CollisionShape2D.new()
	var circle: CircleShape2D = CircleShape2D.new()
	circle.radius = 96.0
	shape.shape = circle
	collector.add_child(shape)
	world.add_child(collector)
	var drops: Array[ResourceDrop] = DropSpawner.scatter(world, WOOD, 2, Vector2.ZERO)
	await _real_wait(1.2)
	_check("full inventory leaves drops on the ground", drops.all(func(d: Variant) -> bool: return is_instance_valid(d))
		and inv.get_amount("wood") == 0)
	inv.remove("stone", 50)
	await _real_wait(1.2)
	_check("drops are picked up once there is room", inv.get_amount("wood") == 2, "wood %d" % inv.get_amount("wood"))
	world.queue_free()
	inv.queue_free()


func _real_wait(seconds: float) -> void:
	var end: int = Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		await physics_frame


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
	else:
		_failed += 1
	print("  [%s] %s%s" % ["PASS" if ok else "FAIL", label, ("  (" + detail + ")") if detail != "" else ""])
