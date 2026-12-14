extends SceneTree
## Bootstrap for the test level (deterministic, fixed seed).
##
##   godot --headless --path . --script res://tools/build_world.gd
##
## 1. Turns assets/sprites/env/manifest.json (from tools/render) into
##    PropDefinition resources in res://data/props/.
## 2. Lays out res://scenes/levels/forest_clearing.tscn (192 x 144 m) from the
##    own Wildwood kit (ww_*): a sunny central clearing with a lake and the camp,
##    ruins in the north-east, an autumn grove in the south-west, conifer
##    forest in the north, a red-rock outcrop in the south-east, wetlands round
##    the lake and a goblin meadow in the north-west, joined by winding paths.
##    Forest density, stands of one species and undergrowth come from noise
##    fields, so the woods have glades, thickets and soft edges.
##    Grass and flowers are not nodes: they become one MultiMesh per sprite
##    under GroundCover (cheap to draw, no per-tuft nodes).
##
## After the build the .tscn is the source of truth: edit it in the editor.
## Re-running this script OVERWRITES manual edits to the level.

const HARVEST_DIR: String = "res://data/harvestables/"
const PropDefinitionScript: GDScript = preload("res://scripts/world/prop_definition.gd")
const LevelScript: GDScript = preload("res://scripts/world/level.gd")
const PondScript: GDScript = preload("res://scripts/world/pond.gd")
const FlickerScript: GDScript = preload("res://scripts/world/flicker_light.gd")
const PROP_SCENE: PackedScene = preload("res://scenes/world/prop.tscn")
const CRAFTING_TABLE: PackedScene = preload("res://scenes/crafting/crafting_table.tscn")
const SPAWNER_SCRIPT: GDScript = preload("res://scripts/enemies/enemy_spawner.gd")
const GOBLIN: Resource = preload("res://data/enemies/goblin_minion.tres")
const COVER_LAYER_SCRIPT: GDScript = preload("res://scripts/world/ground_cover_layer.gd")
const GROUND_SHADER: Shader = preload("res://assets/shaders/ground.gdshader")
const GROUND_TEX_DIR: String = "res://assets/textures/ground/"
const SPLAT_A_PATH: String = "res://scenes/levels/forest_clearing_splat_a.res"
const SPLAT_B_PATH: String = "res://scenes/levels/forest_clearing_splat_b.res"
const POND_SHADER: Shader = preload("res://assets/shaders/pond.gdshader")
const MANIFEST: String = "res://assets/sprites/env/manifest.json"
const LEVEL_PATH: String = "res://scenes/levels/forest_clearing.tscn"
const DATA_DIR: String = "res://data/props/"

const BOUNDS: Rect2 = Rect2(0, 0, 12800, 9600)
const CLEARING: Vector2 = Vector2(6200, 4900)
const POND_CENTER: Vector2 = Vector2(7350, 5350)
const POND_RADII: Vector2 = Vector2(560, 330)
const CAMP: Vector2 = Vector2(5600, 4650)
const SPAWN: Vector2 = Vector2(5780, 4900)
const RUINS: Vector2 = Vector2(8900, 2900)
const GROVE: Vector2 = Vector2(3300, 7100)
const OUTCROP: Vector2 = Vector2(9900, 7400)
const MEADOW: Vector2 = Vector2(2700, 2700)
## xy = centre, z = radius (also drives the ground shader's sunlit areas).
## The first five are the named places; the rest are forest glades.
const CLEARINGS: Array[Vector3] = [
	Vector3(6200, 4900, 1250), Vector3(8900, 2950, 700), Vector3(9900, 7400, 950), Vector3(3300, 7100, 650),
	Vector3(2700, 2700, 1050), Vector3(4300, 1300, 380), Vector3(11300, 4600, 420), Vector3(1500, 5200, 360),
	Vector3(6900, 8500, 450), Vector3(7400, 1500, 330), Vector3(4500, 5900, 300),
]
## Dirt paths (anchor points, made to wind in _winding_path); BREAK starts a new branch.
const BREAK: Vector2 = Vector2(-1, -1)
const PATH_ANCHORS: Array[Vector2] = [
	Vector2(5000, 9700), Vector2(5150, 8200), Vector2(5500, 6300), Vector2(5700, 5250),
	Vector2(6000, 4400), Vector2(6900, 3800), Vector2(7900, 3450), Vector2(8850, 3150), BREAK,
	Vector2(6000, 4400), Vector2(5100, 3800), Vector2(4000, 3200), Vector2(3000, 2900), BREAK,
	Vector2(5500, 6300), Vector2(4500, 6800), Vector2(3500, 7050), BREAK,
	Vector2(6900, 5050), Vector2(8200, 6200), Vector2(9500, 7200),
]
## Wandering goblins: [centre, count, radius].
const SPAWNERS: Array = [
	[MEADOW, 7, 700.0], [Vector2(4500, 6100), 3, 260.0], [GROVE + Vector2(0, 200), 3, 260.0],
	[Vector2(9900, 6900), 3, 300.0],
]
## Spatial hash cell for placement checks.
const CELL: float = 160.0

var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var manifest: Dictionary = {}
var defs: Dictionary = {}
## Big reserved areas (camp, ruins …): Array of [position: Vector2, radius: float].
var zones: Array = []
## Spatial hashes of placed things, per layer: "solid" (anything with a
## footprint), "tree" (canopy spacing), "under" (undergrowth spacing).
## layer -> {Vector2i cell: Array of [position, radius]}
var grids: Dictionary = {"solid": {}, "tree": {}, "under": {}}
var path: Array[Vector2] = []
## Noise fields (world px): forest density, species stands, small detail.
var n_density: FastNoiseLite
var n_species: FastNoiseLite
var n_detail: FastNoiseLite
var level_root: Node2D
var entities: Node2D
var ground_layer: Node2D
var lighting: Node2D
## id -> Array of [position, scale, flip] for the MultiMesh ground cover.
var cover: Dictionary = {}
## Trunk positions of every placed tree (undergrowth gathers round them).
var trees: Array[Vector2] = []
var glow_texture: GradientTexture2D


func _init() -> void:
	rng.seed = 7041
	n_density = _noise(11, 0.00042, 4)
	n_species = _noise(23, 0.0007, 2)
	n_detail = _noise(37, 0.004, 2)
	path = _winding_path()
	var file: FileAccess = FileAccess.open(MANIFEST, FileAccess.READ)
	manifest = JSON.parse_string(file.get_as_text())
	_build_definitions()
	_build_level()
	quit()


# ================================================================ definitions

## Every tree and rock is harvestable; which HarvestableDefinition it uses.
func _harvest_for(id: String, category: String) -> Resource:
	match category:
		"tree":
			if id.begins_with("tree_ww_"):
				return load(HARVEST_DIR + "tree_ww.tres")
			return load(HARVEST_DIR + ("tree_autumn" if id.contains("autumn") else "tree") + ".tres")
		"rock":
			var big: bool = id.begins_with("boulder") or id.begins_with("rock_slab") or (id.begins_with("rock_ww_")
				and not id.begins_with("rock_ww_boulder_0"))
			return load(HARVEST_DIR + ("boulder" if big else "rock") + ".tres")
	return null


