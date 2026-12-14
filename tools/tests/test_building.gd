extends SceneTree
## Isolated crafting + building tests (no level):
##   godot --headless --path . --script res://tools/tests/test_building.gd
## Exit code 0 = all passed.

const WOOD: ItemDefinition = preload("res://data/items/wood.tres")
const STONE: ItemDefinition = preload("res://data/items/stone.tres")
const FLOOR_ITEM: ItemDefinition = preload("res://data/items/wooden_floor.tres")
const WALL_ITEM: ItemDefinition = preload("res://data/items/wooden_wall.tres")
const DOORWAY_ITEM: ItemDefinition = preload("res://data/items/wooden_wall_doorway.tres")
const DOOR_ITEM: ItemDefinition = preload("res://data/items/wooden_door.tres")
const ROOF_ITEM: ItemDefinition = preload("res://data/items/wooden_roof.tres")
const STAIRS_ITEM: ItemDefinition = preload("res://data/items/wooden_stairs.tres")
const TABLE_SCENE: PackedScene = preload("res://scenes/crafting/crafting_table.tscn")
const PROP_SCENE: PackedScene = preload("res://scenes/world/prop.tscn")
const ROCK: PropDefinition = preload("res://data/props/rock_a_1.tres")
const BUSH: PropDefinition = preload("res://data/props/bush_leafy_1.tres")

const COSTS: Dictionary = {
	"wooden_floor": 10, "wooden_wall": 10, "wooden_wall_doorway": 10, "wooden_wall_window": 10,
	"wooden_door": 8, "wooden_roof": 12, "wooden_stairs": 12,
}

var _passed: int = 0
var _failed: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("BUILDING TEST")
	_test_recipes()
	_test_crafting()
	await _test_grid_rules()
	await _test_builder()
	await _test_pick_up()
	await _test_offset_level()
	print("BUILDING TEST: %d passed, %d failed" % [_passed, _failed])
	quit(1 if _failed > 0 else 0)


func _inventory(slots: int) -> Inventory:
	var inv: Inventory = Inventory.new()
	inv.slot_count = slots
	root.add_child(inv)
	return inv


func _test_recipes() -> void:
	var table: CraftingStation = TABLE_SCENE.instantiate() as CraftingStation
	_check("crafting table offers the 7 building recipes", table.recipes.size() == 7, str(table.recipes.size()))
	var costs_ok: bool = true
	for recipe: RecipeDefinition in table.recipes:
		var cost: int = recipe.ingredients[0].amount if recipe.ingredients.size() == 1 else -1
		if recipe.ingredients[0].item != WOOD or COSTS.get(recipe.result.id, -2) != cost:
			costs_ok = false
			print("  bad recipe ", recipe.id, " ", cost)
	_check("recipe costs match the spec (wood)", costs_ok)
	var results_ok: bool = true
	for recipe: RecipeDefinition in table.recipes:
		var item: ItemDefinition = recipe.result
		if item.build_piece == null or item.max_stack < 10 or BuildArt.rotation_count(item.build_piece.art_id) == 0:
			results_ok = false
	_check("results are stackable items that place a piece with art", results_ok)
	table.free()


func _recipe(item: ItemDefinition) -> RecipeDefinition:
	var table: CraftingStation = TABLE_SCENE.instantiate() as CraftingStation
	var found: RecipeDefinition = null
	for recipe: RecipeDefinition in table.recipes:
		if recipe.result == item:
			found = recipe
	table.free()
	return found


func _test_crafting() -> void:
	var inv: Inventory = _inventory(4)
	var floor_recipe: RecipeDefinition = _recipe(FLOOR_ITEM)
	inv.add(WOOD, 25)
	_check("enough wood -> can craft", Crafting.can_craft(floor_recipe, inv))
	_check("craft takes 10 wood, gives 1 floor", Crafting.craft(floor_recipe, inv)
		and inv.get_amount("wood") == 15 and inv.get_amount("wooden_floor") == 1)
	Crafting.craft(floor_recipe, inv)
	_check("crafted pieces stack", inv.get_amount("wooden_floor") == 2 and inv.get_slot(1).amount == 2)
	_check("not enough wood -> can't craft", not Crafting.can_craft(floor_recipe, inv))
	var missing: Array[ItemAmount] = Crafting.missing(floor_recipe, inv)
	_check("missing lists what's short", missing.size() == 1 and missing[0].amount == 5, str(missing.size()))
	_check("failed craft changes nothing", not Crafting.craft(floor_recipe, inv) and inv.get_amount("wood") == 5
		and inv.get_amount("wooden_floor") == 2)
	# Full inventory: wood + floors + 2 stone slots; a wall needs a new slot.
	inv.add(WOOD, 50)
	inv.add(STONE, 100)
	var wall_recipe: RecipeDefinition = _recipe(WALL_ITEM)
	_check("no room for the result -> can't craft", not Crafting.has_room(wall_recipe, inv)
		and not Crafting.craft(wall_recipe, inv) and inv.get_amount("wood") == 55)
	inv.queue_free()


