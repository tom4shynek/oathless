class_name RecipeDefinition
extends Resource
## One crafting recipe (GDD §6.3): ingredients -> result. Lives in data/recipes/;
## a CraftingStation lists the recipes it offers.

@export var id: String = ""
@export var result: ItemDefinition
@export var result_amount: int = 1
@export var ingredients: Array[ItemAmount] = []
## Groups recipes in the crafting list ("Building", "Tools" …).
@export var category: String = "Building"
