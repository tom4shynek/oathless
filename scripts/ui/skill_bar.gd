class_name SkillBar
extends Control
## The three active skills left of the action bar: slots of the same size, over
## each a line in its calling's colour, level with the experience bar. While a
## skill lasts, its line runs out. Says shortly why one can't be used.

const STEP: float = 76.0
const LINE: float = 8.0  # over the slots
const SAYS: float = 1.5

var player: Player3D
var slots: Array[SkillSlot] = []
var _lines: Control
var _words: String = ""
var _words_left: float = 0.0
var _rested: Array[bool] = [true, true, true]


func setup(p_player: Player3D) -> void:
	player = p_player
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(STEP * SkillBelt.SLOTS - (STEP - SkillSlot.SIZE), SkillSlot.SIZE + 14.0)
	for i: int in SkillBelt.SLOTS:
		var slot: SkillSlot = SkillSlot.new()
		slot.index = i
		add_child(slot)
		slot.gui_input.connect(_on_input.bind(slot))
		slots.append(slot)
	_lines = Control.new()
	_lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_lines)
	_lines.draw.connect(_draw_lines)
	resized.connect(_lay_out)
	_lay_out()
	player.skills.changed.connect(_refresh)
	player.skills.refused.connect(_on_refused)
	player.gatherer.no_arrows.connect(_say.bind("No arrows"))
	_refresh()


func _lay_out() -> void:
	for i: int in slots.size():
		slots[i].position = Vector2(STEP * i, size.y - SkillSlot.SIZE)
		slots[i].size = Vector2(SkillSlot.SIZE, SkillSlot.SIZE)
		slots[i].pivot_offset = slots[i].size * 0.5


func _refresh() -> void:
	for i: int in slots.size():
		slots[i].show_skill(player.talents.get_talent(player.skills.slots[i]))
		_rested[i] = true
	_lines.queue_redraw()


func _on_input(event: InputEvent, slot: SkillSlot) -> void:
	var b: InputEventMouseButton = event as InputEventMouseButton
	if b != null and b.button_index == MOUSE_BUTTON_LEFT:
		slot.accept_event()
		if b.pressed:
			player.skills.ask(slot.index)


func _on_refused(i: int, why: String) -> void:
	slots[i].refusal = 1.0
	if why != "":
		_say(why)


func _say(words: String) -> void:
	_words = words
	_words_left = SAYS
	_lines.queue_redraw()


func _process(delta: float) -> void:
	if player == null:
		return
	for i: int in slots.size():
		var slot: SkillSlot = slots[i]
		if slot.talent == null:
			if slot.refusal > 0.0:
				slot.refusal = 0.0
				slot.queue_redraw()
			continue
		var skill: SkillDefinition = SkillDefinition.of(slot.talent.id)
		var left: float = player.skills.rest_left(slot.talent.id)
		var can: bool = player.skills.caster.lacks(skill) == ""
		var moving: bool = left > 0.0 or slot.flash > 0.0 or slot.refusal > 0.0 or can != slot.usable or slot.cost != roundi(skill.mana)
		slot.seconds = left
		slot.rest = left / skill.rest
		slot.usable = can
		slot.poor = not player.mana.has(skill.mana)
		slot.cost = roundi(skill.mana)
		slot.flash = maxf(0.0, slot.flash - delta * 2.2)
		slot.refusal = maxf(0.0, slot.refusal - delta * 2.5)
		if left > 0.0:
			_rested[i] = false
		elif not _rested[i]:
			_rested[i] = true
			slot.flash = 1.0
			moving = true
		slot.scale = Vector2.ONE * (1.0 + 0.08 * slot.flash)
		if moving:
			slot.queue_redraw()
		if player.prowess.lasts(StringName(slot.talent.id)):
			_lines.queue_redraw()
	if _words_left > 0.0:
		_words_left -= delta
		_lines.queue_redraw()


func _draw_lines() -> void:
	var y: float = size.y - SkillSlot.SIZE - LINE
	for i: int in slots.size():
		var t: TalentDefinition = slots[i].talent
		var from: Vector2 = Vector2(STEP * i + 4.0, y)
		var long: float = SkillSlot.SIZE - 8.0
		var c: Color = UiStyle.CALLING[t.calling] if t != null else Color(UiStyle.TICK, 0.2)
		var lasting: bool = t != null and player.prowess.lasts(StringName(t.id))
		_lines.draw_line(from, from + Vector2(long, 0), Color(c, (0.25 if lasting else 0.8) if t != null else 0.2), 3.0, true)
		if lasting:
			var end: Vector2 = from + Vector2(long * player.prowess.share_left(StringName(t.id)), 0)
			_lines.draw_line(from, end, Color(c, 0.5), 8.0, true)
			_lines.draw_line(from, end, c.lightened(0.45), 4.0, true)
	if _words_left > 0.0:
		var font: Font = MapView.map_font()
		var a: float = minf(1.0, _words_left * 2.5)
		_lines.draw_string_outline(font, Vector2(0, y - 12.0), _words, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, 6, Color(0, 0, 0, 0.8 * a))
		_lines.draw_string(font, Vector2(0, y - 12.0), _words, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(UiStyle.CAPTION, a))
