extends SceneTree
## Bootstrap for the test level (deterministic, fixed seed).
##
##   godot --headless --path . --script res://tools/build_world.gd
##
## 1. Turns assets/sprites/env/manifest.json (from tools/render) into
##    PropDefinition resources in res://data/props/.
## 2. Lays out res://scenes/levels/forest_clearing.tscn: a sunny central
##    clearing with a pond and a camp, ruins in the north-east, an autumn grove
##    in the south-west, pine woods in the north, a rocky outcrop in the
##    south-east and a goblin meadow in the north-west, joined by dirt paths.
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
const POND_SHADER: Shader = preload("res://assets/shaders/pond.gdshader")
const MANIFEST: String = "res://assets/sprites/env/manifest.json"
const LEVEL_PATH: String = "res://scenes/levels/forest_clearing.tscn"
const DATA_DIR: String = "res://data/props/"

const BOUNDS: Rect2 = Rect2(0, 0, 6400, 4800)
const CLEARING: Vector2 = Vector2(3100, 2450)
const POND_CENTER: Vector2 = Vector2(3650, 2650)
const POND_RADII: Vector2 = Vector2(300, 180)
const CAMP: Vector2 = Vector2(2600, 2250)
const SPAWN: Vector2 = Vector2(2780, 2500)
const RUINS: Vector2 = Vector2(4350, 1550)
const GROVE: Vector2 = Vector2(1750, 3450)
const OUTCROP: Vector2 = Vector2(4750, 3550)
const MEADOW: Vector2 = Vector2(1450, 1450)
## xy = centre, z = radius (also drives the ground shader's sunlit areas).
const CLEARINGS: Array[Vector3] = [
	Vector3(3100, 2450, 900), Vector3(4350, 1550, 560), Vector3(4750, 3550, 480), Vector3(1750, 3450, 380),
	Vector3(1450, 1450, 650),
]
## Dirt paths; BREAK starts a new branch (the ground shader skips that segment).
const BREAK: Vector2 = Vector2(-1, -1)
const PATH: Array[Vector2] = [
	Vector2(2450, 4850), Vector2(2520, 4050), Vector2(2680, 3050), Vector2(2760, 2600),
	Vector2(2950, 2160), Vector2(3450, 1900), Vector2(3950, 1750), Vector2(4350, 1560), BREAK,
	Vector2(2950, 2160), Vector2(2500, 1850), Vector2(2000, 1600), Vector2(1550, 1480),
]
## Wandering goblins: [centre, count, radius].
const SPAWNERS: Array = [
	[MEADOW, 6, 420.0], [Vector2(2250, 3050), 3, 200.0], [GROVE + Vector2(0, 120), 3, 200.0],
]

var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var manifest: Dictionary = {}
var defs: Dictionary = {}
## Solid / reserved spots: Array of [position: Vector2, radius: float].
var occupied: Array = []
var level_root: Node2D
var entities: Node2D
var ground_layer: Node2D
var lighting: Node2D
## id -> Array of [position, scale, flip] for the MultiMesh ground cover.
var cover: Dictionary = {}
var glow_texture: GradientTexture2D


func _init() -> void:
	rng.seed = 7041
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
			return load(HARVEST_DIR + ("tree_autumn" if id.contains("autumn") else "tree") + ".tres")
		"rock":
			return load(HARVEST_DIR + ("boulder" if id.begins_with("boulder") or id.begins_with("rock_slab") else "rock") + ".tres")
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
	occupied.append([SPAWN, 120.0])
	occupied.append([POND_CENTER + Vector2(0, POND_RADII.y * 1.35), 90.0])  # smoke-test corridor
	_build_camp()
	_build_ruins()
	_build_outcrop()
	_place_forest()
	_place_clearing_trees()
	_place_bushes()
	_place_scattered_rocks()
	_place_logs_and_stumps()
	_place_plants()
	_place_ground_decor()
	_place_reeds()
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
	mat.set_shader_parameter("clearings", CLEARINGS)
	mat.set_shader_parameter("clearing_count", CLEARINGS.size())
	mat.set_shader_parameter("path_points", PATH)
	mat.set_shader_parameter("path_count", PATH.size())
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
		"PineWoods": Vector2(3300, 800), "Meadow": MEADOW + Vector2(0, 150)}
	for key: String in spots:
		var marker: Marker2D = _child(pois, Marker2D.new(), key) as Marker2D
		marker.position = spots[key]


