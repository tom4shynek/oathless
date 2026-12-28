class_name ToolBelt
extends Node
## The action bar: what lies on the keys 1..N and which weapon is in hand. The
## things themselves lie in the player's Inventory, in the slots behind the
## backpack (Inventory.bar_at): what is on a key is not in the backpack.
## The Player reacts to `tool_changed` (weapon for attacks, sprites).

signal tool_changed(index: int, item: ItemDefinition)
## Something on the keys is not what it was (or not as many).
signal slots_changed

## What lies on the keys 1, 2, 3 … at the start, if he has it (null = whatever comes).
@export var start_items: Array[ItemDefinition] = []
@export var inventory: Inventory
## Slot selected at start (0-based).
@export var start_slot: int = 0

## The items on the keys (null = empty): weapons and tools to hold, food to eat, things to put up. A copy to look at.
var slots: Array[ItemDefinition]:
	get:
		var out: Array[ItemDefinition] = []
		for i: int in size():
			out.append(item_at(i))
		return out
var selected: int = -1
## Slot selected before the current one (Esc in building mode goes back to it).
var previous: int = -1

var _held: ItemStack  # the very thing in hand: the hand goes with it from key to key


func _ready() -> void:
	for i: int in mini(start_items.size(), size()):
		if start_items[i] != null:
			inventory.move(inventory.slot_of(start_items[i].id), inventory.bar_at(i))
	inventory.slot_changed.connect(_on_slot_changed)
	select(start_slot)


func size() -> int:
	return inventory.bar_count if inventory != null else 0


func stack_at(index: int) -> ItemStack:
	return inventory.get_slot(inventory.bar_at(index)) if index >= 0 and index < size() else null


func item_at(index: int) -> ItemDefinition:
	var stack: ItemStack = stack_at(index)
	return stack.item if stack != null else null


## Selects a slot if there is a weapon or tool on it. Returns true on success.
func select(index: int) -> bool:
	var stack: ItemStack = stack_at(index)
	if stack == null or stack.item.weapon == null:
		return false
	if index != selected:
		previous = selected
		selected = index
	if stack != _held:
		_held = stack
		tool_changed.emit(index, stack.item)
	return true


## Can this kind of item sit on the bar at all?
static func accepts(item: ItemDefinition) -> bool:
	return item != null and (item.weapon != null or item.heals > 0 or BuildPieceDefinition.of_item(item) != null)


## Moves a thing he has to a key, from the backpack or another key; what was there goes where it came from.
## null = the key's thing goes to the backpack. False = he has none, or there is no room.
func bind(index: int, item: ItemDefinition) -> bool:
	if index < 0 or index >= size():
		return false
	var to: int = inventory.bar_at(index)
	if item == null:
		var free: int = inventory.free_place()
		if stack_at(index) == null or free < 0:
			return false
		inventory.move(to, free)
		return true
	var on: int = slots.find(item)
	var from: int = inventory.bar_at(on) if on >= 0 else inventory.slot_of(item.id)
	if from < 0 or not accepts(item):
		return false
	inventory.move(from, to)
	return true


func _on_slot_changed(index: int) -> void:
	if not inventory.is_on_bar(index):
		return
	slots_changed.emit()
	_keep_hand()


## The hand keeps its weapon, on whichever key it lies now. One that left the bar is replaced by what came to its key, else by
## the next weapon there; an empty hand takes the first that comes. (The hammer only by its key: it opens the building.)
func _keep_hand() -> void:
	var was: ItemStack = _held
	if was != null:
		for i: int in size():
			if stack_at(i) == was:
				selected = i
				return
	_held = null
	for i: int in [selected] + range(size()):
		var item: ItemDefinition = item_at(i)
		if item != null and item.id != BuildMode.HAMMER and select(i):
			return
	selected = -1
	if was != null:
		tool_changed.emit(-1, null)


func is_available(index: int) -> bool:
	return stack_at(index) != null


func selected_item() -> ItemDefinition:
	return _held.item if _held != null else null


## How far the weapon in hand is enchanted.
func held_enchant() -> int:
	return _held.enchant if _held != null else 0


func save_state() -> Dictionary:
	return {"slots": slots.map(func(i: ItemDefinition) -> String: return i.id if i != null else ""), "selected": selected}


## After the inventory. A journey from before the bar had its own places: its keys only named things that lay in the
## backpack, now they move out of it.
func load_state(state: Dictionary) -> void:
	var saved: Array = state.get("slots", [])
	for i: int in mini(size(), saved.size()):
		if stack_at(i) == null and str(saved[i]) != "":
			var from: int = inventory.slot_of(str(saved[i]))
			if from >= 0 and not inventory.is_on_bar(from):
				inventory.move(from, inventory.bar_at(i))
	slots_changed.emit()
	_held = null
	selected = -1
	previous = -1
	if select(int(state.get("selected", -1))):
		return
	for i: int in size():
		if select(i):
			return
	tool_changed.emit(-1, null)
