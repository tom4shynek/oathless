class_name SmokeTest
extends Node
## Automated smoke test: movement, camera, world, combat.
##
##   godot --path . -- --autotest                 # run checks, exit code 0/1
##   godot --path . -- --autotest --shots=/abs/dir # also save screenshots
##
## Uses the real input stack: keyboard checks press InputMap actions through
## KeyboardInputProvider; analog checks go through a ScriptedInputProvider
## added to the same InputRouter.

var _player: Player
var _camera: CameraRig
var _level: Level
var _router: InputRouter
var _script_input: ScriptedInputProvider
var _shots_dir: String = ""
var _passed: int = 0
var _failed: int = 0
var _max_camera_lag: float = 0.0
var _offscreen_frames: int = 0


func run(player: Player, camera: CameraRig, level: Level, router: InputRouter, args: PackedStringArray) -> void:
	_player = player
	_camera = camera
	_level = level
	_router = router
	for arg: String in args:
		if arg.begins_with("--shots="):
			_shots_dir = arg.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(_shots_dir)
	_script_input = ScriptedInputProvider.new()
	_script_input.name = "SmokeTestInput"
	_router.add_child(_script_input)
	print("SMOKE TEST: start at ", _player.global_position.round())
	await _sequence()
	print("SMOKE TEST: %d passed, %d failed" % [_passed, _failed])
	get_tree().quit(1 if _failed > 0 else 0)


func _physics_process(_delta: float) -> void:
	if _player == null:
		return
	_max_camera_lag = maxf(_max_camera_lag, _camera.global_position.distance_to(_player.global_position))
	var screen_pos: Vector2 = get_viewport().get_canvas_transform() * _player.global_position
	if not get_viewport().get_visible_rect().has_point(screen_pos):
		_offscreen_frames += 1


