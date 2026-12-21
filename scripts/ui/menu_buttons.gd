class_name MenuButtons
extends HBoxContainer
## Bottom right: the windows – backpack, crafting, talents, map, journal – as slots like the
## action bar's, with their keys. A gold number shows unspent skill points.

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const SIDE: float = 70.0

var _progression: Progression
var _points: Control


func setup(progression: Progression, backpack: GameWindow, talents: GameWindow, map: WorldMap, journal: GameWindow = null, crafting: GameWindow = null) -> void:
	_progression = progression
	add_theme_constant_override("separation", 6)
	_add("Backpack", preload("res://assets/icons/backpack.png"), "I", backpack.toggle)
	if crafting != null:
		_add("Crafting", preload("res://assets/icons/crafting.png"), "C", crafting.toggle)
	var book: ItemSlot = _add("Talents", preload("res://assets/icons/talent_book.png"), "K", talents.toggle)
	_add("Map", preload("res://assets/icons/explorers_map.png"), "M", map.toggle)
	if journal != null:
		_add("Journal", preload("res://assets/icons/quest_journal.png"), "", journal.toggle)
	_points = Control.new()
	_points.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_points.position = Vector2(SIDE - 8.0, 8.0)
	_points.draw.connect(_draw_points)
	book.add_child(_points)
	progression.points_changed.connect(func(_p: int) -> void: _points.queue_redraw())


func _add(words: String, picture: Texture2D, key: String, open: Callable) -> ItemSlot:
	var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
	slot.name = words
	slot.custom_minimum_size = Vector2(SIDE, SIDE)
	slot.tooltip_text = words
	slot.ground_alpha = 0.5
	add_child(slot)
	slot.show_picture(picture)
	slot.set_key_hint(key)
	slot.clicked.connect(func(_s: ItemSlot) -> void: open.call())
	return slot


func _draw_points() -> void:
	if _progression.points <= 0:
		return
	var words: String = str(_progression.points)
	var font: Font = ThemeDB.fallback_font
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
	var badge: StyleBoxFlat = UiStyle.box(Color(0.95, 0.72, 0.26), Color.TRANSPARENT, 0, 10)
	var half: float = maxf(9.5, w * 0.5 + 5.0)
	_points.draw_style_box(badge, Rect2(-half, -9.5, half * 2.0, 19.0))
	_points.draw_string(font, Vector2(-w * 0.5, 4.8), words, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.14, 0.09, 0.04))
