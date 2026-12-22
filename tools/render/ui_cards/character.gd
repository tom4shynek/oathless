extends "res://tools/render/ui_cards/card.gd"
## The character with the backpack.

const L: PackedStringArray = ["head", "chest", "hands", "legs", "feet"]
const R: PackedStringArray = ["amulet", "ring_1", "ring_2", "shield"]


func variants() -> Dictionary:
	return {"A_book": _book, "B_stage": _stage_page, "C_detail": _detail}


func _worn(p: BookPage, place: String, r: Rect2) -> void:
	cell(p, r, worn(place))
	if worn(place) == null:
		p.thing(BookPage.icon(CharacterWindow.GHOSTS[place]), r.get_center(), r.size.x - 14, false)


func _shelves(p: BookPage, at: Vector2, width: float, side: float, gap: float, most: Dictionary = {}) -> float:
	var y: float = at.y
	var per: int = int((width + gap) / (side + gap))
	var all: Dictionary = by_kind()
	for kind: String in all:
		var things: Array = all[kind]
		cap(p, kind, Vector2(at.x, y))
		p.say(str(things.size()), Vector2(at.x + width, y), 14, DIM, false, 2)
		p.draw_line(Vector2(at.x + 150, y - 5), Vector2(at.x + width - 30, y - 5), UiStyle.RULE, 1.0)
		y += 12
		var rows: int = maxi(ceili(things.size() / float(per)), 1)
		for i: int in rows * per:
			var st: ItemStack = things[i] if i < things.size() else null
			cell(p, Rect2(at.x + i % per * (side + gap), y + i / per * (side + gap), side, side), st.item if st != null else null, st.amount if st != null else 1)
		y += rows * (side + gap) + 24
	return y


# ---------------------------------------------------------------- A: the journal's sister

