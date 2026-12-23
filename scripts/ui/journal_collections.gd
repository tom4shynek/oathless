class_name JournalCollections
extends BookPage
## The Collections half of the journal: first everything at once (how much is found, the set nearest to whole, the four
## kinds, what waits to be claimed), then a set of a kind: its entries as cards, the chosen one great above them, and
## what the whole set gives. `claim_wanted` = Claim was pressed.

signal claim_wanted(whose: CollectionSet)

const PAD: float = QuestJournal.PAD
const LEFT: float = QuestJournal.LEFT
const RX: float = QuestJournal.RX
const RW: float = QuestJournal.RW
const H: float = QuestJournal.H
## How each kind is lit: the round sign's picture, the great card's, the place out of focus behind, its tint, the light, the size of the portrait.
const LOOK: Dictionary = {
	"beasts": ["alpha_wolf", "alpha_wolf", "wolf_territory", Color(0.62, 0.64, 0.68), Color(0.75, 0.85, 1.0, 0.27), 404.0],
	"herbs": ["bloodroot", "white_blossom", "elder_oak", Color(0.55, 0.62, 0.46), Color(0.95, 1.0, 0.65, 0.26), 366.0],
	"treasures": ["ring_of_vitality", "forest_amulet", "forest_cave", Color(0.72, 0.47, 0.3), Color(1.0, 0.62, 0.3, 0.42), 346.0],
	"places": ["explorers_map", "", "hollow_giant", Color.WHITE, Color.WHITE, 0.0],
}

var collections: Collections
## Which looks of the wardrobe he has (null = none are shown as his).
var wardrobe: Wardrobe
## The set shown; null = everything at once.
var chosen: CollectionSet
var entry: int = 0
var _hero: BookPage


func _ready() -> void:
	_hero = leaf(Rect2(RX + 1, 127, RW - 2, 382), _paint_hero)


func setup(p_collections: Collections, p_wardrobe: Wardrobe = null) -> void:
	collections = p_collections
	wardrobe = p_wardrobe
	if wardrobe != null:
		wardrobe.changed.connect(refresh)
	collections.changed.connect(refresh)


func refresh() -> void:
	queue_redraw()
	if _hero != null:
		_hero.size.y = 382.0 if chosen != null else 298.0
		_hero.queue_redraw()


func open_overview() -> void:
	chosen = null
	_turn()


## Opens a set at the entry asked for, or at the first that is not done.
func open_set(s: CollectionSet, at: int = -1) -> void:
	chosen = s
	entry = at if at >= 0 else _next_in(s)
	_turn()


## The entry to go for: the first begun but not done, else the first not done, else the first.
func _next_in(s: CollectionSet) -> int:
	var first: int = -1
	for i: int in s.entries.size():
		if not collections.is_done(s.entries[i]):
			if collections.have(s.entries[i]["id"]) > 0:
				return i
			first = i if first < 0 else first
	return maxi(first, 0)


## A new page comes up softly.
func _turn() -> void:
	refresh()
	if _hero != null and is_inside_tree():
		_hero.modulate.a = 0.0
		create_tween().tween_property(_hero, "modulate:a", 1.0, 0.22)


func _paint() -> void:
	if collections == null:
		return
	if chosen == null:
		_overview()
	else:
		_kinds()
		_right()
	var all: Vector2i = collections.totals()
	if chosen != null:
		var foot: Rect2 = Rect2(PAD, H - 76, LEFT, 42)
		var on: bool = over(foot)
		say("All collections", Vector2(PAD, H - 56), 15, UiStyle.TITLE if on else UiStyle.TEXT_DIM)
		say("%d of %d" % [all.x, all.y], Vector2(PAD + LEFT, H - 56), 15, UiStyle.TEXT, false, 2)
		bar(Rect2(PAD, H - 44, LEFT, 7), float(all.x) / all.y)
		spot(foot, open_overview)


# ---------------------------------------------------------------- the left page

