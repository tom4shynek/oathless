extends SceneTree
## One-shot bootstrap for the sprint-01 test level.
##
##   godot --headless --path . --script res://tools/build_world.gd
##
## 1. Writes PropDefinition resources to res://data/props/.
## 2. Lays out res://scenes/levels/forest_clearing.tscn with a fixed seed.
##
## After this first build the .tscn is the source of truth: edit it in the
## editor. Re-running this script OVERWRITES manual edits to the level.

const PropDefinitionScript: GDScript = preload("res://scripts/world/prop_definition.gd")
const LevelScript: GDScript = preload("res://scripts/world/level.gd")
const PondScript: GDScript = preload("res://scripts/world/pond.gd")
const PROP_SCENE: PackedScene = preload("res://scenes/world/prop.tscn")
const GROUND_SHADER: Shader = preload("res://assets/shaders/ground.gdshader")
const POND_SHADER: Shader = preload("res://assets/shaders/pond.gdshader")
const LEVEL_PATH: String = "res://scenes/levels/forest_clearing.tscn"

const BOUNDS: Rect2 = Rect2(0, 0, 3200, 2400)
const CLEARING_CENTER: Vector2 = Vector2(1600, 1180)
const CLEARING_RADIUS: float = 720.0
const POND_CENTER: Vector2 = Vector2(1960, 1330)
const POND_RADII: Vector2 = Vector2(270, 165)
const SPAWN: Vector2 = Vector2(1380, 1260)
# Must match the ground shader's path uniforms.
const PATH_BASE_X: float = 1500.0
const PATH_AMPLITUDE: float = 160.0
const PATH_FREQUENCY: float = 0.0021
const PATH_PHASE: float = 0.6
const PATH_START_Y: float = 1150.0

var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var defs: Dictionary = {}
## Placed solid things: Array of [position: Vector2, radius: float].
var occupied: Array = []
var level_root: Node2D
var entities: Node2D


func _init() -> void:
	rng.seed = 7041
	_build_definitions()
	_build_level()
	quit()


# ------------------------------------------------------------ definitions

func _def(id: String, texture_path: String, footprint: Vector2, shadow: Vector2, sway: float,
		fades: bool = false, occlusion: Rect2 = Rect2()) -> void:
	var d: Resource = PropDefinitionScript.new()
	d.display_name = id.capitalize()
	d.texture = load(texture_path)
	d.footprint = footprint
	d.shadow_size = shadow
	d.sway_strength = sway
	d.fades_when_occluding = fades
	d.occlusion_rect = occlusion
	var path: String = "res://data/props/%s.tres" % id
	var err: Error = ResourceSaver.save(d, path)
	if err != OK:
		push_error("Could not save %s" % path)
	defs[id] = load(path)
	print("  definition ", path)


func _build_definitions() -> void:
	var canopy: Rect2 = Rect2(-150, -430, 300, 405)
	for i: int in 3:
		var id: String = "tree_%02d" % (i + 1)
		_def(id, "res://assets/sprites/props/%s.png" % id, Vector2(48, 22), Vector2(240, 84), 2.5, true, canopy)
	for i: int in 3:
		var id: String = "bush_%02d" % (i + 1)
		_def(id, "res://assets/sprites/props/%s.png" % id, Vector2(130, 34), Vector2(200, 56), 1.2)
	_def("rock_01", "res://assets/sprites/props/rock_01.png", Vector2(140, 40), Vector2(190, 60), 0.0)
	_def("rock_02", "res://assets/sprites/props/rock_02.png", Vector2(180, 38), Vector2(230, 56), 0.0)
	_def("rock_03", "res://assets/sprites/props/rock_03.png", Vector2(118, 28), Vector2(160, 44), 0.0)
	_def("log_01", "res://assets/sprites/props/log_01.png", Vector2(190, 30), Vector2(230, 46), 0.0)
	for i: int in 3:
		var id: String = "grass_tuft_%02d" % (i + 1)
		_def(id, "res://assets/sprites/decor/%s.png" % id, Vector2.ZERO, Vector2.ZERO, 2.0)
	for i: int in 3:
		var id: String = "flowers_%02d" % (i + 1)
		_def(id, "res://assets/sprites/decor/%s.png" % id, Vector2.ZERO, Vector2.ZERO, 1.6)
	_def("reeds_01", "res://assets/sprites/decor/reeds_01.png", Vector2.ZERO, Vector2.ZERO, 3.0)


# ------------------------------------------------------------ level

