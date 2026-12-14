@tool
class_name Pond
extends Node2D
## A small elliptical pond. The look (water, shore, ripples) is one shader on
## a quad; collision is an ellipse slightly inside the water edge so the
## player can stand on the muddy shore but not walk on water.

@export var radii: Vector2 = Vector2(270.0, 165.0):
	set(value):
		radii = value
		if is_node_ready():
			_apply()

## Collision ellipse size relative to the visible water edge.
@export_range(0.5, 1.0) var collision_inset: float = 0.86
@export_range(8, 128) var collision_segments: int = 40

@onready var _surface: Polygon2D = $Surface
@onready var _collision: CollisionPolygon2D = $Body/Collision


func _ready() -> void:
	_apply()


## Elliptical distance of a world point from the centre: 1.0 = water edge.
func ellipse_distance(world_point: Vector2) -> float:
	return (to_local(world_point) / radii).length()


func _apply() -> void:
	var extent: Vector2 = radii * 1.45
	_surface.polygon = PackedVector2Array([
		Vector2(-extent.x, -extent.y), Vector2(extent.x, -extent.y),
		Vector2(extent.x, extent.y), Vector2(-extent.x, extent.y),
	])
	var material: ShaderMaterial = _surface.material as ShaderMaterial
	if material != null:
		material.set_shader_parameter("radii", radii)
	var points: PackedVector2Array = PackedVector2Array()
	for i: int in collision_segments:
		var angle: float = TAU * float(i) / float(collision_segments)
		points.append(Vector2(cos(angle) * radii.x, sin(angle) * radii.y) * collision_inset)
	_collision.polygon = points
