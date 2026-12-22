class_name ItemSlot
extends Panel
## One square slot (backpack, worn things, action bar): icon, count, key badge,
## empty / filled / selected / unavailable looks, the edge in the colour of the
## item's rarity. Things can be dragged from slot to slot. Knows nothing about
## what a move means – whoever owns the slots listens.

signal clicked(slot: ItemSlot)
signal right_clicked(slot: ItemSlot)
signal hovered(slot: ItemSlot, on: bool)
## Something was dragged from `from` and let go here.
signal dropped(from: ItemSlot, to: ItemSlot)

var index: int = -1
## Where the slot belongs: "bag", "worn", "bar" or "hand"; a worn slot's name is in `place`.
var group: String = ""
var place: String = ""
var item: ItemDefinition
var draggable: bool = false
## func(item: ItemDefinition) -> bool: would this slot take it?
var accepts: Callable
## func(from: ItemSlot, to: ItemSlot) -> bool: lights the slot while something is dragged that would act on what it holds (a stone over a weapon).
var welcomes: Callable
## How dark the hollow is; the HUD's slots let the world through.
var ground_alpha: float = 0.92

var _picture: bool = false  # shows a picture that is no item
var _selected: bool = false
var _hover: bool = false
var _welcome: bool = false  # a thing that fits here is being dragged
var _key_text: String = ""
var _enchant: int = 0
var _marked: bool = false

var _icon: TextureRect
var _count: Label
var _key: Label


func _ready() -> void:
	UiStyle.label(_count, 19)
	_key.visible = false
	add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	var badge: Control = Control.new()  # above the icon
	badge.name = "Badge"
	badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge.draw.connect(func() -> void:
		if _key_text != "":
			UiStyle.draw_key(badge, Vector2(13, 12), _key_text, 9.5)
		if _marked:
			UiStyle.draw_diamond(badge, Vector2(size.x - 9, 9), 6.0, UiStyle.SELECTED_BORDER, UiStyle.SELECTED_BORDER)
		if _enchant > 0:  # "+3" in the top right corner
			var font: Font = MapView.map_font()
			var words: String = "+%d" % _enchant
			var fs: int = roundi(size.x * 0.25)
			var at: Vector2 = Vector2(size.x - 7.0 - font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x, fs + 3.0)
			badge.draw_string_outline(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 5, Color(0, 0, 0, 0.85))
			badge.draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, UiStyle.TEXT))
	add_child(badge)
	mouse_entered.connect(_set_hover.bind(true))
	mouse_exited.connect(_set_hover.bind(false))


## The shape of what belongs here while it is empty.
func set_ghost(picture: Texture2D) -> void:
	var ghost: TextureRect = _icon.duplicate() as TextureRect
	ghost.name = "Ghost"
	ghost.texture = picture
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = preload("res://assets/shaders/ui/silhouette.gdshader")
	ghost.material = mat
	add_child(ghost)
	move_child(ghost, 0)
	ghost.visible = item == null


## Draw `what` × `amount` (+`enchant` for an enchanted weapon); null = empty slot. Count shown only above 1.
func show_item(what: ItemDefinition, amount: int = 1, enchant: int = 0) -> void:
	item = what
	_enchant = enchant if what != null else 0
	var badge: Control = get_node_or_null("Badge")
	if badge != null:
		badge.queue_redraw()
	_icon.texture = what.icon if what != null else null
	_count.text = str(amount) if what != null and amount > 1 else ""
	var ghost: CanvasItem = get_node_or_null("Ghost")
	if ghost != null:
		ghost.visible = what == null
	queue_redraw()


## A picture that is no item (the menu buttons).
func show_picture(picture: Texture2D) -> void:
	_picture = true
	_icon.texture = picture
	queue_redraw()


func show_stack(stack: ItemStack) -> void:
	show_item(stack.item if stack != null else null, stack.amount if stack != null else 0, stack.enchant if stack != null else 0)


func set_key_hint(text: String) -> void:
	_key_text = text
	var badge: Control = get_node_or_null("Badge")
	if badge != null:
		badge.queue_redraw()


## A small gold diamond in its corner (the chest holds some of it already).
func set_marked(on: bool) -> void:
	_marked = on
	var badge: Control = get_node_or_null("Badge")
	if badge != null:
		badge.queue_redraw()