func _book() -> void:
	open()
	var r: Rect2 = Rect2(36, 84, 640, H - 120)
	over(r, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, r.size), "homestead", Color(0.62, 0.58, 0.5))
		p.shade(Rect2(0, 0, r.size.x, 220), Color(INK, 0.92), Color(INK, 0.0))
		p.shade(Rect2(0, r.size.y - 330, r.size.x, 330), Color(INK, 0.0), Color(INK, 0.98))
		p.glow(Vector2(320, 380), 330, Color(1.0, 0.78, 0.45, 0.42))
		p.draw_set_transform(Vector2(320, 570), 0.0, Vector2(1.0, 0.18))
		p.glow(Vector2.ZERO, 230, Color(0, 0, 0, 0.95))
		p.draw_set_transform(Vector2.ZERO))
	hero(Rect2(r.position + Vector2(60, 50), Vector2(520, 580)), Vector3(0, 1.3, 5.75), Vector3(0, 1.06, 0))
	over(r, func(p: BookPage) -> void:
		p.say("Wanderer", Vector2(26, 54), 36, UiStyle.TITLE, true)
		p.say("Level 14  ·  Assassin's path", Vector2(26, 80), 16, DIM)
		p.say("%d / %d XP" % [s.player.progression.experience, s.player.progression.needed()], Vector2(r.size.x - 26, 54), 15, UiStyle.ENCHANT, false, 2)
		xp(p, Rect2(r.size.x - 226, 66, 200, 7))
		for i: int in L.size():
			_worn(p, L[i], Rect2(22, 118 + i * 88, 76, 76))
		for i: int in R.size():
			_worn(p, R[i], Rect2(r.size.x - 98, 118 + i * 88, 76, 76))
		var held: ItemDefinition = s.player.tools.selected_item()
		cell(p, Rect2(r.size.x - 98, 118 + 4 * 88, 76, 76), held, 1, true)
		cap(p, "Forest Guardian", Vector2(26, 606), Color(UiStyle.RARITY[3], 0.95))
		p.say("whole set  +18 defense, +15% block", Vector2(26, 628), 15, UiStyle.GOOD)
		p.pips(Vector2(r.size.x - 26, 612), [true, true, true, true, true], 8, 22, UiStyle.RARITY[3])
		var all: Array = numbers()
		for i: int in all.size():
			var c: Rect2 = Rect2(22 + i % 3 * 200, 654 + i / 3 * 76, 192, 66)
			p.plate(c, Color(0.07, 0.056, 0.042, 0.9), Color(0.95, 0.84, 0.6, 0.14))
			cap(p, all[i][0], c.position + Vector2(14, 24))
			p.say(all[i][1], c.position + Vector2(14, 52), 24, UiStyle.TITLE, true)
		frame(p, Rect2(Vector2.ZERO, r.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Character", Vector2(36, 62), 42, UiStyle.TITLE, true)
		ribbon(p, "Character")
		var x: float = 712.0
		var w: float = W - x - 36
		p.say("Backpack", Vector2(x, 118), 30, UiStyle.TITLE, true)
		chips(p, Vector2(x + 150, 94), ["All", "Gear", "Food", "Materials", "Building"], 0)
		var used: int = bag().size()
		p.say("%d of %d" % [used, s.player.inventory.size()], Vector2(W - 36, 106), 15, UiStyle.TEXT, false, 2)
		p.bar(Rect2(W - 156, 116, 120, 6), used / float(s.player.inventory.size()))
		_shelves(p, Vector2(x, 172), w, 72.5, 9.4)
		p.line(Vector2(x, H - 142), w)
		cap(p, "Action bar", Vector2(x, H - 110))
		toolbar(p, Vector2(x + 86, H - 122), 72, 6.7)


# ---------------------------------------------------------------- B: the hero on his stage

func _stage_page() -> void:
	open_whole(INK)
	book._brush = func(p: BookPage) -> void:
		p.photo(BookPage.place("waystone"), Rect2(0, 0, W, H), Color(0.62, 0.58, 0.52))
		p.shade(Rect2(0, 0, 760, H), Color(INK, 0.93), Color(INK, 0.0), true)
		p.shade(Rect2(W - 760, 0, 760, H), Color(INK, 0.0), Color(INK, 0.93), true)
		p.shade(Rect2(0, H - 420, W, 420), Color(INK, 0.0), Color(INK, 0.98))
		p.shade(Rect2(0, 0, W, 200), Color(INK, 0.8), Color(INK, 0.0))
		p.glow(Vector2(960, 420), 520, Color(1.0, 0.78, 0.45, 0.3))
		p.draw_set_transform(Vector2(960, 690), 0.0, Vector2(1.0, 0.16))
		p.glow(Vector2.ZERO, 330, Color(0, 0, 0, 0.95))
		p.draw_set_transform(Vector2.ZERO)
	hero(Rect2(560, 6, 800, 726), Vector3(0, 1.3, 5.6), Vector3(0, 1.08, 0))
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.say("Wanderer", Vector2(70, 92), 52, UiStyle.TITLE, true)
		p.say("Level 14", Vector2(72, 124), 18, UiStyle.ENCHANT)
		xp(p, Rect2(150, 114, 250, 7))
		p.say("%d / %d" % [s.player.progression.experience, s.player.progression.needed()], Vector2(414, 124), 15, DIM)
		for i: int in L.size():
			_line(p, L[i], Vector2(70, 168 + i * 106), false)
		for i: int in R.size():
			_line(p, R[i], Vector2(W - 70, 168 + i * 106), true)
		var held: ItemDefinition = s.player.tools.selected_item()
		_row(p, held, "In hand", Vector2(W - 70, 168 + 4 * 106), true, true)
		var all: Array = numbers()
		var wide: float = 164.0
		var x0: float = 960 - wide * 3
		p.plate(Rect2(x0 - 10, 736, wide * 6 + 20, 74), Color(0.06, 0.048, 0.036, 0.86), Color(0.95, 0.84, 0.6, 0.2))
		for i: int in all.size():
			var c: Vector2 = Vector2(x0 + (i + 0.5) * wide, 0)
			p.say(all[i][1], Vector2(c.x, 768), 26, UiStyle.TITLE, true, 1)
			cap(p, all[i][0], Vector2(c.x, 791), DIM, 1)
			if i > 0:
				p.draw_line(Vector2(x0 + i * wide, 744), Vector2(x0 + i * wide, 790), UiStyle.RULE, 1.0)
		p.say("Backpack", Vector2(70, 852), 28, UiStyle.TITLE, true)
		chips(p, Vector2(214, 828), ["All", "Gear", "Food", "Materials", "Building"], 0)
		p.say("%d of %d places" % [bag().size(), s.player.inventory.size()], Vector2(W - 70, 850), 15, DIM, false, 2)
		var kinds: Dictionary = by_kind()
		var list: Array = kinds["Gear"] + kinds["Food & potions"] + kinds["Materials"]
		var side: float = 76.0
		var per: int = 21
		for i: int in per * 2:
			var st: ItemStack = list[i] if i < list.size() else null
			cell(p, Rect2(70 + i % per * (side + 9.2), 874 + i / per * (side + 9), side, side), st.item if st != null else null, st.amount if st != null else 1)
		p.say("I / Esc – close", Vector2(W - 70, 70), 15, DIM, false, 2))


func _line(p: BookPage, place: String, at: Vector2, right: bool) -> void:
	_row(p, worn(place), CharacterWindow.PLACES[place], at, right, false)


func _row(p: BookPage, item: ItemDefinition, place: String, at: Vector2, right: bool, on: bool) -> void:
	var r: Rect2 = Rect2(at.x - (90 if right else 0), at.y, 90, 90)
	cell(p, r, item, 1, on)
	var x: float = r.position.x - 18 if right else r.end.x + 18
	var a: int = 2 if right else 0
	cap(p, place, Vector2(x, at.y + 24), DIM, a)
	if item == null:
		p.say("Nothing", Vector2(x, at.y + 52), 22, Color(DIM, 0.6), true, a)
		return
	p.say(item.display_name, Vector2(x, at.y + 51), 23, UiStyle.RARITY[item.rarity], true, a)
	p.say(fact(item), Vector2(x, at.y + 75), 16, UiStyle.TEXT, false, a)


# ---------------------------------------------------------------- C: the thing in the light

func _detail() -> void:
	open()
	var thing: ItemDefinition = ItemDefinition.by_id("stalker_bow")
	var held: ItemDefinition = s.player.tools.selected_item()
	var d: Rect2 = Rect2(W - 516, 84, 480, H - 120)
	over(d, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, d.size), "forest_cave", Color(0.42, 0.42, 0.44))
		p.shade(Rect2(0, 260, d.size.x, d.size.y - 260), Color(INK, 0.0), Color(INK, 0.99))
		p.draw_rect(Rect2(0, 470, d.size.x, d.size.y - 470), Color(INK, 0.55))
		p.glow(Vector2(240, 210), 280, Color(UiStyle.RARITY[thing.rarity], 0.5)))
	arm(Rect2(d.position + Vector2(30, 20), Vector2(420, 390)), thing.id, Vector3(12, 6, -42))
	over(d, func(p: BookPage) -> void:
		p.say(thing.display_name, Vector2(240, 446), 36, UiStyle.RARITY[thing.rarity], true, 1)
		p.say(ItemFacts.kind(thing) + "  ·  your blade is in hand", Vector2(240, 472), 15, DIM, false, 1)
		p.line(Vector2(28, 492), 424)
		var a: WeaponDefinition = thing.weapon
		var b: WeaponDefinition = held.weapon
		var rows: Array = [["Damage", float(a.damage_3d), float(b.damage_3d), "%.0f"], ["Blows per second", 1.0 / a.swing_time_3d, 1.0 / b.swing_time_3d, "%.1f"], ["Range", a.range_3d if a.ranged_3d else a.reach_m, b.reach_m, "%.1f m"]]
		for i: int in rows.size():
			var y: float = 526 + i * 52
			var more: float = rows[i][1] - rows[i][2]
			var top: float = maxf(rows[i][1], rows[i][2]) * 1.15
			p.say(rows[i][0], Vector2(28, y), 17, UiStyle.TEXT)
			p.say(rows[i][3] % rows[i][1], Vector2(364, y), 20, UiStyle.TITLE, true, 2)
			p.say("%+.1f" % more, Vector2(452, y), 16, UiStyle.GOOD if more >= 0.0 else UiStyle.BAD, false, 2)
			p.bar(Rect2(28, y + 11, 424, 7), rows[i][1] / top, UiStyle.GOOD if more >= 0.0 else UiStyle.BAD)
			var mark: float = 28 + 424 * rows[i][2] / top
			p.draw_line(Vector2(mark, y + 7), Vector2(mark, y + 22), UiStyle.TITLE, 2.0)
		p.para(thing.description, Vector2(28, 694), 424, 18, BookPage.PROSE, 2, true)
		p.button(Rect2(28, 750, 204, 46), "Take in hand", func() -> void: pass, true)
		p.button(Rect2(248, 750, 98, 46), "Enchant", func() -> void: pass)
		p.button(Rect2(354, 750, 98, 46), "Discard", func() -> void: pass)
		frame(p, Rect2(Vector2.ZERO, d.size)))
	var h: Rect2 = Rect2(36, 84, 372, H - 120)
	over(h, func(p: BookPage) -> void:
		p.draw_rect(Rect2(Vector2.ZERO, h.size), Color(INK, 0.6))
		p.glow(Vector2(186, 270), 230, Color(1.0, 0.78, 0.45, 0.3))
		frame(p, Rect2(Vector2.ZERO, h.size), Color(0.95, 0.84, 0.6, 0.14)))
	hero(Rect2(h.position + Vector2(56, 62), Vector2(260, 440)), Vector3(0, 1.3, 5.9), Vector3(0, 1.06, 0))
	over(h, func(p: BookPage) -> void:
		p.say("Wanderer", Vector2(186, 42), 27, UiStyle.TITLE, true, 1)
		p.say("Level 14", Vector2(186, 64), 15, UiStyle.ENCHANT, false, 1)
		for i: int in L.size():
			_worn(p, L[i], Rect2(14, 84 + i * 74, 64, 64))
		for i: int in R.size():
			_worn(p, R[i], Rect2(h.size.x - 78, 84 + i * 74, 64, 64))
		cell(p, Rect2(h.size.x - 78, 84 + 4 * 74, 64, 64), held, 1)
		p.line(Vector2(22, 520), h.size.x - 44)
		var all: Array = numbers()
		for i: int in all.size():
			var y: float = 558 + i * 43
			p.say(all[i][0], Vector2(24, y), 17, DIM)
			p.say(all[i][1], Vector2(h.size.x - 24, y), 20, UiStyle.TITLE, true, 2)
			p.bar(Rect2(24, y + 9, h.size.x - 48, 5), all[i][2]))
	book._brush = func(p: BookPage) -> void:
		p.say("Character", Vector2(36, 62), 42, UiStyle.TITLE, true)
		ribbon(p, "Character")
		var x: float = 440.0
		var w: float = d.position.x - x - 32
		p.say("Backpack", Vector2(x, 112), 28, UiStyle.TITLE, true)
		p.say("%d of %d" % [bag().size(), s.player.inventory.size()], Vector2(x + w, 110), 15, DIM, false, 2)
		var kinds: Array = [["All", "guardian_blade", 0], ["Gear", "forest_guardian_helm", 1], ["Food", "roasted_meat", 2], ["Materials", "iron_ingot", 3], ["Building", "block_timber", 4]]
		var kw: float = (w - 4 * 8) / 5
		for i: int in kinds.size():
			var r: Rect2 = Rect2(x + i * (kw + 8), 130, kw, 74)
			p.plate(r, Color(0.3, 0.235, 0.14, 0.98) if i == 0 else Color(0.12, 0.098, 0.075, 0.9), Color(GOLD, 0.6 if i == 0 else 0.14))
			p.thing(BookPage.icon(kinds[i][1]), r.position + Vector2(kw * 0.5, 28), 44)
			p.say(kinds[i][0], r.position + Vector2(kw * 0.5, 66), 14, UiStyle.TITLE if i == 0 else DIM, false, 1)
		var k: Dictionary = by_kind()
		var list: Array = k["Gear"] + k["Food & potions"] + k["Materials"]
		var per: int = 7
		var side: float = (w - (per - 1) * 8) / per
		for i: int in per * 6:
			var st: ItemStack = list[i] if i < list.size() else null
			cell(p, Rect2(x + i % per * (side + 8), 226 + i / per * (side + 8), side, side), st.item if st != null else null, st.amount if st != null else 1, st != null and st.item == thing)
		p.line(Vector2(x, H - 118), w)
		var ts: float = (w - 9 * 6) / 10
		toolbar(p, Vector2(x, H - 36 - ts), ts, 6)
