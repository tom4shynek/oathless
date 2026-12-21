class_name CraftingStation3D
extends Node3D
## A station in the world: its model and light, inside the piece the player put up (BaseBuilder, which
## also blocks the way with it and lights its fire). Forager3D finds it through the group and reports its use.

const GROUP: StringName = &"crafting_stations"
const DRAW_DISTANCE: float = 80.0

var definition: StationDefinition
var mesh: MeshInstance3D


func setup(def: StationDefinition) -> void:
	definition = def


func _ready() -> void:
	add_to_group(GROUP)
	var model: Node3D = (load(definition.model_3d) as PackedScene).instantiate()
	add_child(model)
	for n: Node in model.find_children("*", "MeshInstance3D", true, false):
		mesh = n as MeshInstance3D
		mesh.visibility_range_end = DRAW_DISTANCE
	if definition.glow_energy > 0.0:
		var light: OmniLight3D = OmniLight3D.new()
		light.light_color = definition.glow
		light.light_energy = definition.glow_energy
		light.omni_range = 4.0
		light.position = definition.glow_at
		light.distance_fade_enabled = true
		light.distance_fade_begin = 45.0
		light.distance_fade_length = 10.0
		add_child(light)


func ground() -> Vector2:
	return Vector2(global_position.x, global_position.z)


## From a point on the ground to the edge of the station.
func distance_to(from: Vector2) -> float:
	var local: Vector3 = global_transform.affine_inverse() * Vector3(from.x, global_position.y, from.y)
	var over: Vector2 = Vector2(absf(local.x), absf(local.z)) - definition.half_size
	return over.max(Vector2.ZERO).length()


static func nearest(tree: SceneTree, from: Vector2, reach: float) -> CraftingStation3D:
	var best: CraftingStation3D = null
	var best_d: float = reach
	for n: Node in tree.get_nodes_in_group(GROUP):
		var station: CraftingStation3D = n as CraftingStation3D
		var d: float = station.distance_to(from)
		if d <= best_d:
			best = station
			best_d = d
	return best
