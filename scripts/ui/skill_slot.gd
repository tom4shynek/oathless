class_name SkillSlot
extends Control
## One place for an active skill: its picture, the shade that goes round like a
## clock while it rests, the seconds, a flash when it is ready again, its key.

const SIZE: float = 70.0
const GLOW: float = 26.0  # light around a ready one

var index: int = 0
var talent: TalentDefinition
var rest: float = 0.0  # share of the rest left
var seconds: float = 0.0
var flash: float = 0.0
var refusal: float = 0.0
var usable: bool = true
## Mana it takes, and is there too little of it now?
var cost: int = 0
var poor: bool = false
var lifted: bool = false  # being dragged somewhere else
var lit: bool = false  # something would be dropped here
static var _light: GradientTexture2D


func _init() -> void:
	custom_minimum_size = Vector2(SIZE, SIZE)
	mouse_filter = Control.MOUSE_FILTER_PASS


func show_skill(t: TalentDefinition) -> void:
	talent = t
	queue_redraw()


func _draw() -> void:
	var r: float = size.x * 0.5
	var c: Vector2 = size * 0.5
	var box: Rect2 = Rect2(Vector2.ZERO, size)
	var ready: bool = rest <= 0.0 and usable
	var full: bool = talent != null and not lifted
	var tone: Color = UiStyle.CALLING[talent.calling] if talent != null else UiStyle.CAPTION
	if full and ready:
		var glow: Color = Color(tone.lerp(Color(1, 0.9, 0.65), flash), 0.55 + 0.45 * flash)
		draw_texture_rect(_light_texture(), box.grow(GLOW * (1.0 + flash * 0.5)), false, glow)
	var ground: StyleBoxFlat = UiStyle.box(Color(0.045, 0.034, 0.024, 0.75 if full else 0.5), Color(0, 0, 0, 0.45), 3, 10)
	ground.expand_margin_left = 3
	ground.expand_margin_right = 3
	ground.expand_margin_top = 3
	ground.expand_margin_bottom = 3
	draw_style_box(ground, box)
	var edge: PackedVector2Array = outline(c, r - 1.0)
	if full and talent.icon != null:
		var uv: PackedVector2Array = []
		for p: Vector2 in edge:
			uv.append(Vector2(0.5, 0.5) + (p - c) / r * 0.40)
		draw_colored_polygon(edge, Color(1, 1, 1).lerp(Color(1.5, 1.4, 1.2), flash) if ready else Color(0.3, 0.38, 0.55) if poor else Color(0.62, 0.6, 0.58), uv, talent.icon)
	if full and rest > 0.0:
		var pie: PackedVector2Array = _pie(c, r - 1.0, rest)
		draw_colored_polygon(pie, Color(0.02, 0.015, 0.01, 0.55))
		draw_line(c, pie[1], Color(1, 0.9, 0.65, 0.65), 1.5, true)
	edge.append_array([edge[0], edge[1]])
	var rim: Color = UiStyle.SELECTED_BORDER if ready else Color(0.62, 0.54, 0.42, 0.65)
	if not full:
		rim = Color(UiStyle.TICK, 0.25)
	if lit:
		rim = Color(1, 0.95, 0.75)
	rim = rim.lerp(UiStyle.BAD, refusal)
	draw_polyline(edge, UiStyle.WOOD, 5.0, true)
	draw_polyline(edge, rim, 3.0 if lit else 2.0, true)
	if full and rest > 0.0:
		var font: Font = ThemeDB.fallback_font
		var px: int = roundi(r * 0.72)
		var number: String = str(ceili(seconds)) if seconds >= 1.0 else "%.1f" % seconds
		var at: Vector2 = c + Vector2(-font.get_string_size(number, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x * 0.5, px * 0.36)
		draw_string_outline(font, at, number, HORIZONTAL_ALIGNMENT_LEFT, -1, px, 6, Color(0, 0, 0, 0.85))
		draw_string(font, at, number, HORIZONTAL_ALIGNMENT_LEFT, -1, px, UiStyle.TEXT)
	if full and cost > 0:
		var small: Font = MapView.map_font()
		var price: String = str(cost)
		var there: Vector2 = Vector2(size.x - 6.0 - small.get_string_size(price, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x, size.y - 7.0)
		draw_string_outline(small, there, price, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, 6, Color(0.02, 0.03, 0.06, 0.9))
		draw_string(small, there, price, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UiStyle.BAD if poor else Color(0.62, 0.82, 1.0))
	UiStyle.draw_action(self, Vector2(13, 12), InputProvider.skill_action(index), 10.0)


## A square with round corners.
static func outline(at: Vector2, r: float) -> PackedVector2Array:
	const ROUND: float = 9.0
	var out: PackedVector2Array = []
	for k: int in 4:
		var corner: Vector2 = at + Vector2(r - ROUND, r - ROUND).rotated(PI * 0.5 * k)
		for s: int in 6:
			out.append(corner + Vector2.from_angle(PI * 0.5 * (k + s / 5.0)) * ROUND)
	return out


## What is left of the rest, from the top against the clock's way; its corners stay inside the square.
static func _pie(at: Vector2, r: float, share: float) -> PackedVector2Array:
	var out: PackedVector2Array = [at]
	for s: int in 49:
		var d: Vector2 = Vector2.from_angle(-PI * 0.5 - TAU * share * (1.0 - s / 48.0))
		out.append(at + d * minf(r / maxf(absf(d.x), absf(d.y)), r * 1.32))
	return out


static func _light_texture() -> GradientTexture2D:
	if _light == null:
		_light = GradientTexture2D.new()
		_light.fill = GradientTexture2D.FILL_RADIAL
		_light.fill_from = Vector2(0.5, 0.5)
		_light.fill_to = Vector2(0.5, 0.0)
		var g: Gradient = Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.45, 0.75, 1.0])
		g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.8), Color(1, 1, 1, 0.22), Color(1, 1, 1, 0)])
		_light.gradient = g
		_light.width = 128
		_light.height = 128
	return _light