func _sequence() -> void:
	await _wait(0.6)
	await _shot("01_spawn")
	_check("player is inside y-sorted Entities layer",
		_player.get_parent() == _level.entities and _level.entities.y_sort_enabled)

	# --- Keyboard: acceleration -------------------------------------------
	Input.action_press(&"move_right")
	await _physics_frames(2)
	var early_speed: float = _player.velocity.length()
	_check("acceleration is gradual (not instant)", early_speed > 0.0 and early_speed < _player.max_speed,
		"speed after 2 ticks = %.1f" % early_speed)
	await _wait(0.6)
	_check("reaches max speed moving right", is_equal_approx(_player.velocity.length(), _player.max_speed),
		"%.1f" % _player.velocity.length())
	_check("faces right", _player.facing.is_equal_approx(Vector2.RIGHT), str(_player.facing))

	# --- Keyboard: normalised diagonal -------------------------------------
	Input.action_press(&"move_down")
	await _wait(0.6)
	var diag: Vector2 = _player.velocity
	_check("diagonal speed is normalised", absf(diag.length() - _player.max_speed) < 1.0,
		"%.1f (unnormalised would be %.1f)" % [diag.length(), _player.max_speed * sqrt(2.0)])
	_check("diagonal direction is 45°", absf(rad_to_deg(diag.angle()) - 45.0) < 1.0, "%.1f°" % rad_to_deg(diag.angle()))
	_check("faces down-right", _player.facing.is_equal_approx(Vector2(1, 1).normalized()), str(_player.facing))
	await _shot("02_walking_diagonal")

	# --- Deceleration -------------------------------------------------------
	Input.action_release(&"move_right")
	Input.action_release(&"move_down")
	await _physics_frames(2)
	var slowing: float = _player.velocity.length()
	_check("deceleration is gradual", slowing > 0.0 and slowing < _player.max_speed, "speed after 2 ticks = %.1f" % slowing)
	await _wait(0.4)
	_check("comes to a full stop", _player.velocity.length() < 0.01, "%.2f" % _player.velocity.length())

	# --- Zoom through the input abstraction ----------------------------------
	_script_input.push_zoom(3.0)
	await _wait(0.8)
	_check("zoom in via input provider", absf(_camera.get_zoom_level() - 1.3) < 0.01, "%.3f" % _camera.get_zoom_level())
	_script_input.push_zoom(-3.0)
	await _wait(0.8)
	_check("zoom back to 1.0", absf(_camera.get_zoom_level() - 1.0) < 0.01, "%.3f" % _camera.get_zoom_level())

	# --- Collision with water -------------------------------------------------
	var pond: Pond = _level.get_node("Pond") as Pond
	_player.global_position = pond.global_position + Vector2(0, pond.radii.y * 1.25)
	_player.reset_physics_interpolation()
	_camera.snap_to_target()
	await _wait(0.2)
	_script_input.set_move_vector(Vector2.UP)
	await _wait(2.5)
	_script_input.set_move_vector(Vector2.ZERO)
	var pond_dist: float = pond.ellipse_distance(_player.global_position)
	_check("player walked up to the water edge", pond_dist < 1.0, "ellipse distance %.2f" % pond_dist)
	_check("pond blocks the player (stays on shore)", pond_dist >= pond.collision_inset - 0.03,
		"ellipse distance %.2f, collision edge %.2f" % [pond_dist, pond.collision_inset])
	await _shot("03_pond_shore")

	# --- Y-sorting / occlusion fade behind a tree -----------------------------
	var tree: Prop = _nearest_fading_prop(_level.spawn_point.global_position)
	if tree == null:
		_check("found a tree for the occlusion test", false)
	else:
		_player.global_position = tree.global_position + Vector2(0, -70)
		_player.reset_physics_interpolation()
		_camera.snap_to_target()
		await _wait(0.6)
		var behind_alpha: float = tree.get_node("Sprite").modulate.a
		_check("tree fades when the player is behind it", tree.is_occluding() and behind_alpha < 0.6, "alpha %.2f" % behind_alpha)
		await _shot("04_behind_tree")
		_player.global_position = tree.global_position + Vector2(0, 50)
		_player.reset_physics_interpolation()
		await _wait(0.6)
		var front_alpha: float = tree.get_node("Sprite").modulate.a
		_check("tree is opaque when the player is in front", not tree.is_occluding() and front_alpha > 0.99, "alpha %.2f" % front_alpha)
		_check("player draws after the tree when in front (y-sort)", _player.global_position.y > tree.global_position.y)
		await _shot("05_in_front_of_tree")

	# --- World boundary ---------------------------------------------------------
	_player.global_position = _level.spawn_point.global_position
	_player.reset_physics_interpolation()
	_camera.snap_to_target()
	_script_input.set_move_vector(Vector2.LEFT)
	await _wait(8.0)
	_script_input.set_move_vector(Vector2.ZERO)
	var bounds: Rect2 = _level.world_bounds
	_check("player stays inside the world", bounds.has_point(_player.global_position), str(_player.global_position.round()))

	# --- Camera invariants (sampled every physics tick) ---------------------------
	_check("camera never lags more than max_lag", _max_camera_lag <= _camera.max_lag + 1.0,
		"max %.1f px (limit %.0f)" % [_max_camera_lag, _camera.max_lag])
	_check("player never leaves the screen", _offscreen_frames == 0, "%d off-screen ticks" % _offscreen_frames)
	await _combat()
	await _harvest()
	await _craft_and_build()
	await _tour()


