class_name StorageWindow
extends GameWindow
## A storage chest and the backpack side by side: left the open chest in 3D (its lid lifts) with its name, which the player can
## change, and what lies in it; right the backpack by kind, a gold mark at what the chest holds already. Things are dragged
## between them, Shift + click or a right click sends a stack across. Opens at a chest with open_at(); E or Esc closes it.
## What moves how is Inventory.hand_over().

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const MODEL: String = "res://assets/source_models/chests/wooden_chest.gltf"
const W: float = 1640.0
const H: float = 940.0
const PAD: float = 36.0
## The chest's half, and the backpack's.
const BOX: Rect2 = Rect2(36, 84, 700, 820)
const BAG_X: float = 772.0
const BAG_W: float = 832.0
const CHEST_COLUMNS: int = 8
const BAG_COLUMNS: int = 10
const SIDE: float = 74.0
const GAP: float = 10.2
## The backpack's groups, in order, and the kinds of items in each; anything else is a material.
const GROUPS: PackedStringArray = ["Materials", "Food & potions", "Gear", "For the home"]
const KIND_OF: Dictionary[String, String] = {"weapon": "Gear", "tool": "Gear", "equipment": "Gear", "ammo": "Gear", "food": "Food & potions", "potion": "Food & potions",
	"station": "For the home", "furniture": "For the home", "light": "For the home", "decoration": "For the home", "build": "For the home"}
const NAME_LENGTH: int = 22

var player: Player3D
## What is in the open chest.
var store: Inventory

var _def: BuildPieceDefinition
var _rec: Dictionary = {}  # the chest as BaseBuilder knows it: "title" = the name the player gave it
var _page: BookPage
var _box: BookPage
var _stage: LiveStage
var _lid: Node3D
var _front: BookPage
var _edit: LineEdit
var _chest: Array[ItemSlot] = []
var _bag: Array[ItemSlot] = []
var _heads: Array[Array] = []  # [heading, its y] of the backpack


func setup(p_player: Player3D) -> void:
	player = p_player
	for i: int in player.inventory.size():
		_bag.append(_slot("bag", i))
	player.inventory.slot_changed.connect(func(_i: int) -> void:
		if is_open:
			_refresh())


func open_at(def: BuildPieceDefinition, content: Inventory, rec: Dictionary = {}) -> void:
	if store != null and is_instance_valid(store) and store.slot_changed.is_connected(_on_store_changed):
		store.slot_changed.disconnect(_on_store_changed)
	store = content
	store.slot_changed.connect(_on_store_changed)
	_def = def
	_rec = rec
	set_open(true)


func chest_slot(index: int) -> ItemSlot:
	return _chest[index]


func bag_slot(index: int) -> ItemSlot:
	return _bag[index]


## What the chest is called: the player's name for it, or what it is.
func title() -> String:
	return str(_rec.get("title", _def.item.display_name)) if _def != null else ""


func rename(words: String) -> void:
	words = words.strip_edges().left(NAME_LENGTH)
	if words == "" or words == _def.item.display_name:
		_rec.erase("title")
	else:
		_rec["title"] = words
	_edit.visible = false
	_front.queue_redraw()
	player.world.base.changed.emit()  # a journey keeps it


func _on_store_changed(_index: int) -> void:
	if is_open:
		_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if is_open and (event.is_action_pressed(InputProvider.INTERACT, false) or event.is_action_pressed(&"ui_cancel")):
		set_open(false)
		get_viewport().set_input_as_handled()


func _opened() -> void:
	while _chest.size() < store.size():
		_chest.append(_slot("chest", _chest.size()))
	_edit.visible = false
	var chest: Node3D = (load(MODEL) as PackedScene).instantiate()
	_lid = chest.find_child("Lid*", true, false) as Node3D
	_lid.rotation_degrees.x = -78.0  # measured open, so that the lid has room
	_stage.show_thing(chest, Vector3(24, 20, 0), 0.92)
	_stage.wake(1.2)
	_lid.rotation_degrees.x = -4.0
	create_tween().tween_property(_lid, "rotation_degrees:x", -78.0, 0.65).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(0.12)
	_refresh()


func set_open(open: bool) -> void:
	super(open)
	if not open and _stage != null:
		_stage.clear()
		_lid = null


# ---------------------------------------------------------------- building

