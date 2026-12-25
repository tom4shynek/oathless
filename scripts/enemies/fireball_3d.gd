class_name Fireball3D
extends Node3D
## Anything an enemy throws or spits: flies straight (no homing – it can be
## dodged), bursts on the player (damage through receive_hit), on trunks and
## rocks (physics layer 1), on the ground or after `lifetime`. `style` picks
## the look: a goblin mage's fire, a shaman's crystal, a spider's web or venom,
## a bandit's knife. Fire and crystal burn (flame.gdshader): a head with a licking
## tail, and a burst with a flash, a wave on the ground, embers and smoke.

signal exploded(at: Vector3, hit_player: bool)

const RADIUS: float = 0.17
## Player body: a hit within this of their chest.
const HIT_RADIUS: float = 0.55

## style -> ball colour, glow, light, sparks (bright, dying), ball size
const STYLES: Dictionary = {
	"fire": [Color(1.0, 0.75, 0.35), Color(1.0, 0.5, 0.15), 2.4, Color(1.0, 0.42, 0.06), Color(0.6, 0.08, 0.0), 1.0],
	"crystal": [Color(0.85, 0.6, 1.0), Color(0.6, 0.25, 1.0), 2.2, Color(0.6, 0.25, 1.0), Color(0.3, 0.05, 0.6), 0.85],
	"venom": [Color(0.6, 0.9, 0.25), Color(0.35, 0.8, 0.1), 0.9, Color(0.3, 0.6, 0.04), Color(0.15, 0.35, 0.02), 0.8],
	"web": [Color(0.92, 0.94, 0.95), Color(0.5, 0.55, 0.6), 0.3, Color(1.0, 1.0, 1.0, 0.8), Color(0.7, 0.75, 0.8), 1.15],
	"knife": [Color(0.6, 0.62, 0.65), Color(0, 0, 0), 0.0, Color(0.8, 0.8, 0.8, 0.25), Color(0.5, 0.5, 0.5), 1.0],
}

## Styles that burn: hot, body, rim.
const FLAMES: Dictionary = {
	"fire": [Color(1.0, 0.82, 0.22), Color(1.0, 0.36, 0.0), Color(0.42, 0.03, 0.0)],
	"crystal": [Color(0.85, 0.62, 1.0), Color(0.5, 0.12, 1.0), Color(0.14, 0.01, 0.42)],
}
const FLAME_SHADER: Shader = preload("res://assets/shaders/fx/flame.gdshader")
## The ball of fire of a burst: how long (s), how wide (m, half).
const BURST_TIME: float = 0.42
const BURST_SIZE: float = 1.25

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
## Flies through trunks and crowns (a falling star).
var ghost: bool = false

var _velocity: Vector3 = Vector3.ZERO
var _age: float = 0.0
var _done: bool = false
var _light: OmniLight3D
var _core: MeshInstance3D
var _trail: CPUParticles3D
var _flame: MeshInstance3D

static var _spark_mesh: QuadMesh
static var _smoke_mesh: QuadMesh
static var _spark_mat: StandardMaterial3D
static var _core_mats: Dictionary = {}  # style -> StandardMaterial3D


func _ready() -> void:
	_init_shared()
	_core = MeshInstance3D.new()
	if style == "knife":
		var blade: PrismMesh = PrismMesh.new()
		blade.size = Vector3(0.07, 0.42, 0.015)
		_core.mesh = blade
	elif style == "crystal":  # a shard in the violet fire
		var shard: SphereMesh = SphereMesh.new()
		shard.radius = 0.1
		shard.height = 0.46
		shard.radial_segments = 5
		shard.rings = 1
		_core.mesh = shard
		_core.rotation.x = PI * 0.5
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
	if FLAMES.has(style):
		_core.visible = style == "crystal"
		_flame = _burning()
		add_child(_flame)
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
	if FLAMES.has(style):
		SoundPlayer.at("fireball", from)
	elif style == "knife":
		SoundPlayer.at("dagger_swing", from)
	rotation.y = atan2(_velocity.x, _velocity.z)
	reset_physics_interpolation()
	if _flame != null:
		(_flame.material_override as ShaderMaterial).set_shader_parameter("way", _velocity.normalized())


