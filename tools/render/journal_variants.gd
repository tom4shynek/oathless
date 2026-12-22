extends RefCounted
## PROPOSALS, not in the game: three other ways the quest half of the journal could look, on the real screen with real quests:
##   Godot --path . --always-on-top --resolution 1920x1080 -- --shots=/abs/dir --only=journal_variants
## (the page in the game = JournalQuests)

const W: float = 1640.0
const H: float = 940.0
const GOLD: Color = UiStyle.SELECTED_BORDER
const BLUE: Color = MapView.STORY_BLUE

var s: Showcase
var log: QuestLog
var pages: JournalQuests  # only asked what a quest is about
var layer: CanvasLayer
var book: BookPage


func run(p_show: Showcase) -> void:
	s = p_show
	log = s.main.quests.log
	pages = JournalQuests.new()
	pages.log = log
	s.main.explored.reveal_all()
	log.quests["edric_moonfang"]["steps"] = [1, 1, 0]
	for one: Array in [["variant_B_map", _map, "story_furnace"], ["variant_B_map_side", _map, "maud_sheep"], ["variant_C_board", _board, ""], ["variant_D_scene", _scene, "edric_moonfang"], ["variant_D_scene_story", _scene, "story_chief"]]:
		_open()
		(one[1] as Callable).call(QuestDefinition.by_id(one[2]))
		await ShowcaseJournal._wait(s, 0.8)
		await s._save(one[0])
		layer.queue_free()
	pages.free()


func _open() -> void:
	layer = CanvasLayer.new()
	layer.layer = 80
	s.main.add_child(layer)
	var dim: ColorRect = ColorRect.new()
	dim.color = Color(0, 0, 0, 0.62)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(dim)
	var panel: WoodPanel = WoodPanel.make(0)
	panel.custom_minimum_size = Vector2(W, H)
	panel.position = (Vector2(1920, 1080) - Vector2(W, H)) * 0.5
	layer.add_child(panel)
	book = BookPage.new()
	book.custom_minimum_size = Vector2(W, H)
	panel.add_child(book)


func _mark(q: QuestDefinition) -> Color:
	return BLUE if q.main else GOLD


func _under_way() -> Array[QuestDefinition]:
	var out: Array[QuestDefinition] = []
	for state: String in ["ready", "active"]:
		for id: String in log.quests:
			if log.state(id) == state:
				out.append(QuestDefinition.by_id(id))
	return out


func _halves(p: BookPage, at: Vector2) -> void:
	for i: int in 2:
		var r: Rect2 = Rect2(at + Vector2(i * 158, 0), Vector2(150, 36))
		p.plate(r, Color(0.36, 0.28, 0.16, 0.98) if i == 0 else Color(0.16, 0.13, 0.1, 0.9), Color(GOLD, 0.55) if i == 0 else Color(0.95, 0.84, 0.6, 0.2))
		p.say(QuestJournal.HALVES[i], r.get_center() + Vector2(0, 6), 18, UiStyle.TITLE if i == 0 else UiStyle.TEXT_DIM, true, 1)


## Who asks, with the face.
func _giver(p: BookPage, q: QuestDefinition, at: Vector2, r: float) -> void:
	var who: NpcDefinition = NpcDefinition.by_id(q.handed_to() if log.state(q.id) == "ready" else q.giver)
	p.medallion(BookPage.small("npc_" + who.id), at + Vector2(r, 0), r, Color(_mark(q), 0.75))
	p.say(who.display_name, at + Vector2(r * 2 + 16, -2), 25, UiStyle.TITLE, true)
	p.say_in(who.title, at + Vector2(r * 2 + 16, 20), 15, 330, UiStyle.TEXT_DIM)


