class_name ForestWorld
extends Node3D
## The 3D forest (the game's main world): a 240 × 240 m piece of forest built
## at start from the Wildwood 3D kit – terrain with a granite plateau and cliff,
## a hill, a pond and a clearing with a campfire, meadows and glades, a goblin
## encampment in the east; stands of trees, undergrowth,
## rocks and deadwood; low sun with soft shadows, fog and ground mist, SSAO,
## glow and a colour grade; wind, fireflies, falling leaves.
##
## Gameplay asks it: height_at(), is_walkable(), spawn_point(). Trunks, rocks
## and stumps get collision on layer 1 (world). Needs the Forward+ renderer.

const TERRAIN_SHADER: Shader = preload("res://assets/shaders/world3d/terrain.gdshader")
const WATER_SHADER: Shader = preload("res://assets/shaders/world3d/water.gdshader")
const POST_SHADER: Shader = preload("res://assets/shaders/world3d/post.gdshader")
## Asset kits the world can be dressed in: [models dir, ground textures dir].
## Same layout and seed for every kit; pick one with `kit` or `-- --kit=<name>`.
const KITS: Dictionary = {
	"wildwood": ["res://assets/source_models/wildwood_3d/", "res://assets/textures/ground/"],
	"brightwood": ["res://assets/source_models/brightwood/", "res://assets/textures/ground_bright/"],
}

@export var seed_value: int = 4242
## "wildwood" (moody, realistic) or "brightwood" (sunny, painterly). Empty = from
## the command line (--kit=...), else wildwood.
@export var kit: String = ""
## Debug: parts not to build ("forest", "env", "fx").
@export var skip: String = ""
## Steepest ground a walker can stand on (0 flat .. 1 vertical).
@export var max_walk_slope: float = 0.45

var terrain: ForestTerrain
var scatter: ForestScatter
var fx: ForestFx
var sun: DirectionalLight3D
var environment: Environment
var instances: int = 0
## Felling and mining (trees and rocks with health, drops).
var harvest: ForestHarvest
## One collision cylinder per scatter.obstacles entry (same order).
var obstacle_shapes: Array[CollisionShape3D] = []
## The terrain's splat maps (ground kinds), also read by the map.
var splat_textures: Array[ImageTexture] = []
var _map_data: ForestMapData
var _time: float = 0.0


func _ready() -> void:
	var t0: int = Time.get_ticks_msec()
	if kit == "":
		kit = kit_from_args()
	terrain = ForestTerrain.new(seed_value)
	scatter = ForestScatter.new(terrain, seed_value, KITS[kit][0])
	scatter.run()
	_add_terrain()
	_add_water()
	var props: Node3D = Node3D.new()
	props.name = "Forest"
	add_child(props)
	if not skip.contains("forest"):
		instances = scatter.build_nodes(props)
	_add_obstacles()
	harvest = ForestHarvest.new()
	harvest.name = "Harvest"
	add_child(harvest)
	harvest.setup(self)
	if not skip.contains("env"):
		_add_light_and_air()
	fx = ForestFx.new()
	var fx_root: Node3D = Node3D.new()
	fx_root.name = "Fx"
	add_child(fx_root)
	if not skip.contains("fx"):
		fx.build(fx_root, terrain, scatter.glow_spots, scatter.fire_spots)
	_add_post()
	print("Forest world (%s): %d instances, %d trees, %d obstacles, built in %d ms" % [
		kit, instances, scatter.trees.size(), scatter.obstacles.size(), Time.get_ticks_msec() - t0])


## --kit=<name> from the command line, if it names a known kit.
static func kit_from_args() -> String:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--kit=") and KITS.has(a.substr(6)):
			return a.substr(6)
	return "wildwood"


func is_bright() -> bool:
	return kit == "brightwood"


## Graphics settings for this world (call once from the scene that shows it).
static func apply_render_settings(viewport: Viewport, high_quality: bool = false) -> void:
	# FXAA + a 2048 shadow atlas: ~30 FPS on an M1. High: MSAA 2x (alpha to coverage) + 4096 atlas.
	viewport.msaa_3d = Viewport.MSAA_2X if high_quality else Viewport.MSAA_DISABLED
	viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if high_quality else Viewport.SCREEN_SPACE_AA_FXAA
	RenderingServer.directional_shadow_atlas_set_size(4096 if high_quality else 2048, true)
	RenderingServer.environment_set_volumetric_fog_volume_size(48, 48)
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_VERY_LOW, true, 0.5, 2, 50.0, 300.0)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)