# ================================================================ helpers

func _dist_to_path(p: Vector2) -> float:
	var best: float = INF
	for i: int in PATH.size() - 1:
		if PATH[i] == BREAK or PATH[i + 1] == BREAK:
			continue
		best = minf(best, Geometry2D.get_closest_point_to_segment(p, PATH[i], PATH[i + 1]).distance_to(p))
	return best


func _pond_dist(p: Vector2) -> float:
	return ((p - POND_CENTER) / POND_RADII).length()


## 0 at a clearing centre, 1 at its edge (smallest over all clearings).
func _clearing_dist(p: Vector2) -> float:
	var best: float = INF
	for c: Vector3 in CLEARINGS:
		best = minf(best, (p - Vector2(c.x, c.y)).length() / c.z)
	return best


func _free(p: Vector2, radius: float) -> bool:
	for o: Array in occupied:
		if p.distance_to(o[0]) < radius + float(o[1]):
			return false
	return true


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
		occupied.append([pos, reserve])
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
			occupied.append([p, spacing])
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
	_place("target", c + Vector2(620, -60), Vector2.ONE, 0, 50.0)
	_place("target", c + Vector2(700, 40), Vector2.ONE, 1, 50.0)
	occupied.append([c, 230.0])


## The usable crafting table (scenes/crafting/crafting_table.tscn).
func _add_crafting_table(pos: Vector2) -> void:
	var table: Node2D = CRAFTING_TABLE.instantiate() as Node2D
	table.name = "CraftingTable"
	table.position = pos.round()
	entities.add_child(table)
	table.owner = level_root
	occupied.append([pos, 70.0])


func _build_ruins() -> void:
	var r: Vector2 = RUINS
	occupied.append([r, 470.0])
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
	var o: Vector2 = OUTCROP
	var big: Array[String] = ["boulder_large", "rock_pillar", "boulder_wide", "rock_ledge", "boulder_small", "rock_pile_tall"]
	var spots: Array[Vector2] = _scatter(16, 85.0, func(p: Vector2) -> bool:
		return p.distance_to(o) < 560.0 and p.distance_to(o) > 120.0, 60.0)
	for p: Vector2 in spots:
		_place(_pick(big), p, Vector2(0.85, 1.15))
	for p: Vector2 in _scatter(14, 45.0, func(p: Vector2) -> bool: return p.distance_to(o) < 620.0, 60.0):
		_place(_pick(["rock_pile", "rock_cluster", "stones", "rock_a", "rock_c"]), p, Vector2(0.8, 1.1))


# ================================================================ scatter

func _forest_species(p: Vector2) -> Array:
	if p.distance_to(GROVE) < 750.0:
		return ["tree_autumn", "tree_fir_autumn", "tree_crooked", "tree_oak"]
	if p.distance_to(MEADOW) < 1000.0:
		return ["tree_round", "tree_leafy", "tree_leafy_high", "tree_oak", "tree_poplar"]
	if (p.y < 1500.0 and p.x > 2300.0) or p.x > 5150.0:
		return ["tree_fir_1", "tree_fir_2", "tree_fir_crooked", "tree_pine", "tree_poplar"]
	return ["tree_oak", "tree_leafy", "tree_round", "tree_crooked", "tree_fir_1", "tree_fir_2"]


func _place_forest() -> void:
	var spots: Array[Vector2] = _scatter(470, 76.0, func(p: Vector2) -> bool:
		return _clearing_dist(p) > 1.0 + rng.randf_range(-0.08, 0.15) and _pond_dist(p) > 1.6 \
			and _dist_to_path(p) > 120.0, -60.0, 40000)
	for p: Vector2 in spots:
		_place(_pick(_forest_species(p)), p)
	print("  forest trees: ", spots.size())


func _place_clearing_trees() -> void:
	for p: Vector2 in [Vector2(2300, 2650), Vector2(3450, 2150), Vector2(3000, 3100), Vector2(3950, 2300),
			Vector2(2400, 1900), Vector2(1250, 1150), Vector2(1800, 1700)]:
		if _free(p, 80.0) and _dist_to_path(p) > 110.0:
			_place(_pick(["tree_oak", "tree_leafy_high", "tree_round"]), p, Vector2(1.0, 1.1), -1, 80.0)


