class_name ForestWorld
extends Node3D
## The 3D forest (the game's main world): a 1056 × 1152 m piece of forest built
## at start from the Wildwood 3D kit – terrain with a granite plateau and cliff,
## hills, ponds, a clearing with a campfire, meadows and glades, the goblin
## encampment and the places of WorldPlaces (wolves, ruins, cave, shrine …);
## stands of trees, undergrowth, rocks and deadwood, ores and herbs to gather; low sun with soft shadows, fog and ground mist, SSAO,
## glow and a colour grade; wind, fireflies, falling leaves.
##
## Gameplay asks it: height_at(), is_walkable(), spawn_point(). Trunks, rocks
## and stumps get collision on layer 1 (world). Needs the Forward+ renderer.

const TERRAIN_SHADER: Shader = preload("res://assets/shaders/world/terrain.gdshader")
const GLOAM_SHADER: Shader = preload("res://assets/shaders/world/gloam_terrain.gdshader")
## Its soils, in the order the shader knows them.
const GLOAM_SOILS: Array[String] = ["fog_grass", "dark_grass", "pasture", "hedge_litter", "cart_track", "moss", "farmyard", "ploughed_weeds", "farm_mud", "grave_earth", "bog"]
const GLOAM_GROUND_DIR: String = "res://assets/textures/ground_gloam/"
const WATER_SHADER: Shader = preload("res://assets/shaders/world/water.gdshader")
const STREAM_SHADER: Shader = preload("res://assets/shaders/world/stream.gdshader")
const POST_SHADER: Shader = preload("res://assets/shaders/world/post.gdshader")
## The Wildwood kit: its models (glTF + catalog.json) and ground textures.
const MODELS_DIR: String = "res://assets/source_models/wildwood/"
const GROUND_DIR: String = "res://assets/textures/ground/"

const SITE_NAMES: Dictionary = {"homestead": "Old Homestead", "farm": "Hollow Farm", "lake_cabin": "Lake Cabin",
	"trapper_cabin": "Trapper's Cabin", "south_farm": "Southern Farm", "ruins": "Plateau Ruins", "stone_ring": "Ring of Stones"}

const SEED: int = 4242
@export var seed_value: int = SEED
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
## How strong what lives where is (enemies' levels).
var levels: WorldLevels
## What the player has built (set by BaseBuilder.setup; null = nothing can be built).
var base: BaseBuilder
## Set before adding to the tree: a world kept from before is read instead of made (ForestCache), one just made is kept.
var kept: bool = false
## Set before adding to the tree: only the forest the camera can see and what follow()'s target can bump into is there.
var streamed: bool = false
## The forest's nodes, and what one bumps into.
var chunks: ForestChunks
var colliders: ForestColliders
## The terrain's splat maps (ground kinds), also read by the map.
var splat_textures: Array[ImageTexture] = []
var _map_data: ForestMapData
## Set before adding to the tree to build in steps: `await progress.call(part 0 .. 1, words)` comes between
## them (LoadingScreen.step). Not set = built in one go, ready as soon as it is in the tree.
var progress: Callable
var is_built: bool = false
## The air over it all (the blight's fog, a storm's dark); null without an environment (tests).
var air: BlightAir
var _time: float = 0.0

signal built