func _build_definitions() -> void:
	for f: String in DirAccess.get_files_at(DATA_DIR):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(DATA_DIR + f))
	for id: String in manifest:
		var m: Dictionary = manifest[id]
		var category: String = m["category"]
		var foot: Vector2 = Vector2(m["footprint"][0], m["footprint"][1])
		var half_w: float = float(m["half_width"])
		var height: float = float(m["height"])
		var d: Resource = PropDefinitionScript.new()
		d.display_name = id.capitalize()
		d.texture = load("res://assets/sprites/env/%s.png" % id)
		d.pivot = Vector2(m["pivot"][0], m["pivot"][1])
		match category:
			"tree":
				d.footprint = Vector2(46, 22)
				d.shadow_size = Vector2(minf(foot.x, 200.0), minf(foot.y, 90.0))
				if id.begins_with("tree_ww_"):  # own kit: real-size trees, trunk ~ 1/9 of the crown
					var trunk: float = clampf(half_w * 0.22, 22.0, 56.0)
					d.footprint = Vector2(trunk, trunk * 0.5)
					d.shadow_size = Vector2(minf(foot.x * 0.9, 380.0), minf(foot.y * 0.8, 170.0))
				d.cast_shadow = true
				d.sway_strength = 2.0
				d.fades_when_occluding = true
				d.occlusion_rect = Rect2(-half_w * 0.85, -height, half_w * 1.7, height - 28.0)
			"rock":
				d.footprint = Vector2(foot.x * 0.72, maxf(foot.y * 0.55, 20.0))
				d.cast_shadow = true
				if height > 170.0:
					d.fades_when_occluding = true
					d.occlusion_rect = Rect2(-half_w * 0.8, -height, half_w * 1.6, height - 40.0)
			"structure":
				d.footprint = Vector2(maxf(foot.x * 0.8, 18.0), clampf(foot.y * 0.6, 16.0, 120.0))
				d.cast_shadow = true
				if height > 170.0:
					d.fades_when_occluding = true
					d.occlusion_rect = Rect2(-half_w * 0.85, -height, half_w * 1.7, height - 30.0)
			"bush":
				d.cast_shadow = true
				d.sway_strength = 1.4
			"plant":
				d.sway_strength = 1.6
			"decor":
				d.cast_shadow = true
			"ground":
				pass
		d.harvest = _harvest_for(id, category)
		var path: String = DATA_DIR + id + ".tres"
		ResourceSaver.save(d, path)
		defs[id] = load(path)
	print("  definitions: ", defs.size())


func _ids(prefix: String) -> Array[String]:
	var out: Array[String] = []
	for id: String in defs:
		if id.begins_with(prefix):
			out.append(id)
	out.sort()
	return out


func _pick(prefixes: Array) -> String:
	var options: Array[String] = []
	for prefix: String in prefixes:
		options.append_array(_ids(prefix))
	return options[rng.randi_range(0, options.size() - 1)]


# ================================================================ level

func _build_level() -> void:
	level_root = Node2D.new()
	level_root.name = "ForestClearing"
	level_root.set_script(LevelScript)
	level_root.set("world_bounds", BOUNDS)

	_init_splat()
	_add_ground()
	var pond: Node2D = _add_pond()
	ground_layer = _child(level_root, Node2D.new(), "GroundDecor") as Node2D
	ground_layer.z_index = -5
	entities = _child(level_root, Node2D.new(), "Entities") as Node2D
	entities.y_sort_enabled = true
	var spawn: Marker2D = _child(level_root, Marker2D.new(), "SpawnPoint") as Marker2D
	spawn.position = SPAWN
	lighting = _child(level_root, Node2D.new(), "Lighting") as Node2D
	_add_points_of_interest()
	_add_lighting()

	# Reserve open spaces first so random scatter leaves them alone.
	zones.append([SPAWN, 160.0])
	zones.append([SPAWN + Vector2(260, -120), 380.0])  # open ground to build a base on
	zones.append([POND_CENTER + Vector2(0, POND_RADII.y * 1.35), 110.0])  # smoke-test corridor
	_build_camp()
	_build_ruins()
	_build_outcrop()
	_place_rock_clusters()
	_place_forest()
	_place_lone_trees()
	_place_edge_growth()
	_place_undergrowth()
	_place_deadwood()
	_place_plants()
	_place_ground_decor()
	_place_reeds()
	_finish_ground()
	_place_lily_pads(pond)
	_build_ground_cover()
	_add_spawners()

	var packed: PackedScene = PackedScene.new()
	var err: Error = packed.pack(level_root)
	if err == OK:
		err = ResourceSaver.save(packed, LEVEL_PATH)
	var cover_count: int = 0
	for id: String in cover:
		cover_count += (cover[id] as Array).size()
	print("Level saved: ", LEVEL_PATH, " (", error_string(err), "), entities: ", entities.get_child_count(),
		", ground decor: ", ground_layer.get_child_count(), ", ground cover: ", cover_count, " in ", cover.size(), " multimeshes")
	level_root.free()


func _child(parent: Node, node: Node, node_name: String) -> Node:
	node.name = node_name
	parent.add_child(node)
	node.owner = level_root
	return node


func _add_ground() -> void:
	var ground: Polygon2D = _child(level_root, Polygon2D.new(), "Ground") as Polygon2D
	var r: Rect2 = BOUNDS.grow(400.0)
	ground.polygon = PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	ground.z_index = -10
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = GROUND_SHADER
	for t: String in ["grass", "grass_dry", "floor", "moss", "dirt", "mud", "gravel"]:
		var file: String = "forest_floor" if t == "floor" else t
		mat.set_shader_parameter("tex_" + t, load(GROUND_TEX_DIR + file + ".png"))
	mat.set_shader_parameter("world_rect", Vector4(BOUNDS.position.x, BOUNDS.position.y, BOUNDS.size.x, BOUNDS.size.y))
	ground.material = mat


func _add_pond() -> Node2D:
	var pond: Node2D = _child(level_root, Node2D.new(), "Pond") as Node2D
	pond.set_script(PondScript)
	pond.position = POND_CENTER
	pond.z_index = -8
	pond.set("radii", POND_RADII)
	var surface: Polygon2D = _child(pond, Polygon2D.new(), "Surface") as Polygon2D
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = POND_SHADER
	mat.set_shader_parameter("radii", POND_RADII)
	surface.material = mat
	var body: StaticBody2D = _child(pond, StaticBody2D.new(), "Body") as StaticBody2D
	body.collision_mask = 0
	_child(body, CollisionPolygon2D.new(), "Collision")
	_child(pond, Node2D.new(), "LilyPads")
	return pond


