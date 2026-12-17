extends SceneTree
## Frames of the hero's clips -> docs/hero/hero_moves.png. Needs a window:
##   Godot --path . --always-on-top --script res://tools/render/hero_moves_sheet.gd -- [--only=run,roll] [--yaw=70] [--out=/abs/file.png]

const MODEL: String = "res://assets/source_models/hero/wanderer.gltf"
const CELL: Vector2i = Vector2i(250, 290)
const FRAMES: int = 9


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var clips: PackedStringArray = ["walk", "run", "run_back", "roll", "slash", "slash_back", "zap", "shoot", "pick"]
	var yaw: float = 68.0
	var out: String = ProjectSettings.globalize_path("res://docs/hero/hero_moves.png")
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			clips = a.substr(7).split(",")
		if a.begins_with("--yaw="):
			yaw = a.substr(6).to_float()
		if a.begins_with("--out="):
			out = a.substr(6)
	var vp: SubViewport = SubViewport.new()
	vp.size = CELL
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var env: WorldEnvironment = WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#3a444a")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("#b8c4cc")
	vp.add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, 40, 0)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	vp.add_child(sun)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(30, 30)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = Color("#56604f")
	plane.material = mat
	ground.mesh = plane
	vp.add_child(ground)
	var hero: Node3D = (load(MODEL) as PackedScene).instantiate()
	vp.add_child(hero)
	var hand: BoneAttachment3D = BoneAttachment3D.new()
	(hero.find_child("Skeleton3D", true, false) as Skeleton3D).add_child(hand)
	hand.bone_name = "hand.R"
	var player: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	var sheet: Image = Image.create(CELL.x * FRAMES, CELL.y * clips.size(), false, Image.FORMAT_RGB8)
	for c: int in clips.size():
		var side: float = yaw if not clips[c] in ["slash", "slash_back", "zap"] else 25.0
		cam.look_at_from_position(Vector3(0, 0.9, 0) + Vector3(0, 0.12, 1).rotated(Vector3.UP, deg_to_rad(side)) * 5.2, Vector3(0, 0.92, 0))
		for n: Node in hand.get_children():
			n.free()
		var held: String = {"zap": "wand", "slash": "sword", "slash_back": "sword", "roll": "sword", "run": "sword"}.get(clips[c], "")
		if held != "":
			var tool: Node3D = (load("res://assets/source_models/gear/%s.glb" % held) as PackedScene).instantiate()
			tool.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0, 0)), Vector3(0.016, 0.09, 0.0))
			hand.add_child(tool)
		player.play(clips[c])
		player.pause()
		for f: int in FRAMES:
			player.seek(player.current_animation_length * f / (FRAMES - 1.0 if not clips[c] in ["walk", "run", "run_back"] else float(FRAMES)), true)
			for k: int in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			var image: Image = vp.get_texture().get_image()
			image.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(image, Rect2i(Vector2i.ZERO, CELL - Vector2i(2, 2)), Vector2i(f * CELL.x, c * CELL.y))
	sheet.save_png(out)
	print("Sheet: ", out)
	quit()
