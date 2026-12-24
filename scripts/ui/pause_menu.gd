class_name PauseMenu
extends GameWindow
## Esc while nothing else is open: the game stands still, the title's steel
## buttons over it. Emits what was chosen; saving and leaving is Main3D's
## business. Mouse, arrows or W/S and Enter, gamepad.

signal chosen(id: StringName)

const ACTION: StringName = &"pause_menu"
const ITEMS: Array[Array] = [[&"resume", "Resume"], [&"settings", "Settings"], [&"title", "Main Menu"], [&"quit", "Quit Game"]]
const WIDE: float = 560.0
const FIRST: float = 372.0  # middle of the first button
const STEP: float = 92.0

## Is there a journey that is saved on leaving?
var saves: bool = true
var buttons: Array[TitleButton] = []
var selected: int = 0
## The Settings have just closed over it (no moment for the journey's picture).
var coming_back: bool = false
var _left: bool = false


func action() -> StringName:
	return ACTION


func keys() -> Array[Key]:
	return [KEY_ESCAPE]


func _ready() -> void:
	super()
	_dim.color = Color(0.015, 0.02, 0.02, 0.72)
	var start: InputEventJoypadButton = InputEventJoypadButton.new()
	start.button_index = JOY_BUTTON_START
	if not InputMap.action_has_event(ACTION, start):
		InputMap.action_add_event(ACTION, start)


func _build() -> Control:
	var sheet: Control = Control.new()
	sheet.custom_minimum_size = Vector2(WIDE, 744)
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	sheet.draw.connect(func() -> void: _paint(sheet))
	for i: int in ITEMS.size():
		var b: TitleButton = TitleButton.make(ITEMS[i][1], true)
		b.position = Vector2((WIDE - b.size.x) * 0.5, FIRST + i * STEP - b.size.y * 0.5)
		b.pressed.connect(_choose.bind(i))
		b.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseMotion:
				_select(i))
		sheet.add_child(b)
		buttons.append(b)
	return sheet


func _paint(sheet: Control) -> void:
	var high: float = 230.0
	var emblem: Texture2D = TitleMenu.EMBLEM
	var wide: float = high * emblem.get_width() / emblem.get_height()
	sheet.draw_texture_rect(emblem, Rect2((WIDE - wide) * 0.5, 0, wide, high), false, Color(1.3, 1.3, 1.3))
	_line(sheet, "Paused", 292.0, 40, Color(0.9, 0.95, 0.93))
	if saves:
		_line(sheet, "Your journey is saved when you leave", FIRST + ITEMS.size() * STEP - 4.0, 20, Color(0.66, 0.72, 0.7, 0.9))


func _line(sheet: Control, words: String, y: float, px: int, ink: Color) -> void:
	var font: Font = MapView.map_font()
	var at: Vector2 = Vector2((WIDE - font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x) * 0.5, y)
	sheet.draw_string(font, at + Vector2(0, 2), words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(0, 0, 0, 0.7))
	sheet.draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ink)


func _opened() -> void:
	_select(0)


## Back from the Settings, on their button.
func come_back() -> void:
	coming_back = true
	set_open(true)
	coming_back = false
	_select(1)


func _unhandled_input(event: InputEvent) -> void:
	if _left:
		return
	if not is_open:
		# Esc first closes whatever else is open.
		var busy: bool = get_tree().get_nodes_in_group(GROUP).any(func(n: Node) -> bool: return n.get("is_open"))
		if not busy and event.is_action_pressed(ACTION, false):
			set_open(true)
			get_viewport().set_input_as_handled()
		return
	var key: InputEventKey = event as InputEventKey
	var code: Key = key.physical_keycode if key != null and key.pressed and not key.echo else KEY_NONE
	if event.is_action_pressed(ACTION, false) or event.is_action_pressed(&"ui_cancel"):
		set_open(false)
	elif event.is_action_pressed(&"ui_down") or code == KEY_S:
		_select(posmod(selected + 1, buttons.size()))
	elif event.is_action_pressed(&"ui_up") or code == KEY_W:
		_select(posmod(selected - 1, buttons.size()))
	elif event.is_action_pressed(&"ui_accept"):
		_choose(selected)
	get_viewport().set_input_as_handled()  # no other window opens over it


func _select(i: int) -> void:
	selected = i
	for k: int in buttons.size():
		buttons[k].lit = k == i


func _choose(i: int) -> void:
	if not is_open or _left:
		return
	if ITEMS[i][0] == &"resume":
		set_open(false)
	elif ITEMS[i][0] != &"settings":  # (they close it by opening)
		_left = true  # only once
	chosen.emit(ITEMS[i][0])


## Everything goes dark; wait for it.
func darken(seconds: float = 0.35) -> void:
	var dark: ColorRect = ColorRect.new()
	dark.color = Color(TitleMenu.DARK, 0.0)
	add_child(dark)
	dark.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var tw: Tween = create_tween()
	tw.tween_property(dark, "color:a", 1.0, seconds)
	await tw.finished
