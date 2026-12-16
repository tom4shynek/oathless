class_name TitleBackdrop
extends Node3D
## The living picture behind the menu: a giant bear on a path in the dark wood.
## It breathes, its breath smokes in the cold, it follows the pointer with its
## head (or looks about by itself), fireflies wander round it, the camera drifts.

## See TitleStage. +Z is towards the camera.
static var SCENE: Dictionary = {
	"live": true, "half_view": 38.0, "shadows": 26.0,
	"from": Vector3(-0.2, 1.3, 7.4), "to": Vector3(0.1, 1.35, 0.0), "fov": 34.0, "ring": 9.0, "path": 2.6, "tree_count": 160,
	"trees": ["twisted_01", "twisted_02", "snag_01", "spruce_01", "fir_01"],
	"sky": [Color("#070b0c"), Color("#1c2a2c"), 0.6, 0.2], "ambient": [Color("#4c5c64"), 0.4], "fog": [Color("#1c2a2c"), 0.02, 0.4], "haze": 0.014,
	"suns": [[Vector3(-30, 160, 0), Color("#a8c8c8"), 0.9, 1.6]],
	"objects": [["wolf_bones_01", -1.4, 1.6, 0], ["boulder_03", 4.6, -2.0, 40]],
	"beings": [["giant_bear", 1.75, -0.4, -34, 1.0, "idle", 0.6]],
	"motes": [[Vector3(0.5, 1.4, 1.0), Vector3(4, 1.4, 3), 45, 0.012, Color("#ffe2a8"), 1.6, 0.02]],
	"keys": [[Vector3(-3.0, 3.4, 6.0), Vector3(1.6, 1.1, 0.0), Color("#ffe0b8"), 9.0, 22.0], [Vector3(5.0, 4.0, -3.0), Vector3(1.6, 1.4, 0.0), Color("#8fc8d8"), 10.0, 30.0]],
}
## How far the camera drifts by itself and with the pointer, in metres.
const DRIFT: Vector2 = Vector2(0.07, 0.04)
const LEAN: Vector2 = Vector2(0.14, 0.06)

var stage: TitleStage
var fireflies: Fireflies3D
var bear: Node3D
var look: HeadLook
var _anim: AnimationPlayer
var _breath: GPUParticles3D
var _time: float = 0.0
var _pointer: Vector2 = Vector2.ZERO  # smoothed, -1 .. 1 from the middle
var _last_mouse: Vector2 = Vector2.INF
var _still: float = 100.0  # seconds since the pointer moved
var _next_breath: float = 1.5
var _push: float = 0.0  # the camera goes closer when the bear attacks


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	stage = TitleStage.new()
	add_child(stage)
	stage.build(SCENE)
	bear = stage.figures[0]
	_anim = bear.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var skeleton: Skeleton3D = bear.find_child("Skeleton3D", true, false) as Skeleton3D
	look = HeadLook.new()
	skeleton.add_child(look)
	var mouth: BoneAttachment3D = BoneAttachment3D.new()
	skeleton.add_child(mouth)
	mouth.bone_name = "head"
	_breath = _make_breath()
	mouth.add_child(_breath)
	fireflies = Fireflies3D.new()
	add_child(fireflies)
	fireflies.position = Vector3(0.6, 0.0, 1.6)


func _process(delta: float) -> void:
	_time += delta
	_follow_pointer(delta)
	var drift: Vector2 = Vector2(sin(_time * 0.23), sin(_time * 0.31 + 1.0)) * DRIFT
	var from: Vector3 = SCENE["from"]
	from += Vector3(drift.x + _pointer.x * LEAN.x, drift.y - _pointer.y * LEAN.y, 0.0)
	stage.camera.look_at_from_position(from.lerp(bear.position + Vector3(-0.4, 1.3, 1.2), _push * 0.22), (SCENE["to"] as Vector3) + Vector3(_push * 0.5, 0.0, 0.0))
	_next_breath -= delta
	if _next_breath <= 0.0:
		_next_breath = 3.1
		_breath.restart()


## The bear strikes at the one who woke it. Returns the seconds until the dark should come.
func roar() -> float:
	look.amount = 0.0
	_anim.play(&"attack", 0.15)
	_next_breath = 0.25
	create_tween().tween_property(self, "_push", 1.0, 0.9).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	return 1.0


