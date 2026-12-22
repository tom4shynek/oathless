extends "res://tools/render/ui_cards/card.gd"
## The skill tree.

const KEYS: PackedStringArray = ["Q", "RMB", "R"]


func variants() -> Dictionary:
	return {"A_book": _book, "B_path": _path_page, "C_callings": _callings}


func _board(rect: Rect2) -> TalentBoard:
	var b: TalentBoard = TalentBoard.new()
	b.position = rect.position
	b.size = rect.size
	book.add_child(b)
	b.setup(s.player.talents)
	b.whole()
	return b


func _talent(id: String) -> TalentDefinition:
	return s.player.talents.get_talent(id)


func _ink(calling: String) -> Color:
	return UiStyle.CALLING[calling]


func _path(id: String) -> TalentPath:
	for p: TalentPath in s.player.talents.paths:
		if p.id == id:
			return p
	return null


func _greats(path: TalentPath) -> Array:
	return path.talents.filter(func(t: TalentDefinition) -> bool: return t.kind == TalentDefinition.Kind.GREAT)


## The three carried skills with their keys.
func _carried(p: BookPage, at: Vector2, side: float, words: bool = false) -> void:
	var ids: PackedStringArray = ["fan_of_knives", "shadowstep", ""]
	for i: int in 3:
		var r: Rect2 = Rect2(at + Vector2(i * (side + 14), 0), Vector2(side, side))
		var t: TalentDefinition = _talent(ids[i]) if ids[i] != "" else null
		p.plate(r, UiStyle.SLOT_FULL_BG if t != null else Color(0.05, 0.042, 0.033, 0.7), Color(GOLD, 0.7 if t != null else 0.25))
		if t != null:
			p.draw_texture_rect(t.icon, r.grow(-4), false)
		else:
			p.say("+", r.get_center() + Vector2(0, 11), 32, Color(DIM, 0.6), false, 1)
		UiStyle.draw_key(p, r.position + Vector2(11, 11), KEYS[i] if i != 1 else "•", 11.0)
		if words:
			p.say_in(t.display_name if t != null else "Empty", Vector2(r.get_center().x, r.end.y + 20), 15, side + 12, UiStyle.TEXT if t != null else DIM, true, 1)


func _attributes(p: BookPage, at: Vector2, step: float) -> void:
	var x: float = 0.0
	for k: int in 4:
		var a: Array = TalentWindow.ATTRIBUTES[k]
		var c: Vector2 = at + Vector2(x, 0)
		p.draw_circle(c, 18, _ink(a[1]).darkened(0.5), true, -1.0, true)
		p.draw_arc(c, 18, 0, TAU, 48, _ink(a[1]), 1.8, true)
		p.say(str(roundi(s.player.stats.total(a[0]))), c + Vector2(0, 6), 17, UiStyle.TITLE, false, 1)
		x += p.say(Stats.title(a[0]), c + Vector2(28, 6), 16, UiStyle.TEXT) + step


func _points(p: BookPage, right: Vector2) -> void:
	p.say("%d skill points" % s.player.progression.points, right, 25, GOLD, true, 2)


# ---------------------------------------------------------------- A: the journal's sister

