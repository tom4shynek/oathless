class_name BuildMenu
extends Control
## The build menu while the Building Hammer is in hand: a shelf along the bottom of the screen (it stands where the action bar
## does, main_3d hides that). Left the piece in 3D (the one under the mouse, or the chosen one) with what it is built of; beside it
## the tabs (Foundations, Walls, Roofs ...), the materials of the tab with how many blocks of each are in the backpack, and the
## shapes with what each costs, dim when there is not enough. Pointing at a shape shows its card. At the foot Take down and the keys
## (only they show while one thing is put up without the hammer); by the cursor a word: the piece, or why it can't stand there.

const TALL: float = 372.0
const LEFT: float = 540.0
const RIGHT: float = 60.0
## From the top of the shelf: the line under the tabs, the materials, the foot.
const TAB_LINE: float = 40.0
const MATS_Y: float = 56.0
const MAT_H: float = 58.0
const FOOT_Y: float = 322.0
const STAGE: Rect2 = Rect2(60, -90, 400, 300)

var mode: BuildMode
var player: Player3D
var tab: String = BuildPieceDefinition.TABS[0]
## The material shown in each tab.
var material_of: Dictionary[String, ItemDefinition] = {}

var _dusk: BookPage
var _stage: LiveStage
var _page: BookPage
var _lone: WoodPanel  # the keys alone, for one thing put up without the hammer
var _lone_keys: Control
var _card: TooltipCard
var _cursor: Label
var _shown: Array[BuildPieceDefinition] = []
var _mats: Array[ItemDefinition] = []
var _hover: BuildPieceDefinition
var _on_stage: BuildPieceDefinition


func setup(build: BuildMode, who: Player3D) -> void:
	mode = build
	player = who
	mode.toggled.connect(_on_toggled)
	mode.chosen_changed.connect(func(d: BuildPieceDefinition) -> void:
		if d != null and (d.tab != tab or (d.material != null and d.material != material_of.get(tab))):
			if d.material != null:
				material_of[d.tab] = d.material
			show_tab(d.tab)
		_refresh())
	mode.hint_changed.connect(_on_hint)
	mode.tab_step.connect(step_tab)
	player.inventory.changed.connect(func(_id: String, _t: int) -> void: _page.queue_redraw())
	visible = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dusk = BookPage.new()
	_dusk._brush = _paint_dusk
	_dusk.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_dusk)
	_stage = LiveStage.new()
	_stage.still = true
	_stage.size = STAGE.size
	add_child(_stage)
	_page = BookPage.new()
	_page._brush = _paint_shelf
	add_child(_page)
	_lone = WoodPanel.make(16, Color(0.08, 0.065, 0.05, 0.94))
	add_child(_lone)
	_lone_keys = Control.new()
	_lone_keys.custom_minimum_size = Vector2(640, 30)
	_lone_keys.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_lone_keys.draw.connect(func() -> void: _draw_keys(_lone_keys, Vector2(6, 15)))
	_lone.add_child(_lone_keys)
	_card = TooltipCard.new()
	add_child(_card)
	_page.tip = _card
	_cursor = UiStyle.text("", 19, UiStyle.TEXT)
	_cursor.add_theme_constant_override("outline_size", 6)
	_cursor.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	_cursor.z_index = 40
	add_child(_cursor)


func _process(_delta: float) -> void:
	if not visible:
		return
	_lay()
	var mouse: Vector2 = get_viewport().get_mouse_position()
	_cursor.position = mouse + Vector2(22, 18)
	_cursor.visible = _cursor.text != "" and not (_page.visible and _page.get_global_rect().has_point(mouse))


func _lay() -> void:
	var vp: Vector2 = get_viewport_rect().size
	var top: float = vp.y - TALL
	_page.position = Vector2(0, top)
	_page.size = Vector2(vp.x, TALL)
	_dusk.position = Vector2(0, top - 130)
	_dusk.size = Vector2(vp.x, TALL + 130)
	_stage.position = Vector2(STAGE.position.x, top + STAGE.position.y)
	_lone.position = Vector2((vp.x - _lone.size.x) * 0.5, vp.y - _lone.size.y - 128.0)


## Tab and Shift+Tab (BuildMode takes them before the backpack does).
func step_tab(by: int) -> void:
	var tabs: PackedStringArray = BuildPieceDefinition.TABS
	show_tab(tabs[(tabs.find(tab) + by + tabs.size()) % tabs.size()])


