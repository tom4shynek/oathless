class_name ShopWindow
extends GameWindow
## What the wandering merchant carries today: he himself on the left, the day's looks on cards with their prices, his coins.
## Opened from the talk with him (open_at); what is sold and when is MerchantStall.

const W: float = 1360.0
const H: float = 640.0
const PAD: float = 36.0
const FACE: Rect2 = Rect2(36, 36, 380, 568)
const X: float = 452.0

var stall: MerchantStall
var npc: NpcDefinition
var _page: BookPage
var _stage: LiveStage
var _front: BookPage


func setup(p_stall: MerchantStall) -> void:
	stall = p_stall
	stall.changed.connect(_redraw)
	stall.inventory.changed.connect(func(_id: String, _total: int) -> void: _redraw())
	stall.wardrobe.changed.connect(_redraw)


func open_at(who: NpcDefinition) -> void:
	npc = who
	stall.met = true
	set_open(true)


func _opened() -> void:
	if npc != null:
		_stage.show_person(npc)
	_redraw()


func set_open(open: bool) -> void:
	super(open)
	if not open and _stage != null:
		_stage.clear()


func _unhandled_input(event: InputEvent) -> void:
	if is_open and (event.is_action_pressed(InputProvider.INTERACT, false) or event.is_action_pressed(&"ui_cancel")):
		set_open(false)
		get_viewport().set_input_as_handled()


func _build() -> Control:
	var panel: WoodPanel = WoodPanel.make(0)
	panel.custom_minimum_size = Vector2(W, H)
	_page = BookPage.new()
	_page._brush = _paint_page
	_page.custom_minimum_size = Vector2(W, H)
	panel.add_child(_page)
	_stage = LiveStage.new()
	_stage.position = FACE.position + Vector2(1, 90)
	_stage.size = FACE.size - Vector2(2, 91)
	_page.add_child(_stage)
	_front = _page.leaf(FACE, _paint_front)
	return panel


func _ready() -> void:
	super()
	_page.tip = tip


func _redraw() -> void:
	if is_open:
		_page.queue_redraw()
		_front.queue_redraw()


func _paint_page(p: BookPage) -> void:
	if npc == null:
		return
	p.plate(FACE, Color(0.06, 0.05, 0.045), UiStyle.EDGE, 5)
	p.glow(FACE.get_center() + Vector2(0, 40), 260, Color(1.0, 0.72, 0.4, 0.3))
	p.say("Today's wares", Vector2(X, 72), 36, UiStyle.TITLE, true)
	p.say("New ones every morning, at the next stop.", Vector2(X, 100), 17, Color(BookPage.PROSE, 0.8), true)
	var coin: Rect2 = Rect2(W - PAD - 150, 42, 150, 52)
	p.plate(coin, Color(0, 0, 0, 0.3), Color(UiStyle.SELECTED_BORDER, 0.3))
	p.thing(BookPage.icon(MerchantStall.COIN), coin.position + Vector2(30, 26), 40)
	p.say(str(stall.coins()), Vector2(coin.end.x - 16, coin.position.y + 35), 25, UiStyle.TITLE, true, 2)
	var w: float = (W - PAD - X - (MerchantStall.OFFERS - 1) * 14.0) / MerchantStall.OFFERS
	if stall.offers.is_empty():
		p.plate(Rect2(X, 124, W - PAD - X, 480), Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.2))
		p.para("You have bought every look I ever carried. I shall have to find an honest trade.", Vector2(X + 180, 340), W - PAD - X - 360, 22, BookPage.PROSE, 3, true)
	for i: int in stall.offers.size():
		_card(p, Rect2(X + i * (w + 14.0), 124, w, 480), CosmeticDefinition.by_id(stall.offers[i]))


func _paint_front(p: BookPage) -> void:
	if npc == null:
		return
	p.shade(Rect2(1, 0, p.size.x - 2, 130), Color(0.06, 0.05, 0.045), Color(0.06, 0.05, 0.045, 0))
	p.say(npc.display_name, Vector2(p.size.x * 0.5, 52), 32, UiStyle.TITLE, true, 1)
	p.say(npc.title, Vector2(p.size.x * 0.5, 78), 16, UiStyle.TEXT_DIM, false, 1)
	p.shade(Rect2(1, p.size.y - 150, p.size.x - 2, 149), Color(0.06, 0.05, 0.045, 0), Color(0.06, 0.05, 0.045))
	p.para("“%s”" % npc.idle_lines[maxi(stall.day, 0) % npc.idle_lines.size()], Vector2(30, p.size.y - 58), p.size.x - 60, 18, BookPage.PROSE, 2, true)


func _card(p: BookPage, r: Rect2, piece: CosmeticDefinition) -> void:
	var sold: bool = stall.wardrobe.has(piece.id)
	p.plate(r, Color(0.075, 0.065, 0.055, 0.96), Color(piece.light, 0.5 if p.over(r) and not sold else 0.25), 7, 6)
	var c: Vector2 = Vector2(r.get_center().x, r.position.y + 150)
	p.glow(c, 156, Color(piece.light, 0.12 if sold else 0.4))
	p.thing(BookPage.icon("cosmetics/" + piece.id), c, 268)
	p.spot(r, Callable(), p.tell_look(piece))
	p.say_in(piece.display_name, Vector2(c.x, r.position.y + 320), 23, r.size.x - 24, UiStyle.TITLE, true, 1)
	p.say_in(piece.kind_line(), Vector2(c.x, r.position.y + 342), 14, r.size.x - 24, UiStyle.TEXT_DIM, false, 1)
	p.para(piece.line, Vector2(r.position.x + 18, r.position.y + 370), r.size.x - 36, 16, BookPage.PROSE, 2, true)
	if sold:
		p.shade(Rect2(r.position + Vector2(1, 1), Vector2(r.size.x - 2, 286)), Color(0.05, 0.04, 0.03, 0.55), Color(0.05, 0.04, 0.03, 0.15))
	_pay(p, Rect2(r.position.x + 18, r.end.y - 62, r.size.x - 36, 46), piece, sold)


## The price on a button; dull when he can't pay, "Yours" when it was bought.
func _pay(p: BookPage, r: Rect2, piece: CosmeticDefinition, sold: bool) -> void:
	var f: int = 21 if r.size.y > 40 else 16
	if sold:
		p.say("Yours", r.get_center() + Vector2(0, f * 0.35), f, UiStyle.GOOD, true, 1)
		return
	var can: bool = stall.can_buy(piece.id)
	var on: bool = p.over(r) and can
	p.plate(r, Color(0.48, 0.37, 0.19) if on else Color(0.38, 0.29, 0.15) if can else Color(0.12, 0.1, 0.08, 0.8), Color(UiStyle.SELECTED_BORDER, 1.0 if on else 0.7 if can else 0.1))
	var side: float = r.size.y - 12.0
	p.thing(BookPage.icon(MerchantStall.COIN), Vector2(r.get_center().x - f * 0.9 - 4, r.get_center().y), side)
	p.say(str(piece.price()), Vector2(r.get_center().x + side * 0.5 - f * 0.4, r.get_center().y + f * 0.35), f, UiStyle.TITLE if can else UiStyle.BAD, true)
	p.spot(r, stall.buy.bind(piece.id) if can else Callable(), p.tell_look(piece, true, "Click – buy it" if can else "You have not enough coins"))
