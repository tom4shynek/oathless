class_name CharacterWindow
extends GameWindow
## Character and backpack (I, also B or Tab): on the left the hero with what he
## wears round him, the weapon in hand and the numbers that come of it; on the
## right the backpack and the action bar; its other page is the Cosmetics (WardrobePage). Things are dragged between all of
## them; right click does the obvious (wear, take in hand, eat, take off).

## Build chosen on a thing that can be put up (a station, a chest, furniture): BuildMode takes over.
signal build_wanted(item: ItemDefinition)

const ACTION: StringName = &"toggle_backpack"
const SLOT_SCENE: PackedScene = preload("res://scenes/ui/item_slot.tscn")
const COLUMNS: int = 10
const LEFT_SLOTS: PackedStringArray = ["head", "chest", "legs", "feet"]
const RIGHT_SLOTS: PackedStringArray = ["hands", "amulet", "ring_1", "ring_2"]
const GHOSTS: Dictionary[String, String] = {
	"head": "guardian_iron_helm", "chest": "guardian_iron_chestplate", "legs": "guardian_iron_pants", "feet": "guardian_iron_boots",
	"hands": "guardian_iron_gloves", "amulet": "forest_amulet", "ring_1": "ancient_ring", "ring_2": "ancient_ring", "shield": "wooden_shield",
}
const PLACES: Dictionary[String, String] = {
	"head": "Head", "chest": "Chest", "legs": "Legs", "feet": "Feet", "hands": "Hands", "amulet": "Amulet", "ring_1": "Ring", "ring_2": "Ring", "shield": "Shield",
}
## Filter -> categories ([] = everything).
## Values are named typed consts: [] literals here would stay plain Arrays and crash exported builds.
const F_ALL: PackedStringArray = []
const F_GEAR: PackedStringArray = ["weapon", "tool", "equipment", "ammo"]
const F_FOOD: PackedStringArray = ["food", "potion"]
const F_MATERIALS: PackedStringArray = ["resource", "material", "plant", "quest"]
const F_BUILD: PackedStringArray = ["build", "station", "furniture", "light", "decoration"]
const FILTERS: Dictionary[String, PackedStringArray] = {
	"All": F_ALL, "Gear": F_GEAR, "Food": F_FOOD, "Materials": F_MATERIALS, "Building": F_BUILD,
}

var player: Player3D
var bar: Toolbar
var tab: int = 0
var wardrobe_page: WardrobePage
var _tabs: Array[Button] = []
var _row: HBoxContainer
var _worn: Dictionary[String, ItemSlot] = {}
var _bag: Array[ItemSlot] = []
var _hand: ItemSlot
var _preview: HeroPreview
var _level: Label
var _stats: GridContainer
var _free: Label
var _filter: String = "All"
var _hovered: ItemSlot
## What a right click on a thing in the backpack can do (ItemMenu), and which slot it is for.
var menu: ItemMenu
var _menu_slot: int = -1


func action() -> StringName:
	return ACTION


func keys() -> Array[Key]:
	return [KEY_I, KEY_B, KEY_TAB]


func setup(p_player: Player3D) -> void:
	player = p_player
	_fill()
	player.equipment.changed.connect(_refresh_worn)
	player.wardrobe.changed.connect(_paint_tabs)
	player.tools.tool_changed.connect(func(_i: int, _item: ItemDefinition) -> void: _refresh_worn())
	player.tools.slots_changed.connect(_refresh_hand)
	player.stats.changed.connect(_refresh_stats)
	player.health.health_changed.connect(func(_c: int, _m: int) -> void: _refresh_stats())
	player.inventory.slot_changed.connect(_refresh_bag)
	menu = ItemMenu.new()
	add_child(menu)
	menu.chosen.connect(_on_menu)


func worn_slot(place: String) -> ItemSlot:
	return _worn[place]


## The slot that shows place `index` of the inventory: in the backpack or on the action bar.
func bag_slot(index: int) -> ItemSlot:
	return bar.slot_view(index - _bag.size()) if index >= _bag.size() else _bag[index]


