class_name JournalQuests
extends BookPage
## The quests half of the journal. Left, the quests in three tabs (Active, Ready, Done), grouped by where they belong, each
## with its giver's face and what is to be done now. Right, the chosen one: where it leads (the foe, the thing or the
## place) great in a picture with the giver's words, its steps as cards (later ones hidden; a click shows that step in the great picture
## and its heading), what it gives, Track / Show on map.

signal show_on_map(quest: QuestDefinition)

const PAD: float = QuestJournal.PAD
const LEFT: float = QuestJournal.LEFT
const RX: float = QuestJournal.RX
const RW: float = QuestJournal.RW
const H: float = QuestJournal.H
const TABS: PackedStringArray = ["Active", "Ready", "Done"]
const MAIN_GROUP: String = "Main story"
const ROW: float = 66.0
const HEAD: float = 32.0
const TOP: float = 196.0

var log: QuestLog
var tab: int = 0
var chosen: QuestDefinition:
	set(v):
		if v != chosen:
			picked = -1
		chosen = v
## The step looked at in the great picture (-1 = the one to be done now).
var picked: int = -1

var _hero: BookPage
var _scroll: ScrollContainer
var _list: BookPage


func _ready() -> void:
	_hero = leaf(Rect2(RX + 1, 127, RW - 2, 382), _paint_hero)
	_scroll = ScrollContainer.new()
	_scroll.position = Vector2(PAD - 2, TOP)
	_scroll.size = Vector2(LEFT + 14, H - TOP - 88)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_scroll)
	UiStyle.thin_bar(_scroll.get_v_scroll_bar())
	_list = BookPage.new()
	_list._brush = _paint_list
	_list.mouse_filter = Control.MOUSE_FILTER_PASS
	_scroll.add_child(_list)


func ids_in(t: int) -> Array[String]:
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


## heading -> its quests, the main story first
func _groups() -> Dictionary:
	var groups: Dictionary = {MAIN_GROUP: []}
	for id: String in ids_in(tab):
		var q: QuestDefinition = QuestDefinition.by_id(id)
		groups.get_or_add(MAIN_GROUP if q.main else q.area, []).append(q)
	if groups[MAIN_GROUP].is_empty():
		groups.erase(MAIN_GROUP)
	return groups


func refresh() -> void:
	if log == null or _hero == null:
		return
	var groups: Dictionary = _groups()
	if chosen == null and not groups.is_empty():
		chosen = (groups.values()[0] as Array)[0]
	var tall: float = 0.0
	for head: String in groups:
		tall += HEAD + (groups[head] as Array).size() * (ROW + 6.0)
	_list.custom_minimum_size = Vector2(LEFT + 4, maxf(tall, 60.0))
	_hero.visible = chosen != null
	queue_redraw()
	_list.queue_redraw()
	_hero.queue_redraw()


func open_quest(q: QuestDefinition) -> void:
	chosen = q
	refresh()
	_hero.modulate.a = 0.0
	create_tween().tween_property(_hero, "modulate:a", 1.0, 0.22)


func open_step(i: int) -> void:
	picked = i
	refresh()
	_hero.modulate.a = 0.0
	create_tween().tween_property(_hero, "modulate:a", 1.0, 0.22)


func _open_tab(t: int) -> void:
	tab = t
	chosen = null
	_scroll.scroll_vertical = 0
	refresh()
	if chosen != null:
		open_quest(chosen)


# ---------------------------------------------------------------- the left page

