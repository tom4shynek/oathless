extends "res://tools/render/ui_cards/card.gd"
## Esc: the game stands still.

const MENU: PackedStringArray = ["Resume", "Load Game", "Settings", "Main Menu", "Quit Game"]


func variants() -> Dictionary:
	return {"A_book": _book, "B_quiet": _quiet, "C_journeys": _journeys}


func _facts() -> Array:
	return [["Quests done", "13 of 82", 13 / 82.0], ["Collections", "41 of 116", 41 / 116.0], ["Places found", "21 of 47", 21 / 47.0], ["Skill points spent", "37", 0.5]]


# ---------------------------------------------------------------- A: the journal's sister

func _book() -> void:
	open(1400, 800)
	var r: Rect2 = Rect2(404, 0, W - 404, H)
	over(r, func(p: BookPage) -> void:
		p.photo(BookPage.place("forest_cave"), Rect2(Vector2.ZERO, r.size), Color(0.9, 0.87, 0.82))
		p.shade(Rect2(0, 0, 420, H), Color(INK, 0.97), Color(INK, 0.0), true)
		p.shade(Rect2(0, H - 420, r.size.x, 420), Color(INK, 0.0), Color(INK, 0.97))
		cap(p, "Your journey", Vector2(44, H - 262), GOLD)
		p.say("Forest Cave", Vector2(44, H - 214), 44, UiStyle.TITLE, true)
		p.say("Level 14  ·  day 23  ·  11 h 40 min on the road", Vector2(46, H - 184), 17, UiStyle.TEXT)
		var all: Array = _facts()
		for i: int in 4:
			var x: float = 44 + i * 232
			cap(p, all[i][0], Vector2(x, H - 118))
			p.say(all[i][1], Vector2(x, H - 84), 26, UiStyle.TITLE, true)
			p.bar(Rect2(x, H - 66, 206, 6), all[i][2])
		p.say("Saved 2 minutes ago", Vector2(r.size.x - 32, 46), 16, UiStyle.GOOD, false, 2))
	book._brush = func(p: BookPage) -> void:
		var e: Texture2D = TitleMenu.EMBLEM
		p.draw_texture_rect(e, Rect2(134, 44, 136.0 * e.get_width() / e.get_height(), 136), false, Color(1.25, 1.2, 1.1))
		p.say("Paused", Vector2(202, 236), 38, UiStyle.TITLE, true, 1)
		p.line(Vector2(52, 262), 300)
		for i: int in MENU.size():
			p.button(Rect2(52, 296 + i * 72, 300, 58), MENU[i], func() -> void: pass, i == 0)
		p.say("Saved when you leave", Vector2(202, H - 66), 15, DIM, false, 1)


# ---------------------------------------------------------------- B: only words over the wood

func _quiet() -> void:
	hud(false)
	open_whole()
	book._brush = func(p: BookPage) -> void:
		p.draw_rect(Rect2(0, 0, W, H), Color(0.01, 0.012, 0.01, 0.45))
		p.shade(Rect2(0, 0, 900, H), Color(INK, 0.95), Color(INK, 0.0), true)
		p.shade(Rect2(0, H - 260, W, 260), Color(INK, 0.0), Color(INK, 0.9))
		var e: Texture2D = TitleMenu.EMBLEM
		p.draw_texture_rect(e, Rect2(120, 110, 120.0 * e.get_width() / e.get_height(), 120), false, Color(1.25, 1.2, 1.1))
		p.say("Paused", Vector2(120, 306), 62, UiStyle.TITLE, true)
		p.say("Still Pond  ·  level 14  ·  evening", Vector2(124, 342), 18, DIM)
		for i: int in MENU.size():
			var y: float = 452 + i * 74
			if i == 0:
				p.glow(Vector2(240, y - 12), 260, Color(1.0, 0.72, 0.3, 0.25))
				UiStyle.draw_diamond(p, Vector2(134, y - 11), 8, GOLD, Color(1, 0.92, 0.7))
			p.say(MENU[i], Vector2(164 if i == 0 else 124, y), 38 if i == 0 else 32, UiStyle.TITLE if i == 0 else Color(UiStyle.TEXT, 0.78), true)
		cap(p, "Where you left off", Vector2(124, H - 176), GOLD)
		var quests: Array = [["The Furnace", "Make Iron Ingot  3 / 5", "tor", true], ["Moonfang", "Kill the alpha wolves  0 / 3", "edric", false], ["Seven Sheep", "Defeat Wolves  1 / 5", "maud", false]]
		for i: int in 3:
			var x: float = 124 + i * 372
			var c: Color = BLUE if quests[i][3] else GOLD
			p.medallion(BookPage.small("npc_" + quests[i][2]), Vector2(x + 34, H - 108), 34, Color(c, 0.8))
			p.say(quests[i][0], Vector2(x + 84, H - 114), 24, UiStyle.TITLE, true)
			p.say(quests[i][1], Vector2(x + 84, H - 88), 16, DIM)
		p.say("Your journey is saved when you leave", Vector2(W - 60, H - 88), 16, DIM, false, 2)


