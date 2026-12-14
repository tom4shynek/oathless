class_name BuildPanel
extends PanelContainer
## Building-mode HUD above the toolbar: "BUILDING MODE", the building pieces
## the player owns (icon + count, click or Q to pick), the selected piece,
## controls, and the last feedback message. Listens to the Builder and the
## Inventory; never stores items itself.

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const FEEDBACK_TIME: float = 2.6

var _builder: Builder
var _inventory: Inventory
var _slots: Array[ItemSlot] = []
var _items: Array[ItemDefinition] = []
var _feedback_tween: Tween

var _selected_label: Label
var _row: HBoxContainer
var _empty_label: Label
var _feedback: Label


func setup(builder: Builder, inventory: Inventory) -> void:
	_builder = builder
	_inventory = inventory
	builder.mode_changed.connect(func(on: bool) -> void:
		visible = on
		_rebuild())
	builder.selection_changed.connect(func(_item: ItemDefinition) -> void: _refresh())
	builder.feedback.connect(show_feedback)
	inventory.changed.connect(func(_id: String, _total: int) -> void:
		if visible:
			_rebuild())
	visible = builder.active
	_rebuild()


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.panel())
	mouse_filter = Control.MOUSE_FILTER_STOP
	var box: VBoxContainer = VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	add_child(box)
	var header: HBoxContainer = HBoxContainer.new()
	header.add_theme_constant_override("separation", 18)
	box.add_child(header)
	var title: Label = Label.new()
	title.text = "BUILDING MODE"
	UiStyle.label(title, 20, UiStyle.SELECTED_BORDER)
	header.add_child(title)
	_selected_label = Label.new()
	_selected_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	UiStyle.label(_selected_label, 20)
	header.add_child(_selected_label)
	_row = HBoxContainer.new()
	_row.add_theme_constant_override("separation", 8)
	_row.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_child(_row)
	_empty_label = Label.new()
	_empty_label.text = "No building pieces – craft them at a Crafting Table (E)"
	UiStyle.label(_empty_label, 18, UiStyle.TEXT_DIM)
	box.add_child(_empty_label)
	var keys: Label = Label.new()
	keys.text = "LMB place     RMB pick up     R rotate     Q next piece     Esc cancel"
	keys.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	UiStyle.label(keys, 16, UiStyle.TEXT_DIM)
	box.add_child(keys)
	_feedback = Label.new()
	_feedback.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	UiStyle.label(_feedback, 18)
	box.add_child(_feedback)


func show_feedback(message: String, good: bool) -> void:
	_feedback.text = message
	_feedback.add_theme_color_override("font_color", UiStyle.GOOD if good else UiStyle.BAD)
	_feedback.modulate.a = 1.0
	if _feedback_tween != null:
		_feedback_tween.kill()
	_feedback_tween = create_tween()
	_feedback_tween.tween_interval(FEEDBACK_TIME)
	_feedback_tween.tween_property(_feedback, "modulate:a", 0.0, 0.6)


func feedback_text() -> String:
	return _feedback.text


func slot_view(index: int) -> ItemSlot:
	return _slots[index] if index >= 0 and index < _slots.size() else null


func _rebuild() -> void:
	if _builder == null:
		return
	_items = _builder.available_items()
	for slot: ItemSlot in _slots:
		slot.queue_free()
	_slots.clear()
	for i: int in _items.size():
		var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
		slot.index = i
		slot.custom_minimum_size = Vector2(64, 64)
		_row.add_child(slot)
		slot.show_item(_items[i], _inventory.get_amount(_items[i].id))
		slot.clicked.connect(func(s: ItemSlot) -> void: _builder.select(_items[s.index]))
		_slots.append(slot)
	_refresh()


func _refresh() -> void:
	for i: int in _slots.size():
		_slots[i].set_selected(_items[i] == _builder.selected)
	_empty_label.visible = _items.is_empty()
	var item: ItemDefinition = _builder.selected
	_selected_label.text = "%s  ×%d" % [item.display_name, _inventory.get_amount(item.id)] if item != null \
		else ("Pick a piece" if not _items.is_empty() else "")