func _kinds() -> void:
	var i: int = 0
	for kind: String in CollectionSet.CATEGORIES:
		var c: Vector2 = Vector2(PAD + 40 + i * 93.3, 184)
		var r: Rect2 = Rect2(c - Vector2(34, 34), Vector2(68, 68))
		var on: bool = kind == chosen.category
		if on or over(r):
			glow(c, 58, Color(1.0, 0.75, 0.35, 0.3 if on else 0.16))
		draw_circle(c, 32, Color(0.24, 0.18, 0.11) if on else Color(0.1, 0.08, 0.06, 0.9), true, -1.0, true)
		thing(small(LOOK[kind][0]), c, 46)
		draw_arc(c, 32, 0, TAU, 64, Color(1, 1, 1, 0.1), 2.0, true)
		var t: Vector2i = collections.totals(kind)
		if t.x > 0:
			draw_arc(c, 32, -PI / 2, -PI / 2 + TAU * t.x / t.y, 64, Color(UiStyle.SELECTED_BORDER, 1.0 if on else 0.5), 2.0, true)
		if CollectionSet.of(kind).any(collections.waits):
			draw_circle(c + Vector2(24, -24), 5.0, UiStyle.SELECTED_BORDER, true, -1.0, true)
		spot(r, open_set.bind(CollectionSet.of(kind)[0]), tell_words(CollectionSet.CATEGORIES[kind][0], "%d of %d" % [t.x, t.y]))
		i += 1
	var sum: Vector2i = collections.totals(chosen.category)
	say(CollectionSet.CATEGORIES[chosen.category][0], Vector2(PAD, 252), 24, UiStyle.TITLE, true)
	say("%d of %d" % [sum.x, sum.y], Vector2(PAD + LEFT, 251), 16, UiStyle.TEXT_DIM, false, 2)
	var y: float = 268.0
	for s: CollectionSet in CollectionSet.of(chosen.category):
		_row(s, Rect2(PAD, y, LEFT, 84), s == chosen)
		y += 91.0


func _row(s: CollectionSet, r: Rect2, on: bool) -> void:
	var lit: bool = over(r)
	plate(r, Color(1, 0.85, 0.5, 0.09 if on else 0.045) if on or lit else Color(0, 0, 0, 0.16), Color(UiStyle.SELECTED_BORDER, 0.5 if on else 0.25) if on or lit else Color(1, 1, 1, 0.05))
	var whole: bool = collections.is_whole(s)
	say(s.display_name, r.position + Vector2(14, 28), 19, UiStyle.TITLE if on or whole else UiStyle.TEXT, true)
	if whole:
		seal(r.position + Vector2(r.size.x - 24, 22), 11)
		if collections.waits(s):
			say("Claim", r.position + Vector2(r.size.x - 42, 27), 16, UiStyle.SELECTED_BORDER, true, 2)
	else:
		say("%d / %d" % [collections.done_in(s), s.entries.size()], r.position + Vector2(r.size.x - 14, 27), 15, UiStyle.TEXT_DIM, false, 2)
	for i: int in s.entries.size():
		var e: Dictionary = s.entries[i]
		var done: bool = collections.is_done(e)
		if s.category == "places":
			pip(r.position + Vector2(24 + i * 26, 58), 8.0, done)
			continue
		var known: bool = collections.have(e["id"]) > 0
		var c: Vector2 = r.position + Vector2(34 + i * 50, 58)
		plate(Rect2(c - Vector2(21, 19), Vector2(42, 38)), Color(0.32, 0.27, 0.2, 0.6) if known else Color(0.2, 0.17, 0.13, 0.7), Color(UiStyle.SELECTED_BORDER, 0.4) if done else Color(1, 1, 1, 0.05), 5)
		thing(small(e["id"]), c, 34, known)
	spot(r, open_set.bind(s))


# ---------------------------------------------------------------- a set

