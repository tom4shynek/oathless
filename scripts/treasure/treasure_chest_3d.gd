class_name TreasureChest3D
extends StaticBody3D
## A chest in the world: closed with a faint shine, opened by hand (Forager3D
## finds it through the group), then the lid swings up, light comes out and the
## loot hops onto the ground in front of it as ResourceDrop3Ds. Stays open and
## empty until refill().

signal opened(chest: TreasureChest3D)

const GROUP: StringName = &"chests_3d"
const LID_OPEN: float = -105.0
const LID_TIME: float = 0.7
## Not drawn farther than this (m).
const DRAW_DISTANCE: float = 75.0

var definition: ChestDefinition
var world: ForestWorld
var is_open: bool = false
## The player has been near: it is on the map.
var found: bool = false

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _body: MeshInstance3D
var _lid: MeshInstance3D
var _full: Mesh
var _light: OmniLight3D
var _tween: Tween
static var _emptied: Dictionary[String, Mesh] = {}


func setup(def: ChestDefinition, p_world: ForestWorld) -> void:
	definition = def
	world = p_world


func _ready() -> void:
	add_to_group(GROUP)
	collision_layer = 1
	collision_mask = 0
	_rng.randomize()
	var model: Node3D = (load(definition.model_3d) as PackedScene).instantiate()
	add_child(model)
	_body = model.find_child("Body", true, false) as MeshInstance3D
	_lid = model.find_child("Lid", true, false) as MeshInstance3D
	_full = _body.mesh
	for part: MeshInstance3D in [_body, _lid]:
		part.visibility_range_end = DRAW_DISTANCE * (1.6 if definition.grand else 1.0)
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(definition.half_size.x * 2.0, 2.0, definition.half_size.y * 2.0)
	var shape: CollisionShape3D = CollisionShape3D.new()
	shape.shape = box
	shape.position.y = 0.6
	if definition.grand:
		box.size.y = 5.0
	add_child(shape)
	_light = OmniLight3D.new()
	_light.light_color = definition.glow
	_light.light_energy = 0.5
	_light.omni_range = 2.6
	_light.position = Vector3(0.0, 0.95, 0.45)
	_light.distance_fade_enabled = true
	_light.distance_fade_begin = 30.0
	_light.distance_fade_length = 10.0
	if definition.grand:
		_light.omni_range = 9.0
		_light.position = Vector3(0.0, 2.4, 2.0)
		_light.distance_fade_begin = 60.0
	add_child(_light)


## The nearest closed chest within reach of the hand, null = none.
static func nearest(tree: SceneTree, origin: Vector2, reach: float) -> TreasureChest3D:
	var best: TreasureChest3D = null
	var best_d: float = INF
	for n: Node in tree.get_nodes_in_group(GROUP):
		var chest: TreasureChest3D = n as TreasureChest3D
		if chest.is_open:
			continue
		var d: float = chest.ground().distance_to(origin) - chest.definition.half_size.x
		if d <= reach and d < best_d:
			best = chest
			best_d = d
	return best


func ground() -> Vector2:
	return Vector2(global_position.x, global_position.z)


## Somebody hostile stands by it.
func is_guarded() -> bool:
	if definition.guard_radius <= 0.0:
		return false
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), ground(), Vector2.ZERO, definition.guard_radius):
		if e.definition.temper == "aggressive":
			return true
	return false


## False = already open or guarded.
func open() -> bool:
	if is_open or is_guarded():
		return false
	is_open = true
	_restart_tween()
	_tween.tween_property(_lid, "rotation_degrees:x", LID_OPEN, LID_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.parallel().tween_property(_light, "light_energy", 8.0 if definition.grand else 3.2, LID_TIME * 0.6)
	_tween.tween_callback(_spill)
	_tween.tween_property(_light, "light_energy", 0.0, 1.6)
	opened.emit(self)
	return true


## Shut and full again.
func refill() -> void:
	is_open = false
	_restart_tween()
	_body.mesh = _full
	_lid.rotation_degrees.x = 0.0
	_light.light_energy = 0.5


## Open, and the loot is out (a moment after it opens).
func is_emptied() -> bool:
	return is_open and _body.mesh != _full


## Open and empty as it was left.
func set_emptied() -> void:
	is_open = true
	_body.mesh = _without_loot()
	_lid.rotation_degrees.x = LID_OPEN
	_light.light_energy = 0.0


func _restart_tween() -> void:
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_interval(0.01)


func _spill() -> void:
	_body.mesh = _without_loot()
	var front: Vector3 = global_position + global_basis.z * (definition.half_size.y + 1.7)
	front.y = world.height_at(front.x, front.z)
	var finds: Dictionary[ItemDefinition, int] = definition.roll(_rng)
	var extra: Dictionary[ItemDefinition, int] = level_find(_rng)
	for item: ItemDefinition in extra:
		finds[item] = finds.get(item, 0) + extra[item]
	for item: ItemDefinition in finds:
		ResourceDrop3D.spill(get_parent(), world, item, finds[item], world.scatter.item_mesh(item), item.model_scale, front, 3, _rng,
			global_position + Vector3(0.0, 0.5, 0.0))


## A chest in a stronger place holds something of its level's tier as well (LevelFinds); not the grand ones.
func level_find(rng: RandomNumberGenerator) -> Dictionary[ItemDefinition, int]:
	var finds: LevelFinds = LevelFinds.get_default()
	if finds == null or definition.grand or world == null or world.levels == null:
		return {}
	return finds.roll(world.levels.level_at(Vector2(global_position.x, global_position.z)), finds.chest_chance, rng)


## The body without the treasure modelled into it: every surface that hangs inside, clear of the walls and the floor.
func _without_loot() -> Mesh:
	if _emptied.has(definition.id):
		return _emptied[definition.id]
	var out: ArrayMesh = ArrayMesh.new()
	var marked: bool = false  # a model may name its treasure: materials loot_*
	for i: int in _full.get_surface_count():
		marked = marked or _full.surface_get_material(i).resource_name.contains("loot")
	for i: int in _full.get_surface_count():
		if marked and not _full.surface_get_material(i).resource_name.contains("loot"):
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _full.surface_get_arrays(i))
			out.surface_set_material(out.get_surface_count() - 1, _full.surface_get_material(i))
			continue
		var arrays: Array = _full.surface_get_arrays(i)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var box: AABB = AABB(points[0], Vector3.ZERO)
		for p: Vector3 in points:
			box = box.expand(p)
		var inside: bool = marked or box.position.y > 0.17 and box.position.x > -definition.half_size.x and box.end.x < definition.half_size.x
		if inside:
			continue
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.surface_set_material(out.get_surface_count() - 1, _full.surface_get_material(i))
	_emptied[definition.id] = out
	return out
