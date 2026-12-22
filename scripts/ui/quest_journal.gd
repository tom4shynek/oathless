class_name QuestJournal
extends GameWindow
## The quest journal (its button by the backpack, no key of its own): a book of two pages. Left, the quests in three tabs (Active, Ready, Done),
## grouped by where they belong, each with its level and a mark whether it is tracked on the screen.
## Right, the chosen quest: name, who gave it and where, the journal entry, its steps with
## counts (done ones ticked, later ones hidden as "…"), the rewards, and Track / Show on map.

signal show_on_map(quest: QuestDefinition)

const ACTION: StringName = &"toggle_journal"
const LEFT: float = 420.0
const RIGHT: float = 600.0
const HEIGHT: float = 640.0
const TABS: PackedStringArray = ["Active", "Ready", "Done"]
const MAIN_GROUP: String = "Main story"

var log: QuestLog
var tab: int = 0
var chosen: QuestDefinition
var _list: VBoxContainer
var _page: VBoxContainer
var _tabs: HBoxContainer
var _count: Label


func action() -> StringName:
	return ACTION


func keys() -> Array[Key]:
	return []  # J belongs to fighting and gathering


func setup(p_log: QuestLog) -> void:
	log = p_log
	log.tracking_changed.connect(func() -> void:
		if is_open:
			_refresh())


func _build() -> Control:
	var book: WoodPanel = WoodPanel.make(30)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 34)
	book.add_child(row)
	var left: VBoxContainer = VBoxContainer.new()
	left.custom_minimum_size = Vector2(LEFT, HEIGHT)
	left.add_theme_constant_override("separation", 8)
	row.add_child(left)
	var head: HBoxContainer = HBoxContainer.new()
	left.add_child(head)
	head.add_child(UiStyle.text("Journal", 34, UiStyle.TITLE, true))
	var gap: Control = Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(gap)
	_count = UiStyle.text("", 16, UiStyle.TEXT_DIM)
	_count.size_flags_vertical = Control.SIZE_SHRINK_END
	head.add_child(_count)
	_tabs = HBoxContainer.new()
	_tabs.add_theme_constant_override("separation", 6)
	left.add_child(_tabs)
	for i: int in TABS.size():
		var b: Button = Button.new()
		b.text = TABS[i]
		b.toggle_mode = true
		UiStyle.button(b, 17)
		b.pressed.connect(func() -> void:
			tab = i
			chosen = null
			_refresh())
		_tabs.add_child(b)
	left.add_child(UiStyle.rule())
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(scroll)
	_list = VBoxContainer.new()
	_list.custom_minimum_size.x = LEFT - 14
	_list.add_theme_constant_override("separation", 2)
	scroll.add_child(_list)
	var spine: Control = Control.new()  # the fold of the book
	spine.custom_minimum_size = Vector2(2, HEIGHT)
	spine.draw.connect(func() -> void:
		spine.draw_line(Vector2(1, 10), Vector2(1, HEIGHT - 10), UiStyle.RULE, 1.0)
		UiStyle.draw_diamond(spine, Vector2(1, HEIGHT * 0.5), 5.0))
	row.add_child(spine)
	var right: ScrollContainer = ScrollContainer.new()
	right.custom_minimum_size = Vector2(RIGHT, HEIGHT)
	right.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	row.add_child(right)
	_page = VBoxContainer.new()
	_page.custom_minimum_size.x = RIGHT - 16
	_page.add_theme_constant_override("separation", 8)
	right.add_child(_page)
	return book


func _opened() -> void:
	_refresh()


func _ids_in(t: int) -> Array[String]:
	var want: String = ["active", "ready", "done"][t]
	var out: Array[String] = []
	if log == null:
		return out
	if t == 0:  # the main story's next one, still to be taken
		for q: QuestDefinition in log.leads():
			out.append(q.id)
	for id: String in log.quests:
		if log.state(id) == want and QuestDefinition.by_id(id) != null:
			out.append(id)
	return out


func _refresh() -> void:
	for i: int in _tabs.get_child_count():
		var b: Button = _tabs.get_child(i)
		b.button_pressed = i == tab
		b.text = "%s  %d" % [TABS[i], _ids_in(i).size()]
	for n: Node in _list.get_children():
		_list.remove_child(n)
		n.queue_free()
	var ids: Array[String] = _ids_in(tab)
	_count.text = "%d of %d quests done" % [_ids_in(2).size(), QuestDefinition.load_all().size()]
	var groups: Dictionary = {MAIN_GROUP: []}  # the main story first, under its own blue heading
	for id: String in ids:
		var q: QuestDefinition = QuestDefinition.by_id(id)
		groups.get_or_add(MAIN_GROUP if q.main else q.area, []).append(q)
	if groups[MAIN_GROUP].is_empty():
		groups.erase(MAIN_GROUP)
	if chosen == null and not ids.is_empty():
		chosen = QuestDefinition.by_id(ids[0])
	for area: String in groups:
		var h: Label = UiStyle.text(area.to_upper(), 13, Color(MapView.STORY_BLUE, 0.95) if area == MAIN_GROUP else Color(UiStyle.TEXT_DIM, 0.8))
		h.custom_minimum_size.y = 26
		h.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
		_list.add_child(h)
		for q: QuestDefinition in groups[area]:
			_list.add_child(_entry(q))
	if ids.is_empty():
		_list.add_child(UiStyle.text(["No quests taken. Look for people with a gold mark over their heads.", "Nothing to hand in yet.", "Nothing done yet."][tab], 17, UiStyle.TEXT_DIM))
	_show(chosen)


