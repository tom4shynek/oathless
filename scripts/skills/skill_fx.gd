class_name SkillFx
## Small effects the skills share: waves over the ground, smoke, dust, sparks,
## pools, a shell of light. Each frees itself. Looks only.

const POOL: Shader = preload("res://assets/shaders/fx/spring_pool.gdshader")
const WAVE: Shader = preload("res://assets/shaders/fx/wave_wall.gdshader")
const WARD: Shader = preload("res://assets/shaders/fx/ward.gdshader")

static var _wall: CylinderMesh
static var _puff: QuadMesh
static var _spark: QuadMesh
static var _drop: QuadMesh


## A low wall of light running out to `radius`.
static func wave(parent: Node, at: Vector3, radius: float, tint: Color, time: float) -> void:
	var ring: MeshInstance3D = _ring(parent, at, tint, radius)
	var m: ShaderMaterial = ring.material_override as ShaderMaterial
	var step: Callable = func(t: float) -> void:
		var r: float = maxf(0.2, radius * (1.0 - pow(1.0 - t, 2.5)))
		ring.scale = Vector3(r, 1.0 - 0.5 * t, r)
		m.set_shader_parameter("strength", 1.3 * pow(1.0 - t, 1.2))
	step.call(0.0)
	var tw: Tween = ring.create_tween()
	tw.tween_method(step, 0.0, 1.0, time)
	tw.tween_callback(ring.queue_free)


## A ring that waits where something will fall.
static func mark(parent: Node, at: Vector3, radius: float, tint: Color, time: float) -> void:
	var ring: MeshInstance3D = _ring(parent, at, tint, radius)
	var m: ShaderMaterial = ring.material_override as ShaderMaterial
	var tw: Tween = ring.create_tween()
	tw.tween_method(func(t: float) -> void:
		var r: float = radius * lerpf(1.25, 1.0, t)
		ring.scale = Vector3(r, 0.55, r)
		m.set_shader_parameter("strength", 0.4 + 0.6 * t), 0.0, 1.0, time)
	tw.tween_callback(ring.queue_free)


## A wall one metre round and one high, its foot a little in the ground.
static func _ring(parent: Node, at: Vector3, tint: Color, radius: float) -> MeshInstance3D:
	if _wall == null:
		_wall = CylinderMesh.new()
		_wall.top_radius = 1.0
		_wall.bottom_radius = 1.0
		_wall.height = 1.0
		_wall.radial_segments = 72
		_wall.rings = 1
		_wall.cap_top = false
		_wall.cap_bottom = false
	var ring: MeshInstance3D = MeshInstance3D.new()
	ring.mesh = _wall
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = WAVE
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("around", TAU * radius)
	ring.material_override = m
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	parent.add_child(ring)
	ring.global_position = at + Vector3.UP * 0.4
	return ring


static func _particles(parent: Node, at: Vector3, amount: int, life: float, once: bool) -> CPUParticles3D:
	var p: CPUParticles3D = CPUParticles3D.new()
	p.amount = amount
	p.lifetime = life
	p.one_shot = once
	p.explosiveness = 0.95 if once else 0.0
	p.local_coords = false
	p.direction = Vector3.UP
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.emitting = false
	parent.add_child(p)
	p.global_position = at
	return p


static func _fade(p: CPUParticles3D, points: Array) -> void:
	var g: Gradient = Gradient.new()
	g.offsets = PackedFloat32Array(points.map(func(e: Array) -> float: return e[0]))
	g.colors = PackedColorArray(points.map(func(e: Array) -> Color: return e[1]))
	p.color_ramp = g


static func _leave(p: CPUParticles3D, after: float) -> void:
	p.emitting = true
	var tw: Tween = p.create_tween()
	tw.tween_interval(after)
	tw.tween_callback(p.queue_free)


## Grey smoke that fills a circle for `time` seconds.
static func smoke(parent: Node, at: Vector3, radius: float, time: float, amount: int) -> void:
	if _puff == null:
		_puff = QuadMesh.new()
		_puff.size = Vector2.ONE * 1.5
		_puff.material = ForestFx._particle_material(ForestFx._dot_texture(Color(1, 1, 1, 0.75), Color(1, 1, 1, 0)), Color(0.4, 0.42, 0.4), 1.0, false)
	var p: CPUParticles3D = _particles(parent, at + Vector3.UP * 0.5, amount, time, true)
	p.explosiveness = 0.9
	p.mesh = _puff
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = radius * 0.55
	p.spread = 180.0
	p.flatness = 0.7
	p.initial_velocity_min = radius * 0.3
	p.initial_velocity_max = radius * 1.1
	p.damping_min = radius * 0.6
	p.damping_max = radius * 1.2
	p.gravity = Vector3(0.0, 0.12, 0.0)
	p.scale_amount_min = 0.45
	p.scale_amount_max = 1.5
	p.angle_max = 360.0
	_fade(p, [[0.0, Color(1, 1, 1, 0)], [0.08, Color(1, 1, 1, 0.8)], [0.7, Color(1, 1, 1, 0.6)], [1.0, Color(1, 1, 1, 0)]])
	_leave(p, time * 2.0 + 0.2)