# ---------------------------------------------------------------- C: the journeys by their pictures

func _journeys() -> void:
	open()
	var all: Array = [["homestead", "Your homestead", "Level 14", "Today, 20:41", "The Furnace"], ["witch_hollow", "Witches' Hollow", "Level 9", "Yesterday, 22:10", "Toads at Midnight"], ["ancient_ruins", "Ancient Ruins", "Level 6", "18 December", "Rubbings"]]
	var big: Rect2 = Rect2(36, 84, W - 72, 440)
	over(big, func(p: BookPage) -> void:
		p.draw_rect(Rect2(Vector2.ZERO, big.size), INK)
		p.photo(BookPage.place("forest_cave"), Rect2(big.size.x - 1000, 0, 1000, 440), Color(0.95, 0.92, 0.87))
		p.shade(Rect2(big.size.x - 1001, 0, 620, 440), INK, Color(INK, 0.0), true)
		p.shade(Rect2(0, 270, big.size.x, 170), Color(INK, 0.0), Color(INK, 0.9))
		cap(p, "This journey", Vector2(36, 56), GOLD)
		p.say("Forest Cave", Vector2(36, 108), 46, UiStyle.TITLE, true)
		p.say("Level 14  ·  day 23  ·  saved 2 minutes ago", Vector2(38, 140), 17, DIM)
		var f: Array = _facts()
		for i: int in 3:
			var y: float = 194 + i * 46
			p.say(f[i][0], Vector2(38, y), 17, UiStyle.TEXT)
			p.say(f[i][1], Vector2(438, y), 18, UiStyle.TITLE, true, 2)
			p.bar(Rect2(38, y + 10, 400, 6), f[i][2])
		p.button(Rect2(36, 354, 250, 56), "Resume", func() -> void: pass, true)
		p.button(Rect2(302, 354, 150, 56), "Save now", func() -> void: pass)
		frame(p, Rect2(Vector2.ZERO, big.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Paused", Vector2(36, 62), 42, UiStyle.TITLE, true)
		p.say("Esc – back to the wood", Vector2(W - 36, 56), 15, DIM, false, 2)
		cap(p, "Other journeys", Vector2(36, 560))
		var w: float = (W - 72 - 2 * 18) / 3
		for i: int in 3:
			var r: Rect2 = Rect2(36 + i * (w + 18), 576, w, 252)
			p.plate(r, Color(0.085, 0.068, 0.05, 0.95), Color(0.95, 0.84, 0.6, 0.2))
			if i == 2:
				p.fog(Rect2(r.position + Vector2(6, 6), r.size - Vector2(12, 12)), 5)
				p.say("+  New journey", r.get_center() + Vector2(0, 9), 27, UiStyle.TITLE, true, 1)
				continue
			var o: Array = all[i + 1]
			var ph: Rect2 = Rect2(r.position + Vector2(6, 6), Vector2(w - 12, 180))
			p.photo(BookPage.place(o[0]), ph)
			p.shade(Rect2(ph.position.x, ph.end.y - 80, ph.size.x, 80), Color(INK, 0.0), Color(INK, 0.92))
			p.say(o[1], r.position + Vector2(22, 172), 27, UiStyle.TITLE, true)
			p.say(o[2] + "  ·  " + o[4], r.position + Vector2(22, 222), 17, UiStyle.TEXT)
			p.say(o[3], r.position + Vector2(w - 22, 222), 15, DIM, false, 2)
		p.button(Rect2(36, H - 82, 170, 46), "Settings", func() -> void: pass)
		p.button(Rect2(W - 36 - 170, H - 82, 170, 46), "Quit Game", func() -> void: pass)
		p.button(Rect2(W - 36 - 356, H - 82, 170, 46), "Main Menu", func() -> void: pass)