func _build() -> Control:
	var panel: WoodPanel = WoodPanel.make(0)
	panel.custom_minimum_size = Vector2(W, H)
	_page = BookPage.new()
	_page._brush = _paint_page
	_page.custom_minimum_size = Vector2(W, H)
	panel.add_child(_page)
	_box = _page.leaf(BOX, _paint_box)
	_stage = LiveStage.new()
	_stage.still = true
	_stage.position = BOX.position + Vector2(230, 30)
	_stage.size = Vector2(460, 400)
	_page.add_child(_stage)
	_front = _page.leaf(BOX, _paint_front)
	_front.mouse_filter = Control.MOUSE_FILTER_STOP
	_edit = LineEdit.new()
	_edit.position = BOX.position + Vector2(22, 20)
	_edit.size = Vector2(400, 52)
	_edit.max_length = NAME_LENGTH
	_edit.add_theme_font_override("font", MapView.map_font())
	_edit.add_theme_font_size_override("font_size", 32)
	_edit.add_theme_color_override("font_color", UiStyle.TITLE)
	for state: String in ["normal", "focus"]:
		_edit.add_theme_stylebox_override(state, UiStyle.box(Color(0.05, 0.04, 0.03, 0.9), Color(UiStyle.SELECTED_BORDER, 0.6), 1, 6))
	_edit.visible = false
	_edit.text_submitted.connect(rename)
	_edit.focus_exited.connect(func() -> void:
		if _edit.visible and is_open:
			rename(_edit.text))
	_edit.gui_input.connect(func(e: InputEvent) -> void:
		if e.is_action_pressed(&"ui_cancel"):  # Esc leaves the name as it was, not the window
			_edit.visible = false
			_edit.accept_event())
	_page.add_child(_edit)
	return panel


func _slot(group: String, index: int) -> ItemSlot:
	var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
	slot.group = group
	slot.index = index
	slot.draggable = true
	slot.custom_minimum_size = Vector2.ZERO
	slot.accepts = func(_item: ItemDefinition) -> bool: return true
	slot.hovered.connect(_on_hovered)
	slot.dropped.connect(_on_dropped)
	slot.clicked.connect(func(s: ItemSlot) -> void:
		if Input.is_key_pressed(KEY_SHIFT):
			send(s))
	slot.right_clicked.connect(send)
	_page.add_child(slot)
	return slot


func _start_naming() -> void:
	_edit.text = title()
	_edit.visible = true
	_edit.grab_focus()
	_edit.select_all()


# ---------------------------------------------------------------- showing and moving

func _refresh() -> void:
	var rows: int = ceili(float(store.size()) / CHEST_COLUMNS)
	var left: float = BOX.position.x + (BOX.size.x - CHEST_COLUMNS * SIDE - (CHEST_COLUMNS - 1) * GAP) * 0.5
	for s: ItemSlot in _chest:
		s.visible = s.index < store.size()
		if s.visible:
			s.show_stack(store.get_slot(s.index))
			_put(s, Vector2(left + s.index % CHEST_COLUMNS * (SIDE + GAP), BOX.end.y - 92 - (rows - s.index / CHEST_COLUMNS) * (SIDE + GAP)), SIDE)
	_lay_bag()
	for p: BookPage in [_page, _box, _front]:
		p.queue_redraw()


func _put(s: ItemSlot, at: Vector2, side: float) -> void:
	s.position = at
	s.size = Vector2(side, side)


## The backpack by kind: each group's things in the order they lie, its last row filled up with empty places, the other empty
## places after them. Many rows make the slots smaller.
func _lay_bag() -> void:
	var groups: Dictionary[String, Array] = {}
	var empty: Array[int] = []
	for i: int in player.inventory.size():
		var stack: ItemStack = player.inventory.get_slot(i)
		_bag[i].show_stack(stack)
		_bag[i].set_marked(belongs(stack))
		if stack == null:
			empty.append(i)
		else:
			groups.get_or_add(KIND_OF.get(stack.item.category, GROUPS[0]), []).append(i)
	var parts: Array[Array] = []  # [heading, slots]
	for g: String in GROUPS:
		if groups.has(g):
			while groups[g].size() % BAG_COLUMNS > 0 and not empty.is_empty():
				groups[g].append(empty.pop_front())
			parts.append([g, groups[g]])
	if not empty.is_empty():
		parts.append(["Empty", empty])
	var rows: int = 0
	for part: Array in parts:
		rows += ceili(float(part[1].size()) / BAG_COLUMNS)
	var side: float = minf(SIDE, (H - 118.0 - 146.0 - parts.size() * 34.0) / maxf(rows, 1.0) - GAP)
	var step: float = (BAG_W - side) / (BAG_COLUMNS - 1)
	var y: float = 158.0
	_heads.clear()
	for part: Array in parts:
		_heads.append([part[0], y])
		var slots: Array = part[1]
		for k: int in slots.size():
			_put(_bag[slots[k]], Vector2(BAG_X + k % BAG_COLUMNS * step, y + 12 + k / BAG_COLUMNS * (side + GAP)), side)
		y += 34.0 + ceili(float(slots.size()) / BAG_COLUMNS) * (side + GAP)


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


## A thing of the backpack that the chest has some of already.
func belongs(stack: ItemStack) -> bool:
	return stack != null and stack.item.weapon == null and store.has(stack.item.id)


