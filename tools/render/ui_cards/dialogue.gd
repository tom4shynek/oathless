extends "res://tools/render/ui_cards/card.gd"
## Talking to somebody.

const WHO: String = "edric"
const QUEST: String = "edric_moonfang"


func variants() -> Dictionary:
	return {"A_portrait": _portrait, "B_page": _page, "C_cinema": _cinema}


func _npc() -> NpcDefinition:
	return NpcDefinition.by_id(WHO)


func _words() -> String:
	return "East. Moonfang Den. The pack that took my brother's hand. Three alphas lead it. Old ones."


func _bars(p: BookPage, h: float) -> void:
	p.draw_rect(Rect2(0, 0, W, h), Color(0.015, 0.013, 0.01))
	p.draw_rect(Rect2(0, H - h, W, h), Color(0.015, 0.013, 0.01))


func _there(away: float, beside: Vector2 = Vector2(1.4, 2.2)) -> void:
	hud(false)
	var a: Node3D = s.main.quests.actors[WHO]
	var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
	await s._go(at + beside, away)


func _answers(p: BookPage, at: Vector2, w: float, h: float = 46.0, gap: float = 8.0, on: int = 0) -> void:
	var all: Array = [["I'll bring quiet.", "Take the quest"], ["What happened to your brother?", ""], ["That's your fight.", "Leave"]]
	for i: int in all.size():
		var r: Rect2 = Rect2(at.x, at.y + i * (h + gap), w, h)
		p.plate(r, Color(0.3, 0.235, 0.14, 0.97) if i == on else Color(0.1, 0.08, 0.06, 0.88), Color(GOLD, 0.8 if i == on else 0.16))
		UiStyle.draw_key(p, r.position + Vector2(26, h * 0.5), str(i + 1), 12.0)
		p.say(all[i][0], r.position + Vector2(54, h * 0.5 + 7), 21, UiStyle.TITLE if i == on else UiStyle.TEXT, true)
		p.say(all[i][1], Vector2(r.end.x - 18, r.position.y + h * 0.5 + 5), 14, Color(GOLD, 0.9) if i == on else DIM, false, 2)


func _reward(p: BookPage, at: Vector2, side: float) -> void:
	var q: QuestDefinition = QuestDefinition.by_id(QUEST)
	var t: Dictionary = {"coin": q.coins}
	t.merge(q.items)
	p.gifts(at, q.xp, t, side)


# ---------------------------------------------------------------- A: the speaker steps before the panel

func _portrait() -> void:
	await _there(11.0)
	open_whole()
	var r: Rect2 = Rect2(150, H - 372, 1620, 320)
	book._brush = func(p: BookPage) -> void:
		p.shade(Rect2(0, H - 620, W, 620), Color(INK, 0.0), Color(INK, 0.95))
		p.draw_rect(Rect2(0, 0, W, 70), Color(0.015, 0.013, 0.01))
		p.plate(r, Color(0.07, 0.056, 0.042, 0.97), Color(0.95, 0.84, 0.6, 0.24), 10, 18)
		p.glow(Vector2(360, H - 330), 330, Color(1.0, 0.76, 0.42, 0.3))
	stage(Rect2(110, H - 660, 500, 608), person(_npc().model_path()), Vector3(0.45, 1.62, 2.1), Vector3(0.0, 1.38, 0), 27.0)
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.shade(Rect2(r.position.x + 1, H - 170, 460, 117), Color(0.07, 0.056, 0.042, 0.0), Color(0.07, 0.056, 0.042, 1.0))
		p.say(_npc().display_name, Vector2(360, H - 92), 30, UiStyle.TITLE, true, 1)
		p.say(_npc().title, Vector2(360, H - 68), 16, DIM, false, 1)
		p.para(_words(), Vector2(620, r.position.y + 50), 640, 25, BookPage.PROSE, 3)
		_answers(p, Vector2(616, r.position.y + 142), 650)
		var c: Rect2 = Rect2(1296, r.position.y + 18, 456, 284)
		p.plate(c, Color(0.05, 0.04, 0.03, 0.95), Color(GOLD, 0.35))
		var ph: Rect2 = Rect2(c.position + Vector2(5, 5), Vector2(446, 144))
		p.photo(BookPage.place("moonfang_den"), ph)
		p.shade(Rect2(ph.position.x, ph.end.y - 80, ph.size.x, 80), Color(0.05, 0.04, 0.03, 0.0), Color(0.05, 0.04, 0.03, 0.97))
		p.say("Moonfang", c.position + Vector2(20, 138), 29, UiStyle.TITLE, true)
		p.say("Level 7", c.position + Vector2(436, 138), 15, DIM, false, 2)
		p.say("Go to Moonfang Den, kill its three alphas", c.position + Vector2(20, 172), 16, UiStyle.TEXT)
		_reward(p, c.position + Vector2(20, 198), 64))


# ---------------------------------------------------------------- B: a page of the journal

