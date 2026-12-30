class_name QuestTracker
extends Control
## The tracked quests on the right of the screen, under the minimap: each quest's name with its
## level, then its current step with the count ("Defeat 5 Wolves  3 / 5"), done steps struck through
## and faded. A quest ready to hand in shows "Return to Maud" in gold. A step that moves flashes gold.
## Above them the main story's next quest, still to be taken: whom to speak with.
## Quiet: no panel, only a soft shadow behind the text.

const WIDTH: float = 330.0

var log: QuestLog
var _flash: Dictionary = {}  # quest id -> time left of the flash


func setup(p_log: QuestLog) -> void:
	log = p_log
	log.tracking_changed.connect(queue_redraw)
	log.progressed.connect(func(q: QuestDefinition, _i: int, _h: int, _n: int) -> void:
		_flash[q.id] = 1.2
		queue_redraw())
	log.ready_to_hand_in.connect(func(q: QuestDefinition) -> void:
		_flash[q.id] = 1.6
		queue_redraw())


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size.x = WIDTH


func _process(delta: float) -> void:
	if _flash.is_empty():
		return
	for k: String in _flash.keys():
		_flash[k] -= delta
		if _flash[k] <= 0.0:
			_flash.erase(k)
	queue_redraw()


func _draw() -> void:
	if log == null:
		return
	var leads: Array[QuestDefinition] = log.leads()
	if log.tracked.is_empty() and leads.is_empty():
		return
	var serif: Font = MapView.map_font()
	var font: Font = ThemeDB.fallback_font
	var y: float = 0.0
	var shade: Color = Color(0, 0, 0, 0.75)
	# A small heading
	_text(font, Vector2(0, y + 15), "QUESTS", 13, Color(UiStyle.TEXT_DIM, 0.75), shade)
	draw_line(Vector2(64, y + 10), Vector2(WIDTH, y + 10), Color(UiStyle.RULE, 0.5), 1.0)
	y += 26.0
	for q: QuestDefinition in leads:
		MapView.quest_badge(self, Vector2(9, y + 11), -1, 9.0, true)
		_text(serif, Vector2(26, y + 17), q.display_name, 20, UiStyle.TITLE, shade)
		draw_rect(Rect2(27, y + 32, 6, 6), UiStyle.TEXT, false, 1.0)
		_text(font, Vector2(40, y + 39), q.lead_line(), 16, UiStyle.TEXT, shade)
		y += 58.0
	for id: String in log.tracked:
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q == null:
			continue
		var glow: float = clampf(_flash.get(id, 0.0), 0.0, 1.0)
		var ready: bool = log.state(id) == "ready"
		# the quest's number (its zone on the map has the same) and name
		MapView.quest_badge(self, Vector2(9, y + 11), log.tracked.find(id) + 1, 9.0, q.main)
		_text(serif, Vector2(26, y + 17), q.display_name, 20, UiStyle.TITLE.lerp(Color.WHITE, glow * 0.5), shade)
		y += 26.0
		if ready:
			var giver: NpcDefinition = NpcDefinition.by_id(q.handed_to())
			_text(font, Vector2(26, y + 13), ("Speak with %s" if q.auto else "Return to %s") % (giver.display_name if giver != null else "the giver"), 16, UiStyle.SELECTED_BORDER, shade)
			y += 24.0
		else:
			var span: Vector2i = log.step_span(q)
			var cur: int = log.current_step(q)
			for i: int in q.objectives.size():
				var o: Dictionary = q.objectives[i]
				if i >= span.y:  # later steps stay hidden (a list of things to gather shows whole)
					break
				if i < span.x and log.tracked.size() > 3:  # many quests: only what is to do now
					continue
				var need: int = int(o.get("count", 1))
				var have: int = log.have(q, i)
				var done: bool = have >= need
				var col: Color = Color(UiStyle.TEXT_DIM, 0.55) if done else UiStyle.TEXT
				if i == cur and glow > 0.0:
					col = col.lerp(UiStyle.SELECTED_BORDER, glow)
				var words: String = QuestDefinition.line(o)
				var tail: String = ("  %d / %d" % [have, need]) if need > 1 else ""
				draw_rect(Rect2(27, y + 6, 6, 6), col if done else Color(0, 0, 0, 0), done)
				draw_rect(Rect2(27, y + 6, 6, 6), col, false, 1.0)
				words = _fit(font, words, WIDTH - 40.0 - font.get_string_size(tail, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x, 16)  # the count always shows
				_text(font, Vector2(40, y + 13), words + tail, 16, col, shade)
				if done:
					var w: float = font.get_string_size(words + tail, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
					draw_line(Vector2(40, y + 8), Vector2(40 + w, y + 8), Color(col, 0.7), 1.0)
				y += 22.0
		y += 10.0
	custom_minimum_size.y = y


## `words` shortened with "…" to fit in `room` pixels.
static func _fit(font: Font, words: String, room: float, fs: int) -> String:
	if font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x <= room:
		return words
	var cut: String = words
	while cut.length() > 1 and font.get_string_size(cut.strip_edges() + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > room:
		cut = cut.left(-1)
	return cut.strip_edges() + "…"


func _text(font: Font, at: Vector2, words: String, fs: int, col: Color, shade: Color) -> void:
	draw_string_outline(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, WIDTH - at.x, fs, 5, shade)
	draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, WIDTH - at.x, fs, col)