## The two pages: 0 = Character and Backpack, 1 = Cosmetics.
func open_tab(i: int) -> void:
	tab = i
	if i == 1 and wardrobe_page == null:  # made when first looked at
		wardrobe_page = WardrobePage.open_page(player, Vector2(maxf(_row.size.x, 1490.0), _row.size.y), tip)
		_sheet.add_child(wardrobe_page)
	_row.visible = i == 0
	if wardrobe_page != null:
		wardrobe_page.visible = i == 1
		wardrobe_page.set_live(is_open and i == 1)
	_preview.set_live(is_open and i == 0)
	tip.hide_card()
	_paint_tabs()
	_centre.call_deferred()


func _paint_tabs() -> void:
	for i: int in _tabs.size():
		_tabs[i].button_pressed = i == tab
	var fresh: int = player.wardrobe.fresh.size()
	_tabs[1].text = "  Cosmetics%s  " % ("  (%d new)" % fresh if fresh > 0 else "")


func _build() -> Control:
	var col: VBoxContainer = _column(10)
	var tabs: HBoxContainer = HBoxContainer.new()
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	tabs.add_theme_constant_override("separation", 8)
	col.add_child(tabs)
	for i: int in 2:
		var b: Button = _button(["Backpack", "Cosmetics"][i])
		b.toggle_mode = true
		b.pressed.connect(open_tab.bind(i))
		tabs.add_child(b)
		_tabs.append(b)
	_row = _halves()
	col.add_child(_row)
	return col


func _halves() -> HBoxContainer:
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 26)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return row


func _opened() -> void:
	open_tab(tab)
	_refresh_worn()
	_refresh_stats()


func set_open(open: bool) -> void:
	super(open)
	if not open and menu != null:
		menu.close()
	if not open and _preview != null:
		_preview.set_live(false)
		if wardrobe_page != null:
			wardrobe_page.set_live(false)


# ---------------------------------------------------------------- building

func _fill() -> void:
	var left: WoodPanel = WoodPanel.make(30)
	var right: WoodPanel = WoodPanel.make(30)
	_row.add_child(left)
	_row.add_child(right)
	left.add_child(_character())
	right.add_child(_backpack())


func _character() -> Control:
	var col: VBoxContainer = _column(8)
	col.add_child(_centred(UiStyle.text("Character", 34, UiStyle.TITLE, true)))
	_level = _centred(UiStyle.text("", 18, UiStyle.TEXT_DIM, true))
	col.add_child(_level)
	col.add_child(UiStyle.rule())
	var doll: HBoxContainer = HBoxContainer.new()
	doll.add_theme_constant_override("separation", 10)
	col.add_child(doll)
	doll.add_child(_worn_column(LEFT_SLOTS))
	var stage: Control = Control.new()
	stage.custom_minimum_size = Vector2(330, 420)
	stage.draw.connect(_draw_stage.bind(stage))
	doll.add_child(stage)
	_preview = HeroPreview.new()
	_preview.set_anchors_preset(Control.PRESET_FULL_RECT)
	stage.add_child(_preview)
	_preview.setup(player)
	doll.add_child(_worn_column(RIGHT_SLOTS))
	var below: HBoxContainer = HBoxContainer.new()
	below.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_child(below)
	_hand = _slot("hand", 88)
	_hand.accepts = func(item: ItemDefinition) -> bool: return item.weapon != null or _enchants_held(item, _hand)
	_hand.welcomes = _enchants
	below.add_child(_labelled(_hand, "In hand"))
	var shield: Control = _worn_column(["shield"])
	below.add_theme_constant_override("separation", 26)
	below.add_child(shield)
	col.add_child(UiStyle.rule())
	_stats = GridContainer.new()
	_stats.columns = 2
	_stats.add_theme_constant_override("h_separation", 34)
	_stats.add_theme_constant_override("v_separation", 2)
	_stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(_stats)
	return col


