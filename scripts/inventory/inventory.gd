class_name Inventory
extends Node
## The player's inventory (GDD §6.1): a fixed number of slots, each empty or
## holding one ItemStack. Stackable items fill existing stacks first, then
## empty slots, up to ItemDefinition.max_stack (tools have max_stack 1).
## Behind the backpack's slots (0 .. size() - 1) lie the action bar's own (`bar_at(key)`, only the player has them): a thing
## is on a key or in the backpack, never in both. Counting, adding and taking go through all of them.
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
## Keys of the action bar (0 = a chest).
@export var bar_count: int = 0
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


## Places in the backpack (without the action bar).
func size() -> int:
	return slot_count


## All places: the backpack, then the action bar.
func all_size() -> int:
	return _slots.size()


## The slot of a key of the action bar.
func bar_at(key: int) -> int:
	return slot_count + key


func is_on_bar(index: int) -> bool:
	return index >= slot_count and index < _slots.size()


## May `item` lie in this slot? (Anything in the backpack, only what can be used on a key.)
func takes(index: int, item: ItemDefinition) -> bool:
	return index >= 0 and index < _slots.size() and (index < slot_count or ToolBelt.accepts(item))


## The first empty place of the backpack, -1 = it is full.
func free_place() -> int:
	var at: int = _slots.find(null)
	return at if at < slot_count else -1


## The free key a new weapon, tool or food takes by itself, -1 = none (or it lies on one already).
func _key_for(item: ItemDefinition) -> int:
	if item.weapon == null and item.heals <= 0:
		return -1
	var free: int = -1
	for i: int in range(slot_count, _slots.size()):
		if _slots[i] == null:
			free = i if free < 0 else free
		elif _slots[i].item.id == item.id:
			return -1
	return free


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
	var space: int = item.max_stack if _key_for(item) >= 0 else 0
	for i: int in _slots.size():
		var stack: ItemStack = _slots[i]
		if stack == null:
			space += item.max_stack if i < slot_count else 0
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
	for k: int in _slots.size():  # top up existing stacks first, the one on a key before the others
		var i: int = (k + slot_count) % _slots.size()
		var stack: ItemStack = _slots[i]
		if left > 0 and stack != null and stack.item.id == item.id and stack.space_left() > 0:
			var moved: int = mini(left, stack.space_left())
			stack.amount += moved
			left -= moved
			slot_changed.emit(i)
	while left > 0:  # then open new stacks in empty slots
		var key: int = _key_for(item)
		var i: int = key if key >= 0 else free_place()
		if i < 0:
			break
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


## Takes `amount` away if there is enough: from the action bar first, then the last stacks; of weapons the least enchanted,
## those in the backpack first. Returns false (and changes nothing) otherwise.
func remove(item_id: String, amount: int = 1) -> bool:
	if amount <= 0 or get_amount(item_id) < amount:
		return false
	var left: int = amount
	var order: Array[int] = []
	for i: int in range(_slots.size() - 1, -1, -1):
		if _slots[i] != null and _slots[i].item.id == item_id:
			order.append(i)
	if _slots[order[0]].item.weapon != null:
		order.sort_custom(func(a: int, b: int) -> bool:
			return _slots[a].enchant < _slots[b].enchant or (_slots[a].enchant == _slots[b].enchant and a < b))
	for i: int in order:
		if left > 0 and _slots[i] != null:
			var moved: int = mini(left, _slots[i].amount)
			left -= moved
			_lessen(i, moved)
			while left > 0 and is_on_bar(i) and _slots[i] != null:  # the key was filled up from the backpack
				moved = mini(left, _slots[i].amount)
				left -= moved
				_lessen(i, moved)
	var total: int = get_amount(item_id)
	item_removed.emit(item_id, amount, total)
	changed.emit(item_id, total)
	return true


