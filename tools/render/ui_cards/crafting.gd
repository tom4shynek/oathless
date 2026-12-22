extends "res://tools/render/ui_cards/card.gd"
## A crafting station.

const LINES: Dictionary = {"Clubs": ["wooden_club", "reinforced_club", "bonecrusher", "guardian_maul"], "Swords": ["copper_sword", "forged_copper_sword", "ironbark_sword", "guardian_blade"], "Daggers": ["copper_dagger", "forged_copper_dagger", "ironbark_dagger", "guardian_fang"],
	"Bows": ["hunting_bow", "reinforced_bow", "stalker_bow", "forestheart_bow"], "Wands": ["wooden_wand", "reinforced_wand", "wildwood_wand", "forestheart_wand"], "Staves": ["wooden_staff", "runed_staff", "ancient_staff", "forestheart_staff"], "Shields": ["bone_shield", "reinforced_bone_shield", "ironwood_shield", "guardian_shield"]}
const PICK: String = "ironbark_sword"


func variants() -> Dictionary:
	return {"A_book": _book, "B_ladder": _ladder, "C_forge": _forge}


func _recipe(id: String) -> RecipeDefinition:
	return load("res://data/recipes/%s.tres" % id)


func _have(id: String) -> int:
	return s.player.inventory.get_amount(id)


func _times(r: RecipeDefinition) -> int:
	return s.main.crafting.times(r)


## What it takes, each on a card of its own like the steps of a quest.
func _needs(p: BookPage, r: Rect2, recipe: RecipeDefinition, gap: float = 14.0) -> void:
	var all: Array = recipe.ingredients.keys()
	var w: float = (r.size.x - gap * (all.size() - 1)) / all.size()
	for i: int in all.size():
		var item: ItemDefinition = all[i]
		var need: int = recipe.ingredients[item]
		var have: int = _have(item.id)
		var c: Rect2 = Rect2(r.position.x + i * (w + gap), r.position.y, w, r.size.y)
		var ok: bool = have >= need
		p.plate(c, Color(0.075, 0.06, 0.045, 0.95), Color(UiStyle.GOOD if ok else UiStyle.BAD, 0.4))
		p.glow(c.position + Vector2(w * 0.5, r.size.y * 0.38), r.size.y * 0.45, Color(UiStyle.RARITY[item.rarity], 0.32))
		var big: Texture2D = BookPage.portrait(item.id)
		p.thing(big if big != null else BookPage.icon(item.id), c.position + Vector2(w * 0.5, r.size.y * 0.38), r.size.y * 0.62)
		p.say_in(item.display_name, c.position + Vector2(16, r.size.y - 26), 20, w - 100, UiStyle.TITLE, true)
		p.say("%d / %d" % [have, need], c.end - Vector2(16, 26), 18, UiStyle.GOOD if ok else UiStyle.BAD, false, 2)
		p.bar(Rect2(c.position + Vector2(16, r.size.y - 16), Vector2(w - 32, 5)), have / float(need), UiStyle.GOOD if ok else UiStyle.BAD)


func _numbers(p: BookPage, at: Vector2, w: float, item: ItemDefinition, before: ItemDefinition) -> void:
	var a: WeaponDefinition = item.weapon
	var b: WeaponDefinition = before.weapon
	var rows: Array = [["Damage", float(a.damage_3d), float(b.damage_3d), "%.0f", 14.0], ["Blows per second", 1.0 / a.swing_time_3d, 1.0 / b.swing_time_3d, "%.1f", 3.0], ["Reach", a.reach_m, b.reach_m, "%.1f m", 3.0]]
	for i: int in rows.size():
		var y: float = at.y + i * 50
		var more: float = rows[i][1] - rows[i][2]
		p.say(rows[i][0], Vector2(at.x, y), 17, UiStyle.TEXT)
		var tell: String = rows[i][3] % rows[i][1]
		p.say(tell, Vector2(at.x + w - 60, y), 20, UiStyle.TITLE, true, 2)
		if absf(more) > 0.04:
			p.say("%+.1f" % more, Vector2(at.x + w, y), 16, UiStyle.GOOD if more > 0.0 else UiStyle.BAD, false, 2)
		p.bar(Rect2(at.x, y + 11, w, 7), rows[i][1] / rows[i][4])


# ---------------------------------------------------------------- A: the journal's sister