## Sword swing, kill, knockback and dodge through the real input stack.
func _combat() -> void:
	var wild: int = _level.find_children("*", "Enemy", true, false).size()
	_check("wild goblins spawned in the level", wild >= 10, "%d goblins" % wild)
	var origin: Vector2 = _level.spawn_point.global_position
	_player.global_position = origin
	_player.velocity = Vector2.ZERO
	_player.reset_physics_interpolation()
	_player.face(Vector2.DOWN)
	_camera.snap_to_target()
	var spawner: EnemySpawner = EnemySpawner.new()
	spawner.definition = load("res://data/enemies/goblin_minion.tres") as EnemyDefinition
	spawner.count = 0
	spawner.spawn_on_ready = false
	spawner.respawn_delay = -1.0
	_level.entities.add_child(spawner)
	spawner.global_position = origin
	var front: Enemy = spawner.spawn(origin + Vector2(0, 72))
	var behind: Enemy = spawner.spawn(origin + Vector2(0, -78))
	await _physics_frames(2)
	var front_y: float = front.global_position.y
	_script_input.press(InputProvider.ATTACK)
	await _wait(0.13)
	await _shot("06_sword_swing")
	await _wait(0.35)
	_check("sword hits the goblin in front", front.health.current == front.health.max_health - 1,
		"hp %d" % front.health.current)
	_check("sword misses the goblin behind", behind.health.current == behind.health.max_health)
	_check("hit knocks the goblin back", front.global_position.y > front_y + 15.0,
		"moved %.0f px" % (front.global_position.y - front_y))
	for i: int in 2:
		front.global_position = _player.global_position + Vector2(0, 72)
		front.velocity = Vector2.ZERO
		front.reset_physics_interpolation()
		await _physics_frames(1)
		_script_input.press(InputProvider.ATTACK)
		await _wait(0.45)
	_check("goblin dies after 3 sword hits", front.is_dead())
	_check("game runs at full speed after hits (hitstop released)", Engine.time_scale == 1.0,
		"time_scale %.2f" % Engine.time_scale)
	await _shot("07_goblin_down")
	await _wait(2.0)
	_check("dead goblin is removed", not is_instance_valid(front))

	# --- Moving during and after an attack ----------------------------------------
	_script_input.set_move_vector(Vector2.LEFT)
	await _wait(0.4)
	_script_input.press(InputProvider.ATTACK)
	await _physics_frames(6)
	var swing_speed: float = _player.velocity.length()
	_check("player keeps moving while attacking", _player.combat.is_attacking()
		and swing_speed > _player.max_speed * 0.6, "%.0f px/s" % swing_speed)
	await _wait(0.4)
	var after_speed: float = _player.velocity.length()
	_check("player moves at full speed after attacking", not _player.combat.is_attacking()
		and absf(after_speed - _player.max_speed) < 1.0, "%.0f px/s" % after_speed)
	_script_input.set_move_vector(Vector2.ZERO)
	await _wait(0.4)

	# --- Dodge -------------------------------------------------------------------
	var hurtbox: Hurtbox = _player.get_node("Hurtbox") as Hurtbox
	var dodge_start: Vector2 = _player.global_position
	_script_input.set_move_vector(Vector2.RIGHT)
	_script_input.press(InputProvider.DODGE)
	await _physics_frames(3)
	_check("dodge starts on press", _player.combat.is_dodging())
	_check("dodge gives invulnerability", not hurtbox.receive_hit(HitInfo.new(1, dodge_start, 0.0))
		and _player.health.current == _player.health.max_health)
	await _wait(0.3)
	_script_input.set_move_vector(Vector2.ZERO)
	var dashed: float = _player.global_position.x - dodge_start.x
	_check("dodge dashes forward fast", dashed > 110.0, "%.0f px" % dashed)
	_check("invulnerability ends after the dodge", not _player.health.invulnerable)
	_check("goblins are not aggressive (player unhurt)", _player.health.current == _player.health.max_health)
	spawner.queue_free()
	await _wait(0.3)


## With --shots: a screenshot at each marker under Level/PointsOfInterest
## (the player stands there), plus a zoomed-out overview.
func _tour() -> void:
	if _shots_dir == "" or not _level.has_node("PointsOfInterest"):
		return
	for marker: Node in _level.get_node("PointsOfInterest").get_children():
		_player.global_position = (marker as Node2D).global_position
		_player.reset_physics_interpolation()
		_camera.snap_to_target()
		await _wait(0.4)
		await _shot("tour_" + marker.name.to_snake_case())
	_camera.set_zoom_level(_camera.zoom_min)
	await _wait(1.0)
	await _shot("tour_overview")


