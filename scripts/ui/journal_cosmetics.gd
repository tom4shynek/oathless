class_name JournalCosmetics
extends BookPage
## The Cosmetics part of the journal: the looks by theme (CosmeticTheme). Left, the themes, each by its headpiece. Right, the
## chosen theme: the hero in it from the front and the back (what is missing is only a dark shape), the chosen look with its
## words and the way to it, all its looks as cards, and the companion the whole theme calls.

## To a set of the Collections (null = to all of them) at an entry (-1 = whichever is next), to a quest.
signal set_wanted(whose: CollectionSet, entry: int)
signal quest_wanted(quest: QuestDefinition)

const PAD: float = QuestJournal.PAD
const LEFT: float = QuestJournal.LEFT
const RX: float = QuestJournal.RX
const RW: float = QuestJournal.RW
const H: float = QuestJournal.H
const TOP: float = 152.0
const ROW: float = 88.0
const GAP: float = 8.0
## Where the picture of a headpiece is cut so that its eyes are seen (part of its height), by its theme.
const CUT: Dictionary[String, float] = {"Ghost Stag": 0.4, "Blight Thorn": 0.28}
const MOST_IN_A_ROW: int = 6

var wardrobe: Wardrobe
var collections: Collections
var log: QuestLog
## How a weapon lies in his hand (Player3D.grip).
var grip: Transform3D = Transform3D.IDENTITY
var shown: CosmeticTheme
var chosen: CosmeticDefinition

var _scroll: ScrollContainer
var _list: BookPage
var _fade: BookPage
var _ground: BookPage
var _stage: LiveStage
var _words: BookPage
var _dark: StandardMaterial3D = StandardMaterial3D.new()  # what he has not: a shape that still takes a little light
var _wanted: Array[CosmeticDefinition] = []  # what they will be dressed in as soon as it is read
var _models: Array[Resource] = []  # theirs, kept while they are shown
var _shown: String = ""  # what the figures are dressed in now


func _ready() -> void:
	_dark.albedo_color = Color(0.022, 0.024, 0.027)
	_dark.roughness = 0.8
	_dark.metallic_specular = 0.12
	set_process(false)
	_scroll = ScrollContainer.new()
	_scroll.position = Vector2(PAD, TOP)
	_scroll.size = Vector2(LEFT + 2, 608)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_scroll)
	UiStyle.thin_bar(_scroll.get_v_scroll_bar())
	_list = BookPage.new()
	_list._brush = _paint_list
	_list.mouse_filter = Control.MOUSE_FILTER_PASS
	_list.custom_minimum_size = Vector2(LEFT - 12, CosmeticTheme.load_all().size() * (ROW + GAP) - GAP)
	_scroll.add_child(_list)
	_fade = leaf(Rect2(PAD, TOP + _scroll.size.y - 46, LEFT - 12, 46), func(p: BookPage) -> void:
		p.shade(Rect2(Vector2.ZERO, p.size), Color(0.075, 0.058, 0.043, 0.0), Color(0.075, 0.058, 0.043, 0.96)))
	_scroll.get_v_scroll_bar().value_changed.connect(func(v: float) -> void: _fade.modulate.a = clampf((_list.size.y - _scroll.size.y - v) / 40.0, 0.0, 1.0))
	var great: Rect2 = Rect2(RX + 1, 127, RW - 2, 382)
	_ground = leaf(great, _paint_ground)
	_stage = LiveStage.new()
	_stage.position = Vector2(RX + 410, 128)
	_stage.size = Vector2(RW - 412, 380)
	add_child(_stage)
	_words = leaf(great, _paint_words)
	_words.mouse_filter = Control.MOUSE_FILTER_STOP  # it has buttons of its own


func setup(p_wardrobe: Wardrobe, p_collections: Collections, p_log: QuestLog) -> void:
	wardrobe = p_wardrobe
	collections = p_collections
	log = p_log
	wardrobe.changed.connect(refresh)
	collections.changed.connect(refresh)


func refresh() -> void:
	if wardrobe == null or not is_visible_in_tree():
		return
	if shown == null:
		open_theme(_begin_with())
		return
	for page: BookPage in [self, _list, _ground, _words]:
		page.queue_redraw()
	_dress()


## Nobody looks: the figures are let go.
func sleep() -> void:
	_shown = ""
	_wanted = []
	_models = []
	set_process(false)
	if _stage != null:
		_stage.clear()