func _build_level() -> void:
	level_root = Node2D.new()
	level_root.name = "ForestClearing"
	level_root.set_script(LevelScript)
	level_root.set("world_bounds", BOUNDS)

	_add_ground()
	var pond: Node2D = _add_pond()
	var ground_decor: Node2D = _child(level_root, Node2D.new(), "GroundDecor")
	entities = _child(level_root, Node2D.new(), "Entities") as Node2D
	entities.y_sort_enabled = true
	var spawn: Marker2D = _child(level_root, Marker2D.new(), "SpawnPoint") as Marker2D
	spawn.position = SPAWN
	_add_lighting()

	occupied.append([SPAWN, 110.0])
	_place_trees()
	_place_bushes()
	_place_rocks()
	_place_log()
	_place_reeds()
	_place_ground_decor(ground_decor)
	_place_lily_pads(pond)
	_place_small_decor()

	var packed: PackedScene = PackedScene.new()
	var err: Error = packed.pack(level_root)
	if err == OK:
		err = ResourceSaver.save(packed, LEVEL_PATH)
	print("Level saved: ", LEVEL_PATH, " (", error_string(err), "), entities: ", entities.get_child_count())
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
	mat.set_shader_parameter("clearing_center", CLEARING_CENTER)
	mat.set_shader_parameter("clearing_radius", CLEARING_RADIUS)
	mat.set_shader_parameter("path_base_x", PATH_BASE_X)
	mat.set_shader_parameter("path_amplitude", PATH_AMPLITUDE)
	mat.set_shader_parameter("path_frequency", PATH_FREQUENCY)
	mat.set_shader_parameter("path_phase", PATH_PHASE)
	mat.set_shader_parameter("path_start_y", PATH_START_Y)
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
	var lighting: Node2D = _child(level_root, Node2D.new(), "Lighting") as Node2D
	var modulate: CanvasModulate = _child(lighting, CanvasModulate.new(), "Ambient") as CanvasModulate
	modulate.color = Color(0.86, 0.89, 0.86)
	var gradient: Gradient = Gradient.new()
	gradient.set_color(0, Color(1, 1, 1, 1))
	gradient.set_color(1, Color(1, 1, 1, 0))
	var tex: GradientTexture2D = GradientTexture2D.new()
	tex.gradient = gradient
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 256
	tex.height = 256
	var spots: Array[Vector3] = [
		Vector3(1450, 1150, 5.0), Vector3(1850, 1000, 4.0), Vector3(1250, 1450, 3.5), Vector3(2050, 1450, 4.0),
	]
	for i: int in spots.size():
		var light: PointLight2D = _child(lighting, PointLight2D.new(), "SunPatch%d" % (i + 1)) as PointLight2D
		light.position = Vector2(spots[i].x, spots[i].y)
		light.texture = tex
		light.texture_scale = spots[i].z
		light.energy = 0.32
		light.color = Color(1.0, 0.87, 0.62)


# ------------------------------------------------------------ placement helpers

func _path_x(y: float) -> float:
	return PATH_BASE_X + PATH_AMPLITUDE * sin(y * PATH_FREQUENCY + PATH_PHASE)


func _on_path(p: Vector2, margin: float) -> bool:
	return p.y > PATH_START_Y - 120.0 and absf(p.x - _path_x(p.y)) < margin


func _pond_dist(p: Vector2) -> float:
	return ((p - POND_CENTER) / POND_RADII).length()


func _clearing_dist(p: Vector2) -> float:
	return (p - CLEARING_CENTER).length() / CLEARING_RADIUS


func _free(p: Vector2, radius: float) -> bool:
	for o: Array in occupied:
		if p.distance_to(o[0]) < radius + float(o[1]):
			return false
	return true


func _random_point(margin: float = 0.0) -> Vector2:
	return Vector2(rng.randf_range(BOUNDS.position.x + margin, BOUNDS.end.x - margin),
		rng.randf_range(BOUNDS.position.y + margin, BOUNDS.end.y - margin))


func _place_prop(id: String, pos: Vector2, scale_range: Vector2 = Vector2(0.92, 1.08)) -> Node2D:
	var prop: Node2D = PROP_SCENE.instantiate() as Node2D
	prop.name = "%s_%d" % [id, entities.get_child_count()]
	prop.set("definition", defs[id])
	prop.set("flip_h", rng.randf() < 0.5)
	prop.position = pos.round()
	var s: float = rng.randf_range(scale_range.x, scale_range.y)
	prop.scale = Vector2(s, s)
	entities.add_child(prop)
	prop.owner = level_root
	return prop


# ------------------------------------------------------------ placement

func _place_trees() -> void:
	# Three feature trees inside the clearing.
	for p: Vector2 in [Vector2(1180, 1000), Vector2(1840, 880), Vector2(1220, 1580)]:
		_place_prop("tree_%02d" % (rng.randi_range(1, 3)), p, Vector2(1.0, 1.1))
		occupied.append([p, 80.0])
	# Forest ring around the clearing.
	var placed: int = 0
	for attempt: int in 6000:
		if placed >= 95:
			break
		var p: Vector2 = _random_point(-40.0)
		var edge: float = 1.0 + rng.randf_range(-0.08, 0.12)
		if _clearing_dist(p) < edge or _pond_dist(p) < 1.6 or _on_path(p, 120.0) or not _free(p, 70.0):
			continue
		_place_prop("tree_%02d" % rng.randi_range(1, 3), p)
		occupied.append([p, 70.0])
		placed += 1
	print("  trees: ", placed + 3)


