class_name UiStyle
extends RefCounted
## Shared look for panels and slots: warm dark wood-and-parchment tones that
## sit on top of the painted world without shouting.

const PANEL_BG: Color = Color(0.11, 0.09, 0.07, 0.9)
const PANEL_BORDER: Color = Color(0.86, 0.74, 0.52, 0.45)
const SLOT_EMPTY_BG: Color = Color(0.06, 0.05, 0.04, 0.5)
const SLOT_EMPTY_BORDER: Color = Color(1.0, 1.0, 1.0, 0.08)
const SLOT_FULL_BG: Color = Color(0.25, 0.2, 0.15, 0.92)
const SLOT_FULL_BORDER: Color = Color(0.95, 0.84, 0.6, 0.35)
const SELECTED_BORDER: Color = Color(1.0, 0.8, 0.32, 1.0)
const TEXT: Color = Color(0.96, 0.93, 0.85)
const TEXT_DIM: Color = Color(0.8, 0.75, 0.66, 0.8)


static func box(bg: Color, border: Color, border_width: int = 2, radius: int = 8) -> StyleBoxFlat:
	var style: StyleBoxFlat = StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = border
	style.set_border_width_all(border_width)
	style.set_corner_radius_all(radius)
	style.anti_aliasing = true
	return style


static func panel() -> StyleBoxFlat:
	var style: StyleBoxFlat = box(PANEL_BG, PANEL_BORDER, 2, 12)
	style.shadow_color = Color(0, 0, 0, 0.35)
	style.shadow_size = 10
	style.set_content_margin_all(20)
	return style


static func label(node: Label, size: int, color: Color = TEXT) -> void:
	node.add_theme_font_size_override("font_size", size)
	node.add_theme_color_override("font_color", color)
	node.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	node.add_theme_constant_override("outline_size", 6)


const GOOD: Color = Color(0.6, 0.92, 0.55)
## An enchanted weapon's "+3": the light of the White Stag's stone.
const ENCHANT: Color = Color(0.5, 1.0, 0.88)
const BAD: Color = Color(1.0, 0.5, 0.42)


## Buttons in the same wood-and-parchment look.
static func button(node: Button, font_size: int = 20) -> void:
	node.add_theme_stylebox_override("normal", box(Color(0.22, 0.18, 0.13, 0.95), Color(0.95, 0.84, 0.6, 0.25)))
	node.add_theme_stylebox_override("hover", box(Color(0.3, 0.24, 0.17, 0.95), Color(0.95, 0.84, 0.6, 0.5)))
	node.add_theme_stylebox_override("pressed", box(Color(0.36, 0.28, 0.16, 0.98), Color(SELECTED_BORDER, 0.6)))
	node.add_theme_stylebox_override("hover_pressed", box(Color(0.38, 0.3, 0.17, 0.98), Color(SELECTED_BORDER, 0.6)))
	node.add_theme_stylebox_override("disabled", box(Color(0.12, 0.1, 0.08, 0.8), Color(1, 1, 1, 0.06)))
	node.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	node.add_theme_font_size_override("font_size", font_size)
	node.add_theme_color_override("font_color", TEXT)
	node.add_theme_color_override("font_hover_color", TEXT)
	node.add_theme_color_override("font_pressed_color", TEXT)
	node.add_theme_color_override("font_hover_pressed_color", TEXT)
	node.add_theme_color_override("font_disabled_color", Color(TEXT_DIM, 0.45))
	node.focus_mode = Control.FOCUS_NONE


# ---------------------------------------------------------------- the minimap's look, for everything

const WOOD: Color = Color(0.17, 0.12, 0.08)
const WOOD_LIGHT: Color = Color(0.3, 0.21, 0.13, 0.6)
const WOOD_DARK: Color = Color(0.2, 0.14, 0.09)
const TICK: Color = Color(0.95, 0.84, 0.6, 0.6)
const TITLE: Color = Color(0.98, 0.88, 0.62)
const CAPTION: Color = Color(0.96, 0.9, 0.74)
const RULE: Color = Color(0.86, 0.74, 0.52, 0.3)
## Hairline round windows and cards.
const EDGE: Color = Color(0.95, 0.88, 0.74, 0.13)
const FRAME: float = 11.0
## common, uncommon, rare, epic
const RARITY: Array[Color] = [Color(0.9, 0.86, 0.76), Color(0.56, 0.84, 0.46), Color(0.42, 0.7, 0.98), Color(0.8, 0.56, 1.0)]
## The callings of the skill tree.
const CALLING: Dictionary[String, Color] = {"warrior": Color("#e8693a"), "hunter": Color("#93c24a"), "mage": Color("#5aa8ee"), "core": Color("#e3c37a")}


