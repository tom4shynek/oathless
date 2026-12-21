class_name ItemMenu
extends WoodPanel
## The small menu a right click on a thing in the backpack opens by the pointer: what can be done with it
## (wear, eat, split, discard). "Discard" asks once more before the thing is gone. A click anywhere else closes it.

signal chosen(what: String)

var _list: VBoxContainer


func _init() -> void:
	padding = 10
	top_level = true
	z_index = 20
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 4)
	add_child(_list)


## Opens at `at` (screen) with `entries`: [[what, label], ...].
func open(entries: Array, at: Vector2) -> void:
	_clear()
	for e: Array in entries:
		_list.add_child(_entry(e[1], e[0]))
	_show_at(at)


## Turns the menu into a question: `words`, then Yes (chooses `what`) and No.
func ask(words: String, what: String) -> void:
	var at: Vector2 = global_position
	_clear()
	var l: Label = UiStyle.text(words, 16)
	l.custom_minimum_size.x = 200
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_list.add_child(l)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	var yes: Button = _entry("Yes", what)
	var no: Button = _entry("No", "")
	yes.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	no.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(yes)
	row.add_child(no)
	_list.add_child(row)
	_show_at(at)


func close() -> void:
	visible = false
	_clear()


func _entry(label: String, what: String) -> Button:
	var b: Button = Button.new()
	b.text = "  %s  " % label
	UiStyle.button(b, 16)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size = Vector2(150, 32)
	b.pressed.connect(func() -> void: chosen.emit(what))
	return b


func _clear() -> void:
	for c: Node in _list.get_children():
		_list.remove_child(c)
		c.queue_free()


func _show_at(at: Vector2) -> void:
	visible = true
	reset_size()
	var room: Vector2 = get_viewport_rect().size
	var want: Vector2 = get_combined_minimum_size()
	global_position = Vector2(clampf(at.x + 6.0, 4.0, room.x - want.x - 4.0), clampf(at.y + 6.0, 4.0, room.y - want.y - 4.0))


func _input(event: InputEvent) -> void:
	if not visible:
		return
	var mouse: InputEventMouseButton = event as InputEventMouseButton
	if mouse != null and mouse.pressed and not get_global_rect().has_point(mouse.position):
		close()
	elif event.is_action_pressed(&"ui_cancel"):
		close()
		get_viewport().set_input_as_handled()
