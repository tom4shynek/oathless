class_name ForagePrompt
extends WoodPanel
## "E  Pick Greenleaf" or "E  Open Wooden Chest" above the toolbar while Forager3D has something on offer.

var _key: Control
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
	key.draw.connect(func() -> void: UiStyle.draw_action(key, key.size * 0.5, InputProvider.INTERACT, 14.0))
	row.add_child(key)
	_key = key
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
	_key.visible = not target.get("guarded", false)
	_icon.visible = true
	if target.has("chest"):
		var chest: ChestDefinition = (target["chest"] as TreasureChest3D).definition
		_icon.texture = chest.icon
		_label.text = "Open " + chest.display_name if _key.visible else "%s – defeat its guards first" % chest.display_name
		reset_size()
		return
	if target.has("extra"):
		_icon.texture = target.get("icon")
		_icon.visible = _icon.texture != null
		_label.text = target["label"]
		reset_size()
		return
	if target.has("station"):
		var station: StationDefinition = (target["station"] as CraftingStation3D).definition
		_icon.texture = station.icon
		_label.text = station.display_name
		reset_size()
		return
	if target.has("store"):
		var chest: BuildPieceDefinition = (target["store"] as Dictionary)["def"]
		_icon.texture = chest.item.icon
		_label.text = "Open " + str((target["store"] as Dictionary).get("title", "the " + chest.item.display_name))
		reset_size()
		return
	if target.has("door"):
		var door: Dictionary = target["door"]
		_icon.texture = (door["def"] as BuildPieceDefinition).item.icon
		_label.text = ("Close " if door["open"] else "Open ") + ("the Gate" if (door["def"] as BuildPieceDefinition).snap == "gate" else "the Door")
		reset_size()
		return
	if target.has("well"):
		_icon.texture = Forager3D.WATER.icon
		_label.text = "Draw Water"
		reset_size()
		return
	var def: HarvestableDefinition = target["def"]
	_icon.texture = def.drop_item.icon
	_label.text = ("Pick " if def.kind == "plant" else "Take ") + def.drop_item.display_name
	reset_size()