## Chop a real tree and mine a real rock on the map, pick everything up.
func _harvest() -> void:
	var trees: int = 0
	var rocks: int = 0
	var not_harvestable: int = 0
	for child: Node in _level.entities.get_children():
		var prop: Prop = child as Prop
		if prop == null or prop.definition == null or prop.definition.texture == null:
			continue
		var file: String = prop.definition.texture.resource_path.get_file()
		var is_tree: bool = file.begins_with("tree_")
		var is_rock: bool = file.begins_with("rock_") or file.begins_with("boulder_")
		if not (is_tree or is_rock):
			continue
		if not prop.is_harvestable():
			not_harvestable += 1
		elif is_tree:
			trees += 1
		else:
			rocks += 1
	_check("every tree and rock on the map is harvestable", not_harvestable == 0 and trees > 100 and rocks > 10,
		"%d trees, %d rocks, %d not harvestable" % [trees, rocks, not_harvestable])
	var storage: Inventory = _player.inventory
	var panel: ResourcePanel = get_parent().get_node_or_null("HUD/Resources") as ResourcePanel
	_check("player inventory and HUD resource panel exist", storage != null and panel != null)
	if storage == null or panel == null:
		return
	var hud: Hud = get_parent().get_node_or_null("HUD") as Hud
	var toolbar: Toolbar = hud.toolbar() if hud != null else null
	_check("tool belt and pickups use the player's inventory", _player.tools.inventory == storage
		and _player.pickup_collector.inventory == storage)
	_check("toolbar with 3 tools, sword in hand", toolbar != null and toolbar.slot_view(2) != null
		and _player.tools.selected == 0 and _player.combat.weapon.id == "short_sword")
	if toolbar == null:
		return
	# Key 3 -> axe.
	_script_input.press(InputProvider.hotbar_action(2))
	await _physics_frames(2)
	var axe: ItemDefinition = _player.tools.slots[2]
	_check("key 3 selects the axe", _player.tools.selected == 2 and _player.combat.weapon == axe.weapon)
	_check("player holds the axe (sprites swapped)", _player.visual.sheets == axe.weapon.character_sheets)
	_check("toolbar highlights the selected slot", toolbar.slot_view(2)._selected and not toolbar.slot_view(0)._selected)
	await _harvest_one("tree_", storage, "wood", panel)
	# Click toolbar slot 2 -> pickaxe (and the click must not swing).
	await _click(toolbar.slot_view(1))
	await _physics_frames(2)
	_check("clicking toolbar slot 2 selects the pickaxe", _player.tools.selected == 1
		and _player.combat.weapon.id == "stone_pickaxe")
	_check("clicking the toolbar doesn't attack", not _player.combat.is_attacking())
	await _harvest_one("rock_", storage, "stone", panel)
	await _check_inventory_window(hud, storage)
	_script_input.press(InputProvider.hotbar_action(0))
	await _physics_frames(2)
	_check("key 1 goes back to the sword", _player.combat.weapon.id == "short_sword"
		and _player.visual.sheets == _player.combat.weapon.character_sheets)


func _check_inventory_window(hud: Hud, inventory: Inventory) -> void:
	var window: InventoryWindow = hud.inventory_window()
	_check("inventory starts closed", window != null and not window.is_open())
	_push_action(&"inventory")
	await _physics_frames(2)
	_check("I / Tab opens the inventory", window.is_open() and not hud.toolbar().visible)
	var wood_slot: int = -1
	for i: int in inventory.size():
		var stack: ItemStack = inventory.get_slot(i)
		if stack != null and stack.item.id == "wood":
			wood_slot = i
	var shown: String = window.slot_view(wood_slot)._count.text if wood_slot >= 0 else ""
	_check("inventory grid shows the wood stack", wood_slot >= 0 and shown == str(inventory.get_slot(wood_slot).amount),
		"slot %d shows '%s'" % [wood_slot, shown])
	_check("tools are in the inventory", inventory.has("short_sword") and inventory.has("stone_axe")
		and inventory.has("stone_pickaxe"))
	await _shot("11_inventory")
	_push_action(&"inventory")
	await _physics_frames(2)
	_check("pressing it again closes the inventory", not window.is_open() and hud.toolbar().visible)