func _add_lighting() -> void:
	var ambient: CanvasModulate = _child(lighting, CanvasModulate.new(), "Ambient") as CanvasModulate
	# No big "sun patch" lights any more: 2D lights redraw everything they touch,
	# which was the main per-frame cost. The ground shader brightens clearings.
	ambient.color = Color(0.93, 0.93, 0.87)
	var gradient: Gradient = Gradient.new()
	gradient.set_color(0, Color(1, 1, 1, 1))
	gradient.set_color(1, Color(1, 1, 1, 0))
	glow_texture = GradientTexture2D.new()
	glow_texture.gradient = gradient
	glow_texture.fill = GradientTexture2D.FILL_RADIAL
	glow_texture.fill_from = Vector2(0.5, 0.5)
	glow_texture.fill_to = Vector2(1.0, 0.5)
	glow_texture.width = 256
	glow_texture.height = 256


func _add_fire_light(pos: Vector2, light_name: String, energy: float, size: float) -> void:
	var light: PointLight2D = _child(lighting, PointLight2D.new(), light_name) as PointLight2D
	light.set_script(FlickerScript)
	light.position = pos
	light.texture = glow_texture
	light.texture_scale = size
	light.color = Color(1.0, 0.62, 0.3)
	light.set("base_energy", energy)
	light.energy = energy


func _add_fire_particles(pos: Vector2, particles_name: String, amount: int, spread: float) -> void:
	var fire: CPUParticles2D = _child(entities, CPUParticles2D.new(), particles_name) as CPUParticles2D
	fire.position = pos
	fire.amount = amount
	fire.lifetime = 0.9
	fire.texture = glow_texture
	fire.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	fire.emission_sphere_radius = spread
	fire.direction = Vector2.UP
	fire.spread = 18.0
	fire.gravity = Vector2(0, -70)
	fire.initial_velocity_min = 20.0
	fire.initial_velocity_max = 55.0
	fire.scale_amount_min = 0.07
	fire.scale_amount_max = 0.14
	var curve: Curve = Curve.new()
	curve.add_point(Vector2(0.0, 0.6))
	curve.add_point(Vector2(0.3, 1.0))
	curve.add_point(Vector2(1.0, 0.0))
	fire.scale_amount_curve = curve
	var ramp: Gradient = Gradient.new()
	ramp.set_color(0, Color(1.0, 0.95, 0.6, 1.0))
	ramp.set_color(1, Color(0.9, 0.25, 0.08, 0.0))
	ramp.add_point(0.4, Color(1.0, 0.55, 0.15, 0.9))
	fire.color_ramp = ramp
	var mat: CanvasItemMaterial = CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	fire.material = mat


func _add_points_of_interest() -> void:
	var pois: Node2D = _child(level_root, Node2D.new(), "PointsOfInterest") as Node2D
	var spots: Dictionary = {"Camp": CAMP + Vector2(0, 120), "Pond": POND_CENTER + Vector2(0, 260),
		"Ruins": RUINS + Vector2(0, 380), "Outcrop": OUTCROP, "AutumnGrove": GROVE + Vector2(0, 300),
		"PineWoods": Vector2(8200, 1300), "Meadow": MEADOW + Vector2(0, 150)}
	for key: String in spots:
		var marker: Marker2D = _child(pois, Marker2D.new(), key) as Marker2D
		marker.position = spots[key]


# ================================================================ helpers

func _dist_to_path(p: Vector2) -> float:
	var best: float = INF
	for i: int in path.size() - 1:
		if path[i] == BREAK or path[i + 1] == BREAK:
			continue
		best = minf(best, Geometry2D.get_closest_point_to_segment(p, path[i], path[i + 1]).distance_to(p))
	return best


func _pond_dist(p: Vector2) -> float:
	return ((p - POND_CENTER) / POND_RADII).length()


## 0 at a clearing centre, 1 at its edge (smallest over all clearings).
func _clearing_dist(p: Vector2) -> float:
	var best: float = INF
	for c: Vector3 in CLEARINGS:
		best = minf(best, (p - Vector2(c.x, c.y)).length() / c.z)
	return best


## True if nothing on the given layers (and no reserved zone) is within `radius`.
func _free(p: Vector2, radius: float, layers: Array = ["solid"]) -> bool:
	for z: Array in zones:
		if p.distance_to(z[0]) < radius + float(z[1]):
			return false
	for layer: String in layers:
		var grid: Dictionary = grids[layer]
		var reach: int = int(ceil((radius + 160.0) / CELL))
		var c: Vector2i = Vector2i(floor(p.x / CELL), floor(p.y / CELL))
		for dx: int in range(-reach, reach + 1):
			for dy: int in range(-reach, reach + 1):
				var bucket: Variant = grid.get(c + Vector2i(dx, dy))
				if bucket == null:
					continue
				for o: Array in bucket:
					if p.distance_to(o[0]) < radius + float(o[1]):
						return false
	return true


## Records a placed thing (radius <= 160) on a layer.
func _reserve(p: Vector2, radius: float, layer: String = "solid") -> void:
	var grid: Dictionary = grids[layer]
	var c: Vector2i = Vector2i(floor(p.x / CELL), floor(p.y / CELL))
	if not grid.has(c):
		grid[c] = []
	(grid[c] as Array).append([p, minf(radius, 160.0)])


func _noise(seed_value: int, frequency: float, octaves: int) -> FastNoiseLite:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.seed = seed_value
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = frequency
	n.fractal_octaves = octaves
	return n


## 0..1 noise sample.
func _n01(n: FastNoiseLite, p: Vector2) -> float:
	return clampf(n.get_noise_2d(p.x, p.y) * 0.75 + 0.5, 0.0, 1.0)


## PATH_ANCHORS with each leg split into wobbling pieces (max 64 points for the shader).
func _winding_path() -> Array[Vector2]:
	var out: Array[Vector2] = []
	var wiggle: FastNoiseLite = _noise(53, 0.0015, 1)
	for i: int in PATH_ANCHORS.size():
		var a: Vector2 = PATH_ANCHORS[i]
		if a == BREAK:
			out.append(BREAK)
			continue
		if i > 0 and PATH_ANCHORS[i - 1] != BREAK:
			var b: Vector2 = PATH_ANCHORS[i - 1]
			var normal: Vector2 = (a - b).orthogonal().normalized()
			for k: int in [1, 2]:
				var q: Vector2 = b.lerp(a, k / 3.0)
				out.append(q + normal * wiggle.get_noise_2d(q.x, q.y) * 260.0)
		out.append(a)
	return out


func _random_point(margin: float = 0.0) -> Vector2:
	return Vector2(rng.randf_range(BOUNDS.position.x + margin, BOUNDS.end.x - margin),
		rng.randf_range(BOUNDS.position.y + margin, BOUNDS.end.y - margin))