func _backpack() -> Control:
	var col: VBoxContainer = _column(8)
	var head: HBoxContainer = HBoxContainer.new()
	head.add_theme_constant_override("separation", 8)
	col.add_child(head)
	var name_col: VBoxContainer = _column(0)
	name_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_col.add_child(UiStyle.text("Backpack", 34, UiStyle.TITLE, true))
	_free = UiStyle.text("", 18, UiStyle.TEXT_DIM, true)
	name_col.add_child(_free)
	head.add_child(name_col)
	var only: ButtonGroup = ButtonGroup.new()
	for f: String in FILTERS:
		var b: Button = _button(f)
		b.toggle_mode = true
		b.button_group = only
		b.button_pressed = f == _filter
		b.pressed.connect(func() -> void:
			_filter = f
			_refresh_filter())
		head.add_child(b)
	var sort: Button = _button("Sort")
	sort.pressed.connect(player.inventory.sort)
	head.add_child(sort)
	col.add_child(UiStyle.rule())
	var grid: GridContainer = GridContainer.new()
	grid.columns = COLUMNS
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	col.add_child(grid)
	for i: int in player.inventory.size():
		var slot: ItemSlot = _slot("bag", 78)
		slot.index = i
		slot.accepts = func(_item: ItemDefinition) -> bool: return true
		slot.welcomes = _enchants
		grid.add_child(slot)
		_bag.append(slot)
		slot.show_stack(player.inventory.get_slot(i))
	col.add_child(UiStyle.rule())
	col.add_child(_centred(UiStyle.text("Action bar", 20, UiStyle.CAPTION, true)))
	bar = Toolbar.new()
	bar.editable = true
	bar.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_child(bar)
	bar.setup(player.tools, player.inventory)
	bar.slot_hovered.connect(_on_hovered)
	for s: ItemSlot in bar.slot_views():
		s.accepts = func(item: ItemDefinition) -> bool: return ToolBelt.accepts(item) or _enchants_held(item, s)
		s.welcomes = _enchants
		s.dropped.connect(_on_dropped)
		s.right_clicked.connect(_on_right_clicked)
	var keys_line: Label = UiStyle.text("Drag to move      Right click – use, split, discard      Shift + right click – split      I / Esc – close", 15, UiStyle.TEXT_DIM)
	col.add_child(_centred(keys_line))
	_refresh_bag(0)
	return col


func _column(gap: int) -> VBoxContainer:
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", gap)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return col


func _centred(l: Label) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


func _button(text: String) -> Button:
	var b: Button = Button.new()
	b.text = "  %s  " % text
	UiStyle.button(b, 17)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.y = 36
	return b


func _slot(group: String, side: float) -> ItemSlot:
	var slot: ItemSlot = SLOT_SCENE.instantiate() as ItemSlot
	slot.group = group
	slot.draggable = group != "hand"
	slot.custom_minimum_size = Vector2(side, side)
	slot.hovered.connect(_on_hovered)
	slot.dropped.connect(_on_dropped)
	slot.right_clicked.connect(_on_right_clicked)
	return slot


func _worn_column(places: PackedStringArray) -> Control:
	var col: VBoxContainer = _column(6)
	for place: String in places:
		var slot: ItemSlot = _slot("worn", 80)
		slot.place = place
		slot.accepts = func(item: ItemDefinition) -> bool: return player.equipment.fits(item, place)
		col.add_child(_labelled(slot, PLACES[place]))
		slot.set_ghost(load("res://assets/icons/%s.png" % GHOSTS[place]))
		_worn[place] = slot
	return col


func _labelled(slot: ItemSlot, caption: String) -> Control:
	var col: VBoxContainer = _column(0)
	col.add_child(slot)
	col.add_child(_centred(UiStyle.text(caption, 14, UiStyle.TEXT_DIM, true)))
	return col


## Behind the hero: light from above, a compass rose on the floor.
func _draw_stage(stage: Control) -> void:
	var c: Vector2 = Vector2(stage.size.x * 0.5, stage.size.y * 0.47)
	for k: int in 14:
		stage.draw_circle(c, 205.0 - k * 13.0, Color(0.95, 0.72, 0.4, 0.013), true, -1.0, true)
	var foot: Vector2 = Vector2(stage.size.x * 0.5, stage.size.y * 0.915)
	stage.draw_set_transform(foot, 0.0, Vector2(1.0, 0.24))
	stage.draw_circle(Vector2.ZERO, 128.0, Color(0, 0, 0, 0.35), true, -1.0, true)
	stage.draw_arc(Vector2.ZERO, 128.0, 0, TAU, 64, Color(UiStyle.SELECTED_BORDER, 0.55), 3.0, true)
	stage.draw_arc(Vector2.ZERO, 104.0, 0, TAU, 64, Color(UiStyle.TICK, 0.35), 2.0, true)
	for i: int in 16:
		var d: Vector2 = Vector2.from_angle(TAU * i / 16.0)
		stage.draw_line(d * 106.0, d * (124.0 if i % 4 == 0 else 115.0), Color(UiStyle.TICK, 0.6), 3.0, true)
	stage.draw_set_transform(Vector2.ZERO)


