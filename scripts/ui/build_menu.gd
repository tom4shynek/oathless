class_name BuildMenu
extends Control
## The build menu over the action bar while the Building Hammer is in hand: tabs (Foundations, Walls,
## Roofs, Fences, Furniture, Lights, Decor), a tile for every piece with how many are in the backpack
## (dim at none), the card of the piece under the mouse with what it costs at the Builder's Bench, the
## keys along the bottom (only they show while one thing is put up without the hammer); by the cursor a word: the piece, or why it can't stand there.
## Where a tab's shapes are built of materials (walls of logs, of stone, of willow ...), a row of the materials
## with how many blocks of each are in the backpack: pick one, its shapes show.

const TILE: Vector2 = Vector2(84, 84)
const WIDTH: float = 1010.0

var mode: BuildMode
var player: Player3D
var tab: String = BuildPieceDefinition.TABS[0]
## The material shown in each tab.
var material_of: Dictionary[String, ItemDefinition] = {}

var _panel: WoodPanel
var _parts: Array[Control] = []  # all but the keys: put away while one thing is put up without the hammer
var _tabs: HBoxContainer
var _tiles: HFlowContainer
var _title: Label
var _take: Button
var _card: TooltipCard
var _cursor: Label
var _keys: Control
var _tile_of: Dictionary[String, BuildTile] = {}
var _mats: HFlowContainer
var _mat_buttons: Dictionary[ItemDefinition, Button] = {}


func setup(build: BuildMode, who: Player3D) -> void:
	mode = build
	player = who
	mode.toggled.connect(_on_toggled)
	mode.chosen_changed.connect(func(d: BuildPieceDefinition) -> void:
		if d != null and (d.tab != tab or (d.material != null and d.material != material_of.get(tab))):
			if d.material != null:
				material_of[d.tab] = d.material
			show_tab(d.tab)
		_mark())
	mode.hint_changed.connect(_on_hint)
	mode.tab_step.connect(step_tab)
	player.inventory.changed.connect(func(_id: String, _t: int) -> void: _counts())
	visible = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel = WoodPanel.make(16, Color(0.08, 0.065, 0.05, 0.94))
	_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_panel)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	col.custom_minimum_size.x = WIDTH
	_panel.add_child(col)
	var top: HBoxContainer = HBoxContainer.new()
	top.add_theme_constant_override("separation", 8)
	col.add_child(top)
	_title = UiStyle.text("Building", 26, UiStyle.TITLE, true)
	_title.custom_minimum_size.x = 132
	top.add_child(_title)
	_tabs = HBoxContainer.new()
	_tabs.add_theme_constant_override("separation", 4)
	_tabs.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(_tabs)
	var group: ButtonGroup = ButtonGroup.new()
	for t: String in BuildPieceDefinition.TABS:
		var b: Button = Button.new()
		b.text = t
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = t == tab
		b.focus_mode = Control.FOCUS_NONE
		UiStyle.button(b, 17)
		b.custom_minimum_size = Vector2(0, 34)
		b.pressed.connect(func() -> void: show_tab(t))
		_tabs.add_child(b)
	_take = Button.new()
	_take.text = "Take down"
	_take.toggle_mode = true
	_take.focus_mode = Control.FOCUS_NONE
	_take.tooltip_text = "X"
	UiStyle.button(_take, 17)
	_take.custom_minimum_size = Vector2(0, 34)
	_take.toggled.connect(func(on: bool) -> void:
		if mode != null and mode.dismantling != on:
			mode.set_dismantling(on))
	top.add_child(_take)
	col.add_child(UiStyle.rule())
	_mats = HFlowContainer.new()
	_mats.add_theme_constant_override("h_separation", 6)
	_mats.add_theme_constant_override("v_separation", 6)
	_mats.custom_minimum_size.x = WIDTH
	col.add_child(_mats)
	_tiles = HFlowContainer.new()
	_tiles.add_theme_constant_override("h_separation", 8)
	_tiles.add_theme_constant_override("v_separation", 8)
	_tiles.custom_minimum_size = Vector2(WIDTH, TILE.y)
	col.add_child(_tiles)
	_parts.assign(col.get_children())
	_keys = Control.new()
	_keys.custom_minimum_size = Vector2(WIDTH, 30)
	_keys.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_keys.draw.connect(_draw_keys)
	col.add_child(_keys)
	_card = TooltipCard.new()
	add_child(_card)
	_cursor = UiStyle.text("", 19, UiStyle.TEXT)
	_cursor.add_theme_constant_override("outline_size", 6)
	_cursor.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	_cursor.z_index = 40
	add_child(_cursor)
	show_tab(tab)


