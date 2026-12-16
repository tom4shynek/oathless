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


## Puts a stack (or null = nothing) into a slot, replacing what was there.
func put(index: int, stack: ItemStack) -> void:
	if index < 0 or index >= _slots.size():
		return
	var old: ItemStack = _slots[index]
	_slots[index] = stack
	slot_changed.emit(index)
	for s: ItemStack in [old, stack]:
		if s != null:
			changed.emit(s.item.id, get_amount(s.item.id))


## Drags a stack onto another slot: joins the same items, otherwise swaps the two.
func move(from: int, to: int) -> void:
	var a: ItemStack = get_slot(from)
	if a == null or from == to or to < 0 or to >= _slots.size():
		return
	var b: ItemStack = _slots[to]
	if b != null and b.item.id == a.item.id and b.space_left() > 0:
		var moved: int = mini(a.amount, b.space_left())
		b.amount += moved
		a.amount -= moved
		if a.amount == 0:
			_slots[from] = null
	else:
		_slots[from] = b
		_slots[to] = a
	slot_changed.emit(from)
	slot_changed.emit(to)


## Puts half of a stack into the first empty slot.
func split(index: int) -> bool:
	var stack: ItemStack = get_slot(index)
	var free: int = _slots.find(null)
	if stack == null or stack.amount < 2 or free < 0:
		return false
	var half: int = stack.amount / 2
	stack.amount -= half
	_slots[free] = ItemStack.new(stack.item, half)
	slot_changed.emit(index)
	slot_changed.emit(free)
	return true


## Joins stacks and orders them: weapons and tools, things to wear, food, the rest by kind and name.
func sort() -> void:
	const ORDER: PackedStringArray = ["weapon", "tool", "equipment", "food", "potion", "quest", "resource", "material", "plant"]
	var totals: Dictionary[String, int] = {}
	var items: Array[ItemDefinition] = []
	for s: ItemStack in _slots:
		if s != null:
			if not totals.has(s.item.id):
				items.append(s.item)
			totals[s.item.id] = totals.get(s.item.id, 0) + s.amount
	items.sort_custom(func(a: ItemDefinition, b: ItemDefinition) -> bool:
		var ka: int = ORDER.find(a.category)
		var kb: int = ORDER.find(b.category)
		if ka != kb:
			return ka < kb
		return a.rarity > b.rarity if a.rarity != b.rarity else a.display_name < b.display_name)
	_slots.fill(null)
	var at: int = 0
	for item: ItemDefinition in items:
		var left: int = totals[item.id]
		while left > 0:
			_slots[at] = ItemStack.new(item, mini(left, item.max_stack))
			left -= _slots[at].amount
			at += 1
	for i: int in _slots.size():
		slot_changed.emit(i)


func free_slots() -> int:
	return _slots.count(null)


## Any stored definition with this id (for icons / names).
func get_item(item_id: String) -> ItemDefinition:
	for stack: ItemStack in _slots:
		if stack != null and stack.item.id == item_id:
			return stack.item
	return null


func save_state() -> Dictionary:
	return {"slots": _slots.map(func(s: ItemStack) -> Array: return [s.item.id, s.amount] if s != null else [])}


func load_state(state: Dictionary) -> void:
	var ids: Dictionary[String, bool] = {}
	for s: ItemStack in _slots:
		if s != null:
			ids[s.item.id] = true
	_slots.fill(null)
	var saved: Array = state.get("slots", [])
	for i: int in mini(saved.size(), _slots.size()):
		var item: ItemDefinition = ItemDefinition.by_id(str(saved[i][0])) if (saved[i] as Array).size() == 2 else null
		if item != null and int(saved[i][1]) > 0:
			_slots[i] = ItemStack.new(item, mini(int(saved[i][1]), item.max_stack))
			ids[item.id] = true
	for i: int in _slots.size():
		slot_changed.emit(i)
	for id: String in ids:
		changed.emit(id, get_amount(id))


func _resize() -> void:
	if _slots.size() != slot_count:
		_slots.resize(maxi(slot_count, 0))
