class_name LiveStage
extends SubViewportContainer
## A little world of its own in a window, for one thing seen in 3D: a person who speaks (show_person), a chest, a piece of a
## house (show_thing). `still` = the picture is drawn only for a moment after a change (things that don't move cost nothing).

const FOV: float = 14.0
## A person's height is measured by where the bone of the head sits; the hero's kin have it here (m).
const HEAD: float = 1.6
## So much above that bone is seen of somebody shown by show_person (m).
const HAT: float = 0.28

var still: bool = false
var figure: Node3D

var _view: SubViewport
var _camera: Camera3D
var _moves: AnimationPlayer
var _left: float = 0.0
var _suns: Array[DirectionalLight3D] = []


func _init() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	var env: Environment = Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.66, 0.74)
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	_view.add_child(we)
	for l: Array in [[Vector3(-32, 34, 0), Color("#ffdcae"), 2.5], [Vector3(-18, -150, 0), Color("#ffb766"), 2.0], [Vector3(-10, -60, 0), Color("#8fb6ff"), 0.6]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[2] > 2.2
		sun.directional_shadow_max_distance = 14.0
		_view.add_child(sun)
		_suns.append(sun)
	_camera = Camera3D.new()
	_view.add_child(_camera)


func _process(delta: float) -> void:
	if still and _left > 0.0:
		_left -= delta
		if _left <= 0.0:
			_view.render_target_update_mode = SubViewport.UPDATE_DISABLED


## Draws again: always, or (`still`) for so many seconds.
func wake(seconds: float = 0.4) -> void:
	_left = seconds
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS


## Empty and asleep.
func clear() -> void:
	if figure != null:
		figure.queue_free()
	figure = null
	_moves = null
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED


func play(clip: String) -> void:
	if _moves != null and _moves.has_animation(clip) and _moves.current_animation != clip:
		_moves.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		_moves.play(clip, 0.3)


## Head and shoulders of one of the people, down to the belt.
func show_person(who: NpcDefinition) -> void:
	clear()
	if not ResourceLoader.exists(who.model_path()):
		return
	figure = (load(who.model_path()) as PackedScene).instantiate()
	_view.add_child(figure)
	if who.ghost:
		NpcActor3D.make_ghostly(figure)
	for i: int in _suns.size():  # a ghost has a light of its own
		_suns[i].light_energy = [2.5, 2.0, 0.6][i] * (0.22 if who.ghost else 1.0)
	CapeCloth.on(figure)
	_moves = figure.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var bones: Skeleton3D = figure.find_child("Skeleton3D", true, false) as Skeleton3D
	var bone: int = bones.find_bone("head") if bones != null else -1
	var head: Vector3 = Vector3(0, HEAD, 0)
	if bone >= 0:
		head = figure.global_transform.affine_inverse() * bones.global_transform * bones.get_bone_global_rest(bone).origin
	var k: float = head.y / HEAD * (1.0 if who.model.begins_with("npc_") else 1.7)  # beasts and goblins have big heads
	var body: MeshInstance3D = figure.find_child("Body", true, false) as MeshInstance3D
	if body != null and who.model.begins_with("npc_"):  # a tall hat fits in too, on a bent back as well
		k = maxf(k, (body.mesh.get_aabb().end.y - head.y) / HAT)
	_camera.fov = 27.0
	_camera.look_at_from_position(head + Vector3(0.45, 0.02, 2.1) * k, head + Vector3(0.0, -0.22, 0.0) * k)
	play("idle")
	wake()


## A small scene of the caller's own, seen from `from` to `to` (the caller moves and dresses what is in it).
func show_scene(it: Node3D, from: Vector3, to: Vector3, fov: float) -> void:
	clear()
	figure = it
	_view.add_child(it)
	_camera.fov = fov
	_camera.look_at_from_position(from, to)
	wake()


## A thing that fills the picture, turned by yaw, pitch and roll (degrees).
func show_thing(it: Node3D, turn: Vector3 = Vector3(28, 14, 0), fill: float = 0.88) -> void:
	clear()
	figure = Node3D.new()
	figure.add_child(it)
	figure.basis = Basis(Vector3.RIGHT, deg_to_rad(turn.y)) * Basis(Vector3.BACK, deg_to_rad(turn.z)) * Basis(Vector3.UP, deg_to_rad(turn.x))
	var lo: Vector3 = Vector3.INF
	var hi: Vector3 = -Vector3.INF
	var all: Array[Node] = it.find_children("*", "MeshInstance3D", true, false)
	if it is MeshInstance3D:
		all.append(it)
	for m: MeshInstance3D in all:
		var t: Transform3D = m.transform
		var up: Node = m.get_parent()
		while up is Node3D and up != figure:
			t = (up as Node3D).transform * t
			up = up.get_parent()
		var box: AABB = m.mesh.get_aabb()
		for k: int in 8:
			var c: Vector3 = figure.basis * (t * box.get_endpoint(k))
			lo = lo.min(c)
			hi = hi.max(c)
	figure.position = -(lo + hi) * 0.5
	var need: float = maxf(hi.y - lo.y, (hi.x - lo.x) * size.y / maxf(size.x, 1.0)) / fill
	_view.add_child(figure)
	_camera.fov = FOV
	_camera.look_at_from_position(Vector3(0, 0, need * 0.5 / tan(deg_to_rad(FOV * 0.5)) + (hi.z - lo.z) * 0.5), Vector3.ZERO)
	wake()
