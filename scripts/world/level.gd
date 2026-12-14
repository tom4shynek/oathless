class_name Level
extends Node2D
## Root of a playable area. Owns the world bounds, the y-sorted Entities layer
## and the player spawn point. Invisible walls keep the player inside.

@export var world_bounds: Rect2 = Rect2(0.0, 0.0, 3200.0, 2400.0)
## Walls sit this far inside the bounds so the player never touches the edge.
@export var boundary_margin: float = 60.0

@onready var entities: Node2D = $Entities
@onready var spawn_point: Marker2D = $SpawnPoint
## The player's base (building pieces), y-sorted with everything else.
var buildings: BuildingGrid


func _ready() -> void:
	_build_boundary()
	buildings = entities.get_node_or_null("Buildings") as BuildingGrid
	if buildings == null:
		buildings = BuildingGrid.new()
		buildings.name = "Buildings"
		entities.add_child(buildings)
	buildings.bounds = world_bounds.grow(-boundary_margin - 20.0)


## Adds the player to the y-sorted layer at the spawn point.
func spawn_player(player: Node2D) -> void:
	entities.add_child(player)
	player.global_position = spawn_point.global_position
	player.reset_physics_interpolation()


func _build_boundary() -> void:
	var body: StaticBody2D = StaticBody2D.new()
	body.name = "WorldBoundary"
	body.collision_layer = 1
	body.collision_mask = 0
	var inner: Rect2 = world_bounds.grow(-boundary_margin)
	var thickness: float = 400.0
	var walls: Array[Rect2] = [
		Rect2(inner.position.x - thickness, inner.position.y - thickness, inner.size.x + thickness * 2.0, thickness),
		Rect2(inner.position.x - thickness, inner.end.y, inner.size.x + thickness * 2.0, thickness),
		Rect2(inner.position.x - thickness, inner.position.y, thickness, inner.size.y),
		Rect2(inner.end.x, inner.position.y, thickness, inner.size.y),
	]
	for wall: Rect2 in walls:
		var shape: RectangleShape2D = RectangleShape2D.new()
		shape.size = wall.size
		var collision: CollisionShape2D = CollisionShape2D.new()
		collision.shape = shape
		collision.position = wall.get_center()
		body.add_child(collision)
	add_child(body)
