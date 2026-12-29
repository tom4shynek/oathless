class_name TitleStage
extends Node3D
## A small world of its own for the title screen: ground, forest, the pieces of a place, the hero in the druid's
## robe with his staff, a wolf, light, air and magic. What stands where comes from a dictionary (TitleBackdrop.SCENE; more in tools/render/title_scenes.gd).
## `live` in it = the figures move; otherwise they hold one moment for a picture.

const KIT: String = "res://assets/source_models/wildwood/"
const CREATURES: String = "res://assets/source_models/creatures/"
const HERO: String = "res://assets/source_models/hero/wanderer.gltf"
const FOLIAGE: Shader = preload("res://assets/shaders/world/foliage.gdshader")
const SURFACE: Shader = preload("res://assets/shaders/world/surface.gdshader")
const GROUND: Shader = preload("res://assets/shaders/title/title_ground.gdshader")

var camera: Camera3D
## The figures' models in the order of `beings`.
var figures: Array[Node3D] = []
var sun: DirectionalLight3D
var env: Environment
var v: Dictionary
var _materials: Dictionary = {}
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _noise: FastNoiseLite = FastNoiseLite.new()


func build(variant: Dictionary) -> void:
	v = variant
	_rng.seed = v.get("seed", 3)
	_noise.seed = 5
	_noise.frequency = 0.06
	_air()
	_ground()
	for o: Array in v.get("objects", []):
		_add(KIT + o[0] + ".gltf", o)
	_forest()
	_undergrowth()
	for b: Array in v.get("beings", []):
		_being(b)
	for l: Array in v.get("lamps", []):
		var lamp: OmniLight3D = OmniLight3D.new()
		add_child(lamp)
		lamp.position = Vector3(l[0], height(l[0], l[2]) + l[1], l[2])
		lamp.light_color = l[3]
		lamp.light_energy = l[4]
		lamp.omni_range = l[5]
		lamp.omni_attenuation = 1.3
		lamp.shadow_enabled = l.size() > 6 and l[6]
		lamp.light_volumetric_fog_energy = v.get("lamp_fog", 1.0)
	for f: Array in v.get("fires", []):
		_fire(Vector3(f[0], height(f[0], f[2]) + f[1], f[2]), f[3])
	for m: Array in v.get("motes", []):
		_motes(m)
	for m: Array in v.get("mist", []):
		var fog: FogVolume = FogVolume.new()
		fog.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
		fog.size = m[1]
		var fm: FogMaterial = FogMaterial.new()
		fm.density = m[2]
		fm.albedo = m[3]
		fm.edge_fade = 0.7
		fm.height_falloff = 0.4
		if m.size() > 4:
			fm.emission = m[4]
		fog.material = fm
		fog.position = m[0]
		add_child(fog)
	for k: Array in v.get("keys", []):  # a lamp on the figures: from, to, colour, energy, half angle
		var spot: SpotLight3D = SpotLight3D.new()
		add_child(spot)
		spot.look_at_from_position(k[0], k[1])
		spot.light_color = k[2]
		spot.light_energy = k[3]
		spot.spot_range = 14.0
		spot.spot_angle = k[4]
		spot.spot_angle_attenuation = 0.6
		spot.light_volumetric_fog_energy = 0.0
		spot.shadow_enabled = true
	if v.has("moon"):
		_moon(v["moon"])
	camera = Camera3D.new()
	camera.fov = v.get("fov", 32.0)
	camera.far = 500.0
	add_child(camera)
	camera.look_at_from_position(v["from"], v["to"])
	if v.has("focus"):
		var at: CameraAttributesPractical = CameraAttributesPractical.new()
		at.dof_blur_far_enabled = true
		at.dof_blur_far_distance = v["focus"]
		at.dof_blur_far_transition = v["focus"] * 1.2
		at.dof_blur_amount = 0.055
		camera.attributes = at
	camera.make_current()


func height(x: float, z: float) -> float:
	var r: float = Vector2(x, z).length()
	var flat: float = v.get("flat", 6.0)
	var rise: float = smoothstep(flat, flat + 26.0, r)
	var y: float = _noise.get_noise_2d(x, z) * (0.12 + 2.6 * rise) + float(v.get("bowl", 1.0)) * rise * 2.2
	if v.has("drop"):  # the ground falls away beyond this z: a valley
		y -= smoothstep(0.0, 34.0, float(v["drop"]) - z) * 26.0
	return y