## Earth thrown up.
static func dust(parent: Node, at: Vector3, radius: float, amount: int) -> void:
	var p: CPUParticles3D = _particles(parent, at + Vector3.UP * 0.1, amount, 0.8, true)
	var box: BoxMesh = BoxMesh.new()
	box.size = Vector3(0.08, 0.06, 0.07)
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(0.3, 0.23, 0.16)
	m.roughness = 1.0
	box.material = m
	p.mesh = box
	p.spread = 55.0
	p.initial_velocity_min = 1.5
	p.initial_velocity_max = 4.5
	p.gravity = Vector3(0.0, -12.0, 0.0)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = radius
	p.scale_amount_min = 0.4
	_leave(p, 1.0)


static func sparks(parent: Node, at: Vector3, tint: Color, amount: int, speed: float) -> void:
	var p: CPUParticles3D = _particles(parent, at, amount, 0.45, true)
	p.mesh = _glow(false)
	p.particle_flag_align_y = true
	p.spread = 80.0
	p.initial_velocity_min = speed * 0.3
	p.initial_velocity_max = speed
	p.gravity = Vector3(0.0, -11.0, 0.0)
	_fade(p, [[0.0, tint], [1.0, Color(tint.darkened(0.6), 0.0)]])
	_leave(p, 0.6)


static func _glow(round_: bool) -> QuadMesh:
	var made: QuadMesh = _drop if round_ else _spark
	if made != null:
		return made
	made = QuadMesh.new()
	made.size = Vector2(0.09, 0.09) if round_ else Vector2(0.025, 0.2)
	if round_:
		made.material = ForestFx._particle_material(ForestFx._dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)), Color.WHITE, 1.6, true)
		_drop = made
	else:
		var m: StandardMaterial3D = StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.vertex_color_use_as_albedo = true
		m.albedo_color = Color(2.4, 2.4, 2.4)
		made.material = m
		_spark = made
	return made


## Drops of light rising from a circle, until `emitting` is turned off.
static func rising(parent: Node3D, radius: float, tint: Color, amount: int) -> CPUParticles3D:
	var p: CPUParticles3D = _particles(parent, parent.global_position + Vector3.UP * 0.1, amount, 1.5, false)
	p.mesh = _glow(true)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_height = 0.1
	p.emission_ring_radius = radius
	p.emission_ring_inner_radius = 0.0
	p.spread = 8.0
	p.initial_velocity_min = 0.5
	p.initial_velocity_max = 1.3
	p.gravity = Vector3.ZERO
	_fade(p, [[0.0, Color(tint, 0)], [0.25, tint], [1.0, Color(tint, 0)]])
	p.emitting = true
	return p


## Shining water laid over the ground.
static func pool(parent: Node3D, radius: float, tint: Color, world: ForestWorld) -> MeshInstance3D:
	const N: int = 14
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var here: Vector3 = parent.global_position
	var point: Callable = func(x: int, z: int) -> void:
		var uv: Vector2 = Vector2(x, z) / N
		var at: Vector2 = (uv - Vector2(0.5, 0.5)) * radius * 2.2
		st.set_uv(uv)
		st.add_vertex(Vector3(at.x, world.height_at(here.x + at.x, here.z + at.y) - here.y + 0.07, at.y))
	for x: int in N:
		for z: int in N:
			for c: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				point.call(x + c.x, z + c.y)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = POOL
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("grown", 0.0)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


## A shell of light round somebody for `time` seconds.
static func ward(who: Node3D, time: float, tint: Color) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var shell: CapsuleMesh = CapsuleMesh.new()
	shell.radius = 0.85
	shell.height = 2.5
	mi.mesh = shell
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = WARD
	m.set_shader_parameter("tint", tint)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position.y = 1.05
	who.add_child(mi)
	var tw: Tween = mi.create_tween()
	tw.tween_method(func(v: float) -> void: m.set_shader_parameter("strength", v), 2.4, 1.0, 0.35)
	tw.tween_interval(maxf(time - 0.75, 0.0))
	tw.tween_method(func(v: float) -> void: m.set_shader_parameter("strength", v), 1.0, 0.0, 0.4)
	tw.tween_callback(mi.queue_free)


## A faint light on something that flies.
static func streak(on: Node3D, tint: Color) -> void:
	var glow: MeshInstance3D = LightningArc.ball(on, 0.6, 0.5)
	(glow.material_override as ShaderMaterial).set_shader_parameter("tint", tint)