func _paint() -> void:
	if log == null:
		return
	for i: int in TABS.size():
		var r: Rect2 = Rect2(PAD + i * 122.0, 148, 116, 34)
		var on: bool = i == tab
		var lit: bool = over(r)
		var n: int = ids_in(i).size()
		say("%s  %d" % [TABS[i], n], r.get_center() + Vector2(0, 5), 16, UiStyle.TITLE if on or lit else UiStyle.TEXT_DIM, false, 1)
		draw_line(Vector2(r.position.x, r.end.y), r.end, Color(UiStyle.SELECTED_BORDER, 0.9) if on else UiStyle.RULE, 2.0 if on else 1.0)
		if i == 1 and n > 0:
			draw_circle(Vector2(r.end.x - 12, r.position.y + 8), 4.0, UiStyle.SELECTED_BORDER, true, -1.0, true)
		spot(r, _open_tab.bind(i))
	var done: int = ids_in(2).size()
	var all: int = QuestDefinition.load_all().size()
	say("Quests done", Vector2(PAD, H - 56), 15, UiStyle.TEXT_DIM)
	say("%d of %d" % [done, all], Vector2(PAD + LEFT, H - 56), 15, UiStyle.TEXT, false, 2)
	bar(Rect2(PAD, H - 44, LEFT, 7), float(done) / all)
	if chosen != null:
		_right(chosen)
	else:
		var c: Vector2 = Vector2(RX + RW * 0.5, H * 0.42)
		thing(icon("quest_journal"), c, 128)
		para(["Nobody has asked anything of you yet.\nLook for people with a gold mark over their heads.", "Nothing to hand in yet.", "Nothing done yet. The first one is always the longest."][tab], c + Vector2(-300, 110), 600, 21, UiStyle.TEXT_DIM, -1, true)


func _paint_list(page: BookPage) -> void:
	if log == null:
		return
	var y: float = 0.0
	var groups: Dictionary = _groups()
	for head: String in groups:
		var story: bool = head == MAIN_GROUP
		page.say(head.to_upper(), Vector2(2, y + 22), 13, Color(MapView.STORY_BLUE, 0.95) if story else Color(UiStyle.TEXT_DIM, 0.8))
		y += HEAD
		for q: QuestDefinition in groups[head]:
			_row(page, q, Rect2(2, y, LEFT, ROW))
			y += ROW + 6.0


func _row(page: BookPage, q: QuestDefinition, r: Rect2) -> void:
	var on: bool = chosen == q
	var lit: bool = page.over(r)
	var mark: Color = MapView.STORY_BLUE if q.main else UiStyle.SELECTED_BORDER
	var state: String = log.state(q.id)
	page.plate(r, Color(mark, 0.1 if on else 0.05) if on or lit else Color(0, 0, 0, 0.16), Color(mark, 0.55 if on else 0.28) if on or lit else Color(1, 1, 1, 0.05))
	var c: Vector2 = r.position + Vector2(36, ROW * 0.5)
	page.medallion(small("npc_" + (q.handed_to() if state == "ready" else q.giver)), c, 24, Color(mark, 0.8 if on else 0.4))
	page.say_in(q.display_name, r.position + Vector2(72, 28), 19, r.size.x - 128, UiStyle.TITLE if on else UiStyle.TEXT if state != "done" else UiStyle.TEXT_DIM, true)
	page.say_in(_now(q), r.position + Vector2(72, 50), 14, r.size.x - 128, UiStyle.SELECTED_BORDER if state == "ready" else UiStyle.TEXT_DIM)
	if state == "done":
		page.seal(r.position + Vector2(r.size.x - 22, 22), 8)
	elif log.tracked.has(q.id) or state == "":  # its number, as on the maps and in the QuestTracker
		MapView.quest_badge(page, r.position + Vector2(r.size.x - 26, ROW * 0.5), log.tracked.find(q.id) + 1 if state != "" else -1, 12.0, q.main)
	page.spot(r, open_quest.bind(q))


## What is to be done now, in a line.
func _now(q: QuestDefinition) -> String:
	match log.state(q.id):
		"":
			return q.lead_line()
		"ready":
			return "Return to %s" % _person(q.handed_to())
		"done":
			return _choice(q) if _choice(q) != "" else q.summary
	var i: int = log.current_step(q)
	return _line(q, i) if i < q.objectives.size() else "Return to %s" % _person(q.handed_to())


func _line(q: QuestDefinition, i: int) -> String:
	var o: Dictionary = q.objectives[i]
	var need: int = int(o.get("count", 1))
	return QuestDefinition.line(o) + ("  %d / %d" % [log.have(q, i), need] if need > 1 else "")


static func _person(id: String) -> String:
	var n: NpcDefinition = NpcDefinition.by_id(id)
	return n.display_name if n != null else "?"


## What the player answered at the end ("" = there was nothing to choose).
func _choice(q: QuestDefinition) -> String:
	var c: String = log.quests.get(q.id, {}).get("choice", "")
	for opt: Array in q.choice.get("options", []):
		if opt[1] == c:
			return "You chose: " + opt[0]
	return ""