## The theme nearest to whole, else the first.
func _begin_with() -> CosmeticTheme:
	var best: CosmeticTheme = CosmeticTheme.load_all()[0]
	var most: float = 0.0
	for t: CosmeticTheme in CosmeticTheme.load_all():
		var n: Vector2i = t.totals(wardrobe)
		if n.x < n.y and float(n.x) / n.y > most:
			most = float(n.x) / n.y
			best = t
	return best


## Opens a theme at the look asked for, or at the first he has not.
func open_theme(t: CosmeticTheme, at: CosmeticDefinition = null) -> void:
	shown = t
	chosen = at
	for c: CosmeticDefinition in t.pieces():
		if chosen == null and not wardrobe.has(c.id):
			chosen = c
	if chosen == null:
		chosen = t.pieces()[0]
	refresh()


func pick(piece: CosmeticDefinition) -> void:
	chosen = piece
	refresh()


# ---------------------------------------------------------------- wearing

## All of a theme that is his, its companion too.
func _his(t: CosmeticTheme) -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = t.pieces()
	if t.companion() != null:
		out.append(t.companion())
	return out.filter(func(c: CosmeticDefinition) -> bool: return wardrobe.has(c.id))


func wears_all(t: CosmeticTheme) -> bool:
	var his: Array[CosmeticDefinition] = _his(t)
	return not his.is_empty() and his.all(func(c: CosmeticDefinition) -> bool: return wardrobe.wears(c.id))


## Puts on all he has of the theme; when he wears it all already, takes it off.
func wear_theme(t: CosmeticTheme) -> void:
	var off: bool = wears_all(t)
	for c: CosmeticDefinition in _his(t):
		if off:
			wardrobe.take_off(c.id)
		else:
			wardrobe.wear(c.id)


func _wear(piece: CosmeticDefinition) -> void:
	if wardrobe.wears(piece.id):
		wardrobe.take_off(piece.id)
	else:
		wardrobe.wear(piece.id)


# ---------------------------------------------------------------- the figures

## Which looks the figures wear: the whole theme with one weapon in the hand (the chosen one); of the single things only the chosen.
func _worn_there() -> Array[CosmeticDefinition]:
	if shown.is_single():
		return [chosen]
	var out: Array[CosmeticDefinition] = []
	var held: CosmeticDefinition = chosen if chosen.place() == "weapon" else null
	for c: CosmeticDefinition in shown.pieces():
		if c.place() == "weapon":
			if held == null:
				held = c
			if c != held:
				continue
		out.append(c)
	return out


func _dress() -> void:
	var on: Array[CosmeticDefinition] = _worn_there()
	var key: String = ""
	for c: CosmeticDefinition in on:
		key += "%s %s " % [c.id, wardrobe.has(c.id)]
	if key == _shown:
		return
	_shown = key
	_wanted = on
	for c: CosmeticDefinition in on:  # read aside: a theme new to him would hold the game up for a third of a second
		ResourceLoader.load_threaded_request(c.model)
	_stage.create_tween().tween_property(_stage, "modulate:a", 0.0, 0.12)
	set_process(true)


## Waits for the models, then dresses the figures.
func _process(_delta: float) -> void:
	if _wanted.any(func(c: CosmeticDefinition) -> bool: return ResourceLoader.load_threaded_get_status(c.model) == ResourceLoader.THREAD_LOAD_IN_PROGRESS):
		return
	set_process(false)
	var on: Array[CosmeticDefinition] = _wanted
	_wanted = []
	_models.assign(on.map(func(c: CosmeticDefinition) -> Resource: return ResourceLoader.load_threaded_get(c.model)))
	var both: Node3D = Node3D.new()
	_stage.show_scene(both, Vector3(0, 1.3, 6.0), Vector3(0, 1.13, 0), 23.0)
	for at: Vector2 in [Vector2(-0.73, 0.18), Vector2(0.73, 2.9)]:
		var hero: Node3D = (load(HeroPreview.MODEL) as PackedScene).instantiate()
		both.add_child(hero)
		CapeCloth.on(hero)
		hero.position.x = at.x
		hero.rotation.y = at.y
		_put_on(hero, on)
		var moves: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
		moves.get_animation("idle").loop_mode = Animation.LOOP_LINEAR
		moves.play("idle")
	_stage.create_tween().tween_property(_stage, "modulate:a", 1.0, 0.2)


