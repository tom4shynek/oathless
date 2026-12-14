class_name Builder
extends Node
## Building mode (player component, active while the Hammer is in hand).
## Picks a building item from the Inventory, shows a ghost preview snapped
## to the BuildingGrid, rotates it (R), and on a click validates, builds and
## removes one item. The Inventory stays the single source of what you own.

signal mode_changed(active: bool)
signal selection_changed(item: ItemDefinition)
## Short message for the HUD: success (good = true) or why not.
signal feedback(message: String, good: bool)
signal placed(piece: BuildPiece)
signal picked_up(item: ItemDefinition)
## Esc with nothing selected: leave building mode (the Player switches tool).
signal exit_requested

## Max distance from the player to the targeted cell, pixels.
@export var build_range: float = 560.0

var grid: BuildingGrid
var inventory: Inventory
var active: bool = false
var selected: ItemDefinition
var rotation: int = 0
## Last computed placement (what the ghost shows).
var placement: BuildPlacement

var _ghost: BuildPiece
var _overlay: GridOverlay
## Placed piece under the cursor (RMB takes it back).
var hovered: BuildPiece


func set_active(on: bool) -> void:
	if on == active:
		return
	active = on
	if active:
		if selected == null or not inventory.has(selected.id):
			_select(_first_available())
		if selected == null:
			feedback.emit("No building pieces – craft them at a Crafting Table", false)
	else:
		_remove_preview()
		_set_hovered(null)
	mode_changed.emit(active)


## Building items the player owns, in inventory order.
func available_items() -> Array[ItemDefinition]:
	var items: Array[ItemDefinition] = []
	if inventory == null:
		return items
	for i: int in inventory.size():
		var stack: ItemStack = inventory.get_slot(i)
		if stack != null and stack.item.build_piece != null and not items.has(stack.item):
			items.append(stack.item)
	return items


func select(item: ItemDefinition) -> bool:
	if item == null or item.build_piece == null or not inventory.has(item.id):
		return false
	_select(item)
	return true


func select_next() -> void:
	var items: Array[ItemDefinition] = available_items()
	if items.is_empty():
		feedback.emit("No building pieces – craft them at a Crafting Table", false)
		return
	_select(items[(items.find(selected) + 1) % items.size()])


func deselect() -> void:
	_select(null)


func rotate_preview() -> void:
	rotation = (rotation + 1) % 4


## Called by the Player every physics tick while building.
func tick(input: InputProvider, builder_position: Vector2) -> void:
	if not active or input == null:
		return
	if input.consume_action(InputProvider.BUILD_NEXT):
		select_next()
	if input.consume_action(InputProvider.BUILD_ROTATE):
		rotate_preview()
	if input.consume_action(InputProvider.CANCEL):
		if selected != null:
			deselect()
			feedback.emit("Placement cancelled", true)
		else:
			exit_requested.emit()
	var place_pressed: bool = input.consume_action(InputProvider.ATTACK)
	var pickup_pressed: bool = input.consume_action(InputProvider.BUILD_PICKUP)
	var pointer: Vector2 = input.get_pointer_world_position()
	if pointer == Vector2.INF:
		pointer = builder_position
	update_preview(pointer, builder_position)
	_set_hovered(grid.piece_at(pointer) if grid != null else null)
	if place_pressed:
		try_place()
	if pickup_pressed:
		try_pick_up(pointer, builder_position)


## Takes the piece under `pointer` back into the inventory (RMB).
func try_pick_up(pointer: Vector2, builder_position: Vector2) -> bool:
	var piece: BuildPiece = grid.piece_at(pointer) if grid != null else null
	if piece == null:
		feedback.emit("Nothing to pick up here", false)
		return false
	if builder_position.distance_to(piece.global_position) > build_range + 80.0:
		feedback.emit("Too far away", false)
		return false
	var blocker: String = grid.removal_blocker(piece)
	if blocker != "":
		feedback.emit(blocker, false)
		return false
	var item: ItemDefinition = piece.source_item
	if item != null and inventory.space_for(item) < 1:
		feedback.emit("Inventory full", false)
		return false
	if piece == hovered:
		_set_hovered(null)
	grid.remove(piece)
	if item != null:
		inventory.add(item, 1)
		picked_up.emit(item)
		feedback.emit("Picked up %s (%d)" % [item.display_name, inventory.get_amount(item.id)], true)
	return true


func _set_hovered(piece: BuildPiece) -> void:
	if piece == hovered:
		return
	if hovered != null and is_instance_valid(hovered):
		hovered.set_hovered(false)
	hovered = piece
	if hovered != null:
		hovered.set_hovered(true)


## Recomputes the placement under `pointer` and moves the ghost there.
func update_preview(pointer: Vector2, builder_position: Vector2) -> void:
	if selected != null and not inventory.has(selected.id):
		_select(null)
	if selected == null or grid == null:
		placement = null
		_remove_preview()
		return
	var def: BuildPieceDefinition = selected.build_piece
	placement = grid.validate(grid.snap(def, pointer, rotation), builder_position, build_range)
	if _ghost == null or _ghost.definition != def:
		_remove_preview()
		_ghost = grid.make_ghost(placement)
		_ghost.name = "BuildPreview"
		grid.add_child(_ghost)
		_overlay = GridOverlay.new()
		_overlay.name = "BuildGridOverlay"
		_overlay.grid = grid
		grid.add_child(_overlay)
	_ghost.configure(def, placement, grid.cell_size, true)
	_ghost.set_valid(placement.valid)
	_overlay.show_target(placement)


## Builds at the current placement if it's valid and an item is left.
func try_place() -> bool:
	if selected == null:
		feedback.emit("Select a building piece first" if not available_items().is_empty()
			else "No building pieces – craft them at a Crafting Table", false)
		return false
	if not inventory.has(selected.id):
		feedback.emit("No %s left" % selected.display_name, false)
		return false
	if placement == null or not placement.valid:
		feedback.emit(placement.reason if placement != null else "Can't build here", false)
		return false
	var item: ItemDefinition = selected
	var piece: BuildPiece = grid.place(placement)
	piece.source_item = item
	piece.play_placed()
	inventory.remove(item.id, 1)
	placed.emit(piece)
	if inventory.has(item.id):
		feedback.emit("Built %s (%d left)" % [item.display_name, inventory.get_amount(item.id)], true)
	else:
		feedback.emit("Built %s – that was the last one" % item.display_name, true)
		_select(_first_available())
	return true


func _select(item: ItemDefinition) -> void:
	if item == selected:
		return
	selected = item
	if item == null:
		_remove_preview()
	selection_changed.emit(item)


func _first_available() -> ItemDefinition:
	var items: Array[ItemDefinition] = available_items()
	return items[0] if not items.is_empty() else null


func _remove_preview() -> void:
	if _ghost != null:
		_ghost.queue_free()
		_ghost = null
	if _overlay != null:
		_overlay.queue_free()
		_overlay = null


func _exit_tree() -> void:
	_remove_preview()