func show_tab(t: String) -> void:
	tab = t
	_hover = null
	_card.hide_card()
	_mats = BuildPieceDefinition.materials_of(t)
	if _mats.is_empty():
		material_of.erase(t)
	elif material_of.get(t) == null or not _mats.has(material_of[t]):
		material_of[t] = _mats[0]
	_shown = BuildPieceDefinition.of_tab(t)
	if material_of.get(t) != null:  # the shapes of the chosen material, then what is made piece by piece (doors, gates)
		_shown = BuildPieceDefinition.of_material(t, material_of[t]) + BuildPieceDefinition.of_material(t, null)
	if mode != null:
		_shown = _shown.filter(mode.shows)
	_refresh()


func show_material(m: ItemDefinition) -> void:
	material_of[tab] = m
	if mode != null and mode.chosen != null and mode.chosen.material != null and mode.chosen.material != m:
		mode.choose(null)
	show_tab(tab)


## The pieces on the shelf now.
func shown() -> Array[BuildPieceDefinition]:
	return _shown


## The piece looked at: under the mouse, else the chosen one, else the first.
func _looked_at() -> BuildPieceDefinition:
	if _hover != null:
		return _hover
	if mode != null and mode.chosen != null and _shown.has(mode.chosen):
		return mode.chosen
	return _shown[0] if not _shown.is_empty() else null


func _refresh() -> void:
	_page.queue_redraw()
	_lone_keys.queue_redraw()
	if not visible or not _page.visible:
		return
	var def: BuildPieceDefinition = _looked_at()
	if def == _on_stage:
		return
	_on_stage = def
	if def == null:
		_stage.clear()
		return
	var it: MeshInstance3D = MeshInstance3D.new()
	it.mesh = mode.base.mesh_of(def)
	_stage.show_thing(it)


func _on_toggled(on: bool) -> void:
	visible = on
	_lay()
	_card.hide_card()
	_page.visible = on and not mode.single
	_dusk.visible = _page.visible
	_stage.visible = _page.visible
	_lone.visible = on and mode.single
	_hover = null
	if _page.visible:
		show_tab(tab)
	else:
		_stage.clear()
		_on_stage = null
	_lone_keys.queue_redraw()


func _on_hint(text: String, good: bool) -> void:
	_cursor.text = text
	_cursor.add_theme_color_override("font_color", UiStyle.TEXT if good else UiStyle.BAD)


func _show_card(beside: Rect2, def: BuildPieceDefinition) -> void:
	_card.begin(def.item.display_name, UiStyle.TITLE, def.tab, beside)
	_card.add_line(def.item.description, UiStyle.TEXT, 16)
	_card.add_rule()
	var n: int = mode.owned(def)
	if def.material != null:
		var have: int = player.inventory.get_amount(def.material.id)
		_card.add_line("Built of %d %s (you have %d)" % [def.cost, def.material.display_name, have], UiStyle.GOOD if n > 0 else UiStyle.TEXT_DIM, 16)
		_card.add_line("Enough for %d" % n, UiStyle.TEXT_DIM, 15)
	else:
		_card.add_line("In the backpack: %d" % n, UiStyle.GOOD if n > 0 else UiStyle.TEXT_DIM, 16)
	if def.collection != "":
		_card.add_line("Given " + def.from_where(), UiStyle.TEXT_DIM, 15)
	var path: String = "res://data/recipes/%s.tres" % (def.material.id if def.material != null else def.id)
	if ResourceLoader.exists(path):
		var r: RecipeDefinition = load(path)
		var parts: PackedStringArray = []
		for item: ItemDefinition in r.ingredients:
			parts.append("%d %s" % [r.ingredients[item], item.display_name])
		var at: String = def.maker().trim_prefix("the ")
		_card.add_line("%s: %s → %d %s" % [at, ", ".join(parts), r.amount, r.result.display_name] if def.material != null else "%s: %s" % [at, ", ".join(parts)], UiStyle.TEXT_DIM, 15)
	_card.add_line({"floor": "Fills a cell of the grid", "wall": "Stands on an edge of the grid", "gable": "Stands on a wall, under a roof", "pillar": "Stands on a corner of the grid",
		"roof": "Covers a cell, on the walls round it (R turns it)", "ridge": "Covers a cell, on the walls round it", "small": "Hangs by a wall, under its top (R turns it)", "door": "Hangs in a doorway", "gate": "Hangs in a gateway",
		"fence": "Runs along an edge of the grid", "wall_mount": "Hangs on a wall", "free": "Stands anywhere"}.get(def.snap, ""), UiStyle.TEXT_DIM, 15)
	_card.finish()


# ---------------------------------------------------------------- painting

