class_name SkillPlaces
extends Control
## "Your three skills" beside the skill tree: learned skills are dragged here
## from the tree, between the places, or out of them to leave.

signal hovered(talent: TalentDefinition, place: Rect2)

const PLACE: float = 84.0
const GAP: float = 14.0
const PAD: float = 18.0
const TOP: float = 52.0
const HINT: float = 34.0

var player: Player3D
var slots: Array[SkillSlot] = []
var _carried: TalentDefinition
var _from: SkillSlot
var _ghost: TextureRect


func setup(p_player: Player3D) -> void:
	player = p_player
	mouse_filter = Control.MOUSE_FILTER_STOP
	size = Vector2(PAD * 2.0 + PLACE * 3.0 + GAP * 2.0, TOP + PLACE + HINT)
	for i: int in SkillBelt.SLOTS:
		var slot: SkillSlot = SkillSlot.new()
		slot.index = i
		slot.mouse_filter = Control.MOUSE_FILTER_STOP
		add_child(slot)
		slot.position = Vector2(PAD + i * (PLACE + GAP), TOP)
		slot.size = Vector2(PLACE, PLACE)
		slot.gui_input.connect(_on_input.bind(slot))
		slot.mouse_entered.connect(func() -> void:
			if _carried == null:
				hovered.emit(slot.talent, slot.get_global_rect()))
		slot.mouse_exited.connect(func() -> void: hovered.emit(null, Rect2()))
		slots.append(slot)
	_ghost = TextureRect.new()
	_ghost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ghost.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_ghost.size = Vector2.ONE * 76.0
	_ghost.top_level = true
	_ghost.z_index = 50
	_ghost.visible = false
	add_child(_ghost)
	player.skills.changed.connect(refresh)
	refresh()


func refresh() -> void:
	for i: int in slots.size():
		slots[i].show_skill(player.talents.get_talent(player.skills.slots[i]))
	queue_redraw()


func _draw() -> void:
	draw_style_box(UiStyle.box(Color(0.04, 0.034, 0.028, 0.78), UiStyle.EDGE, 1, 10), Rect2(Vector2.ZERO, size))
	draw_string(MapView.map_font(), Vector2(PAD, 34), "Your three skills", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, UiStyle.TITLE)
	var known: bool = false
	for t: TalentDefinition in player.talents.talents:
		known = known or (player.talents.rank(t.id) > 0 and SkillDefinition.of(t.id) != null)
	draw_string(ThemeDB.fallback_font, Vector2(PAD, size.y - 12.0), "Drag a learned skill to a key" if known else "Learn a six-sided talent to use it here", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UiStyle.TEXT_DIM)


func _on_input(event: InputEvent, slot: SkillSlot) -> void:
	var b: InputEventMouseButton = event as InputEventMouseButton
	if b != null and b.button_index == MOUSE_BUTTON_LEFT:
		slot.accept_event()
		if b.pressed and slot.talent != null:
			_from = slot
		elif not b.pressed:
			if _carried != null:
				drop(slot.get_global_transform() * b.position)
			_from = null
	elif event is InputEventMouseMotion and _from != null:
		var at: Vector2 = slot.get_global_transform() * (event as InputEventMouseMotion).position
		if _carried == null and not slot.get_global_rect().grow(-18.0).has_point(at):
			hovered.emit(null, Rect2())
			_from.lifted = true
			_from.queue_redraw()
			carry(_from.talent, at)
		elif _carried != null:
			carry(_carried, at)


## A skill is being dragged, its picture follows the mouse.
func carry(t: TalentDefinition, at: Vector2) -> void:
	_carried = t
	_ghost.texture = t.icon
	_ghost.visible = true
	_ghost.global_position = at - _ghost.size * 0.5
	for slot: SkillSlot in slots:
		var over: bool = slot.get_global_rect().grow(GAP * 0.5).has_point(at)
		if over != slot.lit:
			slot.lit = over
			slot.queue_redraw()


func drop(at: Vector2) -> void:
	var t: TalentDefinition = _carried
	var from: SkillSlot = _from
	let_go()
	if t == null:
		return
	for slot: SkillSlot in slots:
		if slot.get_global_rect().grow(GAP * 0.5).has_point(at):
			player.skills.put(slot.index, t.id)
			return
	if from != null and not get_global_rect().has_point(at):
		player.skills.put(from.index, "")


func let_go() -> void:
	_carried = null
	_ghost.visible = false
	if _from != null:
		_from.lifted = false
	_from = null
	for slot: SkillSlot in slots:
		slot.lit = false
		slot.queue_redraw()
