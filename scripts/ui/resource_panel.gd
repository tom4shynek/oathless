class_name ResourcePanel
extends HBoxContainer
## Under the minimap: how much wood, stone and coin (category "resource") the
## player carries. Everything else is in the backpack; what comes in is
## announced by the LootFeed. `always_show` items are listed from the start.

@export var always_show: Array[ItemDefinition] = []

const ICON_SIZE: float = 34.0

var _rows: Dictionary[String, Label] = {}


func setup(inventory: Inventory) -> void:
	add_theme_constant_override("separation", 14)
	alignment = BoxContainer.ALIGNMENT_CENTER
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for item: ItemDefinition in always_show:
		_ensure_row(item)
		_rows[item.id].text = str(inventory.get_amount(item.id))
	inventory.item_added.connect(func(item: ItemDefinition, _amount: int, _total: int) -> void:
		if item.category == "resource":
			_ensure_row(item)
			_pulse(_rows[item.id]))
	inventory.changed.connect(func(id: String, total: int) -> void:
		if _rows.has(id):
			_rows[id].text = str(total))


func amount_text(item_id: String) -> String:
	return _rows[item_id].text if _rows.has(item_id) else ""


func _ensure_row(item: ItemDefinition) -> void:
	if _rows.has(item.id):
		return
	var row: HBoxContainer = HBoxContainer.new()
	row.name = item.id
	row.add_theme_constant_override("separation", 4)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var icon: TextureRect = TextureRect.new()
	icon.texture = item.icon
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.custom_minimum_size = Vector2(ICON_SIZE, ICON_SIZE)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(icon)
	var amount: Label = UiStyle.text("0", 20, UiStyle.TEXT)
	row.add_child(amount)
	add_child(row)
	_rows[item.id] = amount


func _pulse(l: Label) -> void:
	l.pivot_offset = l.size * 0.5
	l.scale = Vector2.ONE * 1.35
	l.create_tween().tween_property(l, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
