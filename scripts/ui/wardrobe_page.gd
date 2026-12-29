class_name WardrobePage
extends WoodPanel
## The Cosmetics of the character window: the looks he owns, apart from the backpack. On the left he stands in what he wears,
## its seven places round him and the chosen look; on the right everything there is, by place: what he
## has not is a dark shape, and the card says how it is earned. A click puts a look on, another takes it off. Rules: Wardrobe.

const PAD: float = 34.0
const LEFT: float = 500.0
const STAGE: Rect2 = Rect2(PAD + 92, 74, LEFT - 184, 520)
const TILE: float = 114.0
const GAP: float = 11.0
const COLUMNS: int = 7
const SIDE: float = 78.0
const TABS: Dictionary[String, String] = {"": "All", "head": "Heads", "shoulders": "Shoulders", "back": "Backs", "body": "Outfits", "weapon": "Weapons", "shield": "Shields", "companion": "Companions"}
const NAMES: Dictionary[String, String] = {"head": "Head", "shoulders": "Shoulders", "back": "Back", "body": "Outfit", "weapon": "Weapon", "shield": "Shield", "companion": "Companion"}

var player: Player3D
var wardrobe: Wardrobe
var tab: String = ""
var chosen: CosmeticDefinition
var _page: BookPage
var _grid: BookPage
var _scroll: ScrollContainer
var _preview: HeroPreview


static func open_page(p_player: Player3D, p_size: Vector2, tip: TooltipCard) -> WardrobePage:
	var w: WardrobePage = WardrobePage.new()
	w.padding = 0
	w.player = p_player
	w.wardrobe = p_player.wardrobe
	w.custom_minimum_size = p_size
	w._make(p_size, tip)
	return w


func _make(room: Vector2, tip: TooltipCard) -> void:
	_page = BookPage.new()
	_page._brush = _paint_page
	_page.custom_minimum_size = room
	_page.tip = tip
	add_child(_page)
	_preview = HeroPreview.new()
	_preview.position = STAGE.position
	_preview.size = STAGE.size
	_page.add_child(_preview)
	_preview.setup(player)
	_scroll = ScrollContainer.new()
	_scroll.position = Vector2(PAD + LEFT + 40, 118)
	_scroll.size = Vector2(COLUMNS * (TILE + GAP) + 12, room.y - 118 - 26)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_page.add_child(_scroll)
	_grid = BookPage.new()
	_grid._brush = _paint_grid
	_grid.tip = tip
	_grid.mouse_filter = Control.MOUSE_FILTER_PASS
	_scroll.add_child(_grid)
	wardrobe.changed.connect(refresh)
	show_tab("")


func set_live(on: bool) -> void:
	_preview.set_live(on)
	if on:
		_face()
		refresh()


func refresh() -> void:
	_page.queue_redraw()
	_grid.queue_redraw()


func looks() -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = []
	for c: CosmeticDefinition in CosmeticDefinition.load_all().values():
		if tab == "" or c.place() == tab:
			out.append(c)
	return out


func show_tab(place: String) -> void:
	tab = place
	_grid.custom_minimum_size = Vector2(COLUMNS * (TILE + GAP) - GAP, ceilf(looks().size() / float(COLUMNS)) * (TILE + GAP) - GAP + 4.0)
	_scroll.scroll_vertical = 0
	refresh()


## A click on a look: chosen; his own is put on, or taken off when it was on already.
func pick(piece: CosmeticDefinition) -> void:
	chosen = piece
	if wardrobe.has(piece.id):
		if wardrobe.wears(piece.id):
			wardrobe.take_off(piece.id)
		else:
			wardrobe.wear(piece.id)
	_face()
	refresh()


## Turns him so that the chosen look is seen, and gives him its weapon in the hand.
func _face() -> void:
	var weapon: bool = chosen != null and chosen.place() == "weapon" and wardrobe.wears(chosen.id)
	_preview.showing = chosen if weapon else null
	_preview.refresh()
	_preview.turn(2.75 if chosen != null and chosen.slot == "back" else -0.3)


## What a place shows: for weapons the look of what is in his hand, else the first he has chosen.
func _worn_in(place: String) -> CosmeticDefinition:
	if place != "weapon":
		return wardrobe.worn_at(place)
	var held: ItemDefinition = player.tools.selected_item()
	var now: CosmeticDefinition = wardrobe.look_of(held.weapon) if held != null else null
	for key: String in wardrobe.worn:
		if now == null and key.begins_with("kind:"):
			now = wardrobe.worn_at(key)
	return now


# ---------------------------------------------------------------- painting