func _process(delta: float) -> void:
	_time += delta
	if fx:
		fx.process(_time)


# ---------------------------------------------------------------- queries

func height_at(x: float, z: float) -> float:
	return terrain.height(x, z)


## Can a walker stand here? Not on cliffs, in the pond or outside the map.
func is_walkable(x: float, z: float) -> bool:
	if absf(x) > ForestTerrain.HALF - 2.0 or absf(z) > ForestTerrain.HALF - 2.0:
		return false
	if terrain.pond_dist(Vector2(x, z)) < 1.0:
		return false
	return terrain.slope(x, z) <= max_walk_slope


## Where the player starts: by the campfire, facing the clearing.
func spawn_point() -> Vector3:
	var p: Vector2 = ForestTerrain.CLEARING_C + Vector2(-2.5, 4.0)
	return Vector3(p.x, terrain.height(p.x, p.y), p.y)


## Textures the map and minimap draw from (built on first use).
func map_data() -> ForestMapData:
	if _map_data == null:
		_map_data = ForestMapData.new(self)
	return _map_data


## Name of the part of the world at a point, for the minimap's caption.
func place_name(x: float, z: float) -> String:
	var p: Vector2 = Vector2(x, z)
	var sites: Dictionary = scatter.sites
	if p.distance_to(ForestTerrain.ENCAMP_C) < ForestTerrain.ENCAMP_R + 4.0:
		return "Goblin Encampment"
	for key: String in ["homestead", "farm", "ruins", "stone_ring"]:
		if sites.has(key) and p.distance_to(sites[key]) < 14.0:
			return {"homestead": "Old Homestead", "farm": "Hollow Farm", "ruins": "Plateau Ruins",
				"stone_ring": "Ring of Stones"}[key]
	if terrain.pond_dist(p) < 1.8:
		return "Still Pond"
	if p.distance_to(ForestTerrain.CLEARING_C) < ForestTerrain.CLEARING_R + 3.0:
		return "The Clearing"
	if terrain.opening_mask(p) > 0.5:
		for o: Vector3 in ForestTerrain.MEADOWS:
			if p.distance_to(Vector2(o.x, o.y)) < o.z * 1.3:
				return "Meadow"
		return "Glade"
	match scatter.region(x, z):
		"plateau":
			return "Granite Plateau"
		"hill":
			return "Heath Hill"
		"autumn":
			return "Amber Wood"
	return "Wildwood" if not is_bright() else "Brightwood"


# ---------------------------------------------------------------- building

func _add_terrain() -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "Terrain"
	mi.mesh = terrain.build_mesh()
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = TERRAIN_SHADER
	for t: String in ["grass", "grass_dry", "floor", "moss", "dirt", "mud", "gravel"]:
		mat.set_shader_parameter("tex_" + t, load(KITS[kit][1] + ("forest_floor" if t == "floor" else t) + ".png"))
	mat.set_shader_parameter("tex_rock", load(KITS[kit][0] + "textures/granite.png"))
	var splats: Array[ImageTexture] = terrain.splat_textures()
	splat_textures = splats
	mat.set_shader_parameter("splat_a", splats[0])
	mat.set_shader_parameter("splat_b", splats[1])
	mat.set_shader_parameter("world_half", ForestTerrain.HALF)
	mi.material_override = mat
	add_child(mi)


func _add_water() -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "Pond"
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = ForestTerrain.POND_R * 3.2
	plane.subdivide_width = 8
	plane.subdivide_depth = 8
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = WATER_SHADER
	if is_bright():  # clear blue-teal water with a bright sky in it
		mat.set_shader_parameter("shallow", Color(0.2, 0.42, 0.38))
		mat.set_shader_parameter("deep", Color(0.02, 0.12, 0.16))
		mat.set_shader_parameter("sky", Color(0.55, 0.74, 0.88))
		mat.set_shader_parameter("murk", 1.1)
	plane.material = mat
	mi.mesh = plane
	mi.position = Vector3(ForestTerrain.POND_C.x, terrain.water_y, ForestTerrain.POND_C.y)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## One static body with a vertical cylinder per trunk, rock and stump.
