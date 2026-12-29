extends "res://tools/render/ui_cards/card.gd"
## The journal's third half, Cosmetics: the looks by theme. A = the sister of Collections, B = an album of figures,
## C = one great figure with a thread of light to every piece. What he has not is a dark shape, on the figure too.

const PAD: float = QuestJournal.PAD
const LEFT: float = QuestJournal.LEFT
const RX: float = QuestJournal.RX
const RW: float = QuestJournal.RW
## Theme -> the place behind it.
const PLACE: Dictionary = {
	"Ghost Stag": "ancient_grove", "Moon Wolf": "moonfang_den", "Verdant King": "heron_water", "Blight Thorn": "thornheart",
	"Forest Heart": "hollow_giant", "Raven Omen": "field_of_crows", "Wyrdstone": "old_stones",
	"Curiosities": "waystone",
}
const LINES: Dictionary = {
	"Ghost Stag": "It looks back at those who did not lift the bow.", "Moon Wolf": "The pack runs on, long after the wolves are gone.",
	"Blight Thorn": "It grows on you. Then it goes on growing.",
}
## What the player of the pictures has.
const OWNED: PackedStringArray = [
	"stag_mask", "stag_shoulders", "stag_cloak", "stag_staff", "stag_bow", "wolf_mask", "wolf_shoulders", "wolf_axe", "blight_helm", "blight_shoulders", "blight_sword",
	"raven_mask", "raven_cloak", "verdant_mask", "verdant_shoulders", "verdant_glaive", "wyrd_halo", "wyrd_shoulders",
	"owl_mask", "firefly_jar", "lantern_head", "firefly_halo",
]
## The drawer of single pieces has no set: these stand for it.
const ODD: PackedStringArray = ["firefly_halo", "owl_spirit_wings", "firefly_jar"]
const ORDER: PackedStringArray = ["head", "shoulders", "back", "body", "weapon", "bow", "shield", "companion"]

var w: Wardrobe


func variants() -> Dictionary:
	w = s.player.wardrobe
	w.quiet = true
	s.main.collection_toast.scale = Vector2.ZERO  # (what the full backpack has just found)
	for id: String in OWNED:
		w.give(id)
	return {"A_book": _book.bind(func(p: BookPage, on: String) -> void: p.leaf(Rect2(0, 0, 420, H), _menu_rows.bind(on))), "B_album": _album, "C_threads": _threads,
		"A1_words": _book.bind(_rows(_row_words, 78, 4)), "A2_bar": _book.bind(_rows(_row_bar, 82, 8)), "A3_photo": _book.bind(_rows(_row_photo, 88, 8)),
		"A4_mask": _book.bind(_rows(_row_mask, 88, 8)), "A5_ring": _book.bind(_rows(_row_ring, 84, 8)), "A6_stages": _book.bind(_menu_stages),
		"A4a_wide": _book.bind(_rows(_row_wide, 104, 9)), "A4b_left": _book.bind(_rows(_row_left, 92, 9)), "A4c_opens": _book.bind(_rows(_row_opens, 76, 8, 176))}


func _rows(row: Callable, high: float, gap: float, tall: float = 0.0) -> Callable:
	return func(p: BookPage, on: String) -> void: _list(p, on, high, gap, row, tall)


# ---------------------------------------------------------------- the looks

func _pieces(theme: String, friend: bool = false) -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = []
	for c: CosmeticDefinition in CosmeticDefinition.load_all().values():
		if c.theme == theme and (friend or c.slot != "companion"):
			out.append(c)
	out.sort_custom(func(a: CosmeticDefinition, b: CosmeticDefinition) -> bool: return ORDER.find(a.slot) < ORDER.find(b.slot) if a.slot != b.slot else a.order < b.order)
	return out


func _friend(theme: String) -> CosmeticDefinition:
	for c: CosmeticDefinition in _pieces(theme, true):
		if c.slot == "companion":
			return c
	return null


func _have(theme: String) -> Vector2i:
	var all: Array[CosmeticDefinition] = _pieces(theme)
	return Vector2i(all.filter(func(c: CosmeticDefinition) -> bool: return w.has(c.id)).size(), all.size())


func _light(theme: String) -> Color:
	return _pieces(theme)[0].light if theme != "Curiosities" else Color(1.0, 0.8, 0.42)


