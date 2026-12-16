class_name LootFeed
extends VBoxContainer
## What just came into the backpack, above the menu buttons: "+3 Wood". The
## same thing again counts up on its line; lines fade after a while.

const STAY: float = 3.4
const MOST: int = 7

var _lines: Dictionary[String, Dictionary] = {}  # item id -> {row, label, amount, left}


func setup(pickup: PickupCollector3D) -> void:
	add_theme_constant_override("separation", 5)
	alignment = BoxContainer.ALIGNMENT_END
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	pickup.picked_up.connect(add)


func add(item: ItemDefinition, amount: int) -> void:
	if not _lines.has(item.id):
		if _lines.size() >= MOST:
			_remove(_lines.keys()[0])
		_lines[item.id] = _line(item)
	var line: Dictionary = _lines[item.id]
	line["amount"] += amount
	line["left"] = STAY
	(line["label"] as Label).text = "+%d  %s" % [line["amount"], item.display_name]


func text() -> String:
	var out: PackedStringArray = []
	for id: String in _lines:
		out.append((_lines[id]["label"] as Label).text)
	return "\n".join(out)


func _process(delta: float) -> void:
	for id: String in _lines.keys():
		_lines[id]["left"] -= delta
		var left: float = _lines[id]["left"]
		(_lines[id]["row"] as Control).modulate.a = clampf(left / 0.5, 0.0, 1.0)
		if left <= 0.0:
			_remove(id)


func _remove(id: String) -> void:
	(_lines[id]["row"] as Control).queue_free()
	_lines.erase(id)


func _line(item: ItemDefinition) -> Dictionary:
	var holder: HBoxContainer = HBoxContainer.new()
	holder.alignment = BoxContainer.ALIGNMENT_END
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var back: PanelContainer = PanelContainer.new()
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style: StyleBoxFlat = UiStyle.box(Color(0.08, 0.06, 0.045, 0.82), Color(UiStyle.RARITY[item.rarity], 0.5 if item.rarity > 0 else 0.22), 2, 7)
	style.content_margin_left = 8
	style.content_margin_right = 14
	style.content_margin_top = 2
	style.content_margin_bottom = 2
	back.add_theme_stylebox_override("panel", style)
	holder.add_child(back)
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	back.add_child(row)
	var icon: TextureRect = TextureRect.new()
	icon.texture = item.icon
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.custom_minimum_size = Vector2(32, 32)
	row.add_child(icon)
	var l: Label = UiStyle.text("", 18, UiStyle.RARITY[item.rarity])
	row.add_child(l)
	add_child(holder)
	return {"row": holder, "label": l, "amount": 0, "left": STAY}
