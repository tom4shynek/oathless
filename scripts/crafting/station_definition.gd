class_name StationDefinition
extends Resource
## A crafting station (Content Bible, chapter 5): its name, model and what its
## button says. It is made at the Workbench (the first two by hand), carried and put up wherever the player
## likes: a building piece of the same id (data/build). What is made at it is up to the recipes that name it.

const DIR: String = "res://data/stations/"
## What the player makes with his bare hands, anywhere (the Crafting page): no station, but it knows recipes like one.
const HAND: String = "res://data/crafting/hand.tres"

static var _all: Dictionary[String, StationDefinition] = {}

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
## What it takes to make it (item id: how many); tools/build/build_pieces.py writes its recipe from this.
@export var build_cost: Dictionary[String, int] = {}

@export_group("Light")
## A fire burning in it: how big (1 = a campfire, 0 = none) and where.
@export var flame_size: float = 0.0
@export var flame_at: Vector3 = Vector3.ZERO
@export var glow: Color = Color("#ffb060")
## 0 = no light of its own.
@export var glow_energy: float = 0.0
@export var glow_at: Vector3 = Vector3(0.0, 1.0, 0.0)


static func load_all() -> Dictionary[String, StationDefinition]:
	if not _all.is_empty():
		return _all
	for file: String in DirAccess.get_files_at(DIR):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			var def: StationDefinition = load(DIR + f) as StationDefinition
			_all[def.id] = def
	return _all