func _right() -> void:
	var s: CollectionSet = chosen
	say(s.display_name, Vector2(RX, 74), 38, UiStyle.TITLE, true)
	say(s.line, Vector2(RX, 104), 18, Color(PROSE, 0.85), true)
	pips(Vector2(RX + RW, 62), s.entries.map(collections.is_done))
	say("%d of %d" % [collections.done_in(s), s.entries.size()], Vector2(RX + RW, 104), 16, UiStyle.TEXT_DIM, false, 2)
	plate(Rect2(RX, 126, RW, 384), INK_DARK, UiStyle.EDGE, 3, 8)
	var e: Dictionary = s.entries[entry]
	if collections.have(e["id"]) > 0:  # the slots lie under the great picture's page: only their spots are here
		for i: int in (e["slots"] as PackedStringArray).size():
			spot(Rect2(RX + 28 + i * 66, 412, 58, 58), Callable(), _tell_slot(e["slots"][i]))
	if s.category == "beasts":
		_looks_of(self, e["id"], Vector2(RX + 1, 127))
	cards(self, collections, s, entry, Rect2(RX, 524, RW, 168), func(i: int) -> void: open_set(s, i))
	var r: Rect2 = Rect2(RX, H - 134, RW, 98)
	var waits: bool = collections.waits(s)
	plate(r, Color(0.16, 0.115, 0.05, 0.55) if waits else Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.5 if waits else 0.22))
	say("FOR THE", r.position + Vector2(20, 45), 13, UiStyle.TEXT_DIM)
	say("WHOLE SET", r.position + Vector2(20, 64), 13, UiStyle.TEXT_DIM)
	reward(self, s, r.position + Vector2(126, 17))
	if waits:
		button(Rect2(r.end - Vector2(170, 73), Vector2(148, 48)), "Claim", func() -> void: claim_wanted.emit(s), true)
	elif collections.is_whole(s):
		seal(r.end - Vector2(34, 49), 13)
		say("Yours", r.end - Vector2(58, 42), 20, UiStyle.TITLE, true, 2)
	else:
		say("%d more to go" % (s.entries.size() - collections.done_in(s)), r.end - Vector2(20, 43), 17, UiStyle.CAPTION, true, 2)


## What a set gives: experience, the thing for the home, the bonus for good.
static func reward(page: BookPage, s: CollectionSet, at: Vector2) -> void:
	var things: Dictionary = {s.item: 1}
	var x: float = page.gifts(at, s.xp, things) - at.x + 2.0
	var item: ItemDefinition = ItemDefinition.by_id(s.item)
	page.say_in(item.display_name, at + Vector2(x, 29), 18, 138, UiStyle.TEXT, true)
	page.say("shines in your home", at + Vector2(x, 49), 14, UiStyle.TEXT_DIM)
	var c: Vector2 = at + Vector2(x + 162, 0)
	page.draw_line(c + Vector2(-14, 6), c + Vector2(-14, 58), UiStyle.RULE, 1.0)
	page.say_in(s.bonus_line(), c + Vector2(4, 29), 18, 604 - x - 166, UiStyle.GOOD, true)
	page.say("for good", c + Vector2(4, 49), 14, UiStyle.TEXT_DIM)


## The entries of a set side by side (more than six in two rows); `pick(i)` = one was clicked.
static func cards(page: BookPage, all: Collections, s: CollectionSet, on: int, room: Rect2, pick: Callable) -> void:
	var n: int = s.entries.size()
	if n > 6:
		var top: int = ceili(n / 2.0)
		for i: int in n:
			var row: int = 0 if i < top else 1
			var many: int = top if row == 0 else n - top
			var wide: float = (room.size.x - (many - 1) * 10.0) / many
			_low_card(page, all, s, i, i == on, Rect2(room.position + Vector2((i - row * top) * (wide + 10.0), row * 89.0), Vector2(wide, 79)), pick)
		return
	var w: float = (room.size.x - (n - 1) * 12.0) / n
	for i: int in n:
		var e: Dictionary = s.entries[i]
		var known: bool = all.have(e["id"]) > 0
		var t: Rect2 = Rect2(room.position.x + i * (w + 12.0), room.position.y, w, room.size.y)
		var lit: bool = pick.is_valid() and page.over(t)
		page.plate(t, Color(0.2, 0.165, 0.12, 0.95 if lit else 0.75) if known else Color(0.13, 0.11, 0.085, 0.95 if lit else 0.75),
			Color(UiStyle.SELECTED_BORDER, 0.95 if i == on else 0.55 if lit else 0.25 if known else 0.1))
		if s.category == "places":
			var f: Rect2 = Rect2(t.position + Vector2(8, 8), Vector2(w - 16, 104))
			if known:
				page.photo(place(e["id"]), f)
				page.draw_rect(f, Color(0.95, 0.84, 0.6, 0.25), false, 1.0)
			else:
				page.fog(f, hash(e["id"]))
				page.say("?", f.get_center() + Vector2(0, 14), 40, Color(UiStyle.CAPTION, 0.6), true, 1)
		else:
			page.glow(t.position + Vector2(w * 0.5, 62), 78, Color(0.95, 0.85, 0.65, 0.2 if known else 0.16))
			page.thing(small(e["id"]), t.position + Vector2(w * 0.5, 66), 112, known)
			if not known:
				page.say("?", t.position + Vector2(w * 0.5, 80), 38, Color(UiStyle.CAPTION, 0.75), true, 1)
		page.say_in(e["name"] if known else "Not found yet", t.position + Vector2(w * 0.5, 142), 18, w - 18, UiStyle.TITLE if i == on else UiStyle.TEXT if known else UiStyle.TEXT_DIM, true, 1)
		if all.is_done(e):
			page.seal(t.position + Vector2(w - 18, 18), 9)
		page.bar(Rect2(t.position + Vector2(20, 154), Vector2(w - 40, 5)), float(all.have(e["id"])) / e["need"])
		if pick.is_valid():
			page.spot(t, pick.bind(i))


