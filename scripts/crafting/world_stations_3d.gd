class_name WorldStations3D
extends Node3D
## Puts a CraftingStation3D wherever the world says one stands (StationYard).
## In the main story a station is first not there at all, then a blue outline where it is to stand
## (a "site", see Story), then built: `show_as()`.

const BLUEPRINT: Shader = preload("res://assets/shaders/world/blueprint.gdshader")

var stations: Array[CraftingStation3D] = []
var world: ForestWorld
## id -> its spot from StationYard ({at, yaw, obstacles, hearth}).
var spots: Dictionary[String, Dictionary] = {}
var _ghost: ShaderMaterial


func setup(p_world: ForestWorld) -> void:
	world = p_world
	var kinds: Dictionary[String, StationDefinition] = StationDefinition.load_all()
	for spot: Dictionary in world.scatter.stations:
		var station: CraftingStation3D = CraftingStation3D.new()
		station.name = spot["id"]
		station.setup(kinds[spot["id"]])
		var p: Vector2 = spot["at"]
		station.transform = Transform3D(Basis(Vector3.UP, spot["yaw"]), Vector3(p.x, world.height_at(p.x, p.y), p.y))
		add_child(station)
		stations.append(station)
		spots[spot["id"]] = spot


func station(id: String) -> CraftingStation3D:
	for s: CraftingStation3D in stations:
		if s.definition.id == id:
			return s
	return null


## "built" = there and used with E, "site" = a blue outline (nothing blocks the way), "" = not there.
func show_as(id: String, state: String) -> void:
	var s: CraftingStation3D = station(id)
	if s == null:
		return
	s.visible = state != ""
	if state == "built":
		if not s.is_in_group(CraftingStation3D.GROUP):
			s.add_to_group(CraftingStation3D.GROUP)
	elif s.is_in_group(CraftingStation3D.GROUP):
		s.remove_from_group(CraftingStation3D.GROUP)
	if _ghost == null:
		_ghost = ShaderMaterial.new()
		_ghost.shader = BLUEPRINT
	for n: Node in s.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = n as MeshInstance3D
		m.material_override = _ghost if state == "site" else null
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if state == "site" else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	for n: Node in s.find_children("*", "OmniLight3D", true, false):
		(n as OmniLight3D).visible = state == "built"
	var spot: Dictionary = spots.get(id, {})
	var range_: Array = spot.get("obstacles", [0, 0])
	for i: int in range(range_[0], range_[1]):
		if i < world.obstacle_shapes.size():
			world.obstacle_shapes[i].set_deferred("disabled", state != "built")
	var fire: Array = []
	if world.fx != null and id == "campfire":
		fire = world.fx.clearing_fire
	elif world.fx != null and spot.has("hearth") and spot["hearth"] < world.fx.hearth_nodes.size():
		fire = world.fx.hearth_nodes[spot["hearth"]]
	for n: Node in fire:
		if n is Node3D:
			(n as Node3D).visible = state == "built"
