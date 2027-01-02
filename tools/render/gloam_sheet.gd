extends SceneTree
## Pictures of the Gloamfields kit in even light, straight from the files (no import needed):
##   tools/blender/blend.sh tools/render/gloam_sheet.gd --only=croft_,mill_ --out=/abs/dir [--name=mill] [--px=420] [--cols=5] [--dir=items]
## -> <out>/<name>.jpg, each model with its triangle count and size; a hero-high (1.8 m) post stands by things over 1.5 m. --yaw=, --pitch= turn the camera.
## --dir = another folder of assets/source_models (creatures, chests, items); --list=/abs/file = names, one a line.

const FOLIAGE: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
const SURFACE: Shader = preload("res://assets/shaders/world/surface.gdshader")

var opt: Dictionary = {"only": "", "out": "", "name": "gloam", "px": "420", "cols": "5", "dir": "gloam", "yaw": "30", "pitch": "20"}
var _materials: Dictionary = {}


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		if kv.size() == 2:
			opt[kv[0]] = kv[1]
	_run.call_deferred()


func _run() -> void:
	var folder: String = "res://assets/source_models/%s/" % opt["dir"]
	var names: Array[String] = []
	for f: String in DirAccess.get_files_at(ProjectSettings.globalize_path(folder)):
		if not f.ends_with(".gltf"):
			continue
		for o: String in String(opt["only"]).split(","):
			if f.begins_with(o):
				names.append(f.get_basename())
				break
	names.sort()
	if names.is_empty():
		print("SHEET: nothing begins with ", opt["only"])
		quit(1)
		return
	var px: int = int(opt["px"])
	var cols: int = mini(int(opt["cols"]), names.size())
	var vp: SubViewport = _studio(px)
	var sheet: Image = Image.create(cols * px, ceili(names.size() / float(cols)) * px, false, Image.FORMAT_RGB8)
	for i: int in names.size():
		var shot: Image = await _shot(vp, folder, names[i])
		shot.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(shot, Rect2i(0, 0, px, px), Vector2i(i % cols, i / cols) * px)
	var path: String = String(opt["out"]).path_join(String(opt["name"]) + ".jpg")
	DirAccess.make_dir_recursive_absolute(opt["out"])
	sheet.save_jpg(path, 0.88)
	print("SHEET: %d models -> %s" % [names.size(), path])
	quit()


func _studio(px: int) -> SubViewport:
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(px, px)
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.own_world_3d = true
	root.add_child(vp)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.27, 0.31, 0.35)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.68, 0.76, 0.9)
	env.ambient_light_energy = 0.65
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, -35, 0)
	sun.light_color = Color("#fff0dc")
	sun.light_energy = 2.4
	sun.shadow_enabled = true
	vp.add_child(sun)
	var cam: Camera3D = Camera3D.new()
	cam.name = "Cam"
	cam.fov = 30.0
	cam.far = 4000.0
	vp.add_child(cam)
	cam.make_current()
	var holder: Node3D = Node3D.new()
	holder.name = "Holder"
	vp.add_child(holder)
	var label: Label = Label.new()
	label.name = "Label"
	label.add_theme_font_size_override("font_size", 15)
	label.position = Vector2(6, 3)
	vp.add_child(label)
	return vp


func _shot(vp: SubViewport, folder: String, model: String) -> Image:
	var holder: Node3D = vp.get_node("Holder")
	for c: Node in holder.get_children():
		c.free()
	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	if doc.append_from_file(ProjectSettings.globalize_path(folder + model + ".gltf"), state) != OK:
		push_error("cannot read " + model)
	var scene: Node = doc.generate_scene(state)
	holder.add_child(scene)
	var box: AABB = AABB()
	var tris: int = 0
	for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for s: int in mi.mesh.get_surface_count():
			var src: Material = mi.mesh.surface_get_material(s)
			if src and src.resource_name.begins_with("GL_"):
				mi.set_surface_override_material(s, _material(src))
			tris += (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		var b: AABB = mi.global_transform * mi.get_aabb()
		box = b if box.size == Vector3.ZERO else box.merge(b)
	if box.size.y > 1.5 and opt["dir"] == "gloam":
		var man: MeshInstance3D = MeshInstance3D.new()
		var cap: CapsuleMesh = CapsuleMesh.new()
		cap.radius = 0.16
		cap.height = 1.8
		man.mesh = cap
		man.position = Vector3(box.position.x - 0.4, 0.9, box.end.z)
		holder.add_child(man)
	var cam: Camera3D = vp.get_node("Cam")
	var yaw: float = deg_to_rad(float(opt["yaw"]))
	var pitch: float = deg_to_rad(float(opt["pitch"]))
	var dir: Vector3 = Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	cam.global_position = box.get_center() + dir * maxf(box.size.length() * 0.5, 0.05) / tan(deg_to_rad(15.0)) * 0.95
	cam.near = maxf(0.01, box.size.length() * 0.02)
	cam.look_at(box.get_center(), Vector3.UP)
	(vp.get_node("Label") as Label).text = "%s   %d tris   %.1f x %.1f x %.1f m" % [model, tris, box.size.x, box.size.z, box.size.y]
	for i: int in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	return vp.get_texture().get_image()


func _material(src: Material) -> Material:
	var key: String = src.resource_name
	if key.contains("glow") or key.contains("metal") or key.contains("gloss"):
		return src
	if not _materials.has(key):
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = FOLIAGE if key.contains("foliage") else SURFACE
		if not key.contains("foliage"):
			m.set_shader_parameter("roughness", 0.85)
			m.set_shader_parameter("wind_strength", 0.0)
		else:
			m.set_shader_parameter("backlight_tint", Color(0.45, 0.55, 0.3))
		m.set_shader_parameter("albedo_tex", (src as BaseMaterial3D).albedo_texture)
		_materials[key] = m
	return _materials[key]
