class_name TalentWindow
extends GameWindow
## The skill tree (K, also N), over the whole screen: the TalentBoard with the
## great circle, the attributes and what the shapes mean in the corners. A
## click learns, a right click takes a point back, the card beside the mouse
## explains.

const ACTION: StringName = &"toggle_talents"
const ATTRIBUTES: Array = [[Stats.STRENGTH, "warrior"], [Stats.DEXTERITY, "hunter"], [Stats.INTELLIGENCE, "mage"], [Stats.VITALITY, "core"]]
const SHAPES: PackedStringArray = ["+1 attribute", "Passive", "Skill you use", "Great talent", "Still asleep"]
const EDGE: float = 34.0

var player: Player3D
var board: TalentBoard
var places: SkillPlaces
var _points: Label
var _level: Label
var _reset: Button
var _corners: Control


func action() -> StringName:
	return ACTION


func keys() -> Array[Key]:
	return [KEY_K, KEY_N]


func setup(p_player: Player3D) -> void:
	player = p_player
	_fill()
	player.talents.changed.connect(_refresh)
	player.progression.points_changed.connect(func(_p: int) -> void: _refresh())
	_refresh()


func _opened() -> void:
	board.whole()
	_refresh()


## It hides the whole world, so that is not drawn meanwhile.
func set_open(open: bool) -> void:
	super(open)
	if not open:
		places.let_go()
		get_viewport().disable_3d = false
	else:
		get_tree().create_timer(0.25).timeout.connect(func() -> void:
			if is_open:
				get_viewport().disable_3d = true)


## Over the whole screen instead of in its middle.
func _centre() -> void:
	_sheet.position = Vector2.ZERO
	_sheet.size = _dim.get_viewport_rect().size
	_sheet.pivot_offset = _sheet.size * 0.5


func _fill() -> void:
	_sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board = TalentBoard.new()
	board.set_anchors_preset(Control.PRESET_FULL_RECT)
	_sheet.add_child(board)
	board.setup(player.talents)
	board.hovered.connect(_on_hovered)
	board.clicked.connect(_on_clicked)
	places = SkillPlaces.new()
	_sheet.add_child(places)
	places.setup(player)
	places.position = Vector2(EDGE - 8.0, 128.0)
	places.hovered.connect(func(t: TalentDefinition, at: Rect2) -> void:
		if t != null:
			tip.show_talent(t, player.talents, at)
		else:
			tip.hide_card())
	board.carried.connect(places.carry)
	board.dropped.connect(places.drop)
	var names: VBoxContainer = VBoxContainer.new()
	names.mouse_filter = Control.MOUSE_FILTER_IGNORE
	names.add_theme_constant_override("separation", 0)
	names.position = Vector2(EDGE, 20)
	names.add_child(UiStyle.text("Skills & Talents", 40, UiStyle.TITLE, true))
	_level = UiStyle.text("", 18, UiStyle.TEXT_DIM, true)
	names.add_child(_level)
	_sheet.add_child(names)
	var right: VBoxContainer = VBoxContainer.new()
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	right.add_theme_constant_override("separation", 8)
	_sheet.add_child(right)
	_points = UiStyle.text("", 32, UiStyle.SELECTED_BORDER, true)
	_points.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	right.add_child(_points)
	_reset = Button.new()
	_reset.text = "  Take all back  "
	UiStyle.button(_reset, 16)
	_reset.custom_minimum_size.y = 34
	_reset.size_flags_horizontal = Control.SIZE_SHRINK_END
	_reset.pressed.connect(func() -> void: player.talents.reset())
	right.add_child(_reset)
	right.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 24)
	right.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_corners = Control.new()
	_corners.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_corners.set_anchors_preset(Control.PRESET_FULL_RECT)
	_corners.draw.connect(_draw_corners)
	_sheet.add_child(_corners)
	var hint: Label = UiStyle.text("Click – learn      Right click – take back      Wheel / pinch – zoom      Drag – move      K / Esc – close", 15, UiStyle.TEXT_DIM)
	_sheet.add_child(hint)
	hint.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 12)
	hint.grow_horizontal = Control.GROW_DIRECTION_BOTH
	hint.grow_vertical = Control.GROW_DIRECTION_BEGIN


