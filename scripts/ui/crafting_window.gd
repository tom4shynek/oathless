class_name CraftingWindow
extends Control
## Crafting UI for one CraftingStation: recipe list on the left, the selected
## recipe on the right (result, materials needed vs owned, what's missing,
## Craft button). Reads and changes only the player's Inventory via Crafting.

signal toggled(open: bool)
signal crafted(recipe: RecipeDefinition)

var station: CraftingStation
var selected: RecipeDefinition

var _inventory: Inventory
var _recipe_buttons: Array[Button] = []
var _group: ButtonGroup = ButtonGroup.new()

var _title: Label
var _list: VBoxContainer
var _icon: TextureRect
var _name: Label
var _description: Label
var _ingredients: VBoxContainer
var _missing: Label
var _result: Label
var _craft: Button


func _ready() -> void:
	visible = false
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build()


func is_open() -> bool:
	return visible


func open(new_station: CraftingStation, inventory: Inventory) -> void:
	station = new_station
	if _inventory != inventory:
		if _inventory != null:
			_inventory.changed.disconnect(_on_inventory_changed)
		_inventory = inventory
		_inventory.changed.connect(_on_inventory_changed)
	_title.text = station.station_name
	_fill_list()
	select_recipe(0 if selected == null or not station.recipes.has(selected) else station.recipes.find(selected))
	visible = true
	toggled.emit(true)


func close() -> void:
	if not visible:
		return
	visible = false
	toggled.emit(false)


func select_recipe(index: int) -> void:
	if station == null or index < 0 or index >= station.recipes.size():
		return
	selected = station.recipes[index]
	_recipe_buttons[index].button_pressed = true
	_refresh_details()


## Crafts the selected recipe once. Returns true on success.
func craft_selected() -> bool:
	if selected == null or not Crafting.craft(selected, _inventory):
		return false
	crafted.emit(selected)
	_refresh_details()
	return true


## The button for tests.
func craft_button() -> Button:
	return _craft


# ------------------------------------------------------------------ view

func _fill_list() -> void:
	for child: Node in _list.get_children():
		child.queue_free()
	_recipe_buttons.clear()
	var category: String = ""
	for i: int in station.recipes.size():
		var recipe: RecipeDefinition = station.recipes[i]
		if recipe.category != category:
			category = recipe.category
			var header: Label = Label.new()
			header.text = category.to_upper()
			UiStyle.label(header, 15, UiStyle.TEXT_DIM)
			_list.add_child(header)
		var button: Button = Button.new()
		button.text = recipe.result.display_name
		button.icon = recipe.result.icon
		button.expand_icon = true
		button.toggle_mode = true
		button.button_group = _group
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.custom_minimum_size = Vector2(300, 58)
		button.add_theme_constant_override("icon_max_width", 44)
		UiStyle.button(button, 19)
		button.pressed.connect(select_recipe.bind(i))
		_list.add_child(button)
		_recipe_buttons.append(button)
	_refresh_list()


func _refresh_list() -> void:
	for i: int in _recipe_buttons.size():
		var ok: bool = Crafting.has_ingredients(station.recipes[i], _inventory)
		_recipe_buttons[i].modulate = Color.WHITE if ok else Color(1, 1, 1, 0.55)


func _refresh_details() -> void:
	if selected == null:
		return
	var item: ItemDefinition = selected.result
	_icon.texture = item.icon
	_name.text = item.display_name
	_description.text = item.description
	for child: Node in _ingredients.get_children():
		child.queue_free()
	for need: ItemAmount in selected.ingredients:
		var have: int = _inventory.get_amount(need.item.id)
		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		var icon: TextureRect = TextureRect.new()
		icon.texture = need.item.icon
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.custom_minimum_size = Vector2(36, 36)
		row.add_child(icon)
		var label: Label = Label.new()
		label.text = "%s × %d" % [need.item.display_name, need.amount]
		label.custom_minimum_size.x = 190
		UiStyle.label(label, 20)
		row.add_child(label)
		var owned: Label = Label.new()
		owned.text = "you have %d" % have
		UiStyle.label(owned, 18, UiStyle.GOOD if have >= need.amount else UiStyle.BAD)
		row.add_child(owned)
		_ingredients.add_child(row)
	var lacking: Array[ItemAmount] = Crafting.missing(selected, _inventory)
	var parts: PackedStringArray = []
	for entry: ItemAmount in lacking:
		parts.append("%d %s" % [entry.amount, entry.item.display_name])
	if not parts.is_empty():
		_missing.text = "Missing: " + ", ".join(parts)
	elif not Crafting.has_room(selected, _inventory):
		_missing.text = "Inventory full"
	else:
		_missing.text = ""
	_result.text = "Result: %d × %s   (you have %d)" % [selected.result_amount, item.display_name,
		_inventory.get_amount(item.id)]
	_craft.disabled = not Crafting.can_craft(selected, _inventory)


