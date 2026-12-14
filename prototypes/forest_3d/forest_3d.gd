extends Node3D
## 3D forest prototype (look only, no game mechanics): a 160 × 160 m piece of
## forest built at start from the Wildwood 3D kit – terrain with a granite
## plateau, cliffs, a hill and a pond; stands of trees, undergrowth, rocks and
## deadwood; low sun with soft shadows, volumetric fog and ground mist, SSAO,
## glow, a teal/warm grade; wind, fireflies, falling leaves and a campfire.
##
## Needs the Forward+ renderer (volumetric fog, SSAO):
##   Godot --path . --rendering-method forward_plus res://prototypes/forest_3d/forest_3d.tscn
## Add `-- --shots=/abs/dir` to save screenshots from a few spots and quit.

const Terrain = preload("res://prototypes/forest_3d/terrain.gd")
const Scatter = preload("res://prototypes/forest_3d/scatter.gd")
const Fx = preload("res://prototypes/forest_3d/fx.gd")
const ViewerCamera = preload("res://prototypes/forest_3d/viewer_camera.gd")
const TERRAIN_SHADER: Shader = preload("res://prototypes/forest_3d/shaders/terrain.gdshader")
const WATER_SHADER: Shader = preload("res://prototypes/forest_3d/shaders/water.gdshader")
const POST_SHADER: Shader = preload("res://prototypes/forest_3d/shaders/post.gdshader")
const GROUND_DIR: String = "res://assets/textures/ground/"
const SEED: int = 4242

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

var terrain: Terrain
var fx: Fx
var cam: Node3D
var sun: DirectionalLight3D
var _time: float = 0.0


func _ready() -> void:
	var t0: int = Time.get_ticks_msec()
	# FXAA + a 2048 shadow atlas: ~30 FPS on an M1. --hq: MSAA 2x (alpha to coverage) + 4096 atlas.
	var hq: bool = OS.get_cmdline_user_args().has("--hq")
	get_viewport().msaa_3d = Viewport.MSAA_2X if hq else Viewport.MSAA_DISABLED
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if hq else Viewport.SCREEN_SPACE_AA_FXAA
	RenderingServer.directional_shadow_atlas_set_size(4096 if hq else 2048, true)
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--scale="):  # 3D render scale with FSR upscaling, e.g. --scale=0.77
			get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
			get_viewport().scaling_3d_scale = float(arg.substr(8))
	# Cheaper fog volume and AO (Apple M1-class GPUs).
	RenderingServer.environment_set_volumetric_fog_volume_size(48, 48)
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_VERY_LOW, true, 0.5, 2, 50.0, 300.0)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	terrain = Terrain.new(SEED)
	var scatter: Scatter = Scatter.new(terrain, SEED)
	scatter.run()
	_add_terrain()
	_add_water()
	var props: Node3D = Node3D.new()
	props.name = "Forest"
	add_child(props)
	var skip: String = ""
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--skip="):
			skip = a.substr(7)
	var instances: int = 0 if skip.contains("forest") else scatter.build_nodes(props)
	if not skip.contains("env"):
		_add_light_and_air()
	fx = Fx.new()
	var fx_root: Node3D = Node3D.new()
	fx_root.name = "Fx"
	add_child(fx_root)
	if not skip.contains("fx"):
		fx.build(fx_root, terrain, scatter.glow_spots)
	_add_post()
	cam = ViewerCamera.new()
	cam.name = "ViewerCamera"
	add_child(cam)
	cam.setup(terrain)
	cam.look_at_spot(Vector3(4, 0, 12), 0.0, 55.0, 38.0)
	print("Forest 3D: %d instances, %d trees, built in %d ms" % [instances, scatter.trees.size(), Time.get_ticks_msec() - t0])
	print("  ", scatter.counts)
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			_take_shots.call_deferred(a.substr(8))
		elif a.begins_with("--off="):  # performance probe: --off=vfog,ssao,shadows,msaa,small,fx
			_switch_off(a.substr(6).split(","))


