class_name CraftingWindow
extends GameWindow
## What a crafting station can make: on the left its recipes, on the right the
## chosen one – what it does, what it takes (have / need) and the button. Opens
## at a station with open_at(); E or Esc closes it. On its own key (C) or its menu button it is the Crafting page:
## what he makes with his bare hands anywhere (StationDefinition.HAND). All rules are in Crafting.

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const HEIGHT: float = 736.0
const LIST_WIDTH: float = 430.0
const DETAIL_WIDTH: float = 470.0
## Item category -> filter (the rest are materials). Shown at stations that make several kinds.
const GROUPS: Dictionary[String, String] = {"weapon": "Weapons", "tool": "Weapons", "equipment": "Armour", "food": "Food", "potion": "Potions",
	"build": "Building", "furniture": "Furniture", "light": "Lights", "decoration": "Decor", "station": "Stations"}
## Kind of weapon, material of armour -> the line it belongs to.
const LINES: Dictionary[String, String] = {
	"club": "Clubs", "sword": "Blades", "dagger": "Blades", "spear": "Blades", "bow": "Bows", "wand": "Magic", "staff": "Magic",
	"shield": "Shields", "metal": "Heavy", "leather": "Light", "cloth": "Magic",
}

var crafting: Crafting
var player: Player3D
var station: StationDefinition
var chosen: RecipeDefinition
var count: int = 1
var _rows: Array[RecipeRow] = []
var _group: String = ""
var _remembered: Dictionary[String, String] = {}  # station -> the recipe chosen there last

var _icon: TextureRect
var _title: Label
var _words: Label
var _filters: HBoxContainer
var _scroll: ScrollContainer
var _quiet: Label
var _detail: Control
var _list: VBoxContainer
var _stage: Control
var _picture: TextureRect
var _name: Label
var _kind: Label
var _facts: VBoxContainer
var _story: Label
var _needs: VBoxContainer
var _stepper: HBoxContainer
var _amount: Label
var _less: Button
var _more: Button
var _most: Button
var _make: Button
var _note: Label
var _flash: float = 0.0


func setup(p_crafting: Crafting, p_player: Player3D) -> void:
	crafting = p_crafting
	player = p_player
	crafting.inventory.changed.connect(func(_id: String, _total: int) -> void:
		if is_open:
			_refresh.call_deferred())


func action() -> StringName:
	return &"toggle_crafting"


func keys() -> Array[Key]:
	return [KEY_C]


## The Crafting page.
func toggle() -> void:
	if is_open:
		set_open(false)
	else:
		open_at(load(StationDefinition.HAND) as StationDefinition)


## The station it is open at ("" = none yet).
func station_id() -> String:
	return station.id if station != null else ""


func open_at(def: StationDefinition) -> void:
	station = def
	_group = ""
	if is_open:
		_opened()
	set_open(true)


## Inside, the key that opened it closes it.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(action(), false):
		toggle()
		get_viewport().set_input_as_handled()
	elif is_open and (event.is_action_pressed(InputProvider.INTERACT, false) or event.is_action_pressed(&"ui_cancel")):
		set_open(false)
		get_viewport().set_input_as_handled()


func _opened() -> void:
	_icon.texture = station.icon
	_title.text = station.display_name
	_words.text = station.description
	_fill_filters()
	_fill_list()


# ---------------------------------------------------------------- building

func _build() -> Control:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var left: WoodPanel = WoodPanel.make(28)
	left.add_child(_build_list())
	row.add_child(left)
	var right: WoodPanel = WoodPanel.make(28)
	_detail = _build_detail()
	right.add_child(_detail)
	row.add_child(right)
	return row


