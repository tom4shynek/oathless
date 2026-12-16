class_name TalentNode
extends Control
## One talent in the tree: its round picture in a wooden ring, the rank below,
## grey while out of reach, glowing when it can be learned.

signal chosen(node: TalentNode)
signal hovered(node: TalentNode, on: bool)

var talent: TalentDefinition
var tree: TalentTree
var _picture: TextureRect
var _material: ShaderMaterial
var _over: Control
var _hover: bool = false
var _flash: float = 0.0


func setup(p_talent: TalentDefinition, p_tree: TalentTree) -> void:
	talent = p_talent
	tree = p_tree
	var side: float = 100.0 if talent.keystone else 78.0
	custom_minimum_size = Vector2(side, side)
	size = custom_minimum_size
	pivot_offset = size * 0.5
	_picture = TextureRect.new()
	_picture.texture = talent.icon
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_picture.position = Vector2(6, 6)
	_picture.size = size - Vector2(12, 12)
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_material = ShaderMaterial.new()
	_material.shader = preload("res://assets/shaders/ui/locked.gdshader")
	_picture.material = _material
	add_child(_picture)
	_over = Control.new()
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.draw.connect(_draw_ring)
	add_child(_over)
	mouse_entered.connect(_set_hover.bind(true))
	mouse_exited.connect(_set_hover.bind(false))
	refresh()


func refresh() -> void:
	var learned: bool = tree.rank(talent.id) > 0
	var open: bool = tree.locked_by(talent) == ""
	_material.set_shader_parameter("colour", 1.0 if learned else 0.75 if open else 0.05)
	_material.set_shader_parameter("light", 1.08 if learned else 0.72 if open else 0.42)
	_over.queue_redraw()


## The moment it is learned.
func celebrate() -> void:
	scale = Vector2.ONE * 1.22
	_flash = 1.0
	var tw: Tween = create_tween().set_parallel()
	tw.tween_property(self, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_method(func(v: float) -> void:
		_flash = v
		_over.queue_redraw(), 1.0, 0.0, 0.6)


func _gui_input(event: InputEvent) -> void:
	var mouse: InputEventMouseButton = event as InputEventMouseButton
	if mouse != null and mouse.pressed and mouse.button_index == MOUSE_BUTTON_LEFT:
		chosen.emit(self)
		accept_event()


func _set_hover(on: bool) -> void:
	_hover = on
	_over.queue_redraw()
	hovered.emit(self, on)


func _draw_ring() -> void:
	var c: Vector2 = size * 0.5
	var inner: float = size.x * 0.5 - 7.0
	var color: Color = UiStyle.BRANCH[talent.branch]
	var rank: int = tree.rank(talent.id)
	var ready: bool = tree.can_learn(talent)
	var full: bool = tree.is_full(talent)
	var gold: Color = UiStyle.SELECTED_BORDER if full else color.lightened(0.2) if rank > 0 or ready else Color(0.6, 0.52, 0.4, 0.5)
	if ready or _hover:
		for k: int in 4:
			_over.draw_arc(c, inner + 11.0 + k * 2.5, 0, TAU, 64, Color(color if not _hover else UiStyle.SELECTED_BORDER, 0.26 - k * 0.06), 3.0, true)
	UiStyle.draw_ring(_over, c, inner, 8.0 if not talent.keystone else 10.0, gold, 16 if talent.keystone else 0)
	if talent.keystone:
		for k: int in 4:
			UiStyle.draw_diamond(_over, c + Vector2.from_angle(TAU * k / 4.0 - PI * 0.5) * (inner + 6.0), 8.0, UiStyle.WOOD_DARK, gold)
	if _flash > 0.0:
		_over.draw_circle(c, inner, Color(1, 0.95, 0.8, _flash * 0.6), true, -1.0, true)
		_over.draw_arc(c, inner + 10.0 + (1.0 - _flash) * 34.0, 0, TAU, 64, Color(UiStyle.SELECTED_BORDER, _flash), 4.0, true)
	var at: Vector2 = Vector2(c.x, size.y + (3.0 if not talent.keystone else 12.0))
	var words: String = "%d/%d" % [rank, talent.max_rank]
	var font: Font = ThemeDB.fallback_font
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
	_over.draw_style_box(UiStyle.box(UiStyle.WOOD_DARK, Color(gold, 0.8), 2, 9), Rect2(at - Vector2(w * 0.5 + 9.0, 10.0), Vector2(w + 18.0, 20.0)))
	_over.draw_string(font, at + Vector2(-w * 0.5, 5.0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UiStyle.SELECTED_BORDER if full else UiStyle.TEXT if rank > 0 or ready else UiStyle.TEXT_DIM)
