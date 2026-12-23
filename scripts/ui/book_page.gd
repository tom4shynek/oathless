class_name BookPage
extends Control
## A hand-drawn page of the journal (its quests, its Collections, the toast and the feast of a whole set): draws itself in
## `_paint()` with the brushes below and keeps the spots that can be clicked or pointed at, set anew with every drawing.
## A page inside a page (`leaf()`) paints with a function of its own and may be clipped.

const INK_DARK: Color = Color(0.05, 0.04, 0.03)
const PROSE: Color = Color(0.93, 0.89, 0.8)
const JOURNAL: String = "res://assets/journal/"

## The card that names what the mouse is on (the window's).
var tip: TooltipCard

var _spots: Array[Dictionary] = []  # {rect, do, tell}
var _mouse: Vector2 = -Vector2.ONE
var _on: Rect2 = Rect2()
var _brush: Callable
var _shown_now: Array[Texture2D] = []  # what this page shows stays loaded, whoever calls forget()

static var _pictures: Dictionary[String, Texture2D] = {}
static var _glow: GradientTexture2D


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_exited.connect(func() -> void: _point(-Vector2.ONE))


## A part of this page that is painted by `brush(page)`; `clipped` = no light spills over its edge.
func leaf(rect: Rect2, brush: Callable, clipped: bool = true) -> BookPage:
	var page: BookPage = BookPage.new()
	page._brush = brush
	page.position = rect.position
	page.size = rect.size
	page.clip_contents = clipped
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(page)
	return page


func _paint() -> void:
	if _brush.is_valid():
		_brush.call(self)


func _draw() -> void:
	_spots.clear()
	_shown_now.clear()
	_paint()


# ---------------------------------------------------------------- clicking and pointing

## What lies in `rect` can be clicked (`do`) and pointed at (`tell(rect on the screen)` shows the card).
func spot(rect: Rect2, do: Callable = Callable(), tell: Callable = Callable()) -> void:
	_spots.append({"rect": rect, "do": do, "tell": tell})


## Is the mouse on it? (asked while painting)
func over(rect: Rect2) -> bool:
	return rect.has_point(_mouse)


## The spot at `at`, the last painted first.
func _spot_at(at: Vector2) -> Dictionary:
	for i: int in range(_spots.size() - 1, -1, -1):
		if (_spots[i]["rect"] as Rect2).has_point(at):
			return _spots[i]
	return {}


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_point((event as InputEventMouseMotion).position)
	var click: InputEventMouseButton = event as InputEventMouseButton
	if click != null and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		press(click.position)


## A click at `at`: true if something was there.
func press(at: Vector2) -> bool:
	var s: Dictionary = _spot_at(at)
	if s.is_empty() or not (s["do"] as Callable).is_valid():
		return false
	accept_event()
	(s["do"] as Callable).call()
	return true


func _point(at: Vector2) -> void:
	_mouse = at
	var s: Dictionary = _spot_at(at)
	var rect: Rect2 = s.get("rect", Rect2())
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if not s.is_empty() and (s["do"] as Callable).is_valid() else Control.CURSOR_ARROW
	if rect == _on:
		return
	_on = rect
	queue_redraw()
	if tip == null:
		return
	if not s.is_empty() and (s["tell"] as Callable).is_valid():
		(s["tell"] as Callable).call(Rect2(global_position + rect.position, rect.size))
	else:
		tip.hide_card()


## Names a thing on the card: an item with all it does, anything else by its name.
func tell_item(id: String) -> Callable:
	var item: ItemDefinition = ItemDefinition.by_id(id)
	return func(beside: Rect2) -> void: tip.show_item(item, beside)


func tell_words(title: String, kind: String) -> Callable:
	return func(beside: Rect2) -> void:
		tip.begin(title, UiStyle.TITLE, kind, beside)
		tip.finish()


# ---------------------------------------------------------------- pictures

static func _load(path: String) -> Texture2D:
	if not _pictures.has(path):
		_pictures[path] = load(path) if ResourceLoader.exists(path) else null
	return _pictures[path]


## The great picture of a creature, plant or treasure (null = none).
static func portrait(id: String) -> Texture2D:
	return _load("%sportraits/%s.webp" % [JOURNAL, id])


## A small one: a creature, a person ("npc_bram"), a thing of a quest; else the icon of an item or a chest.
static func small(id: String) -> Texture2D:
	var own: Texture2D = _load("%ssmall/%s.webp" % [JOURNAL, id])
	return own if own != null else icon(id)