func _grid() -> BuildingGrid:
	var grid: BuildingGrid = BuildingGrid.new()
	root.add_child(grid)
	return grid


func _place(grid: BuildingGrid, item: ItemDefinition, world: Vector2, rotation: int = 0) -> BuildPlacement:
	var p: BuildPlacement = grid.validate(grid.snap(item.build_piece, world, rotation), world, 2000.0)
	if p.valid:
		grid.place(p)
	return p


func _test_grid_rules() -> void:
	var grid: BuildingGrid = _grid()
	var s: Vector2 = grid.cell_size
	var c0: Vector2 = grid.cell_center(Vector2i(10, 10))
	await physics_frame
	var wall_alone: BuildPlacement = _place(grid, WALL_ITEM, c0 + Vector2(s.x * 0.5, 0.0))
	_check("wall needs a floor", not wall_alone.valid, wall_alone.reason)
	var roof_alone: BuildPlacement = _place(grid, ROOF_ITEM, c0)
	_check("roof needs a floor", not roof_alone.valid)
	_check("floor on free ground is valid", _place(grid, FLOOR_ITEM, c0 + Vector2(20, -10)).valid)
	_check("floor snaps to the cell centre", grid.piece_in_cell(Vector2i(10, 10), "ground").position == c0)
	_check("second floor on the same cell is refused", not _place(grid, FLOOR_ITEM, c0).valid)
	_check("floor next to a floor", _place(grid, FLOOR_ITEM, c0 + Vector2(s.x, 0.0)).valid)
	var wall: BuildPlacement = _place(grid, WALL_ITEM, c0 + Vector2(-s.x * 0.45, 10.0), 2)
	_check("wall on the west edge of the floor", wall.valid and wall.edge == Vector3i(10, 10, 0), str(wall.edge))
	_check("wall origin sits on the edge", absf(wall.position.x - 10.0 * s.x) < 12.0, str(wall.position))
	var north: BuildPlacement = _place(grid, WALL_ITEM, c0 + Vector2(0.0, -s.y * 0.4), 1)
	_check("R turns the wall onto a north edge", north.valid and north.edge == Vector3i(10, 10, 1), str(north.edge))
	_check("same edge twice is refused", not _place(grid, WALL_ITEM, c0 + Vector2(-s.x * 0.5, 0.0), 2).valid)
	var door_no_opening: BuildPlacement = _place(grid, DOOR_ITEM, c0 + Vector2(-s.x * 0.5, 0.0), 2)
	_check("door needs a door opening", not door_no_opening.valid, door_no_opening.reason)
	var doorway: BuildPlacement = _place(grid, DOORWAY_ITEM, c0 + Vector2(0.0, s.y * 0.5), 3)
	_check("doorway wall on the south edge", doorway.valid and doorway.edge == Vector3i(10, 11, 1))
	var door: BuildPlacement = _place(grid, DOOR_ITEM, c0 + Vector2(0.0, s.y * 0.5), 3)
	_check("door fits into the doorway", door.valid, door.reason)
	_check("door snaps onto the doorway", door.position == doorway.position)
	_check("second door refused", not _place(grid, DOOR_ITEM, c0 + Vector2(0.0, s.y * 0.5), 3).valid)
	var roof: BuildPlacement = _place(grid, ROOF_ITEM, c0)
	_check("roof over a walled floor", roof.valid, roof.reason)
	_check("roof next to a roof", _place(grid, ROOF_ITEM, c0 + Vector2(s.x, 0.0)).valid)
	var east_cell: Vector2 = grid.cell_center(Vector2i(12, 10))
	var stairs_wrong: BuildPlacement = _place(grid, STAIRS_ITEM, east_cell, 0)
	_check("stairs facing away from the floor are refused", not stairs_wrong.valid, stairs_wrong.reason)
	var stairs: BuildPlacement = _place(grid, STAIRS_ITEM, east_cell, 2)
	_check("stairs leading onto the floor", stairs.valid, stairs.reason)
	_check("range limit", not grid.validate(grid.snap(FLOOR_ITEM.build_piece, c0 + Vector2(0, -s.y * 3), 0),
		c0 + Vector2(2000, 0), 500.0).valid)
	grid.bounds = Rect2(0, 0, 3000, 3000)
	var outside: BuildPlacement = grid.validate(grid.snap(FLOOR_ITEM.build_piece, Vector2(-50, 50), 0), Vector2(-50, 50), 2000.0)
	_check("outside world bounds refused", not outside.valid, outside.reason)
	# Obstacles: a rock blocks a floor.
	var rock: Node2D = PROP_SCENE.instantiate() as Node2D
	rock.set("definition", ROCK)
	var rock_cell: Vector2 = grid.cell_center(Vector2i(10, 13))
	rock.position = rock_cell
	root.add_child(rock)
	await physics_frame
	await physics_frame
	var blocked: BuildPlacement = _place(grid, FLOOR_ITEM, rock_cell)
	_check("rock blocks a floor", not blocked.valid and blocked.reason == "Something is in the way", blocked.reason)
	# Collision of placed pieces.
	var wall_piece: BuildPiece = grid.piece_on_edge(Vector3i(10, 10, 0), "wall")
	_check("walls are solid (layer 1, group building)", wall_piece.get_node("Body").collision_layer == 1
		and wall_piece.is_in_group("building"))
	var door_piece: BuildPiece = grid.piece_on_edge(Vector3i(10, 11, 1), "door")
	var closed_shapes: int = door_piece.get_node("Body").get_child_count()
	door_piece.toggle()
	await process_frame
	_check("open door has no collision", door_piece.is_open and door_piece.get_node("Body").get_child_count() == 0
		and closed_shapes == 1, "%d" % door_piece.get_node("Body").get_child_count())
	_check("floors are walkable", grid.piece_in_cell(Vector2i(10, 10), "ground").get_node("Body").collision_layer == 0)
	rock.queue_free()
	grid.queue_free()