func _switch_off(what: PackedStringArray) -> void:
	var envs: Array[Node] = find_children("*", "WorldEnvironment", false, false)
	var env: Environment = (envs[0] as WorldEnvironment).environment if not envs.is_empty() else Environment.new()
	for w: String in what:
		match w:
			"vfog":
				env.volumetric_fog_enabled = false
			"ssao":
				env.ssao_enabled = false
			"glow":
				env.glow_enabled = false
			"shadows":
				if sun:
					sun.shadow_enabled = false
			"msaa":
				get_viewport().msaa_3d = Viewport.MSAA_DISABLED
			"small":
				for n: Node in get_node("Forest").get_children():
					if (n as GeometryInstance3D).visibility_range_end > 0.0:
						n.visible = false
			"trees":
				for n: Node in get_node("Forest").get_children():
					if (n as GeometryInstance3D).visibility_range_end == 0.0:
						n.visible = false
			"fx":
				get_node("Fx").visible = false
			"post":
				get_node("Grade").visible = false
			"terrain":
				get_node("Terrain").visible = false
			"water":
				get_node("Pond").visible = false
			"sky":
				env.background_mode = Environment.BG_COLOR
				env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	print("  switched off: ", what)


func _process(delta: float) -> void:
	_time += delta
	if fx:
		fx.process(_time)


func _add_terrain() -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "Terrain"
	mi.mesh = terrain.build_mesh()
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = TERRAIN_SHADER
	for t: String in ["grass", "grass_dry", "floor", "moss", "dirt", "mud", "gravel"]:
		mat.set_shader_parameter("tex_" + t, load(GROUND_DIR + ("forest_floor" if t == "floor" else t) + ".png"))
	mat.set_shader_parameter("tex_rock", load("res://assets/source_models/wildwood_3d/textures/granite.png"))
	var splats: Array[ImageTexture] = terrain.splat_textures()
	mat.set_shader_parameter("splat_a", splats[0])
	mat.set_shader_parameter("splat_b", splats[1])
	mat.set_shader_parameter("world_half", Terrain.HALF)
	mi.material_override = mat
	add_child(mi)


func _add_water() -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "Pond"
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Terrain.POND_R * 3.2
	plane.subdivide_width = 8
	plane.subdivide_depth = 8
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = WATER_SHADER
	plane.material = mat
	mi.mesh = plane
	mi.position = Vector3(Terrain.POND_C.x, terrain.water_y, Terrain.POND_C.y)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _add_light_and_air() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "Sun"
	# Low afternoon sun from behind-left: long shadows across the view.
	sun.rotation_degrees = Vector3(-34.0, -140.0, 0.0)
	sun.light_color = Color("#ffe2bd")
	sun.light_energy = 2.1
	sun.light_angular_distance = 0.0  # PCSS soft shadows cost ~5 ms on M1; blur instead
	sun.shadow_enabled = true
	sun.shadow_blur = 2.0
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_split_1 = 0.35
	sun.directional_shadow_max_distance = 60.0
	sun.light_volumetric_fog_energy = 1.6
	add_child(sun)

	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("#4f6f80")
	sky_mat.sky_horizon_color = Color("#a7b7b2")
	sky_mat.ground_horizon_color = Color("#6d7a70")
	sky_mat.ground_bottom_color = Color("#2a3229")
	sky_mat.sun_angle_max = 20.0
	var sky: Sky = Sky.new()
	sky.sky_material = sky_mat

	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.65
	env.ambient_light_sky_contribution = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.05
	env.ssao_enabled = true
	env.ssao_radius = 1.4
	env.ssao_intensity = 2.6
	env.ssao_power = 1.6
	env.ssao_detail = 0.6
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.1
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color("#7f9690")
	env.fog_density = 0.0022
	env.fog_aerial_perspective = 0.25
	env.fog_sky_affect = 0.6
	env.fog_height = 0.0
	env.fog_height_density = 0.03
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0035
	env.volumetric_fog_albedo = Color("#c4d2cc")
	env.volumetric_fog_emission = Color("#0c1513")
	env.volumetric_fog_emission_energy = 1.0
	env.volumetric_fog_anisotropy = 0.55
	env.volumetric_fog_length = 64.0
	env.volumetric_fog_detail_spread = 2.0
	env.volumetric_fog_ambient_inject = 0.35
	env.volumetric_fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.97
	env.adjustment_contrast = 1.08
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)


func _add_post() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	layer.name = "Grade"
	var rect: ColorRect = ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = POST_SHADER
	rect.material = mat
	layer.add_child(rect)
	add_child(layer)


func _take_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var only_first: bool = OS.get_cmdline_user_args().has("--fps")
	for s: Array in (SHOTS.slice(0, 1) if only_first else SHOTS):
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