func _place(id: String, pos: Vector2, scale_range: Vector2 = Vector2(0.92, 1.08), flip: int = -1,
		reserve: float = 0.0) -> Node2D:
	var prop: Node2D = PROP_SCENE.instantiate() as Node2D
	var flat: bool = manifest[id]["category"] == "ground"
	var parent: Node2D = ground_layer if flat else entities
	prop.name = "%s_%d" % [id, parent.get_child_count()]
	prop.set("definition", defs[id])
	prop.set("flip_h", rng.randf() < 0.5 if flip < 0 else flip == 1)
	prop.position = pos.round()
	var s: float = rng.randf_range(scale_range.x, scale_range.y)
	prop.scale = Vector2(s, s)
	parent.add_child(prop)
	prop.owner = level_root
	if reserve > 0.0:
		_reserve(pos, reserve)
	return prop


## Rejection-samples `count` positions satisfying `ok`, at least `spacing` apart.
func _scatter(count: int, spacing: float, ok: Callable, margin: float = 20.0, attempts: int = 8000) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for i: int in attempts:
		if out.size() >= count:
			break
		var p: Vector2 = _random_point(margin)
		if ok.call(p) and _free(p, spacing):
			out.append(p)
			_reserve(p, spacing)
	return out


# ================================================================ hand-made spots

func _build_camp() -> void:
	var c: Vector2 = CAMP
	_place("campfire", c, Vector2.ONE, 0, 70.0)
	_add_fire_particles(c + Vector2(0, -6), "CampfireFlames", 26, 12.0)
	_add_fire_light(c + Vector2(0, -20), "CampfireLight", 0.95, 2.6)
	_place("campfire_stand", c + Vector2(0, -2), Vector2.ONE, 0)
	_place("log_small_1", c + Vector2(-125, 20), Vector2(0.8, 0.8), 0, 40.0)
	_place("log_small_2", c + Vector2(115, 35), Vector2(0.8, 0.8), 1, 40.0)
	_place("tent_canvas", c + Vector2(-230, -210), Vector2.ONE, 0, 130.0)
	_place("tent_blue", c + Vector2(110, -260), Vector2.ONE, 1, 130.0)
	_place("bedroll", c + Vector2(-60, -120), Vector2.ONE, 0)
	_place("bedroll_packed", c + Vector2(240, -120), Vector2.ONE, 0)
	_add_crafting_table(c + Vector2(-330, 40))
	_place("crate", c + Vector2(-380, -60), Vector2.ONE, 0, 40.0)
	_place("crate_long", c + Vector2(-300, -100), Vector2.ONE, 1, 50.0)
	_place("barrel", c + Vector2(-410, 10), Vector2.ONE, 0, 30.0)
	_place("chest", c + Vector2(300, -170), Vector2.ONE, 0, 40.0)
	_place("bucket", c + Vector2(-250, 90), Vector2.ONE, 0)
	_place("firewood", c + Vector2(60, 90), Vector2.ONE, 0)
	_place("firewood", c + Vector2(80, 110), Vector2.ONE, 1)
	_place("stump_1", c + Vector2(-180, 150), Vector2.ONE, 0, 30.0)
	_place("signpost", c + Vector2(220, 170), Vector2.ONE, 0, 30.0)
	_place("flag", c + Vector2(330, -40), Vector2.ONE, 0, 25.0)
	_place("hay_bale", c + Vector2(480, 60), Vector2.ONE, 0, 60.0)
	# Archery practice for our archer.
	# (west of the camp: the open ground east of the spawn is kept for building)
	_place("target", c + Vector2(-720, 170), Vector2.ONE, 0, 50.0)
	_place("target", c + Vector2(-790, 280), Vector2.ONE, 1, 50.0)
	zones.append([c, 230.0])


## The usable crafting table (scenes/crafting/crafting_table.tscn).
func _add_crafting_table(pos: Vector2) -> void:
	var table: Node2D = CRAFTING_TABLE.instantiate() as Node2D
	table.name = "CraftingTable"
	table.position = pos.round()
	entities.add_child(table)
	table.owner = level_root
	_reserve(pos, 70.0)


func _build_ruins() -> void:
	var r: Vector2 = RUINS
	zones.append([r, 470.0])
	# Broken enclosure: back wall, side walls, scattered columns.
	for i: int in 5:
		var id: String = "ruin_wall_broken_1" if i % 2 == 1 else "ruin_wall_1"
		if i != 2:
			_place(id, r + Vector2(-400 + i * 200, -230), Vector2.ONE, 0, 70.0)
	_place("ruin_wall_column", r + Vector2(-500, -230), Vector2.ONE, 0, 60.0)
	_place("ruin_wall_column", r + Vector2(500, -230), Vector2.ONE, 0, 60.0)
	for i: int in 2:
		_place("ruin_wall_2", r + Vector2(-500, -60 + i * 200), Vector2.ONE, 0, 60.0)
	_place("ruin_wall_broken_2", r + Vector2(500, -60), Vector2.ONE, 0, 60.0)
	for p: Vector2 in [Vector2(-300, 120), Vector2(310, 150), Vector2(-120, -100), Vector2(160, -90)]:
		_place("pillar_large" if rng.randf() < 0.5 else "pillar_small", r + p, Vector2.ONE, -1, 30.0)
	var stones: Array[String] = ["gravestone_round_1", "gravestone_round_2", "gravestone_cross", "gravestone_broken", "cross_wood"]
	for row: int in 2:
		for col: int in 4:
			var p: Vector2 = r + Vector2(-240 + col * 160 + rng.randf_range(-20, 20), -20 + row * 140 + rng.randf_range(-15, 15))
			_place(stones[rng.randi_range(0, stones.size() - 1)], p, Vector2(0.95, 1.05), -1, 45.0)
	_place("fire_basket", r + Vector2(-60, 260), Vector2.ONE, 0, 30.0)
	_add_fire_particles(r + Vector2(-60, 246), "BrazierFlames", 16, 7.0)
	_add_fire_light(r + Vector2(-60, 220), "BrazierLight", 0.75, 1.8)
	_place("lantern", r + Vector2(140, 270), Vector2.ONE, 0, 25.0)
	_add_fire_light(r + Vector2(140, 150), "LanternLight", 0.55, 1.2)
	for i: int in 6:
		var p: Vector2 = r + Vector2(rng.randf_range(-450, 450), rng.randf_range(-150, 330))
		_place("debris" if i % 2 == 0 else "pumpkin", p, Vector2(0.9, 1.1))


