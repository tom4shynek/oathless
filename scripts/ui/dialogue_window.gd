class_name DialogueWindow
extends CanvasLayer
## Talking to someone: they step before a panel at the foot of the screen (a live figure, LiveStage), say line by line what
## they have to say (the text runs out like speech; a click or Space shows it whole, then goes on), and the player answers
## with 1-9 or a click; the game camera stays where it is.
## Pages: a greeting with the quests they have (! new, ? to hand in, … taken), an offer with the quest's card beside it
## (the place it leads to, its steps, its rewards), questions the player may ask, waiting, done, and a choice. Pauses the game while open.

signal answered(choice: String)
signal opened()
signal closed()

const SPEED: float = 55.0  # letters a second
const BAR: float = 70.0
const WIDTH: float = 1620.0
const FOOT: float = 52.0
## The least height of the panel; many answers or steps make it higher.
const LOW: float = 320.0
const FIGURE: Vector2 = Vector2(660, 608)
## In the panel: where the words begin, how wide they are beside the card, and the card.
const SAY_X: float = 470.0
const SAY_W: float = 650.0
const CARD: float = 456.0
const SAY_SIZE: int = 25
const ROW: float = 46.0
const GAP: float = 8.0
const PHOTO: float = 144.0
const GROUND: Color = Color(0.07, 0.056, 0.042)

var npc: NpcDefinition
var is_open: bool = false
## How far the quests are (null = the card shows only what is wanted).
var log: QuestLog
## What the player can say now: [[text, choice id, kind]] – kind: accept, ask, decline, quest, hand_in, waiting, bye, choose, complete
var options: Array = []

var _root: Control
var _back: BookPage
var _stage: LiveStage
var _front: BookPage
var _say: Label
var _answers: BookPage
var _tip: TooltipCard
var _panel: Rect2
var _speaker: NpcDefinition  # whose figure stands there
var _name: String = ""
var _quest: QuestDefinition  # on the card
var _got: bool = false  # the card shows only what they give
var _lines: PackedStringArray = []
var _line: int = 0
var _shown: float = 0.0
var _hover: int = -1


func _ready() -> void:
	layer = 18
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group(GameWindow.GROUP)
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_back = _page(_paint_back, Control.MOUSE_FILTER_IGNORE)
	_stage = LiveStage.new()
	_stage.size = FIGURE
	_root.add_child(_stage)
	_front = _page(_paint_front, Control.MOUSE_FILTER_STOP)
	_say = UiStyle.text("", SAY_SIZE, BookPage.PROSE, true)
	_say.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_say.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	_say.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_say)
	_answers = _page(_paint_answers, Control.MOUSE_FILTER_STOP)
	_tip = TooltipCard.new()
	add_child(_tip)
	_front.tip = _tip
	visible = false


func _page(brush: Callable, mouse: Control.MouseFilter) -> BookPage:
	var page: BookPage = BookPage.new()
	page._brush = brush
	page.mouse_filter = mouse
	_root.add_child(page)
	return page


func _process(delta: float) -> void:
	if not is_open:
		return
	if _root.size != _back.size:
		_lay()
	if _typing():
		_shown += delta * SPEED
		_say.visible_characters = int(_shown)
		if _say.visible_characters >= _say.get_total_character_count():
			_say.visible_characters = -1
	_stage.play("talk" if _typing() or SoundPlayer.is_speaking() else "idle")
	_answers.modulate.a = 0.35 if _typing() else 1.0


func _typing() -> bool:
	return _say.visible_characters >= 0


# ---------------------------------------------------------------- pages

## Greeting: who they are, and what they have for the player. quests: [[QuestDefinition, state]] – state "", active, ready.
func greet(who: NpcDefinition, quests: Array, trades: bool = false, camp: bool = false, crafts: bool = false) -> void:
	var begins: bool = not is_open
	_open(who)
	options = []
	for pair: Array in quests:
		var q: QuestDefinition = pair[0]
		var kind: String = {"": "quest", "active": "waiting", "ready": "hand_in"}.get(pair[1], "quest")
		options.append([q.display_name, q.id, kind])
	if trades:
		options.append(["Show me what you carry.", "trade", "trade"])
	if camp:  # one of the player's own people
		options.append(["Talk", "talk", "talk"])
		if crafts:
			options.append(["Craft", "craft", "craft"])
		options.append(["Come and live elsewhere", "move", "move"])
	options.append(["Farewell.", "bye", "bye"])
	_show_card(null)
	_speak(PackedStringArray([who.greeting]))
	if begins:  # not again each time the talk comes back to it
		SoundPlayer.speak(who.id, who.greeting)