## The wooden frame with its gold edges round `rect`: soft shadow, grain, ticks and a diamond in each corner.
static func draw_frame(ci: CanvasItem, rect: Rect2, width: float = FRAME, diamonds: bool = true, radius: int = 9) -> void:
	var shadow: StyleBoxFlat = box(Color.TRANSPARENT, Color.TRANSPARENT, 0, radius)
	shadow.draw_center = false
	shadow.shadow_color = Color(0, 0, 0, 0.5)
	shadow.shadow_size = roundi(width * 1.6)
	ci.draw_style_box(shadow, rect)
	_ring(ci, rect, WOOD, roundi(width), radius)
	_ring(ci, rect.grow(-width * 0.33), WOOD_LIGHT, roundi(width * 0.34), maxi(radius - 3, 0))
	_ring(ci, rect, Color(PANEL_BORDER, 0.6), 2, radius)
	_ring(ci, rect.grow(-width + 1.5), Color(SELECTED_BORDER, 0.8), 2, maxi(radius - 5, 1))
	if width < 8.0:
		return
	var step: float = 46.0
	for side: int in 4:
		var length: float = rect.size.x if side < 2 else rect.size.y
		var n: int = maxi(1, roundi(length / step))
		for k: int in range(1, n):
			var f: float = length * k / n
			var reach: float = width * (0.7 if k % 4 == 0 else 0.42)
			var a: Vector2
			var d: Vector2
			match side:
				0: a = rect.position + Vector2(f, width - 1.5); d = Vector2.UP
				1: a = rect.position + Vector2(f, rect.size.y - width + 1.5); d = Vector2.DOWN
				2: a = rect.position + Vector2(width - 1.5, f); d = Vector2.LEFT
				_: a = rect.position + Vector2(rect.size.x - width + 1.5, f); d = Vector2.RIGHT
			ci.draw_line(a, a + d * reach, Color(TICK, 0.55 if k % 4 == 0 else 0.3), 1.5, true)
	if diamonds:
		for corner: Vector2 in [Vector2.ZERO, Vector2(1, 0), Vector2(0, 1), Vector2.ONE]:
			draw_diamond(ci, rect.position + corner * rect.size + (Vector2(0.5, 0.5) - corner) * width, width * 0.95)


static func draw_diamond(ci: CanvasItem, at: Vector2, r: float, fill: Color = WOOD_DARK, edge: Color = SELECTED_BORDER) -> void:
	var points: PackedVector2Array = [at + Vector2(0, -r), at + Vector2(r * 0.85, 0), at + Vector2(0, r), at + Vector2(-r * 0.85, 0)]
	ci.draw_colored_polygon(points, fill)
	points.append(points[0])
	ci.draw_polyline(points, edge, 1.8, true)


## A round wooden ring like the minimap's.
static func draw_ring(ci: CanvasItem, at: Vector2, inner: float, width: float, gold: Color = SELECTED_BORDER, ticks: int = 0) -> void:
	var r: float = inner + width * 0.5
	ci.draw_arc(at, r + 1.5, 0, TAU, 72, Color(0, 0, 0, 0.35), width + 6.0, true)
	ci.draw_arc(at, r, 0, TAU, 72, WOOD, width, true)
	ci.draw_arc(at, r, 0, TAU, 72, WOOD_LIGHT, width * 0.35, true)
	ci.draw_arc(at, inner, 0, TAU, 72, Color(gold, gold.a * 0.85), 1.8, true)
	ci.draw_arc(at, inner + width, 0, TAU, 72, PANEL_BORDER, 1.6, true)
	for i: int in ticks:
		var d: Vector2 = Vector2.from_angle(TAU * i / ticks)
		ci.draw_line(at + d * (inner + 1.5), at + d * (inner + width * 0.6), TICK, 1.5, true)


