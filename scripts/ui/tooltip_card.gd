class_name TooltipCard
extends WoodPanel
## The card beside the mouse that tells what a thing is: an item with its
## numbers (and how they differ from what is worn), or a talent. Never leaves
## the screen.

const WIDTH: float = 330.0

var _col: VBoxContainer
var _beside: Rect2


func _init() -> void:
	padding = 19
	edge_color = Color(UiStyle.EDGE, 0.38)  # lies on other dark panels
	ground = Color(0.07, 0.055, 0.04, 0.985)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	z_index = 50


func _ready() -> void:
	super()
	_col = VBoxContainer.new()
	_col.custom_minimum_size.x = WIDTH
	_col.add_theme_constant_override("separation", 3)
	_col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_col)


func hide_card() -> void:
	visible = false


func text() -> String:
	var out: PackedStringArray = []
	for n: Node in _col.get_children():
		if n is Label and not n.is_queued_for_deletion():
			out.append((n as Label).text)
	return "\n".join(out)


## Starts an empty card next to `beside` (a slot's rectangle on the screen).
func begin(title: String, color: Color, kind: String, beside: Rect2) -> void:
	for n: Node in _col.get_children():
		_col.remove_child(n)
		n.queue_free()
	_beside = beside
	add_line(title, color, 24, true)
	if kind != "":
		add_line(kind, UiStyle.TEXT_DIM, 15)


func add_line(content: String, color: Color = UiStyle.TEXT, font_size: int = 17, serif: bool = false) -> void:
	var l: Label = UiStyle.text(content, font_size, color, serif)
	l.add_theme_constant_override("outline_size", 3)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = WIDTH
	_col.add_child(l)


func add_rule() -> void:
	_col.add_child(UiStyle.rule())


func finish() -> void:
	visible = true
	modulate.a = 0.0
	_place()
	_place.call_deferred()
	create_tween().tween_property(self, "modulate:a", 1.0, 0.1)


func _place() -> void:
	reset_size()
	var vp: Vector2 = get_viewport_rect().size
	var at: Vector2 = Vector2(_beside.end.x + 12.0, _beside.position.y - 8.0)
	if at.x + size.x > vp.x - 8.0:
		at.x = _beside.position.x - size.x - 12.0
	position = at.clamp(Vector2(8, 8), (vp - size - Vector2(8, 8)).max(Vector2(8, 8)))


## An item: numbers first, compared with what it would replace.
func show_item(item: ItemDefinition, beside: Rect2, equipment: Equipment = null, tools: ToolBelt = null, worn: bool = false, hint: String = "", enchant: int = 0) -> void:
	begin(item.named(enchant), UiStyle.RARITY[item.rarity], ItemFacts.kind(item), beside)
	if enchant > 0:
		add_line("Enchanted  +%d / %d" % [enchant, ItemDefinition.MAX_ENCHANT], UiStyle.ENCHANT, 17)
	if item.weapon != null:
		add_rule()
		_facts(ItemFacts.weapon(item.weapon, tools.selected_item() if tools != null and not worn else null))
	if item.equipment != null:
		add_rule()
		var e: EquipmentDefinition = item.equipment
		_facts(ItemFacts.bonus(e.bonus))
		if equipment != null and not worn:
			_compare(item, equipment)
		if e.set_bonus != null and equipment != null:
			_set_lines(e.set_bonus, equipment)
	if item.heals > 0:
		add_rule()
		_facts(ItemFacts.healing(item))
	if item.description != "":
		add_rule()
		add_line(item.description, Color(0.84, 0.77, 0.62), 17, true)
	if hint != "":
		add_line(hint, Color(UiStyle.TEXT_DIM, 0.65), 14)
	finish()


