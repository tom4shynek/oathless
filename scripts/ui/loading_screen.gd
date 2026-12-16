class_name LoadingScreen
extends Control
## What is seen while the world grows: the sword in the broken oath ring, the
## name, a thin line that fills and a few words about what is being made.
## The builder calls `step()` and waits for it, so a frame is drawn in between.

const LOGO: Texture2D = preload("res://assets/title/logo_gold.png")
const EMBLEM: Texture2D = preload("res://assets/title/emblem_ring_gold.png")
const LIGHT: Color = Color(1.0, 0.81, 0.43)
const HALF: float = 240.0  # of the line
const LINE_Y: float = 350.0  # below the middle

## How much is done, 0 .. 1. Never goes back.
var done: float = 0.0
var _words: Label
var _line: Control


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	var ground: WoodPanel = WoodPanel.make(0, Color(0.06, 0.065, 0.055, 1))
	ground.edge_color = Color.TRANSPARENT
	_spread(ground, 20.0)
	_spread(_glow([Color(0, 0, 0, 0), Color(0, 0, 0, 0.12), Color(0, 0, 0, 0.82)], Vector2(1.0, 1.0)))
	_centred(_glow([Color(0.9, 0.6, 0.25, 0.16), Color(0.9, 0.6, 0.25, 0.08), Color(0.9, 0.6, 0.25, 0.0)], Vector2(0.5, 0.0)), Rect2(-700, -740, 1400, 1400))
	_centred(_picture(EMBLEM), Rect2(-180, -410, 360, 448))
	var logo: TextureRect = _picture(LOGO)
	logo.self_modulate = Color(1.25, 1.25, 1.25)
	_centred(logo, Rect2(-370, 50, 740, 740.0 * LOGO.get_height() / LOGO.get_width()))
	_line = Control.new()
	_centred(_line, Rect2(-HALF, LINE_Y - 10, HALF * 2, 20))
	_line.draw.connect(_draw_line)
	_words = UiStyle.text("", 24, Color(0.93, 0.87, 0.72, 0.85), true)
	_words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_centred(_words, Rect2(-400, LINE_Y + 20, 800, 40))


## Show how far it is and let one frame be drawn.
func step(part: float, text: String = "") -> void:
	done = clampf(maxf(done, part), 0.0, 1.0)
	if text != "":
		_words.text = text
	_line.queue_redraw()
	await get_tree().process_frame


func words() -> String:
	return _words.text


func fade_out(seconds: float = 0.6) -> void:
	var fade: Tween = create_tween()
	fade.tween_property(self, "modulate:a", 0.0, seconds)
	fade.tween_callback(hide)


func _draw_line() -> void:
	var from: Vector2 = Vector2(0, 10)
	var to: Vector2 = Vector2(HALF * 2.0 * done, 10)
	_line.draw_line(from, Vector2(HALF * 2.0, 10), Color(1, 1, 1, 0.13), 2.0)
	if done > 0.0:
		for k: int in 5:
			_line.draw_line(from, to, Color(LIGHT, 0.07), 4.0 + k * 4.0)
		_line.draw_line(from, to, LIGHT, 2.5)
	UiStyle.draw_diamond(_line, to, 7.0, LIGHT, Color(1, 1, 1, 0.85))


func _picture(texture: Texture2D) -> TextureRect:
	var t: TextureRect = TextureRect.new()
	t.texture = texture
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	return t


## A round cloud of colour from the middle out.
func _glow(colors: Array[Color], to: Vector2) -> TextureRect:
	var ramp: Gradient = Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	ramp.colors = PackedColorArray(colors)
	var g: GradientTexture2D = GradientTexture2D.new()
	g.gradient = ramp
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = to
	g.width = 512
	g.height = 512
	return _picture(g)


func _spread(node: Control, beyond: float = 0.0) -> void:
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(node)
	node.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, int(-beyond))


## `at` is measured from the middle of the screen.
func _centred(node: Control, at: Rect2) -> void:
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(node)
	node.set_anchors_preset(Control.PRESET_CENTER)
	node.offset_left = at.position.x
	node.offset_top = at.position.y
	node.offset_right = at.end.x
	node.offset_bottom = at.end.y
