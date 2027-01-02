extends SceneTree
## Every model of LIST alone: whole from the front, whole from behind, the face; one sheet OUT. CLIPS=walk,talk adds rows of movement instead.
func _initialize() -> void:
	_run()
func _run() -> void:
	await process_frame
	var w: int = 400; var h: int = 640
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(w, h); vp.msaa_3d = Viewport.MSAA_4X; vp.own_world_3d = true; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR; env.background_color = Color("#3b4540"); env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.7, 0.76, 0.82); env.ambient_light_energy = 0.8; env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we: WorldEnvironment = WorldEnvironment.new(); we.environment = env; vp.add_child(we)
	var d: DirectionalLight3D = DirectionalLight3D.new(); d.light_energy = 1.7; d.shadow_enabled = true; vp.add_child(d)
	var cam: Camera3D = Camera3D.new(); cam.fov = 24.0; vp.add_child(cam); cam.make_current()
	var list: PackedStringArray = OS.get_environment("LIST").split(",")
	var clips: PackedStringArray = OS.get_environment("CLIPS").split(",", false)
	var rows: int = 3 if clips.is_empty() else clips.size()
	var sheet: Image = Image.create(w * list.size(), h * rows, false, Image.FORMAT_RGB8)
	for k: int in list.size():
		var g: GLTFDocument = GLTFDocument.new(); var st: GLTFState = GLTFState.new()
		if g.append_from_file(list[k], st) != OK:
			print("ERROR ", list[k]); continue
		var m: Node3D = g.generate_scene(st); vp.add_child(m)
		var ap: AnimationPlayer = m.find_child("AnimationPlayer", true, false)
		var top: float = 0.0
		var sk: Skeleton3D = m.find_child("Skeleton3D", true, false)
		if sk == null: sk = m.find_children("*", "Skeleton3D", true, false)[0]
		top = (sk.global_transform * sk.get_bone_global_pose(sk.find_bone("head"))).origin.y
		for r: int in rows:
			var clip: String = "idle" if clips.is_empty() else clips[r].get_slice(":", 0)
			var at: float = 0.6 if clips.is_empty() else clips[r].get_slice(":", 1).to_float()
			if ap and ap.has_animation(clip):
				ap.play(clip); ap.seek(at, true); ap.pause()
			elif ap: print("no clip ", clip, " ", ap.get_animation_list())
			var yaw: float = [20.0, 200.0, 12.0][r] if clips.is_empty() else clips[r].get_slice(":", 2).to_float()
			var close: bool = clips.is_empty() and r == 2
			var mid: Vector3 = Vector3(0, top + 0.05, 0) if close else Vector3(0, (top + 0.28) * 0.5, 0)
			var dist: float = 1.25 if close else (top + 0.5) * 2.45
			var b: Basis = Basis(Vector3.UP, deg_to_rad(yaw))
			cam.position = mid + b * Vector3(0, 0.02 if close else 0.15, dist); cam.look_at(mid)
			d.basis = b * Basis.from_euler(Vector3(deg_to_rad(-38), deg_to_rad(35), 0))
			for i: int in 4: await process_frame
			await RenderingServer.frame_post_draw
			var im: Image = vp.get_texture().get_image(); im.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(im, Rect2i(0, 0, w, h), Vector2i(w * k, h * r))
		m.free()
	sheet.save_jpg(OS.get_environment("OUT"), 0.92)
	quit()
