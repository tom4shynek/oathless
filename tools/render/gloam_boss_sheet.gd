extends SceneTree
## The Hollow Reeve in the game's renderer, straight from the file (no import needed), any moment of any clip from anywhere:
##   tools/blender/blend.sh tools/render/gloam_boss_sheet.gd --out=/abs/sheet.jpg --cols=4 --px=420x480 --shots=idle:0:-30:8:7:0:2.9,slam:0.5:-60:12:10:0:2.4:1
## one shot = clip : moment 0..1 : yaw : pitch : how many metres fit across : x : height : z of what it looks at. With --clip=slam --n=6 [--view=-60:12:10:0:2.4:0] a row of one clip.

const FILE: String = "res://assets/source_models/creatures/hollow_reeve.gltf"

var opt: Dictionary = {"out": "", "cols": "4", "px": "420x480", "shots": "", "clip": "", "n": "6", "view": "-50:14:9.5:0:2.6:0"}
var vp: SubViewport
var cam: Camera3D
var label: Label
var player: AnimationPlayer


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		if kv.size() == 2:
			opt[kv[0]] = kv[1]
	_run.call_deferred()


func _run() -> void:
	_studio()
	var shots: PackedStringArray = String(opt["shots"]).split(",", false)
	for clip: String in String(opt["clip"]).split(",", false):
		for i: int in int(opt["n"]):
			shots.append("%s:%.3f:%s" % [clip, i / float(int(opt["n"]) - 1), opt["view"]])
	var cols: int = int(opt["cols"])
	var sheet: Image = Image.create(cols * vp.size.x, ceili(shots.size() / float(cols)) * vp.size.y, false, Image.FORMAT_RGB8)
	for i: int in shots.size():
		sheet.blit_rect(await _shoot(shots[i].split(":")), Rect2i(Vector2i.ZERO, vp.size), Vector2i(i % cols, i / cols) * vp.size)
	sheet.save_jpg(opt["out"], 0.9)
	print("SHEET ", opt["out"])
	quit()


func _studio() -> void:
	var px: PackedStringArray = String(opt["px"]).split("x")
	vp = SubViewport.new()
	vp.size = Vector2i(int(px[0]), int(px[1]))
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.own_world_3d = true
	root.add_child(vp)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#5d686b")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a9b8c4")
	env.ambient_light_energy = 1.1
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	env.ssao_enabled = true
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	_light(Vector3(-46, -140, 0), Color("#efe6d6"), 2.6, true)
	_light(Vector3(-30, 20, 0), Color("#b9c9d6"), 0.7, false)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(80, 80)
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
	cam.fov = 24.0
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 0.1
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	vp.add_child(cam)
	cam.make_current()
	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	if doc.append_from_file(ProjectSettings.globalize_path(FILE), state) != OK:
		push_error("cannot read " + FILE)
	var scene: Node = doc.generate_scene(state)
	vp.add_child(scene)
	player = scene.find_children("*", "AnimationPlayer", true, false)[0]
	label = Label.new()
	label.add_theme_font_size_override("font_size", maxi(11, vp.size.x / 26))
	label.add_theme_color_override("font_shadow_color", Color.BLACK)
	label.position = Vector2(8, 4)
	vp.add_child(label)


func _light(turn: Vector3, color: Color, energy: float, shadow: bool) -> void:
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = turn
	sun.light_color = color
	sun.light_energy = energy
	sun.shadow_enabled = shadow
	sun.directional_shadow_max_distance = 60.0
	vp.add_child(sun)


func _shoot(s: PackedStringArray) -> Image:
	(player.get_parent().find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D).reset_bone_poses()
	player.play(s[0])
	player.seek(player.get_animation(s[0]).length * float(s[1]), true)
	player.pause()
	var yaw: float = deg_to_rad(float(s[2]))
	var pitch: float = deg_to_rad(float(s[3]))
	var at: Vector3 = Vector3(float(s[5]), float(s[6]), float(s[7]) if s.size() > 7 else 0.0)
	cam.position = at + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * float(s[4]) * 0.5 / tan(deg_to_rad(12.0))
	cam.look_at(at, Vector3.UP)
	label.text = "%s %.2f s" % [s[0], player.get_animation(s[0]).length * float(s[1])]
	for i: int in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	var im: Image = vp.get_texture().get_image()
	im.convert(Image.FORMAT_RGB8)
	return im
