class_name LoadTable
extends Control
## The saved journeys on the title screen, the last played on top. Mouse,
## arrows or W/S, Enter, Delete (asks first), Esc to go back.

signal picked(slot: String)
signal closed
## A journey was deleted.
signal changed

const LEFT: float = 110.0
const GAP: int = 12

var rows: Array[SaveRow] = []
var selected: int = 0
var is_open: bool = false
var _scroll: ScrollContainer
var _list: VBoxContainer
var _back: TitleButton


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	var box: VBoxContainer = VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_constant_override("separation", 22)
	add_child(box)
	box.anchor_bottom = 1.0
	box.offset_left = LEFT
	box.offset_right = LEFT + SaveRow.BODY.x + 16.0
	box.offset_top = 96.0
	box.offset_bottom = -84.0
	box.add_child(UiStyle.text("Load Game", 46, Color(0.9, 0.95, 0.93), true))
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(_scroll)
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", GAP)
	_scroll.add_child(_list)
	var foot: Control = Control.new()
	foot.custom_minimum_size = TitleButton.BODY
	foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(foot)
	_back = TitleButton.make("Back", true)
	_back.pressed.connect(close)
	_back.mouse_entered.connect(func() -> void: _back.lit = true)
	_back.mouse_exited.connect(func() -> void: _back.lit = false)
	foot.add_child(_back)


func open() -> void:
	fill()
	is_open = true
	visible = true
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, 0.25)


func close() -> void:
	if not is_open:
		return
	is_open = false
	closed.emit()
	var tw: Tween = create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.2)
	tw.tween_callback(func() -> void: visible = is_open)


func fill() -> void:
	for row: SaveRow in rows:
		row.queue_free()
	rows.clear()
	for head: Dictionary in SaveGames.list():
		var row: SaveRow = SaveRow.make(head)
		_list.add_child(row)
		rows.append(row)
		row.pointed.connect(func() -> void: _select(rows.find(row), false))
		row.picked.connect(func() -> void: _pick(row))
		row.erase_wanted.connect(func() -> void: _erase(row))
	_select(clampi(selected, 0, maxi(rows.size() - 1, 0)))


## The chosen journey can't be read.
func mark_broken(slot: String) -> void:
	for row: SaveRow in rows:
		row.broken = row.broken or row.slot == slot


func _unhandled_input(event: InputEvent) -> void:
	if not is_open:
		return
	var key: InputEventKey = event as InputEventKey
	var code: Key = key.physical_keycode if key != null and key.pressed and not key.echo else KEY_NONE
	var row: SaveRow = rows[selected] if selected < rows.size() else null
	if event.is_action_pressed(&"ui_cancel"):
		if row != null and row.asking:
			row.asking = false
		else:
			close()
	elif row == null:
		return
	elif event.is_action_pressed(&"ui_down", true) or code == KEY_S:
		_select(mini(selected + 1, rows.size() - 1))
	elif event.is_action_pressed(&"ui_up", true) or code == KEY_W:
		_select(maxi(selected - 1, 0))
	elif code == KEY_DELETE or code == KEY_BACKSPACE:
		row.asking = true
	elif event.is_action_pressed(&"ui_accept"):
		if row.asking:
			_erase(row)
		else:
			_pick(row)
	else:
		return
	get_viewport().set_input_as_handled()


func _select(i: int, follow: bool = true) -> void:
	selected = i
	for k: int in rows.size():
		rows[k].lit = k == i
		if k != i:
			rows[k].asking = false
	if follow and i < rows.size():
		_scroll.ensure_control_visible.call_deferred(rows[i])


func _pick(row: SaveRow) -> void:
	if is_open and not row.broken:
		picked.emit(row.slot)


func _erase(row: SaveRow) -> void:
	SaveGames.erase(row.slot)
	fill()
	changed.emit()
	if rows.is_empty():
		close()
