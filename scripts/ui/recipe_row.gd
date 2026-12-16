class_name RecipeRow
extends Control
## One line of the recipe list: the picture, the name and how many times there
## are materials for it. Bright when it can be made, quiet when not.

signal chosen(row: RecipeRow)

const HEIGHT: float = 62.0

var recipe: RecipeDefinition
var times: int = 0
## Tells apart two ways to make the same thing.
var note: String = ""
var _selected: bool = false
var _hover: bool = false


func setup(p_recipe: RecipeDefinition) -> void:
	recipe = p_recipe
	custom_minimum_size = Vector2(0, HEIGHT)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mouse_filter = Control.MOUSE_FILTER_PASS  # the wheel still scrolls the list
	mouse_entered.connect(_set_hover.bind(true))
	mouse_exited.connect(_set_hover.bind(false))


func show_times(p_times: int) -> void:
	times = p_times
	queue_redraw()


func set_selected(selected: bool) -> void:
	_selected = selected
	queue_redraw()


func _set_hover(on: bool) -> void:
	_hover = on
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	var mouse: InputEventMouseButton = event as InputEventMouseButton
	if mouse != null and mouse.pressed and mouse.button_index == MOUSE_BUTTON_LEFT:
		chosen.emit(self)
		accept_event()


func _draw() -> void:
	var item: ItemDefinition = recipe.result
	var ready: bool = times > 0
	var r: Rect2 = Rect2(Vector2.ZERO, size - Vector2(10, 0))  # room for the scroll bar
	if _selected:
		draw_style_box(UiStyle.box(Color(1.0, 0.86, 0.6, 0.085), Color(UiStyle.SELECTED_BORDER, 0.5), 1, 8), r)
	elif _hover:
		draw_style_box(UiStyle.box(Color(1.0, 0.9, 0.7, 0.045), Color.TRANSPARENT, 0, 8), r)
	var side: float = size.y - 12.0
	var well: Rect2 = Rect2(8, 6, side, side)
	var rare: Color = UiStyle.RARITY[item.rarity]
	draw_style_box(UiStyle.box(Color(0.045, 0.034, 0.024, 0.9), Color(rare, (0.5 if item.rarity > 0 else 0.2) * (1.0 if ready else 0.5)), 1, 6), well)
	draw_texture_rect(item.icon, well.grow(-4.0), false, Color(1, 1, 1, 1.0 if ready else 0.7))
	var font: Font = MapView.map_font()
	var words: String = item.display_name + ("  ×%d" % recipe.amount if recipe.amount > 1 else "")
	draw_string(font, Vector2(well.end.x + 14, size.y * 0.5 + 7), words, HORIZONTAL_ALIGNMENT_LEFT, r.end.x - well.end.x - 70, 21, Color(rare, 1.0 if ready else 0.55))
	if note != "":
		var x: float = well.end.x + 24 + font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 21).x
		draw_string(font, Vector2(x, size.y * 0.5 + 7), note, HORIZONTAL_ALIGNMENT_LEFT, r.end.x - x - 46, 16, UiStyle.TEXT_DIM)
	if ready:
		var count: String = str(times)
		var w: float = maxf(24.0, font.get_string_size(count, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 14.0)
		var badge: Rect2 = Rect2(r.end.x - w - 12, size.y * 0.5 - 12, w, 24)
		draw_style_box(UiStyle.box(Color(UiStyle.GOOD, 0.13), Color(UiStyle.GOOD, 0.35), 1, 12), badge)
		draw_string(font, Vector2(badge.position.x, badge.position.y + 17.5), count, HORIZONTAL_ALIGNMENT_CENTER, w, 16, UiStyle.GOOD)