# ---------------------------------------------------------------- showing

func _refresh_worn() -> void:
	for place: String in _worn:
		_worn[place].show_item(player.equipment.get_item(place))
	_refresh_hand()
	_refresh_stats()


func _refresh_hand() -> void:
	_hand.show_item(player.tools.selected_item(), 1, player.tools.held_enchant())


func _refresh_bag(index: int) -> void:
	if index >= 0 and index < _bag.size():
		_bag[index].show_stack(player.inventory.get_slot(index))
		_dim_slot(_bag[index])
	var used: int = player.inventory.size() - player.inventory.free_slots()
	_free.text = "%d of %d places taken" % [used, player.inventory.size()]


func _refresh_filter() -> void:
	for s: ItemSlot in _bag:
		_dim_slot(s)


func _dim_slot(s: ItemSlot) -> void:
	s.set_dimmed(not FILTERS[_filter].is_empty() and (s.item == null or not FILTERS[_filter].has(s.item.category)))


func _refresh_stats() -> void:
	if _stats == null:
		return
	_level.text = "Wanderer, level %d" % player.progression.level
	for n: Node in _stats.get_children():
		_stats.remove_child(n)
		n.queue_free()
	var s: PlayerStats = player.stats
	var held: ItemDefinition = player.tools.selected_item()
	var w: WeaponDefinition = held.weapon if held != null else null
	var power: float = w.damage_3d * s.weapon_power(w) if w != null else 0.0
	var pace: float = player.prowess.pace(w) / w.swing_time_3d if w != null else 0.0
	for row: Array in [
			["Health", "%d / %d" % [player.health.current, player.health.max_health], s.total(Stats.HEALTH) > 0.0],
			["Mana", "%d" % roundi(player.mana.most), s.total(Stats.MANA) > 0.0],
			["Stamina", "%d" % roundi(player.stamina.most), s.total(Stats.STAMINA) > 0.0],
			["Damage", "%.1f" % power, power > (w.damage_3d if w != null else 0) + 0.01],
			["Defense", "%d  (-%d%%)" % [roundi(s.total(Stats.DEFENSE) * s.scale(Stats.ARMOR_POWER)), roundi(s.damage_reduction() * 100.0)], s.total(Stats.DEFENSE) > 0.0],
			["Blows per second", "%.1f" % pace, w != null and pace > 1.0 / w.swing_time_3d + 0.01],
			["Movement", "%.1f m/s" % player.speed(), s.total(Stats.MOVE) > 0.0],
			["Critical chance", "%d%%" % roundi(s.total(Stats.CRIT) * 100.0), s.total(Stats.CRIT) > 0.0]]:
		var line: HBoxContainer = HBoxContainer.new()
		line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var name_label: Label = UiStyle.text(row[0], 17, UiStyle.TEXT_DIM)
		name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_child(name_label)
		line.add_child(UiStyle.text(row[1], 18, UiStyle.GOOD if row[2] else UiStyle.TEXT))
		_stats.add_child(line)


# ---------------------------------------------------------------- mouse

func _on_hovered(slot: ItemSlot, on: bool) -> void:
	if not on:
		if _hovered == slot:
			tip.hide_card()
		return
	_hovered = slot
	if slot.item == null or get_viewport().gui_is_dragging():
		tip.hide_card()
		return
	var hint: String = ""
	match slot.group:
		"worn":
			hint = "Right click – take off"
		"bar":
			hint = "Right click – back to the backpack"
		"bag":
			hint = "Drag onto a weapon – enchant it" if slot.item.enchant_power > 0 else "Right click – what to do with it"
	tip.show_item(slot.item, slot.get_global_rect(), player.equipment, player.tools, slot.group == "worn" or slot.group == "hand", hint, _enchant_in(slot))


func _on_dropped(from: ItemSlot, to: ItemSlot) -> void:
	tip.hide_card()
	if _enchants(from, to):
		player.inventory.enchant(from.index, _place_of(to))
		to.pop()
		return
	match [from.group, to.group]:
		["bag", "bag"]:
			player.inventory.move(from.index, to.index)
		["bag", "bar"], ["bar", "bag"], ["bar", "bar"]:
			player.inventory.move(_place_of(from), _place_of(to))
		["bag", "worn"]:
			player.equipment.equip_from(from.index, to.place)
		["bag", "hand"]:
			_hold(from.index)
		["worn", "bag"]:
			if to.item != null and player.equipment.fits(to.item, from.place):
				player.equipment.equip_from(to.index, from.place)
			else:
				player.equipment.unequip(from.place, to.index)
		["bar", "hand"]:
			player.tools.select(from.index)
	to.pop()


