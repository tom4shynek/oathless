class_name SettingsPage
extends BookPage
## The page of the Settings: its four parts on the left, the rows of the open one on the right (GameSettings.PARTS) or the
## keys (GameSettings.KEYS). Mouse: click, drag a slider. Keys: up / down choose a row, left / right change it.

signal back_wanted
## A volume is being set: let it be heard.
signal heard(id: StringName)

const W: float = 1180.0
const H: float = 836.0
const PAD: float = 36.0
const LEFT: float = 250.0
const RX: float = 344.0
const RW: float = W - RX - PAD
const TOP: float = 128.0
const ROW: float = 66.0
const KEY_ROW: float = 72.0
## The part of a row that is its switch, slider or choices.
const HOLD: float = 336.0
const TABS: PackedStringArray = ["Sound", "Picture", "Game", "Controls"]

var tab: int = 0
var at: int = 0
## The action that waits for its new key ("" = none).
var listening: StringName = &""

var _drag: StringName = &""
var _refused: float = 0.0


func _init() -> void:
	super()
	custom_minimum_size = Vector2(W, H)
	GameSettings.news().changed.connect(_on_changed)


func _on_changed(_id: StringName) -> void:
	queue_redraw()


func part() -> String:
	return TABS[tab]


func rows() -> Array:
	return GameSettings.KEYS if part() == "Controls" else GameSettings.PARTS[part()]


func open_tab(i: int) -> void:
	tab = posmod(i, TABS.size())
	at = 0
	_drag = &""
	listening = &""
	queue_redraw()


# ---------------------------------------------------------------- choosing

func step(by: int) -> void:
	at = posmod(at + by, rows().size())
	queue_redraw()


## Left / right on the chosen row; across the two columns of the keys.
func turn(by: int) -> void:
	if part() == "Controls":
		var half: int = ceili(rows().size() * 0.5)
		at = clampi(at + by * half, 0, rows().size() - 1) if (at < half) == (by > 0) else at
		queue_redraw()
		return
	var r: Dictionary = rows()[at]
	var now: Variant = GameSettings.value(r["id"])
	match r["kind"]:
		"slide":
			GameSettings.put(r["id"], now + r["step"] * by)
			heard.emit(r["id"])
		"pick":
			GameSettings.put(r["id"], maxi(now, 0) + by)
		"switch":
			GameSettings.put(r["id"], by > 0)


## Enter on the chosen row.
func use() -> void:
	if part() == "Controls":
		listen(GameSettings.KEYS[at][0])
	elif rows()[at]["kind"] == "switch":
		GameSettings.put(rows()[at]["id"], not GameSettings.on(rows()[at]["id"]))
	elif rows()[at]["kind"] == "pick":
		GameSettings.put(rows()[at]["id"], posmod(int(GameSettings.value(rows()[at]["id"])) + 1, (rows()[at]["words"] as Array).size()))


func listen(action: StringName) -> void:
	listening = action
	queue_redraw()


## A key or mouse button while an action waits for one: Esc leaves it as it was, Delete takes its key away.
func hear(event: InputEvent) -> bool:
	if listening == &"" or not event.is_pressed() or event.is_echo():
		return false
	var code: int = GameSettings.code_of(event)
	if code == 0:
		return false
	if code == KEY_ESCAPE:
		listening = &""
	elif code == KEY_DELETE or code == KEY_BACKSPACE:
		GameSettings.set_key(listening, 0)
		listening = &""
	elif GameSettings.set_key(listening, code):
		listening = &""
	else:
		_refused = 1.6
	queue_redraw()
	return true


func _process(delta: float) -> void:
	if _refused > 0.0:
		_refused -= delta
		if _refused <= 0.0:
			queue_redraw()


# ---------------------------------------------------------------- the mouse

func _gui_input(event: InputEvent) -> void:
	var click: InputEventMouseButton = event as InputEventMouseButton
	if click != null and click.button_index == MOUSE_BUTTON_LEFT:
		if click.pressed:
			var id: StringName = _slider_at(click.position)
			if id != &"":
				_drag = id
				_slide(click.position.x, false)
				accept_event()
				return
		elif _drag != &"":
			_slide(click.position.x, true)
			_drag = &""
			accept_event()
			return
	var move: InputEventMouseMotion = event as InputEventMouseMotion
	if move != null:
		if _drag != &"":
			_slide(move.position.x, false)
			return
		for i: int in rows().size():
			if _row_rect(i).has_point(move.position) and at != i:
				at = i
				queue_redraw()
	super(event)


