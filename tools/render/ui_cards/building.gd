extends "res://tools/render/ui_cards/card.gd"
## The menu of the Building Hammer; the world stays in sight.

const MATS: Dictionary = {"block_wood": ["Logs", "wall_log"], "block_boards": ["Boards", "wall_boards"], "block_timber": ["Timber frame", "wall_timber"], "block_stone": ["Stone", "wall_stone"], "block_willow": ["Willow", "wall_willow"], "block_fieldstone": ["Field stone", "wall_field"]}
const TABS: Dictionary = {"Foundations": "floor_boards", "Walls": "wall_timber", "Roofs": "roof_thatch", "Fences": "palisade", "Furniture": "armchair", "Lights": "lantern_post", "Decor": "statue", "Stations": "furnace"}


func variants() -> Dictionary:
	return {"A_side": _side, "B_shelf": _shelf, "C_wheel": _wheel}


func _shapes(stem: String) -> Array[BuildPieceDefinition]:
	var out: Array[BuildPieceDefinition] = []
	for f: String in DirAccess.get_files_at(BuildPieceDefinition.FOLDER):
		var id: String = f.trim_suffix(".remap").trim_suffix(".tres")
		if id.begins_with(stem):
			out.append(BuildPieceDefinition.by_id(id))
	return out


func _icon(id: String) -> Texture2D:
	var d: BuildPieceDefinition = BuildPieceDefinition.by_id(id)
	return BookPage.icon(d.item.id if d != null and d.item != null else id)


func _piece(rect: Rect2, id: String, turn: Vector3 = Vector3(28, 14, 0)) -> void:
	model(rect, "res://assets/source_models/wildwood/%s.gltf" % BuildPieceDefinition.by_id(id).model, turn, 0.88)


func _cost(p: BookPage, at: Vector2, id: String, side: float) -> void:
	var d: BuildPieceDefinition = BuildPieceDefinition.by_id(id)
	if d.material == null:
		return
	cell(p, Rect2(at, Vector2(side, side)), d.material)
	p.say(d.material.display_name, at + Vector2(side + 14, side * 0.42), 19, UiStyle.TITLE, true)
	p.say("%d of 40 in the backpack" % d.cost, at + Vector2(side + 14, side * 0.42 + 24), 15, UiStyle.GOOD)


func _keys(p: BookPage, right: Vector2) -> void:
	p.say("Click – build    R / Q – turn    X – take down    Wheel – next piece", right, 15, UiStyle.TEXT, false, 2)


# ---------------------------------------------------------------- A: a book at the side

func _side() -> void:
	hud(false)
	open_whole()
	var r: Rect2 = Rect2(36, 36, 540, H - 72)
	var panel: WoodPanel = WoodPanel.make(0)
	panel.position = r.position
	panel.custom_minimum_size = r.size
	book.add_child(panel)
	var top: Rect2 = Rect2(r.position + Vector2(24, 150), Vector2(r.size.x - 48, 270))
	over(top, func(p: BookPage) -> void:
		ground(p, Rect2(Vector2.ZERO, top.size), "homestead", Color(0.6, 0.55, 0.48))
		p.glow(Vector2(top.size.x * 0.5, 130), 230, Color(1.0, 0.8, 0.5, 0.35)))
	_piece(top, "wall_timber_window")
	over(r, func(p: BookPage) -> void:
		p.say("Building", Vector2(24, 60), 40, UiStyle.TITLE, true)
		p.say("X – take down", Vector2(r.size.x - 24, 56), 15, DIM, false, 2)
		var i: int = 0
		var side: float = (r.size.x - 48 - 7 * 6) / 8
		for t: String in TABS:
			var c: Rect2 = Rect2(24 + i * (side + 6), 80, side, side)
			p.plate(c, Color(0.36, 0.28, 0.16, 0.98) if t == "Walls" else Color(0.12, 0.098, 0.075, 0.9), Color(GOLD, 0.7 if t == "Walls" else 0.14))
			p.thing(_icon(TABS[t]), c.get_center(), side - 10)
			i += 1
		frame(p, Rect2(24, 150, r.size.x - 48, 270))
		p.shade(Rect2(25, 340, r.size.x - 50, 79), Color(INK, 0.0), Color(INK, 0.95))
		p.say("Timber wall with a window", Vector2(40, 404), 26, UiStyle.TITLE, true)
		_cost(p, Vector2(24, 434), "wall_timber_window", 60)
		p.line(Vector2(24, 516), r.size.x - 48)
		cap(p, "Built of", Vector2(24, 544))
		i = 0
		var mw: float = (r.size.x - 48 - 5 * 8) / 6
		for m: String in MATS:
			var c: Rect2 = Rect2(24 + i * (mw + 8), 556, mw, 92)
			var on: bool = m == "block_timber"
			p.plate(c, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.1, 0.08, 0.06, 0.9), Color(GOLD, 0.8 if on else 0.14))
			p.thing(BookPage.icon(m), c.position + Vector2(mw * 0.5, 38), 58)
			p.say_in(MATS[m][0], c.position + Vector2(mw * 0.5, 82), 14, mw - 6, UiStyle.TITLE if on else DIM, true, 1)
			i += 1
		cap(p, "Shapes", Vector2(24, 682))
		var all: Array[BuildPieceDefinition] = _shapes("wall_timber")
		var n: int = 4
		var s4: float = (r.size.x - 48 - (n - 1) * 10) / n
		for k: int in all.size():
			var c: Rect2 = Rect2(24 + k % n * (s4 + 10), 694 + k / n * (s4 + 10), s4, s4)
			var on: bool = all[k].id == "wall_timber_window"
			p.plate(c, Color(0.24, 0.185, 0.11, 0.98) if on else UiStyle.SLOT_FULL_BG, GOLD if on else UiStyle.SLOT_FULL_BORDER)
			p.thing(BookPage.icon(all[k].item.id), c.get_center(), s4 - 12))
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		_keys(p, Vector2(W - 40, H - 40)))