func _ready() -> void:
	var t0: int = Time.get_ticks_msec()
	var times: PackedStringArray = []
	var lap: Callable = func(label: String) -> void:
		times.append("%s %d" % [label, Time.get_ticks_msec() - t0])
	await _tell(0.0, "Shaping the hills")
	var cache: ForestCache = ForestCache.take(seed_value) if kept else null
	var splats: Array[Image] = []
	if cache != null:
		lap.call("read")
		terrain = ForestTerrain.new(seed_value, true)
		cache.fill_terrain(terrain)
		scatter = ForestScatter.new(terrain, seed_value, MODELS_DIR)
		cache.fill_scatter(scatter)
		splats = cache.splats()
		cache = null
		lap.call("filled")
	else:
		terrain = ForestTerrain.new(seed_value)
		lap.call("heights")
		scatter = ForestScatter.new(terrain, seed_value, MODELS_DIR)
		if progress.is_valid():
			scatter.progress = func(part: float, words: String) -> void: await _tell(0.1 + part * 0.75, words)
		await scatter.run()
		lap.call("scatter")
		scatter.pack()
		for name: String in scatter.plants:  # every model now, none on the way
			var fam: String = name.substr(0, name.rfind("_"))
			if scatter.is_gloam(name) and streamed:
				continue  # GloamLoader brings them
			scatter._mesh(name, scatter.is_small(fam), fam in ForestScatter.STILL)
		splats = terrain.splat_images()
		if kept:
			_fresh = ForestCache.of(terrain, scatter, splats)
			_keeping = WorkerThreadPool.add_task(_fresh.write.bind(ForestCache.path_for(seed_value)), false, "Keeping the world")
		lap.call("packed")
	await _tell(0.85, "Laying the ground")
	_add_terrain(splats)
	lap.call("ground")
	await _tell(0.91, "Planting the trees")
	_add_water()
	chunks = ForestChunks.new()
	chunks.name = "Forest"
	add_child(chunks)
	if not skip.contains("forest"):
		instances = scatter.stock.size() / 12
		chunks.setup(scatter, streamed)
	lap.call("models")
	if streamed and terrain.east != null:
		var loader: GloamLoader = GloamLoader.new()
		loader.name = "GloamLoader"
		add_child(loader)
		loader.setup(scatter)
	await _tell(0.97)
	colliders = ForestColliders.new()
	colliders.name = "Obstacles"
	add_child(colliders)
	colliders.setup(scatter, terrain, streamed)
	lap.call("collision")
	harvest = ForestHarvest.new()
	harvest.name = "Harvest"
	add_child(harvest)
	harvest.setup(self)
	lap.call("harvest")
	if not skip.contains("env"):
		_add_light_and_air()
	fx = ForestFx.new()
	var fx_root: Node3D = Node3D.new()
	fx_root.name = "Fx"
	add_child(fx_root)
	if not skip.contains("fx"):
		fx.build(fx_root, terrain, scatter.glow_spots, scatter.fire_spots, scatter.lamps, scatter.small_fires)
	if environment != null:
		air = BlightAir.new()
		air.name = "BlightAir"
		add_child(air)
		air.setup(self)
	_add_post()
	if OS.get_cmdline_user_args().has("--timings"):
		print("World, ms since start: ", ", ".join(times))
	print("Forest world: %d instances, %d trees, %d obstacles, built in %d ms" % [
		instances, scatter.trees.size(), scatter.obstacles.size(), Time.get_ticks_msec() - t0])
	levels = WorldLevels.new(self)
	is_built = true
	built.emit()


## Writing the world just made, on another thread.
var _keeping: int = -1
var _fresh: ForestCache  # held here while it is written


func _exit_tree() -> void:
	if _keeping >= 0:
		WorkerThreadPool.wait_for_task_completion(_keeping)
		_keeping = -1


## What is there of a `streamed` world goes with him.
func follow(target: Node3D) -> void:
	colliders.follow(target)


func _tell(part: float, words: String = "") -> void:
	if progress.is_valid():
		await progress.call(part, words)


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
	if _keeping >= 0 and WorkerThreadPool.is_task_completed(_keeping):
		WorkerThreadPool.wait_for_task_completion(_keeping)
		_keeping = -1
		_fresh = null
	if fx:
		var camera: Camera3D = get_viewport().get_camera_3d()
		fx.process(_time, camera.global_position if camera != null else Vector3.INF)


# ---------------------------------------------------------------- queries

func height_at(x: float, z: float) -> float:
	return terrain.height(x, z)


## Where the player stands: the ground, or a floor he built over it.
func stand_height(x: float, z: float) -> float:
	var h: float = terrain.height(x, z)
	return h if base == null else maxf(h, base.floor_at(x, z))


## Can a walker stand here? Not on cliffs, in a pond or outside the map.
func is_walkable(x: float, z: float) -> bool:
	if x < 2.0 - ForestTerrain.WIDE or x > ForestTerrain.EAST - 2.0 or z > ForestTerrain.BOTTOM - 2.0 or z < 2.0 - ForestTerrain.TOP:
		return false
	if terrain.pond_dist(Vector2(x, z)) < 1.0:
		return false
	return terrain.slope(x, z) <= max_walk_slope


