class_name Inventory
extends Node
## The player's inventory (GDD §6.1): a fixed number of slots, each empty or
## holding one ItemStack. Stackable items fill existing stacks first, then
## empty slots, up to ItemDefinition.max_stack (tools have max_stack 1).
##
## The single place items are stored – pickups add here, the HUD and the
## tool belt read from here. UI only listens to the signals below.

## One slot's contents changed (UI redraws just that slot).
signal slot_changed(index: int)
## Items were added (GDD §11.5 `item_added`); total = new count of that item.
signal item_added(item: ItemDefinition, amount: int, total: int)
signal item_removed(item_id: String, amount: int, total: int)
## The total count of one item changed.
signal changed(item_id: String, total: int)

@export var slot_count: int = 24
## Put into the inventory when it starts (one of each; repeat for more).
@export var starting_items: Array[ItemDefinition] = []

var _slots: Array[ItemStack] = []


func _init() -> void:
	_resize()


func _ready() -> void:
	_resize()
	for item: ItemDefinition in starting_items:
		if item != null:
			add(item, 1)


func size() -> int:
	return _slots.size()


## The stack in a slot, or null if the slot is empty.
func get_slot(index: int) -> ItemStack:
	return _slots[index] if index >= 0 and index < _slots.size() else null


func get_amount(item_id: String) -> int:
	var total: int = 0
	for stack: ItemStack in _slots:
		if stack != null and stack.item.id == item_id:
			total += stack.amount
	return total


func has(item_id: String, amount: int = 1) -> bool:
	return get_amount(item_id) >= amount


## How many more of `item` fit.
func space_for(item: ItemDefinition) -> int:
	var space: int = 0
	for stack: ItemStack in _slots:
		if stack == null:
			space += item.max_stack
		elif stack.item.id == item.id:
			space += stack.space_left()
	return space


func can_add(item: ItemDefinition, amount: int = 1) -> bool:
	return item != null and amount > 0 and space_for(item) >= amount


## Adds as many as fit; returns how many did NOT fit (0 = all stored).
func add(item: ItemDefinition, amount: int = 1) -> int:
	if item == null or amount <= 0:
		return amount
	var left: int = amount
	for i: int in _slots.size():  # top up existing stacks first
		var stack: ItemStack = _slots[i]
		if left > 0 and stack != null and stack.item.id == item.id and stack.space_left() > 0:
			var moved: int = mini(left, stack.space_left())
			stack.amount += moved
			left -= moved
			slot_changed.emit(i)
	for i: int in _slots.size():  # then open new stacks in empty slots
		if left > 0 and _slots[i] == null:
			var moved: int = mini(left, item.max_stack)
			_slots[i] = ItemStack.new(item, moved)
			left -= moved
			slot_changed.emit(i)
	var added: int = amount - left
	if added > 0:
		var total: int = get_amount(item.id)
		item_added.emit(item, added, total)
		changed.emit(item.id, total)
	return left


## Takes `amount` away (last stacks first) if there is enough. Returns false
## (and changes nothing) otherwise.
func remove(item_id: String, amount: int = 1) -> bool:
	if amount <= 0 or get_amount(item_id) < amount:
		return false
	var left: int = amount
	for i: int in range(_slots.size() - 1, -1, -1):
		var stack: ItemStack = _slots[i]
		if left > 0 and stack != null and stack.item.id == item_id:
			var moved: int = mini(left, stack.amount)
			stack.amount -= moved
			left -= moved
			if stack.amount == 0:
				_slots[i] = null
			slot_changed.emit(i)
	var total: int = get_amount(item_id)
	item_removed.emit(item_id, amount, total)
	changed.emit(item_id, total)
	return true


## Any stored definition with this id (for icons / names).
func get_item(item_id: String) -> ItemDefinition:
	for stack: ItemStack in _slots:
		if stack != null and stack.item.id == item_id:
			return stack.item
	return null


func _resize() -> void:
	if _slots.size() != slot_count:
		_slots.resize(maxi(slot_count, 0))