## The steps one under another on a line, each with its diamond: done, now, later.
func _trail(p: BookPage, q: QuestDefinition, at: Vector2, width: float, gap: float) -> float:
	var mark: Color = _mark(q)
	var full: Array = []
	for i: int in q.objectives.size():
		full.append(log.have(q, i) >= int(q.objectives[i].get("count", 1)))
	var cards: Array[Dictionary] = pages._cards_of(q, full)
	p.draw_line(at + Vector2(12, 0), at + Vector2(12, (cards.size() - 1) * gap), Color(mark, 0.35), 2.0)
	for i: int in cards.size():
		var c: Dictionary = cards[i]
		var y: float = at.y + i * gap
		if c["done"]:
			p.seal(Vector2(at.x + 12, y), 11)
		else:
			if c["now"]:
				p.glow(Vector2(at.x + 12, y), 26, Color(mark, 0.5))
			p.pip(Vector2(at.x + 12, y), 10, c["now"], mark)
		var frame: Rect2 = Rect2(at.x + 40, y - 26, 52, 52)
		if c["known"]:
			p.slot(frame, null if c.get("wide", false) else c["picture"], Color(mark, 0.6 if c["now"] else 0.22))
			if c.get("wide", false):
				p.photo(c["picture"], frame.grow(-3))
		else:
			p.blank(frame, 22)
		var many: bool = c["need"] > 1 and c["known"]
		p.say_in(c["words"] if c["known"] else "Not known yet", Vector2(at.x + 108, y + (0 if many else 7)), 20, width - 180, Color(UiStyle.GOOD, 0.85) if c["done"] else UiStyle.TITLE if c["now"] else Color(UiStyle.TEXT_DIM, 0.8), true)
		if many:
			p.bar(Rect2(at.x + 108, y + 12, width - 180, 6), float(c["have"]) / c["need"], mark)
			p.say("%d / %d" % [c["have"], c["need"]], Vector2(at.x + width, y + 18), 16, UiStyle.TEXT, false, 2)
	return at.y + cards.size() * gap


func _things(q: QuestDefinition) -> Dictionary:
	var t: Dictionary = {}
	if q.coins > 0:
		t["coin"] = q.coins
	t.merge(q.items)
	return t


# ---------------------------------------------------------------- B: a table with a map

func _map(q: QuestDefinition) -> void:
	var r: Rect2 = Rect2(24, 24, 1050, H - 48)
	log.tracked.assign([q.id, "ingrith_rubbings", "edric_moonfang"])
	var view: MapView = MapView.new()
	view.follow = false
	view.show_labels = true
	view.icon_scale = 1.25
	view.position = r.position
	view.size = r.size
	book.add_child(view)
	view.setup(s.world, s.player, s.main.world_map.camps if "camps" in s.main.world_map else s.main.enemies, s.main.explored)
	MapLook.apply(view, MapLook.DEFAULT)
	view.look = view.look.duplicate()
	view.look["minor_at"] = 0.0  # only what the quests are about
	view.modulate = Color(0.86, 0.83, 0.78)
	view.quest_pins = s.main.world_map.view.quest_pins
	view.view_size = 330.0
	view.view_center = s.main.quests.where(q) + Vector2(0, 20)
	book.leaf(r, func(p: BookPage) -> void:
		var ink: Color = Color(0.06, 0.047, 0.035)
		p.shade(Rect2(0, 0, r.size.x, 150), Color(ink, 0.95), Color(ink, 0.0))
		p.shade(Rect2(0, r.size.y - 230, r.size.x, 230), Color(ink, 0.0), Color(ink, 0.97))
		p.shade(Rect2(r.size.x - 120, 0, 120, r.size.y), Color(ink, 0.0), Color(ink, 0.6), true)
		p.say("Journal", Vector2(24, 56), 40, UiStyle.TITLE, true)
		_halves(p, Vector2(170, 26))
		p.say("Quests done", Vector2(r.size.x - 178, 50), 15, UiStyle.TEXT_DIM)
		p.say("%d of %d" % [pages.ids_in(2).size(), QuestDefinition.load_all().size()], Vector2(r.size.x - 24, 50), 15, UiStyle.TEXT, false, 2)
		p.bar(Rect2(r.size.x - 178, 60, 154, 6), float(pages.ids_in(2).size()) / QuestDefinition.load_all().size())
		var all: Array[QuestDefinition] = _under_way()
		var gap: float = 10.0
		var w: float = (r.size.x - 48 - (all.size() - 1) * gap) / all.size()
		for i: int in all.size():
			var o: QuestDefinition = all[i]
			var ready: bool = log.state(o.id) == "ready"
			var on: bool = o == q
			var t: Rect2 = Rect2(24 + i * (w + gap), r.size.y - 158, w, 134)
			p.plate(t, Color(0.17, 0.135, 0.09, 0.97) if on else Color(0.085, 0.068, 0.05, 0.93), Color(_mark(o), 0.95 if on else 0.6 if ready else 0.22))
			p.medallion(BookPage.small("npc_" + (o.handed_to() if ready else o.giver)), Vector2(t.get_center().x, t.position.y + 4), 31, Color(_mark(o), 0.9 if on else 0.5))
			p.para(o.display_name, Vector2(t.position.x + 6, t.position.y + 60), w - 12, 18, UiStyle.TITLE if on else UiStyle.TEXT, 2, true)
			p.para("Hand in" if ready else o.area, Vector2(t.position.x + 4, t.position.y + 116), w - 8, 13, GOLD if ready else UiStyle.TEXT_DIM, 1, true, false)
		p.draw_rect(Rect2(Vector2.ZERO, r.size), Color(0.95, 0.84, 0.6, 0.25), false, 1.0)
	)
	book._brush = func(p: BookPage) -> void:
		var x: float = 1110.0
		var w: float = W - x - 36.0
		p.say(("MAIN STORY  ·  " + q.area.to_upper()) if q.main else "SIDE QUEST  ·  " + q.area.to_upper(), Vector2(x, 60), 14, Color(_mark(q), 0.95))
		p.say("Level %d" % q.level, Vector2(x + w, 60), 15, UiStyle.TEXT_DIM, false, 2)
		p.say_in(q.display_name, Vector2(x, 108), 42, w, UiStyle.TITLE, true)
		p.line(Vector2(x, 134), w)
		_giver(p, q, Vector2(x, 188), 34)
		p.para(q.journal, Vector2(x, 256), w, 20, BookPage.PROSE, 6)
		p.say("THE WAY", Vector2(x, 424), 13, UiStyle.TEXT_DIM)
		_trail(p, q, Vector2(x, 466), w, 74)
		p.line(Vector2(x, H - 202), w)
		p.say("REWARD", Vector2(x, H - 172), 13, UiStyle.TEXT_DIM)
		p.gifts(Vector2(x, H - 160), q.xp, _things(q), 58)
		p.button(Rect2(x, H - 80, w * 0.5 - 6, 48), "Stop tracking", func() -> void: pass)
		p.button(Rect2(x + w * 0.5 + 6, H - 80, w * 0.5 - 6, 48), "Open the map", func() -> void: pass)


