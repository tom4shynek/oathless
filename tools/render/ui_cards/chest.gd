extends "res://tools/render/ui_cards/card.gd"
## A storage chest and the backpack.

const IN: Dictionary = {"iron_ore": 84, "copper_ore": 61, "coal": 47, "iron_ingot": 22, "copper_ingot": 18, "crystal_shard": 6, "wood": 150, "stone": 96, "hardwood": 14, "resin": 18, "plant_fiber": 72, "feather": 35, "leather": 16, "wolf_pelt": 9, "bear_claw": 4, "spider_silk": 12,
	"greenleaf": 26, "sunpetal": 11, "nightshade": 8, "moonflower": 5, "health_potion": 8, "ironbark_dagger": 1, "copper_sword": 1, "hunters_pendant": 1}


func variants() -> Dictionary:
	return {"A_book": _book, "B_shelves": _shelves, "C_pairs": _pairs}


func _open_lid(it: Node3D) -> void:
	var lid: Node3D = it.find_child("Lid*", true, false) as Node3D
	if lid != null:
		lid.rotation_degrees.x = -78.0


func _slots(p: BookPage, at: Vector2, all: Array, per: int, rows: int, side: float, gap: float) -> void:
	for i: int in per * rows:
		var o: Array = all[i] if i < all.size() else [null, 1]
		cell(p, Rect2(at.x + i % per * (side + gap), at.y + i / per * (side + gap), side, side), o[0], o[1])


func _stored() -> Array:
	return IN.keys().map(func(id: String) -> Array: return [ItemDefinition.by_id(id), IN[id]])


func _carried() -> Array:
	var k: Dictionary = by_kind()
	return (k["Materials"] + k["Food & potions"] + k["Gear"]).map(func(st: ItemStack) -> Array: return [st.item, st.amount])


# ---------------------------------------------------------------- A: the journal's sister

