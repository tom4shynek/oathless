class_name ResourcePanel
extends VBoxContainer
## Top-right list of what the player carries: wood, stone and coin (category
## "resource") as rows, icon + "Wood  12"; plants, ores and materials as a
## grid of small icons with their counts below. Listens to
## Inventory.item_added / changed; a new kind shows up by itself.
## `always_show` items are listed from the start.

@export var always_show: Array[ItemDefinition] = []

const ICON_SIZE: float = 40.0
const SMALL_ICON: float = 44.0
const COLUMNS: int = 5

var _inventory: Inventory
var _rows: Dictionary = {}  # item id -> Label (amount)
var _grid: GridContainer


func setup(inventory: Inventory) -> void:
	_inventory = inventory
	for item: ItemDefinition in always_show:
		_ensure_row(item)
		_set_amount(item.id, inventory.get_amount(item.id))
	inventory.item_added.connect(_on_item_added)
	inventory.changed.connect(_set_amount)


func _ready() -> void:
	add_theme_constant_override("separation", 4)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func amount_text(item_id: String) -> String:
	var label: Label = _rows.get(item_id, null)
	return label.text if label != null else ""


func _on_item_added(item: ItemDefinition, _amount: int, total: int) -> void:
	if item.weapon != null:  # tools live in the toolbar
		return
	if item.category == "resource":
		_ensure_row(item)
	else:
		_ensure_cell(item)
	_set_amount(item.id, total)
	_pulse(_rows[item.id])


func _set_amount(item_id: String, total: int) -> void:
	var label: Label = _rows.get(item_id, null)
	if label != null:
		label.text = str(total)
		if label.get_parent() is TextureRect:  # a used up material leaves the grid
			(label.get_parent() as Control).visible = total > 0


func _ensure_row(item: ItemDefinition) -> void:
	if _rows.has(item.id):
		return
	var row: HBoxContainer = HBoxContainer.new()
	row.name = item.id
	row.add_theme_constant_override("separation", 10)
	row.alignment = BoxContainer.ALIGNMENT_END
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var name_label: Label = _make_label(item.display_name, 20, Color(0.92, 0.9, 0.84))
	row.add_child(name_label)
	var amount: Label = _make_label("0", 24, Color.WHITE)
	amount.custom_minimum_size.x = 44
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	amount.pivot_offset = Vector2(22, 16)
	row.add_child(amount)
	var icon: TextureRect = TextureRect.new()
	icon.texture = item.icon
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.custom_minimum_size = Vector2(ICON_SIZE, ICON_SIZE)
	row.add_child(icon)
	add_child(row)
	if _grid != null:
		move_child(row, _grid.get_index())
	_rows[item.id] = amount


func _ensure_cell(item: ItemDefinition) -> void:
	if _rows.has(item.id):
		return
	if _grid == null:
		_grid = GridContainer.new()
		_grid.name = "Materials"
		_grid.columns = COLUMNS
		_grid.layout_direction = Control.LAYOUT_DIRECTION_RTL
		_grid.size_flags_horizontal = Control.SIZE_FILL
		_grid.add_theme_constant_override("h_separation", 4)
		_grid.add_theme_constant_override("v_separation", 4)
		_grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_grid)
	var cell: TextureRect = TextureRect.new()
	cell.name = item.id
	cell.texture = item.icon
	cell.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cell.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	cell.custom_minimum_size = Vector2(SMALL_ICON, SMALL_ICON)
	cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_grid.add_child(cell)
	var amount: Label = _make_label("0", 17, Color.WHITE)
	amount.set_anchors_preset(Control.PRESET_FULL_RECT)
	amount.layout_direction = Control.LAYOUT_DIRECTION_LTR
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	amount.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	amount.pivot_offset = Vector2(SMALL_ICON, SMALL_ICON) * 0.8
	cell.add_child(amount)
	_rows[item.id] = amount


func _make_label(text: String, size: int, color: Color) -> Label:
	var label: Label = Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	label.add_theme_constant_override("outline_size", 6)
	return label


func _pulse(label: Label) -> void:
	var tween: Tween = label.create_tween()
	label.scale = Vector2(1.35, 1.35)
	tween.tween_property(label, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
