class_name StorageWindow
extends GameWindow
## A storage chest and the backpack side by side: things are dragged between them, Shift + click or a right click
## sends a stack across. Opens at a chest with open_at(); E or Esc closes it. What moves how is Inventory.hand_over().

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const CHEST_COLUMNS: int = 6
const BAG_COLUMNS: int = 10
const SIDE: float = 74.0

var player: Player3D
## What is in the open chest.
var store: Inventory
var _title: Label
var _icon: TextureRect
var _free: Label
var _bag_free: Label
var _chest_grid: GridContainer
var _bag_grid: GridContainer
var _chest: Array[ItemSlot] = []
var _bag: Array[ItemSlot] = []


func setup(p_player: Player3D) -> void:
	player = p_player
	for i: int in player.inventory.size():
		_bag.append(_slot("bag", i, _bag_grid))
	player.inventory.slot_changed.connect(func(_i: int) -> void:
		if is_open:
			_refresh())


func open_at(def: BuildPieceDefinition, content: Inventory) -> void:
	if store != null and is_instance_valid(store) and store.slot_changed.is_connected(_on_store_changed):
		store.slot_changed.disconnect(_on_store_changed)
	store = content
	store.slot_changed.connect(_on_store_changed)
	_title.text = def.item.display_name
	_icon.texture = def.item.icon
	set_open(true)


func chest_slot(index: int) -> ItemSlot:
	return _chest[index]


func bag_slot(index: int) -> ItemSlot:
	return _bag[index]


func _on_store_changed(_index: int) -> void:
	if is_open:
		_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if is_open and (event.is_action_pressed(InputProvider.INTERACT, false) or event.is_action_pressed(&"ui_cancel")):
		set_open(false)
		get_viewport().set_input_as_handled()


func _opened() -> void:
	while _chest.size() < store.size():
		_chest.append(_slot("chest", _chest.size(), _chest_grid))
	for s: ItemSlot in _chest:
		s.visible = s.index < store.size()
	_refresh()


# ---------------------------------------------------------------- building

func _build() -> Control:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_icon = TextureRect.new()
	_icon.custom_minimum_size = Vector2(56, 56)
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_title = UiStyle.text("", 32, UiStyle.TITLE, true)
	_free = UiStyle.text("", 17, UiStyle.TEXT_DIM, true)
	_chest_grid = _grid(CHEST_COLUMNS)
	row.add_child(_side([_icon], _title, _free, [["Take all", _take_all], ["Sort", func() -> void: store.sort()]], _chest_grid))
	_bag_free = UiStyle.text("", 17, UiStyle.TEXT_DIM, true)
	_bag_grid = _grid(BAG_COLUMNS)
	row.add_child(_side([], UiStyle.text("Backpack", 32, UiStyle.TITLE, true), _bag_free,
		[["Store what's there already", _store_same], ["Sort", func() -> void: player.inventory.sort()]], _bag_grid))
	return row


func _grid(columns: int) -> GridContainer:
	var g: GridContainer = GridContainer.new()
	g.columns = columns
	g.add_theme_constant_override("h_separation", 6)
	g.add_theme_constant_override("v_separation", 6)
	return g


## One panel: a head with its picture, name, count and buttons, the slots, a line of help.
func _side(pictures: Array, title: Label, free: Label, buttons: Array, grid: GridContainer) -> Control:
	var panel: WoodPanel = WoodPanel.make(28)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	panel.add_child(col)
	var head: HBoxContainer = HBoxContainer.new()
	head.add_theme_constant_override("separation", 10)
	head.custom_minimum_size.y = 66
	col.add_child(head)
	for p: Control in pictures:
		head.add_child(p)
	var names: VBoxContainer = VBoxContainer.new()
	names.add_theme_constant_override("separation", 0)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	names.add_child(title)
	names.add_child(free)
	head.add_child(names)
	for b: Array in buttons:
		var button: Button = Button.new()
		button.text = "  %s  " % b[0]
		UiStyle.button(button, 16)
		button.custom_minimum_size.y = 36
		button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		button.pressed.connect(b[1])
		head.add_child(button)
	col.add_child(UiStyle.rule())
	col.add_child(grid)
	col.add_child(UiStyle.rule())
	var help: Label = UiStyle.text("Drag, or Shift + click", 15, UiStyle.TEXT_DIM)
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(help)
	return panel


func _slot(group: String, index: int, grid: GridContainer) -> ItemSlot:
	var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
	slot.group = group
	slot.index = index
	slot.draggable = true
	slot.custom_minimum_size = Vector2(SIDE, SIDE)
	slot.accepts = func(_item: ItemDefinition) -> bool: return true
	slot.hovered.connect(_on_hovered)
	slot.dropped.connect(_on_dropped)
	slot.clicked.connect(func(s: ItemSlot) -> void:
		if Input.is_key_pressed(KEY_SHIFT):
			send(s))
	slot.right_clicked.connect(send)
	grid.add_child(slot)
	return slot


# ---------------------------------------------------------------- showing and moving

func _refresh() -> void:
	for s: ItemSlot in _chest:
		s.show_stack(store.get_slot(s.index))
	for s: ItemSlot in _bag:
		s.show_stack(player.inventory.get_slot(s.index))
	_free.text = "%d of %d places taken" % [store.size() - store.free_slots(), store.size()]
	_bag_free.text = "%d of %d places taken" % [player.inventory.size() - player.inventory.free_slots(), player.inventory.size()]


func _of(slot: ItemSlot) -> Inventory:
	return store if slot.group == "chest" else player.inventory


## The stack goes to the other side, wherever there is room.
func send(slot: ItemSlot) -> void:
	tip.hide_card()
	var from: Inventory = _of(slot)
	from.hand_over(slot.index, player.inventory if from == store else store)


func _on_dropped(from: ItemSlot, to: ItemSlot) -> void:
	tip.hide_card()
	if from.group == to.group:
		_of(from).move(from.index, to.index)
	else:
		_of(from).hand_over(from.index, _of(to), to.index)
	to.pop()


func _take_all() -> void:
	for i: int in store.size():
		store.hand_over(i, player.inventory)


## Everything in the backpack that the chest has some of already.
func _store_same() -> void:
	for i: int in player.inventory.size():
		var stack: ItemStack = player.inventory.get_slot(i)
		if stack != null and stack.item.weapon == null and store.has(stack.item.id):
			player.inventory.hand_over(i, store)


func _on_hovered(slot: ItemSlot, on: bool) -> void:
	if not on or slot.item == null or get_viewport().gui_is_dragging():
		tip.hide_card()
		return
	var stack: ItemStack = _of(slot).get_slot(slot.index)
	tip.show_item(slot.item, slot.get_global_rect(), player.equipment, player.tools, false, "Shift + click – send it across", stack.enchant if stack != null else 0)
