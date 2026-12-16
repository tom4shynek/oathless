class_name SaveRow
extends Control
## One journey in the Load Game table: the picture of the place, its name, the
## level, the time played and when it was saved. The cross asks before it deletes.

signal picked
signal pointed
signal erase_wanted

const BODY: Vector2 = Vector2(860, 124)
const TEAL: Color = TitleButton.TEAL
const INK: Color = Color(0.9, 0.95, 0.93)
const DIM: Color = Color(0.66, 0.72, 0.7)
const CROSS: Rect2 = Rect2(806, 10, 44, 44)
const YES: Rect2 = Rect2(560, 40, 130, 44)
const NO: Rect2 = Rect2(704, 40, 130, 44)

var slot: String = ""
var lit: bool = false
## "Delete this journey?" is on.
var asking: bool = false
var broken: bool = false
var _head: Dictionary = {}
var _picture: Texture2D
var _light: float = 0.0
var _over: Rect2 = Rect2()


static func make(head: Dictionary) -> SaveRow:
	var row: SaveRow = SaveRow.new()
	row._head = head
	row.slot = head["slot"]
	row._picture = SaveGames.picture(row.slot)
	row.custom_minimum_size = BODY
	row.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	row.mouse_filter = Control.MOUSE_FILTER_PASS  # the wheel goes on to the list
	row.mouse_exited.connect(func() -> void: row._over = Rect2())
	return row


func _process(delta: float) -> void:
	_light = move_toward(_light, 1.0 if lit else 0.0, delta * 6.0)
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_over = Rect2()
		for part: Rect2 in [YES, NO] if asking else [CROSS]:
			if part.has_point((event as InputEventMouseMotion).position):
				_over = part
		if not (event as InputEventMouseMotion).relative.is_zero_approx():
			pointed.emit()
	var click: InputEventMouseButton = event as InputEventMouseButton
	if click == null or click.button_index != MOUSE_BUTTON_LEFT or click.pressed or not Rect2(Vector2.ZERO, size).has_point(click.position):
		return
	accept_event()
	if asking:
		if YES.has_point(click.position):
			erase_wanted.emit()
		elif NO.has_point(click.position):
			asking = false
	elif CROSS.has_point(click.position):
		asking = true
	else:
		picked.emit()


## "Today 14:32", "Yesterday 9:05", "12 December 2026, 14:32" in the player's own time zone.
static func when(unix: float, now: float) -> String:
	var shift: int = int(Time.get_time_zone_from_system()["bias"]) * 60
	var d: Dictionary = Time.get_datetime_dict_from_unix_time(int(unix) + shift)
	var clock: String = "%d:%02d" % [d["hour"], d["minute"]]
	var days: int = floori((now + shift) / 86400.0) - floori((unix + shift) / 86400.0)
	if days == 0:
		return "Today " + clock
	if days == 1:
		return "Yesterday " + clock
	const MONTHS: PackedStringArray = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
	return "%d %s %d, %s" % [d["day"], MONTHS[int(d["month"]) - 1], d["year"], clock]


static func time_played(seconds: float) -> String:
	var minutes: int = floori(seconds / 60.0)
	if minutes < 1:
		return "Just begun"
	return "%d min played" % minutes if minutes < 60 else "%d h %02d min played" % [minutes / 60, minutes % 60]


func _draw() -> void:
	var all: Rect2 = Rect2(Vector2.ZERO, size)
	draw_style_box(UiStyle.box(Color(0.03, 0.045, 0.045, 0.62).lerp(Color(0.03, 0.15, 0.13, 0.78), _light), Color(0.8, 0.9, 0.87, 0.1).lerp(Color(0.2, 0.8, 0.68, 0.75), _light), 1, 6), all)
	var frame: Rect2 = Rect2(10, 10, 185, 104)
	if _picture != null:
		draw_texture_rect(_picture, frame, false, Color(0.82, 0.82, 0.82).lerp(Color.WHITE, _light))
	else:
		draw_rect(frame, Color(0.05, 0.06, 0.06, 0.9))
		var high: float = 70.0
		var emblem: Texture2D = TitleMenu.EMBLEM
		var wide: float = high * emblem.get_width() / emblem.get_height()
		draw_texture_rect(emblem, Rect2(frame.get_center() - Vector2(wide, high) * 0.5, Vector2(wide, high)), false, Color(1, 1, 1, 0.45))
	draw_rect(frame, Color(0, 0, 0, 0.6), false, 1.0)
	var font: Font = MapView.map_font()
	_write(font, Vector2(220, 52), str(_head.get("place", "Wildwood")), 30, DIM.lerp(INK, 0.6 + 0.4 * _light))
	if broken:
		_write(font, Vector2(220, 86), "This journey can't be read", 20, UiStyle.BAD)
		return
	_write(font, Vector2(220, 86), "Level %d   ·   %s" % [int(_head.get("level", 1)), time_played(float(_head.get("played", 0.0)))], 20, DIM)
	if asking:
		var words: String = "Delete this journey?"
		_write(font, Vector2(834 - font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x, 28), words, 20, UiStyle.BAD)
		_choice(font, YES, "Delete", UiStyle.BAD)
		_choice(font, NO, "Keep", INK)
		return
	var date: String = when(float(_head.get("saved_at", 0.0)), Time.get_unix_time_from_system())
	_write(font, Vector2(834 - font.get_string_size(date, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x, 86), date, 20, DIM)
	var c: Vector2 = CROSS.get_center()
	var ink: Color = Color(UiStyle.BAD, 0.95) if _over == CROSS else Color(DIM, 0.35 + 0.35 * _light)
	for d: Vector2 in [Vector2(7, 7), Vector2(7, -7)]:
		draw_line(c - d, c + d, ink, 2.0, true)


func _choice(font: Font, at: Rect2, words: String, ink: Color) -> void:
	var over: bool = _over == at
	draw_style_box(UiStyle.box(Color(0.1, 0.12, 0.12, 0.9) if over else Color(0.04, 0.05, 0.05, 0.8), Color(ink, 0.8 if over else 0.35), 1, 5), at)
	var wide: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x
	_write(font, at.position + Vector2((at.size.x - wide) * 0.5, 29), words, 20, ink)


func _write(font: Font, at: Vector2, words: String, px: int, ink: Color) -> void:
	draw_string(font, at + Vector2(0, 2), words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(0, 0, 0, 0.7))
	draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ink)
