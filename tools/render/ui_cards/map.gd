extends "res://tools/render/ui_cards/card.gd"
## The full map.

const LIVES: Dictionary = {"wolf": ["wolf", "alpha_wolf"], "bear": ["bear", "giant_bear"], "cave": ["giant_spider", "forest_slime"], "ruin": ["forest_skeleton", "ancient_guardian"], "shrine": ["goblin_mage", "goblin_shaman"], "bandit": ["forest_bandit"],
	"battle": ["forest_skeleton"], "witch": ["goblin_shaman", "forest_slime"], "hamlet": ["forest_bandit"], "serpent": ["giant_spider"], "mine": ["forest_goblin"], "blight": ["corrupted_treant", "blighted_treant"], "guardian": ["corrupted_guardian"], "grove": ["white_stag"]}
const NAMES: Dictionary = {"wolf": "Wolves", "alpha_wolf": "Alpha Wolf"}


func variants() -> Dictionary:
	return {"A_book": _book, "B_whole": _whole, "C_photos": _photos}


func _where(id: String) -> Vector2:
	return WorldPlaces.PLACES[id]["at"]


func _far(id: String) -> int:
	return roundi(_where(id).distance_to(Vector2(s.player.global_position.x, s.player.global_position.z)))


func _legend(p: BookPage, at: Vector2, step: float) -> void:
	var words: PackedStringArray = ["Quest", "Main story", "Waystone", "You", "Encampment"]
	for i: int in words.size():
		var c: Vector2 = at + Vector2(i * step, 0)
		match i:
			0: MapView.quest_badge(p, c, 1, 11.0)
			1: MapView.quest_badge(p, c, 1, 11.0, true)
			2: MapView.waystone_icon(p, c, 0.9)
			3: MapView.player_icon(p, c, Vector2.UP, 0.9)
			4: MapView.encampment_icon(p, c, true, 0.7)
		p.say(words[i], c + Vector2(20, 6), 15, UiStyle.TEXT)


func _zoom(p: BookPage, at: Vector2) -> void:
	for i: int in 2:
		var r: Rect2 = Rect2(at + Vector2(0, i * 46), Vector2(40, 40))
		p.plate(r, Color(0.1, 0.08, 0.06, 0.94), Color(0.95, 0.84, 0.6, 0.35))
		p.say(["+", "–"][i], r.get_center() + Vector2(0, 9), 26, UiStyle.TITLE, false, 1)


func _lives(p: BookPage, kind: String, at: Vector2, r: float, step: float) -> void:
	var all: Array = LIVES[kind]
	for i: int in all.size():
		p.medallion(BookPage.small(all[i]), at + Vector2(i * step + r, 0), r, Color(0.92, 0.42, 0.32, 0.75))
		p.say_in((load("res://data/enemies/%s.tres" % all[i]) as EnemyDefinition).display_name, at + Vector2(i * step + r * 2 + 12, 6), 19, step - r * 2 - 16, UiStyle.TITLE, true)


## What the place is worth going for.
func _finds(p: BookPage, at: Vector2, ids: PackedStringArray, side: float) -> void:
	for i: int in ids.size():
		cell(p, Rect2(at.x + i * (side + 8), at.y, side, side), ItemDefinition.by_id(ids[i]))


# ---------------------------------------------------------------- A: the journal's sister