func _on_right_clicked(slot: ItemSlot) -> void:
	if slot.item == null:
		return
	var item: ItemDefinition = slot.item
	match slot.group:
		"worn":
			player.equipment.unequip(slot.place)
		"bar":
			player.tools.bind(slot.index, null)
		"bag":
			if Input.is_key_pressed(KEY_SHIFT):
				player.inventory.split(slot.index)
			else:
				open_menu(slot.index, get_viewport().get_mouse_position())
				tip.hide_card()
				return
	_on_hovered(slot, true)


## The menu for the thing in backpack slot `index`: what it can do, then Split and Discard.
func open_menu(index: int, at: Vector2) -> void:
	var stack: ItemStack = player.inventory.get_slot(index)
	if stack == null:
		return
	var item: ItemDefinition = stack.item
	var entries: Array = []
	if item.equipment != null:
		entries.append(["wear", "Wear"])
	elif item.weapon != null:
		entries.append(["hold", "Take in hand"])
	elif item.heals > 0:
		entries.append(["eat", "Use" if item.category == "potion" else "Eat"])
	elif BuildPieceDefinition.of_item(item) != null:
		entries.append(["build", "Build"])
	if stack.amount > 1:
		entries.append(["split", "Split"])
	if item.category != "quest":
		entries.append(["discard", "Discard"])
	if entries.is_empty():
		return
	_menu_slot = index
	menu.open(entries, at)


func _on_menu(what: String) -> void:
	var stack: ItemStack = player.inventory.get_slot(_menu_slot)
	if what == "" or stack == null:
		menu.close()
		return
	match what:
		"wear":
			player.equipment.equip_from(_menu_slot)
		"hold":
			_hold(_menu_slot)
		"eat":
			player.eat(stack.item, _menu_slot)
		"build":
			menu.close()
			set_open(false)
			build_wanted.emit(stack.item)
			return
		"split":
			player.inventory.split(_menu_slot)
		"discard":
			var many: String = "%d× " % stack.amount if stack.amount > 1 else ""
			menu.ask("Discard %s%s? It will be gone for good." % [many, stack.item.display_name], "gone")
			return
		"gone":
			player.inventory.remove_at(_menu_slot, stack.amount)
	menu.close()


# ---------------------------------------------------------------- enchanting

## Would letting `from` go on `to` enchant a weapon? (A stone from the backpack on a weapon in the backpack, in hand or on the bar.)
func _enchants(from: ItemSlot, to: ItemSlot) -> bool:
	if from.group != "bag" or from.item == null or from.item.enchant_power <= 0 or to.item == null or to.group == "worn":
		return false
	return player.inventory.can_enchant(from.index, _place_of(to))


## The same for a slot that only knows the item it shows (the hand, the bar).
func _enchants_held(item: ItemDefinition, to: ItemSlot) -> bool:
	return item.enchant_power > 0 and to.item != null and to.item.enchantable() \
		and _enchant_in(to) < ItemDefinition.MAX_ENCHANT


## Which place of the inventory a slot shows (backpack, action bar, hand).
func _place_of(slot: ItemSlot) -> int:
	return slot.index if slot.group == "bag" else player.inventory.bar_at(slot.index if slot.group == "bar" else player.tools.selected)


## How far the weapon in a slot is enchanted.
func _enchant_in(slot: ItemSlot) -> int:
	if slot.item == null or slot.group == "worn":
		return 0
	var stack: ItemStack = player.inventory.get_slot(_place_of(slot))
	return stack.enchant if stack != null else 0


## Takes the weapon in place `index` of the inventory in hand: from its own key, on a free one, or instead of the one held now.
func _hold(index: int) -> void:
	var belt: ToolBelt = player.tools
	if not player.inventory.is_on_bar(index):
		var free: int = belt.slots.find(null)
		var key: int = free if free >= 0 else maxi(belt.selected, 0)
		player.inventory.move(index, player.inventory.bar_at(key))
		belt.select(key)
	else:
		belt.select(index - player.inventory.size())