func _physics_process(delta: float) -> void:
	if _done:
		return
	_age += delta
	var from: Vector3 = global_position
	var to: Vector3 = from + _velocity * delta
	if style == "knife":
		_core.rotation.x = _age * 22.0
	elif style == "crystal":
		_core.rotation.z = _age * 9.0
	else:
		_core.scale = Vector3.ONE * (1.0 + 0.12 * sin(_age * 40.0))
	if style != "knife":
		_light.light_energy = float(STYLES[style][2]) * (0.92 + 0.2 * sin(_age * 31.0))
	# The player?
	if target != null and is_instance_valid(target) and not target.is_dead():
		var chest: Vector3 = target.global_position + Vector3(0.0, 0.95, 0.0)
		if Geometry3D.get_closest_point_to_segment(chest, from, to).distance_to(chest) <= HIT_RADIUS:
			var hit: HitInfo = HitInfo.new(damage, Vector2(from.x, from.z), 3.5, source if is_instance_valid(source) else null)  # the caster may be dead by now
			hit.poison = poison
			hit.slow_time = slow_time
			hit.slow_scale = slow_scale
			target.receive_hit(hit)
			_explode(Geometry3D.get_closest_point_to_segment(chest, from, to), true)
			return
	# Trunks and rocks.
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty() and not ghost:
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
	if _flame != null:
		_burst()
	var tw: Tween = create_tween()
	_light.light_energy = float(STYLES[style][2]) * (2.6 if _flame != null else 2.0)
	tw.tween_property(_light, "light_energy", 0.0, 0.45)
	tw.tween_interval(0.6)
	tw.tween_callback(queue_free)
	if FLAMES.has(style):
		SoundPlayer.at("fireball_hit", at)
	exploded.emit(at, hit_player)


func _burning() -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = QuadMesh.new()
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = FLAME_SHADER
	m.render_priority = 1  # over its own smoke
	var colors: Array = FLAMES[style]
	m.set_shader_parameter("hot", colors[0])
	m.set_shader_parameter("body", colors[1])
	m.set_shader_parameter("rim", colors[2])
	m.set_shader_parameter("seed", randf() * 20.0)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 2.5
	return mi


## The flame swells and tears apart, a flash, a wave over the ground, smoke.
func _burst() -> void:
	var fire: ShaderMaterial = _flame.material_override as ShaderMaterial
	var flash: ShaderMaterial = LightningArc.ball(self, 2.2, 1.2).material_override as ShaderMaterial
	var ring: MeshInstance3D = LightningArc.ball(self, 0.5, 0.0, true)
	var wave: ShaderMaterial = ring.material_override as ShaderMaterial
	flash.set_shader_parameter("tint", FLAMES[style][1])
	wave.set_shader_parameter("tint", FLAMES[style][1])
	if world != null:
		ring.global_position.y = world.height_at(global_position.x, global_position.z) + 0.2
	ring.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	fire.set_shader_parameter("brightness", 1.6)
	var step: Callable = func(t: float) -> void:
		var out: float = 1.0 - pow(1.0 - t, 3.0)
		fire.set_shader_parameter("burst", t)
		fire.set_shader_parameter("size", Vector2.ONE * lerpf(0.45, BURST_SIZE, out))
		flash.set_shader_parameter("strength", 1.2 * pow(maxf(0.0, 1.0 - t * 2.2), 2.0))
		wave.set_shader_parameter("strength", 0.5 * pow(1.0 - t, 1.5))
		ring.scale = Vector3.ONE * lerpf(0.5, 3.0, out)
	step.call(0.0)
	var tw: Tween = create_tween()
	tw.tween_method(step, 0.0, 1.0, BURST_TIME)
	tw.tween_callback(_flame.hide)
	tw.tween_callback(ring.hide)
	add_child(_smoke())


func _smoke() -> CPUParticles3D:
	if _smoke_mesh == null:
		_smoke_mesh = QuadMesh.new()
		_smoke_mesh.size = Vector2(0.9, 0.9)
		_smoke_mesh.material = ForestFx._particle_material(ForestFx._dot_texture(Color(1, 1, 1, 0.6), Color(1, 1, 1, 0)), Color(0.1, 0.09, 0.09), 1.0, false)
	var p: CPUParticles3D = CPUParticles3D.new()
	p.mesh = _smoke_mesh
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.amount = 9
	p.lifetime = 0.85
	p.one_shot = true
	p.explosiveness = 0.8
	p.local_coords = false
	p.spread = 70.0
	p.direction = Vector3.UP
	p.initial_velocity_min = 0.4
	p.initial_velocity_max = 1.3
	p.gravity = Vector3(0.0, 0.8, 0.0)
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.1
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.3
	var fade: Gradient = Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0.0))
	fade.add_point(0.45, Color(1, 1, 1, 0.16))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0.0))
	p.color_ramp = fade
	p.emitting = true
	return p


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
	if FLAMES.has(style):  # embers, the flame itself is the trail
		p.scale_amount_min = 0.2
		p.scale_amount_max = 0.5 if not burst else 0.6
		p.initial_velocity_max *= 1.5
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
		elif of_style == "web":
			m.roughness = 1.0
		elif of_style == "venom":
			m.roughness = 0.12
			m.emission_enabled = true
			m.emission = STYLES[of_style][1]
			m.emission_energy_multiplier = 0.5
		else:
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.emission_enabled = true
			m.emission = STYLES[of_style][1]
			m.emission_energy_multiplier = 4.0
		_core_mats[of_style] = m
	return _core_mats[of_style]