func _book() -> void:
	open()
	var r: Rect2 = Rect2(36, 84, 1040, H - 120)
	var view: MapView = chart(r, Vector2(300, -90), 560)
	over(r, func(p: BookPage) -> void:
		var pin: Vector2 = view.world_to_local(_where("moonfang_den"))
		p.draw_arc(pin, 34, 0, TAU, 64, GOLD, 2.5, true)
		p.glow(pin, 80, Color(GOLD, 0.35))
		p.draw_rect(Rect2(0, r.size.y - 52, r.size.x, 52), Color(INK, 0.93))
		_legend(p, Vector2(30, r.size.y - 26), 150)
		_zoom(p, Vector2(r.size.x - 56, 16))
		frame(p, Rect2(Vector2.ZERO, r.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Wildwood", Vector2(36, 62), 42, UiStyle.TITLE, true)
		p.say("You are by the Still Pond", Vector2(252, 60), 16, DIM)
		ribbon(p, "Map")
		var x: float = 1108.0
		var w: float = W - x - 36
		p.say("Moonfang Den", Vector2(x, 122), 36, UiStyle.TITLE, true)
		p.say("Wolves' land  ·  level 12  ·  %d m from you" % _far("moonfang_den"), Vector2(x, 148), 16, DIM)
		var ph: Rect2 = Rect2(x, 166, w, w * 0.56)
		p.photo(BookPage.place("moonfang_den"), ph)
		frame(p, ph)
		var y: float = ph.end.y + 36
		cap(p, "Who lives there", Vector2(x, y))
		_lives(p, "wolf", Vector2(x, y + 44), 30, w * 0.5)
		y += 106
		cap(p, "What it holds", Vector2(x, y))
		_finds(p, Vector2(x, y + 14), ["wolf_pelt", "leather", "crystal_shard", "enchanting_stone", "ancient_ring"], 66)
		y += 114
		cap(p, "Your quest here", Vector2(x, y))
		var q: Rect2 = Rect2(x, y + 14, w, 72)
		p.plate(q, Color(0.17, 0.135, 0.09, 0.95), Color(GOLD, 0.5))
		p.medallion(BookPage.small("npc_edric"), q.position + Vector2(40, 36), 26, Color(GOLD, 0.7))
		p.say("Moonfang", q.position + Vector2(82, 32), 22, UiStyle.TITLE, true)
		p.say("Kill the alpha wolves  0 / 3", q.position + Vector2(82, 55), 15, DIM)
		MapView.quest_badge(p, q.position + Vector2(w - 34, 36), 2, 13.0)
		p.button(Rect2(x, H - 86, w * 0.62, 50), "Mark on the map", func() -> void: pass, true)
		p.button(Rect2(x + w * 0.62 + 12, H - 86, w * 0.38 - 12, 50), "All places", func() -> void: pass)


# ---------------------------------------------------------------- B: nothing but the map

func _whole() -> void:
	open_whole(INK)
	var view: MapView = chart(Rect2(0, 0, W, H), Vector2(0, 0), 588, Color(0.9, 0.87, 0.82))
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.shade(Rect2(0, 0, W, 190), Color(INK, 0.95), Color(INK, 0.0))
		p.shade(Rect2(0, H - 250, W, 250), Color(INK, 0.0), Color(INK, 0.96))
		p.shade(Rect2(0, 0, 260, H), Color(INK, 0.75), Color(INK, 0.0), true)
		p.shade(Rect2(W - 260, 0, 260, H), Color(INK, 0.0), Color(INK, 0.75), true)
		p.say("Wildwood", Vector2(60, 82), 54, UiStyle.TITLE, true)
		p.say("You are by the Still Pond", Vector2(62, 114), 17, DIM)
		var end: float = chips(p, Vector2(1140, 44), ["Quests", "Dangers", "Mines", "Waystone", "Camps", "Finds"], 0, 36)
		p.say("M / Esc – close", Vector2(end + 14, 68), 14, DIM)
		var pin: Vector2 = view.world_to_local(_where("moonfang_den"))
		p.glow(pin, 100, Color(GOLD, 0.4))
		p.draw_arc(pin, 38, 0, TAU, 64, GOLD, 2.5, true)
		var c: Rect2 = Rect2(pin.x - 470, pin.y - 90, 390, 372)
		p.draw_line(Vector2(c.end.x, pin.y), pin - Vector2(38, 0), Color(GOLD, 0.8), 1.5, true)
		p.plate(c, Color(0.075, 0.06, 0.045, 0.98), Color(GOLD, 0.5), 7, 14)
		var ph: Rect2 = Rect2(c.position + Vector2(6, 6), Vector2(378, 196))
		p.photo(BookPage.place("moonfang_den"), ph)
		p.shade(Rect2(ph.position.x, ph.end.y - 90, ph.size.x, 90), Color(INK, 0.0), Color(INK, 0.95))
		p.say("Moonfang Den", c.position + Vector2(20, 186), 29, UiStyle.TITLE, true)
		p.say("Level 12", c.position + Vector2(370, 186), 16, Color(0.95, 0.55, 0.4), false, 2)
		p.say("Wolves' land  ·  %d m" % _far("moonfang_den"), c.position + Vector2(20, 226), 16, DIM)
		for i: int in 2:
			p.medallion(BookPage.small(LIVES["wolf"][i]), c.position + Vector2(290 + i * 52, 230), 23, Color(0.92, 0.42, 0.32, 0.75))
		p.say("Moonfang", c.position + Vector2(56, 274), 20, UiStyle.TITLE, true)
		MapView.quest_badge(p, c.position + Vector2(33, 268), 2, 12.0)
		p.say("Kill the alpha wolves  0 / 3", c.position + Vector2(56, 296), 15, DIM)
		p.button(Rect2(c.position + Vector2(16, 318), Vector2(358, 40)), "Mark on the map", func() -> void: pass, true)
		var quests: Array = [["The Furnace", "Make Iron Ingot  3 / 5", "tor", true], ["Moonfang", "Kill the alpha wolves  0 / 3", "edric", false], ["Seven Sheep", "Defeat Wolves  1 / 5", "maud", false], ["Rubbings", "Coal  ·  Coal Mine  1 / 3", "ingrith", false]]
		for i: int in quests.size():
			var story: bool = quests[i][3]
			var t: Rect2 = Rect2(60 + i * 352, H - 128, 338, 84)
			p.plate(t, Color(0.19, 0.15, 0.095, 0.97) if i == 1 else Color(0.085, 0.068, 0.05, 0.93), Color(BLUE if story else GOLD, 0.9 if i == 1 else 0.35))
			p.medallion(BookPage.small("npc_" + quests[i][2]), t.position + Vector2(46, 42), 30, Color(BLUE if story else GOLD, 0.7))
			p.say(quests[i][0], t.position + Vector2(92, 38), 22, UiStyle.TITLE, true)
			p.say(quests[i][1], t.position + Vector2(92, 62), 15, DIM)
			MapView.quest_badge(p, t.position + Vector2(312, 26), i + 1, 12.0, story)
		_zoom(p, Vector2(W - 100, H - 280))
		p.say("200 m", Vector2(W - 100, H - 78), 15, UiStyle.TEXT, false, 1)
		p.draw_line(Vector2(W - 60 - 367, H - 62), Vector2(W - 60, H - 62), Color(UiStyle.TITLE, 0.8), 2.0)
		p.say("Wheel – zoom    Space – find yourself", Vector2(W - 60, H - 36), 14, DIM, false, 2))


# ---------------------------------------------------------------- C: the places by their pictures

func _photos() -> void:
	open()
	var left: float = 420.0
	var r: Rect2 = Rect2(left + 36, 84, W - left - 72, H - 120)
	var view: MapView = chart(r, Vector2(10, 0), 575, Color(0.6, 0.57, 0.52))
	view.show_labels = false
	view._marks.visible = false
	over(r, func(p: BookPage) -> void:
		var names: Array[Callable] = []  # over all the pictures
		for id: String in WorldPlaces.PLACES:
			var t: Texture2D = BookPage.place(id)
			var pin: Vector2 = view.world_to_local(_where(id))
			if t == null or not Rect2(Vector2.ZERO, r.size).grow(-70).has_point(pin):
				continue
			var known: bool = int(WorldPlaces.PLACES[id].get("level", 15)) < 13 or id == "grizzly_dell"
			var on: bool = id == "forest_cave"
			var side: float = 52.0 if on else 32.0
			if on:
				p.glow(pin, 130, Color(GOLD, 0.5))
			_round(p, t if known else null, pin, side, GOLD if on else Color(0.95, 0.84, 0.6, 0.6 if known else 0.25))
			if not known:
				p.say("?", pin + Vector2(0, 10), 28, Color(UiStyle.CAPTION, 0.6), true, 1)
			else:
				names.append(func() -> void: p.say(WorldPlaces.PLACES[id]["name"], pin + Vector2(0, side + 21), 19 if on else 16, UiStyle.TITLE if on else UiStyle.TEXT, true, 1))
				var lv: Vector2 = pin + Vector2(side * 0.72, -side * 0.72)
				p.draw_circle(lv, 13, Color(0.09, 0.07, 0.05), true, -1.0, true)
				p.draw_arc(lv, 13, 0, TAU, 32, Color(0.95, 0.84, 0.6, 0.5), 1.2, true)
				p.say(str(WorldPlaces.PLACES[id].get("level", 15)), lv + Vector2(0, 5), 14, UiStyle.TITLE, false, 1)
		for one: Callable in names:
			one.call()
		var home: Vector2 = view.world_to_local(Vector2(s.player.global_position.x, s.player.global_position.z))
		p.glow(home, 40, Color(0.5, 0.8, 1.0, 0.4))
		MapView.player_icon(p, home, Vector2.UP, 1.5)
		p.say("You", home + Vector2(0, 34), 16, UiStyle.TITLE, true, 1)
		_zoom(p, Vector2(r.size.x - 56, 16))
		frame(p, Rect2(Vector2.ZERO, r.size)))
	book._brush = func(p: BookPage) -> void:
		p.say("Wildwood", Vector2(36, 62), 42, UiStyle.TITLE, true)
		ribbon(p, "Map")
		p.say("Places found", Vector2(36, 104), 16, DIM)
		p.say("21 of 47", Vector2(left, 104), 16, UiStyle.TEXT, false, 2)
		p.bar(Rect2(36, 114, left - 36, 6), 21.0 / 47.0)
		var groups: Array = [["Near home", ["homestead", "encampment", "forest_cave", "iron_mine", "wolf_territory"]], ["The wide wood", ["witch_hollow", "old_battlefield", "moonfang_den"]]]
		var y: float = 152.0
		for g: Array in groups:
			cap(p, g[0], Vector2(36, y))
			y += 12
			for id: String in g[1]:
				var on: bool = id == "forest_cave"
				var t: Rect2 = Rect2(36, y, left - 36, 84)
				p.plate(t, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.085, 0.068, 0.05, 0.9), Color(GOLD, 0.8 if on else 0.13))
				var ph: Rect2 = Rect2(t.position + Vector2(6, 6), Vector2(122, 72))
				p.photo(BookPage.place(id), ph)
				var info: Dictionary = WorldPlaces.PLACES.get(id, {"name": "Your homestead" if id == "homestead" else "Goblin Encampment", "level": 1 if id == "homestead" else 8, "icon": ""})
				p.say_in(info["name"], t.position + Vector2(142, 38), 21, 196, UiStyle.TITLE, true)
				p.say("Level %d%s" % [info["level"], "  ·  %d m" % _far(id) if WorldPlaces.PLACES.has(id) else ""], t.position + Vector2(142, 62), 15, DIM)
				if id in ["moonfang_den", "encampment"]:
					MapView.quest_badge(p, t.position + Vector2(t.size.x - 24, 24), 2 if id == "moonfang_den" else 1, 11.0, id == "encampment")
				y += 91
			y += 22


func _round(p: BookPage, t: Texture2D, at: Vector2, r: float, rim: Color) -> void:
	p.draw_circle(at, r + 3, Color(0, 0, 0, 0.55), true, -1.0, true)
	p.draw_circle(at, r, Color(0.09, 0.074, 0.056), true, -1.0, true)
	if t != null:
		var pts: PackedVector2Array = []
		var uvs: PackedVector2Array = []
		for k: int in 48:
			var d: Vector2 = Vector2.from_angle(TAU * k / 48.0)
			pts.append(at + d * r)
			uvs.append(Vector2(0.5 + d.x * 0.3, 0.5 + d.y * 0.5))
		p.draw_polygon(pts, PackedColorArray([Color.WHITE]), uvs, t)
	p.draw_arc(at, r, 0, TAU, 64, rim, 2.2, true)
