class_name WorldStations3D
extends Node3D
## Puts a CraftingStation3D wherever the world says one stands (StationYard).

var stations: Array[CraftingStation3D] = []


func setup(world: ForestWorld) -> void:
	var kinds: Dictionary[String, StationDefinition] = StationDefinition.load_all()
	for spot: Dictionary in world.scatter.stations:
		var station: CraftingStation3D = CraftingStation3D.new()
		station.name = spot["id"]
		station.setup(kinds[spot["id"]])
		var p: Vector2 = spot["at"]
		station.transform = Transform3D(Basis(Vector3.UP, spot["yaw"]), Vector3(p.x, world.height_at(p.x, p.y), p.y))
		add_child(station)
		stations.append(station)