func _build_outcrop() -> void:
	# Granite hill: big boulders, tall rocks and clusters on gravel, rubble between.
	var o: Vector2 = OUTCROP
	var spots: Array[Vector2] = _scatter(24, 130.0, func(p: Vector2) -> bool:
		return p.distance_to(o) < 1050.0 and p.distance_to(o) > 240.0 and _dist_to_path(p) > 130.0, 60.0)
	for p: Vector2 in spots:
		var roll: float = rng.randf()
		var id: String = _pick(["rock_ww_boulder_large_"]) if roll < 0.45 else (
			_pick(["rock_ww_rock_tall_"]) if roll < 0.7 else _pick(["rock_ww_rock_cluster_"]))
		_place_rock(id, p, Vector2(0.9, 1.15))
	for p: Vector2 in _scatter(26, 60.0, func(p: Vector2) -> bool: return p.distance_to(o) < 1150.0, 60.0):
		_place_rock(_pick(["rock_ww_boulder_0"]), p, Vector2(0.8, 1.1))
	for i: int in 40:
		var p: Vector2 = o + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(100, 1100)
		if _free(p, 30.0):
			_place(_pick(["ww_stones_", "ww_slab_"]), p, Vector2(0.9, 1.2))
	_paint_disc(o, 1100.0, CH_GRAVEL, 0.62, 0.35)
	_paint_disc(o, 1300.0, CH_DRY, 0.7, 0.6)


## A rock with what really gathers round one: moss at its foot, a few stones,
## a fern or tall grass tucked against it.
func _place_rock(id: String, p: Vector2, scale_range: Vector2) -> void:
	var prop: Node2D = _place(id, p, scale_range)
	var half: float = float(manifest[id]["half_width"]) * prop.scale.x
	_reserve(p, half * 0.6)
	_paint_disc(p + Vector2(0, -half * 0.1), half * 1.4, CH_MOSS, 0.75, 0.5)
	if rng.randf() < 0.45:
		var q: Vector2 = p + Vector2(rng.randf_range(-1, 1) * half, rng.randf_range(0.25, 0.6) * half)
		if _free(q, 14.0):
			_place(_pick(["ww_stones_"]), q, Vector2(0.8, 1.1))
	for k: int in rng.randi_range(1, 3):
		var q: Vector2 = p + Vector2(rng.randf_range(-1.1, 1.1) * half, rng.randf_range(0.1, 0.5) * half)
		_cover(_pick(["ww_grass_tall_", "ww_grass_0"]), q, rng.randf_range(0.9, 1.2))
	if rng.randf() < 0.3:
		var q: Vector2 = p + Vector2(rng.randf_range(-0.9, 0.9) * half, half * 0.35)
		if _free(q, 20.0, ["solid", "under"]):
			_place(_pick(["ww_fern_"]), q, Vector2(0.8, 1.1))
			_reserve(q, 30.0, "under")


# ================================================================ natural scatter

## Which part of the world a point belongs to (drives species and ground).
func _region(p: Vector2) -> String:
	if p.distance_to(OUTCROP) < 1600.0:
		return "rocky"
	if p.distance_to(GROVE) < 1500.0 + 300.0 * n_species.get_noise_2d(p.y, p.x):
		return "autumn"
	if _pond_dist(p) < 2.6:
		return "wet"
	var north_edge: float = 2500.0 + 600.0 * n_species.get_noise_2d(p.x * 0.6, 50.0)
	if (p.y < north_edge and p.x > 4200.0) or p.x > 11400.0 or p.y < 900.0:
		return "conifer"
	if p.distance_to(MEADOW) < 1800.0:
		return "meadow"
	return "mixed"


## Forest density 0..1: patchy noise, open clearings, paths and lake shore.
func _forest_density(p: Vector2) -> float:
	var d: float = _clearing_dist(p) + (_n01(n_detail, p) - 0.5) * 0.45
	var outside: float = smoothstep(0.95, 1.5, d)
	var dens: float = 0.15 + 0.85 * smoothstep(0.22, 0.7, _n01(n_density, p))
	dens *= smoothstep(90.0, 260.0, _dist_to_path(p))
	dens *= smoothstep(1.3, 1.85, _pond_dist(p))
	var border: float = minf(minf(p.x - BOUNDS.position.x, BOUNDS.end.x - p.x), minf(p.y - BOUNDS.position.y, BOUNDS.end.y - p.y))
	dens = maxf(dens, 1.0 - smoothstep(250.0, 700.0, border))  # thick woods close the map edge
	return dens * outside


## [id prefix list, canopy spacing radius] of a tree that fits this spot.
func _tree_for(p: Vector2) -> Array:
	var s: float = _n01(n_species, p)
	var roll: float = rng.randf()
	match _region(p):
		"conifer":
			if roll < 0.05:
				return [["tree_ww_snag_"], 55.0]
			if roll < 0.09:
				return [["tree_ww_birch_"], 85.0]
			if s > 0.6:
				return [["tree_ww_fir_"], 105.0]
			if s < 0.3:
				return [["tree_ww_pine_"], 115.0]
			return [["tree_ww_spruce_"], 110.0]
		"autumn":
			if roll < 0.18:
				return [["tree_ww_birch_"], 85.0]
			if roll < 0.24:
				return [["tree_ww_twisted_"], 110.0]
			return [["tree_ww_autumn_"] if s > 0.35 else ["tree_ww_autumn_", "tree_ww_beech_"], 160.0]
		"wet":
			if roll < 0.5:
				return [["tree_ww_birch_"], 85.0]
			if roll < 0.62:
				return [["tree_ww_snag_"], 55.0]
			return [["tree_ww_oak_"], 165.0]
		"rocky":
			if roll < 0.14:
				return [["tree_ww_snag_"], 55.0]
			if roll < 0.24:
				return [["tree_ww_twisted_"], 110.0]
			return [["tree_ww_pine_"] if roll < 0.7 else ["tree_ww_spruce_"], 115.0]
		"meadow":
			if roll < 0.3:
				return [["tree_ww_birch_"], 85.0]
			return [["tree_ww_oak_", "tree_ww_beech_"], 170.0]
	# Mixed woods in stands: birch groves, spruce patches, oaks and beeches.
	if s < 0.25:
		return [["tree_ww_birch_"], 85.0] if roll < 0.8 else [["tree_ww_beech_"], 160.0]
	if s < 0.42:
		return [["tree_ww_spruce_", "tree_ww_fir_"], 108.0]
	if roll < 0.03:
		return [["tree_ww_snag_"], 55.0]
	if roll < 0.05:
		return [["tree_ww_twisted_"], 110.0]
	return [["tree_ww_oak_"] if _n01(n_detail, p * 0.08) < 0.55 else ["tree_ww_beech_"], 165.0]


## Places a tree and what grows at its foot: forest floor and shade below the
## crown, sometimes surface roots, a fern or a few mushrooms by the trunk.
func _place_tree(prefixes: Array, p: Vector2, spacing: float, scale_range: Vector2 = Vector2(0.88, 1.1)) -> void:
	var id: String = _pick(prefixes)
	var prop: Node2D = _place(id, p, scale_range)
	_reserve(p, spacing, "tree")
	_reserve(p, 34.0, "solid")
	trees.append(p)
	var crown: float = float(manifest[id]["half_width"]) * prop.scale.x
	var conifer: bool = id.contains("spruce") or id.contains("fir") or id.contains("pine")
	_paint_disc(p + Vector2(0, -crown * 0.2), crown * 1.05, CH_FLOOR, 0.8 if conifer else 0.6, 0.6)
	_paint_disc(p + Vector2(0, -crown * 0.35), crown * 0.95, CH_SHADE, 0.55, 0.7)
	if (id.contains("oak") or id.contains("beech") or id.contains("autumn") or id.contains("spruce")) \
			and rng.randf() < 0.35:
		_place(_pick(["ww_roots_"]), p + Vector2(rng.randf_range(-20, 20), rng.randf_range(-10, 15)), Vector2(0.8, 1.0))
	if rng.randf() < 0.12:
		var q: Vector2 = p + Vector2(rng.randf_range(-60, 60), rng.randf_range(15, 45))
		_place(_pick(["ww_mushrooms_"]), q, Vector2(0.9, 1.2))