func _process(_delta: float) -> void:
	if not visible:
		return
	_cursor.position = get_viewport().get_mouse_position() + Vector2(22, 18)
	_cursor.visible = _cursor.text != "" and not _panel.get_global_rect().has_point(get_viewport().get_mouse_position())
	var size_now: Vector2 = get_viewport_rect().size
	_panel.reset_size()
	_panel.position = Vector2((size_now.x - _panel.size.x) * 0.5, size_now.y - _panel.size.y - 128.0)


## Tab and Shift+Tab (BuildMode takes them before the backpack does).
func step_tab(by: int) -> void:
	var tabs: PackedStringArray = BuildPieceDefinition.TABS
	show_tab(tabs[(tabs.find(tab) + by + tabs.size()) % tabs.size()])


func show_tab(t: String) -> void:
	tab = t
	for b: Node in _tabs.get_children():
		(b as Button).set_pressed_no_signal((b as Button).text == t)
	for n: Node in _tiles.get_children():
		_tiles.remove_child(n)
		n.queue_free()
	_tile_of.clear()
	_fill_materials(t)
	var shown: Array[BuildPieceDefinition] = BuildPieceDefinition.of_tab(t)
	if material_of.get(t) != null:  # the shapes of the chosen material, then what is made piece by piece (doors, gates)
		shown = BuildPieceDefinition.of_material(t, material_of[t]) + BuildPieceDefinition.of_material(t, null)
	if mode != null:
		shown = shown.filter(mode.shows)
	for def: BuildPieceDefinition in shown:
		var tile: BuildTile = BuildTile.new()
		tile.def = def
		tile.custom_minimum_size = TILE
		tile.mouse_entered.connect(func() -> void: _show_card(tile))
		tile.mouse_exited.connect(_card.hide_card)
		tile.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseButton and (e as InputEventMouseButton).pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				mode.choose(null if mode.chosen == def else def))
		_tiles.add_child(tile)
		_tile_of[def.id] = tile
	_counts()
	_mark()


## The row of materials of a tab (hidden where there are none).
func _fill_materials(t: String) -> void:
	for n: Node in _mats.get_children():
		_mats.remove_child(n)
		n.queue_free()
	_mat_buttons.clear()
	var mats: Array[ItemDefinition] = BuildPieceDefinition.materials_of(t)
	_mats.visible = not mats.is_empty() and not (mode != null and mode.single)
	if mats.is_empty():
		material_of.erase(t)
		return
	if material_of.get(t) == null or not mats.has(material_of[t]):
		material_of[t] = mats[0]
	var group: ButtonGroup = ButtonGroup.new()
	for m: ItemDefinition in mats:
		var b: Button = Button.new()
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = m == material_of[t]
		b.focus_mode = Control.FOCUS_NONE
		b.icon = m.icon
		b.expand_icon = false
		b.add_theme_constant_override("icon_max_width", 26)
		UiStyle.button(b, 15)
		b.custom_minimum_size = Vector2(0, 34)
		b.tooltip_text = m.description
		b.pressed.connect(func() -> void:
			material_of[t] = m
			if mode != null and mode.chosen != null and mode.chosen.material != null and mode.chosen.material != m:
				mode.choose(null)
			show_tab(t))
		_mats.add_child(b)
		_mat_buttons[m] = b


func _counts() -> void:
	if mode == null:
		return
	for m: ItemDefinition in _mat_buttons:
		_mat_buttons[m].text = "%s  %d" % [m.display_name, player.inventory.get_amount(m.id)]
	for id: String in _tile_of:
		var tile: BuildTile = _tile_of[id]
		tile.count = mode.owned(tile.def)
		tile.queue_redraw()


