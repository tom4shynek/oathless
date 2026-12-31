class_name WorldMap
extends CanvasLayer
## The full map (M): the whole painted world on a framed sheet over the dimmed,
## paused game, with a legend and the place you stand in. Wheel zooms towards
## the cursor (also + / − and the buttons on the map), dragging pans, Space centres on you; M or Esc closes.
## Its look (colours, icons, how much it shows) comes from MapLook.
## Owns its key: registers the `toggle_map` action (M) if the project lacks it.

signal toggled(open: bool)
## The Waystone's sign was clicked: take the player home (WaystoneTravel).
signal travel_home

const ACTION: StringName = &"toggle_map"
const MIN_VIEW: float = 50.0
## The whole world on it: the forest and the Gloamfields side by side (m across; its height is the shorter side).
const WIDTH: float = ForestTerrain.EAST + ForestTerrain.WIDE
const MOST: float = ForestTerrain.DEEP
## A new journey opens it so near (m): the camp, the land round it and the first goals; then as he leaves it.
const FIRST: float = 180.0
## One step of the + / − keys and buttons.
const STEP: float = 0.72

var view: MapView
var is_open: bool = false
## How much of the world the player last chose to see (m; zoom_by): the map opens so again, round where he stands.
var kept_size: float = MOST
var _world: ForestWorld
var _player: Player3D
var _dim: ColorRect
var _sheet: WoodPanel
var _where: Label
var _drag: bool = false
var _pressed_at: Vector2 = Vector2.ZERO
var _legend_box: VBoxContainer
var _col: VBoxContainer
var _scale_bar: Control
var _zoom: VBoxContainer


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group(GameWindow.GROUP)
	ensure_action()
	_dim = ColorRect.new()
	_dim.color = Color(0.03, 0.03, 0.02, 0.62)
	_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_dim)
	_sheet = WoodPanel.make(26)
	_dim.add_child(_sheet)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	_sheet.add_child(row)
	var frame: PanelContainer = PanelContainer.new()  # thin mount round the map
	var mount: StyleBoxFlat = UiStyle.box(Color(0.15, 0.11, 0.07), UiStyle.EDGE, 1, 4)
	mount.set_content_margin_all(5)
	frame.add_theme_stylebox_override("panel", mount)
	row.add_child(frame)
	view = MapView.new()
	view.follow = false
	view.show_labels = true
	view.clip_contents = true
	view.gui_input.connect(_on_map_input)
	view.mouse_exited.connect(func() -> void: view.tip_at = Vector2(-1, -1))
	view.tips = true
	frame.add_child(view)
	view.mouse_filter = Control.MOUSE_FILTER_STOP  # after its _ready, which makes map views ignore the mouse
	_zoom = _zoom_buttons()
	view.add_child(_zoom)
	_scale_bar = Control.new()
	_scale_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scale_bar.draw.connect(_draw_scale)
	view.add_child(_scale_bar)
	row.add_child(_legend())
	_dim.visible = false


## Adds the M key as `toggle_map` unless the project's input map has it.
static func ensure_action() -> void:
	if InputMap.has_action(ACTION):
		return
	InputMap.add_action(ACTION)
	var key: InputEventKey = InputEventKey.new()
	key.physical_keycode = KEY_M
	InputMap.action_add_event(ACTION, key)


func setup(world: ForestWorld, player: Player3D, camps: EnemyCamps3D, explored: ExploredMap = null) -> void:
	_world = world
	_player = player
	view.setup(world, player, camps, explored)
	use_look(MapLook.current)


func _unhandled_input(event: InputEvent) -> void:
	if _world == null:
		return
	if event.is_action_pressed(ACTION, false):
		toggle()
		get_viewport().set_input_as_handled()
	elif is_open and event.is_action_pressed(&"ui_cancel"):
		toggle()
		get_viewport().set_input_as_handled()
	elif is_open and event is InputEventKey and (event as InputEventKey).pressed:
		var key: Key = (event as InputEventKey).physical_keycode
		if key == KEY_SPACE:
			_centre_on_player()
		elif key in [KEY_EQUAL, KEY_KP_ADD, KEY_PLUS]:
			zoom_by(STEP)
		elif key in [KEY_MINUS, KEY_KP_SUBTRACT]:
			zoom_by(1.0 / STEP)
		else:
			return
		get_viewport().set_input_as_handled()


func toggle() -> void:
	set_open(not is_open)