## A look of the wardrobe: what it is, and how it is earned.
func show_look(piece: CosmeticDefinition, beside: Rect2, known: bool = true, hint: String = "") -> void:
	begin(piece.display_name, piece.light.lerp(Color.WHITE, 0.45), piece.kind_line() + ("  ·  " + piece.theme if piece.theme != "" else ""), beside)
	add_rule()
	add_line(piece.line, Color(0.84, 0.77, 0.62), 17, true)
	add_line(piece.how, UiStyle.TEXT_DIM if known else UiStyle.TEXT, 16)
	add_line("A look only: it changes nothing but how you are seen.", Color(UiStyle.TEXT_DIM, 0.65), 14)
	if hint != "":
		add_line(hint, Color(UiStyle.TEXT_DIM, 0.65), 14)
	finish()


func _facts(lines: Array[Array]) -> void:
	for l: Array in lines:
		add_line(l[0], l[1], 18)


func _compare(item: ItemDefinition, equipment: Equipment) -> void:
	var slot: String = equipment.slot_for(item)
	var old: ItemDefinition = equipment.get_item(slot)
	if old == null or old == item:
		return
	add_line("Instead of %s:" % old.display_name, UiStyle.TEXT_DIM, 15)
	var diff: Dictionary = {}
	PlayerStats.add(diff, item.equipment.bonus)
	PlayerStats.add(diff, old.equipment.bonus, -1.0)
	for stat: StringName in diff:
		if absf(float(diff[stat])) > 0.0001:
			add_line("   " + Stats.line(stat, diff[stat]), UiStyle.GOOD if float(diff[stat]) > 0.0 else UiStyle.BAD, 16)


func _set_lines(s: EquipmentSet, equipment: Equipment) -> void:
	var have: int = equipment.pieces_of(s)
	var full: bool = have >= s.pieces.size()
	add_rule()
	add_line("%s  %d/%d" % [s.display_name, have, s.pieces.size()], UiStyle.TITLE, 18, true)
	for stat: StringName in s.bonus:
		add_line(Stats.line(stat, s.bonus[stat]), (UiStyle.GOOD if float(s.bonus[stat]) > 0.0 else UiStyle.BAD) if full else UiStyle.TEXT_DIM, 16)


func show_talent(t: TalentDefinition, tree: TalentTree, beside: Rect2) -> void:
	var now: int = tree.rank(t.id)
	var kinds: Array[String] = ["", "Attribute", "Rank %d / %d" % [now, t.max_rank], "Skill you use", "Great talent"]
	begin(t.display_name, UiStyle.CALLING[t.calling].lightened(0.25), kinds[t.kind], beside)
	add_rule()
	add_line(t.description, Color(0.88, 0.81, 0.67), 17, true)
	if t.max_rank > 1:
		for stat: StringName in t.bonus:
			if not Stats.counts(stat):
				continue
			var one: float = float(t.bonus[stat])
			if now > 0:
				add_line("Now: " + Stats.line(stat, one * now), UiStyle.TEXT, 16)
			if now < t.max_rank:
				add_line(("Next: " if now > 0 else "") + Stats.line(stat, one * (now + 1)), UiStyle.GOOD, 16)
	var skill: SkillDefinition = SkillDefinition.of(t.id)
	if skill != null:
		add_line("%sRests %d s%s" % ["" if skill.mana <= 0.0 else "%d mana  ·  " % roundi(skill.mana), roundi(skill.rest), "" if skill.needs == "none" else ", " + SkillDefinition.NEEDS[skill.needs]], UiStyle.CAPTION, 16)
	add_rule()
	if t.sleeps:
		add_line("Still asleep. It can't be learned yet, but the way leads on through it.", UiStyle.TEXT_DIM, 15)
	elif tree.is_full(t):
		add_line("Learned" if skill == null else "Learned – drag it to one of your three keys", UiStyle.TITLE, 15)
	elif not tree.is_open(t):
		add_line("%d points away from what you know" % tree.way_to(t.id).size(), UiStyle.BAD, 15)
	elif tree.progression.points <= 0:
		add_line("No skill points left", UiStyle.TEXT_DIM, 15)
	else:
		add_line("Click to learn", UiStyle.TITLE, 15)
	if now > 0:
		add_line("Right click to take a point back" if tree.can_forget(t.id) else "Others hang on it, it can't be taken back", Color(UiStyle.TEXT_DIM, 0.65), 14)
	finish()