func _put_on(hero: Node3D, on: Array[CosmeticDefinition]) -> void:
	var bones: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	if on.any(func(c: CosmeticDefinition) -> bool: return c.slot == "back"):
		HeroOutfit._show(bones, "Cloak", false)
	if not shown.is_single() and shown.totals(wardrobe).x == 0:  # nothing found yet: he is a shape himself
		for m: MeshInstance3D in hero.find_children("*", "MeshInstance3D", true, false):
			m.material_override = _dark
	for c: CosmeticDefinition in on:
		var before: Array[Node] = bones.get_children()
		if c.place() == "weapon":
			var bow: bool = c.slot == "bow"
			HeroOutfit.take_bow(hero, bow)
			var hand: BoneAttachment3D = BoneAttachment3D.new()
			bones.add_child(hand)
			hand.bone_name = Player3D.BOW_BONE if bow else Player3D.HAND_BONE
			var it: Node3D = (load(c.model) as PackedScene).instantiate()
			it.transform = HeroOutfit.bow_grip(hero) if bow else grip
			hand.add_child(it)
			CosmeticLook.finish(it, c)
		elif c.slot == "shield":
			HeroOutfit.hold_shield(hero, ItemDefinition.by_id("guardian_shield"), c)
		else:
			CosmeticLook._put_on(bones, c, 0.6)
			for own: String in c.hides:
				HeroOutfit._show(bones, own, false)
		if wardrobe.has(c.id):
			continue
		for n: Node in bones.get_children():
			if before.has(n):
				continue
			for m: Node in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
				var mesh: MeshInstance3D = m as MeshInstance3D
				for i: int in mesh.get_surface_override_material_count():
					mesh.set_surface_override_material(i, null)
				mesh.material_override = _dark
			for l: Node in n.find_children("*", "OmniLight3D", true, false) + n.find_children("*", "MultiMeshInstance3D", true, false):
				(l as Node3D).visible = false


# ---------------------------------------------------------------- the left page

func _paint_list(p: BookPage) -> void:
	if wardrobe == null:
		return
	var y: float = 0.0
	for t: CosmeticTheme in CosmeticTheme.load_all():
		_row(p, t, Rect2(1, y + 1, LEFT - 16, ROW - 2))
		y += ROW + GAP


func _row(p: BookPage, t: CosmeticTheme, r: Rect2) -> void:
	var n: Vector2i = t.totals(wardrobe)
	var on: bool = t == shown
	var lit: bool = p.over(r)
	var c: Color = t.light()
	var its: CosmeticDefinition = t.sign_piece()
	p.plate(r, Color(1, 0.85, 0.5, 0.1 if on else 0.05) if on or lit else Color(0, 0, 0, 0.18), Color(UiStyle.SELECTED_BORDER, 0.6 if on else 0.3) if on or lit else Color(1, 1, 1, 0.055))
	var f: Rect2 = Rect2(r.end.x - 175, r.position.y + 1, 174, r.size.y - 2)
	p.shade(f, Color(c, 0.0), Color(c, (0.4 if on or lit else 0.26) if n.x > 0 else 0.07), true)
	var face: Texture2D = icon("cosmetics/" + its.id)
	if face != null:
		var whole: Vector2 = face.get_size()
		p.draw_texture_rect_region(face, Rect2(r.end.x - 152, f.position.y, 146, f.size.y), Rect2(Vector2(0, CUT.get(t.id, 0.2) * whole.y), Vector2(whole.x, whole.x * f.size.y / 146.0)),
			Color.WHITE if wardrobe.has(its.id) else Color(0.03, 0.028, 0.025, 0.95))
	p.say(t.id, r.position + Vector2(18, 41), 24, UiStyle.TITLE if on or n.x == n.y else UiStyle.TEXT if n.x > 0 else UiStyle.TEXT_DIM, true)
	p.say("All %d looks are yours" % n.y if n.x == n.y else "Nothing found yet" if n.x == 0 else "%d of %d looks" % [n.x, n.y], r.position + Vector2(18, 65), 14, UiStyle.TEXT_DIM)
	if n.x == n.y:
		p.seal(r.position + Vector2(r.size.x - 18, 18), 9)
	p.spot(r, open_theme.bind(t))


# ---------------------------------------------------------------- the right page

