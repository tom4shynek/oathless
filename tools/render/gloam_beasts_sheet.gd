extends SceneTree
## The animals of the Gloamfields on dark grass in a grey light, straight from the files (no import needed):
##   tools/blender/blend.sh tools/render/gloam_beasts_sheet.gd --out=/abs/dir [--only=black_goat,fog_fox] [--do=stand,poses] [--px=340]
## stand -> beasts.jpg: side, front, three-quarter and the game camera (50 degrees from above); poses -> beasts_poses.jpg: moments of the clips.
## --clip=walk --n=8 -> <only>_walk.jpg: one clip in n frames, from the side and from the game camera.

const NAMES: Array[String] = ["fallow_deer", "black_hare", "stray_sheep", "field_hog", "black_goat", "gaunt_hound", "black_shuck", "bramble_bull", "fog_fox", "gallows_raven"]
const SIDE: Vector2 = Vector2(-90, 8)
const GAME: Vector2 = Vector2(-35, 50)
const VIEWS: Array[Vector2] = [SIDE, Vector2(0, 8), Vector2(-38, 14), GAME]

var opt: Dictionary = {"only": "", "out": "", "do": "stand,poses", "px": "340", "clip": "", "n": "8"}
var vp: SubViewport
var cam: Camera3D
var label: Label
var holder: Node3D


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		if kv.size() == 2:
			opt[kv[0]] = kv[1]
	_run.call_deferred()


func _run() -> void:
	var names: Array[String] = []
	for n: String in NAMES:
		if (opt["only"] == "" or n in String(opt["only"]).split(",")) and FileAccess.file_exists(_file(n)):
			names.append(n)
	DirAccess.make_dir_recursive_absolute(opt["out"])
	_studio(int(opt["px"]))
	if opt["clip"] != "":
		for n: String in names:
			await _clip(n, opt["clip"], int(opt["n"]))
	else:
		if "stand" in opt["do"]:
			await _stand(names)
		if "poses" in opt["do"]:
			await _poses(names)
	quit()


func _file(n: String) -> String:
	return ProjectSettings.globalize_path("res://assets/source_models/creatures/%s.gltf" % n)


func _studio(px: int) -> void:
	vp = SubViewport.new()
	vp.size = Vector2i(px, px)
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.own_world_3d = true
	root.add_child(vp)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#5d686b")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a9b8c4")
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-46, -140, 0)
	sun.light_color = Color("#efe6d6")
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	vp.add_child(sun)
	var fill: DirectionalLight3D = DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-30, 20, 0)
	fill.light_color = Color("#b9c9d6")
	fill.light_energy = 0.7
	vp.add_child(fill)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(60, 60)
	ground.mesh = plane
	var m: StandardMaterial3D = StandardMaterial3D.new()
	var noise: NoiseTexture2D = NoiseTexture2D.new()
	noise.noise = FastNoiseLite.new()
	(noise.noise as FastNoiseLite).frequency = 0.06
	noise.seamless = true
	var ramp: Gradient = Gradient.new()
	ramp.set_color(0, Color("#1f2a22"))
	ramp.set_color(1, Color("#3c4a38"))
	noise.color_ramp = ramp
	m.albedo_texture = noise
	m.uv1_scale = Vector3(24, 24, 24)
	m.roughness = 1.0
	ground.material_override = m
	vp.add_child(ground)
	cam = Camera3D.new()
	cam.fov = 26.0
	vp.add_child(cam)
	cam.make_current()
	holder = Node3D.new()
	vp.add_child(holder)
	label = Label.new()
	label.add_theme_font_size_override("font_size", maxi(11, px / 24))
	label.add_theme_color_override("font_shadow_color", Color.BLACK)
	label.position = Vector2(6, 3)
	vp.add_child(label)