func _entry(q: QuestDefinition) -> Control:
	var row: Control = Control.new()
	row.custom_minimum_size = Vector2(LEFT - 14, 34)
	row.mouse_filter = Control.MOUSE_FILTER_STOP
	row.gui_input.connect(func(e: InputEvent) -> void:
		var mb: InputEventMouseButton = e as InputEventMouseButton
		if mb != null and mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			chosen = q
			_refresh())
	row.draw.connect(func() -> void:
		var on: bool = chosen == q
		if on:
			row.draw_style_box(UiStyle.box(Color(1, 0.85, 0.5, 0.08), Color(UiStyle.SELECTED_BORDER, 0.5), 1, 5), Rect2(Vector2.ZERO, row.size))
		var tracked: bool = log.tracked.has(q.id) or log.state(q.id) == ""
		var mark: Color = MapView.STORY_BLUE if q.main else UiStyle.SELECTED_BORDER
		UiStyle.draw_diamond(row, Vector2(14, 17), 5.0, mark if tracked else UiStyle.WOOD_DARK, mark if tracked else Color(mark if q.main else UiStyle.TEXT_DIM, 0.5))
		var col: Color = UiStyle.TEXT if tab != 2 else UiStyle.TEXT_DIM
		row.draw_string(MapView.map_font(), Vector2(30, 23), q.display_name, HORIZONTAL_ALIGNMENT_LEFT, LEFT - 110, 19, UiStyle.TITLE if on else col)
		row.draw_string(ThemeDB.fallback_font, Vector2(LEFT - 60, 23), "Lv %d" % q.level, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UiStyle.TEXT_DIM))
	return row


func _show(q: QuestDefinition) -> void:
	for n: Node in _page.get_children():
		_page.remove_child(n)
		n.queue_free()
	if q == null:
		return
	var giver: NpcDefinition = NpcDefinition.by_id(q.giver)
	var name_l: Label = UiStyle.text(q.display_name, 32, UiStyle.TITLE, true)
	name_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_page.add_child(name_l)
	var where: String = QuestDefinition.place_name(giver.home) if giver != null else ""
	_page.add_child(UiStyle.text("%s  ·  Level %d  ·  from %s, %s" % ["Main story – " + q.area if q.main else "Side quest", q.level, giver.display_name if giver != null else "?", where], 15,
		MapView.STORY_BLUE if q.main else UiStyle.TEXT_DIM))
	_page.add_child(UiStyle.rule())
	var lead: bool = log.state(q.id) == ""  # still to be taken
	var j: Label = UiStyle.text("The story goes on with %s, %s." % [giver.display_name, where] if lead and giver != null else q.journal, 19, Color(0.93, 0.89, 0.8), true)
	j.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	j.custom_minimum_size.x = RIGHT - 20
	_page.add_child(j)
	_page.add_child(UiStyle.text("STEPS", 13, Color(UiStyle.TEXT_DIM, 0.8)))
	var cur: int = log.step_span(q).y - 1  # a list of things to gather shows whole
	if lead:
		_page.add_child(UiStyle.text("◇  " + q.lead_line(), 17, UiStyle.TEXT))
	for i: int in 0 if lead else q.objectives.size():
		var o: Dictionary = q.objectives[i]
		var need: int = int(o.get("count", 1))
		var have: int = log.have(q, i) if log.quests.has(q.id) else 0
		var line: String
		var col: Color
		if i > cur:
			line = "◇  …"
			col = Color(UiStyle.TEXT_DIM, 0.5)
		elif have >= need:
			line = "◆  " + QuestDefinition.line(o)
			col = Color(UiStyle.GOOD, 0.8)
		else:
			line = "◇  " + QuestDefinition.line(o) + (("   %d / %d" % [have, need]) if need > 1 else "")
			col = UiStyle.TEXT
		_page.add_child(UiStyle.text(line, 17, col))
	if log.state(q.id) == "ready" and giver != null:
		_page.add_child(UiStyle.text("◆  Return to %s" % NpcDefinition.by_id(q.handed_to()).display_name, 17, UiStyle.SELECTED_BORDER))
	if log.state(q.id) == "done":
		var c: String = log.quests[q.id].get("choice", "")
		for opt: Array in q.choice.get("options", []):
			if opt[1] == c:
				_page.add_child(UiStyle.text("You chose: " + opt[0], 17, UiStyle.TITLE, true))
	_page.add_child(UiStyle.rule())
	_page.add_child(UiStyle.text("REWARDS", 13, Color(UiStyle.TEXT_DIM, 0.8)))
	_page.add_child(QuestRewards.make(q, 52))
	if q.choice.size() > 0 and log.state(q.id) != "done":
		_page.add_child(UiStyle.text("…and more, by what you choose at the end.", 15, UiStyle.TEXT_DIM))
	if lead or log.state(q.id) in ["active", "ready"]:
		var buttons: HBoxContainer = HBoxContainer.new()
		buttons.add_theme_constant_override("separation", 10)
		var track: Button = Button.new()
		track.text = "Stop tracking" if log.tracked.has(q.id) else "Track"
		UiStyle.button(track, 17)
		track.pressed.connect(func() -> void: log.track(q.id, not log.tracked.has(q.id)))
		if lead:
			track.free()
		else:
			buttons.add_child(track)
		var map: Button = Button.new()
		map.text = "Show on map"
		UiStyle.button(map, 17)
		map.pressed.connect(func() -> void: show_on_map.emit(q))
		buttons.add_child(map)
		_page.add_child(buttons)
