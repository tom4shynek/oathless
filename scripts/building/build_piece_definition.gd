class_name BuildPieceDefinition
extends Resource
## One piece the player can build: the item it is (made at the Builder's Bench, spent when placed,
## given back when taken down), the kit model, its tab in the build menu and how it snaps.
## Written by tools/build/build_pieces.py – change pieces there.

const FOLDER: String = "res://data/build/"
## Tabs of the build menu, in order.
const TABS: PackedStringArray = ["Foundations", "Walls", "Roofs", "Fences", "Furniture", "Lights", "Decor"]
## The grid: floors fill a cell, walls run along its edges (m).
const CELL: float = 3.0
const WALL_H: float = 3.0
## A roof slope rises this much over one cell.
const RISE: float = 2.0

@export var id: String = ""
@export var item: ItemDefinition
## Model of the wildwood kit (assets/source_models/wildwood/<model>.gltf).
@export var model: String = ""
@export var tab: String = "Decor"
## floor, wall, gable, pillar, roof, ridge, door, gate, fence, free, wall_mount
@export var snap: String = "free"
## Free pieces turn in steps of this many degrees (R).
@export var turn_step: float = 15.0
## Blocks the way (walls, furniture); rugs and candles do not.
@export var solid: bool = true
## A wall with a doorway (a door can hang in it), a fence with a gateway (a gate can).
@export var doorway: bool = false
@export var gateway: bool = false
@export_group("Light")
## Where the flame is, in the piece's own space; energy 0 = no light.
@export var light_at: Vector3 = Vector3.ZERO
@export var light_energy: float = 0.0
@export var light_range: float = 8.0
@export var light_color: Color = Color("#ffb060")

static var _all: Dictionary[String, BuildPieceDefinition] = {}


## Every piece by id, loaded once.
static func load_all() -> Dictionary[String, BuildPieceDefinition]:
	if _all.is_empty():
		for f: String in DirAccess.get_files_at(FOLDER):
			var name: String = f.trim_suffix(".remap")
			if name.ends_with(".tres"):
				var def: BuildPieceDefinition = load(FOLDER + name) as BuildPieceDefinition
				if def != null:
					_all[def.id] = def
	return _all


static func by_id(piece_id: String) -> BuildPieceDefinition:
	return load_all().get(piece_id, null)


## The pieces of a tab, in the order the generator wrote them (by their recipe's order: by id is good enough).
static func of_tab(tab_name: String) -> Array[BuildPieceDefinition]:
	var out: Array[BuildPieceDefinition] = []
	for def: BuildPieceDefinition in load_all().values():
		if def.tab == tab_name:
			out.append(def)
	out.sort_custom(func(a: BuildPieceDefinition, b: BuildPieceDefinition) -> bool: return a.order() < b.order())
	return out


## Its place in the menu: the order of its recipe.
func order() -> int:
	var path: String = "res://data/recipes/%s.tres" % id
	return (load(path) as RecipeDefinition).order if ResourceLoader.exists(path) else 9999


func is_structure() -> bool:
	return snap != "free" and snap != "wall_mount"


## Snaps onto the edge of a cell (walls, gables, fences).
func on_edge() -> bool:
	return snap == "wall" or snap == "gable" or snap == "fence"


## Hidden while the player stands under it (roofs and what closes them).
func is_roof() -> bool:
	return snap == "roof" or snap == "ridge" or snap == "gable"


## Top of the piece above its base (m): what the next piece on the same edge stands on.
func height() -> float:
	if snap == "gable":
		return RISE
	if model.ends_with("_04"):  # the low walls
		return 1.2
	return WALL_H
