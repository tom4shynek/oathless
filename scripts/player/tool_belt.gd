class_name ToolBelt
extends Node
## The hotbar's data: which inventory items sit on keys 1..N and which one is
## in hand. Holds references to items in the player's Inventory – it never
## stores items itself; a tool not in the inventory can't be selected.
## The Player reacts to `tool_changed` (weapon for attacks, sprites).

signal tool_changed(index: int, item: ItemDefinition)

## Items bound to slots 1, 2, 3 … (sword, pickaxe, axe).
@export var slots: Array[ItemDefinition] = []
@export var inventory: Inventory
## Slot selected at start (0-based).
@export var start_slot: int = 0

var selected: int = -1
## Slot selected before the current one (Esc in building mode goes back to it).
var previous: int = -1


func _ready() -> void:
	select(start_slot)


## Selects a slot if it holds a tool the player owns. Returns true on success.
func select(index: int) -> bool:
	if not is_available(index):
		return false
	if index != selected:
		previous = selected
		selected = index
		tool_changed.emit(index, slots[index])
	return true


func is_available(index: int) -> bool:
	if index < 0 or index >= slots.size() or slots[index] == null:
		return false
	return inventory == null or inventory.has(slots[index].id)


func selected_item() -> ItemDefinition:
	return slots[selected] if selected >= 0 and selected < slots.size() else null
