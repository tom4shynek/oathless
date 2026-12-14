class_name Crafting
extends RefCounted
## Crafting rules against the player's Inventory (the only item store).
## Stateless: UI asks can_craft() / missing(), and calls craft().


## Ingredients the inventory lacks, with the amount still needed.
static func missing(recipe: RecipeDefinition, inventory: Inventory) -> Array[ItemAmount]:
	var lacking: Array[ItemAmount] = []
	for need: ItemAmount in recipe.ingredients:
		var short: int = need.amount - inventory.get_amount(need.item.id)
		if short > 0:
			var entry: ItemAmount = ItemAmount.new()
			entry.item = need.item
			entry.amount = short
			lacking.append(entry)
	return lacking


static func has_ingredients(recipe: RecipeDefinition, inventory: Inventory) -> bool:
	return missing(recipe, inventory).is_empty()


## Room for the result (conservative: ignores slots the ingredients would free).
static func has_room(recipe: RecipeDefinition, inventory: Inventory) -> bool:
	return inventory.space_for(recipe.result) >= recipe.result_amount


static func can_craft(recipe: RecipeDefinition, inventory: Inventory) -> bool:
	return recipe != null and recipe.result != null and has_ingredients(recipe, inventory) \
		and has_room(recipe, inventory)


## Takes the ingredients and adds the result. All-or-nothing: on any failure
## the inventory is left as it was. Returns true when crafted.
static func craft(recipe: RecipeDefinition, inventory: Inventory) -> bool:
	if not can_craft(recipe, inventory):
		return false
	for need: ItemAmount in recipe.ingredients:
		inventory.remove(need.item.id, need.amount)
	var left: int = inventory.add(recipe.result, recipe.result_amount)
	if left > 0:  # should not happen after has_room(); roll back to be safe
		inventory.remove(recipe.result.id, recipe.result_amount - left)
		for need: ItemAmount in recipe.ingredients:
			inventory.add(need.item, need.amount)
		return false
	return true