## The hero in all the looks of a theme; what is missing is only its shape. Nothing found yet = he is a shape himself.
func _figure(theme: String, yaw: float, friend: bool = false) -> Node3D:
	var root: Node3D = Node3D.new()
	var h: Node3D = person(HeroPreview.MODEL)
	root.add_child(h)
	h.rotation.y = yaw
	var dark: StandardMaterial3D = StandardMaterial3D.new()
	dark.albedo_color = Color(0.022, 0.024, 0.027)
	dark.roughness = 0.62
	h.ready.connect(func() -> void:
		var bones: Skeleton3D = h.find_child("Skeleton3D", true, false) as Skeleton3D
		var all: Array[CosmeticDefinition] = []
		if theme == "Curiosities":
			for id: String in ODD:
				all.append(CosmeticDefinition.by_id(id))
		else:
			all = _pieces(theme)
		if all.any(func(c: CosmeticDefinition) -> bool: return c.slot == "back"):
			HeroOutfit._show(bones, "Cloak", false)
		if _have(theme).x == 0:
			for m: MeshInstance3D in h.find_children("*", "MeshInstance3D", true, false):
				m.material_override = dark
		var armed: bool = false
		for c: CosmeticDefinition in all:
			var mine: bool = w.has(c.id)
			var before: Array[Node] = bones.get_children()
			if c.slot in ["weapon", "bow"]:
				if armed:
					continue
				armed = true
				var hand: BoneAttachment3D = BoneAttachment3D.new()
				bones.add_child(hand)
				hand.bone_name = Player3D.HAND_BONE
				var it: Node3D = (load(c.model) as PackedScene).instantiate()
				it.transform = s.player.grip
				hand.add_child(it)
				if mine:
					CosmeticLook.finish(it, c, null)
			elif c.slot == "shield":
				HeroOutfit.hold_shield(h, ItemDefinition.by_id("guardian_shield"), c)
			else:
				CosmeticLook._put_on(bones, c, null, 0.6)
				for own: String in c.hides:
					HeroOutfit._show(bones, own, false)
			if mine:
				continue
			for n: Node in bones.get_children():
				if before.has(n):
					continue
				for m: Node in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
					(m as MeshInstance3D).material_override = dark
				for l: Node in n.find_children("*", "OmniLight3D", true, false) + n.find_children("*", "MultiMeshInstance3D", true, false):
					l.set("visible", false), CONNECT_ONE_SHOT)
	var pet: CosmeticDefinition = _friend(theme) if friend else null
	if pet != null:
		var a: Node3D = Companion3D.figure(pet)
		root.add_child(a)
		a.position = Vector3(0.95, 0, 0.35)
		a.rotation.y = -0.75
		if not w.has(pet.id):
			for m: MeshInstance3D in a.find_children("*", "MeshInstance3D", true, false):
				m.material_override = dark
			for l: Node in a.find_children("*", "OmniLight3D", true, false):
				l.set("visible", false)
		var moves: AnimationPlayer = a.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if moves != null:
			moves.ready.connect(func() -> void: moves.play("idle"), CONNECT_ONE_SHOT)
	return root


# ---------------------------------------------------------------- shared parts

func _head(p: BookPage, fold: bool = true) -> void:
	if fold:
		p.draw_line(Vector2(PAD + LEFT + 30, 44), Vector2(PAD + LEFT + 30, H - 44), UiStyle.RULE, 1.0)
		UiStyle.draw_diamond(p, Vector2(PAD + LEFT + 30, H * 0.5), 5.0)
	p.say("Journal", Vector2(PAD, 74), 38, UiStyle.TITLE, true)
	var names: PackedStringArray = ["Quests", "Collections", "Cosmetics"]
	for i: int in 3:
		var r: Rect2 = Rect2(PAD + i * 122, 96, 116, 38)
		p.plate(r, Color(0.36, 0.28, 0.16, 0.98) if i == 2 else Color(0.2, 0.16, 0.12, 0.7), Color(GOLD, 0.55) if i == 2 else Color(0.95, 0.84, 0.6, 0.16))
		p.say(names[i], r.get_center() + Vector2(0, 6), 18, UiStyle.TITLE if i == 2 else DIM, true, 1)


func _total(p: BookPage) -> void:
	var t: Vector2i = w.totals()
	p.say("All looks", Vector2(PAD, H - 50), 15, DIM)
	p.say("%d of %d" % [t.x, t.y], Vector2(PAD + LEFT, H - 50), 15, UiStyle.TEXT, false, 2)
	p.bar(Rect2(PAD, H - 40, LEFT, 7), float(t.x) / t.y)


## A piece on its lit ground.
func _tile(p: BookPage, r: Rect2, c: CosmeticDefinition, on: bool = false, room: float = 10.0) -> void:
	var mine: bool = w.has(c.id)
	p.plate(r, Color(0.08, 0.07, 0.06, 0.92), GOLD if on else Color(c.light, 0.4 if mine else 0.14))
	p.glow(r.get_center(), r.size.x * 0.5, Color(c.light, 0.42 if mine else 0.2))
	p.thing(BookPage.icon("cosmetics/" + c.id), r.get_center(), minf(r.size.x, r.size.y) - room, mine)


func _backdrop(p: BookPage, r: Rect2, theme: String, bright: float = 0.5) -> void:
	var c: Color = _light(theme)
	p.draw_rect(r, INK)
	p.photo(BookPage.soft(PLACE[theme]), r, Color(0.5, 0.56, 0.6).lerp(c, 0.25) * Color(bright, bright, bright, 1.0) * 1.5)


func _feet(p: BookPage, at: Vector2, r: float) -> void:
	p.draw_set_transform(at, 0.0, Vector2(1.0, 0.17))
	p.glow(Vector2.ZERO, r, Color(0, 0, 0, 0.95))
	p.draw_set_transform(Vector2.ZERO)


# ---------------------------------------------------------------- A: the sister of Collections