func _page() -> void:
	open(1500, 860)
	var r: Rect2 = Rect2(0, 0, 600, H)
	over(r, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, r.size), "trapper_cabin", Color(0.66, 0.62, 0.55))
		p.glow(Vector2(300, 330), 380, Color(1.0, 0.78, 0.45, 0.4)))
	stage(r, person(_npc().model_path()), Vector3(0.5, 1.55, 2.9), Vector3(0.0, 1.2, 0), 28.0)
	over(r, func(p: BookPage) -> void:
		p.shade(Rect2(0, H - 280, 600, 280), Color(INK, 0.0), Color(INK, 0.97))
		p.shade(Rect2(430, 0, 170, H), Color(INK, 0.0), Color(INK, 0.75), true)
		p.say(_npc().display_name, Vector2(36, H - 78), 42, UiStyle.TITLE, true)
		p.say("Trapper  ·  Trapper's Cabin", Vector2(38, H - 48), 17, DIM))
	book._brush = func(p: BookPage) -> void:
		var q: QuestDefinition = QuestDefinition.by_id(QUEST)
		var x: float = 640.0
		var w: float = W - x - 40
		p.say("Moonfang", Vector2(x, 78), 42, UiStyle.TITLE, true)
		p.say("Side quest  ·  Level 7", Vector2(x, 108), 16, DIM)
		p.pips(Vector2(W - 40, 66), [false, false, false], 9, 26)
		p.para("“%s”" % _words(), Vector2(x, 164), w, 27, BookPage.PROSE, 4)
		var things: Array = [["moonfang_den", "Go to Moonfang Den", true], ["alpha_wolf", "Defeat 3 Alpha Wolves", false], ["wolf_bones_01", "Find the skull of Moonfang", false]]
		var tw: float = (w - 28) / 3
		for i: int in 3:
			var c: Rect2 = Rect2(x + i * (tw + 14), 288, tw, 176)
			p.plate(c, Color(0.085, 0.068, 0.05, 0.95), Color(GOLD, 0.5 if i == 0 else 0.2))
			if things[i][2]:
				p.photo(BookPage.place(things[i][0]), Rect2(c.position + Vector2(5, 5), Vector2(tw - 10, 126)))
			else:
				p.photo(BookPage.soft("moonfang_den"), Rect2(c.position + Vector2(5, 5), Vector2(tw - 10, 126)), Color(0.5, 0.48, 0.44))
				p.thing(BookPage.portrait(things[i][0]) if BookPage.portrait(things[i][0]) != null else BookPage.small(things[i][0]), c.position + Vector2(tw * 0.5, 68), 122)
			p.say_in(things[i][1], Vector2(c.get_center().x, c.end.y - 15), 17, tw - 14, UiStyle.TITLE, true, 1)
		var g: Rect2 = Rect2(x, 480, w, 92)
		p.plate(g, Color(0.065, 0.052, 0.04, 0.9), Color(0.95, 0.84, 0.6, 0.16))
		cap(p, "Reward", g.position + Vector2(22, 52))
		_reward(p, g.position + Vector2(106, 14), 64)
		p.line(Vector2(x, 600), w)
		_answers(p, Vector2(x, 624), w, 58, 10)
		p.say("1 – 3 or click", Vector2(W - 40, 836), 14, DIM, false, 2)


# ---------------------------------------------------------------- C: like a film

func _cinema() -> void:
	await _there(9.0, Vector2(1.7, 1.0))
	open_whole()
	book._brush = func(p: BookPage) -> void:
		p.shade(Rect2(0, H - 560, W, 560), Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.93))
		p.say(_npc().display_name, Vector2(960, H - 392), 26, GOLD, true, 1)
		p.para(_words(), Vector2(460, H - 346), 1000, 32, Color(0.98, 0.95, 0.88), 2, true)
		p.line(Vector2(760, H - 264), 400)
		var all: PackedStringArray = ["I'll bring quiet.", "What happened to your brother?", "That's your fight."]
		var x: float = 960 - (all.size() * 400 + 2 * 20) * 0.5
		for i: int in all.size():
			var r: Rect2 = Rect2(x + i * 420, H - 230, 400, 58)
			if i == 0:
				p.glow(r.get_center(), 260, Color(1.0, 0.72, 0.3, 0.3))
			p.plate(r, Color(0.3, 0.235, 0.14, 0.95) if i == 0 else Color(0.06, 0.05, 0.04, 0.8), Color(GOLD, 0.8 if i == 0 else 0.22))
			UiStyle.draw_key(p, r.position + Vector2(30, 29), str(i + 1), 12.0)
			p.say(all[i], r.position + Vector2(214, 36), 21, UiStyle.TITLE if i == 0 else UiStyle.TEXT, true, 1)
		var c: Rect2 = Rect2(W - 432, 132, 380, 154)
		p.plate(c, Color(0.06, 0.048, 0.036, 0.9), Color(GOLD, 0.3), 8, 12)
		cap(p, "Side quest  ·  Level 7", c.position + Vector2(20, 30), GOLD)
		p.say("Moonfang", c.position + Vector2(20, 64), 28, UiStyle.TITLE, true)
		_reward(p, c.position + Vector2(20, 82), 54)
		_bars(p, 96.0)
