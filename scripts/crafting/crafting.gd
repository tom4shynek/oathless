class_name Crafting
extends Node
## Turns things from the backpack into other things by the recipes in
## data/recipes. Knows nothing of stations in the world or of the window: they
## ask it what can be made and tell it to make it.

signal crafted(recipe: RecipeDefinition, times: int)

var inventory: Inventory
var recipes: Array[RecipeDefinition] = []


func setup(p_inventory: Inventory) -> void:
	inventory = p_inventory
	recipes = RecipeDefinition.load_all()


func at_station(station_id: String) -> Array[RecipeDefinition]:
	return recipes.filter(func(r: RecipeDefinition) -> bool: return r.stations.has(station_id))


func recipe(id: String) -> RecipeDefinition:
	for r: RecipeDefinition in recipes:
		if r.id == id:
			return r
	return null


## How many times the materials in the backpack are enough for.
func times(r: RecipeDefinition) -> int:
	var most: int = 999
	for item: ItemDefinition in r.ingredients:
		most = mini(most, inventory.get_amount(item.id) / r.ingredients[item])
	return most


## Is there room for the result, counting the places that the used materials leave?
func has_room(r: RecipeDefinition, count: int = 1) -> bool:
	if inventory.can_add(r.result, r.amount * count):
		return true
	var after: Inventory = Inventory.new()
	after.slot_count = inventory.size()
	after._resize()
	for i: int in inventory.size():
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
	for item: ItemDefinition in r.ingredients:
		inventory.remove(item.id, r.ingredients[item] * count)
	inventory.add(r.result, r.amount * count)
	crafted.emit(r, count)
	return true