## A was chosen, but not its left page: `menu(p, chosen theme)` paints one of the others.
func _book(menu: Callable) -> void:
	open(1400, 840)
	var theme: String = "Moon Wolf"
	var all: Array[CosmeticDefinition] = _pieces(theme)
	var on: CosmeticDefinition = CosmeticDefinition.by_id("wolf_cloak")
	book._brush = func(p: BookPage) -> void:
		_head(p)
		_total(p)
		var n: Vector2i = _have(theme)
		p.say(theme, Vector2(RX, 74), 38, UiStyle.TITLE, true)
		p.say(LINES[theme], Vector2(RX, 104), 18, Color(BookPage.PROSE, 0.85), true)
		p.pips(Vector2(RX + RW, 62), all.map(func(c: CosmeticDefinition) -> bool: return w.has(c.id)))
		p.say("%d of %d" % [n.x, n.y], Vector2(RX + RW, 104), 16, DIM, false, 2)
		p.plate(Rect2(RX, 126, RW, 384), INK, UiStyle.EDGE, 3, 8)
		var wide: float = (RW - 36) / 4.0
		for i: int in all.size():
			_card(p, Rect2(RX + i * (wide + 12), 524, wide, 168), all[i], all[i] == on)
		_whole(p, Rect2(RX, H - 134, RW, 98), theme)
	menu.call(book, theme)
	over(Rect2(RX + 1, 127, RW - 2, 382), func(p: BookPage) -> void:
		_backdrop(p, Rect2(Vector2.ZERO, p.size), theme)
		p.shade(Rect2(0, 0, 560, p.size.y), Color(INK, 0.96), Color(INK, 0.0), true)
		p.shade(Rect2(0, p.size.y - 120, p.size.x, 120), Color(INK, 0.0), Color(INK, 0.8))
		p.glow(Vector2(650, 190), 300, Color(on.light, 0.42))
		_feet(p, Vector2(545, 352), 120)
		_feet(p, Vector2(770, 352), 120))
	stage(Rect2(RX + 410, 128, 270, 380), _figure(theme, 0.25), Vector3(0, 1.3, 6.0), Vector3(0, 1.13, 0), 23.0)
	stage(Rect2(RX + 636, 128, 270, 380), _figure(theme, 2.8), Vector3(0, 1.3, 6.0), Vector3(0, 1.13, 0), 23.0)
	over(Rect2(RX + 1, 127, RW - 2, 382), func(p: BookPage) -> void:
		p.say(on.display_name if w.has(on.id) else on.display_name, Vector2(27, 54), 34, UiStyle.TITLE, true)
		p.say(on.kind_line(), Vector2(27, 80), 15, DIM)
		p.para(on.line, Vector2(27, 116), 340, 19, BookPage.PROSE, 3)
		cap(p, "How to earn it", Vector2(27, 206))
		p.para("Claim the whole collection “Living Legends”.", Vector2(27, 232), 340, 19, UiStyle.TEXT, 3)
		p.bar(Rect2(27, 268, 300, 8), 0.5)
		p.say("2 of 4", Vector2(327, 206), 15, UiStyle.TEXT, false, 2)
		p.button(Rect2(27, 302, 186, 44), "To the collection", Callable()))


func _menu_rows(p: BookPage, on: String) -> void:
	var y: float = 152.0
	for t: String in PLACE:
		_theme_row(p, t, Rect2(PAD, y, LEFT, 47), t == on)
		y += 51.0


## What a theme is known by: its headpiece.
func _sign(t: String) -> CosmeticDefinition:
	return CosmeticDefinition.by_id("owl_mask") if t == "Curiosities" else _pieces(t)[0]


## The left page as a list that scrolls: rows `high` with `gap` between them, `row(p, theme, rect, chosen)` paints one.
func _list(p: BookPage, on: String, high: float, gap: float, row: Callable, tall: float = 0.0) -> void:
	var themes: Array = PLACE.keys()
	tall = maxf(tall, high)  # the chosen one may be higher
	var room: Rect2 = Rect2(PAD, 152, LEFT, 608)
	var all: float = themes.size() * (high + gap) - gap + tall - high
	p.leaf(room, func(q: BookPage) -> void:
		var y: float = 0.0
		for t: String in themes:
			if y < room.size.y:
				row.call(q, t, Rect2(1, y + 1, LEFT - 16, (tall if t == on else high) - 2), t == on)
			y += (tall if t == on else high) + gap
		q.shade(Rect2(0, room.size.y - 46, LEFT - 12, 46), Color(0.075, 0.058, 0.043, 0.0), Color(0.075, 0.058, 0.043, 0.96)))
	p.leaf(Rect2(PAD + LEFT - 6, 153, 5, room.size.y), func(q: BookPage) -> void:
		q.plate(Rect2(0, 0, 5, room.size.y - 2), Color(0, 0, 0, 0.4), Color(1, 1, 1, 0.05), 2)
		q.plate(Rect2(0, 0, 5, room.size.y * room.size.y / all), Color(GOLD, 0.6), Color.TRANSPARENT, 2))


func _name_color(t: String, on: bool) -> Color:
	var n: Vector2i = _have(t)
	return UiStyle.TITLE if on or n.x == n.y else UiStyle.TEXT if n.x > 0 else DIM


## The second line: how far he is.
func _far(t: String) -> String:
	var n: Vector2i = _have(t)
	if n.x == n.y:
		return "All %d looks are yours" % n.y
	return "Nothing found yet" if n.x == 0 else "%d of %d looks" % [n.x, n.y]


func _ground(p: BookPage, r: Rect2, on: bool) -> void:
	p.plate(r, Color(1, 0.85, 0.5, 0.1) if on else Color(0, 0, 0, 0.18), Color(GOLD, 0.6) if on else Color(1, 1, 1, 0.055))