func _ground() -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = 190
	var half: float = 95.0
	for j: int in n + 1:
		for i: int in n + 1:
			var a: float = float(i) / n * 2.0 - 1.0
			var b: float = float(j) / n * 2.0 - 1.0
			var x: float = half * signf(a) * pow(absf(a), 1.7)  # fine in the middle
			var z: float = half * signf(b) * pow(absf(b), 1.7)
			st.set_uv(Vector2(x, z))
			st.add_vertex(Vector3(x, height(x, z), z))
	for j: int in n:
		for i: int in n:
			var k: int = j * (n + 1) + i
			for q: int in [k, k + 1, k + n + 1, k + 1, k + n + 2, k + n + 1]:
				st.add_index(q)
	st.generate_normals()
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = GROUND
	var tex: Array = v.get("ground", ["dirt", "forest_floor", "moss"])
	for i: int in 3:
		m.set_shader_parameter("tex_%d" % i, load("res://assets/textures/ground/%s.png" % tex[i]))
	m.set_shader_parameter("path_width", v.get("path", 2.2))
	mi.material_override = m
	add_child(mi)


func _add(path: String, o: Array) -> Node3D:
	if not ResourceLoader.exists(path):
		push_warning("No model " + path)
		return null
	var model: Node3D = (load(path) as PackedScene).instantiate()
	add_child(model)
	model.position = Vector3(o[1], height(o[1], o[2]) + (o[5] if o.size() > 5 else 0.0), o[2])
	model.rotation_degrees.y = o[3]
	model.scale = Vector3.ONE * float(o[4] if o.size() > 4 else 1.0)
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i: int in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, _material(mi.mesh.surface_get_material(i), false))
	return model


func _material(src: Material, small: bool) -> Material:
	var name: String = src.resource_name if src else "none"
	if name.contains("glow"):
		var key: String = "glow" + name
		if not _materials.has(key):
			var g: StandardMaterial3D = src.duplicate()
			g.emission_energy_multiplier *= float(v.get("rune_glow", 1.6))
			_materials[key] = g
		return _materials[key]
	if name.contains("metal") or name.contains("gloss"):
		return src
	var id: String = name + str(small)
	if not _materials.has(id):
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = FOLIAGE if name.contains("foliage") else SURFACE
		if name.contains("foliage"):
			if small:
				m.set_shader_parameter("up_normal", 0.65)
				m.set_shader_parameter("brightness", 1.25)
		else:
			m.set_shader_parameter("roughness", 0.85)
		m.set_shader_parameter("albedo_tex", (src as BaseMaterial3D).albedo_texture if src is BaseMaterial3D else null)
		_materials[id] = m
	return _materials[id]


## Many of one model at once.
func _many(model: String, places: Array[Transform3D], small: bool) -> void:
	if places.is_empty() or not ResourceLoader.exists(KIT + model + ".gltf"):
		return
	var src: Node3D = (load(KIT + model + ".gltf") as PackedScene).instantiate()
	for mi: MeshInstance3D in src.find_children("*", "MeshInstance3D", true, false):
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mi.mesh.duplicate()
		for i: int in mm.mesh.get_surface_count():
			mm.mesh.surface_set_material(i, _material(mi.mesh.surface_get_material(i), small))
		mm.instance_count = places.size()
		var local: Transform3D = mi.transform
		var up: Node = mi.get_parent()
		while up != src and up is Node3D:
			local = (up as Node3D).transform * local
			up = up.get_parent()
		for i: int in places.size():
			mm.set_instance_transform(i, places[i] * local)
		var inst: MultiMeshInstance3D = MultiMeshInstance3D.new()
		inst.multimesh = mm
		add_child(inst)
	src.free()


## Is this spot in the picture's way? `clear` = [[x, z, radius] ...], and always the view between camera and the middle.
func _free(p: Vector2, margin: float) -> bool:
	for c: Array in v.get("clear", []):
		if p.distance_to(Vector2(c[0], c[1])) < float(c[2]) + margin:
			return false
	for o: Array in v.get("objects", []):
		if p.distance_to(Vector2(o[1], o[2])) < 1.0 + margin:
			return false
	return true


## Can it be seen (with `margin` metres to spare)? Only asked where the variant says `half_view`, the widest
## half angle of the picture in degrees: what stands beside and behind the camera is then not built at all.
func _in_view(p: Vector2, margin: float) -> bool:
	if not v.has("half_view"):
		return true
	var eye: Vector2 = Vector2(v["from"].x, v["from"].z)
	var ahead: Vector2 = (Vector2(v["to"].x, v["to"].z) - eye).normalized()
	var d: Vector2 = p - eye
	return absf(d.cross(ahead)) < d.dot(ahead) * tan(deg_to_rad(v["half_view"])) + margin