# ---------------------------------------------------------------- the right page

func _right(q: QuestDefinition) -> void:
	var state: String = log.state(q.id)
	var mark: Color = MapView.STORY_BLUE if q.main else UiStyle.SELECTED_BORDER
	var steps: int = q.objectives.size()
	say_in(q.display_name, Vector2(RX, 74), 38, RW - 40 - steps * 28, UiStyle.TITLE, true)
	say("%s  ·  Level %d" % ["Main story  ·  " + q.area if q.main else "Side quest  ·  " + q.area, q.level], Vector2(RX, 104), 16, Color(MapView.STORY_BLUE, 0.95) if q.main else UiStyle.TEXT_DIM)
	var full: Array = []
	for i: int in steps:
		full.append(state == "done" or log.quests.has(q.id) and log.have(q, i) >= int(q.objectives[i].get("count", 1)))
	pips(Vector2(RX + RW, 62), full, 10.0, 28.0, mark)
	say("Not taken yet" if state == "" else "%d of %d steps" % [full.count(true), steps], Vector2(RX + RW, 104), 16, UiStyle.TEXT_DIM, false, 2)
	plate(Rect2(RX, 126, RW, 384), INK_DARK, UiStyle.EDGE, 3, 8)
	var cards: Array[Dictionary] = _cards_of(q, full)
	var w: float = (RW - (cards.size() - 1) * 12.0) / cards.size()
	for i: int in cards.size():
		_card(cards[i], Rect2(RX + i * (w + 12.0), 524, w, 168), mark, i == _shown(q), i if state != "" else -1)
	_rewards(q, state)