func set_selected(selected: bool) -> void:
	_selected = selected
	queue_redraw()


## Greyed-out icon, e.g. food that ran out.
func set_available(available: bool) -> void:
	_icon.modulate = Color(1, 1, 1, 1.0 if available else 0.3)


## Fades what a filter leaves out.
func set_dimmed(dimmed: bool) -> void:
	modulate.a = 0.25 if dimmed else 1.0


## The icon hops (something came in).
func pop() -> void:
	_icon.pivot_offset = _icon.size * 0.5
	_icon.scale = Vector2.ONE * 1.3
	create_tween().tween_property(_icon, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _gui_input(event: InputEvent) -> void:
	var mouse: InputEventMouseButton = event as InputEventMouseButton
	if mouse == null or not mouse.pressed:
		return
	if mouse.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit(self)
		accept_event()  # never also an attack
	elif mouse.button_index == MOUSE_BUTTON_RIGHT:
		right_clicked.emit(self)
		accept_event()


func _get_drag_data(_at: Vector2) -> Variant:
	if not draggable or item == null:
		return null
	var ghost: Control = Control.new()
	var picture: TextureRect = TextureRect.new()
	picture.texture = item.icon
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.size = Vector2(68, 68)
	picture.position = -picture.size * 0.5
	ghost.add_child(picture)
	set_drag_preview(ghost)
	hovered.emit(self, false)
	_icon.modulate.a = 0.35
	return self


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	var from: ItemSlot = data as ItemSlot
	return from != null and from != self and accepts.is_valid() and accepts.call(from.item)


func _drop_data(_at: Vector2, data: Variant) -> void:
	dropped.emit(data as ItemSlot, self)


func _notification(what: int) -> void:
	if what == NOTIFICATION_SCENE_INSTANTIATED:  # can be filled before it enters the tree
		_icon = $Icon
		_count = $Count
		_key = $Key
	elif what == NOTIFICATION_DRAG_BEGIN:
		var from: ItemSlot = get_viewport().gui_get_drag_data() as ItemSlot
		_welcome = from != null and from != self and (group != "bag" and accepts.is_valid() and accepts.call(from.item) \
			or welcomes.is_valid() and welcomes.call(from, self))
		queue_redraw()
	elif what == NOTIFICATION_DRAG_END and _icon != null:
		_welcome = false
		_icon.modulate.a = 1.0
		queue_redraw()


func _set_hover(on: bool) -> void:
	_hover = on
	queue_redraw()
	hovered.emit(self, on)


func _draw() -> void:
	var r: Rect2 = Rect2(Vector2.ZERO, size)
	var rare: Color = UiStyle.RARITY[item.rarity] if item != null else UiStyle.RARITY[0] if _picture else UiStyle.TICK
	# A hollow in the wood: dark, deeper at the top, a light rim.
	draw_style_box(UiStyle.box(Color(0.045, 0.034, 0.024, ground_alpha), Color(0, 0, 0, 0.6 * ground_alpha), 2, 7), r)
	var filled: bool = item != null or _picture
	var special: bool = item != null and item.rarity > 0
	if filled:
		var glow: Color = UiStyle.ENCHANT if _enchant > 0 else rare if special else Color(0.62, 0.48, 0.3)
		for k: int in 5:
			draw_circle(size * 0.5, size.x * (0.46 - k * 0.075), Color(glow, 0.035 + 0.006 * _enchant if _enchant > 0 else 0.05 if special else 0.042), true, -1.0, true)
	var edge: Color = Color(rare, 0.75 if special else 0.32 if filled else 0.14)
	if _hover:
		edge = Color(UiStyle.SELECTED_BORDER, 0.75)
	var rim: StyleBoxFlat = UiStyle.box(Color(1, 0.9, 0.7, 0.05) if _hover else Color.TRANSPARENT, edge, 2, 6)
	if _selected or _welcome:
		rim.border_color = UiStyle.SELECTED_BORDER if _selected else UiStyle.GOOD
		rim.shadow_color = Color(rim.border_color, 0.22)
		rim.shadow_size = 5
		rim.draw_center = false  # else its light lies over the picture
	draw_style_box(rim, r.grow(-1.0))
