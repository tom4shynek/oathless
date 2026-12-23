class_name Equipment
extends Node
## What the player wears (GDD §6.1). Pieces move here from the Inventory and
## back; their bonuses and complete sets go to PlayerStats, and the armour
## shows on the hero. The weapon in hand is the ToolBelt's business.

signal changed
## Another look from the wardrobe, what he wears is the same.
signal looks_changed

## Slot id -> the kind of EquipmentDefinition.slot it takes.
const SLOTS: Dictionary[String, String] = {
	"head": "head", "chest": "chest", "legs": "legs", "feet": "feet", "hands": "hands",
	"amulet": "amulet", "ring_1": "ring", "ring_2": "ring", "shield": "shield",
}

@export var inventory: Inventory
@export var stats: PlayerStats
## The hero model to dress (null in tests without looks).
@export var hero: Node3D

## The looks over it all (null in tests without them).
var wardrobe: Wardrobe:
	set(value):
		wardrobe = value
		wardrobe.changed.connect(func() -> void:
			if hero != null:
				show_on(hero)
			looks_changed.emit())

var _worn: Dictionary[String, ItemDefinition] = {}


func get_item(slot: String) -> ItemDefinition:
	return _worn.get(slot, null)


func fits(item: ItemDefinition, slot: String) -> bool:
	return item != null and item.equipment != null and SLOTS.get(slot, "") == item.equipment.slot


## Where `item` would go: a free slot of its kind, else the first one ("" = nowhere).
func slot_for(item: ItemDefinition) -> String:
	var first: String = ""
	for slot: String in SLOTS:
		if fits(item, slot):
			if not _worn.has(slot):
				return slot
			if first == "":
				first = slot
	return first


## Puts on what lies in the inventory slot `index`; what was worn there goes back.
func equip_from(index: int, slot: String = "") -> bool:
	var stack: ItemStack = inventory.get_slot(index)
	if stack == null:
		return false
	var item: ItemDefinition = stack.item
	var to: String = slot if slot != "" else slot_for(item)
	if not fits(item, to):
		return false
	var old: ItemDefinition = get_item(to)
	inventory.put(index, ItemStack.new(old, 1) if old != null else null)
	_worn[to] = item
	_apply()
	return true


## Takes a piece off into the inventory (slot `index` if it is free). False = no room.
func unequip(slot: String, index: int = -1) -> bool:
	var item: ItemDefinition = get_item(slot)
	if item == null:
		return false
	if index >= 0 and inventory.get_slot(index) == null:
		inventory.put(index, ItemStack.new(item, 1))
	elif inventory.can_add(item):
		inventory.add(item)
	else:
		return false
	_worn.erase(slot)
	_apply()
	return true


## The slot where a thing with this id is worn ("" = it is not).
func slot_of(item_id: String) -> String:
	for slot: String in _worn:
		if _worn[slot].id == item_id:
			return slot
	return ""


## What was worn there has become something else (a better tier of it).
func remake(slot: String, item: ItemDefinition) -> void:
	_worn[slot] = item
	_apply()


## Does he wear something of `material` (in this slot)?
func wears(material: String, slot: String = "") -> bool:
	for s: String in _worn:
		if (slot == "" or s == slot) and _worn[s].equipment.material == material:
			return true
	return false


func pieces_of(set_def: EquipmentSet) -> int:
	var n: int = 0
	for slot: String in _worn:
		if set_def.pieces.has(_worn[slot].id):
			n += 1
	return n


func total_bonus() -> Dictionary:
	var sum: Dictionary = {}
	var sets: Array[EquipmentSet] = []
	for slot: String in _worn:
		var e: EquipmentDefinition = _worn[slot].equipment
		PlayerStats.add(sum, e.bonus)
		if e.set_bonus != null and not sets.has(e.set_bonus):
			sets.append(e.set_bonus)
	for s: EquipmentSet in sets:
		if pieces_of(s) >= s.pieces.size():
			PlayerStats.add(sum, s.bonus)
	return sum


func _apply() -> void:
	stats.set_bonus(&"equipment", total_bonus())
	if hero != null:
		show_on(hero)
	changed.emit()


## Dresses any copy of the hero model in what is worn (the game's one, the one on the character sheet).
func show_on(model: Node3D) -> void:
	var ids: PackedStringArray = []
	for slot: String in _worn:
		if HeroOutfit.PIECES.has(_worn[slot].id):
			ids.append(_worn[slot].id)
	HeroOutfit.dress(model, ids)
	var shield: CosmeticDefinition = wardrobe.worn_at("shield") if wardrobe != null else null
	HeroOutfit.hold_shield(model, get_item("shield"), shield)
	if wardrobe != null:
		CosmeticLook.dress(model, wardrobe)


func save_state() -> Dictionary:
	var out: Dictionary = {}
	for slot: String in _worn:
		out[slot] = _worn[slot].id
	return out


func load_state(state: Dictionary) -> void:
	_worn.clear()
	for slot: String in state:
		var item: ItemDefinition = ItemDefinition.by_id(str(state[slot]))
		if fits(item, slot):
			_worn[slot] = item
	_apply()
