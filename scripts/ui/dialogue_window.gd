class_name DialogueWindow
extends CanvasLayer
## Talking to someone: the screen narrows to a band (dark bars top and bottom), the camera stays where it is,
## and at the foot a panel with their name and what they say, line by line (the text runs out like
## speech; click or Space shows it whole, then goes on). The player answers with 1-4 or a click.
## Pages: a greeting with the quests they have (! new, ? to hand in, … taken), an offer with the
## quest's card beside it (steps, rewards), questions the player may ask, waiting, done (the rewards
## fly in), and a choice. Pauses the game while open.

signal answered(choice: String)
signal closed()

const BAR: float = 92.0
const WIDTH: float = 1180.0
const CARD: float = 340.0
const SPEED: float = 55.0  # letters a second

var npc: NpcDefinition
var is_open: bool = false
## What the player can say now: [[text, choice id, kind]] – kind: accept, ask, decline, quest, bye, choose
var options: Array = []

var _bars: Control
var _panel: WoodPanel
var _name: Label
var _title: Label
var _say: Label
var _opts: VBoxContainer
var _card: WoodPanel
var _card_col: VBoxContainer
var _lines: PackedStringArray = []
var _line: int = 0
var _shown: float = 0.0
var _hover: int = -1


func _ready() -> void:
	layer = 18
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group(GameWindow.GROUP)
	_bars = Control.new()
	_bars.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bars.draw.connect(_draw_bars)
	add_child(_bars)
	_panel = WoodPanel.make(26, Color(0.075, 0.06, 0.045, 0.96))
	add_child(_panel)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	_panel.add_child(row)
	var col: VBoxContainer = VBoxContainer.new()
	col.custom_minimum_size.x = WIDTH - CARD - 80
	col.add_theme_constant_override("separation", 6)
	row.add_child(col)
	var head: HBoxContainer = HBoxContainer.new()
	head.add_theme_constant_override("separation", 14)
	col.add_child(head)
	_name = UiStyle.text("", 30, UiStyle.TITLE, true)
	head.add_child(_name)
	_title = UiStyle.text("", 17, UiStyle.TEXT_DIM)
	_title.size_flags_vertical = Control.SIZE_SHRINK_END
	head.add_child(_title)
	col.add_child(UiStyle.rule())
	_say = UiStyle.text("", 22, UiStyle.TEXT, true)
	_say.add_theme_color_override("font_color", Color(0.95, 0.91, 0.82))
	_say.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_say.custom_minimum_size = Vector2(WIDTH - CARD - 80, 96)
	_say.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	col.add_child(_say)
	_opts = VBoxContainer.new()
	_opts.add_theme_constant_override("separation", 2)
	col.add_child(_opts)
	_card = WoodPanel.make(18, Color(0.06, 0.048, 0.035, 0.97))
	_card.edge_color = Color(UiStyle.SELECTED_BORDER, 0.35)
	_card.custom_minimum_size.x = CARD
	row.add_child(_card)
	_card_col = VBoxContainer.new()
	_card_col.add_theme_constant_override("separation", 5)
	_card_col.custom_minimum_size.x = CARD - 36
	_card.add_child(_card_col)
	visible = false


func _process(delta: float) -> void:
	if not is_open:
		return
	var vp: Vector2 = get_viewport().get_visible_rect().size
	_panel.reset_size()
	_panel.position = Vector2((vp.x - _panel.size.x) * 0.5, vp.y - _panel.size.y - 34.0)
	if _say.visible_characters >= 0 and _say.visible_characters < _say.get_total_character_count():
		_shown += delta * SPEED
		_say.visible_characters = int(_shown)
		_opts.modulate.a = 0.35
	else:
		_say.visible_characters = -1
		_opts.modulate.a = 1.0
	_bars.queue_redraw()


# ---------------------------------------------------------------- pages

## Greeting: who they are, and what they have for the player. quests: [[QuestDefinition, state]] – state "", active, ready.
func greet(who: NpcDefinition, quests: Array) -> void:
	_open(who)
	_speak(PackedStringArray([who.greeting]))
	options = []
	for pair: Array in quests:
		var q: QuestDefinition = pair[0]
		var kind: String = {"": "quest", "active": "waiting", "ready": "hand_in"}.get(pair[1], "quest")
		options.append([q.display_name, q.id, kind])
	options.append(["Farewell.", "bye", "bye"])
	_fill_options()
	_show_card(null)