## 1: only words, a hairline between them; the chosen one stands in soft gold light.
func _row_words(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	if on:
		p.shade(r, Color(1.0, 0.78, 0.4, 0.17), Color(1.0, 0.78, 0.4, 0.0), true)
		p.draw_rect(Rect2(r.position, Vector2(3, r.size.y)), GOLD)
	p.say(t, r.position + Vector2(20, 36), 25, _name_color(t, on), true)
	p.say(_far(t), r.position + Vector2(20, 59), 14, DIM)
	if _have(t).x == _have(t).y:
		p.seal(Vector2(r.end.x - 24, r.get_center().y), 10)
	p.draw_line(Vector2(r.position.x, r.end.y + 1), Vector2(r.end.x, r.end.y + 1), Color(UiStyle.RULE, UiStyle.RULE.a * 0.6), 1.0)


## 2: a name, and under it the way to the whole theme in its own colour.
func _row_bar(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var n: Vector2i = _have(t)
	_ground(p, r, on)
	p.say(t, r.position + Vector2(18, 38), 24, _name_color(t, on), true)
	if n.x == n.y:
		p.seal(r.position + Vector2(r.size.x - 26, 30), 10)
	else:
		p.say("%d of %d" % [n.x, n.y], r.position + Vector2(r.size.x - 18, 37), 15, DIM, false, 2)
	var wide: float = (r.size.x - 36 - (n.y - 1) * 5.0) / n.y
	for i: int in n.y:
		var b: Rect2 = Rect2(r.position + Vector2(18 + i * (wide + 5), 58), Vector2(wide, 6))
		p.plate(b, _light(t) if i < n.x else Color(0, 0, 0, 0.5), Color.TRANSPARENT if i < n.x else Color(1, 1, 1, 0.1), 3)


## 3: the place of the theme in its colour behind the words.
func _row_photo(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var some: bool = _have(t).x > 0
	var c: Color = _light(t)
	p.draw_rect(r, INK)
	p.photo(BookPage.place(PLACE[t]), r, Color.WHITE.lerp(c, 0.45) * (Color(0.95, 0.95, 0.95) if on else Color(0.62, 0.62, 0.62)) if some else Color(0.2, 0.2, 0.2))
	p.shade(r, Color(INK, 0.9), Color(INK, 0.05), true)
	p.say(t, r.position + Vector2(18, 41), 25, _name_color(t, on), true)
	p.say(_far(t), r.position + Vector2(18, 65), 14, UiStyle.TEXT if some else DIM)
	if _have(t).x == _have(t).y:
		p.seal(r.position + Vector2(r.size.x - 24, 24), 10)
	frame(p, r, GOLD if on else Color(1, 1, 1, 0.1))


## 4: one great headpiece, cut by the edge of the row.
func _row_mask(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var some: bool = _have(t).x > 0
	var c: Color = _light(t)
	_ground(p, r, on)
	var f: Rect2 = Rect2(r.end.x - 175, r.position.y + 1, 174, r.size.y - 2)
	p.shade(f, Color(c, 0.0), Color(c, (0.4 if on else 0.26) if some else 0.07), true)
	var face: Texture2D = BookPage.icon("cosmetics/" + _sign(t).id)
	var cut: Vector2 = Vector2(face.get_width(), face.get_width() * f.size.y / 146.0)
	var down: float = {"Ghost Stag": 0.4, "Blight Thorn": 0.28}.get(t, 0.2)  # so that the eyes are seen
	p.draw_texture_rect_region(face, Rect2(r.end.x - 152, f.position.y, 146, f.size.y), Rect2(Vector2(0, down * face.get_height()), cut), Color.WHITE if w.has(_sign(t).id) else Color(0.03, 0.028, 0.025, 0.95))
	p.say(t, r.position + Vector2(18, 41), 24, _name_color(t, on), true)
	p.say(_far(t), r.position + Vector2(18, 65), 14, DIM)
	if _have(t).x == _have(t).y:
		p.seal(r.position + Vector2(r.size.x - 18, 18), 9)


## Where the face of a theme's headpiece is in its picture (part of its height).
const FACE: Dictionary = {"Ghost Stag": 0.66, "Blight Thorn": 0.58, "Forest Heart": 0.6, "Moon Wolf": 0.52}
const PAPER: Color = Color(0.066, 0.052, 0.04)


## The headpiece `side` wide in `r`, cut by its edges; `at` = where its middle is, across (0..1).
func _face(p: BookPage, t: String, r: Rect2, side: float, at: float = 0.5) -> void:
	var c: CosmeticDefinition = _sign(t)
	var face: Texture2D = BookPage.icon("cosmetics/" + c.id)
	var whole: Rect2 = Rect2(r.position.x + r.size.x * at - side * 0.5, r.get_center().y - side * float(FACE.get(t, 0.5)), side, side)
	if side <= r.size.y:
		whole.position.y = r.get_center().y - side * 0.5
	var seen: Rect2 = whole.intersection(r)
	var k: float = face.get_width() / side
	p.draw_texture_rect_region(face, seen, Rect2((seen.position - whole.position) * k, seen.size * k), Color.WHITE if w.has(c.id) else Color(0.03, 0.028, 0.025, 0.95))


## The way to the whole theme, a piece for each look.
func _steps(p: BookPage, t: String, at: Vector2, width: float, high: float = 5.0) -> void:
	var n: Vector2i = _have(t)
	var wide: float = (width - (n.y - 1) * 4.0) / n.y
	for i: int in n.y:
		var b: Rect2 = Rect2(at + Vector2(i * (wide + 4), 0), Vector2(wide, high))
		p.plate(b, _light(t) if i < n.x else Color(0, 0, 0, 0.55), Color.TRANSPARENT if i < n.x else Color(1, 1, 1, 0.13), 2)


## 4a: the theme's colour fills the row, a great mask comes out of the dark, the way to go under the name.
func _row_wide(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var some: bool = _have(t).x > 0
	var c: Color = _light(t)
	p.draw_rect(r, PAPER)
	p.shade(r, Color(c, 0.03), Color(c, (0.5 if on else 0.3) if some else 0.07), true)
	p.glow(Vector2(r.end.x - 88, r.get_center().y), 50, Color(c, 0.35 if some else 0.1))
	_face(p, t, Rect2(r.end.x - 196, r.position.y, 196, r.size.y), 176, 0.55)
	p.say(t, r.position + Vector2(18, 40), 25, _name_color(t, on), true)
	p.say(_far(t), r.position + Vector2(18, 63), 14, UiStyle.TEXT if on else DIM)
	_steps(p, t, r.position + Vector2(18, 79), 142)
	frame(p, r, GOLD if on else Color(c, 0.22 if some else 0.1))
	if _have(t).x == _have(t).y:
		p.seal(r.position + Vector2(r.size.x - 18, 18), 9)


## 4b: the mask in a window of its own on the left, the words beside it.
func _row_left(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var some: bool = _have(t).x > 0
	var c: Color = _light(t)
	_ground(p, r, on)
	var f: Rect2 = Rect2(r.position + Vector2(1, 1), Vector2(104, r.size.y - 2))
	p.draw_rect(f, PAPER)
	p.shade(f, Color(c, 0.12 if some else 0.03), Color(c, (0.6 if on else 0.42) if some else 0.1))
	_face(p, t, f, 124)
	p.draw_line(Vector2(f.end.x, f.position.y), f.end, Color(GOLD, 0.6) if on else Color(c, 0.4 if some else 0.15), 1.0)
	p.say(t, r.position + Vector2(122, 38), 24, _name_color(t, on), true)
	p.say(_far(t), r.position + Vector2(122, 60), 14, DIM)
	_steps(p, t, r.position + Vector2(122, 72), r.size.x - 140)
	if _have(t).x == _have(t).y:
		p.seal(r.position + Vector2(r.size.x - 20, 20), 9)


## 4c: low rows with a piece of the mask; the chosen one opens and shows all of it.
func _row_opens(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var n: Vector2i = _have(t)
	var c: Color = _light(t)
	p.draw_rect(r, PAPER)
	if not on:
		p.shade(Rect2(r.end.x - 200, r.position.y, 200, r.size.y), Color(c, 0.0), Color(c, 0.28 if n.x > 0 else 0.07), true)
		_face(p, t, Rect2(r.end.x - 150, r.position.y, 150, r.size.y), 132, 0.56)
		p.say(t, r.position + Vector2(18, 34), 22, _name_color(t, on), true)
		p.say(_far(t), r.position + Vector2(18, 56), 14, DIM)
		frame(p, r, Color(1, 1, 1, 0.07))
		if n.x == n.y:
			p.seal(r.position + Vector2(r.size.x - 18, 18), 9)
		return
	p.photo(BookPage.soft(PLACE[t]), r, Color.WHITE.lerp(c, 0.4) * Color(0.8, 0.8, 0.8))
	p.shade(r, Color(PAPER, 0.93), Color(PAPER, 0.0), true)
	p.glow(Vector2(r.end.x - 92, r.get_center().y), 86, Color(c, 0.6))
	_face(p, t, Rect2(r.end.x - 190, r.position.y, 190, r.size.y), 172, 0.52)
	p.shade(Rect2(r.position.x, r.end.y - 60, r.size.x, 60), Color(PAPER, 0.0), Color(PAPER, 0.8))
	p.say(t, r.position + Vector2(18, 46), 30, UiStyle.TITLE, true)
	p.say(_far(t), r.position + Vector2(18, 70), 15, UiStyle.TEXT)
	var pet: CosmeticDefinition = _friend(t)
	p.say("%d MORE FOR" % (n.y - n.x), r.position + Vector2(18, 117), 12, DIM)
	p.say(pet.display_name, r.position + Vector2(18, 138), 19, c.lerp(Color.WHITE, 0.5), true)
	_steps(p, t, Vector2(r.position.x + 18, r.end.y - 20), r.size.x - 36, 6)
	frame(p, r, GOLD)


## 5: a ring in the theme's colour that closes, with the count in it.
func _row_ring(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var n: Vector2i = _have(t)
	_ground(p, r, on)
	var c: Vector2 = Vector2(r.position.x + 46, r.get_center().y)
	p.draw_arc(c, 26, 0, TAU, 64, Color(1, 1, 1, 0.1), 4.0, true)
	if n.x > 0:
		p.draw_arc(c, 26, -PI / 2, -PI / 2 + TAU * n.x / n.y, 64, _light(t), 4.0, true)
	if n.x == n.y:
		p.seal(c, 12)
	else:
		p.say(str(n.x), c + Vector2(0, 8), 22, UiStyle.TEXT if n.x > 0 else DIM, true, 1)
	p.say(t, r.position + Vector2(90, 39), 24, _name_color(t, on), true)
	var pet: CosmeticDefinition = _friend(t)
	var words: String = "%d more to go" % (n.y - n.x) if n.x < n.y else "All yours"
	p.say_in(words + ("  ·  " + pet.display_name if pet != null and t != "Curiosities" else ""), r.position + Vector2(90, 62), 14, r.size.x - 104, DIM)


## 6: by how far he is: headings between the rows.
func _menu_stages(p: BookPage, on: String) -> void:
	var parts: Dictionary = {"ALMOST WHOLE": [], "BEGUN": [], "WHOLE": [], "NOT FOUND YET": []}
	for t: String in PLACE:
		var n: Vector2i = _have(t)
		parts["WHOLE" if n.x == n.y else "NOT FOUND YET" if n.x == 0 else "ALMOST WHOLE" if n.x / float(n.y) >= 0.6 else "BEGUN"].append(t)
	var rows: Array = []
	for part: String in parts:
		if not (parts[part] as Array).is_empty():
			rows.append("#" + part)
			rows.append_array(parts[part])
	var room: Rect2 = Rect2(PAD, 152, LEFT, 608)
	p.leaf(room, func(q: BookPage) -> void:
		var y: float = 0.0
		for t: String in rows:
			if t.begins_with("#"):
				y += 0.0 if y == 0.0 else 10.0
				cap(q, t.trim_prefix("#"), Vector2(2, y + 16))
				y += 26
				continue
			var r: Rect2 = Rect2(1, y, LEFT - 16, 72)
			_ground(q, r, t == on)
			q.say(t, r.position + Vector2(18, 33), 23, _name_color(t, t == on), true)
			q.say(_far(t), r.position + Vector2(18, 55), 14, DIM)
			if _have(t).x == _have(t).y:
				q.seal(Vector2(r.end.x - 26, r.get_center().y), 10)
			elif t != "Curiosities":
				q.pips(Vector2(r.end.x - 16, r.get_center().y), _pieces(t).map(func(x: CosmeticDefinition) -> bool: return w.has(x.id)), 6, 18)
			y += 79
		q.shade(Rect2(0, room.size.y - 46, LEFT - 12, 46), Color(0.075, 0.058, 0.043, 0.0), Color(0.075, 0.058, 0.043, 0.96)))
	p.leaf(Rect2(PAD + LEFT - 6, 153, 5, room.size.y), func(q: BookPage) -> void:
		q.plate(Rect2(0, 0, 5, room.size.y - 2), Color(0, 0, 0, 0.4), Color(1, 1, 1, 0.05), 2)
		q.plate(Rect2(0, 0, 5, 350), Color(GOLD, 0.6), Color.TRANSPARENT, 2))


func _theme_row(p: BookPage, t: String, r: Rect2, on: bool) -> void:
	var c: Color = _light(t)
	var n: Vector2i = _have(t)
	p.plate(r, Color(1, 0.85, 0.5, 0.09) if on else Color(0, 0, 0, 0.16), Color(GOLD, 0.5) if on else Color(1, 1, 1, 0.05))
	var at: Vector2 = r.position + Vector2(24, r.size.y * 0.5)
	if n.x > 0:
		p.glow(at, 24, Color(c, 0.6))
	p.draw_circle(at, 6, Color(c, 1.0) if n.x > 0 else Color(c, 0.25), true, -1.0, true)
	p.say(t, r.position + Vector2(44, 30), 19, UiStyle.TITLE if on or n.x == n.y else UiStyle.TEXT if n.x > 0 else DIM, true)
	if t == "Curiosities":
		p.say("%d of %d" % [n.x, n.y], Vector2(r.end.x - 14, r.position.y + 29), 15, DIM, false, 2)
		return
	var all: Array[CosmeticDefinition] = _pieces(t)
	for i: int in all.size():
		var q: Vector2 = Vector2(r.end.x - 24 - (all.size() - 1 - i) * 33, at.y)
		p.thing(BookPage.icon("cosmetics/" + all[i].id), q, 33, w.has(all[i].id))
	if n.x == n.y:
		p.seal(r.position + Vector2(r.size.x - 4, 5), 7)


func _card(p: BookPage, r: Rect2, c: CosmeticDefinition, on: bool) -> void:
	var mine: bool = w.has(c.id)
	p.plate(r, Color(0.13, 0.11, 0.085, 0.9), GOLD if on else Color(c.light, 0.35 if mine else 0.14))
	var m: Vector2 = Vector2(r.get_center().x, r.position.y + 66)
	p.glow(m, 80, Color(c.light, 0.4 if mine else 0.2))
	p.thing(BookPage.icon("cosmetics/" + c.id), m, 116, mine)
	p.say_in(c.display_name, Vector2(m.x, r.position.y + 143), 18, r.size.x - 18, UiStyle.TITLE if on else UiStyle.TEXT if mine else DIM, true, 1)
	p.say(c.kind_line() if mine else "Not yours yet", Vector2(m.x, r.position.y + 160), 12, DIM, false, 1)
	if mine:
		p.seal(r.position + Vector2(r.size.x - 18, 18), 9)


## What the whole theme gives: its companion.
func _whole(p: BookPage, r: Rect2, theme: String) -> void:
	var pet: CosmeticDefinition = _friend(theme)
	var n: Vector2i = _have(theme)
	p.plate(r, Color(0, 0, 0, 0.24), Color(GOLD, 0.22))
	p.say("FOR THE", r.position + Vector2(20, 45), 13, DIM)
	p.say("WHOLE THEME", r.position + Vector2(20, 64), 13, DIM)
	_tile(p, Rect2(r.position + Vector2(142, 11), Vector2(76, 76)), pet)
	p.say(pet.display_name, r.position + Vector2(236, 45), 24, UiStyle.TITLE, true)
	p.say("a companion that follows you", r.position + Vector2(236, 68), 15, DIM)
	p.say("%d more to go" % (n.y - n.x), Vector2(r.end.x - 206, r.position.y + 55), 17, UiStyle.CAPTION, true, 2)
	p.button(Rect2(r.end - Vector2(184, 72), Vector2(164, 46)), "Wear what I have", Callable())


# ---------------------------------------------------------------- B: an album of figures

func _album() -> void:
	open(1400, 840)
	var chosen: String = "Ghost Stag"
	var side: Vector2 = Vector2((W - PAD * 2 - 60) / 6.0, 236)
	var spots: Dictionary = {}
	var i: int = 0
	for t: String in PLACE:
		spots[t] = Rect2(PAD + i % 6 * (side.x + 12), 152 + i / 6 * (side.y + 12), side.x, side.y)
		i += 1
	book._brush = func(p: BookPage) -> void:
		_head(p, false)
		var n: Vector2i = w.totals()
		p.say("%d of %d looks" % [n.x, n.y], Vector2(W - PAD, 74), 24, UiStyle.TITLE, true, 2)
		p.bar(Rect2(W - PAD - 300, 88, 300, 8), float(n.x) / n.y)
		var whole: int = 0
		for t: String in PLACE:
			whole += 1 if _have(t).x == _have(t).y else 0
		p.say("%d theme whole  ·  %d companion" % [whole, w.totals("companion").x], Vector2(W - PAD, 120), 15, DIM, false, 2)
	for t: String in spots:
		var r: Rect2 = spots[t]
		over(r, func(p: BookPage) -> void:
			var n: int = _have(t).x
			_backdrop(p, Rect2(Vector2.ZERO, p.size), t, 0.55 if n > 0 else 0.3)
			p.glow(Vector2(p.size.x * 0.5, 104), 130, Color(_light(t), 0.5 if n > 0 else 0.26)))
		stage(Rect2(r.position, Vector2(r.size.x, r.size.y - 30)), _figure(t, 0.3), Vector3(0, 1.62, 5.2), Vector3(0, 1.5, 0), 19.5)
		over(r, func(p: BookPage) -> void:
			var n: Vector2i = _have(t)
			p.shade(Rect2(0, p.size.y - 92, p.size.x, 92), Color(INK, 0.0), Color(INK, 0.98))
			p.say_in(t, Vector2(p.size.x * 0.5, p.size.y - 30), 21, p.size.x - 16, UiStyle.TITLE if n.x > 0 else DIM, true, 1)
			if t == "Curiosities":
				p.say("%d of %d" % [n.x, n.y], Vector2(p.size.x * 0.5, p.size.y - 10), 13, DIM, false, 1)
			else:
				var got: Array[CosmeticDefinition] = _pieces(t)
				for k: int in got.size():
					p.pip(Vector2(p.size.x * 0.5 + (k - (got.size() - 1) * 0.5) * 19, p.size.y - 14), 5.5, w.has(got[k].id), _light(t))
			frame(p, Rect2(Vector2(0.7, 0.7), p.size - Vector2(1.4, 1.4)), GOLD if t == chosen else Color(_light(t), 0.3 if n.x > 0 else 0.14))
			if n.x == n.y:
				p.seal(Vector2(p.size.x - 18, 18), 9))
	var foot: Rect2 = Rect2(PAD, 652, W - PAD * 2, 152)
	over(foot, func(p: BookPage) -> void:
		var all: Array[CosmeticDefinition] = _pieces(chosen, true)
		p.plate(Rect2(Vector2.ZERO, p.size), Color(0.07, 0.056, 0.042, 0.95), Color(GOLD, 0.4))
		p.glow(Vector2(120, 60), 240, Color(_light(chosen), 0.2))
		p.say(chosen, Vector2(22, 44), 32, UiStyle.TITLE, true)
		p.para(LINES[chosen], Vector2(22, 72), 250, 17, BookPage.PROSE, 2)
		p.button(Rect2(22, 100, 176, 38), "Wear it all", Callable(), true)
		var x: float = 300.0
		var step: float = (p.size.x - x - 14) / all.size()
		for c: CosmeticDefinition in all:
			var r: Rect2 = Rect2(x + (step - 84) * 0.5, 12, 84, 84)
			_tile(p, r, c)
			if w.has(c.id):
				p.seal(Vector2(r.end.x - 4, r.position.y + 5), 7)
			p.say_in(c.display_name, Vector2(r.get_center().x, 116), 16, step - 10, UiStyle.TEXT, true, 1)
			p.say_in(_short(c), Vector2(r.get_center().x, 136), 13, step - 8, DIM, false, 1)
			x += step)


## How a look is earned, in three words.
func _short(c: CosmeticDefinition) -> String:
	match c.source:
		"stag":
			return "White Stag, %d%s fall" % [int(c.number), ["st", "nd", "rd", "th", "th"][int(c.number) - 1]]
		"pieces":
			return "All %d pieces" % c.of.size()
		"set":
			return "“%s”" % CollectionSet.by_id(c.of[0]).display_name
		"shop":
			return "Silas Wick, %d" % int(c.number)
		"drop":
			return "%s, %d%%" % [(load("res://data/enemies/%s.tres" % c.of[0]) as EnemyDefinition).display_name, roundi(c.number * 100)]
		"quest":
			return "“%s”" % QuestDefinition.by_id(c.of[0]).display_name
	return ""


# ---------------------------------------------------------------- C: threads of light

func _threads() -> void:
	open(1400, 840)
	var theme: String = "Blight Thorn"
	var c: Color = _light(theme)
	var room: Rect2 = Rect2(RX, 36, RW, H - 72)
	book._brush = func(p: BookPage) -> void:
		_head(p)
		_total(p)
		var i: int = 0
		for t: String in PLACE:
			var at: Vector2 = Vector2(PAD + 60 + i % 3 * 120, 204 + i / 3 * 146)
			var n: Vector2i = _have(t)
			if t == theme:
				p.glow(at, 82, Color(_light(t), 0.42))
			p.medallion(null, at, 44, Color(1, 1, 1, 0.1))
			p.glow(at, 42, Color(_light(t), 0.4 if n.x > 0 else 0.16))
			p.thing(BookPage.icon("cosmetics/" + _pieces(t)[0].id), at, 72, w.has(_pieces(t)[0].id))
			if n.x > 0:
				p.draw_arc(at, 44, -PI / 2, -PI / 2 + TAU * n.x / n.y, 64, _light(t), 3.0, true)
			if n.x == n.y:
				p.seal(at + Vector2(32, -32), 9)
			p.say(t, at + Vector2(0, 67), 17, UiStyle.TITLE if t == theme else UiStyle.TEXT if n.x > 0 else DIM, true, 1)
			p.say("%d of %d" % [n.x, n.y], at + Vector2(0, 84), 13, DIM, false, 1)
			i += 1
		p.plate(room.grow(1), INK, UiStyle.EDGE, 3, 8)
	over(room, func(p: BookPage) -> void:
		_backdrop(p, Rect2(Vector2.ZERO, p.size), theme, 0.45)
		p.shade(Rect2(0, 0, p.size.x, 190), Color(INK, 0.92), Color(INK, 0.0))
		p.shade(Rect2(0, 0, 300, p.size.y), Color(INK, 0.75), Color(INK, 0.0), true)
		p.shade(Rect2(p.size.x - 300, 0, 300, p.size.y), Color(INK, 0.0), Color(INK, 0.75), true)
		p.shade(Rect2(0, p.size.y - 220, p.size.x, 220), Color(INK, 0.0), Color(INK, 0.96))
		p.glow(Vector2(p.size.x * 0.5, 330), 330, Color(c, 0.4))
		_feet(p, Vector2(p.size.x * 0.5, 630), 190))
	stage(Rect2(room.position + Vector2(214, 96), Vector2(480, 560)), _figure(theme, 0.25), Vector3(0, 1.32, 6.0), Vector3(0, 1.16, 0), 22.5)
	over(room, func(p: BookPage) -> void:
		var n: Vector2i = _have(theme)
		var all: Array[CosmeticDefinition] = _pieces(theme)
		p.say(theme, Vector2(28, 52), 40, UiStyle.TITLE, true)
		p.say(LINES[theme], Vector2(28, 82), 18, Color(BookPage.PROSE, 0.9), true)
		p.pips(Vector2(p.size.x - 28, 40), all.map(func(x: CosmeticDefinition) -> bool: return w.has(x.id)), 10, 28, c)
		p.say("%d of %d" % [n.x, n.y], Vector2(p.size.x - 28, 82), 16, DIM, false, 2)
		var mid: float = p.size.x * 0.5
		# piece: where its round picture is, where its thread ends on him
		var at: Dictionary = {
			"head": [Vector2(118, 200), Vector2(mid - 10, 196)], "weapon": [Vector2(118, 470), Vector2(mid - 66, 440)],
			"shoulders": [Vector2(p.size.x - 118, 170), Vector2(mid + 62, 268)], "back": [Vector2(p.size.x - 118, 360), Vector2(mid + 104, 262)],
			"shield": [Vector2(p.size.x - 118, 550), Vector2(mid + 78, 420)], "body": [Vector2(118, 335), Vector2(mid - 40, 330)],
		}
		for x: CosmeticDefinition in all:
			var mine: bool = w.has(x.id)
			var a: Vector2 = at[x.slot][0]
			var b: Vector2 = at[x.slot][1]
			_thread(p, a + (b - a).normalized() * 56, b, c, mine)
			p.medallion(null, a, 54, Color(c, 0.85) if mine else Color(1, 1, 1, 0.16), Color(0.06, 0.055, 0.05, 0.94))
			p.glow(a, 56, Color(c, 0.45 if mine else 0.2))
			p.thing(BookPage.icon("cosmetics/" + x.id), a, 92, mine)
			if mine:
				p.seal(a + Vector2(39, -39), 9)
			p.say(x.display_name, a + Vector2(0, 80), 18, UiStyle.TITLE if mine else UiStyle.TEXT, true, 1)
			p.say_in(_short(x) if not mine else x.kind_line(), a + Vector2(0, 99), 14, 216, DIM if mine else UiStyle.CAPTION, false, 1)
		var pet: CosmeticDefinition = _friend(theme)
		var r: Rect2 = Rect2(mid - 250, p.size.y - 106, 500, 88)
		p.plate(r, Color(0.06, 0.05, 0.04, 0.93), Color(c, 0.4))
		_tile(p, Rect2(r.position + Vector2(8, 8), Vector2(72, 72)), pet, false, 6)
		p.say("WHEN ALL %d ARE YOURS" % n.y, r.position + Vector2(98, 28), 13, DIM)
		p.say(pet.display_name, r.position + Vector2(98, 55), 23, UiStyle.TITLE, true)
		p.say("a companion that follows you", r.position + Vector2(98, 75), 14, DIM)
		p.button(Rect2(r.end - Vector2(174, 65), Vector2(158, 42)), "Wear what I have", Callable()))


## A line of light from a piece to where he wears it; dotted when he has it not.
func _thread(p: BookPage, a: Vector2, b: Vector2, c: Color, lit: bool) -> void:
	var points: PackedVector2Array = []
	for k: int in 33:
		var t: float = k / 32.0
		points.append(a.lerp(b, t) + Vector2(0, sin(t * PI) * -26.0))
	if not lit:
		for k: int in range(0, 32, 2):
			p.draw_line(points[k], points[k + 1], Color(1, 1, 1, 0.26), 1.5, true)
		return
	p.draw_polyline(points, Color(c, 0.16), 9.0, true)
	p.draw_polyline(points, Color(c, 0.4), 4.0, true)
	p.draw_polyline(points, c.lerp(Color.WHITE, 0.5), 1.5, true)
	p.glow(b, 20, Color(c, 0.9))
	p.draw_circle(b, 3.0, Color.WHITE, true, -1.0, true)
