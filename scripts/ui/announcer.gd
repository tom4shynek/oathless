class_name Announcer
extends Control
## Great moments in the upper middle of the screen, one after another: a new
## level, a place found for the first time, the second wind.
## They wait while somebody talks (`hush()`), and when several come together the small ones give way: never a pile of them.

signal shown(title: String)

const STAY: float = 2.6
## So many may wait; over that the minor ones are left out.
const MOST: int = 2
## One that a talk cut off sooner than this is said again after it.
const READ: float = 1.4

var _queue: Array[Dictionary] = []  # {title, sub, minor}
var _now: Dictionary = {}
var _since: int = 0
var _tween: Tween
var _hushed: bool = false
## While it says true, places found are not announced (the very beginning of a journey); they count all the same.
var no_places: Callable
var _busy: bool = false
var _title: String = ""
var _sub: String = ""
var _color: Color = UiStyle.TITLE
var _spread: float = 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0


func setup(player: Player3D, rewards: ExperienceRewards) -> void:
	player.progression.level_up.connect(func(level: int) -> void:
		announce("Level %d" % level, "Two skill points await you"))
	player.second_wind.connect(func() -> void: announce("Second Wind", "Not yet"))
	player.held_on.connect(func() -> void: announce("Unbroken", "It takes more than that"))
	if rewards != null:
		rewards.discovered.connect(func(place: String) -> void:
			if no_places.is_valid() and no_places.call():
				return
			announce(place, "Discovered  ·  +%d XP" % ExperienceRewards.DISCOVERY, false, true))


## Is there something to read just now, or about to be?
func is_speaking() -> bool:
	return _busy or not _queue.is_empty()


## Somebody talks: whatever there is to say waits till they are done.
func hush(on: bool) -> void:
	_hushed = on
	if on and _busy:
		_tween.kill()
		modulate.a = 0.0
		_busy = false
		if Time.get_ticks_msec() - _since < READ * 1000.0:
			_queue.push_front(_now)
	elif not on and not _busy:
		_next()


## `at_once` = before all that wait (a cry in a fight, words just read); `minor` = left out when more important ones wait.
func announce(title: String, sub: String = "", at_once: bool = false, minor: bool = false) -> void:
	var what: Dictionary = {"title": title, "sub": sub, "minor": minor}
	if at_once:
		_queue.push_front(what)
	else:
		_queue.append(what)
	if not _busy and not _hushed:
		_next()


func _next() -> void:
	var i: int = 0
	while _queue.size() > MOST and i < _queue.size():
		if _queue[i]["minor"]:
			_queue.remove_at(i)
		else:
			i += 1
	if _queue.is_empty() or _hushed:
		_busy = false
		return
	_busy = true
	_now = _queue.pop_front()
	_title = _now["title"]
	_sub = _now["sub"]
	_since = Time.get_ticks_msec()
	shown.emit(_title)
	var tw: Tween = create_tween()
	_tween = tw
	tw.tween_property(self, "modulate:a", 1.0, 0.35)
	tw.parallel().tween_method(func(v: float) -> void:
		_spread = v
		queue_redraw(), 0.0, 1.0, 0.6).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_interval(STAY + maxf(0.0, _sub.length() - 50) * 0.04)  # long words need longer
	tw.tween_property(self, "modulate:a", 0.0, 0.5)
	tw.tween_callback(_next)


func _draw() -> void:
	var c: Vector2 = Vector2(size.x * 0.5, 0.0)
	var font: Font = MapView.map_font()
	var half: float = maxf(230.0, font.get_string_size(_title, HORIZONTAL_ALIGNMENT_LEFT, -1, 46).x * 0.5 + 70.0)
	half = maxf(half, font.get_string_size(_sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x * 0.5 + 30.0) * _spread
	for k: int in 9:  # a soft dark band so it reads over bright ground
		var h: float = 104.0 - k * 9.0
		draw_polygon(PackedVector2Array([c + Vector2(-half * 1.5, 52 - h * 0.5), c + Vector2(0, 52 - h * 0.5), c + Vector2(0, 52 + h * 0.5), c + Vector2(-half * 1.5, 52 + h * 0.5)]),
			PackedColorArray([Color(0, 0, 0, 0), Color(0.03, 0.02, 0.01, 0.1), Color(0.03, 0.02, 0.01, 0.1), Color(0, 0, 0, 0)]))
		draw_polygon(PackedVector2Array([c + Vector2(half * 1.5, 52 - h * 0.5), c + Vector2(0, 52 - h * 0.5), c + Vector2(0, 52 + h * 0.5), c + Vector2(half * 1.5, 52 + h * 0.5)]),
			PackedColorArray([Color(0, 0, 0, 0), Color(0.03, 0.02, 0.01, 0.1), Color(0.03, 0.02, 0.01, 0.1), Color(0, 0, 0, 0)]))
	for y: float in [2.0, 102.0]:
		for side: float in [-1.0, 1.0]:
			draw_polyline_colors(PackedVector2Array([c + Vector2(side * 16.0, y), c + Vector2(side * half, y)]),
				PackedColorArray([Color(UiStyle.SELECTED_BORDER, 0.9), Color(UiStyle.SELECTED_BORDER, 0.0)]), 2.0, true)
		UiStyle.draw_diamond(self, c + Vector2(0, y), 9.0)
	_line(font, _title, c + Vector2(0, 58), 46, _color)
	_line(font, _sub, c + Vector2(0, 86), 20, UiStyle.CAPTION)


func _line(font: Font, words: String, at: Vector2, font_size: int, color: Color) -> void:
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var from: Vector2 = at - Vector2(w * 0.5, 0)
	draw_string_outline(font, from, words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 8, Color(0, 0, 0, 0.75))
	draw_string(font, from, words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
