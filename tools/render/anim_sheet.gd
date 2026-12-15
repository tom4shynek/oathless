extends SceneTree
## Frames of every clip of the creatures, one sheet per creature. Needs a window:
##   Godot --path . --always-on-top --script res://tools/render/anim_sheet.gd -- [--only=wolf,bear] [--yaw=60] [--out=res://docs/creatures/anim]

const DIR: String = "res://assets/source_models/creatures/"
const PHASES: int = 7
const CELL: Vector2i = Vector2i(300, 260)

var only: PackedStringArray = []
var yaw: float = 62.0
var out: String = "res://docs/creatures/anim"


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.substr(7).split(",")
		if a.begins_with("--yaw="):
			yaw = a.substr(6).to_float()
		if a.begins_with("--out="):
			out = a.substr(6)
	_run.call_deferred()


func _run() -> void:
	var folder: String = ProjectSettings.globalize_path(out)
	DirAccess.make_dir_recursive_absolute(folder)
	for file: String in DirAccess.get_files_at(DIR):
		if file.ends_with(".gltf") and (only.is_empty() or file.get_basename() in only):
			await _sheet(file.get_basename(), folder)
	quit()


func _sheet(id: String, folder: String) -> void:
	var scene: PackedScene = load(DIR + id + ".gltf")
	var probe: Node3D = scene.instantiate()
	var clips: PackedStringArray = (probe.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer).get_animation_list()
	var box: AABB = (probe.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.get_aabb()
	probe.free()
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
	env.environment.ambient_light_energy = 0.8
	vp.add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	vp.add_child(sun)
	var floor_mesh: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(30, 30)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = Color("#56604f")
	plane.material = mat
	floor_mesh.mesh = plane
	vp.add_child(floor_mesh)
	var model: Node3D = scene.instantiate()
	vp.add_child(model)
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var size: float = maxf(box.size.y, maxf(box.size.z, box.size.x) * 0.9)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 28.0
	vp.add_child(cam)
	cam.make_current()
	var aim: Vector3 = Vector3(0, box.size.y * 0.5, 0)
	cam.look_at_from_position(aim + Vector3(0, 0.22, 1).rotated(Vector3.UP, deg_to_rad(yaw)) * size * 3.0, aim)
	var sheet: Image = Image.create(CELL.x * PHASES, CELL.y * clips.size(), false, Image.FORMAT_RGB8)
	for c: int in clips.size():
		player.play(clips[c])
		player.pause()
		var length: float = player.get_animation(clips[c]).length
		for f: int in PHASES:
			player.seek(length * f / (PHASES - 1.0), true)
			await process_frame
			await process_frame
			await RenderingServer.frame_post_draw
			var image: Image = vp.get_texture().get_image()
			image.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(image, Rect2i(Vector2i.ZERO, CELL - Vector2i(2, 2)), Vector2i(f * CELL.x, c * CELL.y))
	sheet.save_png(folder.path_join(id + ".png"))
	print("ANIM ", id, " ", clips)
	vp.queue_free()