func _draw_corners() -> void:
	var font: Font = MapView.map_font()
	var plate: StyleBoxFlat = UiStyle.box(Color(0.04, 0.034, 0.028, 0.78), UiStyle.EDGE, 1, 10)
	var left: Rect2 = Rect2(EDGE - 8.0, _corners.size.y - 232.0, 196.0, 202.0)
	var right: Rect2 = Rect2(_corners.size.x - EDGE - 192.0, left.position.y - 46.0, 200.0, 248.0)
	_corners.draw_style_box(plate, left)
	_corners.draw_style_box(plate, right)
	var middle: float = _corners.size.x * 0.5
	_corners.draw_style_box(plate, Rect2(middle - 380.0, _corners.size.y - 40.0, 760.0, 30.0))
	_corners.draw_arc(right.position + Vector2(32.0, 216.0), 14.0, 0, TAU, 48, Color(0.5, 0.45, 0.36, 0.55), 3.0, true)
	_corners.draw_string(font, right.position + Vector2(64.0, 223.0), SHAPES[4], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, UiStyle.TEXT_DIM)
	for k: int in 4:
		var at: Vector2 = left.position + Vector2(32.0, 32.0 + k * 46.0)
		var c: Color = UiStyle.CALLING[ATTRIBUTES[k][1]]
		var number: String = str(roundi(player.stats.total(ATTRIBUTES[k][0])))
		_corners.draw_circle(at, 17.0, c.darkened(0.45), true, -1.0, true)
		_corners.draw_arc(at, 17.0, 0, TAU, 48, c.lightened(0.1), 2.0, true)
		var w: float = ThemeDB.fallback_font.get_string_size(number, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x
		_corners.draw_string(ThemeDB.fallback_font, at + Vector2(-w * 0.5, 6.0), number, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(1, 0.97, 0.88))
		_corners.draw_string(font, at + Vector2(30.0, 7.0), Stats.title(ATTRIBUTES[k][0]), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, UiStyle.CAPTION)
		var m: Vector2 = right.position + Vector2(32.0, 32.0 + k * 46.0)
		var gold: Color = Color(0.9, 0.78, 0.52)
		match k:
			0:
				_corners.draw_arc(m, 9.0, 0, TAU, 32, gold, 2.0, true)
			1:
				_corners.draw_arc(m, 14.0, 0, TAU, 48, gold, 3.0, true)
			2:
				var hex: PackedVector2Array = TalentBoard._hex(m, 16.0)
				hex.append_array([hex[0], hex[1]])
				_corners.draw_polyline(hex, gold, 3.0, true)
			3:
				_corners.draw_arc(m, 14.0, 0, TAU, 48, TalentBoard.GOLD, 3.0, true)
				for s: int in 8:
					var d: Vector2 = Vector2.from_angle(TAU * s / 8.0)
					_corners.draw_line(m + d * 16.0, m + d * 21.0, TalentBoard.GOLD, 3.0, true)
		_corners.draw_string(font, m + Vector2(32.0, 7.0), SHAPES[k], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, UiStyle.CAPTION)


func _refresh() -> void:
	var p: Progression = player.progression
	_level.text = "Level %d   ·   %d / %d experience to the next" % [p.level, p.experience, p.needed()]
	_points.text = "%d skill point%s" % [p.points, "" if p.points == 1 else "s"]
	_points.modulate = Color.WHITE if p.points > 0 else Color(1, 1, 1, 0.5)
	_reset.disabled = player.talents.spent() == 0
	board.refresh()
	places.refresh()
	_corners.queue_redraw()


func _on_clicked(t: TalentDefinition, button: MouseButton) -> void:
	if button == MOUSE_BUTTON_RIGHT:
		player.talents.forget(t.id)
	elif player.talents.learn(t.id):
		board.celebrate(t)
	_on_hovered(t)


func _on_hovered(t: TalentDefinition) -> void:
	if t != null:
		tip.show_talent(t, player.talents, board.rect_of(t))
	else:
		tip.hide_card()
