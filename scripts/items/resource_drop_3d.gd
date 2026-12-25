class_name ResourceDrop3D
extends Node3D
## A physical item lying in the 3D world (a piece of wood, a stone): pops out
## in an arc, rests turning slowly with a soft glint, and once a
## PickupCollector3D notices it, flies to it and is collected. The 3D twin of
## ResourceDrop; it never looks for anything itself (group "drops_3d").

const GROUP: StringName = &"drops_3d"
const POP_TIME: float = 0.5
const POP_HEIGHT: float = 1.4
## Seconds after landing before it can be picked up (lets the player see it).
const PICKUP_DELAY: float = 0.35
const ATTRACT_ACCEL: float = 30.0
const COLLECT_DISTANCE: float = 0.35
## Rests this high above the ground (clear of the grass), bobbing.
const HOVER: float = 0.45

@export var item: ItemDefinition
@export var amount: int = 1
## Model standing for the item (a kit mesh) and its scale. Null = a small box.
var mesh: Mesh
var mesh_scale: float = 0.2
## For the ground height while it bobs and when it drops back.
var world: ForestWorld

var _age: float = 0.0
var _landed: bool = true
var _collector: Node3D
var _speed: float = 0.0
var _collected: bool = false
var _phase: float = 0.0
var _rest_y: float = 0.0
var _to: Vector3  # where it lies or is about to
var _model: MeshInstance3D
var _glint: OmniLight3D


func _ready() -> void:
	add_to_group(GROUP)
	_phase = randf() * TAU
	_model = MeshInstance3D.new()
	if mesh != null:
		_model.mesh = mesh
		_model.scale = Vector3.ONE * mesh_scale
		# Kit models sit on their foot: centre it so it spins round itself.
		var aabb: AABB = mesh.get_aabb()
		_model.position = -aabb.get_center() * mesh_scale
	else:
		var box: BoxMesh = BoxMesh.new()
		box.size = Vector3(0.25, 0.15, 0.2)
		_model.mesh = box
	_model.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var spin: Node3D = Node3D.new()
	spin.name = "Spin"
	add_child(spin)
	spin.add_child(_model)
	spin.rotation = Vector3(randf_range(-0.3, 0.3), randf() * TAU, randf_range(-0.3, 0.3))
	_glint = OmniLight3D.new()
	_glint.light_color = Color(1.0, 0.86, 0.6)
	_glint.light_energy = 0.0
	_glint.omni_range = 1.8
	if item and item.glow.a > 0.0:
		_glint.light_color = Color(item.glow, 1.0)
		_glint.omni_range = 4.5
	_glint.shadow_enabled = false
	_glint.position = Vector3(0.0, 0.3, 0.0)
	add_child(_glint)