## [{"picture", "words", "now", "done", "have", "need", "known"}], a card for each step.
func _cards_of(q: QuestDefinition, full: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if log.state(q.id) == "":
		var giver: NpcDefinition = NpcDefinition.by_id(q.giver)
		out.append({"picture": small("npc_" + q.giver), "words": q.lead_line() + ("  ·  " + QuestDefinition.place_name(giver.home) if giver != null else ""), "now": true, "done": false, "have": 0, "need": 1, "known": true, "round": true})
		return out
	var end: int = log.step_span(q).y  # a list of things to gather shows whole
	var cur: int = log.current_step(q)
	for i: int in q.objectives.size():
		var o: Dictionary = q.objectives[i]
		out.append({"picture": _picture(o), "words": QuestDefinition.line(o), "now": i >= cur and i < end and not full[i], "done": full[i], "have": log.have(q, i), "need": int(o.get("count", 1)),
			"known": i < end or full[i], "round": o["kind"] in ["talk", "follow"], "wide": o["kind"] == "go", "night": o["kind"] == "night"})
	return out


## The small picture of a step: the foe, the thing, the person, the place.
static func _picture(o: Dictionary) -> Texture2D:
	var target: String = o.get("target", "")
	match o["kind"]:
		"kill":
			return small(target)
		"talk", "follow":
			return small("npc_" + target)
		"go":
			return place(target) if place(target) != null else icon("explorers_map")
		"find", "use":
			var model: String = QuestWorld3D.STAND_IN.get(o.get("model", ""), o.get("model", ""))
			return small("waystone_01" if model in ["-", ""] else model)
		"build":
			return icon(target) if icon(target) != null else icon("building_hammer")
		"settle":
			return icon("oath_" + target)
		"night":
			return null
		"enchant":
			return icon("enchanting_stone")
		"craft":
			return icon(QuestDefinition.CLASSES.get(target, target))
	return icon(target)


## The step the great picture shows (its size = all are done, back to the giver).
func _shown(q: QuestDefinition) -> int:
	if picked >= 0 and picked < q.objectives.size():
		return picked
	return log.current_step(q) if log.state(q.id) == "active" else q.objectives.size()


## A step as its picture alone; what it asks for stands over the great picture when it is chosen.
func _card(c: Dictionary, t: Rect2, mark: Color, on: bool, step: int) -> void:
	var known: bool = c["known"]
	if not known:
		plate(t, Color(0.1, 0.085, 0.065, 0.75), Color(UiStyle.SELECTED_BORDER, 0.08))
		fog(t.grow(-8), int(t.position.x))
		say("Later", t.get_center() + Vector2(0, 8), 21, Color(UiStyle.CAPTION, 0.55), true, 1)
		return
	var lit: bool = step >= 0 and over(t)
	plate(t, Color(0.27, 0.215, 0.145, 0.9) if on else Color(0.2, 0.165, 0.12, 0.8), Color(mark, 0.95 if on else 0.6 if lit else 0.25))
	var at: Vector2 = t.get_center()
	var side: float = minf(140.0, t.size.x - 16.0)
	if c.get("wide", false) and (c["picture"] as Texture2D).get_width() > 300:
		photo(c["picture"], t.grow(-6), Color.WHITE if on or lit else Color(0.82, 0.8, 0.77))
	else:
		glow(at, side * 0.66, Color(0.95, 0.85, 0.65, 0.2))
		if c.get("night", false):  # a moon
			glow(at, side * 0.6, Color(0.7, 0.8, 1.0, 0.35))
			draw_circle(at, side * 0.3, Color(0.86, 0.9, 1.0), true, -1.0, true)
			draw_circle(at + Vector2(side * 0.13, -side * 0.08), side * 0.26, Color(0.2, 0.18, 0.16), true, -1.0, true)
		elif c.get("round", false):
			medallion(c["picture"], at, side * 0.46, Color(mark, 0.6))
		else:
			thing(c["picture"], at, side)
	var need: int = c["need"]
	if c["done"]:
		seal(Vector2(t.end.x - 18, t.position.y + 18), 9)
	elif need > 1:
		say("%d / %d" % [c["have"], need], Vector2(t.end.x - 12, t.position.y + 24), 15, UiStyle.TEXT, false, 2)
		bar(Rect2(t.position + Vector2(14, t.size.y - 14), Vector2(t.size.x - 28, 5)), float(c["have"]) / need, mark)
	if step >= 0:
		spot(t, open_step.bind(step), tell_words(c["words"], "Done" if c["done"] else "%d of %d" % [c["have"], need] if need > 1 else "To be done"))


func _rewards(q: QuestDefinition, state: String) -> void:
	var r: Rect2 = Rect2(RX, H - 134, RW, 98)
	plate(r, Color(0.16, 0.115, 0.05, 0.55) if state == "ready" else Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.5 if state == "ready" else 0.22))
	say("YOU GOT" if state == "done" else "REWARD", r.position + Vector2(20, 54), 13, UiStyle.TEXT_DIM)
	var extra: Dictionary = {}
	if state == "done":
		for opt: Array in q.choice.get("options", []):
			if opt[1] == log.quests[q.id].get("choice", ""):
				extra = opt[2]
	var things: Dictionary = {}
	if q.coins + int(extra.get("coin", 0)) > 0:
		things["coin"] = q.coins + int(extra.get("coin", 0))
	for more: Dictionary in [q.items, extra.get("items", {})]:
		for id: String in more:
			things[id] = int(things.get(id, 0)) + int(more[id])
	var x: float = gifts(r.position + Vector2(100, 17), q.xp + int(extra.get("xp", 0)), things)
	if state == "done":
		seal(r.end - Vector2(34, 49), 13)
		say_in(_choice(q) if _choice(q) != "" else "Done", r.end - Vector2(58, 42), 19, r.end.x - 70 - x, UiStyle.TITLE, true, 2)
		return
	button(Rect2(r.end - Vector2(164, 71), Vector2(144, 44)), "Show on map", func() -> void: show_on_map.emit(q))
	var free: float = r.end.x - 176.0
	if state != "":
		button(Rect2(r.end - Vector2(306, 71), Vector2(132, 44)), "Stop tracking" if log.tracked.has(q.id) else "Track", func() -> void: log.track(q.id, not log.tracked.has(q.id)))
		free -= 142.0
	if not q.choice.is_empty() and free - x > 90.0:
		para("and more, by\nwhat you choose", Vector2(x + 4, r.position.y + 44), free - x, 15, UiStyle.TEXT_DIM, 2)


## What a step is about, great: the foe, the thing (null = its place says it better).
static func _great(o: Dictionary) -> Texture2D:
	var id: String = o.get("target", "")
	if o["kind"] in ["go", "talk", "follow", "night"]:
		return null
	if o["kind"] in ["find", "use"]:
		var model: String = o.get("model", "")
		id = "waystone_01" if model in ["-", ""] else QuestWorld3D.STAND_IN.get(model, model)
	elif o["kind"] == "enchant":
		id = "enchanting_stone"
	elif o["kind"] == "craft":
		id = QuestDefinition.CLASSES.get(id, id)
	return portrait(id) if portrait(id) != null else _picture(o)