func _place_forest() -> void:
	var step: float = 70.0
	var y: float = BOUNDS.position.y + 40.0
	while y < BOUNDS.end.y - 20.0:
		var x: float = BOUNDS.position.x + 40.0
		while x < BOUNDS.end.x - 20.0:
			var p: Vector2 = Vector2(x + rng.randf_range(-30, 30), y + rng.randf_range(-30, 30))
			x += step
			var dens: float = _forest_density(p)
			if dens < 0.05 or rng.randf() > dens * 0.9:
				continue
			var pick: Array = _tree_for(p)
			var spacing: float = float(pick[1]) * lerpf(1.3, 0.85, dens)
			if not _free(p, spacing, ["tree"]) or not _free(p, 44.0, ["solid"]):
				continue
			_place_tree(pick[0], p, spacing)
		y += step
	print("  forest trees: ", trees.size())


## Big solitary trees standing in clearings and the meadow.
func _place_lone_trees() -> void:
	var count: int = 0
	for i: int in range(CLEARINGS.size()):
		if i == 1:
			continue  # ruins
		var c: Vector3 = CLEARINGS[i]
		for k: int in (6 if i == 4 else 3):
			var p: Vector2 = Vector2(c.x, c.y) + Vector2.from_angle(rng.randf() * TAU) * c.z * rng.randf_range(0.3, 0.75)
			if _pond_dist(p) < 1.6 or _dist_to_path(p) < 170.0 or not _free(p, 190.0, ["solid", "tree"]):
				continue
			var pick: Array = _tree_for(p)
			_place_tree(pick[0], p, 190.0, Vector2(1.0, 1.15))
			count += 1
	print("  lone trees: ", count)


func _bush_for(region: String, p: Vector2) -> String:
	var roll: float = rng.randf()
	match region:
		"conifer":
			if roll < 0.45:
				return _pick(["ww_fern_"])
			if roll < 0.65:
				return _pick(["ww_sapling_conifer_"])
			return _pick(["ww_juniper_", "ww_dead_bush_", "ww_bush_"])
		"autumn":
			return _pick(["ww_bush_", "ww_berry_bush_", "ww_sapling_0"]) if roll < 0.6 else _pick(["ww_fern_"])
		"wet":
			return _pick(["ww_bush_", "ww_sapling_0"]) if roll < 0.5 else _pick(["ww_fern_"])
		"rocky":
			return _pick(["ww_juniper_", "ww_dead_bush_", "ww_sapling_conifer_"])
		"meadow":
			return _pick(["ww_bush_", "ww_berry_bush_", "ww_sapling_0"])
	if roll < 0.4:
		return _pick(["ww_fern_"])
	if roll < 0.55:
		return _pick(["ww_sapling_0", "ww_sapling_conifer_"])
	return _pick(["ww_bush_", "ww_berry_bush_"]) if roll < 0.9 else _pick(["ww_dead_bush_"])


## Young trees and bushes where the forest meets a clearing or a path.
func _place_edge_growth() -> void:
	var count: int = 0
	for i: int in 12000:
		if count >= 700:
			break
		var p: Vector2 = _random_point(60.0)
		var d: float = _clearing_dist(p)
		var pd: float = _dist_to_path(p)
		var at_edge: bool = (d > 0.85 and d < 1.3) or (pd > 100.0 and pd < 240.0)
		if not at_edge or _pond_dist(p) < 1.25 or not _free(p, 40.0, ["solid", "under"]):
			continue
		_place(_bush_for(_region(p), p), p, Vector2(0.85, 1.2))
		_reserve(p, 45.0, "under")
		count += 1
	print("  edge growth: ", count)


## Ferns and bushes on the forest floor: mostly in groups round tree trunks.
func _place_undergrowth() -> void:
	var placed: int = 0
	for t: Vector2 in trees:
		if rng.randf() > 0.55:
			continue
		var region: String = _region(t)
		for k: int in rng.randi_range(1, 4):
			var q: Vector2 = t + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(70, 260) * Vector2(1.0, 0.75)
			if not BOUNDS.grow(-40).has_point(q) or not _free(q, 32.0, ["solid", "under"]) or _dist_to_path(q) < 70.0:
				continue
			_place(_bush_for(region, q), q, Vector2(0.8, 1.15))
			_reserve(q, 36.0, "under")
			placed += 1
	print("  undergrowth: ", placed)


## Fallen logs (moss and mushrooms on and by them), stumps, branches.
func _place_deadwood() -> void:
	var logs: Array[Vector2] = _scatter(190, 100.0, func(p: Vector2) -> bool:
		return _forest_density(p) > 0.3 and _free(p, 60.0, ["under"]) and _dist_to_path(p) > 130.0, 80.0, 20000)
	for p: Vector2 in logs:
		var is_log: bool = rng.randf() < 0.55
		var id: String = _pick(["ww_log_"]) if is_log else _pick(["ww_stump_0", "ww_stump_broken_"])
		_place(id, p, Vector2(0.9, 1.15))
		_paint_disc(p, 170.0 if is_log else 110.0, CH_MOSS, 0.6, 0.5)
		if rng.randf() < 0.4:
			_place(_pick(["ww_mushrooms_"]), p + Vector2(rng.randf_range(-90, 90), rng.randf_range(20, 50)),
				Vector2(0.9, 1.2))
		if rng.randf() < 0.5:
			_cover(_pick(["ww_grass_tall_", "ww_clover_"]), p + Vector2(rng.randf_range(-80, 80), 30), 1.0)
	var branches: int = 0
	for i: int in 8000:
		if branches >= 260:
			break
		var p: Vector2 = _random_point(40.0)
		if _forest_density(p) < 0.25:
			continue
		if _pond_dist(p) < 1.2 or not _free(p, 20.0, ["solid"]):
			continue
		_place(_pick(["ww_branch_"]), p, Vector2(0.85, 1.15))
		branches += 1
	print("  logs and stumps: ", logs.size(), ", branches: ", branches)