func _add_obstacles() -> void:
	var body: StaticBody3D = StaticBody3D.new()
	body.name = "Obstacles"
	body.collision_layer = 1
	body.collision_mask = 0
	add_child(body)
	for o: Vector3 in scatter.obstacles:
		var shape: CylinderShape3D = CylinderShape3D.new()
		shape.radius = o.z
		shape.height = 8.0
		var cs: CollisionShape3D = CollisionShape3D.new()
		cs.shape = shape
		cs.position = Vector3(o.x, terrain.height(o.x, o.y) + 2.0, o.y)
		body.add_child(cs)
		obstacle_shapes.append(cs)


func _add_light_and_air() -> void:
	if is_bright():
		_add_bright_light_and_air()
		return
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
	environment = env
	var we: WorldEnvironment = WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	add_child(we)


func _add_post() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	layer.name = "Grade"
	layer.layer = -1  # under the HUD
	var rect: ColorRect = ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = POST_SHADER
	if is_bright():  # cool blue shadows, warm sunlit tops, light vignette, no grain
		mat.set_shader_parameter("shadow_tint", Color(0.9, 0.97, 1.08))
		mat.set_shader_parameter("high_tint", Color(1.05, 1.02, 0.94))
		mat.set_shader_parameter("vignette", 0.25)
		mat.set_shader_parameter("grain", 0.0)
	rect.material = mat
	layer.add_child(rect)
	add_child(layer)


## Brightwood: high midday sun, saturated blue sky, light blue-teal shadows,
## soft bloom and warm aerial haze in the distance; no gloomy volumetric fog.
func _add_bright_light_and_air() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-48.0, -130.0, 0.0)
	sun.light_color = Color("#fff1d6")
	sun.light_energy = 2.6
	sun.light_angular_distance = 0.0
	sun.shadow_enabled = true
	sun.shadow_blur = 1.5
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.shadow_opacity = 0.85
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_split_1 = 0.35
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)

	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("#2f7fd0")
	sky_mat.sky_horizon_color = Color("#bfe0f0")
	sky_mat.sky_curve = 0.12
	sky_mat.ground_horizon_color = Color("#b8d0c0")
	sky_mat.ground_bottom_color = Color("#4a6a40")
	sky_mat.sun_angle_max = 25.0
	sky_mat.sky_cover = _cloud_texture()
	sky_mat.sky_cover_modulate = Color(1, 1, 1, 0.9)
	var sky: Sky = Sky.new()
	sky.sky_material = sky_mat

	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.95
	env.ambient_light_sky_contribution = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.15
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.6
	env.ssao_power = 1.3
	env.ssao_detail = 0.5
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 1.0
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color("#b4d2e6")
	env.fog_density = 0.0028
	env.fog_aerial_perspective = 0.4
	env.fog_sky_affect = 0.3
	env.fog_sun_scatter = 0.25
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.18
	env.adjustment_contrast = 1.04
	environment = env
	var we: WorldEnvironment = WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	add_child(we)


## Soft white cumulus for the sky cover (panorama, equirectangular).
static func _cloud_texture() -> Texture2D:
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = 7
	noise.frequency = 0.012
	noise.fractal_octaves = 5
	var w: int = 512
	var h: int = 256
	var img: Image = Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y: int in h:
		var lat: float = 1.0 - float(y) / (h * 0.5)  # 1 zenith .. 0 horizon .. -1 nadir
		var band: float = smoothstep(0.02, 0.12, lat) * (1.0 - smoothstep(0.55, 0.9, lat))
		for x: int in w:
			var n: float = noise.get_noise_3d(cos(TAU * x / w) * 80.0, y * 1.6, sin(TAU * x / w) * 80.0)
			var c: float = smoothstep(0.08, 0.38, n) * band
			var shade: float = 0.82 + 0.18 * smoothstep(0.1, 0.5, n)
			img.set_pixel(x, y, Color(shade, shade, shade * 1.02, c))
	return ImageTexture.create_from_image(img)