func _build_list() -> Control:
	var col: VBoxContainer = _column(8)
	col.custom_minimum_size = Vector2(LIST_WIDTH, HEIGHT)
	var head: HBoxContainer = HBoxContainer.new()
	head.add_theme_constant_override("separation", 16)
	_icon = _texture(Vector2(76, 76))
	head.add_child(_icon)
	var names: VBoxContainer = _column(0)
	names.alignment = BoxContainer.ALIGNMENT_CENTER
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_title = UiStyle.text("", 34, UiStyle.TITLE, true)
	names.add_child(_title)
	_words = UiStyle.text("", 16, UiStyle.TEXT_DIM, true)
	_words.custom_minimum_size.x = LIST_WIDTH - 92.0
	_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	names.add_child(_words)
	head.add_child(names)
	col.add_child(head)
	col.add_child(UiStyle.rule())
	_filters = HBoxContainer.new()
	_filters.add_theme_constant_override("separation", 6)
	col.add_child(_filters)
	_quiet = UiStyle.text("", 20, UiStyle.TEXT_DIM, true)
	col.add_child(_quiet)
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	UiStyle.thin_bar(_scroll.get_v_scroll_bar())
	col.add_child(_scroll)
	_list = _column(4)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(_list)
	return col


func _build_detail() -> Control:
	var col: VBoxContainer = _column(6)
	col.custom_minimum_size = Vector2(DETAIL_WIDTH, HEIGHT)
	_stage = Control.new()
	_stage.custom_minimum_size = Vector2(DETAIL_WIDTH, 164)
	_stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.draw.connect(_draw_stage)
	col.add_child(_stage)
	_picture = _texture(Vector2(136, 136))
	_picture.position = Vector2((DETAIL_WIDTH - 136.0) * 0.5, 12)
	_picture.size = Vector2(136, 136)
	_picture.pivot_offset = Vector2(68, 68)
	_stage.add_child(_picture)
	_name = _centred(UiStyle.text("", 28, UiStyle.TITLE, true))
	col.add_child(_name)
	_kind = _centred(UiStyle.text("", 16, UiStyle.TEXT_DIM, true))
	col.add_child(_kind)
	_facts = _column(1)
	col.add_child(_facts)
	_story = _centred(UiStyle.text("", 17, Color(0.84, 0.77, 0.62), true))
	_story.custom_minimum_size = Vector2(DETAIL_WIDTH, 34)  # wrapped text needs its width to know its height
	_story.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_story.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(_story)
	col.add_child(UiStyle.rule())
	_needs = _column(6)
	_needs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(_needs)
	col.add_child(UiStyle.rule())
	_note = _centred(UiStyle.text("", 16, UiStyle.TEXT_DIM, true))
	col.add_child(_note)
	var foot: HBoxContainer = HBoxContainer.new()
	foot.add_theme_constant_override("separation", 10)
	foot.custom_minimum_size.y = 52
	col.add_child(foot)
	_stepper = HBoxContainer.new()
	_stepper.add_theme_constant_override("separation", 6)
	foot.add_child(_stepper)
	_less = _button("–", 46, _step.bind(-1))
	_stepper.add_child(_less)
	_amount = _centred(UiStyle.text("1", 24, UiStyle.TEXT, true))
	_amount.custom_minimum_size.x = 46
	_amount.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_stepper.add_child(_amount)
	_more = _button("+", 46, _step.bind(1))
	_stepper.add_child(_more)
	_most = _button("Max", 62, _step.bind(999))
	_stepper.add_child(_most)
	_make = _button("", 0, make)
	_make.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	UiStyle.button(_make, 23)
	_make.add_theme_font_override("font", MapView.map_font())
	_make.add_theme_stylebox_override("normal", UiStyle.box(Color(0.42, 0.29, 0.11, 0.95), Color(UiStyle.SELECTED_BORDER, 0.55), 1, 8))
	_make.add_theme_stylebox_override("hover", UiStyle.box(Color(0.54, 0.37, 0.14, 0.98), Color(UiStyle.SELECTED_BORDER, 0.85), 1, 8))
	_make.add_theme_stylebox_override("pressed", UiStyle.box(Color(0.34, 0.23, 0.09, 0.98), Color(UiStyle.SELECTED_BORDER, 0.85), 1, 8))
	foot.add_child(_make)
	return col