# ---------------------------------------------------------------- B: a shelf along the bottom

func _shelf() -> void:
	hud(false)
	open_whole()
	var top: float = H - 330
	book._brush = func(p: BookPage) -> void:
		p.shade(Rect2(0, top - 130, W, 130), Color(INK, 0.0), Color(INK, 0.9))
		p.draw_rect(Rect2(0, top, W, 330), Color(INK, 0.95))
		p.glow(Vector2(260, top + 60), 260, Color(1.0, 0.8, 0.5, 0.3))
	_piece(Rect2(60, top - 120, 400, 290), "wall_timber_window")
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.say("Timber wall", Vector2(260, top + 206), 28, UiStyle.TITLE, true, 1)
		p.say("with a window", Vector2(260, top + 230), 16, DIM, false, 1)
		_cost(p, Vector2(110, top + 248), "wall_timber_window", 54)
		var x: float = 540.0
		var i: int = 0
		var tw: float = (W - x - 60) / 8
		for t: String in TABS:
			var c: Vector2 = Vector2(x + (i + 0.5) * tw, top - 24)
			var on: bool = t == "Walls"
			p.say(t, c, 21, UiStyle.TITLE if on else DIM, true, 1)
			p.draw_line(Vector2(c.x - tw * 0.5 + 4, top - 6), Vector2(c.x + tw * 0.5 - 4, top - 6), GOLD if on else UiStyle.RULE, 2.0 if on else 1.0)
			i += 1
		i = 0
		for m: String in MATS:
			var r: Rect2 = Rect2(x + i * 222, top + 16, 212, 58)
			var on: bool = m == "block_timber"
			p.plate(r, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.1, 0.08, 0.06, 0.9), Color(GOLD, 0.8 if on else 0.14))
			p.thing(BookPage.icon(m), r.position + Vector2(34, 29), 50)
			p.say(MATS[m][0], r.position + Vector2(66, 27), 18, UiStyle.TITLE if on else UiStyle.TEXT, true)
			p.say(["32 left", "18 left", "40 left", "None", "6 left", "None"][i], r.position + Vector2(66, 47), 14, DIM)
			i += 1
		var all: Array[BuildPieceDefinition] = _shapes("wall_timber")
		all.append_array(_shapes("gable_timber"))
		var side: float = 150.0
		for k: int in mini(all.size(), 8):
			var r: Rect2 = Rect2(x + k * (side + 15), top + 92, side, 174)
			var on: bool = all[k].id == "wall_timber_window"
			if on:
				p.glow(r.get_center(), 150, Color(GOLD, 0.35))
			p.plate(r, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.11, 0.09, 0.07, 0.95), GOLD if on else Color(0.95, 0.84, 0.6, 0.18))
			p.thing(BookPage.icon(all[k].item.id), r.position + Vector2(side * 0.5, 72), 124)
			p.say("%d blocks" % all[k].cost, r.position + Vector2(side * 0.5, 160), 15, UiStyle.TEXT, false, 1)
		_keys(p, Vector2(W - 60, H - 22)))