func _test_builder() -> void:
	var grid: BuildingGrid = _grid()
	var inv: Inventory = _inventory(8)
	var builder: Builder = Builder.new()
	builder.grid = grid
	builder.inventory = inv
	builder.build_range = 2000.0
	root.add_child(builder)
	var messages: Array[String] = []
	builder.feedback.connect(func(m: String, _good: bool) -> void: messages.append(m))
	builder.set_active(true)
	_check("no pieces -> feedback, nothing selected", builder.selected == null and messages.size() == 1)
	inv.add(FLOOR_ITEM, 2)
	inv.add(WALL_ITEM, 1)
	builder.select_next()
	_check("Q picks the first owned piece", builder.selected == FLOOR_ITEM)
	builder.select_next()
	_check("Q cycles", builder.selected == WALL_ITEM)
	builder.select(FLOOR_ITEM)
	await physics_frame
	var c: Vector2 = grid.cell_center(Vector2i(4, 4))
	builder.update_preview(c, c)
	_check("valid placement shows a green ghost", builder.placement.valid
		and grid.get_node("BuildPreview").get_node("Sprite").modulate == BuildPiece.GHOST_VALID)
	_check("placing consumes one piece", builder.try_place() and inv.get_amount("wooden_floor") == 1)
	builder.update_preview(c, c)
	_check("invalid placement: red ghost", not builder.placement.valid
		and grid.get_node("BuildPreview").get_node("Sprite").modulate == BuildPiece.GHOST_INVALID)
	_check("invalid placement consumes nothing", not builder.try_place() and inv.get_amount("wooden_floor") == 1)
	builder.update_preview(c + Vector2(grid.cell_size.x, 0), c)
	builder.try_place()
	_check("last piece used -> auto-selects another owned piece", inv.get_amount("wooden_floor") == 0
		and builder.selected == WALL_ITEM)
	builder.rotate_preview()
	_check("R rotates by one step", builder.rotation == 1)
	builder.set_active(false)
	await process_frame
	_check("leaving building mode removes the ghost", grid.get_node_or_null("BuildPreview") == null)
	builder.queue_free()
	inv.queue_free()
	grid.queue_free()


