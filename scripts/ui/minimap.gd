class_name Minimap
extends Control
## Round minimap in the top-right corner: the painted map round the player
## (north up), in a dark wood ring with gold edges and a compass mark, the name
## of the place underneath and the key for the full map.

const MAP_D: float = 196.0
const RING: float = 9.0

var view: MapView
var _caption: Label
var _frame: Control
var _world: ForestWorld
var _player: Player3D
var _place: String = ""
var _since: float = 1.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(MAP_D + RING * 2.0, MAP_D + RING * 2.0 + 34.0)
	size = custom_minimum_size
	view = MapView.new()
	view.circle = true
	view.view_size = 70.0
	view.icon_scale = 0.8
	view.position = Vector2(RING, RING)
	view.size = Vector2(MAP_D, MAP_D)
	add_child(view)
	_frame = Control.new()
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.size = Vector2(MAP_D + RING * 2.0, MAP_D + RING * 2.0)
	_frame.draw.connect(_draw_frame)
	add_child(_frame)
	_caption = Label.new()
	_caption.position = Vector2(-40, MAP_D + RING * 2.0 + 2.0)
	_caption.size = Vector2(MAP_D + RING * 2.0 + 80.0, 30)
	_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_caption.add_theme_font_override("font", MapView.map_font())
	UiStyle.label(_caption, 19, Color(0.96, 0.9, 0.74))
	add_child(_caption)


func setup(world: ForestWorld, player: Player3D, camps: EnemyCamps3D, explored: ExploredMap = null) -> void:
	_world = world
	_player = player
	view.setup(world, player, camps, explored)


func place_text() -> String:
	return _caption.text


func _process(delta: float) -> void:
	_since += delta
	if _world == null or _player == null or _since < 0.4:
		return
	_since = 0.0
	var name: String = _world.place_name(_player.global_position.x, _player.global_position.z)
	if name != _place:
		_place = name
		_caption.text = name
		_caption.modulate.a = 0.0
		create_tween().tween_property(_caption, "modulate:a", 1.0, 0.5)


func _draw_frame() -> void:
	var c: Vector2 = _frame.size * 0.5
	var r: float = MAP_D * 0.5 + RING * 0.5
	_frame.draw_circle(c, MAP_D * 0.5 + RING + 4.0, Color(0, 0, 0, 0.0))
	_frame.draw_arc(c, r + 1.5, 0, TAU, 96, Color(0, 0, 0, 0.35), RING + 6.0, true)  # soft shadow
	_frame.draw_arc(c, r, 0, TAU, 96, Color(0.17, 0.12, 0.08), RING, true)  # wood ring
	_frame.draw_arc(c, r, 0, TAU, 96, Color(0.3, 0.21, 0.13, 0.6), RING * 0.35, true)
	_frame.draw_arc(c, MAP_D * 0.5, 0, TAU, 96, UiStyle.SELECTED_BORDER * Color(1, 1, 1, 0.8), 1.6, true)
	_frame.draw_arc(c, MAP_D * 0.5 + RING, 0, TAU, 96, UiStyle.PANEL_BORDER, 1.6, true)
	for i: int in 16:  # tick marks round the ring
		var a: float = TAU * i / 16.0 - PI * 0.5
		var d: Vector2 = Vector2.from_angle(a)
		var long: bool = i % 4 == 0
		_frame.draw_line(c + d * (MAP_D * 0.5 + 1.5), c + d * (MAP_D * 0.5 + (RING * 0.8 if long else RING * 0.45)),
			Color(0.95, 0.84, 0.6, 0.7 if long else 0.4), 1.5, true)
	# North: a gold diamond with an N.
	var n: Vector2 = c + Vector2(0, -(MAP_D * 0.5 + RING * 0.5))
	var dia: PackedVector2Array = [n + Vector2(0, -11), n + Vector2(9, 0), n + Vector2(0, 11), n + Vector2(-9, 0)]
	_frame.draw_colored_polygon(dia, Color(0.2, 0.14, 0.09))
	dia.append(dia[0])
	_frame.draw_polyline(dia, UiStyle.SELECTED_BORDER, 1.8, true)
	var f: Font = MapView.map_font()
	_frame.draw_string(f, n + Vector2(-5.5, 5.5), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, UiStyle.SELECTED_BORDER)
	# The key for the full map, bottom right on the ring.
	var m: Vector2 = c + Vector2.from_angle(PI * 0.25) * (MAP_D * 0.5 + RING * 0.5)
	_frame.draw_circle(m, 12.0, Color(0.2, 0.14, 0.09))
	_frame.draw_arc(m, 12.0, 0, TAU, 24, UiStyle.PANEL_BORDER, 1.5, true)
	_frame.draw_string(ThemeDB.fallback_font, m + Vector2(-6.5, 6), "M", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UiStyle.TEXT)
