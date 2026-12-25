class_name WaystoneTravel
extends Node
## Home by the Waystone (the old people's stone by the homestead, `scatter.sites["waystone"]`):
## a click on its sign on the full map starts it. The hero stands still in rising blue light
## (GATHER seconds; a blow breaks it), blue mist closes round him like an eye (waystone_veil.gdshader),
## he stands by the stone, and the eye opens again round him over a ring of blue and a burst of sparks.
## Looks only plus the move; nothing to save.

signal started
signal arrived
signal broken
## The Waystone does not know the hero yet (the main story's Chapter I tunes it).
signal refused

const BLUE: Color = Color(0.45, 0.76, 1.0)
const GATHER: float = 1.6
const VEIL_IN: float = 0.7
const VEIL_OUT: float = 0.9
const VEIL: Shader = preload("res://assets/shaders/fx/waystone_veil.gdshader")
## Where the hero comes to stand, from the stone (in front of it, towards the camera).
const ARRIVE: Vector2 = Vector2(0.0, 3.4)

var player: Player3D
var world: ForestWorld
var camera: FollowCamera3D
var busy: bool = false
## "gather", "veil", "arrive" or "" – where the journey is (for pictures and tests).
var phase: String = ""
var _veil: ColorRect
var _light: OmniLight3D
var _rising: CPUParticles3D
var _broken: bool = false
## Whether the stone knows the hero (main: the main story's "The Waystone Wakes" is done, or the story is off).
var allowed: Callable = func() -> bool: return true


func setup(p: Player3D, w: ForestWorld, cam: FollowCamera3D) -> void:
	player = p
	world = w
	camera = cam
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 30
	add_child(layer)
	_veil = ColorRect.new()
	_veil.color = Color(0.78, 0.9, 1.0, 0.0)
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.material = _veil_material()
	layer.add_child(_veil)
	player.health.damaged.connect(func(_hit: HitInfo) -> void:
		if busy:
			_broken = true)


## Where the Waystone stands (x, z), or null before the world has it.
func stone() -> Variant:
	return world.scatter.sites.get("waystone")


func can_travel() -> bool:
	return not busy and stone() != null and not player.health.is_dead()


## The whole journey home; awaitable.
func travel() -> void:
	if not allowed.call():
		refused.emit()
		return
	if not can_travel():
		return
	busy = true
	_broken = false
	started.emit()
	player.move_scale = 0.0
	phase = "gather"
	_gather_fx()
	var t: float = 0.0
	while t < GATHER:
		await get_tree().process_frame
		t += get_process_delta_time()
		_light.light_energy = 0.4 + 3.6 * (t / GATHER)
		if _broken:
			_end_fx()
			player.move_scale = 1.0
			busy = false
			phase = ""
			broken.emit()
			return
	SkillFx.wave(world, player.global_position, 2.2, BLUE, 0.5)
	phase = "veil"
	await _veil_to(1.0, VEIL_IN)
	_end_fx()
	if camera == null:  # main makes the camera after the map
		camera = get_viewport().get_camera_3d() as FollowCamera3D
	var s: Vector2 = stone()
	var at: Vector2 = s + ARRIVE
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	player.velocity = Vector3.ZERO
	player.reset_physics_interpolation()
	if camera:
		camera.snap()
	for i: int in 2:  # the jump leaves the interpolated body behind for a tick: snap again once it has caught up
		await get_tree().physics_frame
	player.reset_physics_interpolation()
	await get_tree().process_frame
	if camera:
		camera.snap()
	await get_tree().process_frame
	phase = "arrive"
	_arrive_fx(Vector3(at.x, world.height_at(at.x, at.y), at.y))
	await _veil_to(0.0, VEIL_OUT)
	player.move_scale = 1.0
	busy = false
	phase = ""
	arrived.emit()


func _gather_fx() -> void:
	_rising = SkillFx.rising(player, 0.75, Color(BLUE, 0.95), 46)
	_rising.initial_velocity_min = 0.9
	_rising.initial_velocity_max = 2.0
	_light = OmniLight3D.new()
	_light.light_color = BLUE
	_light.omni_range = 5.0
	_light.light_energy = 0.4
	_light.position = Vector3(0, 1.2, 0)
	player.add_child(_light)
	SkillFx.ward(player, GATHER + 0.4, BLUE)


func _end_fx() -> void:
	if is_instance_valid(_rising):
		_rising.emitting = false
		var r: CPUParticles3D = _rising
		get_tree().create_timer(1.6).timeout.connect(r.queue_free)
	if is_instance_valid(_light):
		_light.queue_free()


func _arrive_fx(at: Vector3) -> void:
	SoundPlayer.at("waystone_arrive", at)
	SkillFx.wave(world, at, 3.2, BLUE, 0.9)
	SkillFx.sparks(world, at + Vector3.UP * 1.0, Color(0.7, 0.9, 1.0), 40, 5.0)
	var glow: OmniLight3D = OmniLight3D.new()
	glow.light_color = BLUE
	glow.omni_range = 7.0
	glow.light_energy = 4.0
	world.add_child(glow)
	glow.global_position = at + Vector3.UP * 1.4
	var tw: Tween = glow.create_tween()
	tw.tween_property(glow, "light_energy", 0.0, 1.4)
	tw.tween_callback(glow.queue_free)


## Where the hero is on the screen, for the veil.
func _follow_hero() -> void:
	var m: ShaderMaterial = _veil.material as ShaderMaterial
	var vp: Vector2 = get_viewport().get_visible_rect().size
	m.set_shader_parameter("aspect", vp.x / vp.y)
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam != null and is_instance_valid(player):
		m.set_shader_parameter("centre", cam.unproject_position(player.global_position + Vector3.UP * 1.0) / vp)


func veil() -> float:
	return (_veil.material as ShaderMaterial).get_shader_parameter("amount")


func _veil_to(a: float, time: float) -> void:
	var tw: Tween = _veil.create_tween()
	tw.tween_method(func(v: float) -> void:
		_follow_hero()
		(_veil.material as ShaderMaterial).set_shader_parameter("amount", v),
		(_veil.material as ShaderMaterial).get_shader_parameter("amount"), a, time).set_trans(Tween.TRANS_SINE)
	await tw.finished


func _veil_material() -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = VEIL
	m.set_shader_parameter("amount", 0.0)
	return m
