class_name WorldStations3D
extends Node
## The crafting stations that stand in the world. Each is a piece the player put up (BaseBuilder); here they are found
## by their id, and `stand_in_yard()` puts them where they used to have their places by the homestead (StationYard):
## for journeys without the main story and for those saved before stations could be carried.

var base: BaseBuilder
var world: ForestWorld
## Every station standing now.
var stations: Array[CraftingStation3D]:
	get:
		var out: Array[CraftingStation3D] = []
		for rec: Dictionary in base.pieces:
			if rec.has("station"):
				out.append(rec["station"])
		return out


func setup(p_world: ForestWorld, p_base: BaseBuilder) -> void:
	world = p_world
	base = p_base


func station(id: String) -> CraftingStation3D:
	for s: CraftingStation3D in stations:
		if s.definition.id == id:
			return s
	return null


## Puts up the stations of these ids ([] of none given = all) in the yard; one that stands already stays alone.
func stand_in_yard(ids: Array = StationDefinition.load_all().keys()) -> void:
	for spot: Dictionary in world.scatter.stations:
		var def: BuildPieceDefinition = BuildPieceDefinition.by_id(spot["id"])
		if def == null or not ids.has(spot["id"]) or station(spot["id"]) != null:
			continue
		var p: Vector2 = spot["at"]
		base.add(def, Vector3(p.x, world.height_at(p.x, p.y), p.y), spot["yaw"], "")