func set_open(open: bool) -> void:
	if open == is_open or _world == null:
		return
	is_open = open
	if open:
		GameWindow.close_others(get_tree(), self)
	GameWindow.settle_pause(get_tree())
	if open:
		_layout()
		view.view_size = kept_size
		if kept_size < MOST:
			_centre_on_player()
		else:
			view.view_center = _clamp_center(Vector2.ZERO)
		_where.text = "You are in: %s" % _world.place_name(_player.global_position.x, _player.global_position.z)
		_dim.visible = true
		_dim.modulate.a = 0.0
		_sheet.pivot_offset = _sheet.size * 0.5
		_sheet.scale = Vector2.ONE * 0.96
		var tw: Tween = create_tween().set_parallel()
		tw.tween_property(_dim, "modulate:a", 1.0, 0.18)
		tw.tween_property(_sheet, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		var tw: Tween = create_tween()
		tw.tween_property(_dim, "modulate:a", 0.0, 0.14)
		tw.tween_callback(func() -> void: _dim.visible = is_open)
	toggled.emit(open)


## Opens the map close round `at` (the journal's "Show on map").
func show_at(at: Vector2) -> void:
	set_open(true)
	view.view_size = MOST * 0.35
	view.view_center = _clamp_center(at)


## Zooms in (f < 1) or out round `at` (a point in the map, its middle if not given), kept inside the world.
func zoom_by(f: float, at: Vector2 = Vector2(-1, -1)) -> void:
	if at.x < 0.0:
		at = view.size * 0.5
	var before: Vector2 = view.local_to_world(at)
	view.view_size = clampf(view.view_size * f, MIN_VIEW, MOST)
	kept_size = view.view_size
	view.view_center += before - view.local_to_world(at)
	view.view_center = _clamp_center(view.view_center)


func save_state() -> Dictionary:
	return {"size": kept_size}


func load_state(state: Dictionary) -> void:
	kept_size = clampf(float(state.get("size", MOST)), MIN_VIEW, MOST)


## Puts a MapLook on this map and rebuilds the legend for it.
func use_look(id: String) -> void:
	MapLook.apply(view, id)
	_fill_legend()


func _process(_delta: float) -> void:
	if is_open and _scale_bar != null:
		_scale_bar.queue_redraw()


func _zoom_buttons() -> Control:
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 6)
	for spec: Array in [["+", STEP], ["−", 1.0 / STEP]]:
		var b: Button = Button.new()
		b.text = spec[0]
		b.custom_minimum_size = Vector2(44, 44)
		b.focus_mode = Control.FOCUS_NONE
		UiStyle.button(b, 26)
		var f: float = spec[1]
		b.pressed.connect(func() -> void: zoom_by(f))
		col.add_child(b)
	return col


## A scale bar in the lower left corner: a round number of metres.
func _draw_scale() -> void:
	_scale_bar.position = Vector2(18, view.size.y - 44)
	var px_per_m: float = minf(view.size.x, view.size.y) / view.view_size
	var metres: float = 10.0
	for m: float in [10.0, 20.0, 50.0, 100.0, 200.0, 500.0]:
		if m * px_per_m <= 170.0:
			metres = m
	var w: float = metres * px_per_m
	var ink: Color = MapView.ink
	var paper: Color = Color(MapView.halo, 0.85)
	_scale_bar.draw_rect(Rect2(-8, -8, w + 76, 34), paper)
	_scale_bar.draw_rect(Rect2(0, 8, w, 5), ink)
	_scale_bar.draw_rect(Rect2(w * 0.5, 9, w * 0.5, 3), paper)
	for x: float in [0.0, w * 0.5, w]:
		_scale_bar.draw_line(Vector2(x, 4), Vector2(x, 15), ink, 1.5)
	_scale_bar.draw_string(MapView.map_font(), Vector2(w + 10, 17), "%d m" % metres, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, ink)


func _layout() -> void:
	var vp: Vector2 = get_viewport().get_visible_rect().size
	var side: float = floorf(minf(vp.y * 0.84, (vp.x - 420.0) * ForestTerrain.DEEP / WIDTH))
	view.custom_minimum_size = Vector2(floorf(side * WIDTH / ForestTerrain.DEEP), side)
	view.size = view.custom_minimum_size
	_zoom.position = Vector2(view.size.x - 58.0, 14.0)
	_sheet.reset_size()
	_sheet.position = ((vp - _sheet.get_combined_minimum_size()) * 0.5).floor()


func _centre_on_player() -> void:
	view.view_center = _clamp_center(Vector2(_player.global_position.x, _player.global_position.z))


