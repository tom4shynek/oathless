class_name QuestJournal
extends GameWindow
## The journal (its button by the backpack, no key of its own): a book with four parts, the Quests (JournalQuests), the
## Collections (JournalCollections), the Cosmetics (JournalCosmetics) and the Tips read so far (JournalTips), and over it the feast when a whole set is claimed (CollectionFeast).

signal show_on_map(quest: QuestDefinition)

const ACTION: StringName = &"toggle_journal"
## The book, and its two pages: the left from PAD, LEFT wide, the right from RX, RW wide.
const W: float = 1400.0
const H: float = 840.0
const PAD: float = 36.0
const LEFT: float = 360.0
const RX: float = PAD + LEFT + 60.0
const RW: float = W - RX - PAD
const HALVES: PackedStringArray = ["Quests", "Collections", "Cosmetics", "Tips"]

var log: QuestLog
var collections: Collections
var quests: JournalQuests = JournalQuests.new()
var sets: JournalCollections = JournalCollections.new()
var looks: JournalCosmetics = JournalCosmetics.new()
var hints: JournalTips = JournalTips.new()
var feast: CollectionFeast
## 0 = Quests, 1 = Collections, 2 = Cosmetics, 3 = Tips
var half: int = 0
## Which quests are shown: 0 active, 1 ready to hand in, 2 done.
var tab: int:
	get:
		return quests.tab
	set(v):
		quests.tab = v
var chosen: QuestDefinition:
	get:
		return quests.chosen
	set(v):
		quests.chosen = v
var _head: BookPage


func action() -> StringName:
	return ACTION


func keys() -> Array[Key]:
	return []  # J belongs to fighting and gathering


func setup(p_log: QuestLog, p_collections: Collections = null, wardrobe: Wardrobe = null) -> void:
	log = p_log
	quests.log = p_log
	log.tracking_changed.connect(func() -> void:
		if is_open:
			_refresh())
	collections = p_collections
	if collections != null:
		sets.setup(collections, wardrobe)
		collections.changed.connect(_head.queue_redraw)
		if wardrobe != null:
			looks.setup(wardrobe, collections, log)


func _build() -> Control:
	var book: WoodPanel = WoodPanel.make(0)
	book.custom_minimum_size = Vector2(W, H)
	var pages: Control = Control.new()
	pages.custom_minimum_size = Vector2(W, H)
	book.add_child(pages)
	for half_page: BookPage in [quests, sets, looks, hints]:
		half_page.size = Vector2(W, H)
		pages.add_child(half_page)
	quests.show_on_map.connect(func(q: QuestDefinition) -> void: show_on_map.emit(q))
	sets.claim_wanted.connect(_claim)
	looks.set_wanted.connect(func(s: CollectionSet, at: int) -> void:
		open_half(1)
		if s != null:
			sets.open_set(s, at))
	looks.quest_wanted.connect(func(q: QuestDefinition) -> void:
		quests._open_tab(1 if log.state(q.id) == "ready" else 0)
		quests.open_quest(q)
		open_half(0))
	_head = BookPage.new()
	_head._brush = _paint_head
	_head.size = Vector2(PAD + LEFT + 10, 140)
	pages.add_child(_head)
	return book


func _ready() -> void:
	super()
	for page: BookPage in [quests, sets, quests._list, looks, looks._list, looks._words]:
		page.tip = tip
	feast = CollectionFeast.new()
	feast.tip = tip
	_dim.add_child(feast)


func _opened() -> void:
	if collections != null and not collections.waiting().is_empty():  # something waits: straight to it
		half = 1
		sets.chosen = null
	_refresh()


func set_open(open: bool) -> void:
	super(open)
	if not open:
		if feast != null:
			feast.close()
		looks.sleep()
		BookPage.forget()


func _unhandled_input(event: InputEvent) -> void:
	if is_open and feast.visible and event.is_action_pressed(&"ui_cancel"):  # Esc leaves the feast first
		feast.close()
		get_viewport().set_input_as_handled()
		return
	super(event)


func open_half(i: int) -> void:
	half = i
	if i == 1:
		sets.chosen = null
	_refresh()


func _refresh() -> void:
	quests.visible = half == 0
	sets.visible = half == 1
	looks.visible = half == 2
	hints.visible = half == 3
	if half != 2:
		looks.sleep()
	[quests, sets, looks, hints][half].refresh()
	_head.queue_redraw()


func _claim(whose: CollectionSet) -> void:
	if collections.claim(whose):
		feast.show_set(whose, collections)
		sets.open_set(whose)


func _paint_head(page: BookPage) -> void:
	page.draw_line(Vector2(PAD + LEFT + 30, 44), Vector2(PAD + LEFT + 30, H - 44), UiStyle.RULE, 1.0)  # the fold of the book
	UiStyle.draw_diamond(page, Vector2(PAD + LEFT + 30, H * 0.5), 5.0)
	page.say("Journal", Vector2(PAD, 74), 38, UiStyle.TITLE, true)
	for i: int in HALVES.size():
		if i == 1 and collections == null or i == 2 and looks.wardrobe == null or i == 3 and hints.tips == null:
			continue
		var r: Rect2 = Rect2(PAD + i * 91, 96, 87, 38)
		var on: bool = i == half
		var lit: bool = page.over(r)
		page.plate(r, Color(0.36, 0.28, 0.16, 0.98) if on else Color(0.28, 0.22, 0.16, 0.85) if lit else Color(0.2, 0.16, 0.12, 0.7),
			Color(UiStyle.SELECTED_BORDER, 0.55) if on else Color(0.95, 0.84, 0.6, 0.4 if lit else 0.16))
		page.say_in(HALVES[i], r.get_center() + Vector2(0, 6), 17, r.size.x - 6, UiStyle.TITLE if on else UiStyle.TEXT if lit else UiStyle.TEXT_DIM, true, 1)
		if i == 1 and not collections.waiting().is_empty():
			page.draw_circle(Vector2(r.end.x - 6, r.position.y + 4), 5.0, UiStyle.SELECTED_BORDER, true, -1.0, true)
		page.spot(r, open_half.bind(i))
