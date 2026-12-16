class_name LightningBolt3D
extends Node3D
## The storm wand's bolt: a white-blue spark that streaks at its target
## (steering after it, so a marked enemy can't sidestep), a crackling jagged
## trail that re-forks every frame, blue light. Bursts on the target (damage
## through receive_hit), on trunks and rocks (physics layer 1), the ground or
## at the end of its range. Without a target it flies straight.

signal struck(at: Vector3, enemy: Node3D)

const TRAIL: int = 9
const WIDTH: float = 0.07

var damage: int = 3
var knockback: float = 1.5
var world: ForestWorld
var attacker: Node3D
## What it hunts (an Enemy3D or anything with receive_hit and is_dead).
var target: Node3D
var max_distance: float = 18.0
var critical: bool = false
## Leaps on to one more enemy near the first with this share of the damage (0 = does not).
var chain: float = 0.0
## How far it leaps (m).
const LEAP: float = 7.0

var _velocity: Vector3 = Vector3.ZERO
var _speed: float = 28.0
var _travelled: float = 0.0
var _done: bool = false
var _history: Array[Vector3] = []
var _trail: MeshInstance3D
var _mesh: ImmediateMesh
var _core: MeshInstance3D
var _light: OmniLight3D

static var _trail_mat: StandardMaterial3D
static var _core_mat: StandardMaterial3D
static var _spark_mesh: QuadMesh
static var _spark_mat: StandardMaterial3D


func _ready() -> void:
	_init_shared()
	_core = MeshInstance3D.new()
	var s: SphereMesh = SphereMesh.new()
	s.radius = 0.09
	s.height = 0.18
	s.radial_segments = 10
	s.rings = 5
	_core.mesh = s
	_core.material_override = _core_mat
	_core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_core)
	_light = OmniLight3D.new()
	_light.light_color = Color(0.55, 0.75, 1.0)
	_light.light_energy = 3.0
	_light.omni_range = 4.0
	add_child(_light)
	_mesh = ImmediateMesh.new()
	_trail = MeshInstance3D.new()
	_trail.mesh = _mesh
	_trail.material_override = _trail_mat
	_trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_trail.top_level = true
	add_child(_trail)


## Fires from `from` towards `at` (the target's chest, or straight ahead).
func launch(from: Vector3, at: Vector3, speed: float) -> void:
	global_position = from
	_speed = speed
	_velocity = (at - from).normalized() * speed
	_history = [from]


func _physics_process(delta: float) -> void:
	if _done:
		return
	if _target_ok():
		var want: Vector3 = (_aim_point() - global_position).normalized() * _speed
		_velocity = _velocity.lerp(want, clampf(delta * 14.0, 0.0, 1.0)).normalized() * _speed
	var from: Vector3 = global_position
	var to: Vector3 = from + _velocity * delta
	_travelled += _velocity.length() * delta
	_light.light_energy = 2.4 + randf() * 1.6
	if _target_ok():
		var aim: Vector3 = _aim_point()
		if Geometry3D.get_closest_point_to_segment(aim, from, to).distance_to(aim) <= 0.5:
			var hit: HitInfo = HitInfo.new(damage, Vector2(from.x, from.z), knockback, attacker)
			hit.critical = critical
			target.call("receive_hit", hit)
			if chain > 0.0:
				_leap(aim)
			_burst(aim, target)
			return
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty():
		_burst(r["position"], null)
		return
	global_position = to
	_history.push_front(to)
	if _history.size() > TRAIL:
		_history.pop_back()
	if (world != null and to.y < world.height_at(to.x, to.z)) or _travelled > max_distance:
		_burst(to, null)


func _process(_delta: float) -> void:
	_draw_trail()