static func _low_card(page: BookPage, all: Collections, s: CollectionSet, i: int, on: bool, t: Rect2, pick: Callable) -> void:
	var e: Dictionary = s.entries[i]
	var known: bool = all.have(e["id"]) > 0
	var lit: bool = pick.is_valid() and page.over(t)
	if known:
		page.photo(place(e["id"]), t)
		page.shade(Rect2(t.position + Vector2(0, 30), t.size - Vector2(0, 30)), Color(0.04, 0.03, 0.02, 0), Color(0.04, 0.03, 0.02, 0.92))
	else:
		page.fog(t, hash(e["id"]))
	page.draw_rect(t, Color(UiStyle.SELECTED_BORDER, 0.95 if on else 0.6 if lit else 0.25), false, 1.4)
	page.say_in(e["name"] if known else "Not found yet", t.position + Vector2(t.size.x * 0.5, 68), 16, t.size.x - 14, UiStyle.TITLE if on else UiStyle.TEXT if known else UiStyle.TEXT_DIM, true, 1)
	if known:
		page.seal(t.position + Vector2(t.size.x - 15, 15), 8)
	if pick.is_valid():
		page.spot(t, pick.bind(i))


func _paint_hero(page: BookPage) -> void:
	if collections == null:
		return
	if chosen == null:
		_hero_nearest(page)
		return
	var s: CollectionSet = chosen
	var e: Dictionary = s.entries[entry]
	var have: int = collections.have(e["id"])
	var known: bool = have > 0
	var look: Array = LOOK[s.category]
	if s.category == "places":
		if known:
			page.hero(null, place(e["id"]), Color.WHITE, Color.WHITE, 0.0)
		else:
			page.fog(Rect2(Vector2.ZERO, page.size), hash(e["id"]))
			page.shade(Rect2(0, 0, page.size.x * 0.6, page.size.y), INK_DARK, Color(INK_DARK, 0.0), true)
			page.say("?", Vector2(page.size.x - 262, 250), 170, Color(UiStyle.CAPTION, 0.4), true, 1)
	else:
		page.hero(portrait(e["id"]), soft(look[2]), look[3] if known else Color(0.3, 0.42, 0.46), look[4] if known else Color(0.62, 1.0, 0.93, 0.55), look[5], known)
	if s.category == "beasts":
		_looks_of(page, e["id"])
	var x: float = 27.0
	page.say_in(e["name"] if known else "Not found yet", Vector2(x, 57), 42, 400, UiStyle.TITLE if known else UiStyle.TEXT_DIM, true)
	page.say(e["where"], Vector2(x, 85), 15, UiStyle.TEXT_DIM)
	page.para(e["words"] if known else e["hint"], Vector2(x, 121), 336, 19, PROSE, 4)
	page.say(e["counted"], Vector2(x, 217), 13, UiStyle.TEXT_DIM)
	if collections.is_done(e):
		page.seal(Vector2(x + 290, 211), 9)
		if int(e["need"]) > 1:
			page.say("%d of %d" % [have, e["need"]], Vector2(x + 270, 217), 16, UiStyle.TEXT, false, 2)
	else:
		page.say("%d of %d" % [have, e["need"]], Vector2(x + 300, 217), 16, UiStyle.TEXT, false, 2)
	page.bar(Rect2(x, 227, 300, 8), float(have) / e["need"])
	var slots: PackedStringArray = e["slots"]
	if slots.is_empty():
		return
	page.say(e["head"], Vector2(x, 273), 13, UiStyle.TEXT_DIM)
	for i: int in slots.size():
		var r: Rect2 = Rect2(x + i * 66, 285, 58, 58)
		if known:
			page.slot(r, _slot_picture(slots[i]))
		else:
			page.blank(r)