## A quest offered: its lines one after another, then the answers; the card beside shows it.
func offer(who: NpcDefinition, q: QuestDefinition) -> void:
	_open(who)
	_speak(q.offer)
	options = [[q.accept, "accept", "accept"]]
	for i: int in range(0, q.questions.size(), 2):
		options.append([q.questions[i], "ask:%d" % (i / 2), "ask"])
	options.append([q.decline, "decline", "decline"])
	_fill_options()
	_show_card(q)


func answer(q: QuestDefinition, index: int) -> void:
	_speak(PackedStringArray([q.questions[index * 2 + 1]]))
	options = options.filter(func(o: Array) -> bool: return o[1] != "ask:%d" % index)
	_fill_options()


func waiting(who: NpcDefinition, q: QuestDefinition) -> void:
	_open(who)
	_speak(PackedStringArray([q.waiting]))
	options = [["I'm working on it.", "bye", "bye"]]
	_fill_options()
	_show_card(q, true)


## Handing it in: their thanks, and the rewards on the card.
func done(who: NpcDefinition, q: QuestDefinition) -> void:
	_open(who)
	_speak(q.done)
	if q.choice.is_empty():
		options = [["Glad to help.", "bye", "complete"]]
	else:
		_speak(PackedStringArray([q.choice["prompt"]]))
		options = []
		for opt: Array in q.choice["options"]:
			options.append([opt[0], opt[1], "choose"])
	_fill_options()
	_show_card(q, true, true)


## Shows the line being said whole at once (and, with `last`, jumps to the last line first).
func finish_line(last: bool = false) -> void:
	if last:
		while _line < _lines.size() - 1:
			_next_line()
	_say.visible_characters = -1
	_shown = 9999.0


## Lights the answer under the mouse (for pictures and the keyboard).
func hover(index: int) -> void:
	_hover = index
	for n: Node in _opts.get_children():
		(n as Control).queue_redraw()


## As a GameWindow: another window opening closes the talk; Esc reaches the pause menu only after it.
func set_open(open: bool) -> void:
	if not open and is_open:
		close()


func close() -> void:
	is_open = false
	visible = false
	get_tree().paused = false
	closed.emit()


func pick(index: int) -> void:
	if index < 0 or index >= options.size():
		return
	if _say.visible_characters >= 0:  # first click shows the line whole
		_say.visible_characters = -1
		return
	if _line < _lines.size() - 1:
		_next_line()
		return
	answered.emit(options[index][1])


func _open(who: NpcDefinition) -> void:
	npc = who
	is_open = true
	visible = true
	get_tree().paused = true
	_name.text = who.display_name
	_title.text = who.title


func _speak(lines: PackedStringArray) -> void:
	_lines = lines
	_line = -1
	_next_line()


func _next_line() -> void:
	_line += 1
	var t: String = _lines[_line] if _line < _lines.size() else ""
	var who: String = ""
	if t.begins_with("("):  # "(Maud) ..." – someone else speaks
		who = t.get_slice(")", 0).trim_prefix("(")
		t = t.substr(t.find(")") + 1).strip_edges()
	_name.text = who if who != "" and not who.contains(" ") or who.length() < 18 and who != "" else (npc.display_name if npc != null else "")
	_say.text = ("“%s”" % t) if not t.begins_with("(") else t
	_shown = 0.0
	_say.visible_characters = 0
	_fill_options()


func _fill_options() -> void:
	for n: Node in _opts.get_children():
		_opts.remove_child(n)
		n.queue_free()
	if _line < _lines.size() - 1:  # more to say first
		_opts.add_child(_option(0, "Continue", "more"))
		return
	for i: int in options.size():
		_opts.add_child(_option(i, options[i][0], options[i][2]))