func _place_bushes() -> void:
	var spots: Array[Vector2] = _scatter(140, 60.0, func(p: Vector2) -> bool:
		var d: float = _clearing_dist(p)
		return (d > 0.75 and d < 1.3 or rng.randf() < 0.2) and _pond_dist(p) > 1.45 and _dist_to_path(p) > 90.0)
	for p: Vector2 in spots:
		_place(_pick(["bush_leafy", "bush_round"]), p, Vector2(0.85, 1.15))


func _place_scattered_rocks() -> void:
	# A few rocks hugging the pond (south side kept open).
	for i: int in 4:
		var a: float = rng.randf_range(PI * 0.9, PI * 2.1)
		var p: Vector2 = POND_CENTER + Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * rng.randf_range(1.3, 1.5)
		if _free(p, 70.0):
			_place(_pick(["rock_a", "rock_b", "rock_pile_tall"]), p, Vector2(0.75, 0.95), -1, 70.0)
	var spots: Array[Vector2] = _scatter(48, 90.0, func(p: Vector2) -> bool:
		return _clearing_dist(p) > 0.35 and _pond_dist(p) > 1.5 and _dist_to_path(p) > 110.0, 60.0)
	for p: Vector2 in spots:
		_place(_pick(["rock_a", "rock_b", "rock_c", "rock_pile", "boulder_small", "boulder_wide", "rock_cluster"]), p, Vector2(0.75, 1.05))


func _place_logs_and_stumps() -> void:
	var spots: Array[Vector2] = _scatter(46, 70.0, func(p: Vector2) -> bool:
		return _clearing_dist(p) > 0.6 and _pond_dist(p) > 1.5 and _dist_to_path(p) > 100.0)
	for p: Vector2 in spots:
		_place(_pick(["stump", "stump_autumn", "stump_big", "stump_tall", "log_1", "log_2", "log_small"]), p, Vector2(0.9, 1.1))


func _place_plants() -> void:
	# Grass mostly in the sunny clearings, sparse on the forest floor. Flowers
	# are rare accents in small clusters at clearing edges.
	var count: int = 0
	for i: int in 20000:
		if count >= 780:
			break
		var p: Vector2 = _random_point(10.0)
		var d: float = _clearing_dist(p)
		if d > 1.2 and rng.randf() > 0.15:
			continue
		if _pond_dist(p) < 1.12 or _dist_to_path(p) < 50.0 or not _free(p, 4.0):
			continue
		var id: String
		var roll: float = rng.randf()
		if d > 1.1:
			id = _pick(["mushrooms", "grass_small", "sprout"]) if roll < 0.45 else _pick(["grass_1", "grass_2", "grass_3"])
		elif roll < 0.08:
			id = _pick(["sprout"])
		else:
			id = _pick(["grass_1", "grass_2", "grass_3", "grass_small", "grass_large"])
		_cover(id, p, rng.randf_range(0.7, 1.1))
		count += 1
	var clusters: int = 0
	for i: int in 4000:
		if clusters >= 26:
			break
		var p: Vector2 = _random_point(40.0)
		var d: float = _clearing_dist(p)
		if d < 0.55 or d > 1.05 or _pond_dist(p) < 1.3 or _dist_to_path(p) < 70.0 or not _free(p, 30.0):
			continue
		var id: String = _pick(["flowers"]) if rng.randf() < 0.7 else _pick(["flowers_tall"])
		for k: int in rng.randi_range(2, 4):
			_cover(id, p + Vector2(rng.randf_range(-34, 34), rng.randf_range(-18, 18)), rng.randf_range(0.75, 1.0))
		clusters += 1
	print("  plants: ", count, ", flower clusters: ", clusters)


func _place_ground_decor() -> void:
	for i: int in 40:
		var p: Vector2 = _random_point(40.0)
		if _pond_dist(p) < 1.3 or _clearing_dist(p) < 1.0:
			continue
		_cover("debris", p, rng.randf_range(0.8, 1.2))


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
