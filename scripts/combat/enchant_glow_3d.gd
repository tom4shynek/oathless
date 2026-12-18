class_name EnchantGlow3D
extends Node3D
## The look of an enchanted weapon, +1 to +9 (`level`): its blade's edges shine (enchant_aura.gdshader), a soft veil of
## light round the blade (enchant_veil.gdshader), a light of its own and from +7 sparks rising from it, left behind as it
## swings. Everything grows with the level: +1 is barely there, +9 blazes. Add it to the held model: on(model, level).

const AURA: Shader = preload("res://assets/shaders/fx/enchant_aura.gdshader")
const VEIL: Shader = preload("res://assets/shaders/fx/enchant_veil.gdshader")

var color: Color = Color(0.3, 1.0, 0.85)
var level: int = 1
var kind: String = "sword"
## How big the shining part is against a sword's blade (0.45..1): a small head gets a smaller light.
var _reach: float = 1.0
## How far a head (club, staff, wand) reaches out from the weapon's line: its veil begins there.
var _thick: float = 0.0
var _light: OmniLight3D
var _time: float = 0.0


## Lights `model` (its meshes, measured for where the blade is).
const MAX_LEVEL: int = 9
## The render layer (20) an enchanted weapon's meshes move to, so that its own light leaves them out.
const OWN_LAYER: int = 1 << 19
## +9 shines as much as this part of the full scale (the user found the full one too bright: +9 = 0.75 of what +6 was at first).
const PEAK: float = 0.46875

## Where the light sits on each kind of weapon, as a part of its length from the grip end (0) to the far end (1);
## swords and daggers: from their guard; bows: all of them.
const PARTS: Dictionary = {"club": 0.55, "staff": 0.8, "spear": 0.76, "wand": 0.45, "bow": 0.0}

static func on(model: Node3D, p_level: int, kind: String = "sword", tint: Color = Color(0.3, 1.0, 0.85)) -> EnchantGlow3D:
	var glow: EnchantGlow3D = EnchantGlow3D.new()
	glow.name = "EnchantGlow"
	glow.color = tint
	glow.level = clampi(p_level, 1, MAX_LEVEL)
	glow.kind = kind
	model.add_child(glow)
	glow._dress(model)
	return glow


## How far up the scale of light: 0 at +1, PEAK at +9.
func strength() -> float:
	return (level - 1) / float(MAX_LEVEL - 1) * PEAK


func _dress(model: Node3D) -> void:
	var meshes: Array[MeshInstance3D] = []
	var box: AABB = AABB()
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = model.global_transform.affine_inverse() * m.global_transform * m.mesh.get_aabb()
		box = b if meshes.is_empty() else box.merge(b)
		meshes.append(m)
	var from: float = box.position.y + box.size.y * float(PARTS[kind]) if PARTS.has(kind) else _blade_from(meshes)
	if kind == "bow":
		from = box.position.y - 1.0
	for m: MeshInstance3D in meshes:
		m.layers = OWN_LAYER  # its own light passes it by: lit from inside, a head would look painted
		if not _edged():  # on dark wood even a little added light paints it over: only the veil round it
			continue
		var aura: ShaderMaterial = ShaderMaterial.new()
		aura.shader = AURA
		aura.set_shader_parameter("glow_color", color)
		aura.set_shader_parameter("energy", lerpf(0.3, 3.4, pow(strength(), 1.2)))
		aura.set_shader_parameter("blade_from", from)
		aura.set_shader_parameter("whole", not _edged())
		m.material_overlay = aura
	var blade: AABB = box
	blade.position.y = maxf(from, box.position.y)
	blade.size.y = box.end.y - blade.position.y
	_reach = clampf(blade.size.y / 0.75, 0.45, 1.0)
	_veil(blade, model, meshes)
	_light = OmniLight3D.new()
	_light.light_color = color
	_light.light_energy = _light_energy()
	_light.omni_range = lerpf(1.0, 3.4, strength()) * _reach
	_light.shadow_enabled = false
	_light.light_cull_mask = 0xFFFFF & ~OWN_LAYER
	_light.position = blade.get_center()
	add_child(_light)
	if level < 7:  # sparks only from +7
		return
	var sparks: GPUParticles3D = GPUParticles3D.new()
	sparks.amount = [0, 0, 0, 0, 0, 0, 0, 10, 15, 20][level]
	sparks.lifetime = 1.3
	sparks.local_coords = false
	sparks.position = blade.get_center()
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(maxf(blade.size.x, 0.02), blade.size.y, maxf(blade.size.z, 0.02)) * 0.5
	pm.direction = Vector3.UP
	pm.spread = 40.0
	pm.initial_velocity_min = 0.05
	pm.initial_velocity_max = 0.25
	pm.gravity = Vector3(0, 0.35, 0)
	pm.scale_min = 0.5
	pm.scale_max = 1.2
	var fade: Gradient = Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 1))
	fade.set_color(1, Color(1, 1, 1, 0))
	var ramp: GradientTexture1D = GradientTexture1D.new()
	ramp.gradient = fade
	pm.color_ramp = ramp
	sparks.process_material = pm
	var dot: QuadMesh = QuadMesh.new()
	dot.size = Vector2.ONE * lerpf(0.016, 0.026, strength())
	var dm: StandardMaterial3D = StandardMaterial3D.new()
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	dm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	dm.vertex_color_use_as_albedo = true
	dm.albedo_color = color.lightened(0.3)
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var round: GradientTexture2D = GradientTexture2D.new()
	round.fill = GradientTexture2D.FILL_RADIAL
	round.fill_from = Vector2(0.5, 0.5)
	round.fill_to = Vector2(0.5, 0.0)
	var soft: Gradient = Gradient.new()
	soft.set_color(0, Color(1, 1, 1, 1))
	soft.set_color(1, Color(1, 1, 1, 0))
	round.gradient = soft
	dm.albedo_texture = round
	dot.material = dm
	sparks.draw_pass_1 = dot
	add_child(sparks)