## Bottom right of a creature: the looks that so many of its kind bring, and which of them he has.
## Painted on the great picture's page; the page under it, which has the mouse, only keeps the spots (`spots_at` = where that picture is).
func _looks_of(page: BookPage, enemy: String, spots_at: Vector2 = Vector2.INF) -> void:
	var all: Array[CosmeticDefinition] = CosmeticFinds.in_turn(CosmeticDefinition.from("fell", enemy))
	if all.is_empty() or wardrobe == null:
		return
	var wide: float = maxf(all.size() * 66.0 + 18.0, 214.0)
	var r: Rect2 = Rect2(RW - 2.0 - wide - 16.0, 234, wide, 134)
	if spots_at == Vector2.INF:
		page.plate(r, Color(0.05, 0.045, 0.04, 0.88), Color(UiStyle.SELECTED_BORDER, 0.35))
		page.say("LOOKS FOR THE FELLED", r.position + Vector2(13, 25), 13, UiStyle.SELECTED_BORDER)
		page.say(str(wardrobe.felled_for(all[0])), r.position + Vector2(wide - 13, 25), 15, UiStyle.TEXT, false, 2)
	for i: int in all.size():
		var mine: bool = wardrobe.has(all[i].id)
		var at: Rect2 = Rect2(r.position + Vector2(13 + i * 66, 38), Vector2(58, 58))
		if spots_at != Vector2.INF:
			spot(Rect2(spots_at + at.position, at.size), Callable(), tell_look(all[i], mine, "Yours – in the Cosmetics" if mine else ""))
			continue
		page.look(at, all[i], mine, "Yours – in the Cosmetics" if mine else "")
		if mine:
			page.seal(at.position + Vector2(54, 4), 7)
		page.say(str(int(all[i].number)), Vector2(at.get_center().x, at.end.y + 21), 15, UiStyle.TITLE if mine else UiStyle.TEXT_DIM, false, 1)


static func _slot_picture(what: String) -> Texture2D:
	var id: String = what.get_slice(":", 1)
	match what.get_slice(":", 0):
		"npc":
			return small("npc_" + id)
		"creature", "chest":
			return small(id)
	return icon(id)


func _tell_slot(what: String) -> Callable:
	var id: String = what.get_slice(":", 1)
	match what.get_slice(":", 0):
		"item":
			return tell_item(id)
		"creature":
			return tell_words((load("res://data/enemies/%s.tres" % id) as EnemyDefinition).display_name, "Creature")
		"chest":
			return tell_words(ChestDefinition.load_all()[id].display_name, "Chest")
		"npc":
			return tell_words(NpcDefinition.by_id(id).display_name, NpcDefinition.by_id(id).title)
	return tell_words(what.get_slice(":", 2), "")


# ---------------------------------------------------------------- everything at once

