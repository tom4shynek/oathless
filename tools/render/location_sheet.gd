extends SceneTree
## The small locations put together from their object sets (tools/blender/locations.py), with their inhabitants, in
## the kit's own materials: docs/locations/<name>.jpg. Needs a window:
##   Godot --path . --always-on-top --script res://tools/render/location_sheet.gd [-- --only=wolf_territory,forest_cave]
## The layouts live in scripts/world/location_layouts.gd, shared with the game.

const KIT: String = "res://assets/source_models/wildwood/"
const CREATURES: String = "res://assets/source_models/creatures/"
const FOLIAGE_SHADER: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
const SURFACE_SHADER: Shader = preload("res://assets/shaders/world/surface.gdshader")
const SIZE: Vector2i = Vector2i(2400, 1350)

const PLACES: Dictionary = LocationLayouts.LAYOUTS

var _materials: Dictionary = {}


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var only: PackedStringArray = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.substr(7).split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://docs/locations"))
	for place: String in PLACES:
		if only.is_empty() or only.has(place):
			await _picture(place, PLACES[place])
	quit()


func _picture(id: String, p: Dictionary) -> void:
	var vp: SubViewport = SubViewport.new()
	vp.size = SIZE
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	_light(vp, p)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(90, 90)
	ground.mesh = plane
	var gm: StandardMaterial3D = StandardMaterial3D.new()
	gm.albedo_texture = load("res://assets/textures/ground/%s.png" % p.ground)
	gm.albedo_color = Color(0.72, 0.72, 0.72)
	gm.uv1_scale = Vector3(30, 30, 1)
	gm.roughness = 1.0
	ground.material_override = gm
	vp.add_child(ground)
	var triangles: int = 0
	for o: Array in p.objects:
		triangles += _add(vp, KIT + o[0] + ".gltf", o, true)
	for o: Array in p.beings:
		if o[0] == "hero":
			_add(vp, "res://assets/source_models/hero/wanderer.gltf", o, false)
		else:
			_add(vp, CREATURES + o[0] + ".gltf", o, false)
	_forest(vp, p)
	for l: Array in p.lamps:
		var lamp: OmniLight3D = OmniLight3D.new()
		vp.add_child(lamp)
		lamp.position = Vector3(l[0], l[1], l[2])
		lamp.light_color = l[3]
		lamp.light_energy = l[4]
		lamp.omni_range = l[5]
	var cam: Camera3D = Camera3D.new()
	cam.fov = 40.0
	vp.add_child(cam)
	cam.make_current()
	cam.look_at_from_position(p.from, p.to)
	for i: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var path: String = "res://docs/locations/%s.jpg" % id
	vp.get_texture().get_image().save_jpg(ProjectSettings.globalize_path(path), 0.92)
	print("%s: %d objects, %d triangles -> %s" % [id, (p.objects as Array).size(), triangles, path])
	vp.queue_free()


func _add(vp: Node, path: String, o: Array, kit: bool) -> int:
	var model: Node3D = (load(path) as PackedScene).instantiate()
	vp.add_child(model)
	model.position = Vector3(o[1], o[5] if o.size() > 5 else 0.0, o[2])
	model.rotation_degrees.y = o[3]
	model.scale = Vector3.ONE * float(o[4] if o.size() > 4 else 1.0)
	for anim: AnimationPlayer in model.find_children("*", "AnimationPlayer", true, false):
		for n: String in anim.get_animation_list():
			if n.to_lower().contains("idle"):
				anim.play(n)
	var triangles: int = 0
	if kit:
		for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			triangles += floori(mi.mesh.get_faces().size() / 3.0)
			for i: int in mi.mesh.get_surface_count():
				mi.set_surface_override_material(i, _material(mi.mesh.surface_get_material(i)))
	return triangles


## Trees and undergrowth behind and beside the place, none between it and the camera.
func _forest(vp: Node, p: Dictionary) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 7
	var trees: Array[String] = ["fir_01", "fir_03", "spruce_01", "spruce_02", "pine_01", "beech_02", "birch_02"]
	if p.get("dead", false):
		trees = ["twisted_01", "twisted_02", "snag_01", "snag_02", "spruce_01", "fir_02"]
	var low: Array[String] = ["fern_01", "fern_03", "bush_02", "grass_tall_01", "grass_tall_03", "grass_02", "dock_01", "stones_01"]
	var cam: Vector3 = p.from
	for i: int in 70:
		var a: float = rng.randf() * TAU
		var r: float = float(p.ring) + rng.randf() * 18.0
		var at: Vector2 = Vector2(cos(a), sin(a)) * r
		if at.y > 1.0 and absf(at.x) < 18.0 or at.y > 12.0:
			continue
		var tree: String = trees[rng.randi() % trees.size()]
		if ResourceLoader.exists(KIT + tree + ".gltf"):
			_add(vp, KIT + tree + ".gltf", [tree, at.x, at.y, rng.randf() * 360.0, rng.randf_range(0.8, 1.15)], true)
	for i: int in 150:
		var a: float = rng.randf() * TAU
		var r: float = float(p.ring) * rng.randf_range(0.66, 1.5)
		var at: Vector2 = Vector2(cos(a), sin(a)) * r
		if at.distance_to(Vector2(cam.x, cam.z)) < 7.0:
			continue
		var plant: String = low[rng.randi() % low.size()]
		if ResourceLoader.exists(KIT + plant + ".gltf"):
			_add(vp, KIT + plant + ".gltf", [plant, at.x, at.y, rng.randf() * 360.0, rng.randf_range(0.8, 1.3)], true)


func _material(src: Material) -> Material:
	var key: String = src.resource_name if src else "none"
	if key.contains("glow") or key.contains("metal") or key.contains("gloss"):
		return src  # keeps its own shading, as in the game
	if not _materials.has(key):
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = FOLIAGE_SHADER if key.contains("foliage") else SURFACE_SHADER
		if not key.contains("foliage"):
			m.set_shader_parameter("roughness", 0.85)
			m.set_shader_parameter("wind_strength", 0.0)
		m.set_shader_parameter("albedo_tex", (src as BaseMaterial3D).albedo_texture if src is BaseMaterial3D else null)
		_materials[key] = m
	return _materials[key]


func _light(vp: Node, p: Dictionary) -> void:
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = p.sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.7, 0.8)
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.fog_enabled = true
	env.fog_light_color = p.sky
	env.fog_density = 0.01
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -38, 0)
	sun.light_color = Color("#ffe6c4")
	sun.light_energy = p.sun
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60.0
	vp.add_child(sun)
