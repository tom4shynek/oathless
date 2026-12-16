class_name ForagePrompt
extends WoodPanel
## "E  Pick Greenleaf" above the toolbar while Forager3D has something on offer.

var _icon: TextureRect
var _label: Label


func setup(forager: Forager3D) -> void:
	forager.offer_changed.connect(_show)
	_show(forager.offer)


func _ready() -> void:
	padding = 12
	super()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	add_child(row)
	var key: Control = Control.new()
	key.custom_minimum_size = Vector2(34, 38)
	key.mouse_filter = Control.MOUSE_FILTER_IGNORE
	key.draw.connect(func() -> void: UiStyle.draw_key(key, key.size * 0.5, "E", 14.0))
	row.add_child(key)
	_icon = TextureRect.new()
	_icon.custom_minimum_size = Vector2(38, 38)
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	row.add_child(_icon)
	_label = UiStyle.text("", 23, UiStyle.CAPTION, true)
	row.add_child(_label)
	visible = false


func text() -> String:
	return _label.text if visible else ""


func _show(target: Dictionary) -> void:
	visible = not target.is_empty()
	if not visible:
		return
	var def: HarvestableDefinition = target["def"]
	_icon.texture = def.drop_item.icon
	_label.text = ("Pick " if def.kind == "plant" else "Take ") + def.drop_item.display_name
	reset_size()