# ---------------------------------------------------------------- C: everything at once

func _board(_q: QuestDefinition) -> void:
	var story: QuestDefinition = QuestDefinition.by_id("story_furnace")
	var chain: Array[QuestDefinition] = [QuestDefinition.by_id("story_iron")]
	while true:
		var next: QuestDefinition = null
		for o: QuestDefinition in QuestDefinition.load_all().values():
			if o.main and o.after == chain[-1].id:
				next = o
		if next == null or chain.has(next):
			break
		chain.append(next)
	var b: Rect2 = Rect2(36, 104, W - 72, 372)
	book.leaf(b, func(p: BookPage) -> void:
		var scene: Array = pages._scene(story)
		p.draw_rect(Rect2(Vector2.ZERO, b.size), BookPage.INK_DARK)
		var wide: float = 980.0
		p.photo(BookPage.place(scene[1]), Rect2(b.size.x - wide, 0, wide, b.size.y))
		p.shade(Rect2(b.size.x - wide - 1, 0, 560, b.size.y), BookPage.INK_DARK, Color(BookPage.INK_DARK, 0.0), true)
		p.shade(Rect2(0, b.size.y - 170, b.size.x, 170), Color(BookPage.INK_DARK, 0.0), Color(BookPage.INK_DARK, 0.96))
		p.say("MAIN STORY  ·  CHAPTER I  ·  ASHES AND IRON", Vector2(28, 42), 14, BLUE)
		p.say(story.display_name, Vector2(28, 92), 46, UiStyle.TITLE, true)
		p.para(story.journal, Vector2(28, 126), 560, 19, BookPage.PROSE, 4)
		var i: int = log.current_step(story)
		p.say("NOW", Vector2(28, 226), 13, BLUE)
		p.say_in(pages._line(story, i), Vector2(70, 228), 22, 520, UiStyle.TITLE, true)
		var n: int = chain.size()
		var step: float = (b.size.x - 120) / (n - 1)
		var at: int = chain.find(story)
		p.draw_line(Vector2(60, 296), Vector2(60 + step * (n - 1), 296), Color(1, 1, 1, 0.16), 2.0)
		p.draw_line(Vector2(60, 296), Vector2(60 + step * at, 296), Color(BLUE, 0.9), 3.0)
		for k: int in n:
			var c: Vector2 = Vector2(60 + step * k, 296)
			if k <= at:
				if k == at:
					p.glow(c, 58, Color(BLUE, 0.55))
				p.medallion(BookPage.small("npc_" + chain[k].giver), c, 30 if k == at else 23, Color(BLUE, 1.0 if k == at else 0.6))
				if k < at:
					p.seal(c + Vector2(17, 17), 8)
				p.say_in(chain[k].display_name, c + Vector2(0, 54), 16, step - 8, UiStyle.TITLE if k == at else UiStyle.TEXT_DIM, true, 1)
			else:
				p.draw_circle(c, 17, Color(0.07, 0.058, 0.045), true, -1.0, true)
				p.draw_arc(c, 17, 0, TAU, 40, Color(BLUE, 0.3), 1.4, true)
				p.say("?", c + Vector2(0, 7), 19, Color(UiStyle.CAPTION, 0.5), true, 1)
		p.draw_rect(Rect2(Vector2.ZERO, b.size), Color(BLUE, 0.45), false, 1.0))
	var side: Array[QuestDefinition] = _under_way().filter(func(o: QuestDefinition) -> bool: return not o.main)
	book._brush = func(p: BookPage) -> void:
		p.say("Journal", Vector2(36, 72), 42, UiStyle.TITLE, true)
		_halves(p, Vector2(196, 40))
		var done: int = pages.ids_in(2).size()
		var all: int = QuestDefinition.load_all().size()
		p.say("Quests done", Vector2(W - 296, 56), 15, UiStyle.TEXT_DIM)
		p.say("%d of %d" % [done, all], Vector2(W - 36, 56), 15, UiStyle.TEXT, false, 2)
		p.bar(Rect2(W - 296, 68, 260, 7), float(done) / all)
		p.say("Asked of you", Vector2(36, 520), 26, UiStyle.TITLE, true)
		p.say("%d under way" % side.size(), Vector2(206, 519), 15, UiStyle.TEXT_DIM)
		p.say("Done  %d" % done, Vector2(W - 36, 519), 17, UiStyle.TEXT_DIM, true, 2)
		var gap: float = 16.0
		var slots: int = maxi(side.size(), 4)
		var w: float = (W - 72 - (slots - 1) * gap) / slots
		for k: int in side.size():
			_tile(p, side[k], Rect2(36 + k * (w + gap), 540, w, H - 540 - 32))