## Sprint 05 workflow: walk to the crafting table, E, craft pieces, Hammer
## (key 4), place a small house with the real input stack, open the door, leave.
func _craft_and_build() -> void:
	var hud: Hud = get_parent().get_node_or_null("HUD") as Hud
	var table: CraftingStation = _find_station(_level)
	var inv: Inventory = _player.inventory
	_check("crafting table in the level, HUD has crafting window + build panel", table != null and hud != null
		and hud.crafting_window() != null and hud.build_panel() != null)
	if table == null or hud == null:
		return
	_player.global_position = table.global_position + Vector2(0, 70)
	_player.reset_physics_interpolation()
	_camera.snap_to_target()
	await _physics_frames(4)
	_check("near the table: '[E] Crafting Table' prompt", hud.prompt_text() == "[E]  Crafting Table",
		"'%s'" % hud.prompt_text())
	_script_input.press(InputProvider.INTERACT)
	await _physics_frames(2)
	var window: CraftingWindow = hud.crafting_window()
	_check("E opens the crafting window", window.is_open() and window.station == table
		and not hud.toolbar().visible)
	window.select_recipe(5)  # roof, 12 wood
	var craft_ok: bool = Crafting.can_craft(window.selected, inv)
	_check("Craft button enabled only with enough wood", window.craft_button().disabled == not craft_ok,
		"wood %d" % inv.get_amount("wood"))
	inv.remove("wood", inv.get_amount("wood"))
	await _physics_frames(1)
	_check("no wood: Craft disabled, missing shown", window.craft_button().disabled)
	await _click(window.craft_button())
	_check("clicking a disabled Craft does nothing", inv.get_amount("wooden_roof") == 0)
	_push_action(&"debug_give_resources")  # F9 (debug builds)
	_push_action(&"debug_give_resources")
	await _physics_frames(1)
	_check("F9 debug gives wood", inv.get_amount("wood") == 200, str(inv.get_amount("wood")))
	var plan: Array = [[0, 4], [1, 3], [2, 1], [3, 1], [4, 1], [5, 2], [6, 1]]
	for entry: Array in plan:
		window.select_recipe(entry[0])
		for i: int in entry[1]:
			await _click(window.craft_button())
	await _shot("12_crafting")
	_check("crafted pieces are in the inventory", inv.get_amount("wooden_floor") == 4
		and inv.get_amount("wooden_wall") == 3 and inv.get_amount("wooden_door") == 1
		and inv.get_amount("wooden_roof") == 2 and inv.get_amount("wooden_stairs") == 1)
	_check("wood was spent (40+30+10+10+8+24+12)", inv.get_amount("wood") == 200 - 134, str(inv.get_amount("wood")))
	_push_action(&"interact")
	await _physics_frames(2)
	_check("E closes the crafting window", not window.is_open() and hud.toolbar().visible)
	_script_input.press(InputProvider.INTERACT)
	await _physics_frames(2)
	_push_action(&"cancel")
	await _physics_frames(2)
	_check("Esc closes it too", not window.is_open())
	_script_input.press(InputProvider.INTERACT)
	await _physics_frames(2)
	_player.global_position = table.global_position + Vector2(0, 400)
	await _physics_frames(3)
	_check("walking away closes it", not window.is_open())

	# --- Building mode ------------------------------------------------------
	var builder: Builder = _player.builder
	var grid: BuildingGrid = _level.buildings
	_script_input.press(InputProvider.hotbar_action(3))
	await _physics_frames(2)
	_check("key 4 takes the Hammer -> building mode", builder.active and _player.tools.selected == 3
		and hud.build_panel().visible and hud.toolbar().slot_view(3)._selected)
	_check("hammer in hand, attacks off", _player.visual.sheets.resource_path.contains("hammer")
		and not _player.combat.attacks_enabled)
	_check("build panel lists the crafted pieces", hud.build_panel().slot_view(6) != null
		and builder.selected != null)
	var origin: Vector2i = _free_plot(grid, Vector2i(3, 2))
	_check("found a free building plot", origin != Vector2i(-1, -1))
	if origin == Vector2i(-1, -1):
		return
	var c: Callable = func(cell: Vector2i) -> Vector2: return grid.to_global(grid.cell_center(cell))
	var s: Vector2 = grid.cell_size
	_player.global_position = c.call(origin + Vector2i(1, 2)) + Vector2(0, 40)
	_player.reset_physics_interpolation()
	_camera.snap_to_target()
	await _physics_frames(3)
	var floor_item: ItemDefinition = load("res://data/items/wooden_floor.tres")
	await _click(hud.build_panel().slot_view(builder.available_items().find(floor_item)))
	_check("clicking a piece in the build panel selects it", builder.selected == floor_item)
	for cell: Vector2i in [origin, origin + Vector2i(1, 0), origin + Vector2i(0, 1), origin + Vector2i(1, 1)]:
		await _build_at(c.call(cell))
	await _shot("12b_building_mode")
	_check("4 floors placed, 4 floor items used", grid.has_floor(origin) and grid.has_floor(origin + Vector2i(1, 1))
		and inv.get_amount("wooden_floor") == 0)
	_check("success feedback", hud.build_panel().feedback_text().begins_with("Built"),
		hud.build_panel().feedback_text())
	# Invalid: a wall far from any floor.
	await _select_piece(builder, "wooden_wall")
	var walls_before: int = inv.get_amount("wooden_wall")
	await _build_at(c.call(origin + Vector2i(2, 0)) + Vector2(s.x * 0.5, 0))
	_check("invalid wall: red ghost, nothing used", not builder.placement.valid
		and inv.get_amount("wooden_wall") == walls_before and grid.pieces().size() == 4)
	_check("invalid feedback names the reason", hud.build_panel().feedback_text() == "Walls go on the edge of a floor",
		hud.build_panel().feedback_text())
	# Walls: west side (rotation 2) and north side (R -> rotation 3 ... 1).
	builder.rotation = 2
	await _build_at(c.call(origin) - Vector2(s.x * 0.5, 0))
	await _build_at(c.call(origin + Vector2i(0, 1)) - Vector2(s.x * 0.5, 0))
	_script_input.press(InputProvider.BUILD_ROTATE)
	await _physics_frames(1)
	_script_input.press(InputProvider.BUILD_ROTATE)
	await _physics_frames(1)
	_check("R rotates the preview by 90 degrees", builder.rotation == 0)
	builder.rotation = 1
	await _build_at(c.call(origin) - Vector2(0, s.y * 0.5))
	_check("3 walls placed on floor edges", grid.piece_on_edge(BuildingGrid.edge_of(origin, 2), "wall") != null
		and grid.piece_on_edge(BuildingGrid.edge_of(origin, 1), "wall") != null and inv.get_amount("wooden_wall") == 0)
	await _select_piece(builder, "wooden_wall_window")
	builder.rotation = 1
	await _build_at(c.call(origin + Vector2i(1, 0)) - Vector2(0, s.y * 0.5))
	await _select_piece(builder, "wooden_wall_doorway")
	builder.rotation = 3
	await _build_at(c.call(origin + Vector2i(1, 1)) + Vector2(0, s.y * 0.5))
	await _select_piece(builder, "wooden_door")
	await _build_at(c.call(origin + Vector2i(1, 1)) + Vector2(0, s.y * 0.5))
	var door: BuildPiece = grid.piece_on_edge(BuildingGrid.edge_of(origin + Vector2i(1, 1), 3), "door")
	_check("door fitted into the doorway", door != null and inv.get_amount("wooden_door") == 0)
	await _select_piece(builder, "wooden_roof")
	await _build_at(c.call(origin))
	await _build_at(c.call(origin + Vector2i(1, 0)))
	_check("2 roofs placed", grid.piece_in_cell(origin, "roof") != null
		and grid.piece_in_cell(origin + Vector2i(1, 0), "roof") != null)
	await _select_piece(builder, "wooden_stairs")
	builder.rotation = 2  # climbing west onto the floor
	await _build_at(c.call(origin + Vector2i(2, 1)))
	_check("stairs placed next to the floor", grid.piece_in_cell(origin + Vector2i(2, 1), "ground") != null)
	_check("all pieces used, nothing lost", builder.available_items().is_empty() and grid.pieces().size() == 13,
		"%d pieces" % grid.pieces().size())
	await _build_at(c.call(origin + Vector2i(3, 3)))
	_check("nothing left: 'craft them' feedback", hud.build_panel().feedback_text().contains("Crafting Table"),
		hud.build_panel().feedback_text())
	# RMB: take the stairs back, the hovered piece is highlighted, then rebuild them.
	var stairs_cell: Vector2 = c.call(origin + Vector2i(2, 1))
	_script_input.set_pointer(stairs_cell)
	await _physics_frames(2)
	_check("piece under the cursor is highlighted", builder.hovered != null
		and builder.hovered.definition.id == "stairs_wood" and builder.hovered.hovered)
	_script_input.press(InputProvider.BUILD_PICKUP)
	await _physics_frames(3)
	_check("RMB picks the stairs back into the inventory", inv.get_amount("wooden_stairs") == 1
		and grid.piece_in_cell(origin + Vector2i(2, 1), "ground") == null, hud.build_panel().feedback_text())
	_script_input.set_pointer(c.call(origin + Vector2i(0, 1)) + Vector2(20, 20))
	await _physics_frames(1)
	var before_pickup: int = grid.pieces().size()
	_script_input.press(InputProvider.BUILD_PICKUP)
	await _physics_frames(3)
	_check("RMB on a piece something rests on is refused", grid.pieces().size() == before_pickup,
		hud.build_panel().feedback_text())
	await _select_piece(builder, "wooden_stairs")
	builder.rotation = 2
	await _build_at(stairs_cell)
	_check("stairs built again", inv.get_amount("wooden_stairs") == 0)
	_camera.set_zoom_level(_camera.zoom_min)
	await _wait(0.8)
	await _shot("13_house")
	# Door: walk to it, E opens (no collision), E closes.
	_player.global_position = door.global_position + Vector2(0, 40)
	await _physics_frames(4)
	_check("door prompt", hud.prompt_text() == "[E]  Open door", hud.prompt_text())
	_script_input.press(InputProvider.INTERACT)
	await _physics_frames(3)
	_check("E opens the door", door.is_open and door.get_node("Body").collision_layer == 0)
	_script_input.press(InputProvider.INTERACT)
	await _physics_frames(3)
	_check("E closes it again", not door.is_open and door.get_node("Body").collision_layer == 1)
	# Esc leaves building mode, back to the previous tool.
	_script_input.press(InputProvider.CANCEL)
	await _physics_frames(2)
	_check("Esc leaves building mode", not builder.active and _player.tools.selected != 3
		and _player.combat.attacks_enabled and not hud.build_panel().visible)
	_script_input.set_pointer(Vector2.INF)


