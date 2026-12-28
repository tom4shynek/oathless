class_name DebugMenu
extends GameWindow
## F3: things to try out by clicking. On the left every item there is (a click gives it), on the right time, happenings,
## the hero, enemies and places. Each button is a line for DebugCommands; the foot shows the line and what came of it, so it can
## be written in the console as well.

const ACTION: StringName = &"toggle_debug"
const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const COLUMNS: int = 9
const SIDE: float = 66.0
const RIGHT: float = 600.0
## Heading -> [label, line].
const BUTTONS: Dictionary[String, Array] = {
	"Time": [["Morning", "time=morning"], ["Noon", "time=noon"], ["Dusk", "time=dusk"], ["Night", "time=night"], ["+5 min", "time=+5"], ["+1 day", "day=1"], ["Stop", "time=stop"], ["Go on", "time=go"]],
	"Happenings": [["Storm", "event=storm"], ["Storm over", "event=calm"], ["Raiders", "event=raiders"], ["Hunt", "event=hunt"], ["Wagon", "event=wagon"]],
	"Hero": [["Heal", "heal"], ["God mode", "god"], ["+500 XP", "xp=500"], ["+10 points", "points=10"], ["Speed 1×", "speed=1"], ["Speed 3×", "speed=3"]],
	"World": [["Whole map", "reveal"], ["All stations", "unlock-all"], ["All looks", "all-cosmetics"], ["Kill within 30 m", "kill=30"]],
}
const AMOUNTS: Array[int] = [1, 10, 100]

var commands: DebugCommands
var allowed: Callable = func() -> bool: return true
var search: LineEdit
var slots: Array[ItemSlot] = []
var amount: int = 1
var enchant: int = 0
var _grid: GridContainer
var _kind: OptionButton
var _foot: Label


func action() -> StringName:
	return ACTION


func keys() -> Array[Key]:
	return [KEY_F3]


func _build() -> Control:
	var panel: WoodPanel = WoodPanel.make(28)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 14)
	panel.add_child(col)
	col.add_child(_words("Debug menu", 34, UiStyle.TITLE))
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 34)
	col.add_child(row)
	row.add_child(_items())
	var right: VBoxContainer = VBoxContainer.new()
	right.custom_minimum_size.x = RIGHT
	right.add_theme_constant_override("separation", 8)
	row.add_child(right)
	for heading: String in BUTTONS:
		right.add_child(_words(heading, 20, UiStyle.CAPTION))
		var flow: HFlowContainer = HFlowContainer.new()
		flow.add_theme_constant_override("h_separation", 8)
		flow.add_theme_constant_override("v_separation", 8)
		for b: Array in BUTTONS[heading]:
			flow.add_child(_button(b[0], commands.run.bind(b[1])))
		right.add_child(flow)
	right.add_child(_words("Enemies and places", 20, UiStyle.CAPTION))
	right.add_child(_chooser("spawn", "Bring"))
	right.add_child(_chooser("tp", "Go there"))
	_foot = _words("Every button is a line of the console (the key left of 1)", 18, UiStyle.TEXT_DIM)
	_foot.custom_minimum_size = Vector2(0, 28)
	_foot.clip_text = true
	col.add_child(_foot)
	return panel


func _ready() -> void:
	super()
	commands.ran.connect(func(line: String, answer: String) -> void: _foot.text = "%s   →   %s" % [line, answer.replace("\n", ", ")])


func _unhandled_input(event: InputEvent) -> void:
	if is_open or allowed.call():
		super(event)


## The items are looked up only when somebody wants to see them.
func _opened() -> void:
	if slots.is_empty():
		_fill()