func _draw_trail() -> void:
	_mesh.clear_surfaces()
	if _history.size() < 2:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	var eye: Vector3 = cam.global_position if cam else global_position + Vector3.UP * 10.0
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i: int in _history.size():
		var p: Vector3 = _history[i]
		var nxt: Vector3 = _history[mini(i + 1, _history.size() - 1)]
		var prv: Vector3 = _history[maxi(i - 1, 0)]
		var along: Vector3 = (prv - nxt).normalized()
		var side: Vector3 = along.cross((eye - p).normalized()).normalized()
		if i > 0 and i < _history.size() - 1:
			p += side * randf_range(-0.14, 0.14) + Vector3.UP * randf_range(-0.08, 0.08)
		var f: float = 1.0 - float(i) / float(_history.size() - 1)
		var w: float = WIDTH * (0.35 + 0.65 * f)
		_mesh.surface_set_color(Color(0.85, 0.93, 1.0, f))
		_mesh.surface_add_vertex(p + side * w)
		_mesh.surface_set_color(Color(0.85, 0.93, 1.0, f))
		_mesh.surface_add_vertex(p - side * w)
	_mesh.surface_end()


## A weaker bolt goes on to the nearest other enemy.
func _leap(from: Vector3) -> void:
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), Vector2(from.x, from.z), Vector2.ZERO, LEAP):
		if e == target or not e.is_hostile():
			continue
		var next: LightningBolt3D = LightningBolt3D.new()
		next.damage = maxi(1, roundi(damage * chain))
		next.knockback = knockback * 0.5
		next.world = world
		next.attacker = attacker
		next.target = e
		next.max_distance = LEAP + 4.0
		get_parent().add_child(next)
		next.launch(from, e.global_position + Vector3(0.0, 0.7, 0.0), _speed)
		return


func _burst(at: Vector3, enemy: Node3D) -> void:
	_done = true
	global_position = at
	_core.visible = false
	_history = [at]
	_mesh.clear_surfaces()
	var p: CPUParticles3D = CPUParticles3D.new()
	p.mesh = _spark_mesh
	p.material_override = _spark_mat
	p.amount = 34
	p.lifetime = 0.35
	p.one_shot = true
	p.explosiveness = 1.0
	p.local_coords = false
	p.spread = 180.0
	p.initial_velocity_min = 3.0
	p.initial_velocity_max = 7.0
	p.gravity = Vector3(0.0, -6.0, 0.0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.6
	var grad: Gradient = Gradient.new()
	grad.set_color(0, Color(0.95, 0.98, 1.0, 1.0))
	grad.set_color(1, Color(0.3, 0.5, 1.0, 0.0))
	p.color_ramp = grad
	add_child(p)
	p.emitting = true
	_light.light_energy = 7.0
	var tw: Tween = create_tween()
	tw.tween_property(_light, "light_energy", 0.0, 0.3)
	tw.tween_interval(0.3)
	tw.tween_callback(queue_free)
	struck.emit(at, enemy)


func _target_ok() -> bool:
	return target != null and is_instance_valid(target) and not bool(target.call("is_dead"))


func _aim_point() -> Vector3:
	return target.global_position + Vector3(0.0, 0.7, 0.0)


static func _init_shared() -> void:
	if _trail_mat != null:
		return
	_trail_mat = StandardMaterial3D.new()
	_trail_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_trail_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_trail_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_trail_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_trail_mat.vertex_color_use_as_albedo = true
	_trail_mat.albedo_color = Color(1.4, 1.6, 2.0)
	_core_mat = StandardMaterial3D.new()
	_core_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_core_mat.albedo_color = Color(0.9, 0.95, 1.0)
	_core_mat.emission_enabled = true
	_core_mat.emission = Color(0.6, 0.8, 1.0)
	_core_mat.emission_energy_multiplier = 5.0
	_spark_mesh = QuadMesh.new()
	_spark_mesh.size = Vector2(0.08, 0.08)
	_spark_mat = StandardMaterial3D.new()
	_spark_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_spark_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	_spark_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_spark_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_spark_mat.vertex_color_use_as_albedo = true
