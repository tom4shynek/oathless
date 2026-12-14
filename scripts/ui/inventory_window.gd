class_name InventoryWindow
extends Control
## Centered inventory window: a grid with one ItemSlot per Inventory slot.
## Pure view – it only reads the Inventory and redraws on its signals.
## The world keeps running while it is open (survival: no safe pause).

signal toggled(open: bool)

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")

@export var columns: int = 6

var _inventory: Inventory
var _slots: Array[ItemSlot] = []

@onready var _panel: PanelContainer = %Panel
@onready var _title: Label = %Title
@onready var _hint: Label = %Hint
@onready var _grid: GridContainer = %Grid


func _ready() -> void:
	visible = false
	_panel.add_theme_stylebox_override("panel", UiStyle.panel())
	UiStyle.label(_title, 30)
	UiStyle.label(_hint, 16, UiStyle.TEXT_DIM)
	_grid.columns = columns


func setup(inventory: Inventory) -> void:
	_inventory = inventory
	for i: int in inventory.size():
		var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
		slot.index = i
		_grid.add_child(slot)
		_slots.append(slot)
		slot.show_stack(inventory.get_slot(i))
	inventory.slot_changed.connect(_on_slot_changed)


func is_open() -> bool:
	return visible


func toggle() -> void:
	set_open(not visible)


func set_open(open: bool) -> void:
	if open == visible:
		return
	visible = open
	toggled.emit(open)


## Slot view at `index` (tests).
func slot_view(index: int) -> ItemSlot:
	return _slots[index] if index >= 0 and index < _slots.size() else null


func _on_slot_changed(index: int) -> void:
	if index < _slots.size():
		_slots[index].show_stack(_inventory.get_slot(index))