func _find_station(node: Node) -> CraftingStation:
	for child: Node in node.get_children():
		if child is CraftingStation:
			return child as CraftingStation
		var found: CraftingStation = _find_station(child)
		if found != null:
			return found
	return null


## Points the (scripted) mouse at `world` and clicks.
func _build_at(world: Vector2) -> void:
	_script_input.set_pointer(world)
	await _physics_frames(1)
	_script_input.press(InputProvider.ATTACK)
	await _physics_frames(2)


func _select_piece(builder: Builder, item_id: String) -> void:
	for item: ItemDefinition in builder.available_items():
		if item.id == item_id:
			builder.select(item)
	await _physics_frames(1)


## A free size.x by size.y+1 block of cells near the spawn (floors valid on all).
func _free_plot(grid: BuildingGrid, size: Vector2i) -> Vector2i:
	var floor_def: BuildPieceDefinition = (load("res://data/building/floor_wood.tres") as BuildPieceDefinition)
	var start: Vector2i = grid.world_to_cell(grid.to_local(_level.spawn_point.global_position))
	for radius: int in range(2, 30):
		for dy: int in range(-radius, radius + 1):
			for dx: int in range(-radius, radius + 1):
				var o: Vector2i = start + Vector2i(dx, dy)
				var ok: bool = true
				# One free cell of margin all round, so walls on the plot's edges fit too.
				for y: int in range(-1, size.y + 2):
					for x: int in range(-1, size.x + 1):
						var cell: Vector2i = o + Vector2i(x, y)
						var at: Vector2 = grid.to_global(grid.cell_center(cell))
						var p: BuildPlacement = grid.validate(grid.snap(floor_def, at, 0), at, 99999.0)
						if not p.valid:
							ok = false
				if ok:
					return o
	return Vector2i(-1, -1)