func _overview() -> void:
	var all: Vector2i = collections.totals()
	var c: Vector2 = Vector2(PAD + LEFT * 0.5, 268)
	glow(c, 170, Color(1.0, 0.7, 0.3, 0.16))
	draw_arc(c, 92, 0, TAU, 96, Color(0, 0, 0, 0.45), 9.0, true)
	if all.x > 0:
		draw_arc(c, 92, -PI / 2, -PI / 2 + TAU * all.x / all.y, 96, UiStyle.SELECTED_BORDER, 5.0, true)
	for i: int in 24:
		var d: Vector2 = Vector2.from_angle(TAU * i / 24)
		draw_line(c + d * 78, c + d * (72 if i % 6 == 0 else 75), UiStyle.TICK, 1.5, true)
	say(str(all.x), c + Vector2(0, 14), 60, UiStyle.TITLE, true, 1)
	say("of %d found" % all.y, c + Vector2(0, 40), 16, UiStyle.TEXT_DIM, false, 1)
	var near: Array[CollectionSet] = collections.nearest()
	var fresh: bool = near.is_empty() or collections.progress(near[0]) == 0.0
	say("EVERY SET IS WHOLE" if near.is_empty() else "WHERE TO BEGIN" if fresh else "ALMOST WHOLE", Vector2(PAD, 422), 13, UiStyle.TEXT_DIM)
	for i: int in mini(4, near.size()):
		_row(near[i], Rect2(PAD, 434 + i * 91, LEFT, 84), i == 0)
	say("Collections", Vector2(RX, 74), 38, UiStyle.TITLE, true)
	say("Everything the Wildwood has shown you so far.", Vector2(RX, 104), 18, Color(PROSE, 0.85), true)
	var sets: Array[CollectionSet] = CollectionSet.load_all()
	say("%d of %d sets whole" % [sets.filter(collections.is_whole).size(), sets.size()], Vector2(RX + RW, 104), 16, UiStyle.TEXT_DIM, false, 2)
	plate(Rect2(RX, 126, RW, 300), INK_DARK, UiStyle.EDGE, 3, 8)
	if not near.is_empty():
		spot(Rect2(RX, 126, RW, 300), open_set.bind(near[0]))
	var w: float = (RW - 36) / 4.0
	var k: int = 0
	for kind: String in CollectionSet.CATEGORIES:
		_kind_card(kind, Rect2(RX + k * (w + 12), 440, w, 252))
		k += 1
	var r: Rect2 = Rect2(RX, H - 134, RW, 98)
	var waiting: Array[CollectionSet] = collections.waiting()
	if waiting.is_empty():
		_bonuses(r)
		return
	var ready: CollectionSet = waiting[0]
	plate(r, Color(0.16, 0.115, 0.05, 0.55), Color(UiStyle.SELECTED_BORDER, 0.5))
	seal(r.position + Vector2(40, 49), 15)
	say("READY TO CLAIM" if waiting.size() == 1 else "READY TO CLAIM  ·  1 OF %d" % waiting.size(), r.position + Vector2(74, 40), 13, UiStyle.TEXT_DIM)
	say(ready.display_name, r.position + Vector2(74, 68), 25, UiStyle.TITLE, true)
	for i: int in mini(5, ready.entries.size()):
		var q: Rect2 = Rect2(r.position + Vector2(334 + i * 74, 16), Vector2(66, 66))
		plate(q, Color(0.2, 0.165, 0.12, 0.85), Color(UiStyle.SELECTED_BORDER, 0.35))
		if ready.category == "places":
			photo(place(ready.entries[i]["id"]), q.grow(-4))
		else:
			thing(small(ready.entries[i]["id"]), q.get_center(), 54)
	button(Rect2(r.end - Vector2(170, 73), Vector2(148, 48)), "Claim", func() -> void: claim_wanted.emit(ready), true)


