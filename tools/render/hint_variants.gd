extends RefCounted
## PROPOSALS, not in the game: how the player is told of crafting by hand (its key) when Bram asks for the first bench.
##   Godot --path . --resolution 1920x1080 -- --shots=/abs/dir --only=hint_variants --lazy

const GOLD: Color = UiStyle.SELECTED_BORDER
const KEY: StringName = &"toggle_crafting"
const NEEDS: Array = [["branch", 4, 4], ["stone", 3, 1], ["plant_fiber", 4, 2]]

var s: Showcase
var book: BookPage


func run(p_s: Showcase) -> void:
	s = p_s
	s.main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	s.player.health.invulnerable = true
	var qw: QuestWorld3D = s.main.quests
	s.main.story.begin()
	for rec: Dictionary in s.main.base.pieces.duplicate():
		s.main.base.remove(rec)
	s.main._wake_up()
	await s._physics(60)
	ShowcaseOaths._shown = ["tale_stone"]
	if OS.get_cmdline_user_args().has("--story"):  # the wolves too
		print("prologue: ", await ShowcaseOaths._play(s, qw, QuestDefinition.by_id("tale_stone")))
	else:
		qw.log.quests["tale_stone"] = {"state": "ready", "steps": [1, 1, 5], "choice": ""}
		qw._hand_in(QuestDefinition.by_id("tale_stone"), "")
	ShowcaseOaths._shown = ["none"]
	await ShowcaseOaths._talk(s, qw, "bram", "tale_bench")
	await s._save("bench_offer")
	qw._on_answered("accept")
	for n: Array in NEEDS:
		s.player.inventory.add(ItemDefinition.by_id(n[0]), n[2])
	var a: Vector3 = qw.actors["bram"].global_position
	await s._go(qw.free_spot(Vector2(a.x - 1.5, a.z + 1.8), 0.45), 10.0)
	s.main.clock.time = 0.3
	s.main.announcer.visible = false
	s.player.face(Vector2(1.5, -1.8))
	await s._frames(60)
	for v: Array in [["hint_A_banner", _banner], ["hint_B_card", _card], ["hint_C_button", _button], ["hint_D_quest", _quest], ["hint_E_bar", _bar]]:
		var layer: CanvasLayer = CanvasLayer.new()
		layer.layer = 80
		s.main.add_child(layer)
		book = BookPage.new()
		book.size = s.get_viewport().get_visible_rect().size
		book._brush = v[1]
		layer.add_child(book)
		await s._frames(12)
		await s._save(v[0])
		layer.queue_free()


func _key(at: Vector2, r: float) -> void:
	UiStyle.draw_action(book, at, KEY, r)