func _store_same() -> void:
	for i: int in player.inventory.size():
		if belongs(player.inventory.get_slot(i)):
			player.inventory.hand_over(i, store)


func _on_hovered(slot: ItemSlot, on: bool) -> void:
	if not on or slot.item == null or get_viewport().gui_is_dragging():
		tip.hide_card()
		return
	var stack: ItemStack = _of(slot).get_slot(slot.index)
	tip.show_item(slot.item, slot.get_global_rect(), player.equipment, player.tools, false, "Shift + click – send it across", stack.enchant if stack != null else 0)


# ---------------------------------------------------------------- painting

func _paint_page(p: BookPage) -> void:
	if store == null or player == null:
		return
	p.say("Storage", Vector2(PAD, 62), 42, UiStyle.TITLE, true)
	p.say("E / Esc – close", Vector2(W - PAD, 56), 15, UiStyle.TEXT_DIM, false, 2)
	p.say("Backpack", Vector2(BAG_X, 118), 32, UiStyle.TITLE, true)
	p.button(Rect2(BAG_X + 150, 92, 78, 32), "Sort", func() -> void: player.inventory.sort())
	var all: int = player.inventory.size()
	var taken: int = all - player.inventory.free_slots()
	p.say("%d of %d" % [taken, all], Vector2(W - PAD, 106), 15, UiStyle.TEXT, false, 2)
	p.bar(Rect2(W - PAD - 120, 116, 120, 6), float(taken) / all)
	for head: Array in _heads:
		var w: float = p.say((head[0] as String).to_upper(), Vector2(BAG_X, head[1]), 13, UiStyle.TEXT_DIM)
		p.draw_line(Vector2(BAG_X + w + 14, head[1] - 5), Vector2(BAG_X + BAG_W, head[1] - 5), UiStyle.RULE, 1.0)
	var same: int = 0
	for i: int in all:
		same += int(belongs(player.inventory.get_slot(i)))
	p.pip(Vector2(BAG_X + 10, H - 104), 7, true)
	p.say("already in the chest", Vector2(BAG_X + 28, H - 98), 16, UiStyle.TEXT_DIM)
	p.say("Drag, or Shift + click", Vector2(W - PAD, H - 98), 16, UiStyle.TEXT_DIM, false, 2)
	p.button(Rect2(BAG_X, H - 84, BAG_W, 48), "Store what belongs here" + ("  ·  %d %s" % [same, "thing" if same == 1 else "things"] if same > 0 else ""), _store_same, same > 0)


func _paint_box(p: BookPage) -> void:
	var r: Rect2 = Rect2(Vector2.ZERO, BOX.size)
	p.draw_rect(r, BookPage.INK_DARK)
	p.photo(BookPage.soft("homestead"), r, Color(0.6, 0.54, 0.46))
	p.shade(Rect2(0, 270, r.size.x, 190), Color(BookPage.INK_DARK, 0.0), Color(BookPage.INK_DARK, 0.97))
	p.draw_rect(Rect2(0, 460, r.size.x, r.size.y - 460), Color(BookPage.INK_DARK, 0.97))
	p.glow(Vector2(460, 230), 300, Color(1.0, 0.78, 0.45, 0.5))
	p.draw_set_transform(Vector2(460, 392), 0.0, Vector2(1.0, 0.18))
	p.glow(Vector2.ZERO, 270, Color(0, 0, 0, 0.95))
	p.draw_set_transform(Vector2.ZERO)


func _paint_front(p: BookPage) -> void:
	if store == null:
		return
	var foot: float = BOX.size.y - 92 - ceili(float(store.size()) / CHEST_COLUMNS) * (SIDE + GAP)
	if not _edit.visible:
		p.say(title(), Vector2(28, 58), 36, UiStyle.TITLE, true)
	p.say(_def.item.display_name if _rec.has("title") else "Give it a name, and you will know what is inside", Vector2(28, 86), 16, UiStyle.TEXT_DIM)
	var r: Rect2 = Rect2(22, 98, 74, 28)
	p.say("Rename", Vector2(28, 118), 15, UiStyle.TITLE if p.over(r) else UiStyle.SELECTED_BORDER)
	p.spot(r, _start_naming)
	var taken: int = store.size() - store.free_slots()
	p.say("%d of %d" % [taken, store.size()], Vector2(28, foot - 34), 24, UiStyle.TITLE, true)
	p.bar(Rect2(28, foot - 22, 200, 7), float(taken) / store.size())
	p.button(Rect2(24, BOX.size.y - 68, 316, 48), "Take all", _take_all)
	p.button(Rect2(360, BOX.size.y - 68, 316, 48), "Sort", func() -> void: store.sort())
	p.draw_rect(Rect2(Vector2.ZERO, BOX.size), Color(0.95, 0.84, 0.6, 0.22), false, 1.0)