## Does a fire burn within `reach` metres?
func is_by_fire(at: Vector3, reach: float) -> bool:
	if fx == null:
		return false
	for f: Vector2 in fx.fires:
		if f.distance_squared_to(Vector2(at.x, at.z)) < reach * reach:
			return true
	return false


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
	var place: String = WorldPlaces.at(p, 4.0, true)
	if place != "":
		return WorldPlaces.PLACES[place]["name"]
	for key: String in SITE_NAMES:
		if sites.has(key) and p.distance_to(sites[key]) < 14.0:
			return SITE_NAMES[key]
	for site: Dictionary in scatter.wild_sites:
		if site["name"] != "" and p.distance_to(site["at"]) < float(site["radius"]) + 4.0:
			return site["name"]
	for pond: Dictionary in GloamPlaces.all_ponds():
		if ((p - pond["at"]) / pond["size"]).length() < 1.8:
			return pond["name"]
	if x > ForestTerrain.WIDE:
		if terrain.east.ridge(p) > 0.3:
			return "The Boundary Rocks"
		for wood: Dictionary in GloamPlaces.WOODS:
			if p.distance_to(wood["at"]) < float(wood["radius"]):
				return wood["name"]
		return "Gloamfields" if terrain.east.mist(p) > 0.5 else "The Misty Edge"
	if p.distance_to(ForestTerrain.CLEARING_C) < ForestTerrain.CLEARING_R + 3.0:
		return "The Clearing"
	if terrain.opening_mask(p) > 0.5:
		for o: Vector3 in ForestTerrain.MEADOWS:
			if p.distance_to(Vector2(o.x, o.y)) < o.z * 1.3:
				return "Meadow"
		return "Glade"
	match scatter.region(x, z):
		"plateau":
			return "Granite Plateau" if p.distance_to(ForestTerrain.PLATEAU_C) < 60.0 else "Cave Crag"
		"hill":
			return "Heath Hill"
		"blightwood":
			return "Corrupted Forest"
	for wood: Dictionary in WorldPlaces.WOODS:
		if p.distance_to(wood["at"]) < float(wood["radius"]):
			return wood["name"]
	return "Wildwood"


# ---------------------------------------------------------------- building

func _add_terrain(images: Array[Image]) -> void:
	var ground: Node3D = Node3D.new()
	ground.name = "Terrain"
	add_child(ground)
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = TERRAIN_SHADER
	for t: String in ["grass", "grass_dry", "floor", "moss", "dirt", "mud", "gravel"]:
		mat.set_shader_parameter("tex_" + t, load(GROUND_DIR + ("forest_floor" if t == "floor" else t) + ".png"))
	mat.set_shader_parameter("tex_rock", load(MODELS_DIR + "textures/granite.png"))
	var splats: Array[ImageTexture] = []
	for img: Image in images.slice(0, 2):
		splats.append(ImageTexture.create_from_image(img))
	splat_textures = splats
	mat.set_shader_parameter("splat_a", splats[0])
	mat.set_shader_parameter("splat_b", splats[1])
	mat.set_shader_parameter("world_from", Vector2(-ForestTerrain.WIDE, -ForestTerrain.TOP))
	mat.set_shader_parameter("world_span", Vector2(ForestTerrain.SIZE, ForestTerrain.DEEP))
	mat.set_shader_parameter("blight_tex", terrain.taint_texture())
	for mesh: ArrayMesh in terrain.build_meshes():
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = mat
		ground.add_child(mi)
	if terrain.east != null:
		_add_gloam_ground(ground, images)


