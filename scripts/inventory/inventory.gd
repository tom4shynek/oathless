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
## A weapon in a slot was enchanted to `level`.
signal enchanted(index: int, item: ItemDefinition, level: int)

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


## The enchantment of an item the player has: the best of his stacks of it (the hand and the action bar know items, not slots).
func enchant_of(item_id: String) -> int:
	var best: int = 0
	for stack: ItemStack in _slots:
		if stack != null and stack.item.id == item_id:
			best = maxi(best, stack.enchant)
	return best


## The slot of an item the player has, the best enchanted one first (-1 = none).
func slot_of(item_id: String) -> int:
	var found: int = -1
	for i: int in _slots.size():
		if _slots[i] != null and _slots[i].item.id == item_id and (found < 0 or _slots[i].enchant > _slots[found].enchant):
			found = i
	return found


## Would the stone in slot `stone` enchant the weapon in slot `target`?
func can_enchant(stone: int, target: int) -> bool:
	var s: ItemStack = get_slot(stone)
	var w: ItemStack = get_slot(target)
	return s != null and w != null and stone != target and s.item.enchant_power > 0 and w.item.enchantable() \
		and w.enchant < ItemDefinition.MAX_ENCHANT


## Uses one stone from slot `stone` on the weapon in slot `target`: its enchantment rises (to at most +9).
## False (and nothing happens) when the two don't go together or the weapon is already at +9.
func enchant(stone: int, target: int) -> bool:
	if not can_enchant(stone, target):
		return false
	var w: ItemStack = _slots[target]
	var power: int = _slots[stone].item.enchant_power
	w.enchant = mini(w.enchant + power, ItemDefinition.MAX_ENCHANT)
	slot_changed.emit(target)
	remove_at(stone)
	enchanted.emit(target, w.item, w.enchant)
	return true


## Sets a weapon's enchantment straight away (tools for trying things out; the game goes through enchant()).
func set_enchant(index: int, level: int) -> void:
	var stack: ItemStack = get_slot(index)
	if stack == null or not stack.item.enchantable():
		return
	stack.enchant = clampi(level, 0, ItemDefinition.MAX_ENCHANT)
	slot_changed.emit(index)
	changed.emit(stack.item.id, get_amount(stack.item.id))


## Takes `amount` from one slot.
func remove_at(index: int, amount: int = 1) -> bool:
	var stack: ItemStack = get_slot(index)
	if stack == null or amount <= 0 or stack.amount < amount:
		return false
	stack.amount -= amount
	if stack.amount == 0:
		_slots[index] = null
	slot_changed.emit(index)
	var total: int = get_amount(stack.item.id)
	item_removed.emit(stack.item.id, amount, total)
	changed.emit(stack.item.id, total)
	return true


## Hands the stack in slot `index` over to another inventory (a chest): into its slot `at` (what lies there comes
## back, the same things join), or wherever there is room (-1). False = nothing could go.
func hand_over(index: int, to: Inventory, at: int = -1) -> bool:
	var stack: ItemStack = get_slot(index)
	if stack == null or to == self:
		return false
	var there: ItemStack = to.get_slot(at)
	if at < 0:
		if stack.enchant > 0 or stack.item.max_stack == 1:  # a weapon goes whole, its enchantment with it
			at = to._slots.find(null)
			if at < 0:
				return false
		else:
			var gone: int = stack.amount - to.add(stack.item, stack.amount)
			return gone > 0 and remove_at(index, gone)
	elif there != null and there.item.id == stack.item.id and there.space_left() > 0:
		var moved: int = mini(stack.amount, there.space_left())
		there.amount += moved
		to._came(at, there.item, moved)
		return remove_at(index, moved)
	_slots[index] = there
	to._slots[at] = stack
	_went(index, stack)
	to._came(at, stack.item, stack.amount)
	if there != null:
		to._went(at, there)
		_came(index, there.item, there.amount)
	return true


func _came(index: int, item: ItemDefinition, amount: int) -> void:
	slot_changed.emit(index)
	var total: int = get_amount(item.id)
	item_added.emit(item, amount, total)
	changed.emit(item.id, total)


func _went(index: int, stack: ItemStack) -> void:
	slot_changed.emit(index)
	var total: int = get_amount(stack.item.id)
	item_removed.emit(stack.item.id, stack.amount, total)
	changed.emit(stack.item.id, total)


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
	const ORDER: PackedStringArray = ["weapon", "tool", "equipment", "food", "potion", "quest", "resource", "material", "plant", "station", "furniture", "light", "decoration", "build"]
	var totals: Dictionary[String, int] = {}
	var items: Array[ItemDefinition] = []
	var levels: Dictionary[String, Array] = {}  # enchanted weapons keep their level, the best first
	for s: ItemStack in _slots:
		if s != null:
			if s.enchant > 0:
				var l: Array = levels.get_or_add(s.item.id, [])
				l.append(s.enchant)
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
			var l: Array = levels.get(item.id, [])
			l.sort()
			_slots[at] = ItemStack.new(item, mini(left, item.max_stack), int(l.pop_back()) if not l.is_empty() else 0)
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
	return {"slots": _slots.map(func(s: ItemStack) -> Array:
		return [] if s == null else [s.item.id, s.amount, s.enchant] if s.enchant > 0 else [s.item.id, s.amount])}


func load_state(state: Dictionary) -> void:
	var ids: Dictionary[String, bool] = {}
	for s: ItemStack in _slots:
		if s != null:
			ids[s.item.id] = true
	_slots.fill(null)
	var saved: Array = state.get("slots", [])
	for i: int in mini(saved.size(), _slots.size()):
		var entry: Array = saved[i] as Array
		var item: ItemDefinition = ItemDefinition.by_id(str(entry[0])) if entry.size() >= 2 else null
		if item != null and int(entry[1]) > 0:
			var level: int = clampi(int(entry[2]), 0, ItemDefinition.MAX_ENCHANT) if entry.size() > 2 and item.enchantable() else 0
			_slots[i] = ItemStack.new(item, mini(int(entry[1]), item.max_stack), level)
			ids[item.id] = true
	for i: int in _slots.size():
		slot_changed.emit(i)
	for id: String in ids:
		changed.emit(id, get_amount(id))


func _resize() -> void:
	if _slots.size() != slot_count:
		_slots.resize(maxi(slot_count, 0))