func _push_action(action: StringName) -> void:
	var press: InputEventAction = InputEventAction.new()
	press.action = action
	press.pressed = true
	get_viewport().push_input(press)
	var release: InputEventAction = InputEventAction.new()
	release.action = action
	release.pressed = false
	get_viewport().push_input(release)


## A real left click on a control, through the viewport like the mouse.
func _click(control: Control) -> void:
	var at: Vector2 = control.get_global_rect().get_center()
	for pressed: bool in [true, false]:
		var click: InputEventMouseButton = InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = pressed
		click.position = at
		click.global_position = at
		get_viewport().push_input(click, true)
		await get_tree().process_frame


func _harvest_one(prefix: String, storage: Inventory, item_id: String, panel: ResourcePanel) -> void:
	var target: Prop = _nearest_prop_with_prefix(prefix, _level.spawn_point.global_position)
	if target == null:
		_check("found a %s to harvest" % prefix, false)
		return
	var kind: String = prefix.trim_suffix("_")
	var entities: Node = target.get_parent()
	var before: int = storage.get_amount(item_id)
	var max_hp: int = target.definition.harvest.max_health
	var damage: int = _player.combat.weapon.damage_against(target.definition.harvest.kind)
	var hits: int = ceili(float(max_hp) / float(damage))
	var tool_name: String = _player.combat.weapon.display_name
	var harvested: Array[int] = [0]
	target.harvested.connect(func(_p: Prop, _h: HarvestableDefinition) -> void: harvested[0] += 1)
	var foot: float = target.definition.footprint.y * 0.5
	_player.global_position = target.global_position + Vector2(0, foot + 30.0)
	_player.velocity = Vector2.ZERO
	_player.reset_physics_interpolation()
	_player.face(Vector2.UP)
	_camera.snap_to_target()
	await _physics_frames(2)
	_script_input.press(InputProvider.ATTACK)
	await _wait(0.12)
	if kind == "tree":
		await _shot("08_chopping_tree")
	await _wait(0.3)
	_check("%s damages the %s" % [tool_name, kind], target.harvest_health() == max_hp - damage,
		"hp %d / %d" % [target.harvest_health(), max_hp])
	for i: int in hits - 1:
		_script_input.press(InputProvider.ATTACK)
		await _wait(0.4)
	_check("%s breaks after %d %s hits" % [kind, hits, tool_name], harvested[0] == 1)
	var drops: Array[ResourceDrop] = []
	for child: Node in entities.get_children():
		if child is ResourceDrop and not child.is_queued_for_deletion():
			drops.append(child as ResourceDrop)
	_check("%s dropped %s" % [kind, item_id], not drops.is_empty() and drops.all(
		func(d: ResourceDrop) -> bool: return d.item.id == item_id), "%d drops" % drops.size())
	if kind == "tree":
		await _shot("09_wood_dropped")
	await _wait(0.4)  # let the drops land
	var centre: Vector2 = Vector2.ZERO
	for d: ResourceDrop in drops:
		centre += d.global_position / float(drops.size())
	_player.global_position = centre + Vector2(0, 24)  # walk over to the pile
	_player.reset_physics_interpolation()
	await _wait(1.2)
	var gained: int = storage.get_amount(item_id) - before
	_check("walking near collects all %s" % item_id, gained == drops.size(), "+%d" % gained)
	_check("HUD shows the %s count" % item_id, panel.amount_text(item_id) == str(storage.get_amount(item_id)),
		"'%s'" % panel.amount_text(item_id))
	if kind == "rock":
		await _shot("10_resources_hud")