## An icon that also looks well at half its size.
static func icon(id: String) -> Texture2D:
	var key: String = "icon:" + id
	if not _pictures.has(key):
		var path: String = "res://assets/icons/%s.png" % id
		var item: ItemDefinition = ItemDefinition.by_id(id)
		var t: Texture2D = item.icon if item != null else null
		if t == null and ResourceLoader.exists(path):
			t = load(path)
		var im: Image = t.get_image() if t != null else null
		if im != null and not im.is_empty() and not im.is_compressed():
			im.generate_mipmaps()
			t = ImageTexture.create_from_image(im)
		_pictures[key] = t
	return _pictures[key]


## The photograph of a place (null = none was taken).
static func place(id: String) -> Texture2D:
	return _load("%splaces/%s.webp" % [JOURNAL, id])


## The same out of focus, for a ground behind a portrait.
static func soft(id: String) -> Texture2D:
	var key: String = "soft:" + id
	if not _pictures.has(key):
		var t: Texture2D = place(id)
		var im: Image = t.get_image() if t != null else null
		if im != null and not im.is_empty():
			im.clear_mipmaps()
			im.convert(Image.FORMAT_RGB8)
			im.resize(40, 24, Image.INTERPOLATE_LANCZOS)
			im.resize(480, 288, Image.INTERPOLATE_CUBIC)
			t = ImageTexture.create_from_image(im)
		_pictures[key] = t
	return _pictures[key]


## Lets go of every picture (the journal was closed).
static func forget() -> void:
	_pictures.clear()


# ---------------------------------------------------------------- brushes

func say(words: String, at: Vector2, font_size: int, color: Color = UiStyle.TEXT, serif: bool = false, align: int = 0) -> float:
	var f: Font = MapView.map_font() if serif else ThemeDB.fallback_font
	var w: float = f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var p: Vector2 = at - Vector2(w * 0.5 * align, 0)
	draw_string_outline(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 5, Color(0, 0, 0, 0.7 * color.a))
	draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
	return w


## The same, written smaller if it would be wider than `width`.
func say_in(words: String, at: Vector2, font_size: int, width: float, color: Color = UiStyle.TEXT, serif: bool = false, align: int = 0) -> void:
	var f: Font = MapView.map_font() if serif else ThemeDB.fallback_font
	while font_size > 11 and f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x > width:
		font_size -= 1
	say(words, at, font_size, color, serif, align)


## Several lines; returns how high they are.
func para(words: String, at: Vector2, width: float, font_size: int, color: Color = PROSE, lines: int = -1, centred: bool = false, serif: bool = true) -> float:
	var f: Font = MapView.map_font() if serif else ThemeDB.fallback_font
	var align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER if centred else HORIZONTAL_ALIGNMENT_LEFT
	draw_multiline_string_outline(f, at, words, align, width, font_size, lines, 5, Color(0, 0, 0, 0.7 * color.a))
	draw_multiline_string(f, at, words, align, width, font_size, lines, color)
	return f.get_multiline_string_size(words, align, width, font_size, lines).y


func glow(at: Vector2, r: float, color: Color) -> void:
	if _glow == null:
		_glow = GradientTexture2D.new()
		_glow.fill = GradientTexture2D.FILL_RADIAL
		_glow.fill_from = Vector2(0.5, 0.5)
		_glow.fill_to = Vector2(1.0, 0.5)
		var g: Gradient = Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.36), Color(1, 1, 1, 0)])
		_glow.gradient = g
	draw_texture_rect(_glow, Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0), false, color)


## A thing in the middle of `at`; not known yet = only its dark shape.
func thing(t: Texture2D, at: Vector2, side: float, known: bool = true) -> void:
	if t != null:
		_shown_now.append(t)
		draw_texture_rect(t, Rect2(at - Vector2(side, side) * 0.5, Vector2(side, side)), false, Color.WHITE if known else Color(0.02, 0.018, 0.014, 0.94))


## A picture that fills `rect`, cut at its sides and never stretched.
func photo(t: Texture2D, rect: Rect2, tint: Color = Color.WHITE) -> void:
	if t == null:
		return
	_shown_now.append(t)
	var from: Vector2 = t.get_size()
	var want: float = rect.size.x / rect.size.y
	var part: Vector2 = Vector2(from.y * want, from.y) if from.x / from.y > want else Vector2(from.x, from.x / want)
	draw_texture_rect_region(t, rect, Rect2((from - part) * 0.5, part), tint)


## A round picture with a hairline edge.
func medallion(t: Texture2D, at: Vector2, r: float, edge: Color, ground: Color = Color(0.13, 0.105, 0.08)) -> void:
	draw_circle(at, r, ground, true, -1.0, true)
	if t != null:
		_shown_now.append(t)
		var points: PackedVector2Array = []
		var uvs: PackedVector2Array = []
		for k: int in 40:
			var d: Vector2 = Vector2.from_angle(TAU * k / 40.0)
			points.append(at + d * (r - 0.5))
			uvs.append(Vector2(0.5, 0.5) + d * 0.5)
		draw_polygon(points, PackedColorArray([Color.WHITE]), uvs, t)
	draw_arc(at, r, 0, TAU, 56, edge, 1.6, true)


