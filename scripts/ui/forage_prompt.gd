class_name ForagePrompt
extends PanelContainer
## "E  Pick Greenleaf" above the toolbar while Forager3D has something on offer.

var _icon: TextureRect
var _label: Label


func setup(forager: Forager3D) -> void:
	forager.offer_changed.connect(_show)
	_show(forager.offer)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var back: StyleBoxFlat = StyleBoxFlat.new()
	back.bg_color = Color(0.07, 0.06, 0.05, 0.78)
	back.border_color = Color(0.55, 0.43, 0.24, 0.9)
	back.set_border_width_all(2)
	back.set_corner_radius_all(8)
	back.content_margin_left = 14
	back.content_margin_right = 18
	back.content_margin_top = 6
	back.content_margin_bottom = 6
	add_theme_stylebox_override("panel", back)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	add_child(row)
	row.add_child(_text("E", 26, Color(1.0, 0.82, 0.38)))
	_icon = TextureRect.new()
	_icon.custom_minimum_size = Vector2(38, 38)
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	row.add_child(_icon)
	_label = _text("", 22, Color(0.95, 0.92, 0.84))
	row.add_child(_label)
	visible = false


func text() -> String:
	return _label.text if visible else ""


func _text(content: String, font_size: int, color: Color) -> Label:
	var label: Label = Label.new()
	label.text = content
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func _show(target: Dictionary) -> void:
	visible = not target.is_empty()
	if not visible:
		return
	var def: HarvestableDefinition = target["def"]
	_icon.texture = def.drop_item.icon
	_label.text = ("Pick " if def.kind == "plant" else "Take ") + def.drop_item.display_name
	reset_size()