## A quest offered: its lines one after another, then the answers; the card beside shows it.
func offer(who: NpcDefinition, q: QuestDefinition) -> void:
	_open(who)
	options = [[q.accept, "accept", "accept"]]
	for i: int in range(0, q.questions.size(), 2):
		options.append([q.questions[i], "ask:%d" % (i / 2), "ask"])
	options.append([q.decline, "decline", "decline"])
	_show_card(q)
	_speak(q.offer)


## Words that ask for nothing: line after line, then one answer.
func tell(who: NpcDefinition, lines: PackedStringArray, reply: String) -> void:
	_open(who)
	options = [[reply, "bye", "told"]]
	_show_card(null)
	_speak(lines)


func answer(q: QuestDefinition, index: int) -> void:
	options = options.filter(func(o: Array) -> bool: return o[1] != "ask:%d" % index)
	_speak(PackedStringArray([q.questions[index * 2 + 1]]))


func waiting(who: NpcDefinition, q: QuestDefinition) -> void:
	_open(who)
	options = [["I'm working on it.", "bye", "back"]]
	_show_card(q)
	_speak(PackedStringArray([q.waiting]))


## Handing it in: their thanks, and the rewards on the card.
func done(who: NpcDefinition, q: QuestDefinition) -> void:
	_open(who)
	_show_card(q, true)
	if q.choice.is_empty():
		options = [["Glad to help.", "bye", "complete"]]
		_speak(q.done)
	else:
		options = []
		for opt: Array in q.choice["options"]:
			options.append([opt[0], opt[1], "choose"])
		_speak(PackedStringArray([q.choice["prompt"]]))


## Shows the line being said whole at once (and, with `last`, jumps to the last line first).
func finish_line(last: bool = false) -> void:
	if last:
		while _more():
			_next_line()
	_say.visible_characters = -1


## Lights the answer under the mouse (for pictures and the keyboard).
func hover(index: int) -> void:
	_hover = index
	_answers.queue_redraw()


## As a GameWindow: another window opening closes the talk; Esc reaches the pause menu only after it.
func set_open(open: bool) -> void:
	if not open and is_open:
		close()


func close() -> void:
	SoundPlayer.hush()
	is_open = false
	visible = false
	_speaker = null
	_stage.clear()
	_tip.hide_card()
	get_tree().paused = false
	closed.emit()


func pick(index: int) -> void:
	if index < 0 or index >= options.size():
		return
	if _go_on():
		return
	answered.emit(options[index][1])


## A click anywhere, or the first key: shows the line whole, then says the next. False = all is said.
func _go_on() -> bool:
	if _typing():
		finish_line()
		return true
	if _more():
		_next_line()
		return true
	return false


func _more() -> bool:
	return _line < _lines.size() - 1


func _open(who: NpcDefinition) -> void:
	npc = who
	_tip.hide_card()
	if is_open:
		return
	is_open = true
	visible = true
	get_tree().paused = true
	_root.modulate.a = 0.0
	create_tween().tween_property(_root, "modulate:a", 1.0, 0.18)
	opened.emit()


func _speak(lines: PackedStringArray) -> void:
	_lines = lines
	_line = -1
	_next_line()


func _next_line() -> void:
	SoundPlayer.hush()
	_line += 1
	var said: Array = _read(_lines[_line] if _line < _lines.size() else "")
	_name = said[0]
	var who: NpcDefinition = said[1]
	if who != _speaker:
		_speaker = who
		_stage.show_person(who)
	_say.text = said[2]
	_shown = 0.0
	_say.visible_characters = 0
	_hover = -1
	_lay()


## A line as [the name of who says it, whose figure stands there, the words]: "(Maud) ..." – someone else speaks;
## a line all in brackets tells what happens.
func _read(t: String) -> Array:
	if not t.begins_with("("):
		return [npc.display_name, npc, t]
	var who: String = t.get_slice(")", 0).trim_prefix("(")
	var words: String = t.substr(t.find(")") + 1).strip_edges()
	if words == "":
		return [npc.display_name, npc, t]
	for n: NpcDefinition in NpcDefinition.load_all().values():
		if n.id == who.to_snake_case() or n.display_name == who:
			return [n.display_name, n, words]
	return [who if who.length() < 18 and not who.ends_with(".") else npc.display_name, npc, words]