func plate(rect: Rect2, ground: Color, edge: Color = UiStyle.EDGE, radius: int = 7, shadow: int = 0) -> void:
	var b: StyleBoxFlat = UiStyle.box(ground, edge, 1, radius)
	if shadow > 0:
		b.shadow_color = Color(0, 0, 0, 0.5)
		b.shadow_size = shadow
	draw_style_box(b, rect)


func bar(rect: Rect2, part: float, color: Color = UiStyle.SELECTED_BORDER) -> void:
	plate(rect, Color(0, 0, 0, 0.5), Color(1, 1, 1, 0.07), 3)
	if part > 0.0:
		plate(Rect2(rect.position + Vector2.ONE, Vector2(maxf(rect.size.x * minf(part, 1.0) - 2.0, 4.0), rect.size.y - 2.0)), Color(color, 0.85), Color.TRANSPARENT, 2)


func line(from: Vector2, width: float) -> void:
	var c: float = from.x + width * 0.5
	draw_line(from, Vector2(c - 11, from.y), UiStyle.RULE, 1.5)
	draw_line(Vector2(c + 11, from.y), from + Vector2(width, 0), UiStyle.RULE, 1.5)
	UiStyle.draw_diamond(self, Vector2(c, from.y), 4.0, Color(UiStyle.WOOD_DARK, 0), Color(UiStyle.PANEL_BORDER, 0.45))


## From one shade to another, downwards or (`across`) to the right.
func shade(rect: Rect2, a: Color, b: Color, across: bool = false) -> void:
	var e: Vector2 = rect.end
	draw_polygon(PackedVector2Array([rect.position, Vector2(e.x, rect.position.y), e, Vector2(rect.position.x, e.y)]),
		PackedColorArray([a, b, b, a] if across else [a, a, b, b]))


## A small seal with a tick: done.
func seal(at: Vector2, r: float) -> void:
	glow(at, r * 2.4, Color(1.0, 0.75, 0.3, 0.35))
	UiStyle.draw_diamond(self, at, r, Color(0.86, 0.62, 0.2), Color(1.0, 0.9, 0.6))
	draw_polyline(PackedVector2Array([at + Vector2(-0.36, 0.0) * r, at + Vector2(-0.08, 0.3) * r, at + Vector2(0.38, -0.28) * r]), Color(0.16, 0.09, 0.03), maxf(r * 0.22, 1.4), true)


## A row of diamonds that ends at `right`, one for each of `full`.
func pips(right: Vector2, full: Array, r: float = 10.0, step: float = 28.0, color: Color = UiStyle.SELECTED_BORDER) -> void:
	for i: int in full.size():
		pip(right - Vector2(r + 2.0 + (full.size() - 1 - i) * step, 0), r, full[i], color)


func pip(at: Vector2, r: float, full: bool, color: Color = UiStyle.SELECTED_BORDER) -> void:
	UiStyle.draw_diamond(self, at, r, color if full else Color(0.1, 0.08, 0.06), Color(color, 1.0 if full else 0.35))


## A slot with a thing in it.
func slot(rect: Rect2, t: Texture2D, edge: Color = UiStyle.SLOT_FULL_BORDER, count: int = 1) -> void:
	plate(rect, UiStyle.SLOT_FULL_BG, Color(edge, 0.8) if over(rect) else edge)
	glow(rect.get_center(), rect.size.x * 0.5, Color(1.0, 0.9, 0.7, 0.3))
	thing(t, rect.get_center(), rect.size.x - 9.0)
	if count > 1:
		say(str(count), rect.end - Vector2(6, 7), 15, UiStyle.TEXT, false, 2)


## Nobody knows yet what is there.
func blank(rect: Rect2, font_size: int = 26) -> void:
	plate(rect, Color(0.06, 0.05, 0.04, 0.7), Color(1, 1, 1, 0.09))
	say("?", rect.get_center() + Vector2(0, font_size * 0.38), font_size, Color(UiStyle.CAPTION, 0.45), true, 1)


## Contour lines of a land not walked yet, always the same for one `seed_id`.
func fog(rect: Rect2, seed_id: int) -> void:
	draw_rect(rect, Color(0.075, 0.06, 0.045))
	var hill: FastNoiseLite = FastNoiseLite.new()
	hill.seed = seed_id
	hill.frequency = 0.45
	hill.fractal_octaves = 1
	var c: Vector2 = rect.get_center()
	var unit: float = rect.size.y * 0.24
	for k: int in range(1, 7):
		var ring: PackedVector2Array = []
		for a: int in 73:
			var d: Vector2 = Vector2.from_angle(TAU * a / 72.0)
			var reach: float = k * unit * (1.0 + 0.6 * hill.get_noise_2d(d.x * 2.2 + k * 0.25, d.y * 2.2))
			ring.append((c + d * reach * Vector2(1.45, 0.9)).clamp(rect.position, rect.end))
		draw_polyline(ring, Color(0.95, 0.8, 0.5, 0.17), 1.3, true)
	draw_rect(rect, Color(0.95, 0.84, 0.6, 0.15), false, 1.0)


