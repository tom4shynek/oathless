class_name TitleMenu
extends Control
## The emblem, the name and the buttons on the left of the title screen. Mouse,
## arrows or W/S and Enter, gamepad. Emits `chosen`; what it means is TitleScreen's business.

signal chosen(id: StringName)

const LOGO: Texture2D = preload("res://assets/title/logo_steel.png")
const EMBLEM: Texture2D = preload("res://assets/title/emblem_ring_steel.png")
const MIDDLE: float = 390.0  # of the column, from the left edge
const DARK: Color = Color(0.02, 0.025, 0.03)
## id, words, does it need a saved journey.
const ITEMS: Array[Array] = [[&"new", "New Game", false], [&"continue", "Continue", true], [&"load", "Load Game", true], [&"settings", "Settings", false]]

var buttons: Array[TitleButton] = []
var selected: int = 0
var _column: Control
var _curtain: ColorRect
var _open: bool = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade(Vector2(0, 0.5), Vector2(0.6, 0.5), Color(0.02, 0.025, 0.02, 0.45))
	_shade(Vector2(0.5, 1), Vector2(0.5, 0.75), Color(0, 0, 0, 0.55))
	_curtain = ColorRect.new()
	_curtain.color = DARK
	_curtain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_curtain)
	_curtain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_column = Control.new()
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.modulate.a = 0.0
	add_child(_column)
	_column.set_anchors_preset(Control.PRESET_CENTER_LEFT)
	_picture(EMBLEM, 270.0, -440.0)
	_picture(LOGO, 488.0, -104.0)
	var rule: Control = Control.new()
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rule.position = Vector2(MIDDLE, 68)
	rule.draw.connect(func() -> void:
		for side: float in [-1.0, 1.0]:
			rule.draw_line(Vector2(side * 11, 0), Vector2(side * 210, 0), UiStyle.RULE, 1.5)
		UiStyle.draw_diamond(rule, Vector2.ZERO, 4.0, Color(0, 0, 0, 0), Color(UiStyle.PANEL_BORDER, 0.5)))
	_column.add_child(rule)
	for i: int in ITEMS.size():
		var b: TitleButton = TitleButton.make(ITEMS[i][1], true)
		b.position = Vector2(MIDDLE - b.size.x * 0.5, 152.0 + i * 96.0 - b.size.y * 0.5)
		b.pressed.connect(_choose.bind(i))
		b.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseMotion and _open:  # a pointer lying still doesn't argue with the keys
				_select(i))
		_column.add_child(b)
		buttons.append(b)
	refresh()


func _unhandled_input(event: InputEvent) -> void:
	if not _open:
		return
	var key: InputEventKey = event as InputEventKey
	var code: Key = key.physical_keycode if key != null and key.pressed and not key.echo else KEY_NONE
	if event.is_action_pressed(&"ui_down") or code == KEY_S:
		_step(1)
	elif event.is_action_pressed(&"ui_up") or code == KEY_W:
		_step(-1)
	elif event.is_action_pressed(&"ui_accept"):
		_choose(selected)


## Continue and Load Game are there once something is saved, and Continue is then the one that shines.
func refresh() -> void:
	var saved: bool = not SaveGames.list().is_empty()
	for i: int in ITEMS.size():
		buttons[i].set_available(saved or not ITEMS[i][2])
	_select(1 if saved else 0)


## Steps aside for the table of saved journeys, and back.
func step_aside(away: bool) -> void:
	_open = not away
	for b: TitleButton in buttons:
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE if away else Control.MOUSE_FILTER_STOP
	create_tween().tween_property(_column, "modulate:a", 0.0 if away else 1.0, 0.25)


## Out of the dark: the picture first, then the menu.
func appear() -> void:
	var tw: Tween = create_tween()
	tw.tween_property(_curtain, "modulate:a", 0.0, 1.6).set_ease(Tween.EASE_IN_OUT).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(_column, "modulate:a", 1.0, 1.1).set_delay(0.6)
	tw.parallel().tween_property(_column, "position:x", 0.0, 1.1).from(-26.0).set_delay(0.6).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.parallel().tween_callback(func() -> void: _open = true).set_delay(0.7)


## The menu goes first, the picture is dark after `seconds`.
func leave(seconds: float) -> void:
	_open = false
	for b: TitleButton in buttons:
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tw: Tween = create_tween()
	tw.tween_property(_column, "modulate:a", 0.0, seconds * 0.4)
	tw.parallel().tween_property(_curtain, "modulate:a", 1.0, seconds * 0.4).set_delay(seconds * 0.6)


func _choose(i: int) -> void:
	if _open and buttons[i].available:
		_select(i)
		chosen.emit(ITEMS[i][0])


func _select(i: int) -> void:
	if not buttons[i].available:
		return
	selected = i
	for k: int in buttons.size():
		buttons[k].lit = k == i


func _step(by: int) -> void:
	var i: int = selected
	for k: int in buttons.size():
		i = posmod(i + by, buttons.size())
		if buttons[i].available:
			_select(i)
			return


func _picture(texture: Texture2D, width: float, top: float) -> void:
	var t: TextureRect = TextureRect.new()
	t.texture = texture
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.position = Vector2(MIDDLE - width * 0.5, top)
	t.size = Vector2(width, width * texture.get_height() / texture.get_width())
	t.self_modulate = Color(1.5, 1.5, 1.5)
	_column.add_child(t)


## A darkness that fades from one side of the screen.
func _shade(from: Vector2, to: Vector2, color: Color) -> void:
	var ramp: Gradient = Gradient.new()
	ramp.set_color(0, color)
	ramp.set_color(1, Color(color, 0.0))
	var g: GradientTexture2D = GradientTexture2D.new()
	g.gradient = ramp
	g.fill_from = from
	g.fill_to = to
	g.width = 256
	g.height = 256
	var t: TextureRect = TextureRect.new()
	t.texture = g
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(t)
	t.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