func _column(gap: int) -> VBoxContainer:
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", gap)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return col


func _centred(l: Label) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


func _texture(side: Vector2) -> TextureRect:
	var t: TextureRect = TextureRect.new()
	t.custom_minimum_size = side
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


func _button(words: String, width: float, pressed: Callable) -> Button:
	var b: Button = Button.new()
	b.text = words
	b.custom_minimum_size = Vector2(width, 50)
	UiStyle.button(b, 20)
	b.pressed.connect(pressed)
	return b


## Light behind the picture; a ring of it runs out when something is made.
func _draw_stage() -> void:
	if chosen == null:
		return
	var c: Vector2 = Vector2(DETAIL_WIDTH * 0.5, 80)
	var rare: Color = UiStyle.RARITY[chosen.result.rarity] if chosen.result.rarity > 0 else Color(0.95, 0.72, 0.4)
	for k: int in 12:
		_stage.draw_circle(c, 118.0 - k * 9.0, Color(rare, 0.013 + 0.03 * _flash), true, -1.0, true)
	if _flash > 0.0:
		_stage.draw_arc(c, 62.0 + 58.0 * (1.0 - _flash), 0, TAU, 64, Color(UiStyle.SELECTED_BORDER, 0.8 * _flash), 2.5, true)


# ---------------------------------------------------------------- showing

func _fill_filters() -> void:
	for n: Node in _filters.get_children():
		_filters.remove_child(n)
		n.queue_free()
	var kinds: PackedStringArray = []
	for r: RecipeDefinition in crafting.at_station(station.id):
		if not kinds.has(_group_of(r)):
			kinds.append(_group_of(r))
	_filters.visible = kinds.size() > 1
	if kinds.size() < 2:
		return
	var only: ButtonGroup = ButtonGroup.new()
	for g: String in PackedStringArray(["All"]) + kinds:
		var b: Button = _button("  %s  " % g, 0, _set_group.bind("" if g == "All" else g))
		UiStyle.button(b, 16)
		b.custom_minimum_size.y = 34
		b.toggle_mode = true
		b.button_group = only
		b.button_pressed = g == "All"
		_filters.add_child(b)


func _group_of(r: RecipeDefinition) -> String:
	if r.result.weapon != null and station.fine_filters:
		return LINES.get(r.result.weapon.kind, "Blades")
	if r.result.equipment != null:
		return LINES.get("shield" if r.result.equipment.slot == "shield" else r.result.equipment.material, "Gear")
	return GROUPS.get(r.result.category, "Materials")


func _set_group(group: String) -> void:
	_group = group
	_fill_list()


func _fill_list() -> void:
	for row: RecipeRow in _rows:
		_list.remove_child(row)
		row.queue_free()
	_rows.clear()
	var known: Array[RecipeDefinition] = crafting.at_station(station.id)
	for r: RecipeDefinition in known:
		if _group != "" and _group_of(r) != _group:
			continue
		var row: RecipeRow = RecipeRow.new()
		row.setup(r)
		if known.any(func(o: RecipeDefinition) -> bool: return o != r and o.result == r.result):
			row.note = "from %s" % (r.ingredients.keys()[0] as ItemDefinition).display_name
		row.chosen.connect(func(which: RecipeRow) -> void: choose(which.recipe))
		_list.add_child(row)
		_rows.append(row)
	_scroll.scroll_vertical = 0
	_quiet.text = station.quiet if known.is_empty() else ""
	_quiet.visible = known.is_empty()
	(_detail.get_parent() as Control).visible = not known.is_empty()
	if known.is_empty():
		chosen = null
		_make.disabled = true
		_clear(_needs)
		return
	var first: RecipeDefinition = _rows[0].recipe
	for row: RecipeRow in _rows:
		if row.recipe.id == _remembered.get(station.id, ""):
			first = row.recipe
	choose(first)


