class_name Crafting
extends Node
## Turns things from the backpack into other things by the recipes in
## data/recipes. Knows nothing of stations in the world or of the window: they
## ask it what can be made and tell it to make it. What he wears counts as a
## material too: a better tier is made on him.

signal crafted(recipe: RecipeDefinition, times: int)

var inventory: Inventory
var equipment: Equipment
var recipes: Array[RecipeDefinition] = []
## func(recipe, station id) -> bool: does the player know it yet, and is it made here? (Story: some stations are made with the people of the camp.)
var offers: Callable = func(_r: RecipeDefinition, at: String) -> bool: return not at.begins_with("npc_")


func setup(p_inventory: Inventory, p_equipment: Equipment = null) -> void:
	inventory = p_inventory
	equipment = p_equipment
	recipes = RecipeDefinition.load_all()


func at_station(station_id: String) -> Array[RecipeDefinition]:
	return recipes.filter(func(r: RecipeDefinition) -> bool: return r.stations.has(station_id) and offers.call(r, station_id))


func recipe(id: String) -> RecipeDefinition:
	for r: RecipeDefinition in recipes:
		if r.id == id:
			return r
	return null


## How many he has, in the backpack and on him.
func have(item: ItemDefinition) -> int:
	return inventory.get_amount(item.id) + (1 if equipment != null and equipment.slot_of(item.id) != "" else 0)


## Where the piece is worn that this recipe would have to take off him ("" = the backpack is enough).
func _worn_piece(r: RecipeDefinition, count: int) -> String:
	for item: ItemDefinition in r.ingredients:
		if equipment != null and inventory.get_amount(item.id) < r.ingredients[item] * count:
			return equipment.slot_of(item.id)
	return ""


## How many times the materials in the backpack are enough for.
func times(r: RecipeDefinition) -> int:
	var most: int = 999
	for item: ItemDefinition in r.ingredients:
		most = mini(most, have(item) / r.ingredients[item])
	return most


## Is there room for the result, counting the places that the used materials leave?
func has_room(r: RecipeDefinition, count: int = 1) -> bool:
	if inventory.can_add(r.result, r.amount * count) or _worn_piece(r, count) != "":
		return true
	var after: Inventory = Inventory.new()
	after.slot_count = inventory.size()
	after.bar_count = inventory.bar_count
	after._resize()
	for i: int in inventory.all_size():
		var stack: ItemStack = inventory.get_slot(i)
		if stack != null:
			after.put(i, ItemStack.new(stack.item, stack.amount))
	for item: ItemDefinition in r.ingredients:
		after.remove(item.id, r.ingredients[item] * count)
	var fits: bool = after.can_add(r.result, r.amount * count)
	after.free()
	return fits


func can_craft(r: RecipeDefinition, count: int = 1) -> bool:
	return count > 0 and times(r) >= count and has_room(r, count)


## False (and nothing happens) when something is missing or there is no room.
func craft(r: RecipeDefinition, count: int = 1) -> bool:
	if not can_craft(r, count):
		return false
	var slot: String = _worn_piece(r, count)
	for item: ItemDefinition in r.ingredients:
		var need: int = r.ingredients[item] * count
		inventory.remove(item.id, mini(need, inventory.get_amount(item.id)))
	if slot == "":
		inventory.add(r.result, r.amount * count)
	elif equipment.fits(r.result, slot):
		equipment.remake(slot, r.result)
		if count > 1:
			inventory.add(r.result, count - 1)
	crafted.emit(r, count)
	return true