## Rock groups across the woods.
func _place_rock_clusters() -> void:
	var centres: Array[Vector2] = _scatter(60, 260.0, func(p: Vector2) -> bool:
		return _clearing_dist(p) > 0.5 and _pond_dist(p) > 1.45 and _dist_to_path(p) > 150.0, 120.0)
	for c: Vector2 in centres:
		var roll: float = rng.randf()
		var id: String = _pick(["rock_ww_rock_cluster_"]) if roll < 0.35 else (
			_pick(["rock_ww_boulder_large_"]) if roll < 0.6 else _pick(["rock_ww_boulder_0"]))
		_place_rock(id, c, Vector2(0.9, 1.15))
		for k: int in rng.randi_range(0, 3):
			var q: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(120, 230)
			if _free(q, 40.0):
				_place_rock(_pick(["rock_ww_boulder_0"]), q, Vector2(0.7, 1.0))
	var singles: Array[Vector2] = _scatter(150, 70.0, func(p: Vector2) -> bool:
		return _pond_dist(p) > 1.3 and _dist_to_path(p) > 90.0, 60.0)
	for p: Vector2 in singles:
		if rng.randf() < 0.55:
			_place_rock(_pick(["rock_ww_boulder_0"]), p, Vector2(0.75, 1.1))
		else:
			_place(_pick(["ww_mossy_stone_", "ww_slab_"]), p, Vector2(0.9, 1.2))
	print("  rock groups: ", centres.size(), ", single rocks: ", singles.size())


func _place_plants() -> void:
	# Grass clumps thick in the sunny clearings, thin under the trees; flowers in
	# patches of one kind; clover and ivy on the forest floor.
	var grass: int = 0
	for i: int in 70000:
		if grass >= 9000:
			break
		var p: Vector2 = _random_point(10.0)
		var d: float = _clearing_dist(p)
		var sunny: float = 1.0 - smoothstep(0.7, 1.35, d)
		if rng.randf() > 0.1 + sunny * 0.9:
			continue
		if _pond_dist(p) < 1.1 or _dist_to_path(p) < 40.0:
			continue
		var region: String = _region(p)
		var id: String
		if (region == "rocky" or p.distance_to(MEADOW) < 1200.0) and rng.randf() < 0.5:
			id = _pick(["ww_grass_dry_"])
		elif sunny < 0.3:
			id = _pick(["ww_clover_", "ww_ivy_", "ww_grass_0", "ww_dock_"])
		else:
			id = _pick(["ww_grass_tall_", "ww_grass_0", "ww_grass_0"]) if rng.randf() < 0.92 else _pick(["ww_dock_"])
		_cover(id, p, rng.randf_range(0.85, 1.25))
		grass += 1
	var patches: int = 0
	for i: int in 6000:
		if patches >= 120:
			break
		var p: Vector2 = _random_point(80.0)
		var d: float = _clearing_dist(p)
		var meadow: bool = p.distance_to(MEADOW) < 1300.0
		if d > 1.15 or (d < 0.3 and not meadow) or _pond_dist(p) < 1.4 or _dist_to_path(p) < 70.0 or not _free(p, 30.0):
			continue
		var kind: String = _pick(["ww_flowers_"])
		var r: float = rng.randf_range(50.0, 150.0)
		for k: int in rng.randi_range(4, 11):
			var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * r * sqrt(rng.randf()) * Vector2(1.0, 0.7)
			_cover(kind, q, rng.randf_range(1.0, 1.3))
		patches += 1
	print("  grass and plants: ", grass, ", flower patches: ", patches)


func _place_ground_decor() -> void:
	# Along the paths: stones, roots crossing the track, tall grass on the verge.
	var stones: int = 0
	for i: int in range(path.size() - 1):
		var a: Vector2 = path[i]
		var b: Vector2 = path[i + 1]
		if a == BREAK or b == BREAK:
			continue
		var t: float = rng.randf_range(0.05, 0.2)
		while t < 1.0:
			var on: Vector2 = a.lerp(b, t)
			var normal: Vector2 = (b - a).orthogonal().normalized()
			var roll: float = rng.randf()
			if roll < 0.12:
				var p: Vector2 = on + normal * rng.randf_range(-40, 40)
				if _free(p, 26.0):
					_place(_pick(["ww_stones_"]), p, Vector2(0.8, 1.1))
					stones += 1
			elif roll < 0.18 and _forest_density(on + normal * 200.0) > 0.3:
				_place(_pick(["ww_roots_"]), on + normal * rng.randf_range(-30, 30), Vector2(0.8, 1.0))
			for side: float in [-1.0, 1.0]:
				if rng.randf() < 0.6:
					_cover(_pick(["ww_grass_tall_", "ww_grass_0"]),
						on + normal * side * rng.randf_range(55, 95), rng.randf_range(0.9, 1.2))
			t += 0.045
	# Lake shore: mud, stones, reeds are added by _place_reeds.
	for i: int in 26:
		var a: float = rng.randf_range(PI * 0.9, PI * 2.1)
		var p: Vector2 = POND_CENTER + Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * rng.randf_range(1.08, 1.3)
		if _free(p, 30.0):
			_place(_pick(["ww_stones_", "ww_mossy_stone_"]), p, Vector2(0.9, 1.2))
	for i: int in 60:
		var a: float = rng.randf() * TAU
		var p: Vector2 = POND_CENTER + Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * rng.randf_range(1.05, 1.5)
		_cover(_pick(["ww_grass_tall_", "ww_dock_"]), p, rng.randf_range(0.9, 1.3))
	print("  path stones: ", stones)


# ================================================================ ground splat maps

const SPLAT_PX: float = 16.0  # world px per splat pixel
const CH_FLOOR: int = 0
const CH_DIRT: int = 1
const CH_MOSS: int = 2
const CH_GRAVEL: int = 3
const CH_DRY: int = 4
const CH_MUD: int = 5
const CH_SHADE: int = 6
var splat: Array[PackedFloat32Array] = []
var splat_size: Vector2i


func _init_splat() -> void:
	splat_size = Vector2i(int(BOUNDS.size.x / SPLAT_PX), int(BOUNDS.size.y / SPLAT_PX))
	splat.clear()
	for c: int in 7:
		var arr: PackedFloat32Array = PackedFloat32Array()
		arr.resize(splat_size.x * splat_size.y)
		arr.fill(0.0)
		splat.append(arr)


## Raises a channel inside a soft disc (max blend): value at the centre, fading
## from `hard` (fraction of the radius) to the edge.
func _paint_disc(c: Vector2, radius: float, ch: int, value: float, hard: float) -> void:
	var arr: PackedFloat32Array = splat[ch]
	var cx: float = (c.x - BOUNDS.position.x) / SPLAT_PX
	var cy: float = (c.y - BOUNDS.position.y) / SPLAT_PX
	var r: float = radius / SPLAT_PX
	var x0: int = maxi(0, int(cx - r))
	var x1: int = mini(splat_size.x - 1, int(cx + r) + 1)
	var y0: int = maxi(0, int(cy - r))
	var y1: int = mini(splat_size.y - 1, int(cy + r) + 1)
	for y: int in range(y0, y1 + 1):
		var row: int = y * splat_size.x
		for x: int in range(x0, x1 + 1):
			var d: float = Vector2(x - cx, (y - cy) * 1.25).length() / r
			if d >= 1.0:
				continue
			var v: float = value * (1.0 - smoothstep(hard, 1.0, d))
			if v > arr[row + x]:
				arr[row + x] = v


