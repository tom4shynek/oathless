class_name QuestRewards
extends HFlowContainer
## A quest's rewards in a row: experience, coins, then each item as its icon with the count,
## the icon's edge in the item's rarity colour. Hovering an item names it.


static func make(q: QuestDefinition, icon: float = 46.0, extra: Dictionary = {}) -> QuestRewards:
	var row: QuestRewards = QuestRewards.new()
	row.add_theme_constant_override("h_separation", 8)
	row.add_theme_constant_override("v_separation", 6)
	var xp: int = q.xp + int(extra.get("xp", 0))
	var coins: int = q.coins + int(extra.get("coin", 0))
	var items: Dictionary = q.items.duplicate()
	items.merge(extra.get("items", {}))
	if xp > 0:
		row.add_child(_tag("%d XP" % xp, UiStyle.ENCHANT, icon))
	if coins > 0:
		row.add_child(_thing(ItemDefinition.by_id("coin"), coins, icon))
	for id: String in items:
		var it: ItemDefinition = ItemDefinition.by_id(id)
		if it != null:
			row.add_child(_thing(it, items[id], icon))
	return row


static func _tag(text: String, color: Color, h: float) -> Control:
	var c: Control = Control.new()
	var font: Font = MapView.map_font()
	c.custom_minimum_size = Vector2(font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x + 22.0, h)
	c.draw.connect(func() -> void:
		c.draw_style_box(UiStyle.box(Color(0.05, 0.12, 0.11, 0.7), Color(color, 0.4), 1, 6), Rect2(Vector2.ZERO, c.size))
		c.draw_string(font, Vector2(11, h * 0.5 + 7), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, color))
	return c


static func _thing(it: ItemDefinition, count: int, h: float) -> Control:
	var c: Control = Control.new()
	c.custom_minimum_size = Vector2(h, h)
	c.tooltip_text = it.display_name
	var tex: Texture2D = it.icon
	var edge: Color = UiStyle.RARITY[clampi(it.rarity, 0, 3)]
	c.draw.connect(func() -> void:
		c.draw_style_box(UiStyle.box(UiStyle.SLOT_FULL_BG, Color(edge, 0.55), 1, 6), Rect2(Vector2.ZERO, c.size))
		if tex != null:
			c.draw_texture_rect(tex, Rect2(Vector2(3, 3), c.size - Vector2(6, 6)), false)
		if count > 1:
			var font: Font = ThemeDB.fallback_font
			var t: String = str(count)
			var at: Vector2 = Vector2(h - 5 - font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x, h - 5)
			c.draw_string_outline(font, at, t, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 4, Color(0, 0, 0, 0.9))
			c.draw_string(font, at, t, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, UiStyle.TEXT))
	return c
