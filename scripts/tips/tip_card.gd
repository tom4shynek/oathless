class_name TipCard
extends BookPage
## The card of a tip, at the left of the screen: a picture, what it is about, the keys. Comes and goes softly (Tips says when).

const WIDE: float = 430.0
const INNER: float = 24.0
const PLACE: Vector2 = Vector2(28, 318)
const ROW: float = 34.0
## Left free under it for the action bar's height.
const FOOT: float = 130.0

var tips: Tips
var _tip: TipDefinition  # the one drawn (still while it fades)
var _well: bool = false


func setup(p_tips: Tips) -> void:
	tips = p_tips
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0
	tips.changed.connect(_look)
	GameSettings.news().changed.connect(func(_id: StringName) -> void: queue_redraw())
	_look()


func _look() -> void:
	if tips.now == null:
		return
	_tip = tips.now
	_well = tips.well
	size = Vector2(WIDE, height(_tip, WIDE))
	queue_redraw()


func _process(delta: float) -> void:
	var on: bool = tips.is_seen()
	if on and modulate.a <= 0.0:
		_look()
	modulate.a = move_toward(modulate.a, 1.0 if on else 0.0, delta * (3.0 if on else 5.0))
	visible = modulate.a > 0.0
	var ease_in: float = 1.0 - pow(1.0 - modulate.a, 3.0)
	position = Vector2(PLACE.x - 26.0 * (1.0 - ease_in), minf(PLACE.y, get_viewport_rect().size.y - FOOT - size.y))


func _paint() -> void:
	if _tip != null:
		card(self, _tip, Rect2(Vector2.ZERO, size), _well)


static func _words_width(wide: float) -> float:
	return wide - INNER * 2.0 - 126.0


static func height(tip: TipDefinition, wide: float) -> float:
	var h: float = MapView.map_font().get_multiline_string_size(tip.words, HORIZONTAL_ALIGNMENT_LEFT, _words_width(wide), 17).y
	return maxf(92.0 + h, 158.0) + 20.0 + tip.keys.size() * ROW + 12.0


## Draws `tip` into `r` of a page (the screen's card, the journal).
static func card(page: BookPage, tip: TipDefinition, r: Rect2, done: bool = false) -> void:
	page.plate(r, Color(0.05, 0.045, 0.04, 0.96), Color(UiStyle.SELECTED_BORDER, 0.45), 7, 14)
	var at: Vector2 = Vector2(r.end.x - 82, r.position.y + 82)
	page.glow(at, 78, Color(1.0, 0.7, 0.3, 0.3))
	page.thing(icon(tip.picture), at, 120)
	page.say("GOOD TO KNOW", r.position + Vector2(INNER, 34), 13, UiStyle.SELECTED_BORDER)
	page.say_in(tip.title, r.position + Vector2(INNER, 70), 28, r.size.x - INNER - 156, UiStyle.TITLE, true)
	page.para(tip.words, r.position + Vector2(INNER, 100), _words_width(r.size.x), 17)
	var y: float = r.end.y - 12.0 - tip.keys.size() * ROW
	page.line(Vector2(r.position.x + INNER, y - 8.0), r.size.x - INNER * 2.0)
	var x: float = 0.0
	for row: Array in tip.keys:  # the words of all rows begin under one another
		x = maxf(x, _keys(page, row[0], Vector2(-9999, 0)))
	for row: Array in tip.keys:
		_keys(page, row[0], Vector2(r.position.x + INNER, y + ROW * 0.5 + 2.0))
		page.say(row[1], Vector2(r.position.x + INNER + x + 10.0, y + ROW * 0.5 + 8.0), 18, UiStyle.CAPTION, true)
		y += ROW
	if done:
		page.seal(r.position + Vector2(r.size.x - 40, r.size.y - 34), 15)


## Draws keys in a row, the first at `at`; returns how wide they are.
static func _keys(page: BookPage, keys: PackedStringArray, at: Vector2) -> float:
	var x: float = 0.0
	for k: String in keys:
		var code: int = -MOUSE_BUTTON_LEFT if k == "lmb" else -MOUSE_BUTTON_RIGHT if k == "rmb" else 0
		var letters: String = k
		if InputMap.has_action(k):
			for event: InputEvent in InputMap.action_get_events(k):
				if code == 0:
					code = GameSettings.code_of(event)
			letters = GameSettings.key_name(code) if code > 0 else ""
		var half: float = maxf(12.5, ThemeDB.fallback_font.get_string_size(letters, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x * 0.5 + 6.0) if code >= 0 else 12.5
		var c: Vector2 = at + Vector2(x + half, 0)
		if code != 0:
			UiStyle.draw_code(page, c, code, 12.5)
		else:
			UiStyle.draw_key(page, c, letters, 12.5)
		x += half * 2.0 + 5.0
	return x
