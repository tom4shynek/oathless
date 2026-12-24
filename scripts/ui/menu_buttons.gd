class_name MenuButtons
extends HBoxContainer
## Bottom right: the windows – backpack, crafting, talents, map, journal – as slots like the
## action bar's, with their keys. A gold number shows unspent skill points, one on the journal the whole sets of the
## Collections that wait to be claimed.

const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const SIDE: float = 70.0

var _progression: Progression


func setup(progression: Progression, backpack: GameWindow, talents: GameWindow, map: WorldMap, journal: GameWindow = null, crafting: GameWindow = null) -> void:
	_progression = progression
	add_theme_constant_override("separation", 6)
	_add("Backpack", preload("res://assets/icons/backpack.png"), CharacterWindow.ACTION, backpack.toggle)
	if crafting != null:
		_add("Crafting", preload("res://assets/icons/crafting.png"), &"toggle_crafting", crafting.toggle)
	var book: ItemSlot = _add("Talents", preload("res://assets/icons/talent_book.png"), TalentWindow.ACTION, talents.toggle)
	_add("Map", preload("res://assets/icons/explorers_map.png"), WorldMap.ACTION, map.toggle)
	if journal != null:
		_add("Journal", preload("res://assets/icons/quest_journal.png"), QuestJournal.ACTION, journal.toggle)
	var points: Control = _badge(book, func() -> int: return _progression.points)
	progression.points_changed.connect(func(_p: int) -> void: points.queue_redraw())


func mark_journal(collections: Collections) -> void:
	var sets: Control = _badge(get_node("Journal"), func() -> int: return collections.waiting().size())
	collections.changed.connect(sets.queue_redraw)


## How many looks came that he has not seen yet.
func mark_backpack(wardrobe: Wardrobe) -> void:
	var looks: Control = _badge(get_node("Backpack"), func() -> int: return wardrobe.fresh.size())
	wardrobe.changed.connect(looks.queue_redraw)


## A gold number in the corner of a slot while `count()` is above 0.
func _badge(on: Control, count: Callable) -> Control:
	var b: Control = Control.new()
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.position = Vector2(SIDE - 8.0, 8.0)
	b.draw.connect(func() -> void: _draw_badge(b, count.call()))
	on.add_child(b)
	return b


func _add(words: String, picture: Texture2D, action: StringName, open: Callable) -> ItemSlot:
	var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
	slot.name = words
	slot.custom_minimum_size = Vector2(SIDE, SIDE)
	slot.tooltip_text = words
	slot.ground_alpha = 0.5
	add_child(slot)
	slot.show_picture(picture)
	slot.set_key_hint(GameSettings.key_name(GameSettings.key_of(action)))
	GameSettings.news().changed.connect(func(id: StringName) -> void:
		if id == &"" and is_instance_valid(slot):
			slot.set_key_hint(GameSettings.key_name(GameSettings.key_of(action))))
	slot.clicked.connect(func(_s: ItemSlot) -> void: open.call())
	return slot


func _draw_badge(on: Control, number: int) -> void:
	if number <= 0:
		return
	var words: String = str(number)
	var font: Font = ThemeDB.fallback_font
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
	var badge: StyleBoxFlat = UiStyle.box(Color(0.95, 0.72, 0.26), Color.TRANSPARENT, 0, 10)
	var half: float = maxf(9.5, w * 0.5 + 5.0)
	on.draw_style_box(badge, Rect2(-half, -9.5, half * 2.0, 19.0))
	on.draw_string(font, Vector2(-w * 0.5, 4.8), words, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.14, 0.09, 0.04))
