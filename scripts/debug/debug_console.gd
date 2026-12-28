class_name DebugConsole
extends GameWindow
## A line at the top of the screen for DebugCommands. Opens and closes on the key left of 1 (";" on a Czech keyboard,
## "`" on an American one) and on whatever key writes ";". Enter runs the line, up and down go through the earlier
## ones, Tab finishes a name, Esc closes. The game stands still under it, as under every window.

const TALL: float = 400.0
const KEPT: int = 50

var commands: DebugCommands
## Whether it may open now (not over the loading screen, the pause menu or the Settings, which wait for keys).
var allowed: Callable = func() -> bool: return true
var line: LineEdit
var said: RichTextLabel
var _past: PackedStringArray = []
var _at: int = 0


func _build() -> Control:
	var sheet: PanelContainer = PanelContainer.new()
	var ground: StyleBoxFlat = UiStyle.box(Color(0.05, 0.04, 0.03, 0.93), UiStyle.EDGE, 0, 0)
	ground.border_width_bottom = 1
	ground.set_content_margin_all(18)
	sheet.add_theme_stylebox_override("panel", ground)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	sheet.add_child(col)
	said = RichTextLabel.new()
	said.size_flags_vertical = Control.SIZE_EXPAND_FILL
	said.scroll_following = true
	said.selection_enabled = true
	said.focus_mode = Control.FOCUS_NONE
	said.add_theme_font_size_override("normal_font_size", 19)
	said.add_theme_color_override("default_color", UiStyle.TEXT)
	col.add_child(said)
	line = LineEdit.new()
	line.placeholder_text = "give=wood*200      (help = all commands, Tab finishes a name)"
	line.keep_editing_on_text_submit = true
	line.context_menu_enabled = false
	line.add_theme_font_size_override("font_size", 22)
	line.add_theme_color_override("font_color", UiStyle.TITLE)
	for state: String in ["normal", "focus"]:
		var box: StyleBoxFlat = UiStyle.box(Color(0.02, 0.015, 0.01, 0.9), Color(UiStyle.SELECTED_BORDER, 0.4), 1, 6)
		box.set_content_margin_all(9)
		line.add_theme_stylebox_override(state, box)
	line.text_submitted.connect(submit)
	col.add_child(line)
	return sheet


func _ready() -> void:
	super()
	_dim.color.a = 0.25
	commands.ran.connect(_on_ran)


func _opened() -> void:
	line.clear()
	_at = _past.size()
	if said.get_parsed_text() == "":
		_say("Written as on the command line: give=wood*200,iron_sword+9   time=night   tp=home", UiStyle.TEXT_DIM)


func set_open(open: bool) -> void:
	super(open)
	if open:
		line.grab_focus()
		line.edit()
	else:
		line.release_focus()


func _centre() -> void:
	_sheet.position = Vector2.ZERO
	_sheet.size = Vector2(_dim.get_viewport_rect().size.x, TALL)
	_sheet.pivot_offset = Vector2(_sheet.size.x * 0.5, 0.0)


## The key left of 1 wherever it is, or the one that writes ";" here.
static func is_its_key(event: InputEvent) -> bool:
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.ctrl_pressed or key.alt_pressed or key.meta_pressed:
		return false
	return key.physical_keycode == KEY_QUOTELEFT or key.unicode == 0x3B


## Before the line and the game see it: the key itself must not be written.
func _input(event: InputEvent) -> void:
	if is_its_key(event):
		var other: Control = get_viewport().gui_get_focus_owner()
		if not is_open and (not allowed.call() or other is LineEdit or other is TextEdit):  # he is writing something else
			return
		if not event.is_echo():
			toggle()
		get_viewport().set_input_as_handled()
		return
	var key: InputEventKey = event as InputEventKey
	if not is_open or key == null or not key.pressed:
		return
	match key.keycode:
		KEY_ESCAPE:
			set_open(false)
		KEY_UP:
			_recall(-1)
		KEY_DOWN:
			_recall(1)
		KEY_TAB:
			_finish()
		_:
			return
	get_viewport().set_input_as_handled()


## (it has no action of its own, `_input` does it all)
func _unhandled_input(_event: InputEvent) -> void:
	if is_open and _event is InputEventKey:
		get_viewport().set_input_as_handled()


func submit(words: String) -> void:
	words = words.strip_edges()
	line.clear()
	if words == "":
		return
	if _past.is_empty() or _past[-1] != words:
		_past.append(words)
		if _past.size() > KEPT:
			_past.remove_at(0)
	_at = _past.size()
	commands.run(words)


func _on_ran(words: String, answer: String) -> void:
	_say("> " + words, UiStyle.TITLE)
	_say(answer, UiStyle.TEXT)


func _say(words: String, color: Color) -> void:
	said.push_color(color)
	said.add_text(words + "\n")
	said.pop()


func _recall(step: int) -> void:
	_at = clampi(_at + step, 0, _past.size())
	_write(_past[_at] if _at < _past.size() else "")


func _write(words: String) -> void:
	line.text = words
	line.caret_column = words.length()


## Finishes the name before the end of the line as far as it is clear; says what there is when it is not.
func _finish() -> void:
	var words: String = line.text
	var cut: int = maxi(maxi(words.rfind("="), words.rfind(",")), words.rfind(" ")) + 1
	var begun: String = words.substr(cut).to_lower()
	var command: String = words.strip_edges().trim_prefix("--").get_slice("=", 0).get_slice(" ", 0).to_lower()
	var first: bool = cut == 0
	if first:
		begun = begun.trim_prefix("--")
		cut = words.length() - begun.length()
	var fits: Array = Array(PackedStringArray(DebugCommands.COMMANDS.keys()) if first else DebugCommands.options(command)).filter(func(o: String) -> bool: return o.begins_with(begun))
	if fits.is_empty():
		return
	var same: String = fits[0]
	for f: String in fits:
		while not f.begins_with(same):
			same = same.left(-1)
	if fits.size() > 1 and same == begun:
		_say(", ".join(PackedStringArray(fits.slice(0, 40))) + (" ..." if fits.size() > 40 else ""), UiStyle.TEXT_DIM)
	var more: bool = first and fits.size() == 1 and (DebugCommands.COMMANDS[same][0] as String).contains("=")
	_write(words.left(cut) + same + ("=" if more else ""))
