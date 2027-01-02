extends SceneTree
## Old and new people side by side: whole and close. -- --out=/dir --only=maud,tor
var out: String = ""
var only: PackedStringArray = []

func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.trim_prefix("--out=")
		if a.begins_with("--only="): only = a.trim_prefix("--only=").split(",")
	_run.call_deferred()

func _load(path: String) -> Node3D:
	var d: GLTFDocument = GLTFDocument.new()
	var st: GLTFState = GLTFState.new()
	if d.append_from_file(path, st) != OK:
		push_error("no " + path)
		return Node3D.new()
	return d.generate_scene(st) as Node3D

func _run() -> void:
	for id: String in only:
		var sheet: Image = Image.create(1840, 760, false, Image.FORMAT_RGB8)
		for k: int in 4:
			var vp: SubViewport = SubViewport.new()
			vp.size = Vector2i(460, 760)
			vp.msaa_3d = Viewport.MSAA_4X
			vp.own_world_3d = true
			vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
			root.add_child(vp)
			var model: Node3D = _load("/private/tmp/claude-501/s/033122054864/scratchpad/view/%s/npc_%s.gltf" % ["old" if k % 2 == 0 else "new", id])
			vp.add_child(model)
			var ap: AnimationPlayer = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap:
				ap.play("idle")
				ap.seek(0.6, true)
				ap.pause()
			for m: Node in model.find_children("*", "MeshInstance3D", true, false):
				for s: int in (m as MeshInstance3D).mesh.get_surface_count():
					var mt: StandardMaterial3D = (m as MeshInstance3D).mesh.surface_get_material(s) as StandardMaterial3D
					if mt: mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			var env: Environment = Environment.new()
			env.background_mode = Environment.BG_COLOR
			env.background_color = Color("#1b2420")
			env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
			env.ambient_light_color = Color(0.62, 0.72, 0.82)
			env.ambient_light_energy = 0.5
			env.tonemap_mode = Environment.TONE_MAPPER_ACES
			var we: WorldEnvironment = WorldEnvironment.new()
			we.environment = env
			vp.add_child(we)
			for l: Array in [[Vector3(-38, 35, 0), 2.0, Color(1, 0.93, 0.8)], [Vector3(-20, 200, 0), 0.9, Color(0.7, 0.85, 1)]]:
				var d: DirectionalLight3D = DirectionalLight3D.new()
				d.rotation_degrees = l[0]
				d.light_energy = l[1]
				d.light_color = l[2]
				d.shadow_enabled = true
				vp.add_child(d)
			var cam: Camera3D = Camera3D.new()
			vp.add_child(cam)
			cam.fov = 24.0
			var low: float = 0.84 if id in ["tansy", "fenwick"] else 1.0
			var to: Vector3 = Vector3(0, 0.95, 0) if k < 2 else Vector3(0, 1.58, 0.02)
			var far: float = 5.1 if k < 2 else 1.75
			cam.look_at_from_position(to + Vector3(sin(0.38), 0.06, cos(0.38)) * far, to)
			cam.make_current()
			for f: int in 5: await process_frame
			await RenderingServer.frame_post_draw
			var im: Image = vp.get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(im, Rect2i(0, 0, 460, 760), Vector2i(k * 460, 0))
			vp.queue_free()
			await process_frame
		sheet.save_jpg(out + "/" + id + ".jpg", 0.93)
		print("shot ", id)
	quit()
