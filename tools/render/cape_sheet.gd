extends SceneTree
## Cloaks in motion, frame by frame -> --out=/abs/dir/<name>.png: he stands, runs off, runs, turns, stops. Needs a window:
##   Godot --path . --script res://tools/render/cape_sheet.gd -- --out=/abs/dir [--only=own,forest_guardian,stag_cloak] [--yaw=70]

const CELL: Vector2i = Vector2i(250, 300)
const WHAT: PackedStringArray = ["own", "guardian_iron", "forest_guardian", "forestheart_druid", "stag_cloak", "raven_cloak", "heart_cloak", "wolf_cloak", "verdant_cloak", "aurora_cape"]
## Seconds at which a picture is taken; he runs from 0.5 to 2.6, turns half round at 1.7.
const SHOTS: Array[float] = [0.45, 0.62, 0.8, 1.0, 1.25, 1.5, 1.66, 1.8, 1.95, 2.2, 2.5, 2.7, 2.85, 3.0, 3.3, 4.2]

var _yaw: float = 70.0


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = "/tmp"
	var what: PackedStringArray = WHAT
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		elif a.begins_with("--only="):
			what = a.substr(7).split(",")
		elif a.begins_with("--yaw="):
			_yaw = a.substr(6).to_float()
	DirAccess.make_dir_recursive_absolute(out)
	for id: String in what:
		(await _strip(id)).save_png("%s/%s.png" % [out, id])
	quit()


func _strip(id: String) -> Image:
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
	sun.rotation_degrees = Vector3(-42, 60, 0)
	sun.light_energy = 1.8
	vp.add_child(sun)
	var hero: Node3D = (load(HeroPreview.MODEL) as PackedScene).instantiate()
	var walker: Node3D = Node3D.new()
	vp.add_child(walker)
	walker.add_child(hero)
	var animator: HeroAnimator = HeroAnimator.new()
	walker.add_child(animator)
	animator.setup(hero)
	animator.set_process(false)
	var cloth: CapeCloth = CapeCloth.on(hero)
	cloth.set_process(false)
	if HeroOutfit.SETS.has(id):
		var ids: PackedStringArray = []
		for piece: String in HeroOutfit.SETS[id]:
			ids.append("%s_%s" % [id, piece])
		HeroOutfit.dress(hero, ids)
	elif id != "own":
		var w: Wardrobe = Wardrobe.new()
		for one: String in id.split("+"):
			w.give(one)
			w.wear(one)
		CosmeticLook.dress(hero, w)
		w.free()
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	@warning_ignore("integer_division")
	var cols: int = SHOTS.size() / 2
	var sheet: Image = Image.create(CELL.x * cols, CELL.y * 2, false, Image.FORMAT_RGB8)
	var t: float = 0.0
	var speed: float = 0.0
	var turned: float = 0.0
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var spent: int = 0
	var frames: int = 0
	for k: int in SHOTS.size():
		while t < SHOTS[k]:
			var dt: float = 1.0 / 60.0
			t += dt
			speed = move_toward(speed, 5.0 if t > 0.5 and t < 2.6 else 0.0, 30.0 * dt)
			turned = move_toward(turned, PI if t > 1.7 else 0.0, 12.0 * dt)
			walker.rotation.y = turned
			walker.position += walker.basis.z * speed * dt
			animator.speed = speed
			animator.advance(dt)
			var began: int = Time.get_ticks_usec()
			cloth.advance(dt, skeleton.global_transform)
			spent += Time.get_ticks_usec() - began
			frames += 1
		var mid: Vector3 = walker.position + Vector3(0, 0.95, 0)
		cam.look_at_from_position(mid + Vector3(0, 0.25, 1).rotated(Vector3.UP, deg_to_rad(_yaw)) * 5.6, mid)
		await process_frame
		await process_frame
		await RenderingServer.frame_post_draw
		var shot: Image = vp.get_texture().get_image()
		shot.convert(Image.FORMAT_RGB8)
		@warning_ignore("integer_division")
		sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, CELL), Vector2i(k % cols * CELL.x, k / cols * CELL.y))
	print("CAPE %s: %d us a frame" % [id, spent / frames])
	vp.queue_free()
	return sheet