func _option(i: int, text: String, kind: String) -> Control:
	var row: Control = Control.new()
	row.custom_minimum_size = Vector2(WIDTH - CARD - 80, 34)
	row.mouse_filter = Control.MOUSE_FILTER_STOP
	row.mouse_entered.connect(func() -> void:
		_hover = i
		for n: Node in _opts.get_children():
			(n as Control).queue_redraw())
	row.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and (e as InputEventMouseButton).pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			pick(i))
	row.draw.connect(func() -> void:
		var font: Font = ThemeDB.fallback_font
		var hot: bool = _hover == i
		if hot:
			row.draw_rect(Rect2(Vector2(0, 2), row.size - Vector2(0, 4)), Color(1, 0.85, 0.5, 0.07))
		UiStyle.draw_key(row, Vector2(16, 17), str(i + 1), 11.0)
		var mark: String = {"quest": "!", "hand_in": "?", "waiting": "…", "accept": "", "ask": "", "decline": "", "bye": "", "more": "", "choose": "◆", "complete": ""}.get(kind, "")
		var colr: Color = {"quest": UiStyle.TITLE, "hand_in": UiStyle.TITLE, "accept": UiStyle.TITLE, "ask": Color(0.78, 0.82, 0.9), "decline": UiStyle.TEXT_DIM,
			"bye": UiStyle.TEXT_DIM, "waiting": UiStyle.TEXT_DIM, "choose": UiStyle.TITLE, "complete": UiStyle.GOOD, "more": UiStyle.TEXT_DIM}.get(kind, UiStyle.TEXT)
		var x: float = 40.0
		if mark != "":
			row.draw_string(MapView.map_font(), Vector2(x, 25), mark, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, UiStyle.SELECTED_BORDER if kind != "waiting" else UiStyle.TEXT_DIM)
			x += 22.0
		if kind == "ask":
			row.draw_string(font, Vector2(x, 24), "Ask:", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.6, 0.66, 0.78))
			x += 38.0
		row.draw_string(font, Vector2(x, 24), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, colr.lightened(0.15) if hot else colr))
	return row


## The quest's card on the right: name, level, what to do, what it gives. null = no card.
func _show_card(q: QuestDefinition, progress: bool = false, rewards_only: bool = false) -> void:
	_card.visible = q != null
	for n: Node in _card_col.get_children():
		_card_col.remove_child(n)
		n.queue_free()
	if q == null:
		return
	var head: Label = UiStyle.text(q.display_name, 24, UiStyle.TITLE, true)
	head.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	head.custom_minimum_size.x = CARD - 36
	_card_col.add_child(head)
	_card_col.add_child(UiStyle.text("%s  ·  Level %d  ·  %s" % ["Main story" if q.main else "Side quest", q.level, q.area], 15, MapView.STORY_BLUE if q.main else UiStyle.TEXT_DIM))
	_card_col.add_child(UiStyle.rule())
	if not rewards_only:
		for o: Dictionary in q.objectives:
			var l: Label = UiStyle.text("◇  " + QuestDefinition.line(o) + (("   0 / %d" % int(o["count"])) if int(o.get("count", 1)) > 1 else ""), 16, UiStyle.TEXT)
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			l.custom_minimum_size.x = CARD - 36
			_card_col.add_child(l)
		_card_col.add_child(UiStyle.rule())
	_card_col.add_child(UiStyle.text("Rewards" if not rewards_only else "You receive", 15, UiStyle.TEXT_DIM))
	_card_col.add_child(QuestRewards.make(q, 46))


func _draw_bars() -> void:
	var vp: Vector2 = _bars.size
	_bars.draw_rect(Rect2(0, 0, vp.x, BAR), Color(0, 0, 0, 0.92))
	_bars.draw_rect(Rect2(0, vp.y - BAR * 0.35, vp.x, BAR * 0.35), Color(0, 0, 0, 0.6))
	for k: int in 30:  # the bar fades into the picture
		var a: float = 0.92 * (1.0 - k / 30.0)
		_bars.draw_rect(Rect2(0, BAR + k * 2.0, vp.x, 2.0), Color(0, 0, 0, a * 0.5))


func _unhandled_input(event: InputEvent) -> void:
	if not is_open:
		return
	var key: InputEventKey = event as InputEventKey
	if key != null and key.pressed and not key.echo:
		if key.physical_keycode >= KEY_1 and key.physical_keycode <= KEY_9:
			pick(key.physical_keycode - KEY_1)
		elif key.physical_keycode == KEY_SPACE or key.physical_keycode == KEY_ENTER:
			pick(0 if _line < _lines.size() - 1 or _say.visible_characters >= 0 else maxi(_hover, 0))
		elif key.physical_keycode == KEY_ESCAPE:
			close()
		get_viewport().set_input_as_handled()