func _tile(p: BookPage, q: QuestDefinition, r: Rect2) -> void:
	var ready: bool = log.state(q.id) == "ready"
	if ready:
		p.glow(r.get_center(), r.size.x * 0.8, Color(1.0, 0.72, 0.3, 0.2))
	p.plate(r, Color(0.12, 0.095, 0.07, 0.98), Color(GOLD, 0.95 if ready else 0.28), 7, 8)
	var f: Rect2 = Rect2(r.position + Vector2(1, 1), Vector2(r.size.x - 2, 172))
	var scene: Array = pages._scene(q)
	p.photo(BookPage.place(scene[1]) if scene[0] == null else BookPage.soft(scene[1]), f)
	if scene[0] != null:
		p.glow(f.get_center() + Vector2(r.size.x * 0.16, 0), 120, Color(0.8, 0.86, 1.0, 0.25))
		p.thing(scene[0], f.get_center() + Vector2(r.size.x * 0.16, 4), 168)
	p.shade(Rect2(f.position + Vector2(0, 80), Vector2(f.size.x, 93)), Color(0.12, 0.095, 0.07, 0), Color(0.12, 0.095, 0.07, 1))
	p.medallion(BookPage.small("npc_" + (q.handed_to() if ready else q.giver)), r.position + Vector2(52, 160), 33, Color(GOLD, 0.8))
	p.say_in(q.display_name, r.position + Vector2(98, 166), 26, r.size.x - 112, UiStyle.TITLE, true)
	p.say("%s  ·  Level %d" % [q.area, q.level], r.position + Vector2(98, 188), 14, UiStyle.TEXT_DIM)
	var x: float = r.position.x + 20
	var i: int = log.current_step(q)
	p.say_in(pages._now(q), Vector2(x, r.position.y + 232), 19, r.size.x - 40, GOLD if ready else UiStyle.TEXT, true)
	var need: int = int(q.objectives[i].get("count", 1)) if i < q.objectives.size() else 1
	p.bar(Rect2(x, r.position.y + 246, r.size.x - 40, 6), 1.0 if ready else float(log.have(q, i)) / need)
	p.gifts(Vector2(x, r.end.y - 72), q.xp, _things(q), 52)
	if ready:
		p.seal(Vector2(r.end.x - 24, r.position.y + 24), 12)