func _on_inventory_changed(_item_id: String, _total: int) -> void:
	if visible:
		_refresh_list()
		_refresh_details()


func _build() -> void:
	var dim: ColorRect = ColorRect.new()
	dim.color = Color(0, 0, 0, 0.3)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var panel: PanelContainer = PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UiStyle.panel())
	center.add_child(panel)
	var box: VBoxContainer = VBoxContainer.new()
	box.add_theme_constant_override("separation", 14)
	panel.add_child(box)
	var header: HBoxContainer = HBoxContainer.new()
	box.add_child(header)
	_title = Label.new()
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	UiStyle.label(_title, 30)
	header.add_child(_title)
	var hint: Label = Label.new()
	hint.text = "E / Esc to close   "
	hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	UiStyle.label(hint, 16, UiStyle.TEXT_DIM)
	header.add_child(hint)
	var close_button: Button = Button.new()
	close_button.name = "Close"
	close_button.text = "✕"
	close_button.custom_minimum_size = Vector2(44, 40)
	UiStyle.button(close_button, 20)
	close_button.pressed.connect(close)
	header.add_child(close_button)
	var columns: HBoxContainer = HBoxContainer.new()
	columns.add_theme_constant_override("separation", 22)
	box.add_child(columns)
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(320, 470)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	columns.add_child(scroll)
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 6)
	scroll.add_child(_list)
	var details: VBoxContainer = VBoxContainer.new()
	details.custom_minimum_size = Vector2(470, 0)
	details.add_theme_constant_override("separation", 12)
	columns.add_child(details)
	var top: HBoxContainer = HBoxContainer.new()
	top.add_theme_constant_override("separation", 16)
	details.add_child(top)
	var frame: Panel = Panel.new()
	frame.custom_minimum_size = Vector2(132, 132)
	frame.add_theme_stylebox_override("panel", UiStyle.box(UiStyle.SLOT_FULL_BG, UiStyle.SLOT_FULL_BORDER))
	top.add_child(frame)
	_icon = TextureRect.new()
	_icon.set_anchors_preset(Control.PRESET_FULL_RECT)
	_icon.offset_left = 10
	_icon.offset_top = 10
	_icon.offset_right = -10
	_icon.offset_bottom = -10
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	frame.add_child(_icon)
	var text: VBoxContainer = VBoxContainer.new()
	text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(text)
	_name = Label.new()
	UiStyle.label(_name, 26)
	text.add_child(_name)
	_description = Label.new()
	_description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_description.custom_minimum_size.x = 300
	UiStyle.label(_description, 17, UiStyle.TEXT_DIM)
	text.add_child(_description)
	var required: Label = Label.new()
	required.text = "Required materials"
	UiStyle.label(required, 18, UiStyle.TEXT_DIM)
	details.add_child(required)
	_ingredients = VBoxContainer.new()
	_ingredients.add_theme_constant_override("separation", 6)
	details.add_child(_ingredients)
	_missing = Label.new()
	UiStyle.label(_missing, 18, UiStyle.BAD)
	details.add_child(_missing)
	var spacer: Control = Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	details.add_child(spacer)
	_result = Label.new()
	UiStyle.label(_result, 19)
	details.add_child(_result)
	_craft = Button.new()
	_craft.name = "Craft"
	_craft.text = "Craft"
	_craft.custom_minimum_size = Vector2(240, 56)
	_craft.size_flags_horizontal = Control.SIZE_SHRINK_END
	UiStyle.button(_craft, 24)
	_craft.pressed.connect(craft_selected)
	details.add_child(_craft)