func _test_pick_up() -> void:
	var grid: BuildingGrid = _grid()
	var inv: Inventory = _inventory(8)
	var builder: Builder = Builder.new()
	builder.grid = grid
	builder.inventory = inv
	builder.build_range = 2000.0
	root.add_child(builder)
	var bush: Node2D = PROP_SCENE.instantiate() as Node2D
	bush.set("definition", BUSH)
	var c: Vector2 = grid.cell_center(Vector2i(20, 20))
	bush.position = c + Vector2(20, 10)
	grid.get_parent().add_child(bush)
	await physics_frame
	await physics_frame
	inv.add(FLOOR_ITEM, 2)
	inv.add(WALL_ITEM, 1)
	inv.add(ROOF_ITEM, 1)
	builder.set_active(true)
	builder.select(FLOOR_ITEM)
	builder.update_preview(c, c)
	builder.try_place()
	_check("walk-through decor under a new floor is hidden", not bush.visible)
	var floor_piece: BuildPiece = grid.piece_in_cell(Vector2i(20, 20), "ground")
	_check("piece remembers its item", floor_piece.source_item == FLOOR_ITEM)
	_check("piece_at finds the floor under the cursor", grid.piece_at(c) == floor_piece)
	_check("piece_at misses empty ground", grid.piece_at(grid.cell_center(Vector2i(25, 25))) == null)
	builder.select(WALL_ITEM)
	builder.rotation = 2
	builder.update_preview(c - Vector2(grid.cell_size.x * 0.5, 0), c)
	builder.try_place()
	builder.select(ROOF_ITEM)
	builder.update_preview(c, c)
	builder.try_place()
	var wall_piece: BuildPiece = grid.piece_on_edge(BuildingGrid.edge_of(Vector2i(20, 20), 2), "wall")
	var roof_piece: BuildPiece = grid.piece_in_cell(Vector2i(20, 20), "roof")
	_check("roof is the topmost piece under the cursor", grid.piece_at(c + Vector2(0, -60)) == roof_piece)
	_check("floor under a roof can't be picked up", grid.removal_blocker(floor_piece) != "")
	_check("wall holding the only roof can't be picked up", grid.removal_blocker(wall_piece) == "The roof rests on this wall")
	_check("RMB on the roof takes the roof back (it's on top)", builder.try_pick_up(c + Vector2(0, -60), c)
		and inv.get_amount("wooden_roof") == 1)
	await process_frame
	var before: int = grid.pieces().size()
	_check("floor with a wall on its edge can't be picked up", not builder.try_pick_up(c, c)
		and grid.pieces().size() == before and inv.get_amount("wooden_floor") == 1)
	_check("then the wall", builder.try_pick_up(wall_piece.global_position + Vector2(0, -60), c)
		and inv.get_amount("wooden_wall") == 1)
	await process_frame
	_check("then the floor; the bush comes back", builder.try_pick_up(c, c) and inv.get_amount("wooden_floor") == 2
		and bush.visible)
	await process_frame
	_check("grid slots are free again", grid.piece_in_cell(Vector2i(20, 20), "ground") == null and grid.pieces().is_empty())
	builder.select(FLOOR_ITEM)
	builder.update_preview(c, c)
	_check("cell can be built on again", builder.placement.valid)
	var full: Inventory = _inventory(1)
	full.add(WOOD, 50)
	builder.inventory = full
	inv.remove("wooden_floor", 1)
	builder.inventory = inv
	builder.try_place()
	builder.inventory = full
	_check("no room in the inventory -> piece stays", not builder.try_pick_up(c, c) and grid.pieces().size() == 1)
	builder.queue_free()
	bush.queue_free()
	grid.queue_free()


## The level can sit anywhere (the editor once moved it): the ghost and the
## piece must still land under the mouse.
func _test_offset_level() -> void:
	var level: Node2D = Node2D.new()
	level.position = Vector2(-366, -1532)
	root.add_child(level)
	var grid: BuildingGrid = BuildingGrid.new()
	level.add_child(grid)
	var inv: Inventory = _inventory(4)
	var builder: Builder = Builder.new()
	builder.grid = grid
	builder.inventory = inv
	root.add_child(builder)
	inv.add(FLOOR_ITEM, 1)
	builder.set_active(true)
	await physics_frame
	var mouse: Vector2 = Vector2(1500, 900)
	builder.update_preview(mouse, mouse + Vector2(0, 60))
	var ghost: Node2D = grid.get_node("BuildPreview") as Node2D
	_check("offset level: ghost under the mouse", ghost.global_position.distance_to(mouse) < grid.cell_size.length() * 0.5,
		"%s vs %s" % [ghost.global_position, mouse])
	_check("offset level: valid in range", builder.placement.valid, builder.placement.reason)
	builder.try_place()
	var piece: BuildPiece = grid.pieces()[0] if not grid.pieces().is_empty() else null
	_check("offset level: piece lands under the mouse", piece != null
		and piece.global_position.distance_to(mouse) < grid.cell_size.length() * 0.5)
	_check("offset level: piece_at finds it", piece != null and grid.piece_at(piece.global_position) == piece)
	builder.queue_free()
	level.queue_free()


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
		print("  PASS ", label)
	else:
		_failed += 1
		print("  FAIL ", label, "  ", detail)