func _clamp_center(c: Vector2) -> Vector2:
	var seen: Vector2 = view.size / minf(view.size.x, view.size.y) * view.view_size
	var lim: Vector2 = ((Vector2(WIDTH, ForestTerrain.DEEP) - seen) * 0.5).max(Vector2.ZERO)
	var middle: Vector2 = Vector2(WIDTH * 0.5 - ForestTerrain.WIDE, ForestTerrain.BOTTOM - ForestTerrain.DEEP * 0.5)
	return c.clamp(middle - lim, middle + lim)


func _on_map_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_drag = mb.pressed
			if mb.pressed:
				_pressed_at = mb.position
			elif mb.position.distance_to(_pressed_at) < 6.0 and _on_waystone(mb.position):
				set_open(false)
				travel_home.emit()
		elif mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			zoom_by(0.85 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 0.85, mb.position)
	elif event is InputEventMouseMotion:
		var mm: InputEventMouseMotion = event
		view.tip_at = mm.position
		var over: bool = _on_waystone(mm.position)
		if over != view.way_hover:
			view.way_hover = over
			view.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if over else Control.CURSOR_ARROW
			view.queue_redraw()
			view._marks.queue_redraw()
		if not _drag:
			return
		view.view_center = _clamp_center(view.view_center - mm.relative / minf(view.size.x, view.size.y) * view.view_size)


## Is the map point `at` (in the view) on the Waystone's sign?
func _on_waystone(at: Vector2) -> bool:
	var sites: Dictionary = _world.scatter.sites
	if not sites.has("waystone"):
		return false
	return view.world_to_local(sites["waystone"]).distance_to(at) < 16.0 * view.icon_scale


func _legend() -> Control:
	var col: VBoxContainer = VBoxContainer.new()
	col.custom_minimum_size = Vector2(300, 0)
	col.add_theme_constant_override("separation", 7)
	var title: Label = Label.new()
	title.text = "WILDWOOD"
	title.add_theme_font_override("font", MapView.map_font())
	UiStyle.label(title, 40, Color(0.98, 0.88, 0.62))
	col.add_child(title)
	var sub: Label = Label.new()
	sub.text = "A map of the forest and its dangers"
	sub.add_theme_font_override("font", MapView.map_font())
	UiStyle.label(sub, 17, UiStyle.TEXT_DIM)
	col.add_child(sub)
	col.add_child(_rule())
	_where = Label.new()
	_where.add_theme_font_override("font", MapView.map_font())
	UiStyle.label(_where, 20, UiStyle.TEXT)
	col.add_child(_where)
	col.add_child(_rule())
	_legend_box = VBoxContainer.new()
	_legend_box.add_theme_constant_override("separation", 1)
	col.add_child(_legend_box)
	_col = col
	_fill_legend()
	var spacer: Control = Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(spacer)
	col.add_child(_rule())
	var keys: Label = Label.new()
	keys.text = "Wheel, + / − – zoom      Drag – pan\nSpace – find yourself\nM / Esc – close"
	UiStyle.label(keys, 16, UiStyle.TEXT_DIM)
	col.add_child(keys)
	return col


## The legend: the signs that matter in small groups under gold headings, two to a row; the dangerous places as a
## row of their signs (pointing at one on the map tells its name).
func _fill_legend() -> void:
	for c: Node in _legend_box.get_children():
		_legend_box.remove_child(c)  # out at once, so the sheet is not measured with both legends
		c.queue_free()
	for g: Array in [["Quests", [["q_offer", "Quest"], ["q_ready", "Hand in"], ["q_goal", "Goal area"], ["q_person", "See a person"], ["q_story", "Main story"], ["waystone", "Waystone"]]],
			["Danger", [["camp", "Goblin camp"], ["keep_bandit", "Lair"], ["encampment", "Encampment"]]],
			["Around you", [["you", "You"], ["house", "Farm"], ["chest", "Chest"], ["find", "Find"], ["mist", "Unexplored"]]]]:
		_legend_box.add_child(_heading(g[0]))
		var grid: GridContainer = GridContainer.new()
		grid.columns = 2
		grid.add_theme_constant_override("h_separation", 8)
		grid.add_theme_constant_override("v_separation", 3)
		for e: Array in g[1]:
			grid.add_child(_legend_row(e[0], e[1], 16))
		_legend_box.add_child(grid)
	_legend_box.add_child(_heading("Dangerous places"))
	_legend_box.add_child(_icon_strip(["wolf", "cave", "ruin", "shrine", "bandit", "battle", "witch", "hamlet", "serpent", "mine", "blight", "guardian", "grove"]))
	_legend_box.add_child(_small_text("Grey sign = cleared", 14))
	if float(view.look.get("minor_at", 99999.0)) < 99999.0:
		_legend_box.add_child(_small_text("Zoom in to see camps, lairs and finds", 14))