## The set nearest to whole, great.
func _hero_nearest(page: BookPage) -> void:
	var near: Array[CollectionSet] = collections.nearest()
	if near.is_empty():
		page.hero(null, place("ancient_grove"), Color.WHITE, Color.WHITE, 0.0)
		page.say("The whole Wildwood", Vector2(27, 82), 42, UiStyle.TITLE, true)
		page.para("There is nothing left in it that you have not met, picked, held or walked through.", Vector2(27, 118), 336, 19)
		return
	var s: CollectionSet = near[0]
	var at: int = _next_in(s)
	var e: Dictionary = s.entries[at]
	var have: int = collections.have(e["id"])
	var look: Array = LOOK[s.category]
	if s.category == "places":
		var shown: Array[Dictionary] = s.entries.filter(func(x: Dictionary) -> bool: return collections.have(x["id"]) > 0)
		page.hero(null, place(shown[-1]["id"] if not shown.is_empty() else look[2]), Color.WHITE, Color.WHITE, 0.0)
	else:
		page.hero(portrait(e["id"]), soft(look[2]), look[3], look[4], look[5] * 0.77, have > 0)
	var x: float = 27.0
	var missing: int = s.entries.size() - collections.done_in(s)
	page.say("CLOSEST TO WHOLE" if collections.progress(s) > 0.0 else "BEGIN HERE", Vector2(x, 37), 13, UiStyle.SELECTED_BORDER)
	page.say(s.display_name, Vector2(x, 81), 42, UiStyle.TITLE, true)
	var words: String = s.line
	if collections.progress(s) > 0.0:
		words = "%d of its %d are still missing." % [missing, s.entries.size()] if missing > 1 else "Only one is missing: %s." % e["name"] if have > 0 else "Only one is missing, and you have not found it yet."
	page.say(words, Vector2(x, 111), 19, PROSE, true)
	for i: int in mini(6, s.entries.size()):
		var one: Dictionary = s.entries[i]
		var r: Rect2 = Rect2(x + i * 74, 135, 66, 66)
		var known: bool = collections.have(one["id"]) > 0
		page.plate(r, Color(0.2, 0.165, 0.12, 0.85), Color(UiStyle.SELECTED_BORDER, 0.45 if collections.is_done(one) else 0.15))
		if s.category != "places":
			page.thing(small(one["id"]), r.get_center(), 54, known)
		elif known:
			page.photo(place(one["id"]), r.grow(-4))
		else:
			page.blank(r)
		if collections.is_done(one):
			page.seal(r.position + Vector2(62, 5), 7)
	page.say("%s  ·  %s" % [(e["name"] as String).to_upper() if have > 0 else "NOT FOUND YET", e["counted"]], Vector2(x, 245), 13, UiStyle.TEXT_DIM)
	page.say("%d of %d" % [have, e["need"]], Vector2(x + 362, 245), 16, UiStyle.TEXT, false, 2)
	page.bar(Rect2(x, 255, 362, 8), float(have) / e["need"])


## One of the four kinds, on a tall card.
func _kind_card(kind: String, r: Rect2) -> void:
	var look: Array = LOOK[kind]
	var on: bool = over(r)
	plate(r, Color(0.06, 0.05, 0.04), Color(UiStyle.SELECTED_BORDER, 0.7 if on else 0.25), 7, 6)
	var f: Rect2 = Rect2(r.position + Vector2(1, 1), Vector2(r.size.x - 2, 176))
	var c: Vector2 = f.get_center() + Vector2(0, 2)
	if kind == "places":
		photo(place(look[2]), f, Color(1.12, 1.12, 1.12) if on else Color.WHITE)
	else:
		photo(soft(look[2]), f, look[3])
		glow(c, 108, Color(look[4], (look[4] as Color).a + (0.12 if on else 0.0)))
		thing(portrait(look[1]), c, 164)
	shade(Rect2(f.position + Vector2(0, 96), Vector2(f.size.x, 80)), Color(0.06, 0.05, 0.04, 0), Color(0.06, 0.05, 0.04, 1))
	var t: Vector2i = collections.totals(kind)
	say(CollectionSet.CATEGORIES[kind][0], Vector2(r.get_center().x, r.position.y + 200), 23, UiStyle.TITLE, true, 1)
	say("%d of %d" % [t.x, t.y], Vector2(r.get_center().x, r.position.y + 222), 15, UiStyle.TEXT_DIM, false, 1)
	bar(Rect2(r.position + Vector2(20, 234), Vector2(r.size.x - 40, 5)), float(t.x) / t.y)
	spot(r, open_set.bind(CollectionSet.of(kind)[0]))


## Nothing waits: what the sets claimed so far give for good.
func _bonuses(r: Rect2) -> void:
	plate(r, Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.22))
	if collections.taken.is_empty():
		say("A whole set gives experience, a thing for your home and a bonus for good. It waits here until you claim it.", r.get_center() + Vector2(0, 7), 18, UiStyle.TEXT_DIM, true, 1)
		return
	say("YOURS", r.position + Vector2(20, 45), 13, UiStyle.TEXT_DIM)
	say("FOR GOOD", r.position + Vector2(20, 64), 13, UiStyle.TEXT_DIM)
	var lines: PackedStringArray = []
	for id: String in collections.taken:
		lines.append(CollectionSet.by_id(id).bonus_line())
	para("   ·   ".join(lines), r.position + Vector2(126, 44 if lines.size() < 5 else 32), RW - 150, 18 if lines.size() < 9 else 15, UiStyle.GOOD, 3)
