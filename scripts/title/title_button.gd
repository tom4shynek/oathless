class_name TitleButton
extends BaseButton
## A button of the title menu: a forged steel frame (tools/blender/title_buttons.py)
## that fills with a slowly breathing teal light when it is the chosen one.

const PLAIN: Texture2D = preload("res://assets/title/btn_steel_0.png")
const LIT: Texture2D = preload("res://assets/title/btn_steel_1.png")
const BODY: Vector2 = Vector2(440, 74)
const PICTURE: Vector2 = Vector2(500, 110)  # with the glow and the clasps
const TEAL: Color = Color(0.07, 0.66, 0.54)

var text: String = ""
## Can it be chosen at all?
var available: bool = true
var lit: bool = false

var _light: float = 0.0
var _time: float = 0.0


static func make(p_text: String, p_available: bool) -> TitleButton:
	var b: TitleButton = TitleButton.new()
	b.text = p_text
	b.size = BODY
	b.pivot_offset = BODY * 0.5
	b.focus_mode = Control.FOCUS_NONE
	b.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	b.set_available(p_available)
	return b


func set_available(on: bool) -> void:
	available = on
	disabled = not on
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if on else Control.CURSOR_ARROW


func _process(delta: float) -> void:
	_time += delta
	_light = move_toward(_light, 1.0 if lit else 0.0, delta * 5.0)
	scale = scale.lerp(Vector2.ONE * (0.985 if button_pressed or is_pressed() else 1.015 if lit and is_hovered() else 1.0), 1.0 - exp(-14.0 * delta))
	queue_redraw()


func _draw() -> void:
	var at: Rect2 = Rect2((BODY - PICTURE) * 0.5, PICTURE)
	draw_texture_rect(PLAIN, at, false, Color.WHITE if available else Color(0.93, 0.93, 0.93))
	if _light > 0.0:
		draw_texture_rect(LIT, at, false, Color(1, 1, 1, _light * (0.86 + 0.14 * sin(_time * 1.9))))
	var font: Font = MapView.map_font()
	var size_px: int = 31
	var wide: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px).x
	var base: Vector2 = Vector2((BODY.x - wide) * 0.5, BODY.y * 0.5 + (font.get_ascent(size_px) - font.get_descent(size_px)) * 0.5)
	if _light > 0.0:
		draw_string_outline(font, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, 12, Color(TEAL, 0.32 * _light))
	draw_string(font, base + Vector2(0, 2), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, Color(0, 0, 0, 0.7))
	var ink: Color = Color(0.6, 0.65, 0.64) if available else Color(0.56, 0.6, 0.59)
	draw_string(font, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, ink.lerp(Color(0.91, 1.0, 0.97), _light))
