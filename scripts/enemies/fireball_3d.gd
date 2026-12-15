class_name Fireball3D
extends Node3D
## Anything an enemy throws or spits: flies straight (no homing – it can be
## dodged), bursts on the player (damage through receive_hit), on trunks and
## rocks (physics layer 1), on the ground or after `lifetime`. `style` picks
## the look: a goblin mage's fire, a shaman's crystal, a spider's web or venom,
## a bandit's knife.

signal exploded(at: Vector3, hit_player: bool)

const RADIUS: float = 0.17
## Player body: a hit within this of their chest.
const HIT_RADIUS: float = 0.55

## style -> ball colour, glow, light, sparks (bright, dying), ball size
const STYLES: Dictionary = {
	"fire": [Color(1.0, 0.75, 0.35), Color(1.0, 0.5, 0.15), 2.4, Color(1.0, 0.9, 0.5), Color(0.6, 0.12, 0.02), 1.0],
	"crystal": [Color(0.85, 0.6, 1.0), Color(0.6, 0.25, 1.0), 2.2, Color(0.9, 0.7, 1.0), Color(0.3, 0.05, 0.6), 0.85],
	"venom": [Color(0.6, 0.9, 0.25), Color(0.35, 0.8, 0.1), 0.9, Color(0.7, 1.0, 0.3), Color(0.15, 0.35, 0.02), 0.8],
	"web": [Color(0.92, 0.94, 0.95), Color(0.5, 0.55, 0.6), 0.3, Color(1.0, 1.0, 1.0, 0.8), Color(0.7, 0.75, 0.8), 1.15],
	"knife": [Color(0.6, 0.62, 0.65), Color(0, 0, 0), 0.0, Color(0.8, 0.8, 0.8, 0.25), Color(0.5, 0.5, 0.5), 1.0],
}

var style: String = "fire"
var damage: int = 4
## Left behind by the hit (HitInfo): poison points; a slow for slow_time seconds.
var poison: int = 0
var slow_time: float = 0.0
var slow_scale: float = 1.0
var world: ForestWorld
var source: Node3D
var target: Player3D
var lifetime: float = 2.6

var _velocity: Vector3 = Vector3.ZERO
var _age: float = 0.0
var _done: bool = false
var _light: OmniLight3D
var _core: MeshInstance3D
var _trail: CPUParticles3D

static var _spark_mesh: QuadMesh
static var _spark_mat: StandardMaterial3D
static var _core_mats: Dictionary = {}  # style -> StandardMaterial3D


func _ready() -> void:
	_init_shared()
	_core = MeshInstance3D.new()
	if style == "knife":
		var blade: PrismMesh = PrismMesh.new()
		blade.size = Vector3(0.07, 0.42, 0.015)
		_core.mesh = blade
	else:
		var sphere: SphereMesh = SphereMesh.new()
		sphere.radius = RADIUS * float(STYLES[style][5])
		sphere.height = sphere.radius * 2.0
		sphere.radial_segments = 16
		sphere.rings = 8
		_core.mesh = sphere
	_core.material_override = _core_material(style)
	_core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_core)
	_light = OmniLight3D.new()
	_light.light_color = STYLES[style][1]
	_light.light_energy = STYLES[style][2]
	_light.visible = float(STYLES[style][2]) > 0.0
	_light.omni_range = 4.5
	add_child(_light)
	_trail = _sparks(46, 0.55, false)
	_trail.emitting = true
	add_child(_trail)


## Fires from `from` towards `at`.
func launch(from: Vector3, at: Vector3, speed: float) -> void:
	global_position = from
	_velocity = (at - from).normalized() * speed
	rotation.y = atan2(_velocity.x, _velocity.z)