## A small heading of the legend: gold capitals with a fine rule after them.
func _heading(text: String) -> Control:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	var l: Label = Label.new()
	l.text = text.to_upper()
	UiStyle.label(l, 13, Color(UiStyle.TITLE, 0.85))
	row.add_child(l)
	var r: ColorRect = ColorRect.new()
	r.color = Color(UiStyle.RULE, 0.8)
	r.custom_minimum_size = Vector2(0, 1)
	r.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(r)
	var m: MarginContainer = MarginContainer.new()
	m.add_theme_constant_override("margin_top", 16)
	m.add_child(row)
	return m


func _small_text(text: String, fs: int, col: Color = UiStyle.TEXT_DIM) -> Label:
	var l: Label = Label.new()
	l.text = text
	UiStyle.label(l, fs, col)
	return l


## A row of place signs without words (their names show when pointed at on the map).
func _icon_strip(kinds: Array) -> Control:
	var grid: GridContainer = GridContainer.new()
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	for kind: String in kinds:
		var icon: Control = Control.new()
		icon.custom_minimum_size = Vector2(42, 34)
		icon.draw.connect(func() -> void: _legend_icon(icon, kind))
		grid.add_child(icon)
	return grid


func _rule() -> Control:
	var r: ColorRect = ColorRect.new()
	r.color = Color(0.86, 0.74, 0.52, 0.3)
	r.custom_minimum_size = Vector2(0, 1)
	return r


func _legend_row(kind: String, text: String, fs: int = 18) -> Control:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 12 if fs >= 18 else 6)
	var icon: Control = Control.new()
	icon.custom_minimum_size = Vector2(34, 24)
	icon.draw.connect(func() -> void: _legend_icon(icon, kind))
	row.add_child(icon)
	var l: Label = Label.new()
	l.text = text
	UiStyle.label(l, fs, UiStyle.TEXT)
	row.add_child(l)
	return row


func _legend_icon(ci: Control, kind: String) -> void:
	var c: Vector2 = ci.size * 0.5
	match kind:
		"keep_bandit":
			MapView.keep_icon(ci, c + Vector2(-7, 0), "bandit", true, 0.8)
			MapView.keep_icon(ci, c + Vector2(9, 0), "dead", true, 0.8)
		"you":
			MapView.player_icon(ci, c, Vector2(0, -1), 0.9)
		"waystone":
			MapView.waystone_icon(ci, c, 0.85)
		"camp":
			MapView.camp_icon(ci, c, true, 1.0)
		"encampment":
			MapView.encampment_icon(ci, c + Vector2(0, 3), true, 0.85)
		"wolf", "cave", "ruin", "shrine", "bandit", "battle", "witch", "hamlet", "serpent", "mine", "blight", "guardian", "grove":
			MapView.place_icon(ci, c, kind, 0.95)
		"chest":
			MapView.chest_icon(ci, c, 1.1)
		"find":
			MapView.find_icon(ci, c, 1.2)
		"q_offer", "q_ready", "q_goal", "q_person":
			MapView.quest_icon(ci, c, kind.substr(2), 0.9)
		"q_story":
			MapView.quest_icon(ci, c, "offer", 0.9, true)
		"house":
			var s: float = 8.0
			var body: PackedVector2Array = [c + Vector2(-s, s * 0.9), c + Vector2(-s, -s * 0.1), c + Vector2(0, -s),
				c + Vector2(s, -s * 0.1), c + Vector2(s, s * 0.9)]
			ci.draw_colored_polygon(body, Color(0.72, 0.52, 0.32))
			body.append(body[0])
			ci.draw_polyline(body, MapView.INK, 1.6, true)
		"mist":
			ci.draw_rect(Rect2(c - Vector2(14, 9), Vector2(28, 18)), Color(0.5, 0.58, 0.54))
			for o: Vector3 in [Vector3(-6, 2, 5), Vector3(1, -1, 6), Vector3(7, 3, 4.5)]:
				ci.draw_circle(c + Vector2(o.x, o.y), o.z, Color(0.79, 0.81, 0.76, 0.75))