## The Gloamfields' ground: their own soils, and at the border the forest's.
func _add_gloam_ground(ground: Node3D, images: Array[Image]) -> void:
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = GLOAM_SHADER
	for t: String in ["grass", "floor"]:
		mat.set_shader_parameter("tex_" + t, load(GROUND_DIR + ("forest_floor" if t == "floor" else t) + ".png"))
	mat.set_shader_parameter("tex_rock", load(MODELS_DIR + "textures/granite.png"))
	var layers: Array[Image] = []
	for t: String in GLOAM_SOILS:
		var img: Image = (load(GLOAM_GROUND_DIR + t + ".png") as Texture2D).get_image()
		if img.is_compressed():
			img.decompress()
		img.convert(Image.FORMAT_RGB8)
		img.generate_mipmaps()
		layers.append(img)
	var soils: Texture2DArray = Texture2DArray.new()
	soils.create_from_images(layers)
	mat.set_shader_parameter("soils", soils)
	for img: Image in images.slice(2):
		splat_textures.append(ImageTexture.create_from_image(img))
	mat.set_shader_parameter("splat_a", splat_textures[2])
	mat.set_shader_parameter("splat_b", splat_textures[3])
	mat.set_shader_parameter("world_from", Vector2(ForestTerrain.WIDE, -ForestTerrain.TOP))
	mat.set_shader_parameter("world_span", Vector2(ForestTerrain.SIZE, ForestTerrain.DEEP))
	mat.set_shader_parameter("mist_tex", terrain.east.mist_texture())
	for mesh: ArrayMesh in terrain.east.build_meshes():
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = mat
		ground.add_child(mi)


func _add_water() -> void:
	var water: Node3D = Node3D.new()
	water.name = "Ponds"
	add_child(water)
	var ponds: Array[Dictionary] = GloamPlaces.all_ponds() if terrain.east != null else WorldPlaces.PONDS
	var pond_levels: PackedFloat32Array = terrain.all_pond_levels()
	for i: int in ponds.size():
		var pond: Dictionary = ponds[i]
		var mi: MeshInstance3D = MeshInstance3D.new()
		var plane: PlaneMesh = PlaneMesh.new()
		plane.size = (pond["size"] as Vector2) * 3.2
		plane.subdivide_width = 8
		plane.subdivide_depth = 8
		var mat: ShaderMaterial = ShaderMaterial.new()
		mat.shader = WATER_SHADER
		plane.material = mat
		mi.mesh = plane
		mi.position = Vector3(pond["at"].x, pond_levels[i], pond["at"].y)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		water.add_child(mi)
	var stream_mat: ShaderMaterial = ShaderMaterial.new()
	stream_mat.shader = STREAM_SHADER
	for i: int in terrain.streams.size():
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.name = "Brook%d" % i
		mi.mesh = _stream_mesh(terrain.streams[i], terrain.stream_levels[i], stream_mat)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		water.add_child(mi)
	if terrain.east == null:
		return
	for i: int in terrain.east.streams.size():
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.name = "GloamBrook%d" % i
		mi.mesh = _stream_mesh(terrain.east.streams[i], terrain.east.stream_levels[i], stream_mat)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		water.add_child(mi)


## A strip along the bed at its water level, UV.x across (0 .. 1), UV.y metres downstream.
func _stream_mesh(bed: PackedVector2Array, levels: PackedFloat32Array, mat: Material) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var along: float = 0.0
	for i: int in bed.size():
		var a: Vector2 = bed[maxi(i - 1, 0)]
		var b: Vector2 = bed[mini(i + 1, bed.size() - 1)]
		var side: Vector2 = (b - a).normalized().orthogonal()
		if i > 0:
			along += bed[i].distance_to(bed[i - 1])
		var w: float = ForestStreams.HALF_WIDTH * (1.0 + 0.25 * sin(along * 0.21)) * lerpf(0.7, 1.15, float(i) / bed.size())
		for k: int in 2:
			var p: Vector2 = bed[i] + side * w * (1.0 if k == 0 else -1.0)
			st.set_uv(Vector2(float(k), along))
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(p.x, levels[i], p.y))
	for i: int in bed.size() - 1:
		var o: int = i * 2
		st.add_index(o)
		st.add_index(o + 2)
		st.add_index(o + 1)
		st.add_index(o + 1)
		st.add_index(o + 2)
		st.add_index(o + 3)
	st.set_material(mat)
	return st.commit()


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
	rect.material = mat
	layer.add_child(rect)
	add_child(layer)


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