func _paint_page(p: BookPage) -> void:
	p.say("Cosmetics", Vector2(PAD + LEFT * 0.5, 50), 34, UiStyle.TITLE, true, 1)
	var mid: Vector2 = STAGE.position + STAGE.size * Vector2(0.5, 0.5)
	p.glow(mid, 250, Color(1.0, 0.76, 0.44, 0.14))
	p.draw_set_transform(Vector2(mid.x, STAGE.end.y - 44), 0.0, Vector2(1.0, 0.22))
	p.glow(Vector2.ZERO, 150, Color(0, 0, 0, 0.9))
	p.draw_set_transform(Vector2.ZERO)
	var k: int = 0
	for place: String in NAMES:
		var r: Rect2 = Rect2(PAD if k < 4 else PAD + LEFT - SIDE, 108 + (k % 4) * 116, SIDE, SIDE)
		var now: CosmeticDefinition = _worn_in(place)
		if now != null:
			_tile(p, r, now)
			p.spot(r, pick.bind(now), p.tell_look(now, true, "Click – take it off"))
		else:
			p.plate(r, UiStyle.SLOT_EMPTY_BG, Color(UiStyle.SELECTED_BORDER, 0.5) if p.over(r) else UiStyle.SLOT_EMPTY_BORDER)
			p.spot(r, show_tab.bind(place), p.tell_words(NAMES[place], "Nothing worn over it"))
		p.say(NAMES[place], Vector2(r.get_center().x, r.end.y + 18), 14, UiStyle.TEXT_DIM, true, 1)
		k += 1
	_paint_chosen(p)
	var x: float = PAD + LEFT + 40
	p.draw_line(Vector2(x - 22, 40), Vector2(x - 22, p.size.y - 40), UiStyle.RULE, 1.0)
	var all: Vector2i = wardrobe.totals()
	p.say("%d of %d looks" % [all.x, all.y], Vector2(p.size.x - PAD, 48), 18, UiStyle.TEXT_DIM, true, 2)
	p.say("Looks only – what you wear for its strength stays under them.", Vector2(x, 48), 17, Color(BookPage.PROSE, 0.8), true)
	for place: String in TABS:
		var t: Vector2i = wardrobe.totals(place)
		var w: float = MapView.map_font().get_string_size(TABS[place], HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + 44.0
		var r: Rect2 = Rect2(x, 68, w, 36)
		var on: bool = tab == place
		p.plate(r, Color(0.36, 0.28, 0.16, 0.98) if on else Color(0.3, 0.24, 0.17, 0.95) if p.over(r) else Color(0.2, 0.16, 0.12, 0.9), Color(UiStyle.SELECTED_BORDER, 0.6 if on else 0.18))
		p.say(TABS[place], r.position + Vector2(12, 24), 17, UiStyle.TITLE if on else UiStyle.TEXT, true)
		p.say(str(t.x), Vector2(r.end.x - 11, r.position.y + 24), 14, UiStyle.TEXT_DIM, false, 2)
		p.spot(r, show_tab.bind(place))
		x += w + 5.0


## Under him: the chosen look, what it is, how it came or how it is earned.
func _paint_chosen(p: BookPage) -> void:
	var top: float = STAGE.end.y + 14.0
	var r: Rect2 = Rect2(PAD, top, LEFT, p.size.y - top - 26)
	p.plate(r, Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.2))
	if chosen == null:
		p.para("Choose a look on the right. What you have not is a dark shape: point at it to learn how it is earned.", r.position + Vector2(40, r.size.y * 0.5 - 12), LEFT - 80, 18, UiStyle.TEXT_DIM, 3, true)
		return
	var mine: bool = wardrobe.has(chosen.id)
	p.say_in(chosen.display_name, r.position + Vector2(18, 36), 26, LEFT - 160, UiStyle.TITLE if mine else UiStyle.TEXT_DIM, true)
	p.say(chosen.kind_line(), r.position + Vector2(18, 58), 14, UiStyle.TEXT_DIM)
	if mine:
		p.button(Rect2(r.end.x - 126, r.position.y + 16, 110, 38), "Take off" if wardrobe.wears(chosen.id) else "Wear", pick.bind(chosen))
	p.para(chosen.line, r.position + Vector2(18, 86), LEFT - 36, 17, BookPage.PROSE, 2)
	p.para(chosen.how, r.position + Vector2(18, 112), LEFT - 36, 15, UiStyle.TEXT_DIM, 2, false, false)


func _tile(p: BookPage, r: Rect2, piece: CosmeticDefinition) -> void:
	var mine: bool = wardrobe.has(piece.id)
	var c: Color = piece.light
	var on: bool = wardrobe.wears(piece.id)
	p.plate(r, Color(0.13, 0.11, 0.09, 0.95) if p.over(r) else Color(0.08, 0.07, 0.06, 0.92), UiStyle.SELECTED_BORDER if on else Color(1, 1, 1, 0.5) if piece == chosen else Color(c, 0.35 if mine else 0.12))
	p.glow(r.get_center(), r.size.x * 0.5, Color(c, (0.5 if p.over(r) else 0.38) if mine else 0.2))
	p.thing(BookPage.icon("cosmetics/" + piece.id), r.get_center(), r.size.x - 10.0, mine)
	if on:
		p.seal(r.position + Vector2(r.size.x - 13, 13), 7)
	elif wardrobe.fresh.has(piece.id):
		p.draw_circle(r.position + Vector2(r.size.x - 13, 13), 5, UiStyle.ENCHANT, true, -1.0, true)


func _paint_grid(p: BookPage) -> void:
	var all: Array[CosmeticDefinition] = looks()
	for i: int in all.size():
		var r: Rect2 = Rect2((i % COLUMNS) * (TILE + GAP) + 1, (i / COLUMNS) * (TILE + GAP) + 1, TILE, TILE)
		var piece: CosmeticDefinition = all[i]
		var mine: bool = wardrobe.has(piece.id)
		_tile(p, r, piece)
		p.spot(r, pick.bind(piece), _tell.bind(piece, mine))


func _tell(beside: Rect2, piece: CosmeticDefinition, mine: bool) -> void:
	_grid.tip.show_look(piece, beside, mine, "" if not mine else "Click – take it off" if wardrobe.wears(piece.id) else "Click – wear it")
	wardrobe.seen(piece.id)