# ---------------------------------------------------------------- D: the whole book is the scene

func _scene(q: QuestDefinition) -> void:
	var scene: Array = pages._scene(q)
	var r: Rect2 = Rect2(1, 1, W - 2, H - 2)
	book.leaf(r, func(p: BookPage) -> void:
		var ink: Color = BookPage.INK_DARK
		var all: Rect2 = Rect2(Vector2.ZERO, r.size)
		p.photo(BookPage.soft(scene[1]) if scene[0] != null else BookPage.place(scene[1]), all, Color(0.8, 0.8, 0.8) if scene[0] != null else Color.WHITE)
		if scene[0] != null:
			var c: Vector2 = Vector2(r.size.x - 440, 410)
			p.glow(c, 620, Color(0.8, 0.86, 1.0, 0.3) if not q.main else Color(0.55, 0.78, 1.0, 0.3))
			p.draw_set_transform(c + Vector2(0, 280), 0.0, Vector2(1.0, 0.16))
			p.glow(Vector2.ZERO, 430, Color(0, 0, 0, 1.0))
			p.draw_set_transform(Vector2.ZERO)
			p.thing(scene[0], c, 740)
		p.shade(Rect2(0, 0, 1060, r.size.y), Color(ink, 0.97), Color(ink, 0.0), true)
		p.shade(Rect2(0, 0, r.size.x, 130), Color(ink, 0.8), Color(ink, 0.0))
		p.shade(Rect2(0, r.size.y - 300, r.size.x, 300), Color(ink, 0.0), Color(ink, 0.98))
		p.say("Journal", Vector2(48, 66), 34, UiStyle.TITLE, true)
		_halves(p, Vector2(178, 40))
		p.say("%s  ·  Level %d" % [("MAIN STORY  ·  " if q.main else "SIDE QUEST  ·  ") + q.area.to_upper(), q.level], Vector2(48, 152), 15, Color(_mark(q), 0.95))
		p.say_in(q.display_name, Vector2(48, 220), 66, 860, UiStyle.TITLE, true)
		_giver(p, q, Vector2(48, 280), 32)
		p.para(q.journal, Vector2(48, 348), 560, 21, BookPage.PROSE, 5)
		_trail(p, q, Vector2(48, 508), 560, minf(68.0, 220.0 / maxf(q.objectives.size() - 1, 1)))
		var gifts: Dictionary = _things(q)
		var gw: float = 108.0 + gifts.size() * 74.0
		p.say("REWARD", Vector2(r.size.x - 48 - gw, 672), 13, UiStyle.TEXT_DIM)
		p.gifts(Vector2(r.size.x - 48 - gw, 684), q.xp, gifts)
		var list: Array[QuestDefinition] = _under_way()
		var gap: float = 12.0
		var w: float = (r.size.x - 96 - 330 - (list.size() - 1) * gap) / list.size()
		for i: int in list.size():
			var o: QuestDefinition = list[i]
			var on: bool = o == q
			var t: Rect2 = Rect2(48 + i * (w + gap), r.size.y - 136, w, 98)
			var ready: bool = log.state(o.id) == "ready"
			p.photo(BookPage.place(pages._scene(o)[1]), t, Color.WHITE if on else Color(0.5, 0.48, 0.45))
			p.shade(Rect2(t.position + Vector2(0, 30), Vector2(w, 68)), Color(ink, 0), Color(ink, 0.95))
			p.draw_rect(t, Color(_mark(o), 1.0 if on else 0.75 if ready else 0.3), false, 2.0 if on else 1.0)
			p.medallion(BookPage.small("npc_" + (o.handed_to() if ready else o.giver)), t.position + Vector2(24, 24), 17, Color(_mark(o), 0.7))
			p.para(o.display_name, t.position + Vector2(8, 72 if o.display_name.length() < 17 else 62), w - 16, 16, UiStyle.TITLE if on else UiStyle.TEXT, 2)
			if ready:
				p.seal(Vector2(t.end.x - 16, t.position.y + 16), 9)
		p.button(Rect2(r.size.x - 356, r.size.y - 136, 308, 44), "Show on map", func() -> void: pass)
		p.button(Rect2(r.size.x - 356, r.size.y - 82, 308, 44), "Track", func() -> void: pass))