# ---------------------------------------------------------------- C: a wheel round the hand

func _wheel() -> void:
	hud(false)
	open_whole()
	var c: Vector2 = Vector2(960, 540)
	book._brush = func(p: BookPage) -> void:
		p.draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 0.4))
		p.glow(c, 640, Color(0, 0, 0, 0.75))
		var n: int = TABS.size()
		var i: int = 0
		for t: String in TABS:
			_sector(p, c, 318, 440, i, n, t == "Walls")
			i += 1
		var all: Array[BuildPieceDefinition] = _shapes("wall_timber")
		for k: int in all.size():
			_sector(p, c, 178, 308, k, all.size(), all[k].id == "wall_timber_window")
		p.draw_circle(c, 166, Color(0.07, 0.056, 0.042, 0.98), true, -1.0, true)
		p.draw_arc(c, 166, 0, TAU, 96, Color(GOLD, 0.7), 1.6, true)
		p.glow(c, 170, Color(1.0, 0.8, 0.5, 0.35))
		i = 0
		for t: String in TABS:
			var d: Vector2 = Vector2.from_angle(-PI * 0.5 + TAU * i / n)
			p.thing(_icon(TABS[t]), c + d * 372, 74)
			p.say(t, c + d * 484 + Vector2(0, 8), 21, UiStyle.TITLE if t == "Walls" else UiStyle.TEXT, true, 1)
			i += 1
		for k: int in all.size():
			p.thing(BookPage.icon(all[k].item.id), c + Vector2.from_angle(-PI * 0.5 + TAU * k / all.size()) * 243, 100)
	_piece(Rect2(c - Vector2(120, 134), Vector2(240, 200)), "wall_timber_window")
	over(Rect2(0, 0, W, H), func(p: BookPage) -> void:
		p.say("Timber wall", c + Vector2(0, 92), 22, UiStyle.TITLE, true, 1)
		p.say("4 of 40 blocks" if BuildPieceDefinition.by_id("wall_timber_window").cost == 4 else "%d of 40 blocks" % BuildPieceDefinition.by_id("wall_timber_window").cost, c + Vector2(0, 116), 15, UiStyle.GOOD, false, 1)
		var i: int = 0
		for m: String in MATS:
			var r: Rect2 = Rect2(1560, 262 + i * 94, 280, 84)
			var on: bool = m == "block_timber"
			p.plate(r, Color(0.24, 0.185, 0.11, 0.97) if on else Color(0.075, 0.06, 0.045, 0.92), Color(GOLD, 0.8 if on else 0.16))
			p.thing(BookPage.icon(m), r.position + Vector2(46, 42), 68)
			p.say(MATS[m][0], r.position + Vector2(92, 38), 21, UiStyle.TITLE if on else UiStyle.TEXT, true)
			p.say(["32 left", "18 left", "40 left", "None", "6 left", "None"][i], r.position + Vector2(92, 62), 15, DIM)
			i += 1
		cap(p, "Built of", Vector2(1560, 246), GOLD)
		p.say("Hold the key and point  ·  let go to build", Vector2(80, H - 60), 16, UiStyle.TEXT)
		p.say("Building", Vector2(80, 100), 46, UiStyle.TITLE, true))


func _sector(p: BookPage, c: Vector2, a: float, b: float, i: int, n: int, on: bool) -> void:
	var half: float = PI / n - 0.012
	var mid: float = -PI * 0.5 + TAU * i / n
	var pts: PackedVector2Array = []
	for k: int in 17:
		pts.append(c + Vector2.from_angle(mid - half + half * 2.0 * k / 16.0) * b)
	for k: int in 17:
		pts.append(c + Vector2.from_angle(mid + half - half * 2.0 * k / 16.0) * a)
	p.draw_colored_polygon(pts, Color(0.33, 0.255, 0.145, 0.97) if on else Color(0.085, 0.068, 0.05, 0.93))
	pts.append(pts[0])
	p.draw_polyline(pts, Color(GOLD, 0.9) if on else Color(0.95, 0.84, 0.6, 0.18), 1.4, true)
