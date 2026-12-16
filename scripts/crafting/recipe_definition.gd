class_name RecipeDefinition
extends Resource
## One recipe: what goes in, what comes out and at which stations.

const DIR: String = "res://data/recipes/"

@export var id: String = ""
## Place in the list, lowest first.
@export var order: int = 0
## Ids of the stations that know it.
@export var stations: PackedStringArray = []
@export var result: ItemDefinition
@export var amount: int = 1
@export var ingredients: Dictionary[ItemDefinition, int] = {}
@export var experience: int = 2


static func load_all() -> Array[RecipeDefinition]:
	var out: Array[RecipeDefinition] = []
	for file: String in DirAccess.get_files_at(DIR):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			out.append(load(DIR + f) as RecipeDefinition)
	out.sort_custom(func(a: RecipeDefinition, b: RecipeDefinition) -> bool: return a.order < b.order)
	return out
