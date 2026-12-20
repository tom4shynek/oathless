class_name StationDefinition
extends Resource
## A crafting station (Content Bible, chapter 5): its name, model and what its
## button says. Where stations stand is up to StationYard, what they make up to
## the recipes that name them.

const DIR: String = "res://data/stations/"

@export var id: String = ""
@export var display_name: String = ""
@export var description: String = ""
## What one does here ("Forge"): the button of the crafting window.
@export var verb: String = "Craft"
@export var icon: Texture2D
## Said when no recipe is made here (yet).
@export var quiet: String = "There is nothing to make here."
## Sorts weapons by their kind in the crafting window.
@export var fine_filters: bool = false
## Front = +Z, feet at y = 0.
@export_file("*.gltf") var model_3d: String = ""
## Half width and half depth of what blocks the way (m).
@export var half_size: Vector2 = Vector2(1.0, 0.5)
## What it takes to build it in the main story (item id: how many; Story).
@export var build_cost: Dictionary[String, int] = {}

@export_group("Light")
@export var glow: Color = Color("#ffb060")
## 0 = no light of its own.
@export var glow_energy: float = 0.0
@export var glow_at: Vector3 = Vector3(0.0, 1.0, 0.0)


static func load_all() -> Dictionary[String, StationDefinition]:
	var out: Dictionary[String, StationDefinition] = {}
	for file: String in DirAccess.get_files_at(DIR):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			var def: StationDefinition = load(DIR + f) as StationDefinition
			out[def.id] = def
	return out
