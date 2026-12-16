class_name LightningHit3D
extends Node3D
## Where a bolt strikes: a flash, a wave over the ground, sparks, arcs that jump
## out to the ground, and – on an enemy – current that crawls over it for a
## moment. Looks only; frees itself.

const LIFE: float = 0.5
## The arcs change their shape this often (s).
const FLICKER: float = 0.045

var _enemy: Node3D
var _body: Vector2 = Vector2(0.35, 1.4)  # radius and height of what it crawls over
var _power: float = 1.0
var _world: ForestWorld
var _time: float = 0.0
var _since: float = 1.0
var _arcs: MeshInstance3D
var _flash: MeshInstance3D
var _ring: MeshInstance3D
var _light: OmniLight3D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


static func strike(parent: Node, at: Vector3, enemy: Node3D, world: ForestWorld, power: float = 1.0) -> LightningHit3D:
	var hit: LightningHit3D = LightningHit3D.new()
	hit._enemy = enemy
	hit._world = world
	hit._power = power
	if enemy is Enemy3D and (enemy as Enemy3D).definition != null:
		var def: EnemyDefinition = (enemy as Enemy3D).definition
		hit._body = Vector2(maxf(def.body_radius_3d, 0.25), def.height_3d * 0.85)
	parent.add_child(hit)
	hit.global_position = at
	return hit


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rng.randomize()
	_arcs = LightningArc.canvas(self)
	_flash = LightningArc.ball(self, 1.6, 1.0)
	_ring = LightningArc.ball(self, 0.4, 1.0, true)
	_light = OmniLight3D.new()
	_light.light_color = Color(0.55, 0.74, 1.0)
	_light.omni_range = 6.5
	_light.light_energy = 7.0 * _power
	add_child(_light)
	_sparks()


func _process(delta: float) -> void:
	_time += delta
	_since += delta
	var t: float = _time / LIFE
	if t >= 1.0:
		_arcs.visible = false
		_flash.visible = false
		_ring.visible = false
		_light.visible = false
		if _time > 0.9:  # the last sparks
			queue_free()
		return
	var bang: float = maxf(0.0, 1.0 - _time / 0.16)
	_flash.scale = Vector3.ONE * (1.3 + 1.6 * minf(_time / 0.08, 1.0)) * _power
	(_flash.material_override as ShaderMaterial).set_shader_parameter("strength", 2.2 * bang * bang + 0.25 * (1.0 - t))
	var ground: float = _world.height_at(global_position.x, global_position.z) if _world != null else global_position.y - 0.7
	_ring.global_position = Vector3(global_position.x, ground + 0.2, global_position.z)
	_ring.scale = Vector3.ONE * lerpf(0.6, 3.6, 1.0 - pow(1.0 - minf(_time / 0.3, 1.0), 2.0)) * _power
	(_ring.material_override as ShaderMaterial).set_shader_parameter("strength", 0.5 * maxf(0.0, 1.0 - _time / 0.3))
	_light.light_energy = (7.0 * bang + 2.2 * (1.0 - t) * _rng.randf_range(0.5, 1.0)) * _power
	if _since >= FLICKER:
		_since = 0.0
		_draw(t, ground)


func _draw(t: float, ground: float) -> void:
	var mesh: ImmediateMesh = _arcs.mesh as ImmediateMesh
	mesh.clear_surfaces()
	var eye: Vector3 = LightningArc.eye(self)
	if t < 0.45:  # out to the ground all round
		for k: int in 5:
			var a: float = TAU * (k + _rng.randf()) / 5.0
			var r: float = _rng.randf_range(0.7, 1.5) * _power
			var to: Vector3 = Vector3(global_position.x + cos(a) * r, ground + 0.05, global_position.z + sin(a) * r)
			LightningArc.ribbon(mesh, LightningArc.jagged(global_position, to, 0.16, _rng, 3), eye, 0.085, 1.0 - t * 1.6, 0.25)
	if _enemy != null and is_instance_valid(_enemy):  # over the body
		var foot: Vector3 = _enemy.get_global_transform_interpolated().origin
		for k: int in 4:
			var a: float = _rng.randf() * TAU
			var b: float = a + _rng.randf_range(0.8, 2.2)
			var from: Vector3 = foot + Vector3(cos(a) * _body.x, _rng.randf_range(0.15, 1.0) * _body.y, sin(a) * _body.x) * 1.08
			var to: Vector3 = foot + Vector3(cos(b) * _body.x, _rng.randf_range(0.1, 1.0) * _body.y, sin(b) * _body.x) * 1.08
			LightningArc.ribbon(mesh, LightningArc.jagged(from, to, 0.2, _rng, 3), eye, 0.06, 1.0 - t, 0.6 * (1.0 - t))


func _sparks() -> void:
	var p: CPUParticles3D = CPUParticles3D.new()
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2(0.022, 0.2)
	p.mesh = quad
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(2.2, 2.6, 3.4)
	p.material_override = m
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.particle_flag_align_y = true  # streaks, along their flight
	p.amount = roundi(30 * _power)
	p.lifetime = 0.5
	p.one_shot = true
	p.explosiveness = 1.0
	p.local_coords = false
	p.direction = Vector3.UP
	p.spread = 85.0
	p.initial_velocity_min = 2.5
	p.initial_velocity_max = 8.0
	p.gravity = Vector3(0.0, -13.0, 0.0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.3
	var grad: Gradient = Gradient.new()
	grad.set_color(0, Color(0.95, 0.98, 1.0, 1.0))
	grad.set_color(1, Color(0.25, 0.45, 1.0, 0.0))
	p.color_ramp = grad
	add_child(p)
	p.emitting = true