## Words with the key in the middle of them; returns nothing, centred on `at`.
func _with_key(before: String, after: String, at: Vector2, fs: int, color: Color, serif: bool = true, centred: bool = true) -> void:
	var font: Font = MapView.map_font() if serif else ThemeDB.fallback_font
	var a: float = font.get_string_size(before, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var b: float = font.get_string_size(after, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var r: float = fs * 0.72
	var x: float = at.x - ((a + b + r * 2.0 + 20.0) * 0.5 if centred else 0.0)
	for w: Array in [[before, x], [after, x + a + r * 2.0 + 20.0]]:
		book.draw_string_outline(font, Vector2(w[1], at.y), w[0], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0, 0, 0, 0.75))
		book.draw_string(font, Vector2(w[1], at.y), w[0], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, color)
	_key(Vector2(x + a + 10.0 + r, at.y - fs * 0.33), r)


func _slot_of(id: String) -> Rect2:
	var n: Control = s.main.find_child(id, true, false) as Control
	return n.get_global_rect()


## A: the great words we have for a new level or place, once, with the key in the line below.
func _banner(_b: BookPage) -> void:
	var c: Vector2 = Vector2(book.size.x * 0.5, 150.0)
	for k: int in 9:
		var h: float = 112.0 - k * 9.0
		for side: float in [-1.0, 1.0]:
			book.draw_polygon(PackedVector2Array([c + Vector2(side * 520, 56 - h * 0.5), c + Vector2(0, 56 - h * 0.5), c + Vector2(0, 56 + h * 0.5), c + Vector2(side * 520, 56 + h * 0.5)]),
				PackedColorArray([Color(0, 0, 0, 0), Color(0.03, 0.02, 0.01, 0.1), Color(0.03, 0.02, 0.01, 0.1), Color(0, 0, 0, 0)]))
	for y: float in [2.0, 112.0]:
		for side: float in [-1.0, 1.0]:
			book.draw_polyline_colors(PackedVector2Array([c + Vector2(side * 16.0, y), c + Vector2(side * 330, y)]), PackedColorArray([Color(GOLD, 0.9), Color(GOLD, 0.0)]), 2.0, true)
		UiStyle.draw_diamond(book, c + Vector2(0, y), 9.0)
	var font: Font = MapView.map_font()
	var w: float = font.get_string_size("Crafting by Hand", HORIZONTAL_ALIGNMENT_LEFT, -1, 46).x
	book.draw_string_outline(font, c + Vector2(-w * 0.5, 58), "Crafting by Hand", HORIZONTAL_ALIGNMENT_LEFT, -1, 46, 8, Color(0, 0, 0, 0.75))
	book.draw_string(font, c + Vector2(-w * 0.5, 58), "Crafting by Hand", HORIZONTAL_ALIGNMENT_LEFT, -1, 46, UiStyle.TITLE)
	_with_key("Press", "to make things with your own hands", c + Vector2(0, 92), 21, UiStyle.CAPTION)


## B: a small page on the left with what it is about; it stays till the Crafting page was opened.
func _card(_b: BookPage) -> void:
	var r: Rect2 = Rect2(28, 330, 430, 232)
	book.plate(r, Color(0.05, 0.045, 0.04, 0.97), Color(GOLD, 0.45), 7, 14)
	book.glow(r.position + Vector2(352, 78), 78, Color(1.0, 0.7, 0.3, 0.3))
	book.thing(BookPage.icon("workbench"), r.position + Vector2(352, 80), 132)
	book.say("GOOD TO KNOW", r.position + Vector2(24, 34), 13, GOLD)
	book.say_in("Crafting by Hand", r.position + Vector2(24, 72), 30, 270, UiStyle.TITLE, true)
	book.para("What needs no station you make with your own hands, anywhere.", r.position + Vector2(24, 104), 250, 17)
	book.line(r.position + Vector2(24, 176), r.size.x - 48)
	_with_key("Press", "to open Crafting", r.position + Vector2(24, 209), 20, UiStyle.TEXT, true, false)


## C: a bubble at the button itself, which shines till it is used once.
func _button(_b: BookPage) -> void:
	var b: Rect2 = _slot_of("Crafting")
	book.glow(b.get_center(), 74, Color(1.0, 0.75, 0.3, 0.55))
	for k: int in 3:
		var ring: StyleBoxFlat = UiStyle.box(Color.TRANSPARENT, Color(GOLD, [1.0, 0.45, 0.18][k]), 3 - mini(k, 2), 9 + k * 5)
		ring.draw_center = false
		book.draw_style_box(ring, b.grow(2 + k * 6))
	var r: Rect2 = Rect2(b.get_center().x - 190, b.position.y - 156, 380, 122)
	book.plate(r, Color(0.07, 0.055, 0.04, 0.985), Color(GOLD, 0.6), 7, 14)
	var tip: Vector2 = Vector2(b.get_center().x, b.position.y - 18)
	book.draw_colored_polygon(PackedVector2Array([tip + Vector2(-13, -17), tip + Vector2(13, -17), tip]), Color(0.07, 0.055, 0.04))
	book.draw_polyline(PackedVector2Array([tip + Vector2(-13, -16), tip, tip + Vector2(13, -16)]), Color(GOLD, 0.6), 1.5, true)
	book.say_in("Make things by hand", r.position + Vector2(24, 42), 25, 330, UiStyle.TITLE, true)
	book.say_in("The Workbench needs no station.", r.position + Vector2(24, 67), 16, 330, UiStyle.TEXT_DIM)
	_with_key("Press", "or click here", r.position + Vector2(24, 101), 19, UiStyle.TEXT, true, false)


## D: one quiet line under the step of the quest itself.
func _quest(_b: BookPage) -> void:
	var t: Control = s.main.quest_tracker
	var at: Vector2 = t.global_position + Vector2(26, t.custom_minimum_size.y + 4)
	var r: Rect2 = Rect2(at, Vector2(286, 40))
	book.plate(r, Color(0.05, 0.045, 0.04, 0.78), Color(GOLD, 0.4), 6, 6)
	_with_key("", "Open Crafting", at + Vector2(4, 27), 19, UiStyle.CAPTION, true, false)


## E: over the action bar: the thing, what is still missing, and the key.
func _bar(_b: BookPage) -> void:
	var size: Vector2 = Vector2(600, 92)
	var r: Rect2 = Rect2(Vector2((book.size.x - size.x) * 0.5, book.size.y - 330), size)
	book.plate(r, Color(0.05, 0.045, 0.04, 0.94), Color(GOLD, 0.45), 7, 12)
	book.thing(BookPage.icon("workbench"), r.position + Vector2(54, 46), 78)
	book.say("Workbench", r.position + Vector2(104, 36), 23, UiStyle.TITLE, true)
	var x: float = 104.0
	for n: Array in NEEDS:
		var full: bool = n[2] >= n[1]
		book.thing(BookPage.icon(n[0]), r.position + Vector2(x + 13, 63), 30)
		book.say("%d / %d" % [n[2], n[1]], r.position + Vector2(x + 33, 69), 16, UiStyle.GOOD if full else UiStyle.TEXT)
		x += 96.0
	book.draw_line(r.position + Vector2(408, 18), r.position + Vector2(408, 74), UiStyle.RULE, 1.0)
	_with_key("", "Craft by hand", r.position + Vector2(418, 53), 19, UiStyle.CAPTION, true, false)
