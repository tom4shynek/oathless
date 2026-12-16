class_name ExperienceBar
extends Control
## The thin gold line over the action bar: experience to the next level in ten
## parts, and what was just gained.

var _progression: Progression
var _shown: float = 0.0
var _floats: int = 0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(0, 12)


func setup(progression: Progression) -> void:
	_progression = progression
	progression.gained.connect(_on_gained)
	progression.level_up.connect(func(_l: int) -> void: _shown = 0.0)
	_shown = _share()


func _share() -> float:
	return float(_progression.experience) / float(_progression.needed())


func _process(delta: float) -> void:
	if _progression == null:
		return
	var to: float = lerpf(_shown, _share(), 1.0 - exp(-6.0 * delta))
	if absf(to - _shown) > 0.0002:
		_shown = to
		queue_redraw()


func _draw() -> void:
	var r: Rect2 = Rect2(Vector2.ZERO, size)
	draw_style_box(UiStyle.box(Color(0.05, 0.04, 0.03, 0.6), UiStyle.EDGE, 1, 5), r)
	var inner: Rect2 = r.grow(-3.0)
	var w: float = inner.size.x * _shown
	if w > 1.0:
		var bright: Color = Color(1.0, 0.82, 0.4)
		var deep: Color = Color(0.66, 0.42, 0.12)
		draw_polygon(PackedVector2Array([inner.position, inner.position + Vector2(w, 0), inner.position + Vector2(w, inner.size.y), inner.position + Vector2(0, inner.size.y)]),
			PackedColorArray([bright, bright, deep, deep]))
	for k: int in range(1, 10):
		var x: float = inner.position.x + inner.size.x * k / 10.0
		draw_line(Vector2(x, 3), Vector2(x, size.y - 3), Color(0, 0, 0, 0.55), 1.5)


func _on_gained(amount: int, _reason: String) -> void:
	var l: Label = UiStyle.text("+%d XP" % amount, 18, Color(1.0, 0.86, 0.5), true)
	add_child(l)
	l.position = Vector2(size.x + 12.0, -8.0 - 22.0 * (_floats % 3))
	_floats += 1
	var tw: Tween = l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 26.0, 1.3).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.5).set_delay(0.8)
	tw.tween_callback(l.queue_free)
