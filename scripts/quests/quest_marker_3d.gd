class_name QuestMarker3D
extends Node3D
## The sign over a quest giver's head, seen from afar: a gold "!" = a quest to take, a gold "?" = a quest
## to hand in, a pale "?" = a quest taken, not done yet. Bobs slowly, always faces the camera,
## keeps its size on the screen within reason, and fades out close by (the name shows then).

const GOLD: Color = Color(1.0, 0.8, 0.32)
const PALE: Color = Color(0.78, 0.76, 0.7, 0.75)

var kind: String = "":
	set(v):
		kind = v
		_apply()
var _label: Label3D
var _t: float = 0.0


func _ready() -> void:
	_label = Label3D.new()
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.font = MapView.map_font()
	_label.font_size = 150
	_label.outline_size = 34
	_label.outline_modulate = Color(0.08, 0.05, 0.02, 0.9)
	_label.pixel_size = 0.0034
	_label.no_depth_test = false
	_label.fixed_size = false
	_label.shaded = false
	add_child(_label)
	_apply()


func _process(delta: float) -> void:
	_t += delta
	_label.position.y = sin(_t * 2.2) * 0.06
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam != null:
		var d: float = cam.global_position.distance_to(global_position)
		scale = Vector3.ONE * clampf(d / 14.0, 0.8, 3.2) * (0.55 if kind == "thing" else 1.0)
		_label.modulate.a = (1.0 if kind != "waiting" else PALE.a) * smoothstep(2.5, 5.0, d)


func _apply() -> void:
	if _label == null:
		return
	visible = kind != ""
	_label.text = {"offer": "!", "ready": "?", "waiting": "?", "thing": "◆"}.get(kind, "")
	_label.modulate = PALE if kind == "waiting" else GOLD