## The quest on the card (null = no card); `got` = what they give for it, without the steps.
func _show_card(q: QuestDefinition, got: bool = false) -> void:
	_quest = q
	_got = got


# ---------------------------------------------------------------- where things are

## The panel is as high as the longest line, all the answers and the card need, so it stays still while they speak.
func _lay() -> void:
	var vp: Vector2 = _root.size
	var wide: float = SAY_W if _quest != null else WIDTH - SAY_X - 50.0
	var tall: float = 0.0
	for l: String in _lines:
		tall = maxf(tall, MapView.map_font().get_multiline_string_size(_read(l)[2], HORIZONTAL_ALIGNMENT_LEFT, wide, SAY_SIZE).y)
	var from: float = maxf(142.0, 24.0 + tall + 22.0)
	var h: float = maxf(LOW, from + options.size() * (ROW + GAP) + 16.0)
	if _quest != null:
		h = maxf(h, 36.0 + PHOTO + 24.0 + (24.0 if _got else _quest.objectives.size() * 25.0) + 14.0 + 64.0 + 14.0)
	_panel = Rect2((vp.x - WIDTH) * 0.5, vp.y - FOOT - h, WIDTH, h)
	for page: BookPage in [_back, _front]:
		page.size = vp
		page.queue_redraw()
	_stage.position = Vector2(_panel.position.x + 210.0 - FIGURE.x * 0.5, _panel.end.y - FIGURE.y)
	_say.position = _panel.position + Vector2(SAY_X, 24)
	_say.size = Vector2(wide, from - 36.0)
	_answers.position = _panel.position + Vector2(SAY_X - 4.0, from)
	_answers.size = Vector2(wide + 8.0, options.size() * (ROW + GAP))
	_answers.queue_redraw()


# ---------------------------------------------------------------- painting

func _paint_back(p: BookPage) -> void:
	var vp: Vector2 = p.size
	p.shade(Rect2(0, _panel.position.y - 250, vp.x, vp.y - _panel.position.y + 250), Color(BookPage.INK_DARK, 0.0), Color(BookPage.INK_DARK, 0.95))
	p.draw_rect(Rect2(0, 0, vp.x, BAR), Color(0.015, 0.013, 0.01))
	p.plate(_panel, Color(GROUND, 0.97), Color(0.95, 0.84, 0.6, 0.24), 10, 18)
	p.glow(Vector2(_panel.position.x + 210, vp.y - 330), 330, Color(0.6, 0.8, 1.0, 0.3) if npc != null and npc.ghost else Color(1.0, 0.76, 0.42, 0.3))


func _paint_front(p: BookPage) -> void:
	p.spot(Rect2(Vector2.ZERO, p.size), _go_on)
	var foot: float = _panel.end.y
	p.shade(Rect2(_panel.position.x + 1, foot - 118, 440, 117), Color(GROUND, 0.0), GROUND)
	var x: float = _panel.position.x + 210.0
	p.say_in(_name, Vector2(x, foot - 40), 30, 400, UiStyle.TITLE, true, 1)
	if _speaker != null and _name == _speaker.display_name:
		p.say_in(_speaker.title, Vector2(x, foot - 16), 16, 400, UiStyle.TEXT_DIM, false, 1)
	if _quest != null:
		_paint_card(p, Rect2(_panel.end.x - CARD - 18, _panel.position.y + 18, CARD, _panel.size.y - 36))


