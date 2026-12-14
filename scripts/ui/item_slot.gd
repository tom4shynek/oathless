class_name ItemSlot
extends Panel
## One square slot (inventory grid and hotbar): icon, stack count, optional
## key hint, empty / filled / selected / unavailable looks. Knows nothing
## about specific items – it just draws an ItemStack.

signal clicked(slot: ItemSlot)

var index: int = -1

var _filled: bool = false
var _selected: bool = false

@onready var _icon: TextureRect = $Icon
@onready var _count: Label = $Count
@onready var _key: Label = $Key


func _ready() -> void:
	UiStyle.label(_count, 20)
	UiStyle.label(_key, 15, UiStyle.TEXT_DIM)
	_refresh_style()


## Draw `item` × `amount`; null item = empty slot. Count shown only above 1.
func show_item(item: ItemDefinition, amount: int = 1) -> void:
	_filled = item != null
	_icon.texture = item.icon if item != null else null
	_count.text = str(amount) if item != null and amount > 1 else ""
	tooltip_text = ("%s\n%s" % [item.display_name, item.description]).strip_edges() if item != null else ""
	_refresh_style()


func show_stack(stack: ItemStack) -> void:
	show_item(stack.item if stack != null else null, stack.amount if stack != null else 0)


func set_key_hint(text: String) -> void:
	_key.text = text


func set_selected(selected: bool) -> void:
	_selected = selected
	_refresh_style()


## Greyed-out icon, e.g. a hotbar tool the player no longer owns.
func set_available(available: bool) -> void:
	_icon.modulate = Color(1, 1, 1, 1.0 if available else 0.3)


func _gui_input(event: InputEvent) -> void:
	var mouse: InputEventMouseButton = event as InputEventMouseButton  # left click selects
	if mouse != null and mouse.pressed and mouse.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit(self)
		accept_event()  # never also an attack


func _refresh_style() -> void:
	var style: StyleBoxFlat
	if _filled:
		style = UiStyle.box(UiStyle.SLOT_FULL_BG, UiStyle.SLOT_FULL_BORDER)
	else:
		style = UiStyle.box(UiStyle.SLOT_EMPTY_BG, UiStyle.SLOT_EMPTY_BORDER)
	if _selected:
		style.border_color = UiStyle.SELECTED_BORDER
		style.set_border_width_all(3)
		style.shadow_color = Color(1.0, 0.75, 0.3, 0.35)
		style.shadow_size = 6
	add_theme_stylebox_override("panel", style)