## A slot loses `amount`. A key that ran out is filled up with the next stack of the same from the backpack.
func _lessen(index: int, amount: int) -> void:
	var stack: ItemStack = _slots[index]
	stack.amount -= amount
	if stack.amount == 0:
		_slots[index] = null
		if is_on_bar(index) and stack.item.weapon == null:
			for i: int in range(slot_count - 1, -1, -1):
				if _slots[i] != null and _slots[i].item.id == stack.item.id:
					_slots[index] = _slots[i]
					_slots[i] = null
					slot_changed.emit(i)
					break
	slot_changed.emit(index)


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


## Drags a stack onto another slot: joins the same items, otherwise swaps the two. What can't lie on a key stays where it
## is: a thing from the bar let go on it goes to a free place beside.
func move(from: int, to: int) -> void:
	var a: ItemStack = get_slot(from)
	if a == null or from == to or not takes(to, a.item):
		return
	var b: ItemStack = _slots[to]
	if b != null and not takes(from, b.item):
		to = free_place()
		if to < 0:
			return
		b = null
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


## The enchantment of an item the player has: the best of his stacks of it.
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
	_lessen(index, amount)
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
			at = maxi(to._key_for(stack.item), -1)
			if at < 0:
				at = to.free_place()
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
	var free: int = free_place()
	if stack == null or stack.amount < 2 or free < 0:
		return false
	var half: int = stack.amount / 2
	stack.amount -= half
	_slots[free] = ItemStack.new(stack.item, half)
	slot_changed.emit(index)
	slot_changed.emit(free)
	return true


## Joins the backpack's stacks and orders them (the action bar stays): weapons and tools, things to wear, food, the rest by kind and name.
func sort() -> void:
	const ORDER: PackedStringArray = ["weapon", "tool", "equipment", "food", "potion", "quest", "resource", "material", "plant", "station", "furniture", "light", "decoration", "build"]
	var totals: Dictionary[String, int] = {}
	var items: Array[ItemDefinition] = []
	var levels: Dictionary[String, Array] = {}  # enchanted weapons keep their level, the best first
	for s: ItemStack in _slots.slice(0, slot_count):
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
	for i: int in slot_count:
		_slots[i] = null
	var at: int = 0
	for item: ItemDefinition in items:
		var left: int = totals[item.id]
		while left > 0:
			var l: Array = levels.get(item.id, [])
			l.sort()
			_slots[at] = ItemStack.new(item, mini(left, item.max_stack), int(l.pop_back()) if not l.is_empty() else 0)
			left -= _slots[at].amount
			at += 1
	for i: int in slot_count:
		slot_changed.emit(i)


func free_slots() -> int:
	return _slots.slice(0, slot_count).count(null)


## Any stored definition with this id (for icons / names).
func get_item(item_id: String) -> ItemDefinition:
	for stack: ItemStack in _slots:
		if stack != null and stack.item.id == item_id:
			return stack.item
	return null


func save_state() -> Dictionary:
	var all: Array = _slots.map(func(s: ItemStack) -> Array:
		return [] if s == null else [s.item.id, s.amount, s.enchant] if s.enchant > 0 else [s.item.id, s.amount])
	return {"slots": all} if bar_count == 0 else {"slots": all.slice(0, slot_count), "bar": all.slice(slot_count)}


## (A journey from before the action bar had its own places has no "bar": ToolBelt.load_state() moves its things there.)
func load_state(state: Dictionary) -> void:
	var ids: Dictionary[String, bool] = {}
	for s: ItemStack in _slots:
		if s != null:
			ids[s.item.id] = true
	_slots.fill(null)
	var saved: Array = (state.get("slots", []) as Array).slice(0, slot_count)
	saved.resize(slot_count)
	saved.append_array(state.get("bar", []))
	for i: int in mini(saved.size(), _slots.size()):
		var entry: Array = saved[i] if saved[i] != null else []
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
	slot_count = maxi(slot_count, 0)
	if _slots.size() != slot_count + bar_count:
		_slots.resize(slot_count + bar_count)
