class_name GridOverlay
extends Node2D
## Faint building grid around the cursor while building (cells of the
## BuildingGrid near `focus`), plus the targeted cell or edge.

@export var radius_cells: int = 3
@export var line_color: Color = Color(1.0, 1.0, 1.0, 0.16)
@export var target_color: Color = Color(1.0, 0.95, 0.7, 0.55)

var grid: BuildingGrid
var focus_cell: Vector2i = Vector2i.ZERO
var target_edge: Vector3i = BuildPlacement.NO_EDGE


func show_target(placement: BuildPlacement) -> void:
	focus_cell = placement.cell
	target_edge = placement.edge
	queue_redraw()


func _draw() -> void:
	if grid == null:
		return
	var size: Vector2 = grid.cell_size
	var from: Vector2i = focus_cell - Vector2i(radius_cells, radius_cells)
	var to: Vector2i = focus_cell + Vector2i(radius_cells + 1, radius_cells + 1)
	for x: int in range(from.x, to.x + 1):
		draw_line(Vector2(x * size.x, from.y * size.y), Vector2(x * size.x, to.y * size.y), line_color, 2.0)
	for y: int in range(from.y, to.y + 1):
		draw_line(Vector2(from.x * size.x, y * size.y), Vector2(to.x * size.x, y * size.y), line_color, 2.0)
	if target_edge != BuildPlacement.NO_EDGE:
		var a: Vector2 = Vector2(target_edge.x, target_edge.y) * size
		var b: Vector2 = a + (Vector2(0.0, size.y) if target_edge.z == 0 else Vector2(size.x, 0.0))
		draw_line(a, b, target_color, 5.0)
	else:
		draw_rect(grid.cell_rect(focus_cell), target_color, false, 4.0)
