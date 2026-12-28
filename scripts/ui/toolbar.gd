class_name Toolbar
extends HBoxContainer
## The action bar: one ItemSlot per ToolBelt slot with its key, click or key to
## use, the one in hand in gold, food with its count. Shows the player's real
## things – the data lives in ToolBelt / Inventory. The HUD has one, the
## backpack another (there `editable`: things are dropped on it).

signal slot_hovered(slot: ItemSlot, on: bool)
signal slot_used(index: int)

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")

var editable: bool = false
var _tools: ToolBelt
var _inventory: Inventory
var _slots: Array[ItemSlot] = []


func _ready() -> void:
	add_theme_constant_override("separation", 6)


func setup(tools: ToolBelt, inventory: Inventory) -> void:
	_tools = tools
	_inventory = inventory
	for i: int in tools.size():
		var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
		slot.index = i
		slot.group = "bar"
		slot.custom_minimum_size = Vector2(70, 70)
		slot.draggable = editable
		slot.ground_alpha = 0.92 if editable else 0.5
		if editable:
			slot.accepts = ToolBelt.accepts
		add_child(slot)
		_slots.append(slot)
		slot.set_key_hint(str((i + 1) % 10))
		slot.clicked.connect(_on_slot_clicked)
		slot.hovered.connect(func(s: ItemSlot, on: bool) -> void: slot_hovered.emit(s, on))
	tools.tool_changed.connect(func(_index: int, _item: ItemDefinition) -> void: _refresh())
	tools.slots_changed.connect(_refresh)
	if inventory != null:
		inventory.changed.connect(func(_id: String, _total: int) -> void: _refresh())
	_refresh()


func slot_view(index: int) -> ItemSlot:
	return _slots[index] if index >= 0 and index < _slots.size() else null


func slot_views() -> Array[ItemSlot]:
	return _slots


func _on_slot_clicked(slot: ItemSlot) -> void:
	if not editable:
		slot_used.emit(slot.index)
	else:
		_tools.select(slot.index)


func _refresh() -> void:
	for i: int in _slots.size():
		var stack: ItemStack = _tools.stack_at(i)
		_slots[i].show_stack(stack)
		if stack != null and stack.item.weapon != null and stack.item.weapon.is_bow():
			_slots[i].show_item(stack.item, _arrows(), stack.enchant)
		_slots[i].set_selected(i == _tools.selected and stack != null)


## A bow shows how many arrows there are for it.
func _arrows() -> int:
	var n: int = 0
	for i: int in _inventory.size():
		var stack: ItemStack = _inventory.get_slot(i)
		n += stack.amount if stack != null and stack.item.arrow != null else 0
	return n