func _mark() -> void:
	if mode == null:
		return
	for id: String in _tile_of:
		_tile_of[id].chosen = mode.chosen != null and mode.chosen.id == id
		_tile_of[id].queue_redraw()
	_take.set_pressed_no_signal(mode.dismantling)
	_keys.queue_redraw()


func _on_toggled(on: bool) -> void:
	visible = on
	_card.hide_card()
	var one: bool = on and mode.single
	for part: Control in _parts:
		part.visible = not one
	_keys.custom_minimum_size.x = 640.0 if one else WIDTH
	(_keys.get_parent() as Control).custom_minimum_size.x = _keys.custom_minimum_size.x
	if one:
		_keys.queue_redraw()
	elif on:
		show_tab(tab)
		_counts()
		_mark()


func _on_hint(text: String, good: bool) -> void:
	_cursor.text = text
	_cursor.add_theme_color_override("font_color", UiStyle.TEXT if good else UiStyle.BAD)


func _show_card(tile: BuildTile) -> void:
	var def: BuildPieceDefinition = tile.def
	_card.begin(def.item.display_name, UiStyle.TITLE, def.tab, tile.get_global_rect())
	_card.add_line(def.item.description, UiStyle.TEXT, 16)
	_card.add_rule()
	var n: int = mode.owned(def)
	if def.material != null:
		var have: int = player.inventory.get_amount(def.material.id)
		_card.add_line("Built of %d %s (you have %d)" % [def.cost, def.material.display_name, have], UiStyle.GOOD if n > 0 else UiStyle.TEXT_DIM, 16)
		_card.add_line("Enough for %d" % n, UiStyle.TEXT_DIM, 15)
	else:
		_card.add_line("In the backpack: %d" % n, UiStyle.GOOD if n > 0 else UiStyle.TEXT_DIM, 16)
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


## Along the bottom of the menu: what the keys do now.
func _draw_keys() -> void:
	var x: float = 6.0
	var y: float = 15.0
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
			UiStyle.draw_mouse(_keys, Vector2(x + 12, y), k == "rmb", 12.0)
			x += 30.0
		else:
			var w: float = maxf(24.0, font.get_string_size(k, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x + 12.0)
			UiStyle.draw_key(_keys, Vector2(x + w * 0.5, y), k, 12.0)
			x += w + 6.0
		_keys.draw_string(font, Vector2(x, y + 6), it[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UiStyle.TEXT_DIM)
		x += font.get_string_size(it[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 22.0


## One piece in the build menu: its picture, how many there are, a gold edge when it is the chosen one.
class BuildTile:
	extends Control

	var def: BuildPieceDefinition
	var count: int = 0
	var chosen: bool = false

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		mouse_entered.connect(queue_redraw)
		mouse_exited.connect(queue_redraw)

	func _draw() -> void:
		var r: Rect2 = Rect2(Vector2.ZERO, size)
		var over: bool = get_global_rect().has_point(get_viewport().get_mouse_position())
		var bg: Color = UiStyle.SLOT_FULL_BG if count > 0 else UiStyle.SLOT_EMPTY_BG
		var edge: Color = UiStyle.SELECTED_BORDER if chosen else (UiStyle.SLOT_FULL_BORDER if over else UiStyle.SLOT_EMPTY_BORDER)
		draw_style_box(UiStyle.box(bg, edge, 3 if chosen else 2, 8), r)
		var icon: Texture2D = def.item.icon if def.item != null else null
		if icon != null:
			var pad: float = 8.0
			draw_texture_rect(icon, Rect2(r.position + Vector2.ONE * pad, r.size - Vector2.ONE * pad * 2.0), false, Color(1, 1, 1, 1.0 if count > 0 else 0.42))
		var font: Font = ThemeDB.fallback_font
		var txt: String = str(count)
		var w: float = font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x
		draw_string_outline(font, Vector2(size.x - w - 7, size.y - 7), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, 5, Color(0, 0, 0, 0.9))
		draw_string(font, Vector2(size.x - w - 7, size.y - 7), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, UiStyle.TEXT if count > 0 else UiStyle.BAD)