## A button; the gold one (`rich`) shines.
func button(rect: Rect2, words: String, do: Callable, rich: bool = false) -> void:
	var on: bool = over(rect)
	if rich:
		glow(rect.get_center(), rect.size.x * 0.75, Color(1.0, 0.72, 0.3, 0.32 if on else 0.22))
		plate(rect, Color(0.48, 0.37, 0.19) if on else Color(0.38, 0.29, 0.15), Color(UiStyle.SELECTED_BORDER, 1.0 if on else 0.85))
	else:
		plate(rect, Color(0.3, 0.24, 0.17, 0.95) if on else Color(0.2, 0.16, 0.12, 0.9), Color(0.95, 0.84, 0.6, 0.5 if on else 0.22))
	say(words, rect.get_center() + Vector2(0, 8 if rich else 6), 23 if rich else 18, UiStyle.TITLE if rich or on else UiStyle.TEXT, true, 1)
	spot(rect, do)


## A look of the wardrobe in a slot, in its own light; `known` = false: only its dark shape. Pointing at it tells how it is earned.
func look(rect: Rect2, piece: CosmeticDefinition, known: bool = true, hint: String = "") -> void:
	plate(rect, Color(0.08, 0.075, 0.07, 0.95), Color(piece.light, 0.9 if over(rect) else 0.45 if known else 0.2))
	glow(rect.get_center(), rect.size.x * 0.5, Color(piece.light, 0.42 if known else 0.2))
	thing(icon("cosmetics/" + piece.id), rect.get_center(), rect.size.x - 8.0, known)
	spot(rect, Callable(), tell_look(piece, known, hint))


func tell_look(piece: CosmeticDefinition, known: bool = true, hint: String = "") -> Callable:
	return func(beside: Rect2) -> void: tip.show_look(piece, beside, known, hint)


## The box with experience, then its things (item ids): what a set or a quest gives. Returns where it ends.
func gifts(at: Vector2, xp: int, things: Dictionary, side: float = 64.0) -> float:
	var x: float = at.x
	if xp > 0:
		plate(Rect2(at, Vector2(92, side)), Color(0.05, 0.14, 0.12, 0.95), Color(UiStyle.ENCHANT, 0.4))
		say("%d XP" % xp, at + Vector2(46, side * 0.5 + 7), 20, UiStyle.ENCHANT, true, 1)
		x += 108.0
	for id: String in things:
		var item: ItemDefinition = ItemDefinition.by_id(id)
		if item == null:
			continue
		var r: Rect2 = Rect2(x, at.y, side, side)
		slot(r, icon(id), Color(UiStyle.RARITY[clampi(item.rarity, 0, 3)], 0.6), int(things[id]))
		spot(r, Callable(), tell_item(id))
		x += side + 10.0
	return x


## The great picture on the right of a panel, its words go over the dark left side: `t` = a portrait before the
## blurred `ground` with `light` behind it, or with no portrait the photograph itself.
func hero(t: Texture2D, ground: Texture2D, tint: Color, light: Color, side: float, known: bool = true) -> void:
	var r: Rect2 = Rect2(Vector2.ZERO, size)
	draw_rect(r, INK_DARK)
	if t == null:
		var wide: float = minf(size.y * 1.67, size.x)
		photo(ground, Rect2(size.x - wide, 0, wide, size.y), tint)
		shade(Rect2(size.x - wide - 1, 0, wide * 0.62, size.y), INK_DARK, Color(INK_DARK, 0.0), true)
	else:
		photo(ground, r, tint)
		shade(Rect2(0, 0, size.x * 0.62, size.y), Color(INK_DARK, 0.96), Color(INK_DARK, 0.0), true)
	shade(Rect2(0, size.y * 0.68, size.x, size.y * 0.32), Color(0.04, 0.03, 0.02, 0), Color(0.04, 0.03, 0.02, 0.75))
	if t == null:
		return
	var c: Vector2 = Vector2(size.x - 262, size.y * 0.51)
	glow(c + Vector2(10, -20), side * 0.76, light)
	draw_set_transform(c + Vector2(0, side * 0.37), 0.0, Vector2(1.0, 0.16))
	glow(Vector2.ZERO, side * 0.6, Color(0, 0, 0, 1.0))
	draw_set_transform(Vector2.ZERO)
	thing(t, c, side, known)