## Fly from `from` to `to` (on the ground) in a hop.
func launch(from: Vector3, to: Vector3) -> void:
	global_position = from
	_rest_y = to.y
	_to = to
	_landed = false
	var start: Vector3 = from
	var tween: Tween = create_tween()
	tween.tween_method(func(t: float) -> void:
		var p: Vector3 = start.lerp(to, t)
		p.y += 4.0 * POP_HEIGHT * t * (1.0 - t) + HOVER * t
		global_position = p, 0.0, 1.0, POP_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tween.tween_callback(func() -> void:
		_landed = true
		_age = 0.0
		SoundPlayer.at("drop_land", to, 1.0, -5.0, 0.12))


func can_be_collected() -> bool:
	return _landed and not _collected and _collector == null and _age >= PICKUP_DELAY


func attract(collector: Node3D) -> void:
	_collector = collector


func _physics_process(delta: float) -> void:
	_age += delta
	var spin: Node3D = $Spin
	spin.rotate_y(delta * 0.9)
	if _collector == null or not is_instance_valid(_collector):
		_collector = null
		if _landed:
			global_position.y = _rest_y + HOVER + sin(_age * 2.6 + _phase) * 0.07
			_glint.light_energy = (0.9 + 0.3 * sin(_age * 3.0 + _phase)) * (3.0 if item and item.glow.a > 0.0 else 1.0)
		return
	var target: Vector3 = _collector.global_position + Vector3(0.0, 1.0, 0.0)
	var to_target: Vector3 = target - global_position
	_speed += ATTRACT_ACCEL * delta
	if to_target.length() <= maxf(COLLECT_DISTANCE, _speed * delta):
		_collect()
		return
	global_position += to_target.normalized() * _speed * delta
	spin.scale = spin.scale.move_toward(Vector3.ONE * 0.5, delta * 2.0)


func _collect() -> void:
	if _collected:
		return
	if _collector.has_method("collect") and not _collector.call("collect", self):
		_drop_back()  # no room: fall back onto the ground
		return
	_collected = true
	queue_free()


func _drop_back() -> void:
	_collector = null
	_speed = 0.0
	$Spin.scale = Vector3.ONE
	var away: Vector2 = Vector2.from_angle(randf() * TAU) * 1.2
	var to: Vector3 = global_position + Vector3(away.x, 0.0, away.y)
	to.y = world.height_at(to.x, to.z) if world != null else _rest_y
	launch(global_position, to)


static var _meshes: Dictionary = {}  # model path -> Mesh


## The first mesh in a glTF / glb, with its own materials (cached).
static func mesh_from(path: String) -> Mesh:
	if _meshes.has(path):
		return _meshes[path]
	var mesh: Mesh = null
	if path != "" and ResourceLoader.exists(path):
		var root: Node = (load(path) as PackedScene).instantiate()
		var mi: MeshInstance3D = root.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D \
				if root.find_children("*", "MeshInstance3D", true, false).size() > 0 else null
		mesh = mi.mesh if mi else null
		root.free()
	_meshes[path] = mesh
	return mesh


## Throws `amount` of `item` out round `at` (feet height; hopping from `from` if given) as up to `piles`
## drops, each carrying a share. Returns the drops (already in the tree).
static func spill(parent: Node, world: ForestWorld, item: ItemDefinition, amount: int, mesh: Mesh,
		mesh_scale: float, at: Vector3, piles: int, rng: RandomNumberGenerator,
		from: Vector3 = Vector3.INF) -> Array[ResourceDrop3D]:
	var out: Array[ResourceDrop3D] = []
	var n: int = clampi(piles, 1, maxi(amount, 1))
	for k: int in n:
		var share: int = amount / n + (1 if k < amount % n else 0)
		if share <= 0:
			continue
		var drop: ResourceDrop3D = ResourceDrop3D.new()
		drop.item = item
		drop.amount = share
		drop.mesh = mesh
		drop.mesh_scale = mesh_scale
		drop.world = world
		parent.add_child(drop)
		var q: Vector2 = Vector2(at.x, at.z) + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.7, 1.6)
		var ground: float = world.height_at(q.x, q.y) if world != null else at.y
		drop.launch(from if from != Vector3.INF else at + Vector3(0.0, 0.8, 0.0), Vector3(q.x, ground, q.y))
		out.append(drop)
	return out


## Everything lying in the world: [item, how many, x, z].
static func save_all(tree: SceneTree) -> Array:
	var out: Array = []
	for n: Node in tree.get_nodes_in_group(GROUP):
		var drop: ResourceDrop3D = n as ResourceDrop3D
		if not drop._collected and drop.item != null:
			out.append([drop.item.id, drop.amount, snappedf(drop._to.x, 0.01), snappedf(drop._to.z, 0.01)])
	return out


static func load_all(parent: Node, p_world: ForestWorld, saved: Array) -> void:
	for one: Array in saved:
		var what: ItemDefinition = ItemDefinition.by_id(str(one[0]))
		if what == null:
			continue
		var drop: ResourceDrop3D = ResourceDrop3D.new()
		drop.item = what
		drop.amount = int(one[1])
		drop.mesh = p_world.scatter.item_mesh(what)
		drop.mesh_scale = what.model_scale
		drop.world = p_world
		parent.add_child(drop)
		var at: Vector3 = Vector3(float(one[2]), p_world.height_at(float(one[2]), float(one[3])), float(one[3]))
		drop.launch(at, at)