func _paint() -> void:
	if wardrobe == null or shown == null:
		return
	var all: Vector2i = wardrobe.totals()
	say("All looks", Vector2(PAD, H - 50), 15, UiStyle.TEXT_DIM)
	say("%d of %d" % [all.x, all.y], Vector2(PAD + LEFT, H - 50), 15, UiStyle.TEXT, false, 2)
	bar(Rect2(PAD, H - 40, LEFT, 7), float(all.x) / all.y)
	var pieces: Array[CosmeticDefinition] = shown.pieces()
	var n: Vector2i = shown.totals(wardrobe)
	say(shown.id, Vector2(RX, 74), 38, UiStyle.TITLE, true)
	say(shown.line, Vector2(RX, 104), 18, Color(PROSE, 0.85), true)
	if pieces.size() <= MOST_IN_A_ROW:
		pips(Vector2(RX + RW, 62), pieces.map(func(c: CosmeticDefinition) -> bool: return wardrobe.has(c.id)))
	say("%d of %d" % [n.x, n.y], Vector2(RX + RW, 104), 16, UiStyle.TEXT_DIM, false, 2)
	plate(Rect2(RX, 126, RW, 384), INK_DARK, UiStyle.EDGE, 3, 8)
	var rows: int = 1 if pieces.size() <= MOST_IN_A_ROW else 2
	var many: int = ceili(pieces.size() / float(rows))
	var gap: float = 12.0 if rows == 1 else 10.0
	var card: Vector2 = Vector2((RW - (many - 1) * gap) / many, 168.0 if rows == 1 else 79.0)
	for i: int in pieces.size():
		var r: Rect2 = Rect2(Vector2(RX + i % many * (card.x + gap), 524 + i / many * (card.y + gap)), card)
		if rows == 1:
			_card(r, pieces[i])
		else:
			_low_card(r, pieces[i])
	_foot(Rect2(RX, H - 134, RW, 98))


func _edge(c: CosmeticDefinition, r: Rect2) -> Color:
	return UiStyle.SELECTED_BORDER if c == chosen else Color(c.light, 0.75 if over(r) else 0.35 if wardrobe.has(c.id) else 0.14)


func _card(r: Rect2, c: CosmeticDefinition) -> void:
	var mine: bool = wardrobe.has(c.id)
	plate(r, Color(0.17, 0.14, 0.105, 0.95) if over(r) else Color(0.13, 0.11, 0.085, 0.9), _edge(c, r))
	var m: Vector2 = Vector2(r.get_center().x, r.position.y + 66)
	glow(m, 80, Color(c.light, 0.4 if mine else 0.2))
	thing(icon("cosmetics/" + c.id), m, 116, mine)
	say_in(c.display_name, Vector2(m.x, r.position.y + 143), 18, r.size.x - 18, UiStyle.TITLE if c == chosen else UiStyle.TEXT if mine else UiStyle.TEXT_DIM, true, 1)
	say_in(("Worn now" if wardrobe.wears(c.id) else c.kind_line()) if mine else "Not yours yet", Vector2(m.x, r.position.y + 160), 12, r.size.x - 14, UiStyle.TEXT_DIM, false, 1)
	if mine:
		seal(r.position + Vector2(r.size.x - 18, 18), 9)
	spot(r, pick.bind(c), tell_look(c, mine))


func _low_card(r: Rect2, c: CosmeticDefinition) -> void:
	var mine: bool = wardrobe.has(c.id)
	plate(r, Color(0.17, 0.14, 0.105, 0.95) if over(r) else Color(0.13, 0.11, 0.085, 0.9), _edge(c, r))
	glow(r.get_center(), 46, Color(c.light, 0.4 if mine else 0.2))
	thing(icon("cosmetics/" + c.id), r.get_center(), 74, mine)
	if mine:
		seal(r.position + Vector2(r.size.x - 14, 14), 7)
	spot(r, pick.bind(c), tell_look(c, mine))