func _physics_process(delta: float) -> void:
	if _done:
		return
	_age += delta
	var from: Vector3 = global_position
	var to: Vector3 = from + _velocity * delta
	if style == "knife":
		_core.rotation.x = _age * 22.0
	else:
		_core.scale = Vector3.ONE * (1.0 + 0.12 * sin(_age * 40.0))
		_light.light_energy = float(STYLES[style][2]) * (0.92 + 0.2 * sin(_age * 31.0))
	# The player?
	if target != null and is_instance_valid(target) and not target.is_dead():
		var chest: Vector3 = target.global_position + Vector3(0.0, 0.95, 0.0)
		if Geometry3D.get_closest_point_to_segment(chest, from, to).distance_to(chest) <= HIT_RADIUS:
			var hit: HitInfo = HitInfo.new(damage, Vector2(from.x, from.z), 3.5, source)
			hit.poison = poison
			hit.slow_time = slow_time
			hit.slow_scale = slow_scale
			target.receive_hit(hit)
			_explode(Geometry3D.get_closest_point_to_segment(chest, from, to), true)
			return
	# Trunks and rocks.
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty():
		_explode(r["position"], false)
		return
	global_position = to
	if (world != null and to.y < world.height_at(to.x, to.z) + 0.05) or _age >= lifetime:
		_explode(to, false)


func _explode(at: Vector3, hit_player: bool) -> void:
	_done = true
	global_position = at
	_core.visible = false
	_trail.emitting = false
	var burst: CPUParticles3D = _sparks(40, 0.6, true)
	add_child(burst)
	burst.emitting = true
	var tw: Tween = create_tween()
	_light.light_energy = float(STYLES[style][2]) * 2.0
	tw.tween_property(_light, "light_energy", 0.0, 0.45)
	tw.tween_interval(0.5)
	tw.tween_callback(queue_free)
	exploded.emit(at, hit_player)


func _sparks(n: int, life: float, burst: bool) -> CPUParticles3D:
	var p: CPUParticles3D = CPUParticles3D.new()
	p.mesh = _spark_mesh
	p.material_override = _spark_mat
	p.amount = n
	p.lifetime = life
	p.local_coords = false
	p.one_shot = burst
	p.explosiveness = 0.95 if burst else 0.0
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = 2.5 if burst else 0.2
	p.initial_velocity_max = 5.5 if burst else 0.8
	p.gravity = Vector3(0.0, 1.5 if not burst else -3.0, 0.0)
	p.damping_min = 2.0
	p.damping_max = 4.0
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.4 if not burst else 2.0
	var curve: Curve = Curve.new()
	curve.add_point(Vector2(0.0, 1.0))
	curve.add_point(Vector2(1.0, 0.0))
	p.scale_amount_curve = curve
	var grad: Gradient = Gradient.new()
	grad.set_color(0, STYLES[style][3])
	grad.set_color(1, Color(STYLES[style][4], 0.0))
	p.color_ramp = grad
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = RADIUS * 0.8
	return p


static func _init_shared() -> void:
	if _spark_mesh != null:
		return
	_spark_mesh = QuadMesh.new()
	_spark_mesh.size = Vector2(0.12, 0.12)
	_spark_mat = StandardMaterial3D.new()
	_spark_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_spark_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	_spark_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_spark_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_spark_mat.vertex_color_use_as_albedo = true
	var g: Gradient = Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var tex: GradientTexture2D = GradientTexture2D.new()
	tex.gradient = g
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(0.5, 0.0)
	_spark_mat.albedo_texture = tex


static func _core_material(of_style: String) -> StandardMaterial3D:
	if not _core_mats.has(of_style):
		var m: StandardMaterial3D = StandardMaterial3D.new()
		m.albedo_color = STYLES[of_style][0]
		if of_style == "knife":
			m.metallic = 0.8
			m.roughness = 0.35
		else:
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.emission_enabled = true
			m.emission = STYLES[of_style][1]
			m.emission_energy_multiplier = 4.0
		_core_mats[of_style] = m
	return _core_mats[of_style]