## Where the shown step leads: [its great picture or null, the place behind].
func _scene(q: QuestDefinition) -> Array:
	var giver: NpcDefinition = NpcDefinition.by_id(q.handed_to() if log.state(q.id) == "ready" else q.giver)
	var home: String = giver.home if giver != null and place(giver.home) != null else "homestead"
	var i: int = _shown(q)
	if i >= q.objectives.size():
		return [null, home]
	var where: String = place_of(q.objectives[i])
	return [_great(q.objectives[i]), where if where != "" else home]


## The place a step leads to, if there is a photograph of it ("" = none).
static func place_of(o: Dictionary) -> String:
	var where: String = o.get("place", "")
	if o["kind"] == "go":
		where = o["target"]
	elif o["kind"] == "talk" and NpcDefinition.by_id(o["target"]) != null:
		where = NpcDefinition.by_id(o["target"]).home
	if where.begins_with("encampment"):
		where = "encampment"
	return where if place(where) != null else ""


## The photograph for a whole quest: where its first step with a place leads, else its giver's home.
static func photo_of(q: QuestDefinition) -> Texture2D:
	for o: Dictionary in q.objectives:
		if o["kind"] != "talk" and place_of(o) != "":
			return place(place_of(o))
	var giver: NpcDefinition = NpcDefinition.by_id(q.giver)
	var home: String = place_of({"kind": "", "place": giver.home}) if giver != null else ""
	return place(home if home != "" else "homestead")


func _paint_hero(page: BookPage) -> void:
	var q: QuestDefinition = chosen
	if log == null or q == null:
		return
	var state: String = log.state(q.id)
	var scene: Array = _scene(q)
	if scene[0] != null:
		page.hero(scene[0], soft(scene[1]), Color(0.72, 0.72, 0.72), Color(0.8, 0.86, 1.0, 0.27) if not q.main else Color(0.55, 0.78, 1.0, 0.3), 372.0 if (scene[0] as Texture2D).get_width() > 300 else 250.0)
	else:
		page.hero(null, place(scene[1]), Color.WHITE if state != "done" else Color(0.78, 0.74, 0.68), Color.WHITE, 0.0)
	var mark: Color = MapView.STORY_BLUE if q.main else UiStyle.SELECTED_BORDER
	var who: NpcDefinition = NpcDefinition.by_id(q.handed_to() if state == "ready" else q.giver)
	var x: float = 27.0
	if who != null:
		page.medallion(small("npc_" + who.id), Vector2(x + 32, 60), 33, Color(mark, 0.75))
		page.say(who.display_name, Vector2(x + 80, 57), 25, UiStyle.TITLE, true)
		page.say_in(who.title + ("  ·  " + QuestDefinition.place_name(who.home) if not who.home.begins_with("encampment_") and not who.title.contains(QuestDefinition.place_name(who.home)) else ""), Vector2(x + 80, 79), 14, 330, UiStyle.TEXT_DIM)
	var words: String = q.journal
	if state == "" and who != null:
		words = "The story goes on with %s, %s." % [who.display_name, QuestDefinition.place_name(who.home)]
	page.para(words, Vector2(x, 130), 390, 19, PROSE, 6)
	var i: int = _shown(q)
	var at_step: bool = i < q.objectives.size()
	if state == "done" and not at_step:
		return
	var need: int = int(q.objectives[i].get("count", 1)) if at_step else 1
	var done: bool = at_step and (state != "active" or log.have(q, i) >= need)
	page.say("DONE" if done else "NOW", Vector2(x, 306), 13, UiStyle.GOOD if done else mark)
	page.say_in(QuestDefinition.line(q.objectives[i]) if at_step else _now(q), Vector2(x, 336), 24, 420, UiStyle.TITLE, true)
	if need > 1:
		page.bar(Rect2(x, 350, 300, 7), 1.0 if done else float(log.have(q, i)) / need, mark)
		page.say("%d of %d" % [need if done else log.have(q, i), need], Vector2(x + 312, 358), 15, UiStyle.TEXT)
