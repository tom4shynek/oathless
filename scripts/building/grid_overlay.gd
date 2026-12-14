class_name GridOverlay
extends Node2D
## Building-mode helpers drawn in the world: a faint grid around the target
## and a bright footprint (cell or edge) in green / red with the reason why
## it can't be built. Lives on top of everything (z 61, over the ghost).

@export var radius_cells: int = 3
@export var line_color: Color = Color(1.0, 1.0, 1.0, 0.22)
@export var valid_color: Color = Color(0.45, 1.0, 0.5)
@export var invalid_color: Color = Color(1.0, 0.35, 0.3)

var grid: BuildingGrid
var placement: BuildPlacement
var _time: float = 0.0


func _ready() -> void:
	z_index = 61  # over the ghost, so the reason text stays readable
	z_as_relative = false


func show_target(new_placement: BuildPlacement) -> void:
	placement = new_placement
	queue_redraw()


func _process(delta: float) -> void:
	_time += delta
	queue_redraw()  # pulse


func _draw() -> void:
	if grid == null or placement == null:
		return
	var size: Vector2 = grid.cell_size
	var focus: Vector2i = placement.cell
	var from: Vector2i = focus - Vector2i(radius_cells, radius_cells)
	var to: Vector2i = focus + Vector2i(radius_cells + 1, radius_cells + 1)
	for x: int in range(from.x, to.x + 1):
		draw_line(Vector2(x * size.x, from.y * size.y), Vector2(x * size.x, to.y * size.y), line_color, 2.0)
	for y: int in range(from.y, to.y + 1):
		draw_line(Vector2(from.x * size.x, y * size.y), Vector2(to.x * size.x, y * size.y), line_color, 2.0)
	var color: Color = valid_color if placement.valid else invalid_color
	var pulse: float = 0.5 + 0.5 * sin(_time * 6.0)
	if placement.edge != BuildPlacement.NO_EDGE:
		var a: Vector2 = Vector2(placement.edge.x, placement.edge.y) * size
		var b: Vector2 = a + (Vector2(0.0, size.y) if placement.edge.z == 0 else Vector2(size.x, 0.0))
		draw_line(a, b, Color(color, 0.35 + 0.3 * pulse), 20.0)
		draw_line(a, b, Color(0, 0, 0, 0.5), 9.0)
		draw_line(a, b, color, 5.0)
		draw_circle(a, 7.0, color)
		draw_circle(b, 7.0, color)
	else:
		var rect: Rect2 = grid.cell_rect(focus)
		draw_rect(rect, Color(color, 0.1 + 0.1 * pulse), true)
		draw_rect(rect.grow(2.0), Color(0, 0, 0, 0.45), false, 8.0)
		draw_rect(rect, color, false, 5.0)
	if not placement.valid and placement.reason != "":
		var font: Font = ThemeDB.fallback_font
		var text_size: Vector2 = font.get_string_size(placement.reason, HORIZONTAL_ALIGNMENT_LEFT, -1, 22)
		var at: Vector2 = grid.cell_rect(focus).position + Vector2(size.x * 0.5 - text_size.x * 0.5, -14.0)
		draw_rect(Rect2(at + Vector2(-8, -24), text_size + Vector2(16, 12)), Color(0, 0, 0, 0.55), true)
		draw_string(font, at, placement.reason, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, invalid_color)