## The companion that the looks of the theme call, and the button that puts on all he has.
func _foot(r: Rect2) -> void:
	plate(r, Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.22))
	var pet: CosmeticDefinition = shown.companion()
	var end: float = r.end.x - 20.0
	if not shown.is_single() and not _his(shown).is_empty():
		button(Rect2(r.end - Vector2(184, 72), Vector2(164, 46)), "Take it off" if wears_all(shown) else "Wear it all" if shown.totals(wardrobe).x == shown.pieces().size() else "Wear what I have", wear_theme.bind(shown))
		end = r.end.x - 206.0
	if pet == null:
		say("This theme calls no companion.", r.position + Vector2(20, 45), 19, UiStyle.TEXT, true)
		say("Its looks are made to be worn together.", r.position + Vector2(20, 68), 15, UiStyle.TEXT_DIM)
		return
	var left: Array = Array(pet.of).filter(func(id: String) -> bool: return not wardrobe.has(id))
	var mine: bool = wardrobe.has(pet.id)
	say("FOR THE", r.position + Vector2(20, 45), 13, UiStyle.TEXT_DIM)
	say("WIDOW'S LOOKS" if shown.is_single() else "WHOLE THEME", r.position + Vector2(20, 64), 13, UiStyle.TEXT_DIM)
	look(Rect2(r.position + Vector2(142, 11), Vector2(76, 76)), pet, mine)
	say(pet.display_name, r.position + Vector2(236, 45), 24, UiStyle.TITLE if mine else UiStyle.TEXT, true)
	say("at your side now" if wardrobe.wears(pet.id) else "a companion that follows you", r.position + Vector2(236, 68), 15, UiStyle.TEXT_DIM)
	if not mine:
		say("%d more to go" % left.size(), Vector2(end, r.position.y + 55), 17, UiStyle.CAPTION, true, 2)
	elif shown.is_single():
		button(Rect2(r.end - Vector2(184, 72), Vector2(164, 46)), "Send it away" if wardrobe.wears(pet.id) else "Call it", _wear.bind(pet))
	else:
		say("Yours", Vector2(end, r.position.y + 55), 20, UiStyle.TITLE, true, 2)


func _paint_ground(p: BookPage) -> void:
	if shown == null:
		return
	var c: Color = shown.light()
	p.draw_rect(Rect2(Vector2.ZERO, p.size), INK_DARK)
	p.photo(soft(shown.place), Rect2(Vector2.ZERO, p.size), Color(0.5, 0.56, 0.6).lerp(c, 0.25) * Color(0.75, 0.75, 0.75, 1.0))
	p.shade(Rect2(0, 0, 560, p.size.y), Color(INK_DARK, 0.96), Color(INK_DARK, 0.0), true)
	p.shade(Rect2(0, p.size.y - 120, p.size.x, 120), Color(INK_DARK, 0.0), Color(INK_DARK, 0.8))
	p.glow(Vector2(655, 190), 300, Color(c, 0.42))
	for x: float in [543.0, 771.0]:
		p.draw_set_transform(Vector2(x, 352), 0.0, Vector2(1.0, 0.17))
		p.glow(Vector2.ZERO, 120, Color(0, 0, 0, 0.95))
	p.draw_set_transform(Vector2.ZERO)


## The chosen look: what it is, how it is earned and how far he is, and what can be done now.
func _paint_words(p: BookPage) -> void:
	if chosen == null:
		return
	var mine: bool = wardrobe.has(chosen.id)
	p.say_in(chosen.display_name, Vector2(27, 54), 34, 420, UiStyle.TITLE if mine else UiStyle.TEXT, true)
	p.say(chosen.kind_line(), Vector2(27, 80), 15, UiStyle.TEXT_DIM)
	p.para(chosen.line, Vector2(27, 116), 340, 19, PROSE, 3)
	p.say("YOURS" if mine else "HOW TO EARN IT", Vector2(27, 206), 13, UiStyle.SELECTED_BORDER if mine else UiStyle.TEXT_DIM)
	var y: float = 232.0 + p.para(chosen.how, Vector2(27, 232), 340, 18, UiStyle.TEXT_DIM if mine else UiStyle.TEXT, 3)
	if mine:
		p.button(Rect2(27, 318, 150, 44), "Take off" if wardrobe.wears(chosen.id) else "Wear", _wear.bind(chosen))
		return
	var far: Vector2i = progress(chosen)
	if far.y > 0:
		p.say("%d of %d" % [far.x, far.y], Vector2(327, 206), 15, UiStyle.TEXT, false, 2)
		p.bar(Rect2(27, y - 4, 300, 8), float(far.x) / far.y)
	var way: Array = way_to(chosen)
	if not way.is_empty():
		p.button(Rect2(27, 318, 186, 44), way[0], way[1])


## How far he is on the way to a look: (done, all); (0, 0) = it can't be counted.
func progress(c: CosmeticDefinition) -> Vector2i:
	return Vector2i(mini(wardrobe.felled_for(c), int(c.number)), int(c.number)) if c.source == "fell" else Vector2i.ZERO


## Where the journal can lead him from a look he has not: [words of the button, what it does], or nothing.
func way_to(c: CosmeticDefinition) -> Array:
	if c.source == "fell":
		for s: CollectionSet in CollectionSet.load_all():
			for i: int in s.entries.size():
				if c.of[0] == s.entries[i]["id"]:
					return ["To the creature", func() -> void: set_wanted.emit(s, i)]
	return []
