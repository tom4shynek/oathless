class_name CollectionToast
extends BookPage
## Bottom right, over the loot: something new in the Collections, an entry finished, a whole set. One after another.

const SIZE: Vector2 = Vector2(440, 150)
const STAY: float = 3.6
const MARGIN: float = 14.0

## What it must not cover (the loot feed): it stands above its lines.
var above: Control
## How much of the foot of the screen something else takes (the shelf of the build menu).
var foot: float = 0.0
var _queue: Array[Dictionary] = []
var _now: Dictionary = {}
var _collections: Collections


func setup(collections: Collections, loot: Control = null) -> void:
	_collections = collections
	above = loot
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0
	collections.found.connect(func(e: Dictionary, s: CollectionSet, _whole: bool) -> void: _tell(CollectionSet.CATEGORIES[s.category][1], e["name"], s.display_name, e, s))
	collections.entry_done.connect(func(e: Dictionary, s: CollectionSet) -> void: _tell("%s  %d OF %d" % [e["counted"], e["need"], e["need"]], e["name"], s.display_name, e, s))
	collections.set_done.connect(func(s: CollectionSet) -> void: _tell("COLLECTION COMPLETE", s.display_name, "Your reward waits in the journal", s.entries[-1], s))


## A look for the wardrobe has come.
func look_came(piece: CosmeticDefinition) -> void:
	_queue.append({"head": "A COMPANION COMES" if piece.slot == "companion" else "NEW LOOK", "title": piece.display_name, "sub": "In your Cosmetics (I)", "look": piece})
	if _now.is_empty():
		_next()


## What it says now ("" = nothing).
func text() -> String:
	return "%s|%s" % [_now["head"], _now["title"]] if not _now.is_empty() else ""


func _tell(head: String, title: String, sub: String, entry: Dictionary, s: CollectionSet) -> void:
	_queue.append({"head": head, "title": title, "sub": sub, "entry": entry, "set": s, "full": s.entries.map(_collections.is_done)})
	if _now.is_empty():
		_next()


func _next() -> void:
	_now = _queue.pop_front() if not _queue.is_empty() else {}
	if _now.is_empty():
		return
	queue_redraw()
	var tw: Tween = create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.3)
	tw.tween_interval(STAY if _queue.size() < 3 else STAY * 0.55)
	tw.tween_property(self, "modulate:a", 0.0, 0.4)
	tw.tween_callback(_next)


func _process(_delta: float) -> void:
	if _now.is_empty():
		return
	var room: Vector2 = get_viewport_rect().size
	var top: float = room.y - 270.0
	if above != null:
		for line: Control in above.get_children():
			top = minf(top, above.global_position.y + line.position.y)
	position = Vector2(room.x - 24.0 - SIZE.x, minf(room.y - maxf(420.0, foot + SIZE.y + MARGIN), top - SIZE.y - MARGIN))


func _paint() -> void:
	if _now.is_empty():
		return
	if _now.has("look"):
		_paint_look(_now["look"])
		return
	var s: CollectionSet = _now["set"]
	var id: String = _now["entry"]["id"]
	var look: Array = JournalCollections.LOOK[s.category]
	plate(Rect2(Vector2.ZERO, SIZE), Color(0.05, 0.045, 0.04, 0.97), Color(UiStyle.SELECTED_BORDER, 0.45), 7, 14)
	var inner: Rect2 = Rect2(1, 1, SIZE.x - 2, SIZE.y - 2)
	if s.category == "places":
		photo(place(id), Rect2(inner.end.x - 236, 1, 236, inner.size.y))
		shade(Rect2(inner.end.x - 237, 1, 170, inner.size.y), INK_DARK, Color(INK_DARK, 0.0), true)
	else:
		photo(soft(look[2]), inner, (look[3] as Color).darkened(0.25))
		shade(Rect2(1, 1, 330, inner.size.y), Color(INK_DARK, 0.97), Color(INK_DARK, 0.0), true)
		glow(Vector2(352, 74), 74, Color(look[4], 0.42))
		thing(portrait(id), Vector2(352, 74), 138)
	say(_now["head"], Vector2(22, 32), 13, UiStyle.SELECTED_BORDER)
	say_in(_now["title"], Vector2(22, 70), 32, 270, UiStyle.TITLE, true)
	say(_now["sub"], Vector2(22, 100), 18, PROSE, true)
	for i: int in (_now["full"] as Array).size():
		pip(Vector2(30 + i * 24, 124), 8.0, _now["full"][i])


func _paint_look(piece: CosmeticDefinition) -> void:
	plate(Rect2(Vector2.ZERO, SIZE), Color(0.05, 0.045, 0.04, 0.97), Color(piece.light, 0.55), 7, 14)
	glow(Vector2(352, 74), 74, Color(piece.light, 0.5))
	thing(icon("cosmetics/" + piece.id), Vector2(352, 74), 132)
	say(_now["head"], Vector2(22, 32), 13, piece.light.lerp(Color.WHITE, 0.3))
	say_in(_now["title"], Vector2(22, 70), 32, 262, UiStyle.TITLE, true)
	say(_now["sub"], Vector2(22, 100), 18, PROSE, true)
	say_in(piece.theme if piece.theme != "" else "For any look you own", Vector2(22, 126), 15, 262, UiStyle.TEXT_DIM)