func _place_bushes() -> void:
	var placed: int = 0
	for attempt: int in 4000:
		if placed >= 44:
			break
		var p: Vector2 = _random_point(20.0)
		var d: float = _clearing_dist(p)
		var near_edge: bool = d > 0.78 and d < 1.2
		if not near_edge and rng.randf() > 0.25:
			continue
		if _pond_dist(p) < 1.45 or _on_path(p, 95.0) or not _free(p, 60.0):
			continue
		_place_prop("bush_%02d" % rng.randi_range(1, 3), p)
		occupied.append([p, 55.0])
		placed += 1


func _place_rocks() -> void:
	# Rocks around the pond, keeping its south side open (smoke test walks there).
	var pond_rocks: int = 0
	for attempt: int in 400:
		if pond_rocks >= 4:
			break
		var a: float = rng.randf() * TAU
		if absf(wrapf(a - PI * 0.5, -PI, PI)) < 0.7:
			continue
		var f: float = rng.randf_range(1.3, 1.5)
		var p: Vector2 = POND_CENTER + Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * f
		if not _free(p, 70.0):
			continue
		_place_prop("rock_0%d" % rng.randi_range(1, 3), p)
		occupied.append([p, 75.0])
		pond_rocks += 1
	var placed: int = 0
	for attempt: int in 3000:
		if placed >= 12:
			break
		var p: Vector2 = _random_point(60.0)
		var d: float = _clearing_dist(p)
		if d < 0.35 or d > 1.5 or _pond_dist(p) < 1.5 or _on_path(p, 110.0) or not _free(p, 80.0):
			continue
		_place_prop("rock_0%d" % rng.randi_range(1, 3), p)
		occupied.append([p, 80.0])
		placed += 1


func _place_log() -> void:
	var p: Vector2 = Vector2(1960, 860)
	if _free(p, 100.0):
		_place_prop("log_01", p, Vector2.ONE)
		occupied.append([p, 100.0])


func _place_reeds() -> void:
	for i: int in 14:
		var a: float = rng.randf() * TAU
		var f: float = rng.randf_range(0.97, 1.1)
		var p: Vector2 = POND_CENTER + Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * f
		_place_prop("reeds_01", p, Vector2(0.8, 1.1))


func _place_small_decor() -> void:
	var tufts: int = 0
	for attempt: int in 6000:
		if tufts >= 260:
			break
		var p: Vector2 = _random_point(10.0)
		var d: float = _clearing_dist(p)
		if d > 1.35 and rng.randf() > 0.15:
			continue
		if _pond_dist(p) < 1.12 or _on_path(p, 45.0) or p.distance_to(SPAWN) < 50.0 or not _free(p, 6.0):
			continue
		var is_flower: bool = d < 1.0 and rng.randf() < 0.28
		var id: String = ("flowers_%02d" if is_flower else "grass_tuft_%02d") % rng.randi_range(1, 3)
		_place_prop(id, p, Vector2(0.75, 1.2))
		tufts += 1


func _place_ground_decor(parent: Node2D) -> void:
	var tex: Texture2D = load("res://assets/sprites/decor/pebbles_01.png")
	for i: int in 34:
		var p: Vector2 = _random_point(30.0)
		if _clearing_dist(p) > 1.2 or _pond_dist(p) < 1.15:
			continue
		var sprite: Sprite2D = _child(parent, Sprite2D.new(), "Pebbles%d" % i) as Sprite2D
		sprite.texture = tex
		sprite.position = p.round()
		sprite.rotation = rng.randf_range(-0.4, 0.4)
		sprite.flip_h = rng.randf() < 0.5
		sprite.z_index = -5


func _place_lily_pads(pond: Node2D) -> void:
	var container: Node = pond.get_node("LilyPads")
	for i: int in 7:
		var a: float = rng.randf() * TAU
		var f: float = rng.randf_range(0.2, 0.72)
		var sprite: Sprite2D = _child(container, Sprite2D.new(), "LilyPad%d" % i) as Sprite2D
		sprite.texture = load("res://assets/sprites/decor/lily_pad_0%d.png" % (2 if i % 3 == 0 else 1))
		sprite.position = (Vector2(cos(a) * POND_RADII.x, sin(a) * POND_RADII.y) * f).round()
		sprite.rotation = rng.randf_range(-0.6, 0.6)
		sprite.scale = Vector2.ONE * rng.randf_range(0.8, 1.15)
