class_name Toolbar
extends HBoxContainer
## Bottom-centre hotbar: one ItemSlot per ToolBelt slot, key hints 1..N,
## click to select, highlight follows ToolBelt.tool_changed. Shows the
## player's real tools – the data lives in ToolBelt / Inventory.

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")

var _tools: ToolBelt
var _inventory: Inventory
var _slots: Array[ItemSlot] = []


func _ready() -> void:
	add_theme_constant_override("separation", 10)


func setup(tools: ToolBelt, inventory: Inventory) -> void:
	_tools = tools
	_inventory = inventory
	for i: int in tools.slots.size():
		var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
		slot.index = i
		add_child(slot)
		_slots.append(slot)
		slot.show_item(tools.slots[i])
		slot.set_key_hint(str(i + 1))
		slot.clicked.connect(_on_slot_clicked)
	tools.tool_changed.connect(func(_index: int, _item: ItemDefinition) -> void: _refresh())
	if inventory != null:
		inventory.changed.connect(func(_id: String, _total: int) -> void: _refresh())
	_refresh()


func slot_view(index: int) -> ItemSlot:
	return _slots[index] if index >= 0 and index < _slots.size() else null


func _on_slot_clicked(slot: ItemSlot) -> void:
	_tools.select(slot.index)


func _refresh() -> void:
	for i: int in _slots.size():
		_slots[i].set_selected(i == _tools.selected)
		_slots[i].set_available(_tools.is_available(i))
