class_name CollectionFeast
extends BookPage
## The great moment of a whole set, over the open journal when its reward is claimed: all it is made of standing
## together among drifting lights, the words, and what is the player's now.

const SIZE: Vector2 = Vector2(1040, 880)
const PAD: float = 36.0
const SPARKS: int = 46

var _set: CollectionSet
var _all: Collections
var _panel: WoodPanel
var _face: BookPage
var _scene: BookPage
var _sparks: BookPage
var _time: float = 0.0


func _ready() -> void:
	visible = false
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_panel = WoodPanel.make(0)
	_panel.custom_minimum_size = SIZE
	add_child(_panel)
	var inside: Control = Control.new()
	_panel.add_child(inside)
	_face = BookPage.new()
	_face._brush = _paint_face
	_face.size = SIZE
	_face.tip = tip
	inside.add_child(_face)
	_scene = _face.leaf(Rect2(PAD + 1, 183, SIZE.x - PAD * 2.0 - 2.0, 364), _paint_scene)
	_sparks = _face.leaf(Rect2(PAD + 1, 183, SIZE.x - PAD * 2.0 - 2.0, 364), _paint_sparks)


func show_set(s: CollectionSet, all: Collections) -> void:
	_set = s
	_all = all
	_panel.size = SIZE
	_panel.position = ((get_viewport_rect().size - SIZE) * 0.5).floor()
	_panel.pivot_offset = SIZE * 0.5
	visible = true
	modulate.a = 0.0
	_panel.scale = Vector2.ONE * 0.95
	_time = 0.0
	for page: BookPage in [self, _face, _scene]:
		page.queue_redraw()
	var tw: Tween = create_tween().set_parallel()
	tw.tween_property(self, "modulate:a", 1.0, 0.25)
	tw.tween_property(_panel, "scale", Vector2.ONE, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func close() -> void:
	visible = false
	if tip != null:
		tip.hide_card()


func _process(delta: float) -> void:
	if visible:
		_time += delta
		_sparks.queue_redraw()


func _paint() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.02, 0.02, 0.72))
	glow(size * 0.5 - Vector2(0, 60), 900, Color(JournalCollections.LOOK[_set.category][4], 0.13) if _set != null else Color.TRANSPARENT)


func _paint_face(page: BookPage) -> void:
	if _set == null:
		return
	var w: float = SIZE.x - PAD * 2.0
	page.say("COLLECTION COMPLETE", Vector2(SIZE.x * 0.5, 52), 15, UiStyle.SELECTED_BORDER, false, 1)
	page.line(Vector2(PAD + 160, 70), w - 320)
	page.say(_set.display_name, Vector2(SIZE.x * 0.5, 126), 52, UiStyle.TITLE, true, 1)
	page.say(_set.whole, Vector2(SIZE.x * 0.5, 158), 19, PROSE, true, 1)
	page.plate(Rect2(PAD, 182, w, 366), Color(0.03, 0.04, 0.05), UiStyle.EDGE, 3, 8)
	JournalCollections.cards(page, _all, _set, -1, Rect2(PAD, 562, w, 168), Callable())
	var b: Rect2 = Rect2(PAD, 744, w, 98)
	page.plate(b, Color(0.16, 0.115, 0.05, 0.55), Color(UiStyle.SELECTED_BORDER, 0.5))
	page.say("YOURS", b.position + Vector2(24, 54), 13, UiStyle.TEXT_DIM)
	JournalCollections.reward(page, _set, b.position + Vector2(96, 17))
	page.button(Rect2(b.end - Vector2(176, 73), Vector2(152, 48)), "Continue", close, true)


## Everybody of the set together: the tallest behind in the middle, the others beside; for places their photographs.
func _paint_scene(page: BookPage) -> void:
	if _set == null:
		return
	var n: int = _set.entries.size()
	var look: Array = JournalCollections.LOOK[_set.category]
	if _set.category == "places":  # slanted panes side by side
		var step: float = page.size.x / n
		for i: int in n:
			var t: Texture2D = place(_set.entries[i]["id"])
			if t == null:
				continue
			var x: float = i * step
			var lean: float = 34.0
			var pane: PackedVector2Array = [Vector2(x + (lean if i > 0 else -1.0), -1), Vector2(x + step + (lean if i < n - 1 else 1.0), -1), Vector2(x + step - (lean if i < n - 1 else -1.0), page.size.y + 1), Vector2(x - (lean if i > 0 else 1.0), page.size.y + 1)]
			var uvs: PackedVector2Array = []
			for p: Vector2 in pane:
				uvs.append(Vector2(0.5 + (p.x - x - step * 0.5) / (page.size.y * 1.67), p.y / page.size.y))
			page.draw_polygon(pane, PackedColorArray([Color.WHITE]), uvs, t)
			if i > 0:
				page.draw_line(pane[0], pane[3], Color(UiStyle.SELECTED_BORDER, 0.6), 1.6, true)
		page.shade(Rect2(0, page.size.y * 0.6, page.size.x, page.size.y * 0.4), Color(0.02, 0.025, 0.035, 0), Color(0.02, 0.025, 0.035, 0.6))
		return
	page.photo(soft(look[2]), Rect2(Vector2.ZERO, page.size), (look[3] as Color).darkened(0.15))
	page.shade(Rect2(0, page.size.y * 0.5, page.size.x, page.size.y * 0.5), Color(0.02, 0.025, 0.035, 0), Color(0.02, 0.025, 0.035, 0.85))
	var order: Array = range(n)  # from the sides to the middle, so that the middle stands in front
	order.sort_custom(func(a: int, b: int) -> bool: return absf(a - (n - 1) * 0.5) > absf(b - (n - 1) * 0.5))
	for i: int in order:
		var off: float = (i - (n - 1) * 0.5) / maxf((n - 1) * 0.5, 1.0)
		var side: float = lerpf(292.0, 222.0, absf(off))
		var c: Vector2 = Vector2(page.size.x * 0.5 + off * (page.size.x * 0.5 - 128.0), 330.0 - side * 0.5 - (1.0 - absf(off)) * 4.0)
		page.glow(c, side * 0.72, Color(look[4], 0.3))
		page.draw_set_transform(c + Vector2(0, side * 0.4), 0.0, Vector2(1.0, 0.16))
		page.glow(Vector2.ZERO, side * 0.55, Color(0, 0, 0, 0.9))
		page.draw_set_transform(Vector2.ZERO)
		page.thing(portrait(_set.entries[i]["id"]), c, side)


## Lights rising slowly.
func _paint_sparks(page: BookPage) -> void:
	var random: RandomNumberGenerator = RandomNumberGenerator.new()
	random.seed = 9
	for k: int in SPARKS:
		var at: Vector2 = Vector2(random.randf() * page.size.x, fposmod(random.randf() * page.size.y - _time * random.randf_range(8.0, 26.0), page.size.y))
		at.x += sin(_time * random.randf_range(0.4, 1.0) + k) * 9.0
		var a: float = random.randf_range(0.25, 0.8) * (0.7 + 0.3 * sin(_time * random.randf_range(1.0, 2.5) + k * 2.0)) * smoothstep(0.0, 50.0, at.y)
		page.glow(at, random.randf_range(4, 11), Color(1.0, 0.9, 0.62, a))