func _forest() -> void:
	var trees: Array = v.get("trees", ["fir_01", "fir_03", "spruce_01", "spruce_02", "pine_01", "beech_02", "birch_02"])
	var at: Dictionary = {}
	var from: Vector3 = v["from"]
	var to: Vector3 = v["to"]
	var view: Vector2 = Vector2(to.x - from.x, to.z - from.z).normalized()
	for i: int in int(v.get("tree_count", 260)):
		var a: float = _rng.randf() * TAU
		var r: float = float(v.get("ring", 14.0)) + pow(_rng.randf(), 0.8) * 60.0
		var p: Vector2 = Vector2.from_angle(a) * r
		var ahead: Vector2 = p - Vector2(from.x, from.z)
		if ahead.dot(view) < 5.0 or not _free(p, 1.4):
			continue
		if v.has("avenue") and absf(ahead.cross(view)) < float(v["avenue"]):  # an open view down the middle
			continue
		var t: String = trees[_rng.randi() % trees.size()]
		var place: Transform3D = Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(0.85, 1.35)), Vector3(p.x, height(p.x, p.y) - 0.1, p.y))
		if not _in_view(p, 5.0):
			continue
		if not at.has(t):
			at[t] = [] as Array[Transform3D]
		at[t].append(place)
	for t: String in at:
		_many(t, at[t], false)


func _undergrowth() -> void:
	var at: Dictionary = {}
	var from: Vector3 = v["from"]
	for kind: Array in v.get("plants", [[["grass_01", "grass_02", "grass_03", "grass_tall_01", "grass_tall_02"], 2600, 16.0], [["fern_01", "fern_03", "fern_05"], 130, 20.0], [["clover_01", "stones_01", "stones_02"], 160, 12.0]]):
		for i: int in int(kind[1]):
			var p: Vector2 = Vector2.from_angle(_rng.randf() * TAU) * sqrt(_rng.randf()) * float(kind[2])
			var path: float = absf(p.x - sin(p.y * 0.25) * 0.5)
			if path < float(v.get("path", 2.2)) * _rng.randf_range(0.45, 1.1) and p.y > -6.0:
				continue
			if not _free(p, -0.45) or p.distance_to(Vector2(from.x, from.z)) < 1.6:
				continue
			var n: String = kind[0][_rng.randi() % (kind[0] as Array).size()]
			if not at.has(n):
				at[n] = [] as Array[Transform3D]
			var place: Transform3D = (Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(0.7, 1.25)), Vector3(p.x, height(p.x, p.y), p.y)))
			if _in_view(p, 0.8):
				at[n].append(place)
	for n: String in at:
		_many(n, at[n], true)


## [model, x, z, yaw, scale, clip, second of the clip]
func _being(b: Array) -> void:
	var hero: bool = b[0] == "hero"
	var model: Node3D = (load(HERO if hero else CREATURES + b[0] + ".gltf") as PackedScene).instantiate()
	add_child(model)
	model.position = Vector3(b[1], height(b[1], b[2]) + (b[7] if b.size() > 7 else 0.0), b[2])
	model.rotation_degrees.y = b[3]
	model.scale = Vector3.ONE * float(b[4])
	figures.append(model)
	var anim: AnimationPlayer = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if v.get("live", false):
		anim.get_animation(b[5]).loop_mode = Animation.LOOP_LINEAR
	anim.play(b[5])
	anim.seek(b[6], true)
	anim.speed_scale = 1.0 if v.get("live", false) else 0.0
	if not hero:
		return
	if v.get("live", false):
		CapeCloth.on(model)
	HeroOutfit.dress(model, v.get("wears", ["ancient_druid_hood", "ancient_druid_robe", "ancient_druid_pants", "ancient_druid_boots"]))
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var staff: String = v.get("holds", "forest_staff")
	if staff != "":
		var bone: BoneAttachment3D = BoneAttachment3D.new()
		model.find_child("Skeleton3D", true, false).add_child(bone)
		bone.bone_name = Player3D.HAND_BONE
		var held: Node3D = (load("res://assets/source_models/weapons/%s.gltf" % staff) as PackedScene).instantiate()
		bone.add_child(held)
		held.transform = v.get("grip", Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0, 0)), Vector3(0, 0.08, 0.02)))
		if v.get("upright", true):  # the staff stands on the ground beside him
			held.top_level = true
			held.set_meta(&"bone", bone)
			_plant_staff.call_deferred(held, bone, model)


func _plant_staff(held: Node3D, bone: Node3D, model: Node3D) -> void:
	for i: int in 3:
		await get_tree().process_frame
	var hand: Vector3 = bone.global_transform * Vector3(0, 0.08, 0.02)
	var lean: Basis = Basis(model.global_basis.x.normalized(), deg_to_rad(4.0)) * Basis(model.global_basis.z.normalized(), deg_to_rad(-3.0))
	held.global_transform = Transform3D(lean * Basis(Vector3.UP, model.rotation.y + 0.4), hand + Vector3.UP * float(v.get("staff_up", 0.0)))