func _paint_card(p: BookPage, c: Rect2) -> void:
	var q: QuestDefinition = _quest
	var ink: Color = Color(0.05, 0.04, 0.03)
	var mark: Color = MapView.STORY_BLUE if q.main else UiStyle.SELECTED_BORDER
	p.plate(c, Color(ink, 0.95), Color(mark, 0.35))
	var ph: Rect2 = Rect2(c.position + Vector2(5, 5), Vector2(CARD - 10, PHOTO))
	p.photo(JournalQuests.photo_of(q), ph)
	p.shade(Rect2(ph.position.x, ph.end.y - 80, ph.size.x, 80), Color(ink, 0.0), Color(ink, 0.97))
	p.say_in(q.display_name, c.position + Vector2(20, 138), 29, CARD - 190, UiStyle.TITLE, true)
	p.say(("Main story  ·  Level %d" if q.main else "Level %d") % q.level, c.position + Vector2(CARD - 20, 138), 15, Color(mark, 0.95) if q.main else UiStyle.TEXT_DIM, false, 2)
	var y: float = c.position.y + PHOTO + 30.0
	if _got:
		p.say("You receive", Vector2(c.position.x + 20, y), 16, UiStyle.TEXT_DIM)
	for i: int in (0 if _got else q.objectives.size()):
		var o: Dictionary = q.objectives[i]
		var need: int = int(o.get("count", 1))
		var under_way: bool = log != null and log.quests.has(q.id)
		var have: int = log.have(q, i) if under_way else 0
		UiStyle.draw_diamond(p, Vector2(c.position.x + 26, y - 5), 5.0, mark if have >= need else Color(ink, 0.0), Color(mark, 0.7))
		var count: String = "%d / %d" % [have, need] if need > 1 and under_way else "× %d" % need if need > 1 and not QuestDefinition.line(o).contains(str(need)) else ""
		p.say_in(QuestDefinition.line(o), Vector2(c.position.x + 42, y), 16, CARD - 62 - (60 if count != "" else 0), UiStyle.TEXT_DIM if have >= need else UiStyle.TEXT)
		p.say(count, Vector2(c.end.x - 20, y), 15, UiStyle.TEXT_DIM, false, 2)
		y += 25.0
	var things: Dictionary = {}
	if q.coins > 0:
		things["coin"] = q.coins
	things.merge(q.items)
	var x: float = p.gifts(Vector2(c.position.x + 20, c.end.y - 78), q.xp, things)
	if not q.choice.is_empty() and c.end.x - x > 110.0:
		p.para("and more, by\nwhat you choose", Vector2(x + 4, c.end.y - 50), c.end.x - x - 12, 14, UiStyle.TEXT_DIM, 2)


## What the right end of an answer says about it.
const NOTES: Dictionary[String, String] = {"accept": "Take the quest", "decline": "Leave", "trade": "Trade", "bye": "Leave", "ask": "Ask", "quest": "New quest", "hand_in": "Hand in", "waiting": "Under way", "complete": "Take the reward",
	"talk": "Hear them out", "craft": "Make things with them", "move": "Carry their token", "told": "Go on"}


func _paint_answers(p: BookPage) -> void:
	var all: Array = [["Continue", "", "more"]] if _more() else options
	for i: int in all.size():
		var r: Rect2 = Rect2(0, i * (ROW + GAP), p.size.x, ROW)
		if p.over(r):
			_hover = i
	for i: int in all.size():  # one is always lit: Space and Enter say it
		var r: Rect2 = Rect2(0, i * (ROW + GAP), p.size.x, ROW)
		var kind: String = all[i][2]
		var on: bool = i == clampi(_hover, 0, all.size() - 1)
		var quest: QuestDefinition = QuestDefinition.by_id(all[i][1]) if kind in ["quest", "hand_in", "waiting"] else null
		var mark: Color = MapView.STORY_BLUE if quest != null and quest.main else UiStyle.SELECTED_BORDER
		p.plate(r, Color(0.3, 0.235, 0.14, 0.97) if on else Color(0.1, 0.08, 0.06, 0.88), Color(UiStyle.SELECTED_BORDER, 0.8 if on else 0.16))
		UiStyle.draw_key(p, r.position + Vector2(26, ROW * 0.5), str(i + 1), 12.0)
		var x: float = 54.0
		if quest != null:
			p.say({"quest": "!", "hand_in": "?", "waiting": "…"}[kind], r.position + Vector2(x, ROW * 0.5 + 8), 24, mark if kind != "waiting" else UiStyle.TEXT_DIM, true)
			x += 22.0
		p.say_in(all[i][0], r.position + Vector2(x, ROW * 0.5 + 7), 21, r.size.x - x - 150, UiStyle.TITLE if on else UiStyle.TEXT, true)
		p.say(NOTES.get(kind, ""), Vector2(r.end.x - 18, r.position.y + ROW * 0.5 + 5), 14, Color(UiStyle.SELECTED_BORDER, 0.9) if on else UiStyle.TEXT_DIM, false, 2)
		p.spot(r, pick.bind(i))


func _unhandled_input(event: InputEvent) -> void:
	if not is_open:
		return
	var key: InputEventKey = event as InputEventKey
	if key != null and key.pressed and not key.echo:
		if key.physical_keycode >= KEY_1 and key.physical_keycode <= KEY_9:
			pick(key.physical_keycode - KEY_1)
		elif key.physical_keycode == KEY_SPACE or key.physical_keycode == KEY_ENTER:
			pick(maxi(_hover, 0))
		elif key.physical_keycode == KEY_ESCAPE:
			close()
		get_viewport().set_input_as_handled()
