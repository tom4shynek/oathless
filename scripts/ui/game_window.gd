class_name GameWindow
extends CanvasLayer
## A full-screen menu over the dimmed, paused game: opens on its own key with a
## short fade, closes on the same key or Esc. Only one is open at a time; while
## any is, the game stands still. Subclasses build their content in _build()
## and refresh it in _opened().

signal toggled(open: bool)

const GROUP: StringName = &"game_windows"

var is_open: bool = false
var tip: TooltipCard
var _dim: ColorRect
var _sheet: Control


func action() -> StringName:
	return &""


func keys() -> Array[Key]:
	return []


## The whole content; it is centred on the screen.
func _build() -> Control:
	return Control.new()


func _opened() -> void:
	pass


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group(GROUP)
	InputProvider.ensure_action(action(), keys())
	_dim = ColorRect.new()
	_dim.color = Color(0.03, 0.03, 0.02, 0.62)
	_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_dim)
	_sheet = _build()
	_dim.add_child(_sheet)
	tip = TooltipCard.new()
	add_child(tip)
	_dim.visible = false


## The game stands still while any window is open.
static func settle_pause(tree: SceneTree) -> void:
	tree.paused = tree.get_nodes_in_group(GROUP).any(func(n: Node) -> bool: return n.get("is_open"))


## Closes every window but `keep`.
static func close_others(tree: SceneTree, keep: Node) -> void:
	for n: Node in tree.get_nodes_in_group(GROUP):
		if n != keep and n.get("is_open"):
			n.call("set_open", false)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(action(), false) or (is_open and event.is_action_pressed(&"ui_cancel")):
		toggle()
		get_viewport().set_input_as_handled()


func toggle() -> void:
	set_open(not is_open)


func set_open(open: bool) -> void:
	if open == is_open:
		return
	is_open = open
	if open:
		close_others(get_tree(), self)
		_opened()
		_dim.visible = true
		_dim.modulate.a = 0.0
		_centre()
		_centre.call_deferred()
		_sheet.scale = Vector2.ONE * 0.97
		var tw: Tween = create_tween().set_parallel()
		tw.tween_property(_dim, "modulate:a", 1.0, 0.16)
		tw.tween_property(_sheet, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		tip.hide_card()
		var tw: Tween = create_tween()
		tw.tween_property(_dim, "modulate:a", 0.0, 0.12)
		tw.tween_callback(func() -> void: _dim.visible = is_open)
	settle_pause(get_tree())
	toggled.emit(open)


func _centre() -> void:
	_sheet.reset_size()
	var vp: Vector2 = _dim.get_viewport_rect().size
	_sheet.position = ((vp - _sheet.size) * 0.5).floor()
	_sheet.pivot_offset = _sheet.size * 0.5
