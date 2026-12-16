class_name LightningArc
## Draws lightning: jagged lines and ribbons that face the camera, for the bolt, its hit and the wand.

const SHADER: Shader = preload("res://assets/shaders/fx/lightning.gdshader")
const BALL: Shader = preload("res://assets/shaders/fx/glow_ball.gdshader")

static var _material: ShaderMaterial


static func material() -> ShaderMaterial:
	if _material == null:
		_material = ShaderMaterial.new()
		_material.shader = SHADER
	return _material


## A mesh in world space to draw arcs into.
static func canvas(parent: Node3D) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = ImmediateMesh.new()
	mi.material_override = material()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.top_level = true
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	parent.add_child(mi)
	mi.global_transform = Transform3D.IDENTITY
	return mi


## A glow that faces the camera (`ring` = a wave on the ground), `size` metres across.
static func ball(parent: Node3D, size: float, strength: float, ring: bool = false) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var quad: QuadMesh = QuadMesh.new()
	if ring:
		quad.orientation = PlaneMesh.FACE_Y
	mi.mesh = quad
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = BALL
	m.set_shader_parameter("ring", ring)
	m.set_shader_parameter("strength", strength)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 2.0
	mi.scale = Vector3.ONE * size
	parent.add_child(mi)
	return mi


## A broken line from a to b: halved again and again, every time a little off; `wild` = how far off, as a share of its length.
static func jagged(a: Vector3, b: Vector3, wild: float, rng: RandomNumberGenerator, halvings: int = 4) -> PackedVector3Array:
	var out: PackedVector3Array = [a, b]
	var off: float = a.distance_to(b) * wild
	for k: int in halvings:
		var finer: PackedVector3Array = []
		for i: int in out.size() - 1:
			finer.append(out[i])
			finer.append((out[i] + out[i + 1]) * 0.5 + Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * off)
		finer.append(out[out.size() - 1])
		out = finer
		off *= 0.52
	return out


## One ribbon along `points`, `width` from its middle to the edge of the glow, strength from `head` to `tail`.
static func ribbon(mesh: ImmediateMesh, points: PackedVector3Array, eye: Vector3, width: float, head: float, tail: float) -> void:
	var n: int = points.size()
	if n < 2 or points[0].is_equal_approx(points[n - 1]):
		return
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i: int in n:
		var along: Vector3 = points[mini(i + 1, n - 1)] - points[maxi(i - 1, 0)]
		var side: Vector3 = along.cross(eye - points[i])
		side = side.normalized() if side.length_squared() > 1e-8 else Vector3.RIGHT
		var f: float = float(i) / float(n - 1)
		var w: float = width * lerpf(1.0, 0.55, f)
		mesh.surface_set_color(Color(1, 1, 1, lerpf(head, tail, f)))
		mesh.surface_set_uv(Vector2(-1, 0))
		mesh.surface_add_vertex(points[i] + side * w)
		mesh.surface_set_color(Color(1, 1, 1, lerpf(head, tail, f)))
		mesh.surface_set_uv(Vector2(1, 0))
		mesh.surface_add_vertex(points[i] - side * w)
	mesh.surface_end()


static func eye(node: Node3D) -> Vector3:
	var cam: Camera3D = node.get_viewport().get_camera_3d()
	return cam.global_position if cam != null else node.global_position + Vector3(0.0, 10.0, 6.0)