func _air() -> void:
	env = Environment.new()
	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	var s: Array = v["sky"]  # top, horizon, strength
	sky_mat.sky_top_color = s[0]
	sky_mat.sky_horizon_color = s[1]
	sky_mat.ground_horizon_color = s[1]
	sky_mat.ground_bottom_color = s[0]
	sky_mat.sky_curve = s[3] if s.size() > 3 else 0.12
	sky_mat.sun_angle_max = 24.0
	sky_mat.sun_curve = 0.08
	if v.has("clouds"):
		sky_mat.sky_cover = ForestWorld._cloud_texture()
		sky_mat.sky_cover_modulate = v["clouds"]
	var sky: Sky = Sky.new()
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.background_energy_multiplier = s[2]
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = v["ambient"][0]
	env.ambient_light_energy = v["ambient"][1]
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = v.get("exposure", 1.1)
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 2.6
	env.glow_enabled = true
	env.glow_intensity = v.get("glow", 0.8)
	env.glow_bloom = 0.06
	env.glow_hdr_threshold = 1.0
	env.fog_enabled = true
	env.fog_light_color = v["fog"][0]
	env.fog_density = v["fog"][1]
	env.fog_sky_affect = v["fog"][2] if (v["fog"] as Array).size() > 2 else 0.3
	env.fog_sun_scatter = v.get("scatter", 0.2)
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = v.get("haze", 0.012)
	env.volumetric_fog_albedo = v["fog"][0]
	env.volumetric_fog_anisotropy = 0.7
	env.volumetric_fog_length = 70.0
	env.volumetric_fog_ambient_inject = 0.2
	env.volumetric_fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = v.get("saturation", 1.02)
	env.adjustment_contrast = 1.1
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for l: Array in v["suns"]:  # rotation, colour, energy, shafts
		var d: DirectionalLight3D = DirectionalLight3D.new()
		d.rotation_degrees = l[0]
		d.light_color = l[1]
		d.light_energy = l[2]
		d.light_volumetric_fog_energy = l[3]
		d.shadow_enabled = l[3] > 0.0
		d.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_AND_SKY if l[3] > 0.0 and not v.has("moon") else DirectionalLight3D.SKY_MODE_LIGHT_ONLY
		d.directional_shadow_max_distance = v.get("shadows", 70.0)
		if v.has("shadows"):
			d.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		d.shadow_blur = 1.5
		add_child(d)
		if sun == null:
			sun = d


## A pale disc with a halo: [direction from the camera, size, colour, energy]
func _moon(m: Array) -> void:
	for layer: Array in [[1.0, 1.0, false], [7.0, 0.16, true]]:
		var mi: MeshInstance3D = MeshInstance3D.new()
		var q: QuadMesh = QuadMesh.new()
		q.size = Vector2.ONE * float(m[1]) * float(layer[0])
		mi.mesh = q
		var mat: ShaderMaterial = ShaderMaterial.new()
		mat.shader = preload("res://assets/shaders/title/title_moon.gdshader")
		mat.set_shader_parameter("color", m[2])
		mat.set_shader_parameter("energy", float(m[3]) * float(layer[1]))
		mat.set_shader_parameter("halo", layer[2])
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.extra_cull_margin = 1000.0
		add_child(mi)
		mi.look_at_from_position((v["from"] as Vector3) + (m[0] as Vector3).normalized() * 320.0, v["from"])


## [centre, box, count, size, colour, energy, rising speed]
func _motes(m: Array) -> void:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3(0.02, m[6], 0.0)
	pm.initial_velocity_min = 0.02
	pm.initial_velocity_max = 0.16
	pm.spread = 180.0
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 0.7
	pm.scale_min = 0.35
	pm.scale_max = 1.3
	var a: Gradient = Gradient.new()
	a.set_color(0, Color(1, 1, 1, 0))
	a.add_point(0.25, Color.WHITE)
	a.add_point(0.75, Color.WHITE)
	a.set_color(a.get_point_count() - 1, Color(1, 1, 1, 0))
	var ramp: GradientTexture1D = GradientTexture1D.new()
	ramp.gradient = a
	pm.color_ramp = ramp
	var mat: StandardMaterial3D = ForestFx._particle_material(ForestFx._dot_texture(Color.WHITE, Color(1, 1, 1, 0)), m[4], m[5], true)
	var p: GPUParticles3D = ForestFx._particles(self, "Motes", m[2], 8.0, m[1], m[3], mat, pm)
	p.position = m[0]


func _fire(at: Vector3, size: float) -> void:
	var fx: ForestFx = ForestFx.new()
	var holder: Node3D = Node3D.new()
	add_child(holder)
	holder.position = at
	fx._campfire(holder, _Flat.new(), Vector2.ZERO, size, 0.0)
	(holder.find_child("Embers", true, false) as Node3D).visible = false  # sparks of its own in `motes`


class _Flat extends ForestTerrain:
	func _init() -> void:
		super(1)

	func height(_x: float, _z: float) -> float:
		return 0.0