func _paint_dusk(p: BookPage) -> void:
	p.shade(Rect2(0, 0, p.size.x, 172), Color(BookPage.INK_DARK, 0.0), Color(BookPage.INK_DARK, 0.92))
	p.draw_rect(Rect2(0, 172, p.size.x, p.size.y - 172), Color(BookPage.INK_DARK, 0.95))
	p.glow(Vector2(STAGE.get_center().x, 220), 260, Color(1.0, 0.8, 0.5, 0.3))


func _paint_shelf(p: BookPage) -> void:
	if mode == null or p.size.x < LEFT * 2.0:  # not laid out yet
		return
	_hover = null
	var wide: float = p.size.x - LEFT - RIGHT
	var tw: float = wide / BuildPieceDefinition.TABS.size()
	for i: int in BuildPieceDefinition.TABS.size():
		var t: String = BuildPieceDefinition.TABS[i]
		var r: Rect2 = Rect2(LEFT + i * tw, 0, tw, TAB_LINE + 4)
		var on: bool = t == tab
		p.say(t, Vector2(r.get_center().x, 24), 21, UiStyle.TITLE if on or p.over(r) else UiStyle.TEXT_DIM, true, 1)
		p.draw_line(Vector2(r.position.x + 4, TAB_LINE), Vector2(r.end.x - 4, TAB_LINE), UiStyle.SELECTED_BORDER if on else UiStyle.RULE, 2.0 if on else 1.0)
		p.spot(r, show_tab.bind(t))
	if not _mats.is_empty():
		var mw: float = minf(212.0, (wide + 10.0) / _mats.size() - 10.0)
		for i: int in _mats.size():
			_material(p, _mats[i], Rect2(LEFT + i * (mw + 10.0), MATS_Y, mw, MAT_H))
	var y: float = MATS_Y + (MAT_H + 14.0 if not _mats.is_empty() else 0.0)
	var tall: float = FOOT_Y - 12.0 - y
	var rows: int = 2 if _mats.is_empty() and _shown.size() > 9 else 1
	var columns: int = ceili(_shown.size() / float(rows))
	var gap: float = 10.0
	var side: float = minf(150.0, (wide + gap) / maxf(columns, 1.0) - gap)
	var h: float = minf((tall - (rows - 1) * gap) / rows, 182.0)
	for i: int in _shown.size():
		_tile(p, _shown[i], Rect2(LEFT + i % columns * (side + gap), y + i / columns * (h + gap), side, h))
	var def: BuildPieceDefinition = _looked_at()
	if def != null:
		_named(p, def)
	_take_button(p, Rect2(LEFT, FOOT_Y, 124, 34))
	_draw_keys(p, Vector2(LEFT + 150, FOOT_Y + 17))
	if def != _on_stage:
		_refresh.call_deferred()