func _nearest_prop_with_prefix(prefix: String, from: Vector2) -> Prop:
	var best: Prop = null
	var best_dist: float = INF
	for child: Node in _level.entities.get_children():
		var prop: Prop = child as Prop
		if prop == null or not prop.is_harvestable() or prop.definition.texture == null:
			continue
		if not prop.definition.texture.resource_path.get_file().begins_with(prefix):
			continue
		var d: float = prop.global_position.distance_to(from)
		if d < best_dist:
			best_dist = d
			best = prop
	return best


func _nearest_fading_prop(from: Vector2) -> Prop:
	var best: Prop = null
	var best_dist: float = INF
	for child: Node in _level.entities.get_children():
		var prop: Prop = child as Prop
		if prop == null or prop.definition == null or not prop.definition.fades_when_occluding:
			continue
		var d: float = prop.global_position.distance_to(from)
		if d < best_dist:
			best_dist = d
			best = prop
	return best


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
	else:
		_failed += 1
	print("  [%s] %s%s" % ["PASS" if ok else "FAIL", label, ("  (" + detail + ")") if detail != "" else ""])


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, true).timeout


func _physics_frames(count: int) -> void:
	for i: int in count:
		await get_tree().physics_frame


func _shot(shot_name: String) -> void:
	if _shots_dir == "":
		return
	await RenderingServer.frame_post_draw
	var image: Image = get_viewport().get_texture().get_image()
	image.save_png(_shots_dir.path_join(shot_name + ".png"))
	print("  screenshot ", shot_name)
