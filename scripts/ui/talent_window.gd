class_name TalentWindow
extends GameWindow
## The skill tree (K, also N): three ways side by side – Warrior, Ranger,
## Survivor – each growing from simple talents at the top to one great talent
## at the foot. A click learns, the card beside the mouse explains; every
## point can be taken back.

const ACTION: StringName = &"toggle_talents"
const BRANCH_W: float = 440.0
const ROW_H: float = 124.0
const COLUMN_X: PackedFloat32Array = [92.0, 220.0, 348.0]
const MOTTO: Dictionary[String, String] = {
	"warrior": "Strength, iron and stubbornness", "ranger": "Speed, sharp eyes and lightning", "survivor": "The forest feeds those who know it",
}

var player: Player3D
var _nodes: Dictionary[String, TalentNode] = {}
var _boards: Dictionary[String, Control] = {}
var _spent: Dictionary[String, Label] = {}
var _points: Label
var _level: Label
var _reset: Button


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


func node_of(id: String) -> TalentNode:
	return _nodes[id]


func _build() -> Control:
	return WoodPanel.make(32)


func _opened() -> void:
	_refresh()


func _fill() -> void:
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 8)
	_sheet.add_child(col)
	var head: HBoxContainer = HBoxContainer.new()
	head.add_theme_constant_override("separation", 14)
	col.add_child(head)
	var names: VBoxContainer = VBoxContainer.new()
	names.add_theme_constant_override("separation", 0)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	names.add_child(UiStyle.text("Skills & Talents", 34, UiStyle.TITLE, true))
	_level = UiStyle.text("", 18, UiStyle.TEXT_DIM, true)
	names.add_child(_level)
	head.add_child(names)
	_points = UiStyle.text("", 26, UiStyle.SELECTED_BORDER, true)
	head.add_child(_points)
	_reset = Button.new()
	_reset.text = "  Take all back  "
	UiStyle.button(_reset, 17)
	_reset.custom_minimum_size.y = 38
	_reset.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_reset.pressed.connect(func() -> void: player.talents.reset())
	head.add_child(_reset)
	col.add_child(UiStyle.rule())
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	col.add_child(row)
	for branch: String in TalentTree.BRANCHES:
		row.add_child(_branch(branch))
	var hint: Label = UiStyle.text("Click – learn      A row opens once enough points are in its branch      K / Esc – close", 15, UiStyle.TEXT_DIM)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(hint)


func _branch(branch: String) -> Control:
	var board: Control = Control.new()
	board.custom_minimum_size = Vector2(BRANCH_W, 78.0 + ROW_H * 5.0 + 14.0)
	board.draw.connect(_draw_board.bind(board, branch))
	_boards[branch] = board
	for spec: Array in [[branch.capitalize(), 29, UiStyle.BRANCH[branch].lightened(0.3), 8.0], [MOTTO[branch], 15, UiStyle.TEXT_DIM, 43.0]]:
		var l: Label = UiStyle.text(spec[0], spec[1], spec[2], true)
		l.position = Vector2(0, spec[3])
		l.size = Vector2(BRANCH_W, 34)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		board.add_child(l)
	var spent: Label = UiStyle.text("", 24, UiStyle.BRANCH[branch].lightened(0.3), true)
	spent.position = Vector2(BRANCH_W - 70.0, 14.0)
	spent.size = Vector2(50, 34)
	spent.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	board.add_child(spent)
	_spent[branch] = spent
	for t: TalentDefinition in player.talents.in_branch(branch):
		var node: TalentNode = TalentNode.new()
		board.add_child(node)
		node.setup(t, player.talents)
		node.position = _centre_of(t) - node.size * 0.5
		node.chosen.connect(_on_chosen)
		node.hovered.connect(_on_hovered)
		_nodes[t.id] = node
	return board


func _centre_of(t: TalentDefinition) -> Vector2:
	return Vector2(COLUMN_X[t.column], 78.0 + ROW_H * (t.tier + 0.42) + (6.0 if t.keystone else 0.0))


func _draw_board(board: Control, branch: String) -> void:
	var color: Color = UiStyle.BRANCH[branch]
	var tree: TalentTree = player.talents
	var r: Rect2 = Rect2(Vector2.ZERO, board.size)
	board.draw_style_box(UiStyle.box(Color(0.0, 0.0, 0.0, 0.28), Color(color, 0.22), 2, 8), r)
	for k: int in 10:  # the branch's light from above
		board.draw_rect(Rect2(3, 3 + k * 9, r.size.x - 6, 9), Color(color, 0.085 * (1.0 - k / 10.0)))
	board.draw_line(Vector2(24, 74), Vector2(r.size.x - 24, 74), Color(color, 0.4), 1.5)
	UiStyle.draw_diamond(board, Vector2(r.size.x * 0.5, 74), 6.0, UiStyle.WOOD_DARK, color)
	var spent: int = tree.spent(branch)
	for tier: int in range(1, 5):  # where each row opens
		var y: float = 78.0 + ROW_H * tier - 7.0
		var open: bool = spent >= TalentTree.TIER_POINTS[tier]
		for x: int in range(34, int(r.size.x) - 24, 12):
			board.draw_line(Vector2(x, y), Vector2(x + 5, y), Color(color, 0.3 if open else 0.13), 1.5)
		UiStyle.draw_diamond(board, Vector2(20, y), 12.0, UiStyle.WOOD_DARK, color if open else Color(0.6, 0.52, 0.4, 0.5))
		var number: String = str(TalentTree.TIER_POINTS[tier])
		var w: float = ThemeDB.fallback_font.get_string_size(number, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
		board.draw_string(ThemeDB.fallback_font, Vector2(20 - w * 0.5, y + 4.5), number, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UiStyle.TEXT if open else UiStyle.TEXT_DIM)
	for t: TalentDefinition in tree.in_branch(branch):
		if t.requires == "":
			continue
		var before: TalentDefinition = tree.get_talent(t.requires)
		var a: Vector2 = _centre_of(before)
		var b: Vector2 = _centre_of(t)
		var done: bool = tree.is_full(before)
		var line: PackedVector2Array = [a, b] if is_equal_approx(a.x, b.x) else [a, Vector2(a.x, lerpf(a.y, b.y, 0.5)), Vector2(b.x, lerpf(a.y, b.y, 0.5)), b]
		board.draw_polyline(line, Color(0, 0, 0, 0.55), 9.0, true)
		board.draw_polyline(line, UiStyle.WOOD_LIGHT.lightened(0.1) if not done else color, 4.0, true)
		if done:
			board.draw_polyline(line, Color(1, 0.95, 0.8, 0.55), 1.4, true)


func _refresh() -> void:
	var p: Progression = player.progression
	_level.text = "Level %d   ·   %d / %d experience to the next" % [p.level, p.experience, p.needed()]
	_points.text = "%d skill point%s" % [p.points, "" if p.points == 1 else "s"]
	_points.modulate = Color.WHITE if p.points > 0 else Color(1, 1, 1, 0.5)
	_reset.disabled = player.talents.spent() == 0
	for id: String in _nodes:
		_nodes[id].refresh()
	for branch: String in _boards:
		_spent[branch].text = str(player.talents.spent(branch))
		_boards[branch].queue_redraw()


func _on_chosen(node: TalentNode) -> void:
	if player.talents.learn(node.talent.id):
		node.celebrate()
	_on_hovered(node, true)


func _on_hovered(node: TalentNode, on: bool) -> void:
	if on:
		tip.show_talent(node.talent, player.talents, node.get_global_rect())
	else:
		tip.hide_card()
