class_name ToolBelt
extends Node
## The hotbar's data: which inventory items sit on keys 1..N and which one is
## in hand. Holds references to items in the player's Inventory – it never
## stores items itself; a tool not in the inventory can't be selected.
## The Player reacts to `tool_changed` (weapon for attacks, sprites).

signal tool_changed(index: int, item: ItemDefinition)
## Other items sit on the keys now.
signal slots_changed

## Items bound to the keys 1, 2, 3 … (null = empty): weapons and tools to hold, food to eat, things to put up.
@export var slots: Array[ItemDefinition] = []
@export var inventory: Inventory
## Slot selected at start (0-based).
@export var start_slot: int = 0

var selected: int = -1
## Slot selected before the current one (Esc in building mode goes back to it).
var previous: int = -1


func _ready() -> void:
	slots = slots.duplicate()  # the scene's array is shared
	slots.resize(maxi(slots.size(), InputProvider.HOTBAR_SLOTS))
	if inventory != null:
		inventory.item_added.connect(_on_item_added)
		inventory.item_removed.connect(_on_item_removed)
	select(start_slot)


## Selects a slot if it holds a tool the player owns. Returns true on success.
func select(index: int) -> bool:
	if not is_available(index) or slots[index].weapon == null:
		return false
	if index != selected:
		previous = selected
		selected = index
		tool_changed.emit(index, slots[index])
	return true


## Can this kind of item sit on the bar at all?
static func accepts(item: ItemDefinition) -> bool:
	return item != null and (item.weapon != null or item.heals > 0 or BuildPieceDefinition.of_item(item) != null)


## Puts an item on a key (null = clears it); it leaves the key it was on.
func bind(index: int, item: ItemDefinition) -> void:
	if index < 0 or index >= slots.size() or (item != null and not accepts(item)):
		return
	var held: ItemDefinition = selected_item()
	var before: int = slots.find(item) if item != null else -1
	if before >= 0:
		slots[before] = slots[index]  # two keys trade places
	slots[index] = item
	slots_changed.emit()
	if held != null and slots.has(held):  # stay with the weapon, wherever it went
		selected = slots.find(held)
	if selected_item() != held:
		tool_changed.emit(selected, selected_item())


## A new weapon, tool or food takes the first free key by itself; a weapon goes to an empty hand (or one holding food).
func _on_item_added(item: ItemDefinition, _amount: int, _total: int) -> void:
	if (item.weapon != null or item.heals > 0) and not slots.has(item) and slots.has(null):
		bind(slots.find(null), item)
		if item.weapon != null and (selected_item() == null or selected_item().weapon == null):
			select(slots.find(item))


## A weapon that went into something else, or the last station or chest put up, leaves its key; the hand takes the next one.
func _on_item_removed(item_id: String, _amount: int, total: int) -> void:
	if total > 0:
		return
	for i: int in slots.size():
		if slots[i] == null or slots[i].id != item_id or (slots[i].weapon == null and slots[i].heals > 0):
			continue
		slots[i] = null
		slots_changed.emit()
		if i == selected:
			selected = -1
			for k: int in slots.size():
				if select(k):
					return
			tool_changed.emit(-1, null)


func is_available(index: int) -> bool:
	if index < 0 or index >= slots.size() or slots[index] == null:
		return false
	return inventory == null or inventory.has(slots[index].id)


func selected_item() -> ItemDefinition:
	return slots[selected] if selected >= 0 and selected < slots.size() else null


func save_state() -> Dictionary:
	return {"slots": slots.map(func(i: ItemDefinition) -> String: return i.id if i != null else ""), "selected": selected}


## After the inventory: only what he owns can be taken in hand.
func load_state(state: Dictionary) -> void:
	var saved: Array = state.get("slots", [])
	for i: int in slots.size():
		var item: ItemDefinition = ItemDefinition.by_id(str(saved[i])) if i < saved.size() else null
		slots[i] = item if accepts(item) else null
	slots_changed.emit()
	selected = -1
	previous = -1
	if select(int(state.get("selected", -1))):
		return
	for i: int in slots.size():
		if select(i):
			return
	tool_changed.emit(-1, null)