## A key on a small round badge, as "M" on the minimap. Longer names get a wider one.
static func draw_key(ci: CanvasItem, at: Vector2, text: String, r: float = 12.0) -> void:
	var font: Font = ThemeDB.fallback_font
	var size: int = roundi(r * 1.25)
	var w: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var half: float = maxf(r, w * 0.5 + r * 0.45)
	var badge: StyleBoxFlat = box(WOOD_DARK, Color(PANEL_BORDER, 0.8), 2, roundi(r))
	ci.draw_style_box(badge, Rect2(at - Vector2(half, r), Vector2(half, r) * 2.0))
	ci.draw_string(font, at + Vector2(-w * 0.5, size * 0.36), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, TEXT)


## The key of an action as it is set now; a mouse button is a small mouse.
static func draw_action(ci: CanvasItem, at: Vector2, action: StringName, r: float = 12.0) -> void:
	for event: InputEvent in InputMap.action_get_events(action) if InputMap.has_action(action) else []:
		var code: int = GameSettings.code_of(event)
		if code != 0:
			draw_code(ci, at, code, r)
			return


## A key, or a mouse button (-its number).
static func draw_code(ci: CanvasItem, at: Vector2, code: int, r: float = 12.0) -> void:
	if code == -MOUSE_BUTTON_LEFT or code == -MOUSE_BUTTON_RIGHT:
		draw_mouse(ci, at, code == -MOUSE_BUTTON_RIGHT, r)
	else:
		draw_key(ci, at, GameSettings.key_name(code), r)


## A mouse with one of its buttons lit, on the same badge as the keys.
static func draw_mouse(ci: CanvasItem, at: Vector2, right: bool, r: float = 12.0) -> void:
	ci.draw_style_box(box(WOOD_DARK, Color(PANEL_BORDER, 0.8), 2, roundi(r)), Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0))
	var w: float = r * 0.46
	var body: Rect2 = Rect2(at - Vector2(w, r * 0.66), Vector2(w * 2.0, r * 1.32))
	var lit: StyleBoxFlat = box(SELECTED_BORDER, Color.TRANSPARENT, 0, 0)
	if right:
		lit.corner_radius_top_right = roundi(w)
	else:
		lit.corner_radius_top_left = roundi(w)
	ci.draw_style_box(lit, Rect2(at.x if right else body.position.x, body.position.y, w, r * 0.6))
	var shell: StyleBoxFlat = box(Color.TRANSPARENT, TEXT, 1, roundi(w))
	shell.draw_center = false
	ci.draw_style_box(shell, body)
	ci.draw_line(Vector2(body.position.x, body.position.y + r * 0.6), Vector2(body.end.x, body.position.y + r * 0.6), TEXT, 1.0)


static func title(node: Label, size: int, color: Color = TITLE) -> void:
	node.add_theme_font_override("font", MapView.map_font())
	label(node, size, color)


## A label ready to add.
static func text(content: String, size: int, color: Color = TEXT, serif: bool = false) -> Label:
	var node: Label = Label.new()
	node.text = content
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if serif:
		title(node, size, color)
	else:
		label(node, size, color)
	return node


## A list's scroll bar, narrow and quiet.
static func thin_bar(bar: VScrollBar) -> void:
	bar.custom_minimum_size.x = 6
	bar.add_theme_stylebox_override("scroll", box(Color(1, 1, 1, 0.04), Color.TRANSPARENT, 0, 3))
	for state: String in ["grabber", "grabber_highlight", "grabber_pressed"]:
		bar.add_theme_stylebox_override(state, box(Color(TICK, 0.35 if state == "grabber" else 0.6), Color.TRANSPARENT, 0, 3))


## A thin gold line with a small diamond in the middle.
static func rule() -> Control:
	var line: Control = Control.new()
	line.custom_minimum_size = Vector2(0, 13)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.draw.connect(func() -> void:
		var c: Vector2 = line.size * 0.5
		line.draw_line(Vector2(0, c.y), Vector2(c.x - 11, c.y), RULE, 1.5)
		line.draw_line(Vector2(c.x + 11, c.y), Vector2(line.size.x, c.y), RULE, 1.5)
		draw_diamond(line, c, 4.0, Color(WOOD_DARK, 0.0), Color(PANEL_BORDER, 0.45)))
	return line


static func _ring(ci: CanvasItem, rect: Rect2, color: Color, width: int, radius: int) -> void:
	var style: StyleBoxFlat = box(Color.TRANSPARENT, color, width, radius)
	style.draw_center = false
	ci.draw_style_box(style, rect)
