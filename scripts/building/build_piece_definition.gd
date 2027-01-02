class_name BuildPieceDefinition
extends Resource
## One piece the player can build: the kit model, its tab in the build menu and how it snaps, and what it costs.
## The shapes of a house (floors, walls, roofs, fences) are built of a building material (`material`, `cost` of it, made
## by the ten at the Builder's Bench, given back when taken down); furniture, lights, doors and decorations are items
## of their own (`item`, made one by one). `item` also names and pictures every piece.
## Written by tools/build/build_pieces.py – change pieces there.

const FOLDER: String = "res://data/build/"
## Tabs of the build menu, in order.
const TABS: PackedStringArray = ["Foundations", "Walls", "Roofs", "Fences", "Furniture", "Lights", "Decor", "Wonders", "Stations"]
## A whole piece: a floor covers CELL x CELL, a wall is CELL long (m).
const CELL: float = 3.0
## The grid the pieces snap to (m): half a piece, so half walls, half floors and narrow roofs fill a house of 4.5 m.
const STEP: float = 1.5
const WALL_H: float = 3.0
## A roof slope rises this much over one cell.
const RISE: float = 2.0

@export var id: String = ""
@export var item: ItemDefinition
## What it is built of and how much of it (null = the item itself is spent).
@export var material: ItemDefinition
@export var cost: int = 0
## Its place in the menu.
@export var menu_order: int = 0
## Model of the wildwood kit (assets/source_models/wildwood/<model>.gltf).
@export var model: String = ""
@export var tab: String = "Decor"
## A model of its own instead of the kit's (a file).
@export var scene: String = ""
## The finished collection (CollectionSet id) that gives it; such a piece is never made.
@export var collection: String = ""
## A crafting station (its StationDefinition's id): what stands there is a working station with its own model.
@export var station: String = ""
## The oath of one of the camp's people (NpcDefinition id): put up, it is the place where they stand from then on.
@export var npc: String = ""
## A chest that keeps this many stacks of things (0 = keeps nothing).
@export var storage: int = 0
## floor, wall, gable, pillar, roof, ridge, small, door, gate, fence, free, wall_mount
@export var snap: String = "free"
## A wall half as wide (1.5 m): two of them fill an edge.
@export var half: bool = false
## Its outline on the ground (along its own x, along its own z) where it is not a whole piece's (half floors, narrow and short roofs).
@export var size: Vector2 = Vector2.ZERO
## Height of the piece where it is not its snap's own (half-height walls, low walls); 0 = the usual.
@export var top: float = 0.0
## The small roofs: "lean" covers half a cell, "corner" a quarter.
@export var small: String = ""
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


## The piece an item is put up as by itself, without the hammer (a station, a chest, a bed ...); null = none.
static func of_item(thing: ItemDefinition) -> BuildPieceDefinition:
	var def: BuildPieceDefinition = by_id(thing.id) if thing != null else null
	return def if def != null and def.material == null else null


## What the backpack lacks when it can't be put up: "made at the Workbench", "for the whole collection Hoof and Paw".
func from_where() -> String:
	return "for the whole collection “%s”" % CollectionSet.by_id(collection).display_name if collection != "" else "made at " + maker()


## Where it (or its material) is made: "the Workbench".
func maker() -> String:
	var path: String = "res://data/recipes/%s.tres" % (material.id if material != null else id)
	var at: String = (load(path) as RecipeDefinition).stations[0] if ResourceLoader.exists(path) else ""
	return "the Crafting page" if at == "hand" else "the " + StationDefinition.load_all()[at].display_name if StationDefinition.load_all().has(at) else ""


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


## Its place in the menu.
func order() -> int:
	return menu_order if menu_order > 0 else 9999


func is_structure() -> bool:
	return snap != "free" and snap != "wall_mount"


## Snaps onto the edge of a cell (walls, gables, fences).
func on_edge() -> bool:
	return snap == "wall" or snap == "gable" or snap == "fence"


## Hidden while the player stands under it (roofs and what closes them).
func is_roof() -> bool:
	return snap == "roof" or snap == "ridge" or snap == "gable" or snap == "small"


## What it covers on the ground, along its own x and z (m); an edge piece's z is 0.
func footprint() -> Vector2:
	if size != Vector2.ZERO:
		return size
	if on_edge():
		return Vector2(STEP if half else CELL, 0.0)
	if snap == "pillar":
		return Vector2.ZERO
	if snap == "small":
		return Vector2(CELL, STEP) if small == "lean" else Vector2(STEP, STEP)
	return Vector2(CELL, CELL)


## Top of the piece above its base (m): what the next piece on the same edge stands on.
func height() -> float:
	if top > 0.0:
		return top
	if snap == "gable":
		return RISE
	if model.ends_with("_04") and model.begins_with("build_wall_"):  # the low walls
		return 1.2
	return WALL_H


## Pieces of a tab built of this material (null = those of no material), in order.
static func of_material(tab_name: String, mat: ItemDefinition) -> Array[BuildPieceDefinition]:
	return of_tab(tab_name).filter(func(d: BuildPieceDefinition) -> bool: return d.material == mat)


## The materials the pieces of a tab are built of, in the order they first come.
static func materials_of(tab_name: String) -> Array[ItemDefinition]:
	var out: Array[ItemDefinition] = []
	for d: BuildPieceDefinition in of_tab(tab_name):
		if d.material != null and not out.has(d.material):
			out.append(d.material)
	return out
