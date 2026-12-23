class_name QuestMarker3D
extends Node3D
## The sign over a quest giver's head, seen from afar: a gold "!" = a quest to take, a gold "?" = a quest
## to hand in, a pale "?" = a quest taken, not done yet, a small gold diamond = a quest thing. A plain bold
## shape (quest_mark.gdshader, no font), rich gold with a soft glow and a little warm light on the head.
## Bobs slowly, always faces the camera, keeps its size on the screen within reason, grows upwards
## from just over the head (so it never covers it), and fades out close by (the name shows then).

const SHADER: Shader = preload("res://assets/shaders/world/quest_mark.gdshader")
const SIZE: float = 0.82  # the quad, metres at scale 1; the sign itself is about 0.5 m tall
const LIFT: float = 0.34  # from the node (just over the head) to the sign's middle, at scale 1
## The main story's blue (also MapView.STORY_BLUE).
const BLUE_TOP: Color = Color(0.62, 0.86, 1.0)
const BLUE_FOOT: Color = Color(0.12, 0.42, 0.95)
const BLUE_RIM: Color = Color(0.03, 0.12, 0.42)
const BLUE_GLOW: Color = Color(0.3, 0.62, 1.0)

## Which "?" (quest_mark.gdshader `q_style`).
static var q_style: int = 0

var kind: String = "":
	set(v):
		kind = v
		_apply()
## A sign of the main story: the same shapes in deep blue instead of gold.
var main: bool = false:
	set(v):
		main = v
		_apply()
var _sign: MeshInstance3D
var _mat: ShaderMaterial
var _lamp: OmniLight3D
var _t: float = 0.0


func _ready() -> void:
	_t = randf() * 10.0
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(SIZE, SIZE)
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	_mat.render_priority = 1
	_sign = MeshInstance3D.new()
	_sign.mesh = q
	_sign.material_override = _mat
	_sign.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_sign)
	_lamp = OmniLight3D.new()
	_lamp.omni_range = 2.8
	_lamp.shadow_enabled = false
	_lamp.light_color = Color(1.0, 0.76, 0.32)
	add_child(_lamp)
	_apply()


func _process(delta: float) -> void:
	_t += delta
	_sign.position.y = LIFT + sin(_t * 2.2) * 0.04
	var near: float = 1.0
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam != null:
		var d: float = cam.global_position.distance_to(global_position)
		scale = Vector3.ONE * clampf(d / 16.0, 0.8, 2.3) * (0.55 if kind == "thing" else 1.0)
		near = smoothstep(2.5, 5.0, d)
	var lit: bool = kind != "waiting"
	_mat.set_shader_parameter("fade", (1.0 if lit else 0.7) * near)
	_mat.set_shader_parameter("glow", (0.55 + 0.12 * sin(_t * 2.6)) if lit else 0.0)
	_lamp.light_energy = 0.8 * (0.92 + 0.08 * sin(_t * 2.6)) * near


func _apply() -> void:
	if _sign == null:
		return
	visible = kind != ""
	_mat.set_shader_parameter("q_style", q_style)
	_mat.set_shader_parameter("kind", {"offer": 0, "ready": 1, "waiting": 1, "thing": 2, "trade": 3}.get(kind, 0))
	var lit: bool = kind != "waiting"  # a quest taken but not done stays a quiet grey sign
	if main and lit:  # the main story: cold, deep blue, like the Waystone's light
		_mat.set_shader_parameter("top_col", BLUE_TOP)
		_mat.set_shader_parameter("foot_col", BLUE_FOOT)
		_mat.set_shader_parameter("rim_col", BLUE_RIM)
		_mat.set_shader_parameter("glow_col", BLUE_GLOW)
		_lamp.light_color = BLUE_GLOW
	else:
		_mat.set_shader_parameter("top_col", Color(1.0, 0.93, 0.36) if lit else (Color(0.8, 0.86, 0.94) if main else Color(0.86, 0.85, 0.8)))
		_mat.set_shader_parameter("foot_col", Color(1.0, 0.56, 0.04) if lit else (Color(0.5, 0.57, 0.66) if main else Color(0.6, 0.58, 0.54)))
		_mat.set_shader_parameter("rim_col", Color(0.72, 0.3, 0.0) if lit else Color(0.3, 0.29, 0.27))
		_mat.set_shader_parameter("glow_col", Color(1.0, 0.68, 0.12))
		_lamp.light_color = Color(1.0, 0.76, 0.32)
	_lamp.visible = lit