func choose(r: RecipeDefinition) -> void:
	chosen = r
	count = 1
	_flash = 0.0
	_remembered[station.id] = r.id
	_refresh()


func _refresh() -> void:
	if chosen == null or station == null:
		return
	for row: RecipeRow in _rows:
		row.show_times(crafting.times(row.recipe))
		row.set_selected(row.recipe == chosen)
	var item: ItemDefinition = chosen.result
	_picture.texture = item.icon
	_stage.queue_redraw()
	_name.text = item.display_name + ("  ×%d" % chosen.amount if chosen.amount > 1 else "")
	_name.add_theme_color_override("font_color", UiStyle.RARITY[item.rarity])
	var owned: int = player.inventory.get_amount(item.id)
	_kind.text = ItemFacts.kind(item) + ("   ·   %d in the backpack" % owned if owned > 0 else "")
	_clear(_facts)
	for l: Array in ItemFacts.of(item, player.tools.selected_item()):
		_facts.add_child(_centred(UiStyle.text(l[0], 18, l[1])))
	_story.text = item.description
	var can: int = crafting.times(chosen)
	count = clampi(count, 1, maxi(can, 1))
	_clear(_needs)
	for need: ItemDefinition in chosen.ingredients:
		_needs.add_child(_need_row(need, chosen.ingredients[need] * count))
	var room: bool = crafting.has_room(chosen, count)
	_stepper.visible = item.max_stack > 1
	_amount.text = str(count)
	_less.disabled = count <= 1
	_more.disabled = count >= can
	_most.disabled = count >= can
	_make.text = station.verb + (" ×%d" % (count * chosen.amount) if count * chosen.amount > 1 else "")
	_make.disabled = can < count or not room
	_note.text = "Some materials are missing" if can < count else "No room in the backpack" if not room else ""
	_note.visible = _note.text != ""


## Picture, name, and have / need.
func _need_row(item: ItemDefinition, need: int) -> Control:
	var have: int = crafting.have(item)
	var enough: bool = have >= need
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
	slot.group = "need"
	slot.custom_minimum_size = Vector2(52, 52)
	slot.hovered.connect(_on_hovered)
	row.add_child(slot)
	slot.show_item(item)
	slot.modulate.a = 1.0 if enough else 0.6
	var name_label: Label = UiStyle.text(item.display_name, 20, UiStyle.RARITY[item.rarity] if enough else UiStyle.TEXT_DIM, true)
	var words: VBoxContainer = VBoxContainer.new()
	words.add_theme_constant_override("separation", -2)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.add_child(name_label)
	var where: String = ItemSources.of(item) if not enough else ""
	if where != "":
		words.add_child(UiStyle.text(where, 15, UiStyle.CAPTION))
	row.add_child(words)
	row.add_child(UiStyle.text(str(have), 21, UiStyle.GOOD if enough else UiStyle.BAD))
	row.add_child(UiStyle.text("/  %d" % need, 21, UiStyle.TEXT_DIM))
	return row


func _clear(box: Container) -> void:
	tip.hide_card()
	for n: Node in box.get_children():
		box.remove_child(n)
		n.queue_free()


func _on_hovered(slot: ItemSlot, on: bool) -> void:
	if on and slot.item != null:
		tip.show_item(slot.item, slot.get_global_rect())
	else:
		tip.hide_card()


# ---------------------------------------------------------------- doing

func _step(by: int) -> void:
	if chosen == null:
		return
	count = clampi(count + by, 1, maxi(crafting.times(chosen), 1))
	_refresh()


func make() -> void:
	if chosen == null or not crafting.craft(chosen, count):
		return
	count = 1
	_refresh()
	_picture.scale = Vector2.ONE * 1.22
	var tw: Tween = create_tween().set_parallel()
	tw.tween_property(_picture, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_method(func(f: float) -> void:
		_flash = f
		_stage.queue_redraw(), 1.0, 0.0, 0.55)