func _book() -> void:
	open()
	var r: Rect2 = Rect2(36, 84, 700, H - 120)
	over(r, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, r.size), "homestead", Color(0.6, 0.54, 0.46))
		p.shade(Rect2(0, 190, r.size.x, 190), Color(INK, 0.0), Color(INK, 0.97))
		p.draw_rect(Rect2(0, 380, r.size.x, r.size.y - 380), Color(INK, 0.97))
		p.glow(Vector2(480, 190), 260, Color(1.0, 0.78, 0.45, 0.5))
		p.draw_set_transform(Vector2(480, 314), 0.0, Vector2(1.0, 0.18))
		p.glow(Vector2.ZERO, 250, Color(0, 0, 0, 0.95))
		p.draw_set_transform(Vector2.ZERO))
	model(Rect2(r.position + Vector2(270, 16), Vector2(420, 330)), "res://assets/source_models/chests/wooden_chest.gltf", Vector3(24, 20, 0), 0.92, _open_lid)
	over(r, func(p: BookPage) -> void:
		p.say("Ores & hides", Vector2(28, 58), 36, UiStyle.TITLE, true)
		p.say("Storage chest by the furnace", Vector2(28, 84), 16, DIM)
		p.say("Rename", Vector2(28, 116), 15, GOLD)
		p.say("%d of 36" % IN.size(), Vector2(28, 322), 24, UiStyle.TITLE, true)
		p.bar(Rect2(28, 336, 200, 7), IN.size() / 36.0)
		var side: float = 82.0
		_slots(p, Vector2(24, 366), _stored(), 7, 4, side, 13)
		p.button(Rect2(24, r.size.y - 68, 316, 48), "Take all", func() -> void: pass)
		p.button(Rect2(360, r.size.y - 68, 316, 48), "Sort", func() -> void: pass)
		frame(p, Rect2(Vector2.ZERO, r.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Storage", Vector2(36, 62), 42, UiStyle.TITLE, true)
		p.say("E / Esc – close", Vector2(W - 36, 56), 15, DIM, false, 2)
		var x: float = 772.0
		var w: float = W - x - 36
		p.say("Backpack", Vector2(x, 118), 32, UiStyle.TITLE, true)
		p.say("%d of %d" % [bag().size(), s.player.inventory.size()], Vector2(W - 36, 106), 15, UiStyle.TEXT, false, 2)
		p.bar(Rect2(W - 156, 116, 120, 6), bag().size() / float(s.player.inventory.size()))
		var y: float = 158.0
		var all: Dictionary = by_kind()
		var side: float = 74.0
		for kind: String in ["Materials", "Food & potions", "Gear"]:
			cap(p, kind, Vector2(x, y))
			p.draw_line(Vector2(x + 150, y - 5), Vector2(x + w, y - 5), UiStyle.RULE, 1.0)
			var things: Array = all[kind]
			var rows: int = ceili(things.size() / 10.0)
			for i: int in rows * 10:
				var st: ItemStack = things[i] if i < things.size() else null
				var c: Rect2 = Rect2(x + i % 10 * (side + 10.2), y + 12 + i / 10 * (side + 10.2), side, side)
				cell(p, c, st.item if st != null else null, st.amount if st != null else 1)
				if st != null and IN.has(st.item.id) and kind == "Materials":
					p.pip(c.position + Vector2(c.size.x - 9, 9), 6, true)
			y += 12 + rows * (side + 10.2) + 22
		p.pip(Vector2(x + 10, H - 104), 7, true)
		p.say("already in the chest", Vector2(x + 28, H - 98), 16, DIM)
		p.button(Rect2(x, H - 84, w, 48), "Store what belongs here  ·  %d things" % all["Materials"].filter(func(st: ItemStack) -> bool: return IN.has(st.item.id)).size(), func() -> void: pass, true)


# ---------------------------------------------------------------- B: the chest as a pantry with shelves

func _shelves() -> void:
	open()
	var groups: Array = [["Ores and metal", ["iron_ore", "copper_ore", "coal", "iron_ingot", "copper_ingot", "crystal_shard"]], ["Wood, stone and cloth", ["wood", "stone", "hardwood", "resin", "plant_fiber", "spider_silk", "feather"]],
		["Herbs and hides", ["greenleaf", "sunpetal", "nightshade", "moonflower", "leather", "wolf_pelt", "bear_claw"]]]
	over(Rect2(36, 84, W - 72, 600), func(p: BookPage) -> void:
		var w: float = W - 72
		ground(p, Rect2(0, 0, w, 600), "homestead", Color(0.36, 0.31, 0.26))
		p.draw_rect(Rect2(0, 0, w, 600), Color(INK, 0.35))
		for g: int in groups.size():
			var y: float = 178 + g * 200
			p.shade(Rect2(0, y - 178, w, 178), Color(0, 0, 0, 0.5), Color(0.24, 0.16, 0.08, 0.3))
			for k: int in 12:  # the board: one grain line under another
				p.draw_line(Vector2(0, y + k), Vector2(w, y + k), Color(0.34, 0.23, 0.13).darkened(k * 0.045 + 0.04 * sin(k * 5.0)), 1.0)
			p.shade(Rect2(0, y + 12, w, 26), Color(0, 0, 0, 0.65), Color(0, 0, 0, 0.0))
			cap(p, groups[g][0], Vector2(24, y - 146), Color(GOLD, 0.75))
			var ids: Array = groups[g][1]
			var step: float = (w - 60) / 7.0
			for i: int in 7:
				var c: Vector2 = Vector2(30 + (i + 0.5) * step, y)
				if i >= ids.size():
					p.say("empty", c - Vector2(0, 30), 15, Color(DIM, 0.35), true, 1)
					continue
				var item: ItemDefinition = ItemDefinition.by_id(ids[i])
				p.glow(c - Vector2(0, 70), 110, Color(1.0, 0.8, 0.5, 0.26))
				p.draw_set_transform(c - Vector2(0, 2), 0.0, Vector2(1.0, 0.14))
				p.glow(Vector2.ZERO, 76, Color(0, 0, 0, 0.95))
				p.draw_set_transform(Vector2.ZERO)
				var big: Texture2D = BookPage.portrait(ids[i])
				p.thing(big if big != null else BookPage.icon(ids[i]), c - Vector2(0, 62), 136)
				p.plate(Rect2(c.x + 34, y - 34, 46, 26), Color(0.07, 0.055, 0.04, 0.94), Color(0.95, 0.84, 0.6, 0.3), 5)
				p.say(str(IN[ids[i]]), Vector2(c.x + 57, y - 15), 17, UiStyle.TITLE, false, 1)
				p.say_in(item.display_name, Vector2(c.x, y + 10), 15, step - 10, Color(0.98, 0.9, 0.74), true, 1)
		frame(p, Rect2(0, 0, w, 600)))
	book._brush = func(p: BookPage) -> void:
		p.say("Ores & hides", Vector2(36, 62), 42, UiStyle.TITLE, true)
		p.say("%d of 36 places" % IN.size(), Vector2(300, 60), 16, DIM)
		p.button(Rect2(W - 36 - 130, 28, 130, 38), "Take all", func() -> void: pass)
		p.button(Rect2(W - 36 - 270, 28, 130, 38), "Sort", func() -> void: pass)
		p.say("Backpack", Vector2(36, 728), 28, UiStyle.TITLE, true)
		p.button(Rect2(W - 36 - 300, 698, 300, 42), "Store what belongs here", func() -> void: pass, true)
		_slots(p, Vector2(36, 752), _carried(), 20, 2, 71.5, 7.2)


# ---------------------------------------------------------------- C: what is on both sides, side by side

func _pairs() -> void:
	open()
	var both: Array = by_kind()["Materials"].filter(func(st: ItemStack) -> bool: return IN.has(st.item.id))
	var seen: Dictionary = {}
	for st: ItemStack in both:
		seen[st.item.id] = int(seen.get(st.item.id, 0)) + st.amount
	book._brush = func(p: BookPage) -> void:
		p.say("Ores & hides", Vector2(36, 62), 42, UiStyle.TITLE, true)
		p.say("E / Esc – close", Vector2(W - 36, 56), 15, DIM, false, 2)
		var mid: float = W * 0.5
		var mw: float = 660.0
		var side: float = 74.0
		var sw: float = mid - mw * 0.5 - 36 - 28
		# the chest
		p.say("In the chest", Vector2(36, 122), 28, UiStyle.TITLE, true)
		p.say("%d of 36" % IN.size(), Vector2(36 + sw, 120), 15, DIM, false, 2)
		var step: float = (sw - 5 * side) / 4.0
		_slots(p, Vector2(36, 146), _stored().filter(func(o: Array) -> bool: return not seen.has(o[0].id)), 5, 8, side, step)
		p.button(Rect2(36, H - 84, sw, 48), "Take all", func() -> void: pass)
		# the backpack
		var x: float = mid + mw * 0.5 + 28
		p.say("In the backpack", Vector2(x, 122), 28, UiStyle.TITLE, true)
		p.say("%d of %d" % [bag().size(), s.player.inventory.size()], Vector2(x + sw, 120), 15, DIM, false, 2)
		_slots(p, Vector2(x, 146), _carried().filter(func(o: Array) -> bool: return not seen.has(o[0].id)), 5, 8, side, step)
		p.button(Rect2(x, H - 84, sw, 48), "Sort both", func() -> void: pass)
		# what both have
		var m: Rect2 = Rect2(mid - mw * 0.5, 84, mw, H - 120)
		p.plate(m, Color(0.06, 0.048, 0.036, 0.9), Color(0.95, 0.84, 0.6, 0.18))
		p.say("On both sides", Vector2(mid, 126), 30, UiStyle.TITLE, true, 1)
		cap(p, "Chest", Vector2(m.position.x + 28, 124))
		cap(p, "You", Vector2(m.end.x - 28, 124), DIM, 2)
		var i: int = 0
		for id: String in seen:
			if i >= 10:
				break
			var y: float = 146 + i * 67
			var r: Rect2 = Rect2(m.position.x + 14, y, mw - 28, 60)
			p.plate(r, Color(0.1, 0.08, 0.06, 0.9), Color(0.95, 0.84, 0.6, 0.1))
			var item: ItemDefinition = ItemDefinition.by_id(id)
			p.glow(r.get_center(), 60, Color(1.0, 0.85, 0.6, 0.25))
			p.thing(BookPage.icon(id), Vector2(mid, y + 30), 56)
			p.say(str(IN[id]), Vector2(r.position.x + 18, y + 38), 22, UiStyle.TITLE, true)
			p.say(str(seen[id]), Vector2(r.end.x - 18, y + 38), 22, UiStyle.TITLE, true, 2)
			p.say_in(item.display_name, Vector2(r.position.x + 78, y + 30), 19, 170, UiStyle.TEXT, true)
			var whole: float = IN[id] + seen[id]
			p.bar(Rect2(r.position.x + 78, y + 42, 176, 6), IN[id] / whole)
			for k: int in 2:
				var a: Rect2 = Rect2(mid + 46 + k * 96, y + 12, 88, 36)
				p.plate(a, Color(0.2, 0.16, 0.12, 0.95), Color(0.95, 0.84, 0.6, 0.22))
				p.say(["‹ Store", "Take ›"][k], a.get_center() + Vector2(0, 6), 17, UiStyle.TEXT, true, 1)
			i += 1
		p.button(Rect2(m.position.x + 14, H - 84 - 14, mw - 28, 50), "Store all of these", func() -> void: pass, true)