func _items() -> Control:
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	var top: HBoxContainer = HBoxContainer.new()
	top.add_theme_constant_override("separation", 8)
	col.add_child(top)
	search = LineEdit.new()
	search.placeholder_text = "Search"
	search.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	search.clear_button_enabled = true
	search.add_theme_font_size_override("font_size", 19)
	search.text_changed.connect(func(_t: String) -> void: _sift())
	top.add_child(search)
	_kind = _options()
	_kind.add_item("All")
	_kind.item_selected.connect(func(_i: int) -> void: _sift())
	top.add_child(_kind)
	var many: OptionButton = _options()
	for n: int in AMOUNTS:
		many.add_item("× %d" % n)
	many.item_selected.connect(func(i: int) -> void: amount = AMOUNTS[i])
	top.add_child(many)
	var plus: OptionButton = _options()
	for n: int in ItemDefinition.MAX_ENCHANT + 1:
		plus.add_item("+%d" % n)
	plus.item_selected.connect(func(i: int) -> void: enchant = i)
	top.add_child(plus)
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size = Vector2(COLUMNS * (SIDE + 6.0) + 12.0, 590)
	col.add_child(scroll)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.add_theme_constant_override("h_separation", 6)
	_grid.add_theme_constant_override("v_separation", 6)
	scroll.add_child(_grid)
	return col


func _fill() -> void:
	var kinds: Dictionary[String, bool] = {}
	for id: String in DebugCommands.options("give"):
		var item: ItemDefinition = ItemDefinition.by_id(id)
		if item == null:
			continue
		var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
		slot.custom_minimum_size = Vector2(SIDE, SIDE)
		slot.mouse_filter = Control.MOUSE_FILTER_PASS  # the wheel goes on to the list
		_grid.add_child(slot)
		slot.show_item(item)
		slot.clicked.connect(func(s: ItemSlot) -> void: take(s.item))
		slot.hovered.connect(func(s: ItemSlot, on: bool) -> void:
			if on:
				tip.show_item(s.item, s.get_global_rect(), null, null, false, s.item.id)
			else:
				tip.hide_card())
		slots.append(slot)
		kinds[item.category] = true
	var names: Array = kinds.keys()
	names.sort()
	for k: String in names:
		_kind.add_item(k.capitalize())
		_kind.set_item_metadata(-1, k)


## Shows only what is looked for.
func _sift() -> void:
	var part: String = search.text.strip_edges().to_lower()
	var kind: Variant = _kind.get_selected_metadata()
	for s: ItemSlot in slots:
		s.visible = (kind == null or s.item.category == kind) and (part == "" or s.item.id.contains(part.replace(" ", "_")) or s.item.display_name.to_lower().contains(part))


## Gives a thing as the two choices over the list say.
func take(item: ItemDefinition) -> void:
	commands.run("give=" + item.id + ("+%d" % enchant if enchant > 0 and item.enchantable() else "") + ("*%d" % amount if amount > 1 else ""))


## A list and a button that runs `command` with what is chosen.
func _chooser(command: String, words: String) -> Control:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	var list: OptionButton = _options()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for id: String in DebugCommands.options(command):
		list.add_item(id.capitalize())
		list.set_item_metadata(-1, id)
	row.add_child(list)
	row.add_child(_button(words, func() -> void: commands.run("%s=%s" % [command, list.get_selected_metadata()])))
	return row


func _options() -> OptionButton:
	var o: OptionButton = OptionButton.new()
	UiStyle.button(o, 18)
	o.custom_minimum_size = Vector2(92, 40)
	o.get_popup().max_size.y = 560
	o.get_popup().add_theme_font_size_override("font_size", 18)
	return o


func _button(words: String, do: Callable) -> Button:
	var b: Button = Button.new()
	b.text = "  %s  " % words
	b.custom_minimum_size.y = 40
	UiStyle.button(b, 18)
	b.pressed.connect(do)
	return b


func _words(words: String, px: int, ink: Color) -> Label:
	var l: Label = Label.new()
	l.text = words
	l.add_theme_font_override("font", MapView.map_font())
	UiStyle.label(l, px, ink)
	return l