## Where the blade begins (in the meshes' own height): above the highest point of the widest part, the guard.
## A weapon without a guard shines from a third of its length.
func _blade_from(meshes: Array[MeshInstance3D]) -> float:
	var points: PackedVector3Array = []
	for m: MeshInstance3D in meshes:
		for k: int in m.mesh.get_surface_count():
			points.append_array(m.mesh.surface_get_arrays(k)[Mesh.ARRAY_VERTEX])
	if points.is_empty():
		return -100.0
	var low: float = INF
	var high: float = -INF
	var wide: float = 0.0
	for p: Vector3 in points:
		low = minf(low, p.y)
		high = maxf(high, p.y)
		wide = maxf(wide, Vector2(p.x, p.z).length())
	var guard: float = -INF
	for p: Vector3 in points:
		if Vector2(p.x, p.z).length() > wide * 0.6:
			guard = maxf(guard, p.y)
	if guard == -INF or guard > low + (high - low) * 0.5:
		return low + (high - low) * 0.33
	return guard + 0.01


## The veil: a strip along the blade's axis, its width turned to the camera by the shader.
## The veil: a strip that follows the weapon's own middle line (a bow's bend too); the shader turns its width to the camera.
func _veil(blade: AABB, model: Node3D, meshes: Array[MeshInstance3D]) -> void:
	var rows: int = 16
	var sums: Array[Vector3] = []
	var counts: Array[int] = []
	var backs: Array[float] = []
	for i: int in rows + 1:
		sums.append(Vector3.ZERO)
		counts.append(0)
		backs.append(INF)
	var to_model: Transform3D = model.global_transform.affine_inverse()
	for m: MeshInstance3D in meshes:
		var t: Transform3D = to_model * m.global_transform
		for k: int in m.mesh.get_surface_count():
			for p: Vector3 in m.mesh.surface_get_arrays(k)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
				var q: Vector3 = t * p
				var row: int = roundi((q.y - blade.position.y) / blade.size.y * rows)
				if row < 0 or row > rows:
					continue
				sums[row] += q
				counts[row] += 1
				backs[row] = minf(backs[row], q.z)
	var line: PackedVector3Array = []
	for i: int in rows + 1:
		var y: float = blade.position.y + blade.size.y * float(i) / rows
		var at: Vector3 = Vector3(blade.get_center().x, y, blade.get_center().z)
		if counts[i] > 0:
			at = sums[i] / counts[i]
			at.y = y
			if kind == "bow":  # the limb, not the string in front of it
				at.z = backs[i] + 0.012
		elif not line.is_empty():
			at = Vector3(line[i - 1].x, y, line[i - 1].z)
		line.append(at)
	for pass_: int in 2:  # smooth it: a bow's limb is not a zigzag
		var smooth: PackedVector3Array = line.duplicate()
		for i: int in range(1, rows):
			smooth[i] = Vector3((line[i - 1].x + line[i].x * 2.0 + line[i + 1].x) * 0.25, line[i].y, (line[i - 1].z + line[i].z * 2.0 + line[i + 1].z) * 0.25)
		line = smooth
	# how thick the weapon is round that line (a club's head): the veil starts outside it
	var thick: float = 0.0
	for m: MeshInstance3D in meshes:
		var t: Transform3D = to_model * m.global_transform
		for k: int in m.mesh.get_surface_count():
			for p: Vector3 in m.mesh.surface_get_arrays(k)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
				var q: Vector3 = t * p
				var row: int = roundi((q.y - blade.position.y) / blade.size.y * rows)
				if row >= 0 and row <= rows and kind != "bow":
					thick = maxf(thick, Vector2(q.x - line[row].x, q.z - line[row].z).length())
	_thick = thick if not _edged() else 0.0
	var strip: SurfaceTool = SurfaceTool.new()
	strip.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in rows + 1:
		var along: Vector3 = (line[mini(i + 1, rows)] - line[maxi(i - 1, 0)]).normalized()
		for u: float in [0.0, 1.0]:
			strip.set_uv(Vector2(u, float(i) / rows))
			strip.set_normal(along)  # not a normal: the way along the weapon, for the shader
			strip.add_vertex(line[i])
	for i: int in rows:
		var a: int = i * 2
		strip.add_index(a)
		strip.add_index(a + 1)
		strip.add_index(a + 2)
		strip.add_index(a + 1)
		strip.add_index(a + 3)
		strip.add_index(a + 2)
	var veil: MeshInstance3D = MeshInstance3D.new()
	veil.name = "Veil"
	veil.mesh = strip.commit()
	veil.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	veil.extra_cull_margin = 1.0
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = VEIL
	mat.set_shader_parameter("glow_color", color)
	mat.set_shader_parameter("energy", lerpf(0.18, 3.0, pow(strength(), 1.35)))
	mat.set_shader_parameter("width", _thick + lerpf(0.045, 0.34, pow(strength(), 1.35)) * (0.55 if kind == "bow" else _reach))
	veil.material_override = mat
	add_child(veil)


## Swords and daggers have edges to shine along.
func _edged() -> bool:
	return not PARTS.has(kind)


func _light_energy() -> float:
	return lerpf(0.1, 2.2, pow(strength(), 1.3)) * _reach * _reach


func _process(delta: float) -> void:
	_time += delta
	_light.light_energy = _light_energy() * (0.9 + 0.12 * sin(_time * 2.3))