func _put(n: String) -> Array:
	for c: Node in holder.get_children():
		c.free()
	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	if doc.append_from_file(_file(n), state) != OK:
		push_error("cannot read " + n)
	var scene: Node = doc.generate_scene(state)
	holder.add_child(scene)
	var box: AABB = AABB()
	var tris: int = 0
	for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for s: int in mi.mesh.get_surface_count():
			tris += (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		box = mi.get_aabb() if box.size == Vector3.ZERO else box.merge(mi.get_aabb())
	var ap: AnimationPlayer = scene.find_children("*", "AnimationPlayer", true, false)[0]
	if n == "gallows_raven":
		box = AABB(Vector3(-0.3, 0, -0.35), Vector3(0.6, 0.55, 0.75))
	return [ap, box, tris]


func _pose(ap: AnimationPlayer, clip: String, at: float) -> void:
	for sk: Node in ap.get_parent().find_children("*", "Skeleton3D", true, false):
		(sk as Skeleton3D).reset_bone_poses()  # a clip leaves alone the bones it does not move
	ap.play(clip)
	ap.seek(ap.get_animation(clip).length * at, true)
	ap.pause()


func _shoot(box: AABB, view: Vector2, words: String, wide: float = 1.0) -> Image:
	var yaw: float = deg_to_rad(view.x)
	var pitch: float = deg_to_rad(view.y)
	var dir: Vector3 = Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	cam.position = box.get_center() + dir * box.size.length() * 0.5 / tan(deg_to_rad(13.0)) * 0.86 * wide
	cam.near = 0.02
	cam.look_at(box.get_center(), Vector3.UP)
	label.text = words
	for i: int in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	var im: Image = vp.get_texture().get_image()
	im.convert(Image.FORMAT_RGB8)
	return im


func _sheet(shots: Array[Image], cols: int, path: String) -> void:
	var px: int = vp.size.x
	var sheet: Image = Image.create(cols * px, ceili(shots.size() / float(cols)) * px, false, Image.FORMAT_RGB8)
	for i: int in shots.size():
		if shots[i]:
			sheet.blit_rect(shots[i], Rect2i(0, 0, px, px), Vector2i(i % cols, i / cols) * px)
	sheet.save_jpg(String(opt["out"]).path_join(path), 0.88)
	print("SHEET ", path)


func _stand(names: Array[String]) -> void:
	var shots: Array[Image] = []
	for n: String in names:
		var got: Array = _put(n)
		_pose(got[0], "idle", 0.0)
		for i: int in 4:
			shots.append(await _shoot(got[1], VIEWS[i], "%s  %d tris" % [n, got[2]] if i == 0 else ""))
	_sheet(shots, 4 if names.size() < 3 else 8, "beasts.jpg")


func _poses(names: Array[String]) -> void:
	var shots: Array[Image] = []
	for n: String in names:
		var got: Array = _put(n)
		var ap: AnimationPlayer = got[0]
		var third: String = "attack" if ap.has_animation("attack") else "graze"
		for c: Array in [["walk", 0.0], ["walk", 0.33], ["walk", 0.67], ["run", 0.0], ["run", 0.5], [third, 0.3], [third, 0.5], [third, 0.75], ["die", 0.3], ["die", 0.6], ["die", 1.0]]:
			_pose(ap, c[0], c[1])
			shots.append(await _shoot(got[1], Vector2(-62, 24), "%s %s %d %%" % [n, c[0], roundi(c[1] * 100)], 1.45))
		var last: String = "idle"
		for c: String in ["fly", "howl", "graze"]:
			if ap.has_animation(c):
				last = c
				break
		_pose(ap, last, 0.5)
		shots.append(await _shoot(got[1], GAME, "%s, game camera" % last, 1.5))
	_sheet(shots, 12, "beasts_poses.jpg")


func _clip(n: String, clip: String, count: int) -> void:
	var got: Array = _put(n)
	var shots: Array[Image] = []
	for v: Vector2 in [SIDE, GAME]:
		for i: int in count:
			_pose(got[0], clip, i / float(count - 1))
			shots.append(await _shoot(got[1], v, "%s %d %%" % [clip, roundi(100.0 * i / (count - 1))], 1.2))
	_sheet(shots, count, "%s_%s.jpg" % [n, clip])
