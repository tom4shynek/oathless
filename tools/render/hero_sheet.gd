extends "res://tools/render/model_sheet.gd"
## The sculpted hero next to the first one, in motion, and among the creatures -> docs/hero/hero_sheet.png.
## Needs a window and Forward+: Godot --path . --always-on-top --script res://tools/render/hero_sheet.gd

const OLD: String = "res://assets/source_models/hero/hero.glb"
const NEW: String = "res://assets/source_models/hero/wanderer.gltf"
const SWORD: String = "res://assets/source_models/gear/sword.glb"
const AXE: String = "res://assets/source_models/tools/stone_axe.gltf"
const GRIP: Vector3 = Vector3(0.016, 0.09, 0.0)


func _run() -> void:
	var sheet: Image = Image.create(2400, 3050, false, Image.FORMAT_RGB8)
	#        model, animation, time (0..1), held, camera yaw, pitch, distance, target height, size, place, label
	for s: Array in [
		[OLD, "idle", 0.1, "", -22.0, 6.0, 4.9, 0.9, Vector2i(1200, 1250), Vector2i(0, 0), "Dosavadní"],
		[NEW, "idle", 0.1, "", -22.0, 6.0, 4.9, 0.9, Vector2i(1200, 1250), Vector2i(1200, 0), "Nový"],
		[NEW, "idle", 0.1, "", -28.0, 3.0, 1.35, 1.63, Vector2i(600, 800), Vector2i(0, 1250), ""],
		[NEW, "idle", 0.1, "", 155.0, 8.0, 4.6, 0.92, Vector2i(600, 800), Vector2i(600, 1250), ""],
		[NEW, "walk", 0.3, AXE, 55.0, 8.0, 4.9, 0.92, Vector2i(600, 800), Vector2i(1200, 1250), ""],
		[NEW, "slash", 0.34, SWORD, -20.0, 8.0, 5.4, 1.05, Vector2i(600, 800), Vector2i(1800, 1250), ""],
	]:
		var vp: SubViewport = _stage(s[8])
		_hero(vp, s[0], s[1], s[2], s[3])
		_light(vp, 1.1, Vector3.ZERO)
		_shoot(vp, Vector3(0, s[7], 0), s[4], s[5], s[6])
		if s[10] != "":
			cell = s[8]
			_label(vp, s[10], Vector2(0, 1150), 44, Color("#d8ccb0"))
		await _keep(vp, sheet, s[9])
	var vp: SubViewport = _stage(Vector2i(2400, 1000))
	_hero(vp, NEW, "idle", 0.1, AXE)
	for c: Array in [["wolf", Vector3(1.5, 0, 0.35), -35.0], ["forest_bandit", Vector3(2.5, 0, -0.7), -12.0], ["forest_goblin", Vector3(-1.35, 0, 0.3), 20.0],
			["forest_skeleton", Vector3(-2.35, 0, -0.6), 14.0], ["bear", Vector3(-0.9, 0, -2.6), 35.0], ["deer", Vector3(1.4, 0, -2.4), -40.0]]:
		var m: Node3D = _model(c[0])
		vp.add_child(m)
		m.position = c[1]
		m.rotation_degrees.y = c[2]
	_light(vp, 2.2, Vector3.ZERO)
	_shoot(vp, Vector3(0.05, 0.95, 0), 0.0, 9.0, 6.0)
	await _keep(vp, sheet, Vector2i(0, 2050))
	sheet.save_png(ProjectSettings.globalize_path("res://docs/hero/hero_sheet.png"))
	print("Sheet: docs/hero/hero_sheet.png")
	quit()


func _stage(size: Vector2i) -> SubViewport:
	var vp: SubViewport = SubViewport.new()
	vp.size = size
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	return vp


func _hero(vp: SubViewport, path: String, animation: String, at: float, held: String) -> void:
	var hero: Node3D = (load(path) as PackedScene).instantiate()
	vp.add_child(hero)
	var player: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(animation)
	player.seek(player.current_animation_length * at, true)
	player.pause()
	if held == "":
		return
	var hand: BoneAttachment3D = BoneAttachment3D.new()
	hand.bone_name = "hand.R"
	(hero.find_child("Skeleton3D", true, false) as Skeleton3D).add_child(hand)
	var tool: Node3D = (load(held) as PackedScene).instantiate()
	tool.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0, 0)), GRIP)
	hand.add_child(tool)


func _shoot(vp: SubViewport, target: Vector3, yaw: float, pitch: float, distance: float) -> void:
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	var dir: Vector3 = Vector3(0, 0, 1).rotated(Vector3.RIGHT, -deg_to_rad(pitch)).rotated(Vector3.UP, deg_to_rad(yaw))
	cam.look_at_from_position(target + dir * distance, target)


func _keep(vp: SubViewport, sheet: Image, place: Vector2i) -> void:
	for f: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	image.convert(Image.FORMAT_RGB8)
	sheet.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), place)