func _slider_at(p: Vector2) -> StringName:
	if part() != "Controls":
		for i: int in rows().size():
			if rows()[i]["kind"] == "slide" and _track(i).grow_individual(14, 16, 14, 16).has_point(p):
				return rows()[i]["id"]
	return &""


func _slide(x: float, done: bool) -> void:
	for i: int in rows().size():
		if rows()[i]["id"] == _drag:
			var r: Dictionary = rows()[i]
			var track: Rect2 = _track(i)
			var before: float = GameSettings.value(_drag)
			# The size of the windows would move the slider away under the mouse: only when it is let go.
			if _drag != &"ui_size" or done:
				GameSettings.put(_drag, lerpf(r["from"], r["to"], clampf((x - track.position.x) / track.size.x, 0.0, 1.0)), done)
			if not is_equal_approx(before, GameSettings.value(_drag)):
				heard.emit(_drag)
			return


func _row_rect(i: int) -> Rect2:
	if part() == "Controls":
		var half: int = ceili(rows().size() * 0.5)
		var wide: float = (RW - 20.0) * 0.5
		return Rect2(RX + (i / half) * (wide + 20.0), TOP + (i % half) * KEY_ROW, wide, KEY_ROW - 8.0)
	return Rect2(RX, TOP + i * ROW, RW, ROW - 6.0)


func _track(i: int) -> Rect2:
	var r: Rect2 = _row_rect(i)
	return Rect2(r.end.x - HOLD, r.get_center().y - 4.0, HOLD - 94.0, 8.0)


# ---------------------------------------------------------------- painting

func _paint() -> void:
	shade(Rect2(1, 1, PAD + LEFT + 18, H - 2), Color(0, 0, 0, 0.26), Color(0, 0, 0, 0.12))
	glow(Vector2(PAD + LEFT * 0.5, 80), 210, Color(1.0, 0.72, 0.32, 0.13))
	say("Settings", Vector2(PAD + LEFT * 0.5, 84), 42, UiStyle.TITLE, true, 1)
	line(Vector2(PAD, 116), LEFT)
	for i: int in TABS.size():
		_button(Rect2(PAD, 150 + i * 68, LEFT, 54), TABS[i], i == tab, open_tab.bind(i))
	_button(Rect2(PAD, H - 92, LEFT, 54), "Back", false, func() -> void: back_wanted.emit())
	say(part(), Vector2(RX, 80), 34, UiStyle.TITLE, true)
	var all: Rect2 = Rect2(RX + RW - 190, 48, 190, 40)
	plate(all, Color(0.3, 0.24, 0.17, 0.5) if over(all) else Color(0.2, 0.16, 0.12, 0.5))
	say("Back to defaults", all.get_center() + Vector2(0, 6), 17, UiStyle.TITLE if over(all) else UiStyle.TEXT_DIM, true, 1)
	spot(all, func() -> void: GameSettings.reset(part()))
	draw_line(Vector2(RX, 106), Vector2(RX + RW, 106), UiStyle.RULE, 1.5)
	if part() == "Controls":
		_paint_keys()
	else:
		for i: int in rows().size():
			_paint_row(i, rows()[i])


func _button(r: Rect2, words: String, lit: bool, do: Callable) -> void:
	if lit:
		glow(r.get_center(), 120, Color(1.0, 0.72, 0.3, 0.14))
	plate(r, Color(0.42, 0.31, 0.13, 0.95) if lit else Color(0.27, 0.21, 0.15, 0.95) if over(r) else Color(0.2, 0.155, 0.115, 0.9),
		Color(UiStyle.SELECTED_BORDER, 0.75) if lit else UiStyle.EDGE)
	say(words, r.get_center() + Vector2(0, 8), 23, UiStyle.TITLE if lit or over(r) else UiStyle.TEXT, true, 1)
	spot(r, do)


func _paint_row(i: int, r: Dictionary) -> void:
	var box: Rect2 = _row_rect(i)
	if i == at:
		plate(box, Color(1.0, 0.85, 0.55, 0.055), Color(UiStyle.PANEL_BORDER, 0.16))
	var mid: float = box.get_center().y
	say(r["name"], Vector2(box.position.x + 16, mid - 2), 22, UiStyle.TITLE if i == at else UiStyle.TEXT, true)
	say(r["line"], Vector2(box.position.x + 16, mid + 19), 14, UiStyle.TEXT_DIM)
	var now: Variant = GameSettings.value(r["id"])
	match r["kind"]:
		"slide":
			_paint_slider(i, r, now)
		"switch":
			_paint_choices(Rect2(box.end.x - 156, mid - 18, 140, 36), ["Off", "On"], int(now), func(k: int) -> void: GameSettings.put(r["id"], k == 1))
		"pick":
			_paint_choices(Rect2(box.end.x - HOLD, mid - 18, HOLD - 16, 36), r["words"], now, func(k: int) -> void: GameSettings.put(r["id"], k))