func _book() -> void:
	open()
	var r: Rect2 = Rect2(36, 84, 1040, H - 120)
	var goal: TalentDefinition = _greats(_path("ranger"))[0]
	var b: TalentBoard = _board(r)
	b._set_hover(goal)
	over(r, func(p: BookPage) -> void:
		p.shade(Rect2(0, r.size.y - 80, r.size.x, 80), Color(INK, 0.0), Color(INK, 0.9))
		_attributes(p, Vector2(36, r.size.y - 30), 72)
		_points(p, Vector2(r.size.x - 22, 38))
		p.say("Take all back", Vector2(r.size.x - 22, 62), 15, DIM, false, 2)
		frame(p, Rect2(Vector2.ZERO, r.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Skills & Talents", Vector2(36, 62), 42, UiStyle.TITLE, true)
		ribbon(p, "Skills")
		var c: Color = _ink(goal.calling)
		var x: float = 1108.0
		var w: float = W - x - 36
		var h: Rect2 = Rect2(x, 84, w, 300)
		ground(p, h, "witch_hollow", Color(0.4, 0.42, 0.38))
		p.shade(Rect2(x, 234, w, 150), Color(INK, 0.0), Color(INK, 0.95))
		p.glow(h.get_center() - Vector2(0, 14), 220, Color(c, 0.6))
		p.medallion(goal.icon, h.get_center() - Vector2(0, 14), 108, GOLD)
		p.draw_arc(h.get_center() - Vector2(0, 14), 117, 0, TAU, 80, Color(c, 0.8), 2.0, true)
		frame(p, h)
		p.say(goal.display_name, Vector2(x + w * 0.5, 432), 36, UiStyle.TITLE, true, 1)
		p.say("Great talent  ·  Ranger", Vector2(x + w * 0.5, 458), 16, Color(c, 0.95), false, 1)
		p.para(goal.description, Vector2(x + 20, 494), w - 40, 20, BookPage.PROSE, 3, true)
		p.line(Vector2(x, 574), w)
		cap(p, "The way there", Vector2(x, 604))
		var way: PackedStringArray = s.player.talents.way_to(goal.id)
		p.say("%d points" % s.player.talents.way_to(goal.id).size(), Vector2(x + w, 604), 15, GOLD, false, 2)
		var step: float = minf((w - 60) / maxf(way.size() - 1, 1), 92.0)
		p.draw_line(Vector2(x + 30, 650), Vector2(x + 30 + step * (way.size() - 1), 650), Color(c, 0.5), 2.0)
		for i: int in way.size():
			var t: TalentDefinition = _talent(way[i])
			var at: Vector2 = Vector2(x + 30 + i * step, 650)
			if t.icon != null:
				p.medallion(t.icon, at, 27, Color(GOLD, 0.8))
			else:
				p.draw_circle(at, 15, c.darkened(0.6), true, -1.0, true)
				p.draw_arc(at, 15, 0, TAU, 32, c, 1.6, true)
				p.say("+1", at + Vector2(0, 5), 13, UiStyle.TITLE, false, 1)
		p.button(Rect2(x, 700, w, 50), "Learn the whole way", func() -> void: pass, true)
		p.line(Vector2(x, 778), w)
		cap(p, "Your three", Vector2(x, 824))
		cap(p, "skills", Vector2(x, 844))
		_carried(p, Vector2(x + 130, 800), 96)


# ---------------------------------------------------------------- B: one path at a time

func _path_page() -> void:
	open_whole(INK)
	var b: TalentBoard = _board(Rect2(0, 0, W, H))
	var path: TalentPath = _path("assassin")
	b.look_at(Vector2.from_angle(path.angle) * 830.0 + Vector2(60, 90), 0.8, true)
	var pick: TalentDefinition = _talent("vital_points")
	b._set_hover(pick)
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.shade(Rect2(0, 0, 640, H), Color(INK, 0.98), Color(INK, 0.0), true)
		p.shade(Rect2(W - 620, 0, 620, H), Color(INK, 0.0), Color(INK, 0.97), true)
		p.shade(Rect2(0, H - 170, W, 170), Color(INK, 0.0), Color(INK, 0.95))
		p.say("Skills & Talents", Vector2(60, 84), 46, UiStyle.TITLE, true)
		p.say("Level 14", Vector2(62, 114), 17, UiStyle.ENCHANT)
		xp(p, Rect2(142, 105, 220, 7))
		var y: float = 146.0
		for id: String in ["assassin", "ranger", "berserker", "guardian", "stormcaller", "grovekeeper", "spellbow", "reaver", "runeguard"]:
			var o: TalentPath = _path(id)
			var on: bool = id == "assassin"
			var c: Color = _ink(o.calling)
			var r: Rect2 = Rect2(60, y, 340, 78)
			p.plate(r, Color(c.darkened(0.72), 0.97) if on else Color(0.075, 0.06, 0.045, 0.88), Color(c, 0.95 if on else 0.22))
			p.medallion((_greats(o)[0] as TalentDefinition).icon, r.position + Vector2(42, 39), 29, Color(c, 0.9 if on else 0.55))
			p.say(o.display_name, r.position + Vector2(86, 34), 23, UiStyle.TITLE if on else UiStyle.TEXT, true)
			p.say(o.motto if o.motto != "" else "Between two callings", r.position + Vector2(86, 57), 14, DIM)
			var spent: int = s.player.talents.spent_in(o)
			p.say("%d / %d" % [spent, o.talents.size()], r.position + Vector2(326, 34), 15, UiStyle.TEXT if spent > 0 else DIM, false, 2)
			p.bar(Rect2(r.position + Vector2(86, 65), Vector2(240, 5)), spent / float(o.talents.size()), c)
			y += 86
		var x: float = W - 440.0
		p.plate(Rect2(x - 32, 116, 444, 770), Color(0.07, 0.056, 0.042, 0.95), Color(0.95, 0.84, 0.6, 0.2), 9, 12)
		var w: float = 380.0
		_points(p, Vector2(W - 60, 84))
		p.glow(Vector2(x + w * 0.5, 250), 190, Color(_ink("hunter"), 0.5))
		p.medallion(pick.icon, Vector2(x + w * 0.5, 250), 88, Color(GOLD, 0.9))
		p.say(pick.display_name, Vector2(x + w * 0.5, 386), 34, UiStyle.TITLE, true, 1)
		p.say("Passive talent  ·  Assassin", Vector2(x + w * 0.5, 412), 16, Color(_ink("hunter"), 0.95), false, 1)
		p.para(pick.description, Vector2(x, 450), w, 21, BookPage.PROSE, 3, true)
		p.button(Rect2(x, 512, w, 50), "Learn", func() -> void: pass, true)
		p.line(Vector2(x, 596), w)
		cap(p, "At the end of the path", Vector2(x, 630))
		var great: Array = _greats(path)
		for i: int in mini(great.size(), 3):
			var t: TalentDefinition = great[i]
			p.medallion(t.icon, Vector2(x + 34, 680 + i * 84), 32, Color(GOLD, 0.8 if s.player.talents.rank(t.id) > 0 else 0.35))
			p.say(t.display_name, Vector2(x + 82, 674 + i * 84), 21, UiStyle.TITLE, true)
			p.say("Yours" if s.player.talents.rank(t.id) > 0 else "%d point%s away" % [s.player.talents.way_to(t.id).size(), "" if s.player.talents.way_to(t.id).size() == 1 else "s"], Vector2(x + 82, 698 + i * 84), 15, UiStyle.GOOD if s.player.talents.rank(t.id) > 0 else DIM)
		p.plate(Rect2(768, H - 154, 324, 134), Color(0.07, 0.056, 0.042, 0.95), Color(0.95, 0.84, 0.6, 0.2), 9, 10)
		_carried(p, Vector2(790, H - 138), 84, true)
		_attributes(p, Vector2(W - 640, H - 50), 66))


# ---------------------------------------------------------------- C: three callings

func _callings() -> void:
	open()
	var all: Array = [["warrior", "Warrior", ["berserker", "guardian"], "forest_guardian", "guardian_maul", "old_battlefield"],
		["hunter", "Hunter", ["assassin", "ranger"], "forest_stalker", "forestheart_bow", "still_pond"], ["mage", "Mage", ["stormcaller", "grovekeeper"], "forestheart_druid", "forestheart_staff", "stone_ring"]]
	var gap: float = 16.0
	var w: float = (W - 72 - gap * 2) / 3
	for i: int in 3:
		var o: Array = all[i]
		var c: Color = _ink(o[0])
		var r: Rect2 = Rect2(36 + i * (w + gap), 84, w, 700)
		over(r, func(p: BookPage) -> void:
			ground(p, Rect2(Vector2.ZERO, r.size), o[5], Color(0.5, 0.48, 0.45).lerp(c, 0.18))
			p.glow(Vector2(w * 0.5, 210), 330, Color(c, 0.45)))
		stage(Rect2(r.position + Vector2(0, 4), Vector2(w, 470)), figure(o[3], o[4]), Vector3(0.75, 1.55, 3.9), Vector3(0, 1.27, 0), 27.0)
		over(r, func(p: BookPage) -> void:
			p.shade(Rect2(0, 220, w, 220), Color(INK, 0.0), Color(INK, 0.96))
			p.draw_rect(Rect2(0, 440, w, 260), Color(INK, 0.96))
			p.say(o[1], Vector2(24, 52), 38, c.lightened(0.45), true)
			var spent: int = 0
			for id: String in o[2]:
				spent += s.player.talents.spent_in(_path(id))
			p.say("%d points" % spent, Vector2(w - 24, 48), 17, UiStyle.TEXT if spent > 0 else DIM, false, 2)
			for k: int in 2:
				var path: TalentPath = _path(o[2][k])
				var y: float = 372 + k * 164
				var had: int = s.player.talents.spent_in(path)
				p.say(path.display_name, Vector2(24, y), 27, UiStyle.TITLE, true)
				p.say(path.motto, Vector2(24, y + 24), 15, DIM)
				p.say("%d / %d" % [had, path.talents.size()], Vector2(w - 24, y), 16, UiStyle.TEXT, false, 2)
				p.bar(Rect2(w - 164, y + 12, 140, 6), had / float(path.talents.size()), c)
				var shown: Array = path.talents.filter(func(t: TalentDefinition) -> bool: return t.kind in [TalentDefinition.Kind.GREAT, TalentDefinition.Kind.SKILL])
				var st: float = (w - 48 - 60) / maxf(shown.size() - 1, 1)
				for n: int in shown.size():
					var t: TalentDefinition = shown[n]
					var on: bool = s.player.talents.rank(t.id) > 0
					var at: Vector2 = Vector2(54 + n * minf(st, 84), y + 76)
					if on:
						p.glow(at, 58, Color(c, 0.6))
					p.medallion(t.icon, at, 30, GOLD if on else Color(c, 0.4))
					if not on:
						p.draw_circle(at, 30, Color(INK, 0.45), true, -1.0, true)
			frame(p, Rect2(Vector2.ZERO, r.size), Color(c, 0.75 if i == 1 else 0.28)))
	book._brush = func(p: BookPage) -> void:
		p.say("Skills & Talents", Vector2(36, 62), 42, UiStyle.TITLE, true)
		p.say("%d skill points" % s.player.progression.points, Vector2(360, 60), 22, GOLD, true)
		ribbon(p, "Skills")
		_attributes(p, Vector2(56, 850), 64)
		_carried(p, Vector2(720, 806), 86)
		p.button(Rect2(W - 36 - 250, 824, 250, 54), "Open the whole tree", func() -> void: pass, true)
		p.button(Rect2(W - 36 - 420, 824, 156, 54), "Take all back", func() -> void: pass)
