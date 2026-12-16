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


const KINDS: Dictionary[String, String] = {
	"weapon": "Weapon", "tool": "Tool", "food": "Food", "material": "Material", "plant": "Plant", "resource": "Resource",
	"equipment": "Equipment", "quest": "Quest item", "furniture": "Furniture",
}
const RARITIES: PackedStringArray = ["Common", "Uncommon", "Rare", "Epic"]


## An item: numbers first, compared with what it would replace.
func show_item(item: ItemDefinition, beside: Rect2, equipment: Equipment = null, tools: ToolBelt = null, worn: bool = false, hint: String = "") -> void:
	var kind: String = KINDS.get(item.category, item.category.capitalize())
	if item.equipment != null:
		kind = item.equipment.slot.capitalize()
	begin(item.display_name, UiStyle.RARITY[item.rarity], ("%s %s" % [RARITIES[item.rarity], kind.to_lower()]) if item.rarity > 0 else kind, beside)
	if item.weapon != null:
		add_rule()
		_weapon_lines(item.weapon, tools.selected_item() if tools != null and not worn else null)
	if item.equipment != null:
		add_rule()
		var e: EquipmentDefinition = item.equipment
		for stat: StringName in e.bonus:
			add_line(Stats.line(stat, e.bonus[stat]), UiStyle.GOOD if float(e.bonus[stat]) > 0.0 else UiStyle.BAD, 18)
		if equipment != null and not worn:
			_compare(item, equipment)
		if e.set_bonus != null and equipment != null:
			_set_lines(e.set_bonus, equipment)
	if item.heals > 0:
		add_rule()
		add_line("Restores %d health" % item.heals, UiStyle.GOOD, 18)
	if item.description != "":
		add_rule()
		add_line(item.description, Color(0.84, 0.77, 0.62), 17, true)
	if hint != "":
		add_line(hint, Color(UiStyle.TEXT_DIM, 0.65), 14)
	finish()


func _weapon_lines(w: WeaponDefinition, held: ItemDefinition) -> void:
	var now: WeaponDefinition = held.weapon if held != null and held.weapon != w else null
	for row: Array in [["Damage", float(w.damage_3d), float(now.damage_3d) if now else 0.0, "%.0f"],
			["Blows per second", 1.0 / w.swing_time_3d, 1.0 / now.swing_time_3d if now else 0.0, "%.1f"],
			["Range" if w.ranged_3d else "Reach", w.range_3d if w.ranged_3d else w.reach_m, (now.range_3d if now.ranged_3d else now.reach_m) if now else 0.0, "%.1f m"]]:
		var diff: float = float(row[1]) - float(row[2])
		var more: String = "" if now == null or absf(diff) < 0.05 else "   (%+.1f)" % diff
		add_line("%s %s%s" % [row[3] % row[1], row[0], more], UiStyle.TEXT if more == "" else (UiStyle.GOOD if diff > 0.0 else UiStyle.BAD), 18)
	for kind: String in w.harvest_damage:
		if int(w.harvest_damage[kind]) > 1:
			add_line("%d against %s" % [w.harvest_damage[kind], {"tree": "trees", "rock": "rocks"}.get(kind, kind)], UiStyle.TEXT, 18)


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
	begin(t.display_name, UiStyle.BRANCH[t.branch].lightened(0.25), ("Great talent" if t.keystone else "Rank %d / %d" % [now, t.max_rank]), beside)
	add_rule()
	add_line(t.description, Color(0.88, 0.81, 0.67), 17, true)
	add_rule()
	for stat: StringName in t.bonus:
		var one: float = float(t.bonus[stat])
		if now > 0:
			add_line("Now: " + Stats.line(stat, one * now), UiStyle.TEXT, 17)
		if now < t.max_rank:
			add_line(("Next: " if now > 0 else "") + Stats.line(stat, one * (now + 1)), UiStyle.GOOD, 17)
	var lock: String = tree.locked_by(t)
	if tree.is_full(t):
		add_line("Fully learned", UiStyle.TITLE, 15)
	elif lock != "":
		add_line(lock, UiStyle.BAD, 15)
	elif tree.progression.points <= 0:
		add_line("No skill points left", UiStyle.TEXT_DIM, 15)
	else:
		add_line("Click to learn", UiStyle.TITLE, 15)
	finish()