func _paint_slider(i: int, r: Dictionary, now: float) -> void:
	var track: Rect2 = _track(i)
	var part_of: float = inverse_lerp(r["from"], r["to"], now)
	bar(track, part_of)
	var knob: Vector2 = Vector2(track.position.x + track.size.x * part_of, track.get_center().y)
	var held: bool = _drag == r["id"]
	if held or i == at:
		glow(knob, 26, Color(1.0, 0.78, 0.35, 0.4 if held else 0.22))
	UiStyle.draw_diamond(self, knob, 12.0 if held else 10.5, Color(0.86, 0.62, 0.2), Color(1.0, 0.9, 0.6))
	say("%d %%" % roundi(now * 100.0), Vector2(_row_rect(i).end.x - 16, track.get_center().y + 6), 18, UiStyle.CAPTION, false, 2)
	spot(track.grow_individual(14, 16, 14, 16), func() -> void: pass)


## Words side by side, the chosen one in gold; none is chosen when `now` is -1.
func _paint_choices(box: Rect2, words: Array, now: int, put: Callable) -> void:
	plate(box, Color(0, 0, 0, 0.36), Color(1, 1, 1, 0.07), 6)
	var wide: float = box.size.x / words.size()
	for k: int in words.size():
		var r: Rect2 = Rect2(box.position + Vector2(wide * k, 0), Vector2(wide, box.size.y))
		if k == now:
			plate(r.grow(-2), Color(0.45, 0.33, 0.13, 0.95), Color(UiStyle.SELECTED_BORDER, 0.65), 5)
		say_in(words[k], r.get_center() + Vector2(0, 6), 17, wide - 10, UiStyle.TITLE if k == now else UiStyle.TEXT if over(r) else UiStyle.TEXT_DIM, true, 1)
		spot(r, put.bind(k))


func _paint_keys() -> void:
	for i: int in GameSettings.KEYS.size():
		var action: StringName = GameSettings.KEYS[i][0]
		var box: Rect2 = _row_rect(i)
		var waits: bool = listening == action
		plate(box, Color(0.42, 0.31, 0.13, 0.7) if waits else Color(1.0, 0.85, 0.55, 0.055) if i == at else Color(0, 0, 0, 0.14),
			Color(UiStyle.SELECTED_BORDER, 0.8) if waits else Color(UiStyle.PANEL_BORDER, 0.16) if i == at else Color(1, 1, 1, 0.04))
		var mid: Vector2 = box.get_center()
		var code: int = GameSettings.key_of(action)
		say_in(GameSettings.KEYS[i][1], Vector2(box.position.x + 16, mid.y + 7), 20, box.size.x - 172, UiStyle.TITLE if i == at else UiStyle.TEXT, true)
		var right: float = box.end.x - 78
		if waits:
			say("Press a key …", Vector2(right, mid.y + 6), 17, UiStyle.TITLE, true, 1)
		elif code == 0:
			say("no key", Vector2(right, mid.y + 5), 15, UiStyle.TEXT_DIM, false, 1)
		else:
			UiStyle.draw_code(self, Vector2(right, mid.y), code, 15.0)
		spot(box, listen.bind(action))
	var foot: float = TOP + ceili(GameSettings.KEYS.size() * 0.5) * KEY_ROW + 24.0
	if listening != &"":
		say("That key is always the same, choose another" if _refused > 0.0 else "Esc leaves it as it was  ·  Delete takes the key away", Vector2(RX + RW * 0.5, foot), 16, UiStyle.BAD if _refused > 0.0 else UiStyle.CAPTION, false, 1)
	else:
		say("Click a line to give it another key. If something else had that key, the two change places.", Vector2(RX + RW * 0.5, foot), 15, UiStyle.TEXT_DIM, false, 1)
	say("Always the same:  1 – 0  the action bar   ·   wheel  zoom   ·   Esc  the menu", Vector2(RX + RW * 0.5, foot + 26), 15, UiStyle.TEXT_DIM, false, 1)
