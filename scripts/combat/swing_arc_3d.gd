class_name SwingArc3D
extends MeshInstance3D
## The streak a blade leaves in the air: follows the real blade in the player's
## hand, frame by frame, and fades behind it. Looks only; frees itself.

const SHADER: Shader = preload("res://assets/shaders/fx/swing_arc.gdshader")
## The streak fades out over this long (s).
const FADE: float = 0.11
## Pieces between two drawn frames, so the arc stays round when they are few.
const FINE: int = 5

var _player: Player3D
var _left: float = 0.0
var _time: float = 0.0
var _hands: Array[Vector3] = []
var _tips: Array[Vector3] = []
var _times: Array[float] = []


## Follows the blade for `duration` seconds.
static func follow(player: Player3D, duration: float) -> SwingArc3D:
	var arc: SwingArc3D = SwingArc3D.new()
	arc._player = player
	arc._left = duration
	player.get_parent().add_child(arc)
	return arc


func _ready() -> void:
	top_level = true
	process_priority = 10  # after the hand has moved
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	global_transform = Transform3D.IDENTITY
	mesh = ImmediateMesh.new()
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = SHADER
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The blade is put away or the swing broken off: what is in the air fades.
func let_go() -> void:
	_left = 0.0


func _process(delta: float) -> void:
	_time += delta
	_left -= delta
	if _left > 0.0 and is_instance_valid(_player) and _player.held_tool() != null:
		_hands.push_front(_player.tool_point(0.3))
		_tips.push_front(_player.tool_tip())
		_times.push_front(_time)
	while not _times.is_empty() and _time - _times[_times.size() - 1] > FADE:
		_times.pop_back()
		_hands.pop_back()
		_tips.pop_back()
	if _times.is_empty() and _left <= 0.0:
		queue_free()
		return
	_draw()


func _draw() -> void:
	var im: ImmediateMesh = mesh as ImmediateMesh
	im.clear_surfaces()
	var n: int = _times.size()
	if n < 2:
		return
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i: int in n - 1:
		for k: int in FINE + (1 if i == n - 2 else 0):
			var f: float = float(k) / FINE
			im.surface_set_color(Color(1, 1, 1, clampf(1.0 - (_time - lerpf(_times[i], _times[i + 1], f)) / FADE, 0.0, 1.0)))
			im.surface_set_uv(Vector2(0, 0))
			im.surface_add_vertex(_between(_hands, i, f))
			im.surface_set_uv(Vector2(0, 1))
			im.surface_add_vertex(_between(_tips, i, f))
	im.surface_end()


static func _between(points: Array[Vector3], i: int, f: float) -> Vector3:
	return points[i].cubic_interpolate(points[i + 1], points[maxi(i - 1, 0)], points[mini(i + 2, points.size() - 1)], f)