func _follow_pointer(delta: float) -> void:
	var view: Viewport = get_viewport()
	var size: Vector2 = view.get_visible_rect().size
	var mouse: Vector2 = view.get_mouse_position()
	if _last_mouse == Vector2.INF:
		_last_mouse = mouse
	_still = 0.0 if mouse.distance_to(_last_mouse) > 2.0 else _still + delta
	_last_mouse = mouse
	var inside: bool = view.get_visible_rect().has_point(mouse)
	var to: Vector2 = (mouse / size * 2.0 - Vector2.ONE) if inside else Vector2.ZERO
	_pointer = _pointer.lerp(to, 1.0 - exp(-2.2 * delta))
	if _still < 5.0 and inside:
		# Where the pointer is, seen from the bear's head (right of the middle).
		look.want(Vector2(clampf((to.x - 0.22) * 0.75, -0.55, 0.5), clampf((to.y - 0.0) * 0.3, -0.22, 0.28)))
	else:  # nobody there: it looks about
		look.want(Vector2(sin(_time * 0.25) * 0.28 + sin(_time * 0.55) * 0.08, sin(_time * 0.2 + 2.0) * 0.09))


func _make_breath() -> GPUParticles3D:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.direction = Vector3(-0.35, -0.12, 1.0)
	pm.spread = 19.0
	pm.initial_velocity_min = 0.25
	pm.initial_velocity_max = 1.0
	pm.damping_min = 0.5
	pm.damping_max = 0.8
	pm.gravity = Vector3(0.05, 0.14, 0.0)
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.06
	var grow: Curve = Curve.new()
	grow.add_point(Vector2(0.0, 0.25))
	grow.add_point(Vector2(1.0, 1.0))
	var size: CurveTexture = CurveTexture.new()
	size.curve = grow
	pm.scale_curve = size
	pm.scale_min = 0.6
	pm.scale_max = 1.2
	var fade: Gradient = Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0.0))
	fade.add_point(0.15, Color(1, 1, 1, 1.0))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0.0))
	var ramp: GradientTexture1D = GradientTexture1D.new()
	ramp.gradient = fade
	pm.color_ramp = ramp
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.vertex_color_use_as_albedo = true
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.albedo_color = Color(0.62, 0.72, 0.74, 0.075)
	mat.albedo_texture = Fireflies3D.soft_dot()
	mat.proximity_fade_enabled = true
	mat.proximity_fade_distance = 0.3
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2.ONE * 0.36
	quad.material = mat
	var p: GPUParticles3D = GPUParticles3D.new()
	p.amount = 34
	p.lifetime = 1.7
	p.explosiveness = 0.3
	p.one_shot = true
	p.emitting = false
	p.process_material = pm
	p.draw_pass_1 = quad
	p.top_level = true
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


## Keeps the breath at the muzzle: top level, so that it is blown the same way whatever the head does.
func _physics_process(_delta: float) -> void:
	if _breath != null and _breath.is_inside_tree():
		_breath.global_position = muzzle()
		_breath.global_rotation.y = bear.global_rotation.y


func muzzle() -> Vector3:
	var head: Node3D = _breath.get_parent() as Node3D
	return head.global_position + bear.global_basis.z * 0.62 + Vector3.DOWN * 0.18


## Turns the neck and the head on top of whatever the animation does.
class HeadLook extends SkeletonModifier3D:
	const BONES: Array[String] = ["neck", "head"]
	const PACE: float = 1.5
	## 0 = the animation alone.
	var amount: float = 1.0
	var turn: Vector2 = Vector2.ZERO  # radians: to its left, down
	var _to: Vector2 = Vector2.ZERO
	var _aim: Vector2 = Vector2.ZERO
	var _part: float = 0.0

	func want(to: Vector2) -> void:
		_to = to

	func _process_modification_with_delta(delta: float) -> void:
		# Twice smoothed: a heavy head starts slowly and settles slowly.
		_aim = _aim.lerp(_to, 1.0 - exp(-PACE * delta))
		turn = turn.lerp(_aim, 1.0 - exp(-PACE * delta))
		_part = move_toward(_part, amount, delta * 4.0)
		var skeleton: Skeleton3D = get_skeleton()
		for name: String in BONES:
			var bone: int = skeleton.find_bone(name)
			var pose: Transform3D = skeleton.get_bone_global_pose(bone)
			pose.basis = Basis(Vector3.UP, turn.x * _part * 0.5) * Basis(Vector3.RIGHT, turn.y * _part * 0.5) * pose.basis
			skeleton.set_bone_global_pose(bone, pose)