## Fields that come from the layout rather than from single props.
func _paint_fields() -> void:
	var dirt: PackedFloat32Array = splat[CH_DIRT]
	var mud: PackedFloat32Array = splat[CH_MUD]
	var dry: PackedFloat32Array = splat[CH_DRY]
	var moss: PackedFloat32Array = splat[CH_MOSS]
	var floor_ch: PackedFloat32Array = splat[CH_FLOOR]
	# Paths: rasterise every segment.
	for i: int in range(path.size() - 1):
		var a: Vector2 = path[i]
		var b: Vector2 = path[i + 1]
		if a == BREAK or b == BREAK:
			continue
		var steps: int = int(a.distance_to(b) / 24.0) + 1
		for k: int in steps + 1:
			var p: Vector2 = a.lerp(b, float(k) / steps)
			_paint_disc(p, 95.0, CH_DIRT, 1.0, 0.45)
	_paint_disc(CAMP + Vector2(0, -40), 420.0, CH_DIRT, 0.85, 0.35)
	_paint_disc(RUINS, 520.0, CH_GRAVEL, 0.5, 0.3)
	for y: int in splat_size.y:
		for x: int in splat_size.x:
			var p: Vector2 = BOUNDS.position + Vector2(x + 0.5, y + 0.5) * SPLAT_PX
			var i: int = y * splat_size.x + x
			var pd: float = _pond_dist(p)
			if pd < 1.6:
				mud[i] = maxf(mud[i], 1.0 - smoothstep(1.02, 1.5, pd + (_n01(n_detail, p) - 0.5) * 0.2))
			var n: float = _n01(n_species, p * 1.7)
			if p.distance_to(MEADOW) < 1500.0:
				dry[i] = maxf(dry[i], smoothstep(0.5, 0.75, n) * 0.8)
			var damp: float = smoothstep(0.62, 0.8, _n01(n_density, p * 2.3))
			moss[i] = maxf(moss[i], damp * 0.55 * floor_ch[i])
			if _clearing_dist(p) > 1.4:  # deep woods: forest floor even between crowns
				floor_ch[i] = maxf(floor_ch[i], 0.55)


func _splat_texture(channels: Array[int]) -> ImageTexture:
	var bytes: PackedByteArray = PackedByteArray()
	var n: int = splat_size.x * splat_size.y
	bytes.resize(n * 4)
	for i: int in n:
		for c: int in 4:
			var v: float = splat[channels[c]][i] if channels[c] >= 0 else 0.0
			bytes[i * 4 + c] = int(clampf(v, 0.0, 1.0) * 255.0)
	var image: Image = Image.create_from_data(splat_size.x, splat_size.y, false, Image.FORMAT_RGBA8, bytes)
	# Soften: down and up again.
	image.resize(splat_size.x / 2, splat_size.y / 2, Image.INTERPOLATE_BILINEAR)
	image.resize(splat_size.x, splat_size.y, Image.INTERPOLATE_CUBIC)
	return ImageTexture.create_from_image(image)


## Bakes the splat maps into the ground material (saved as resources next to the level).
func _finish_ground() -> void:
	_paint_fields()
	var a: ImageTexture = _splat_texture([CH_FLOOR, CH_DIRT, CH_MOSS, CH_GRAVEL])
	var b: ImageTexture = _splat_texture([CH_DRY, CH_MUD, CH_SHADE, -1])
	ResourceSaver.save(a, SPLAT_A_PATH)
	ResourceSaver.save(b, SPLAT_B_PATH)
	var mat: ShaderMaterial = (level_root.get_node("Ground") as Polygon2D).material as ShaderMaterial
	mat.set_shader_parameter("splat_a", load(SPLAT_A_PATH))
	mat.set_shader_parameter("splat_b", load(SPLAT_B_PATH))


func _cover(id: String, pos: Vector2, s: float) -> void:
	if not cover.has(id):
		cover[id] = []
	(cover[id] as Array).append([pos.round(), s, rng.randf() < 0.5])


## One GroundCoverLayer (MultiMesh) per sprite. Only positions and scales are
## saved; the layer builds its MultiMesh when loaded.
func _build_ground_cover() -> void:
	var layer: Node2D = _child(level_root, Node2D.new(), "GroundCover") as Node2D
	layer.z_index = -4
	var ids: Array = cover.keys()
	ids.sort()
	for id: String in ids:
		var spots: Array = cover[id]
		var positions: PackedVector2Array = []
		var scales: PackedFloat32Array = []
		for spot: Array in spots:
			positions.append(spot[0])
			scales.append(-float(spot[1]) if spot[2] else float(spot[1]))
		var node: MultiMeshInstance2D = MultiMeshInstance2D.new()
		node.set_script(COVER_LAYER_SCRIPT)
		_child(layer, node, id)
		node.set("definition", defs[id])
		node.set("positions", positions)
		node.set("scales", scales)


func _add_spawners() -> void:
	for i: int in SPAWNERS.size():
		var entry: Array = SPAWNERS[i]
		var spawner: Node2D = _child(entities, Node2D.new(), "GoblinSpawner%d" % (i + 1)) as Node2D
		spawner.set_script(SPAWNER_SCRIPT)
		spawner.position = entry[0]
		spawner.set("definition", GOBLIN)
		spawner.set("count", entry[1])
		spawner.set("radius", entry[2])


func _place_reeds() -> void:
	var tex: Texture2D = load("res://assets/sprites/decor/reeds_01.png")
	for i: int in 16:
		var a: float = rng.randf() * TAU
		if absf(wrapf(a - PI * 0.5, -PI, PI)) < 0.35:
			continue
		var p: Vector2 = POND_CENTER + Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * rng.randf_range(0.97, 1.1)
		var sprite: Sprite2D = _child(entities, Sprite2D.new(), "Reeds%d" % i) as Sprite2D
		sprite.texture = tex
		sprite.centered = false
		sprite.offset = Vector2(-tex.get_width() * 0.5, -tex.get_height() + 8.0)
		sprite.position = p.round()
		sprite.scale = Vector2.ONE * rng.randf_range(0.85, 1.15)
		sprite.flip_h = rng.randf() < 0.5


func _place_lily_pads(pond: Node2D) -> void:
	var container: Node = pond.get_node("LilyPads")
	for i: int in 9:
		var a: float = rng.randf() * TAU
		var f: float = rng.randf_range(0.2, 0.72)
		var sprite: Sprite2D = _child(container, Sprite2D.new(), "LilyPad%d" % i) as Sprite2D
		sprite.texture = load("res://assets/sprites/decor/lily_pad_0%d.png" % (2 if i % 3 == 0 else 1))
		sprite.position = (Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * f).round()
		sprite.rotation = rng.randf_range(-0.6, 0.6)
		sprite.scale = Vector2.ONE * rng.randf_range(0.9, 1.25)
