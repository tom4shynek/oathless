class_name WoodPanel
extends MarginContainer
## The quiet panel of windows and cards: dark ground with faint contour lines,
## a soft shadow and a hairline edge. The gold frame belongs to the minimap
## alone. Put one child (a VBox or HBox) inside.

const RADIUS: int = 10

@export var padding: int = 32
@export var ground: Color = Color(0.095, 0.075, 0.055, 0.97)
@export var edge_color: Color = UiStyle.EDGE

var _ground: Polygon2D
var _material: ShaderMaterial


static func make(p_padding: int = 32, p_ground: Color = Color(0.095, 0.075, 0.055, 0.97)) -> WoodPanel:
	var panel: WoodPanel = WoodPanel.new()
	panel.padding = p_padding
	panel.ground = p_ground
	return panel


func _ready() -> void:
	for side: String in ["left", "top", "right", "bottom"]:
		add_theme_constant_override("margin_" + side, padding)
	_material = ShaderMaterial.new()
	_material.shader = preload("res://assets/shaders/ui/panel_ground.gdshader")
	_material.set_shader_parameter("ground", ground)
	_material.set_shader_parameter("radius", float(RADIUS))
	_ground = Polygon2D.new()  # no Control: the container would lay it out
	_ground.show_behind_parent = true
	_ground.material = _material
	_ground.texture = _white()
	add_child(_ground, false, Node.INTERNAL_MODE_FRONT)
	resized.connect(_fit)
	_fit()


func _draw() -> void:
	var edge: StyleBoxFlat = UiStyle.box(Color.TRANSPARENT, edge_color, 1, RADIUS)
	edge.draw_center = false
	edge.shadow_color = Color(0, 0, 0, 0.45)
	edge.shadow_size = 16
	draw_style_box(edge, Rect2(Vector2.ZERO, size))


func _fit() -> void:
	var r: Rect2 = Rect2(Vector2.ZERO, size)
	_ground.polygon = PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	_ground.uv = PackedVector2Array([Vector2.ZERO, Vector2(1, 0), Vector2.ONE, Vector2(0, 1)])
	_material.set_shader_parameter("size", r.size)
	queue_redraw()


static var _pixel: ImageTexture


static func _white() -> ImageTexture:
	if _pixel == null:
		var im: Image = Image.create(1, 1, false, Image.FORMAT_RGBA8)
		im.fill(Color.WHITE)
		_pixel = ImageTexture.create_from_image(im)
	return _pixel