func _book() -> void:
	open()
	var item: ItemDefinition = ItemDefinition.by_id(PICK)
	var x: float = 486.0
	var h: Rect2 = Rect2(x, 156, W - x - 36, 420)
	over(h, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, h.size), "homestead", Color(0.55, 0.5, 0.45))
		p.shade(Rect2(0, 0, h.size.x * 0.6, h.size.y), Color(INK, 0.97), Color(INK, 0.0), true)
		p.glow(Vector2(h.size.x - 330, 210), 360, Color(UiStyle.RARITY[item.rarity], 0.5)))
	arm(Rect2(h.position + Vector2(h.size.x - 590, 6), Vector2(540, 408)), PICK, Vector3(78, 6, -58), 0.98)
	over(h, func(p: BookPage) -> void:
		p.para(item.description, Vector2(28, 46), 420, 21, BookPage.PROSE, 3)
		_numbers(p, Vector2(28, 150), 400, item, ItemDefinition.by_id("forged_copper_sword"))
		cap(p, "Next on this line", Vector2(28, 328), GOLD)
		var line: Array = LINES["Swords"]
		for i: int in 4:
			var r: Rect2 = Rect2(28 + i * 84, 340, 62, 62)
			cell(p, r, ItemDefinition.by_id(line[i]), 1, i == 2)
			if i < 2:
				p.seal(r.end - Vector2(6, 6), 9)
			if i < 3:
				p.say("›", Vector2(r.end.x + 11, r.get_center().y + 9), 26, DIM, false, 1)
		frame(p, Rect2(Vector2.ZERO, h.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Weapon Station", Vector2(36, 62), 42, UiStyle.TITLE, true)
		ribbon(p, "Crafting")
		chips(p, Vector2(36, 88), ["All", "Clubs", "Blades", "Bows", "Magic", "Shields"], 2, 30, 17)
		var y: float = 140.0
		for g: Array in [["Swords", LINES["Swords"].slice(0, 3)], ["Daggers", LINES["Daggers"].slice(0, 3)], ["Other blades", ["bone_dagger", "bone_spear"]]]:
			cap(p, g[0], Vector2(36, y + 8))
			y += 20
			for id: String in g[1]:
				var it: ItemDefinition = ItemDefinition.by_id(id)
				var on: bool = id == PICK
				var can: int = _times(_recipe(id))
				var r: Rect2 = Rect2(36, y, 412, 72)
				p.plate(r, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.085, 0.068, 0.05, 0.9), Color(GOLD, 0.8 if on else 0.13))
				cell(p, Rect2(r.position + Vector2(8, 8), Vector2(56, 56)), it)
				p.say(it.display_name, r.position + Vector2(80, 33), 21, UiStyle.RARITY[it.rarity] if it.rarity > 0 else UiStyle.TITLE, true)
				p.say("%d damage" % it.weapon.damage_3d if can > 0 else "Materials missing", r.position + Vector2(80, 56), 15, DIM if can > 0 else Color(UiStyle.BAD, 0.8))
				if can > 0:
					p.draw_circle(r.position + Vector2(382, 36), 14, Color(0.16, 0.27, 0.13), true, -1.0, true)
					p.say(str(can), r.position + Vector2(382, 42), 16, UiStyle.GOOD, false, 1)
				y += 79
			y += 14
		p.draw_line(Vector2(467, 96), Vector2(467, H - 36), UiStyle.RULE, 1.0)
		p.say(item.display_name, Vector2(x, 122), 38, UiStyle.RARITY[item.rarity], true)
		p.say("Rare weapon  ·  Sword", Vector2(x, 146), 16, DIM)
		p.say("You have none", Vector2(W - 36, 146), 15, DIM, false, 2)
		_needs(p, Rect2(x, 592, W - x - 36, 206), _recipe(PICK))
		var b: Rect2 = Rect2(x, H - 126, W - x - 36, 90)
		p.plate(b, Color(0.065, 0.052, 0.04, 0.9), Color(0.95, 0.84, 0.6, 0.16))
		cap(p, "How many", b.position + Vector2(24, 50))
		p.button(Rect2(b.position + Vector2(124, 24), Vector2(42, 42)), "–", func() -> void: pass)
		p.say("1", b.position + Vector2(192, 54), 26, UiStyle.TITLE, true, 1)
		p.button(Rect2(b.position + Vector2(218, 24), Vector2(42, 42)), "+", func() -> void: pass)
		p.say("+12 XP", b.position + Vector2(300, 52), 18, UiStyle.ENCHANT)
		p.button(Rect2(b.end - Vector2(324, 68), Vector2(300, 46)), "Forge", func() -> void: pass, true)


# ---------------------------------------------------------------- B: every line and its four tiers at once

func _ladder() -> void:
	open()
	var item: ItemDefinition = ItemDefinition.by_id(PICK)
	var owned: PackedStringArray = ["wooden_club", "reinforced_club", "copper_sword", "forged_copper_sword", "copper_dagger", "forged_copper_dagger", "ironbark_dagger", "hunting_bow", "reinforced_bow", "stalker_bow", "wooden_wand", "bone_shield"]
	var d: Rect2 = Rect2(W - 446, 84, 410, H - 120)
	over(d, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, d.size), "homestead", Color(0.45, 0.42, 0.38))
		p.shade(Rect2(0, 200, d.size.x, 160), Color(INK, 0.0), Color(INK, 0.95))
		p.draw_rect(Rect2(0, 360, d.size.x, d.size.y - 360), Color(INK, 0.95))
		p.glow(Vector2(205, 170), 240, Color(UiStyle.RARITY[item.rarity], 0.5)))
	arm(Rect2(d.position + Vector2(20, 14), Vector2(370, 320)), PICK, Vector3(78, 6, -50))
	over(d, func(p: BookPage) -> void:
		p.say(item.display_name, Vector2(205, 376), 32, UiStyle.RARITY[item.rarity], true, 1)
		p.say("grows out of your Forged Copper Sword", Vector2(205, 402), 15, DIM, false, 1)
		p.line(Vector2(24, 422), 362)
		_numbers(p, Vector2(24, 456), 362, item, ItemDefinition.by_id("forged_copper_sword"))
		var rec: RecipeDefinition = _recipe(PICK)
		var i: int = 0
		for need: ItemDefinition in rec.ingredients:
			var y: float = 610 + i * 46
			cell(p, Rect2(24, y - 26, 40, 40), need)
			p.say_in(need.display_name, Vector2(78, y), 19, 200, UiStyle.TEXT, true)
			p.say("%d / %d" % [_have(need.id), rec.ingredients[need]], Vector2(386, y), 18, UiStyle.GOOD if _have(need.id) >= rec.ingredients[need] else UiStyle.BAD, false, 2)
			i += 1
		p.button(Rect2(24, d.size.y - 72, 362, 50), "Forge", func() -> void: pass, true)
		frame(p, Rect2(Vector2.ZERO, d.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Weapon Station", Vector2(36, 62), 42, UiStyle.TITLE, true)
		ribbon(p, "Crafting")
		var x0: float = 176.0
		var cw: float = (d.position.x - 28 - x0) / 4
		var tiers: PackedStringArray = ["Common", "Uncommon", "Rare", "Epic"]
		for t: int in 4:
			p.shade(Rect2(x0 + t * cw, 84, cw - 10, H - 120), Color(UiStyle.RARITY[t], 0.10), Color(UiStyle.RARITY[t], 0.015))
			p.say(tiers[t], Vector2(x0 + t * cw + cw * 0.5 - 5, 112), 20, UiStyle.RARITY[t], true, 1)
		cap(p, "Arcane Station", Vector2(x0 + 3.5 * cw - 5, 130), Color(UiStyle.RARITY[3], 0.6), 1)
		var row: int = 0
		var rh: float = 109.0
		for name: String in LINES:
			var y: float = 138 + row * rh
			p.say(name, Vector2(36, y + 60), 24, UiStyle.TITLE if name == "Swords" else UiStyle.TEXT, true)
			if row > 0:
				p.draw_line(Vector2(36, y), Vector2(d.position.x - 28, y), Color(1, 1, 1, 0.05), 1.0)
			for t: int in 4:
				var id: String = LINES[name][t]
				var it: ItemDefinition = ItemDefinition.by_id(id)
				var has: bool = owned.has(id)
				var next: bool = not has and t > 0 and owned.has(LINES[name][t - 1]) or not has and t == 0
				var c: Rect2 = Rect2(x0 + t * cw + 6, y + 8, cw - 22, rh - 14)
				var on: bool = id == PICK
				if on:
					p.glow(c.get_center(), 170, Color(GOLD, 0.3))
				p.plate(c, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.085, 0.068, 0.05, 0.92), GOLD if on else Color(UiStyle.RARITY[t], 0.45 if has or next else 0.1))
				p.draw_texture_rect(BookPage.icon(id), Rect2(c.position + Vector2(8, 10), Vector2(76, 76)), false, Color.WHITE if has or next else Color(0.28, 0.27, 0.26))
				p.para(it.display_name, c.position + Vector2(92, 34), cw - 22 - 100, 18, UiStyle.TITLE if has or next else Color(DIM, 0.7), 2)
				if has:
					p.seal(Vector2(c.end.x - 13, c.position.y + 14), 8)
				elif next:
					p.say("Can be made" if t < 3 else "Arcane Station", c.position + Vector2(92, 84), 13, UiStyle.GOOD if t < 3 else DIM)
				if t < 3:
					p.say("›", Vector2(c.end.x + 8, c.get_center().y + 9), 28, Color(GOLD, 0.9) if has else Color(DIM, 0.4), false, 1)
			row += 1


# ---------------------------------------------------------------- C: at the station itself

func _forge() -> void:
	open_whole(INK)
	var item: ItemDefinition = ItemDefinition.by_id(PICK)
	book._brush = func(p: BookPage) -> void:
		p.photo(BookPage.soft("homestead"), Rect2(0, 0, W, H), Color(0.46, 0.41, 0.36))
		p.shade(Rect2(0, 0, W, 300), Color(INK, 0.85), Color(INK, 0.0))
		p.shade(Rect2(0, H - 520, W, 520), Color(INK, 0.0), Color(INK, 0.99))
		p.draw_set_transform(Vector2(960, 800), 0.0, Vector2(1.0, 0.2))
		p.glow(Vector2.ZERO, 640, Color(0, 0, 0, 0.9))
		p.draw_set_transform(Vector2.ZERO)
	model(Rect2(560, 430, 800, 400), "res://assets/source_models/stations/weapon_station.gltf", Vector3(22, 14, 0), 0.95)
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.glow(Vector2(960, 300), 420, Color(1.0, 0.62, 0.25, 0.42))
		p.glow(Vector2(960, 300), 240, Color(UiStyle.RARITY[item.rarity], 0.5)))
	arm(Rect2(660, 70, 600, 430), PICK, Vector3(78, 6, -62), 0.98)
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.say("Weapon Station", Vector2(70, 92), 50, UiStyle.TITLE, true)
		p.say("Blades, clubs, bows and staves", Vector2(72, 122), 17, DIM)
		p.say("E / Esc – close", Vector2(W - 70, 78), 15, DIM, false, 2)
		var l: Rect2 = Rect2(70, 190, 420, 400)
		p.plate(l, Color(0.07, 0.056, 0.042, 0.9), Color(0.95, 0.84, 0.6, 0.2), 9, 12)
		p.say(item.display_name, l.position + Vector2(28, 58), 36, UiStyle.RARITY[item.rarity], true)
		p.say("Rare weapon  ·  Sword", l.position + Vector2(28, 84), 16, DIM)
		p.para(item.description, l.position + Vector2(28, 126), 364, 19, BookPage.PROSE, 3)
		_numbers(p, l.position + Vector2(28, 226), 364, item, ItemDefinition.by_id("forged_copper_sword"))
		var rec: RecipeDefinition = _recipe(PICK)
		var i: int = 0
		for need: ItemDefinition in rec.ingredients:
			var at: Vector2 = [Vector2(1420, 226), Vector2(1500, 396), Vector2(1420, 566)][i]
			var ok: bool = _have(need.id) >= rec.ingredients[need]
			p.draw_line(Vector2(1110, 290 + (i - 1) * 22), at - Vector2(66, 0), Color(1.0, 0.75, 0.4, 0.45), 2.0, true)
			p.glow(at, 110, Color(1.0, 0.7, 0.35, 0.3))
			var big: Texture2D = BookPage.portrait(need.id)
			p.medallion(null, at, 64, Color(UiStyle.GOOD if ok else UiStyle.BAD, 0.8))
			p.thing(big if big != null else BookPage.icon(need.id), at, 104)
			p.say(need.display_name, at + Vector2(84, -4), 24, UiStyle.TITLE, true)
			p.say("%d of %d" % [_have(need.id), rec.ingredients[need]], at + Vector2(84, 24), 18, UiStyle.GOOD if ok else UiStyle.BAD)
			i += 1
		p.button(Rect2(810, 776, 300, 58), "Forge", func() -> void: pass, true)
		chips(p, Vector2(70, 852), ["All", "Clubs", "Blades", "Bows", "Magic", "Shields"], 0, 34)
		p.say("26 things can be made here", Vector2(W - 70, 874), 15, DIM, false, 2)
		var all: Array = []
		for name: String in LINES:
			all.append_array(LINES[name].slice(0, 3))
		var side: float = 118.0
		for k: int in 14:
			var it: ItemDefinition = ItemDefinition.by_id(all[k])
			var r: Rect2 = Rect2(70 + k * (side + 9.8), 904, side, 130)
			var on: bool = all[k] == PICK
			if on:
				p.glow(r.get_center(), 120, Color(GOLD, 0.45))
			p.plate(r, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.075, 0.06, 0.045, 0.94), GOLD if on else edge(it, 0.5))
			p.draw_texture_rect(BookPage.icon(it.id), Rect2(r.position + Vector2(18, 6), Vector2(82, 82)), false, Color.WHITE if _times(_recipe(it.id)) > 0 or on else Color(0.42, 0.41, 0.4))
			p.para(it.display_name, r.position + Vector2(4, 102), side - 8, 14, UiStyle.TITLE if on else UiStyle.TEXT, 2, true))