func _material(p: BookPage, m: ItemDefinition, r: Rect2) -> void:
	var on: bool = m == material_of.get(tab)
	var n: int = player.inventory.get_amount(m.id)
	p.plate(r, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.1, 0.08, 0.06, 0.9), Color(UiStyle.SELECTED_BORDER, 0.8 if on else 0.45 if p.over(r) else 0.14))
	p.thing(BookPage.icon(m.id), r.position + Vector2(30, MAT_H * 0.5), 46)
	var room: float = r.size.x - 64.0
	var one: bool = MapView.map_font().get_string_size(m.display_name, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x <= room
	if one:
		p.say_in(m.display_name, r.position + Vector2(58, 27), 18, room, UiStyle.TITLE if on else UiStyle.TEXT, true)
	else:
		p.para(m.display_name, r.position + Vector2(58, 18), room, 15, UiStyle.TITLE if on else UiStyle.TEXT, 2)
	p.say("%d left" % n if n > 0 else "None", r.position + Vector2(58, 47 if one else 52), 14 if one else 12, UiStyle.TEXT_DIM if n > 0 else Color(UiStyle.BAD, 0.8))
	p.spot(r, show_material.bind(m))


func _tile(p: BookPage, def: BuildPieceDefinition, r: Rect2) -> void:
	var on: bool = mode.chosen == def
	var lit: bool = p.over(r)
	var n: int = mode.owned(def)
	if lit:
		_hover = def
	if on:
		p.glow(r.get_center(), r.size.x, Color(UiStyle.SELECTED_BORDER, 0.35))
	p.plate(r, Color(0.24, 0.185, 0.11, 0.98) if on else Color(0.11, 0.09, 0.07, 0.95), Color(UiStyle.SELECTED_BORDER, 1.0 if on else 0.55 if lit else 0.2))
	var icon: Texture2D = BookPage.icon(def.item.id)
	var pic: float = minf(r.size.x - 14.0, r.size.y - 40.0)
	if icon != null:
		p.thing(icon, r.position + Vector2(r.size.x * 0.5, (r.size.y - 26.0) * 0.5 + 2.0), pic)
		if n <= 0:  # not enough for it
			p.draw_style_box(UiStyle.box(Color(0.06, 0.048, 0.036, 0.62), Color.TRANSPARENT, 0, 7), r.grow(-1))
	var words: String = "%d blocks" % def.cost if def.material != null else str(n)
	p.say(words, Vector2(r.get_center().x, r.end.y - 11), 15, UiStyle.BAD if n <= 0 else UiStyle.TEXT, false, 1)
	p.spot(r, func() -> void: mode.choose(null if mode.chosen == def else def), _show_card.bind(def))


## Under the 3D picture: the piece's name and what it takes.
func _named(p: BookPage, def: BuildPieceDefinition) -> void:
	var x: float = STAGE.get_center().x
	p.say_in(def.item.display_name, Vector2(x, 248), 28, 430, UiStyle.TITLE, true, 1)
	var of: ItemDefinition = def.material if def.material != null else def.item
	var have: int = player.inventory.get_amount(of.id)
	var enough: bool = mode.owned(def) > 0
	var r: Rect2 = Rect2(110, 272, 54, 54)
	p.slot(r, BookPage.icon(of.id))
	p.say_in(of.display_name if def.material != null else "In the backpack", r.position + Vector2(68, 23), 19, 280, UiStyle.TITLE, true)
	p.say("%d of %d in the backpack" % [def.cost, have] if def.material != null and have >= def.cost else "%d needed, you have %d" % [def.cost, have] if def.material != null else str(have) if have > 0 else "None  ·  " + def.from_where(),
		r.position + Vector2(68, 45), 15, UiStyle.GOOD if enough else UiStyle.BAD)


func _take_button(p: BookPage, r: Rect2) -> void:
	var on: bool = mode.dismantling
	p.plate(r, Color(0.36, 0.28, 0.16, 0.98) if on else Color(0.14, 0.115, 0.09, 0.88), Color(UiStyle.SELECTED_BORDER, 0.8 if on else 0.5 if p.over(r) else 0.18))
	p.say("Take down", r.get_center() + Vector2(0, 6), 17, UiStyle.TITLE if on else UiStyle.TEXT, true, 1)
	p.spot(r, func() -> void: mode.set_dismantling(not mode.dismantling))


## What the keys do now, in a row from `at`.
func _draw_keys(on: Control, at: Vector2) -> void:
	var x: float = at.x
	var y: float = at.y
	var font: Font = ThemeDB.fallback_font
	var items: Array[Array] = []
	if mode != null and mode.single:
		items = [["lmb", "Place"], ["R", "Turn"], ["Q", "Turn back"], ["Shift + wheel", "Turn finely"], ["rmb", "Put away"]]
	elif mode != null and mode.chosen != null and mode.chosen.snap == "free":
		items = [["lmb", "Place"], ["R", "Turn"], ["Q", "Turn back"], ["Shift + wheel", "Turn finely"], ["rmb", "Put away"], ["X", "Take down"], ["Esc", "Leave"]]
	elif mode != null and mode.chosen != null:
		items = [["lmb", "Place"], ["R", "Turn"], ["Q", "Turn back"], ["rmb", "Put away"], ["X", "Take down"], ["Tab", "Next tab"], ["Esc", "Leave"]]
	elif mode != null and mode.dismantling:
		items = [["lmb", "Take down (it goes back to the backpack)"], ["rmb", "Stop"], ["Esc", "Leave"]]
	else:
		items = [["lmb", "Choose a piece"], ["X", "Take down"], ["Tab", "Next tab"], ["Esc", "Leave"]]
	for it: Array in items:
		var k: String = it[0]
		if k == "lmb" or k == "rmb":
			UiStyle.draw_mouse(on, Vector2(x + 12, y), k == "rmb", 12.0)
			x += 30.0
		else:
			var w: float = maxf(24.0, font.get_string_size(k, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x + 12.0)
			UiStyle.draw_key(on, Vector2(x + w * 0.5, y), k, 12.0)
			x += w + 6.0
		on.draw_string(font, Vector2(x, y + 6), it[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UiStyle.TEXT_DIM)
		x += font.get_string_size(it[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 22.0
