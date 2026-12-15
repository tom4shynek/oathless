extends Node3D
## Look-around view of the 3D forest world (no player): a free camera, plus
## screenshots and performance probes for tuning the look.
##
##   Godot --path . res://scenes/world3d/forest_viewer.tscn
## User args after `--`: `--shots=/abs/dir` (screenshots from preset spots + FPS, then quit),
## `--fps` (first spot only), `--hq`, `--scale=0.8` (FSR render scale), `--grass-wind`,
## `--off=vfog,ssao,shadows,glow,msaa,small,trees,fx,post,terrain,water,sky`, `--skip=forest,env,fx`.

const ViewerCamera = preload("res://scripts/world3d/viewer_camera.gd")

## Screenshot spots: [ground x, ground z, yaw, pitch, distance, file name].
const SHOTS: Array = [
	[4.0, 12.0, 0.0, 55.0, 38.0, "01_clearing"],
	[14.0, -8.0, 20.0, 50.0, 40.0, "02_cliffs"],
	[-20.0, 16.0, -30.0, 55.0, 36.0, "03_pond"],
	[-20.0, -30.0, 160.0, 55.0, 36.0, "04_deep_forest"],
	[-46.0, 40.0, 40.0, 52.0, 42.0, "05_hill"],
	[34.0, -40.0, 0.0, 58.0, 42.0, "06_plateau"],
	[0.0, 0.0, 0.0, 65.0, 120.0, "07_overview"],
]

var world: ForestWorld
var cam: Node3D


func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	ForestWorld.apply_render_settings(get_viewport(), args.has("--hq"))
	for arg: String in args:
		if arg.begins_with("--scale="):
			get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
			get_viewport().scaling_3d_scale = float(arg.substr(8))
	if args.has("--grass-wind"):
		ForestScatter.static_small_plants = false
	world = ForestWorld.new()
	world.name = "World"
	for a: String in args:
		if a.begins_with("--skip="):
			world.skip = a.substr(7)
	add_child(world)
	cam = ViewerCamera.new()
	cam.name = "ViewerCamera"
	add_child(cam)
	cam.setup(world.terrain)
	cam.look_at_spot(Vector3(4, 0, 12), 0.0, 55.0, 38.0)
	for a: String in args:
		if a.begins_with("--shots="):
			_take_shots.call_deferred(a.substr(8))
		elif a.begins_with("--off="):
			_switch_off(a.substr(6).split(","))


func _switch_off(what: PackedStringArray) -> void:
	var env: Environment = world.environment if world.environment else Environment.new()
	for w: String in what:
		match w:
			"vfog":
				env.volumetric_fog_enabled = false
			"ssao":
				env.ssao_enabled = false
			"glow":
				env.glow_enabled = false
			"shadows":
				if world.sun:
					world.sun.shadow_enabled = false
			"msaa":
				get_viewport().msaa_3d = Viewport.MSAA_DISABLED
			"small":
				for n: Node in world.get_node("Forest").get_children():
					if (n as GeometryInstance3D).visibility_range_end > 0.0:
						n.visible = false
			"trees":
				for n: Node in world.get_node("Forest").get_children():
					if (n as GeometryInstance3D).visibility_range_end == 0.0:
						n.visible = false
			"fx":
				world.get_node("Fx").visible = false
			"post":
				world.get_node("Grade").visible = false
			"terrain":
				world.get_node("Terrain").visible = false
			"water":
				world.get_node("Pond").visible = false
			"sky":
				env.background_mode = Environment.BG_COLOR
				env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	print("  switched off: ", what)


func _take_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var only_first: bool = OS.get_cmdline_user_args().has("--fps")
	var shots: Array = SHOTS.duplicate()
	var k: int = 8
	for site: String in world.scatter.sites:  # close-ups of the built places
		var q: Vector2 = world.scatter.sites[site]
		shots.append([q.x, q.y, 25.0, 48.0, 22.0, "%02d_%s" % [k, site]])
		k += 1
	for s: Array in (shots.slice(0, 1) if only_first else shots):
		cam.look_at_spot(Vector3(s[0], 0.0, s[1]), s[2], s[3], s[4])
		for i: int in 45:
			await get_tree().process_frame
		var img: Image = get_viewport().get_texture().get_image()
		img.save_png(dir.path_join(String(s[5]) + ".png"))
	# Frame time at the first spot.
	cam.look_at_spot(Vector3(SHOTS[0][0], 0.0, SHOTS[0][1]), SHOTS[0][2], SHOTS[0][3], SHOTS[0][4])
	for i: int in 30:
		await get_tree().process_frame
	var vp: RID = get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	var t0: int = Time.get_ticks_usec()
	var gpu: float = 0.0
	var cpu: float = 0.0
	for i: int in 120:
		await get_tree().process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu()
	print("  render ms per frame: gpu %.1f, cpu %.1f; process fps %.1f" % [gpu / 120.0, cpu / 120.0, Engine.get_frames_per_second()])
	print("Forest 3D shots saved to %s; %.1f FPS at the clearing" % [dir, 120.0 / ((Time.get_ticks_usec() - t0) / 1e6)])
	get_tree().quit()
